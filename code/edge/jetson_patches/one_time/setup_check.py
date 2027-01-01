"""Is the set-up of the place still right for these recordings? Pictures, points and our own maps only: no label, no box, no score.

Everything is compared with the day recording s03, from which the road map, the camera calibration and the alignment of the LiDARs come:
  camera    the recording's mean picture against s03's. At least 100 patches must fit one homography H with at most 1 px left. If H moves
            no point of the picture by more than 2 px, s03's calibration is used; else H K [R|t], split into K and R (same camera place).
  pose      still points of the camera's own LiDAR against s03's: has that LiDAR moved?
  lidars    still points of the other LiDAR against the own one: does s03's alignment still hold?
  road      is the road where the map expects it? Height above the map, minus the same in s03, in the map's cells that both recordings see.
  time      each sweep's gap to its partner of the other LiDAR.
  camera2   the same as camera for the mast's second camera (south2), and 95% of its pictures must lie within 75 ms of their sweep: a shift
            by one picture would be 100 ms. Whatever is wrong with this camera, also a missing or broken picture, the run goes on without it.
The limits are in LIMITS. Output: OUT/setup.json with all numbers, OUT/calib.json for final_both.sh, OUT/calib2.json for second_camera/ (only
if camera2 passes). Exit code 1 if another check than camera2 fails.

  python3 setup_check.py reference SITE.json REF.npz                            s03's mean pictures and still points (development frames)
  python3 setup_check.py check SITE.json --reference REF.npz --day calib_A.json --day2 calib_south2.json [--gaps gaps.json] --out OUT
"""
import argparse
import json
import pathlib
import pickle
import sys
from multiprocessing import Pool

import numpy as np

HERE = pathlib.Path(__file__).resolve().parent
sys.path[:0] = [str(HERE.parents[1]), str(HERE.parent / "final"), str(HERE.parent / "lidar_det"), str(HERE.parent / "second_camera")]
W, H, PICTURES, SWEEPS = 1920, 1200, 120, 140
LIMITS = dict(patches=100, left_px=1., same_px=2., surface_cm=10., road_cm=10., gap_ms=100., pair_ms=75.)
I4, DARK = np.eye(4), 50                       # DARK: median grey, of 255


# ------------------------------------------------------------------ camera
def grey(job):
    import cv2
    return np.stack([cv2.imread(p, cv2.IMREAD_GRAYSCALE) for p in job])


def mean_picture(paths, pool):
    """Median over evenly spaced pictures, so that cars disappear; in the dark the mean, because there a median has only a few grey steps."""
    k = np.linspace(0, len(paths) - 1, min(PICTURES, len(paths))).astype(int); X = np.concatenate(pool.map(grey, [[paths[i] for i in q] for q in np.array_split(k, 12)]))
    M = np.concatenate([np.median(X[:, r], 0) for r in np.array_split(np.arange(X.shape[1]), 24)]).astype(np.float32); return M if np.median(M) >= DARK else X.mean(0).astype(np.float32)


def edges(M):
    import cv2
    lo, hi = np.percentile(M, [.5, 99]); M = np.clip((M - lo) / (hi - lo), 0, 1) ** (.5 if np.median(M) < DARK else 1)        # a dark picture is brightened
    return cv2.GaussianBlur(cv2.createCLAHE(4.0, (12, 12)).apply((M * 255).astype(np.uint8)), (0, 0), 1.5).astype(np.float32)


def register(A, B):
    """Homography from picture A to B over sharp patches, as in exp/calibration/reg2.py: (H, patches that fit, median pixels left)."""
    import cv2
    best = (I4[:3, :3], 0, np.inf); win = 45; A, B = edges(A), edges(B)
    for scale in (1.0, 1.05):
        c = np.array([W / 2, H / 2]); M = np.array([[scale, 0, c[0] * (1 - scale)], [0, scale, c[1] * (1 - scale)], [0, 0, 1.]])
        for it in range(4):
            Q = cv2.warpPerspective(B, np.linalg.inv(M), (W, H)); r = max(8, 30 // (it + 1)); P, T = [], []
            for y in range(80, H - 70, 30):
                for x in range(80, W - 70, 30):
                    t = A[y - win:y + win + 1, x - win:x + win + 1]; s = Q[max(0, y - win - r):y + win + r + 1, max(0, x - win - r):x + win + r + 1]
                    if t.shape != (2 * win + 1,) * 2 or s.shape != (2 * (win + r) + 1,) * 2 or t.std() < 12 or s.min() == 0 and (s == 0).mean() > .05:
                        continue
                    m = cv2.matchTemplate(s, t, cv2.TM_CCOEFF_NORMED); _, v, _, (i, j) = cv2.minMaxLoc(m)
                    if v < .55 or min(i, j) < 2 or max(i, j) > 2 * r - 2 or v - max(m[j, i - 2], m[j, i + 2], m[j - 2, i], m[j + 2, i]) < .02:      # a straight edge alone does not count
                        continue
                    top = lambda a, b, c: (a - c) / (2 * (a - 2 * b + c))                # a parabola through the peak: whole pixels would leave up to 1 px by chance
                    q = M @ [x + i - r + top(m[j, i - 1], v, m[j, i + 1]), y + j - r + top(m[j - 1, i], v, m[j + 1, i]), 1]; P.append((x, y)); T.append(q[:2] / q[2])
            if len(P) < 8:
                break
            P, T = np.float64(P), np.float64(T); N, ok = cv2.findHomography(P, T, cv2.USAC_MAGSAC, 3.0, maxIters=20000)
            if N is None:
                break
            M, ok = N, ok.ravel() > 0
        else:
            left = float(np.median(np.linalg.norm(cv2.perspectiveTransform(P[None], M)[0] - T, axis=1)[ok]))
            if ok.sum() > best[1]:
                best = (M / M[2, 2], int(ok.sum()), left)
    return best


def largest_move(M):
    """How far M moves the points of the picture, in pixels, at most."""
    g = np.stack(np.meshgrid(np.linspace(0, W, 33), np.linspace(0, H, 21)), -1).reshape(-1, 2); q = np.c_[g, np.ones(len(g))] @ M.T
    return float(np.linalg.norm(q[:, :2] / q[:, 2:] - g, axis=1).max())


def turned(M, K, l2c):
    """K and LiDAR-to-camera after the picture changed by M, for a camera that turned or zoomed in its place."""
    from scipy.linalg import rq
    k, R = rq(M @ K); s = np.diag(np.sign(np.diag(k))); k, R = k @ s, s @ R; R *= np.sign(np.linalg.det(R)); out = l2c.copy(); out[:3] = R @ l2c[:3]
    return k / k[2, 2], out


def camera(ref, paths, K, l2c, pool):
    """One camera in one recording: (numbers, K, LiDAR-to-camera to use)."""
    M, patches, left = register(ref, mean_picture(paths, pool)); move = largest_move(M); same = move <= LIMITS["same_px"]
    return (dict(patches=patches, left_px=round(left, 2), largest_move_px=round(move, 1), calibration="s03's" if same else "s03's, turned by the homography"), *((K, l2c) if same else turned(M, K, l2c)))


PAIR = "picture_to_sweep_ms, median and 95%"


def camera2(ref, paths, K, l2c, pool, gap_ms):
    """camera() for the second camera. Nothing that is wrong with it may stop the run, so every error becomes a failed check."""
    try:
        if isinstance(paths, Exception):
            raise paths
        n, k, t = camera(ref, paths, K, l2c, pool); return {**n, PAIR: np.percentile(gap_ms, [50, 95]).round(1).tolist()}, k, t
    except Exception as e:
        return dict(patches=0, left_px=None, error=f"{type(e).__name__}: {str(e)[-200:]}"), K, l2c


# ------------------------------------------------------------------ LiDARs
def sweep(job):
    from detect import cloud
    P = cloud(*job)[:, :3].astype(float); r = np.linalg.norm(P[:, :2], axis=1); return P[(r > 3) & (r < 90)]


def still_points(s, names, which, pool):
    from align_lidars import still
    k = np.linspace(0, len(names) - 1, min(SWEEPS, len(names))).astype(int); return still(pool.map(sweep, [(s["root"], names[i], which, s["north"]) for i in k], chunksize=4)).astype(np.float32)


def gaps(src, tgt):
    """{(surface, band): (median gap in cm, points)} between two sets of still points, by distance from the own LiDAR. Matches up to 1.5 m count."""
    from align_lidars import pairs, surfaces
    from scipy.spatial import cKDTree
    tgt = tgt.astype(float); q, t, n = pairs(I4, src.astype(float), tgt, cKDTree(tgt), *surfaces(tgt), 1.5); e, up, far = np.abs(((q - t) * n).sum(1)), np.abs(n[:, 2]) > .8, np.hypot(q[:, 0], q[:, 1])
    return {f"{k} {lo}-{lo + 20} m": (round(100 * float(np.median(e[m])), 1), int(m.sum())) for lo in (0, 20, 40) for k, u in (("road", up), ("walls", ~up)) for m in [u & (far >= lo) & (far < lo + 20)] if m.sum() > 9}


def above_map(P, m):
    """{cell of the road map: median height of the still points above it, in cm}. Only points within 0.5 m of the map count as road, 3 or more a cell."""
    c, z, out = m["cell"], next(iter(m["maps"].values())), {}
    for q, h in zip(map(tuple, np.floor(P[:, :2] / c).astype(int)), P[:, 2]):
        if q in z and abs(h - z[q]) < .5:
            out.setdefault(q, []).append(100 * float(h - z[q]))
    return {q: float(np.median(h)) for q, h in out.items() if len(h) > 2}


def road_height(P, ref, path):
    """How much higher than in s03 the road lies, in cm, by distance ahead: (median, 5%, 95%, cells). The map's own errors cancel, because the
    same cells are compared: a wet road answers from few places, and the map is not equally good everywhere. Second: the plain height above the map."""
    m = pickle.load(open(path, "rb")); a, b = above_map(P, m), above_map(ref, m); out = {}
    for lo in (0, 20, 40):
        k = [q for q in a if q[0] >= 0 and lo <= m["cell"] * np.hypot(q[0] + .5, q[1] + .5) < lo + 20]; both = [a[q] - b[q] for q in k if q in b]
        if len(both) > 9:
            out[f"{lo}-{lo + 20} m"] = (*np.percentile(both, [50, 5, 95]).round(1).tolist(), len(both))
            out[f"{lo}-{lo + 20} m, above the map"] = round(float(np.median([a[q] for q in k])), 1)
    return out


def verdict(n):
    """Names of the failed checks from one recording's numbers."""
    bad = [k for k in ("camera", "camera2") if k in n and not (n[k]["patches"] >= LIMITS["patches"] and n[k]["left_px"] <= LIMITS["left_px"] and n[k].get(PAIR, (0, 0))[1] <= LIMITS["pair_ms"])]
    for k in ("pose", "lidars"):
        bad += [k] if any(n[k].get(b, (99, 0))[0] > LIMITS["surface_cm"] for b in ("road 20-40 m", "walls 20-40 m")) else []          # the plan's limit; nearer there are too few still walls
    bad += ["road"] if abs(n["road"].get("20-40 m", (99,))[0]) > LIMITS["road_cm"] else []
    return bad + (["time"] if "time" in n and n["time"]["largest_ms"] > LIMITS["gap_ms"] else [])


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("what", choices=["reference", "check"]); ap.add_argument("site"); ap.add_argument("ref", nargs="?")
    for k in ("reference", "day", "day2", "gaps", "out"):
        ap.add_argument(f"--{k}")
    a = ap.parse_args(); import frames; import south2; from site_setup import resolve
    s = resolve(json.load(open(a.site)), pathlib.Path(a.site).parent); tok = [f"image/{i:06d}.jpg" for i in range(*s["frames"])]; rec = frames.recordings(tok, s["index"]); names = [t[6:12] for t in tok]; frames.INDEX = s["index"]; one = [f"{s['root']}/{t}" for t in tok]
    try:
        two = south2.pictures(tok)
    except Exception as e:                                            # a picture is missing: only this camera's question is lost
        two = e
    with Pool(4) as pool:
        if a.what == "reference":
            if isinstance(two, Exception):
                raise two
            lo, hi = rec["s03"]; n = names[lo:hi]; np.savez_compressed(a.ref, picture=mean_picture(one[lo:hi], pool), picture2=mean_picture(two[lo:hi], pool), own=still_points(s, n, "south", pool), north=still_points(s, n, "north", pool)); print("reference from", n[0], "to", n[-1]); return 0
        ref = np.load(a.reference); day, day2 = ([np.array(json.load(open(f))["s03"][k]) for k in ("K", "l2c")] for f in (a.day, a.day2)); gap = json.load(open(a.gaps)) if a.gaps else None; res, cal, cal2 = {}, {}, {}
        rows = json.load(open(s["index"])); t0 = [south2.stamp(rows[int(n)]["source"]) for n in names]
        for r, (lo, hi) in rec.items():
            n = names[lo:hi]; c, k, t = camera(ref["picture"], one[lo:hi], *day, pool); p2 = two if isinstance(two, Exception) else two[lo:hi]
            e = None if p2 is two else 1e3 * np.abs([south2.stamp(p) - x for p, x in zip(p2, t0[lo:hi])]); c2, k2, t2 = camera2(ref["picture2"], p2, *day2, pool, e)
            own, north = (still_points(s, n, w, pool) for w in ("south", "north"))
            res[r] = dict(frames=[n[0], n[-1]], camera=c, camera2=c2, pose=gaps(own, ref["own"]), lidars=gaps(north, own), road=road_height(own, ref["own"], s["road"]))
            if gap:
                g = np.array([gap[x] for x in n]); res[r]["time"] = dict(median_ms=round(float(np.median(g)), 1), p95_ms=round(float(np.quantile(g, .95)), 1), largest_ms=round(float(g.max()), 1))
            res[r]["failed"] = verdict(res[r]); cal[r], cal2[r] = dict(K=k.tolist(), l2c=t.tolist()), dict(K=k2.tolist(), l2c=t2.tolist()); print(r, json.dumps(res[r]), flush=True)
    out = pathlib.Path(a.out); json.dump(dict(limits=LIMITS, recordings=res), open(out / "setup.json", "w"), indent=1); json.dump(cal, open(out / "calib.json", "w"))
    bad = {r: q for r, v in res.items() if (q := [x for x in v["failed"] if x != "camera2"])}; bad2 = [r for r, v in res.items() if "camera2" in v["failed"]]
    if not bad2:
        json.dump(cal2, open(out / "calib2.json", "w"))
    print("set-up check:", f"FAILED {bad}" if bad else "PASS", "| second camera:", f"FAILED {bad2}, the run goes on without it" if bad2 else "PASS"); return 1 if bad else 0


if __name__ == "__main__":
    if len(sys.argv) > 1:
        raise SystemExit(main())
    import cv2                                                        # self-test: a known turn and zoom is found again, and each limit can fail
    rng = np.random.default_rng(0); A = cv2.GaussianBlur(rng.uniform(0, 255, (H // 4, W // 4)).astype(np.float32), (0, 0), 1); A = cv2.resize(A, (W, H), interpolation=cv2.INTER_CUBIC); A = (A - A.min()) / np.ptp(A) * 255
    K = np.array([[1300., 0, 950], [0, 1300, 620], [0, 0, 1]]); l2c = np.eye(4); l2c[:3, :3] = [[0, -1, 0], [0, 0, -1], [1, 0, 0]]; l2c[:3, 3] = 1, 2, 3
    R = cv2.Rodrigues(np.array([.004, -.003, .002]))[0]; K2 = K * [[1.05, 1, 1], [1, 1.05, 1], [1, 1, 1]]; M = K2 @ R @ np.linalg.inv(K); M /= M[2, 2]
    N, n, left = register(A, cv2.warpPerspective(A, M, (W, H))); k, t = turned(N, K, l2c); X = np.array([[30., 5, -2, 1], [60, -20, -2, 1], [25, 9, 0, 1]])
    pix = lambda K, T: (lambda q: q[:, :2] / q[:, 2:])((X @ T.T)[:, :3] @ K.T); want = l2c.copy(); want[:3] = R @ l2c[:3]
    assert n >= 100 and left < .5 and np.abs(pix(k, t) - pix(K2, want)).max() < .5, (n, left, pix(k, t) - pix(K2, want)); assert largest_move(np.eye(3)) < 1e-9 < 20 < largest_move(M)
    good = dict(camera=dict(patches=150, left_px=.3), pose={"road 20-40 m": (3, 99), "walls 20-40 m": (4, 99)}, lidars={"road 20-40 m": (3, 99), "walls 20-40 m": (4, 99)}, road={"20-40 m": (2, -5, 9, 99)}, time=dict(largest_ms=97)); assert verdict(good) == []
    for key, val in (("camera", dict(patches=99, left_px=.3)), ("camera", dict(patches=150, left_px=1.1)), ("camera2", dict(patches=150, left_px=1.1)), ("camera2", {"patches": 150, "left_px": .3, PAIR: [99, 130]}), ("camera2", camera2(A, AssertionError("699 pictures for 700 sweeps"), K, l2c, None, None)[0]), ("camera2", camera2(A, ["no such picture.jpg"] * 3, K, l2c, None, None)[0]), ("pose", {"road 20-40 m": (3, 99), "walls 20-40 m": (11, 99)}), ("lidars", {"road 20-40 m": (3, 99)}), ("road", {"20-40 m": (-11, 0, 0, 99)}), ("road", {}), ("time", dict(largest_ms=101))):
        assert verdict({**good, key: val}) == [key], key
    import tempfile                                                   # the map is 20 cm off in some cells: the same road gives 0, a road 7 cm higher gives 7
    with tempfile.TemporaryDirectory() as d:
        m = dict(cell=2., maps=dict(any={(i, j): -2. + .2 * (i % 2) for i in range(8, 22) for j in range(-5, 5)})); pickle.dump(m, open(f"{d}/road.pkl", "wb"))
        road = np.c_[rng.uniform((16, -10), (44, 10), (9000, 2)), np.full(9000, -2.)]; odd = road[np.floor(road[:, 0] / 2) % 2 == 1]
        assert road_height(road, road, f"{d}/road.pkl")["20-40 m"][0] == 0 and road_height(odd + [0, 0, .07], road, f"{d}/road.pkl")["20-40 m"][0] == 7.0 and road_height(odd, road, f"{d}/road.pkl")["20-40 m, above the map"] == -20
    print("setup_check.py ok:", n, "patches,", round(left, 3), "px left")

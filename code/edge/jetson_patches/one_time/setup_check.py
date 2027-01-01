"""Is the set-up of the place still right for these recordings? Pictures, points and our own maps only: no label, no box, no score.

Everything is compared with the day recording s03, from which the road map, the camera calibration and the alignment of the LiDARs come:
  camera    the recording's mean picture against s03's. At least 100 patches must fit one homography H with at most 0.5 px left. If H moves
            no point of the picture by more than 2 px, s03's calibration is used; else H K [R|t], split into K and R (same camera place).
  pose      still points of the camera's own LiDAR against s03's: has that LiDAR moved?
  lidars    still points of the other LiDAR against the own one: does s03's alignment still hold?
  road      still points on the road against the road map: height.
  time      each sweep's gap to its partner of the other LiDAR.
  camera2   the same as camera for the mast's second camera (south2). If only this fails, the run goes on without that camera.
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
LIMITS = dict(patches=100, left_px=.5, same_px=2., surface_cm=10., road_cm=10., gap_ms=100.)
I4 = np.eye(4)


# ------------------------------------------------------------------ camera
def grey(job):
    import cv2
    return np.stack([cv2.imread(p, cv2.IMREAD_GRAYSCALE) for p in job])


def mean_picture(paths, pool):
    """Median over evenly spaced pictures, so that cars disappear."""
    k = np.linspace(0, len(paths) - 1, min(PICTURES, len(paths))).astype(int); X = np.concatenate(pool.map(grey, [[paths[i] for i in q] for q in np.array_split(k, 12)]))
    return np.concatenate([np.median(X[:, r], 0) for r in np.array_split(np.arange(X.shape[1]), 24)]).astype(np.float32)


def edges(M):
    import cv2
    lo, hi = np.percentile(M, [.5, 99]); M = np.clip((M - lo) / (hi - lo), 0, 1) ** (.5 if np.median(M) < 50 else 1)        # a dark picture is brightened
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
                    q = M @ [x + i - r, y + j - r, 1]; P.append((x, y)); T.append(q[:2] / q[2])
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


def road_height(P, path):
    """Still points minus the road map, in cm, by distance ahead: (median, 5%, 95%, points). Only points within 0.5 m of the map count as road."""
    m = pickle.load(open(path, "rb")); c, z = m["cell"], next(iter(m["maps"].values())); d = np.array([z.get(tuple(q), np.nan) for q in np.floor(P[:, :2] / c).astype(int)]); d = 100 * (P[:, 2] - d); r = np.hypot(P[:, 0], P[:, 1]); out = {}
    for lo in (0, 20, 40):
        k = (np.abs(d) < 50) & (r >= lo) & (r < lo + 20) & (P[:, 0] > 0)
        if k.sum() > 29:
            out[f"{lo}-{lo + 20} m"] = (*np.percentile(d[k], [50, 5, 95]).round(1).tolist(), int(k.sum()))
    return out


def verdict(n):
    """Names of the failed checks from one recording's numbers."""
    bad = [k for k in ("camera", "camera2") if k in n and not (n[k]["patches"] >= LIMITS["patches"] and n[k]["left_px"] <= LIMITS["left_px"])]
    for k in ("pose", "lidars"):
        bad += [k] if any(n[k].get(b, (99, 0))[0] > LIMITS["surface_cm"] for b in ("road 20-40 m", "walls 20-40 m")) else []          # the plan's limit; nearer there are too few still walls
    bad += ["road"] if abs(n["road"].get("20-40 m", (99,))[0]) > LIMITS["road_cm"] else []
    return bad + (["time"] if "time" in n and n["time"]["largest_ms"] > LIMITS["gap_ms"] else [])


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("what", choices=["reference", "check"]); ap.add_argument("site"); ap.add_argument("ref", nargs="?")
    for k in ("reference", "day", "day2", "gaps", "out"):
        ap.add_argument(f"--{k}")
    a = ap.parse_args(); import frames; import south2; from site_setup import resolve
    s = resolve(json.load(open(a.site)), pathlib.Path(a.site).parent); tok = [f"image/{i:06d}.jpg" for i in range(*s["frames"])]; rec = frames.recordings(tok, s["index"]); names = [t[6:12] for t in tok]; frames.INDEX = s["index"]; one, two = [f"{s['root']}/{t}" for t in tok], south2.pictures(tok)
    with Pool(4) as pool:
        if a.what == "reference":
            lo, hi = rec["s03"]; n = names[lo:hi]; np.savez_compressed(a.ref, picture=mean_picture(one[lo:hi], pool), picture2=mean_picture(two[lo:hi], pool), own=still_points(s, n, "south", pool), north=still_points(s, n, "north", pool)); print("reference from", n[0], "to", n[-1]); return 0
        ref = np.load(a.reference); day, day2 = ([np.array(json.load(open(f))["s03"][k]) for k in ("K", "l2c")] for f in (a.day, a.day2)); gap = json.load(open(a.gaps)) if a.gaps else None; res, cal, cal2 = {}, {}, {}
        rows = json.load(open(s["index"])); t0 = [south2.stamp(rows[int(n)]["source"]) for n in names]
        for r, (lo, hi) in rec.items():
            n = names[lo:hi]; c, k, t = camera(ref["picture"], one[lo:hi], *day, pool); c2, k2, t2 = camera(ref["picture2"], two[lo:hi], *day2, pool); e = 1e3 * np.abs([south2.stamp(p) - x for p, x in zip(two[lo:hi], t0[lo:hi])])
            c2["picture_to_sweep_ms, median and 95%"] = np.percentile(e, [50, 95]).round(1).tolist()
            own, north = (still_points(s, n, w, pool) for w in ("south", "north"))
            res[r] = dict(frames=[n[0], n[-1]], camera=c, camera2=c2, pose=gaps(own, ref["own"]), lidars=gaps(north, own), road=road_height(own, s["road"]))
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
    rng = np.random.default_rng(0); A = cv2.GaussianBlur(rng.uniform(0, 255, (H // 8, W // 8)).astype(np.float32), (0, 0), 1); A = cv2.resize(A, (W, H), interpolation=cv2.INTER_CUBIC); A = (A - A.min()) / np.ptp(A) * 255
    K = np.array([[1300., 0, 950], [0, 1300, 620], [0, 0, 1]]); l2c = np.eye(4); l2c[:3, :3] = [[0, -1, 0], [0, 0, -1], [1, 0, 0]]; l2c[:3, 3] = 1, 2, 3
    R = cv2.Rodrigues(np.array([.004, -.003, .002]))[0]; K2 = K * [[1.05, 1, 1], [1, 1.05, 1], [1, 1, 1]]; M = K2 @ R @ np.linalg.inv(K); M /= M[2, 2]
    N, n, left = register(A, cv2.warpPerspective(A, M, (W, H))); k, t = turned(N, K, l2c); X = np.array([[30., 5, -2, 1], [60, -20, -2, 1], [25, 9, 0, 1]])
    pix = lambda K, T: (lambda q: q[:, :2] / q[:, 2:])((X @ T.T)[:, :3] @ K.T); want = l2c.copy(); want[:3] = R @ l2c[:3]
    assert n >= 100 and left < .5 and np.abs(pix(k, t) - pix(K2, want)).max() < .5, (n, left, pix(k, t) - pix(K2, want)); assert largest_move(np.eye(3)) < 1e-9 < 20 < largest_move(M)
    good = dict(camera=dict(patches=150, left_px=.3), pose={"road 20-40 m": (3, 99), "walls 20-40 m": (4, 99)}, lidars={"road 20-40 m": (3, 99), "walls 20-40 m": (4, 99)}, road={"20-40 m": (2, -5, 9, 99)}, time=dict(largest_ms=97)); assert verdict(good) == []
    for key, val in (("camera", dict(patches=99, left_px=.3)), ("camera", dict(patches=150, left_px=.6)), ("camera2", dict(patches=150, left_px=.6)), ("pose", {"road 20-40 m": (3, 99), "walls 20-40 m": (11, 99)}), ("lidars", {"road 20-40 m": (3, 99)}), ("road", {"20-40 m": (-11, 0, 0, 99)}), ("road", {}), ("time", dict(largest_ms=101))):
        assert verdict({**good, key: val}) == [key], key
    print("setup_check.py ok:", n, "patches,", round(left, 3), "px left")

"""Is a camera's shipped calibration right? Road paint measured by the LiDARs against the picture. No labels.

Measured road points (work/paint.npz) are projected with their brightness. Per tile of the still picture, the shift is
searched at which bright points meet painted pixels. A small correction of pose and focal length is fitted to the
tiles and tested on tiles left out.

The masts bend with the sun, so each recording has its own small turn (moved.py for the pictures, lidars.py for the
LiDARs). Pictures of many recordings are turned back to the reference recording and their median is used: no cars, no
moving shadows. From one correction per camera every recording then gets its own calibration (own()).

  python cameras.py <RESOLVE folder> fit       one correction per camera, from day and night paint     -> work/cameras.json
  python cameras.py <RESOLVE folder> test      shipped and own calibration on single recordings   -> work/cameras_test.json
"""
import functools
import json
import os
os.environ.setdefault("OMP_NUM_THREADS", "1")
import sys
from concurrent.futures import ProcessPoolExecutor

import cv2
import numpy as np
from scipy.optimize import least_squares
from scipy.spatial.transform import Rotation

from data import at
from lidars import REF
from paint import points, sample

W, H = 1920, 1080
blur = lambda x, s: cv2.GaussianBlur(x, (0, 0), s)
PRIOR = np.array([.01, .01, .01, .3, .3, .3, .004])      # how far the shipped values are trusted: rad, metres, share of the focal length


def painted(grey):
    """Bright marks of a picture against their surroundings."""
    g = np.log1p(grey.astype(np.float32)); return np.clip(blur(g, 2) - blur(g, 25), -.1, .5)


def road_points(work, move=np.eye(4)):
    """x, y, z, brightness of both 128-beam LiDARs in the frame of 128b at the reference recording; 128 is put right first."""
    z = np.load(work / "paint.npz"); T = np.array(json.load(open(work / "paint.json"))["ouster128 on ouster128b"]["T"]); a, b = points(z, "ouster128b"), points(z, "ouster128")
    b[:, :3] = b[:, :3] @ T[:3, :3].T + T[:3, 3]; p = np.r_[a, b]; p[:, :3] = p[:, :3] @ move[:3, :3].T + move[:3, 3]; return p


def project(p, K, R, t):
    q = p[:, :3] @ R.T + t; z = q[:, 2]; uv = q @ K.T; return uv[:, :2] / np.maximum(uv[:, 2:], 1e-6), z


def change(K, R, t, p):
    """p: three angles (rad), three metres (camera position), relative focal length."""
    K2 = K.copy(); K2[[0, 1], [0, 1]] *= 1 + p[6]; R2 = Rotation.from_rotvec(p[:3]).as_matrix() @ R; return K2, R2, -R2 @ (-R.T @ t + p[3:6])


def tiles(p, cal, pic, reach, size=(240, 130), step=(120, 65)):
    """Per tile: mean point, shift (px) to where the paint is, score."""
    uv, z = project(p, *cal); k = (z > 5) & (z < 75) & (uv > 0).all(1) & (uv[:, 0] < W) & (uv[:, 1] < H); p, uv = p[k], uv[k]; out = []
    def scores(q, v, gx, gy):                          # correlation of brightness and paint for every shift
        dx, dy = (x.ravel() for x in np.meshgrid(gx, gy)); s = sample(pic, (q[:, 1] + dy[:, None]).ravel(), (q[:, 0] + dx[:, None]).ravel()).reshape(len(dx), -1); s = s - s.mean(1, keepdims=True)
        return (s @ v / np.sqrt((s ** 2).sum(1) * (v ** 2).sum() + 1e-9)).reshape(len(gy), len(gx))
    coarse = np.linspace(-reach, reach, 2 * max(4, round(reach / 4)) + 1); d = 1.0
    for y in range(0, H - size[1] + 1, step[1]):
        for x in range(0, W - size[0] + 1, step[0]):
            n = np.flatnonzero((uv[:, 0] >= x) & (uv[:, 0] < x + size[0]) & (uv[:, 1] >= y) & (uv[:, 1] < y + size[1]))
            if len(n) < 150: continue
            m = n[:: len(n) // 300 + 1]; q, v = uv[m], p[m, 3]; bright = v > .35; v = v - v.mean()
            if not 8 < bright.sum() < .6 * len(m): continue
            c = scores(q, v, coarse, coarse); j, i = np.unravel_index(c.argmax(), c.shape); g, h = (coarse[e] + np.arange(-5, 6) * d for e in (i, j)); c = scores(q, v, g, h); j, i = np.unravel_index(c.argmax(), c.shape); b = c[j, i]
            if b < .55 or not (0 < i < 10 and 0 < j < 10) or max(abs(g[i]), abs(h[j])) >= reach: continue
            # how well each direction is pinned: curvature of the peak. A lane marking pins only across itself
            f = np.array([[c[j, i - 1] - 2 * b + c[j, i + 1], (c[j + 1, i + 1] + c[j - 1, i - 1] - c[j - 1, i + 1] - c[j + 1, i - 1]) / 4], [0, c[j - 1, i] - 2 * b + c[j + 1, i]]]) / d ** 2; f[1, 0] = f[0, 1]; w, V = np.linalg.eigh(-f); w = np.maximum(w, 0)
            q_ = lambda a, e: d * .5 * (a - e) / (a - 2 * b + e); out.append([*p[m][bright, :3].mean(0), *q[bright].mean(0), g[i] + q_(c[j, i - 1], c[j, i + 1]), h[j] + q_(c[j - 1, i], c[j + 1, i]), b, *(V * np.sqrt(w / max(w.max(), 1e-9))).T.ravel()])
    return np.array(out).reshape(-1, 12)


def misfit(T):
    """Tile errors (px) along the directions the paint pins: two values a tile, weighted by how well they are pinned."""
    return np.einsum("nij,nj->ni", T[:, 8:12].reshape(-1, 2, 2), T[:, 5:7])


def adjust(p, cal, pic, reaches=(44, 16, 16), keep=None):
    """Correction fitted to the tiles (all, or those keep() selects)."""
    P = np.zeros(7)
    for r in reaches:
        now = change(*cal, P); T = tiles(p, now, pic, r); T = T if keep is None else T[keep(T)]
        if len(T) < 6: return None
        A = T[:, 8:12].reshape(-1, 2, 2); goal = project(T, *now)[0] + T[:, 5:7]
        P = least_squares(lambda x: np.r_[np.einsum("nij,nj->ni", A, project(T, *change(*cal, x))[0] - goal).ravel() / 1.5, x / PRIOR], P, loss="soft_l1", x_scale=PRIOR).x
    return P


def size_of(T): return np.linalg.norm(misfit(T), axis=1)


def check(p, cal, both, views):
    """Correction fitted to the picture both; tile errors per view (day, night): shipped, corrected, and on picture blocks the fit never saw."""
    P = adjust(p, cal, both); out = {n: dict(shipped=size_of(tiles(p, cal, v, 44)), corrected=size_of(tiles(p, change(*cal, P), v, 20)), left_out=[]) for n, v in views.items()}
    for side in range(4):                          # blocks of 320 x 180 px, a quarter of them left out at a time
        block = lambda T: (((T[:, 3] // 320) % 2) * 2 + (T[:, 4] // 180) % 2).astype(int) == side; Q = adjust(p, cal, both, keep=lambda T: ~block(T))
        if Q is None: continue
        for n, v in views.items(): T = tiles(p, change(*cal, Q), v, 30); out[n]["left_out"] += size_of(T[block(T)]).tolist()
    return P, out


@functools.lru_cache(1)
def facts(root):
    """moved, lidars, catalogue. A picture that could not be registered takes the turn of the nearest recording of its day."""
    w = at(root).work; f = lambda n: json.load(open(w / n)); M, L, C = f("moved.json"), f("lidars.json"), f("catalogue.json"); hour = lambda c: sum(int(x) * y for x, y in zip(c["start"].split(":"), (1, 1 / 60, 1 / 3600)))
    for c in C:
        for k, m in M[c["name"]].items():
            if m is None:
                d, r = min((abs(hour(q) - hour(c)), q["name"]) for q in C if q["day"] == c["day"] and M[q["name"]][k] and "borrowed_h" not in M[q["name"]][k]); M[c["name"]][k] = dict(M[r][k], borrowed_h=d)
    return M, L, C


def median_picture(root, k, recs):
    """Median of the recordings' still pictures, each turned back to the reference view."""
    D = at(root); A = [cv2.warpPerspective(cv2.imread(str(D.work / "still" / f"{r}_cam{k}.png"), 0), np.linalg.inv(np.array(facts(root)[0][r][str(k)]["H"])), (W, H), borderMode=cv2.BORDER_REPLICATE).astype(np.float32) for r in recs]
    A = [np.log1p(a) - np.log1p(a).mean() for a in A]; m = np.median(A, 0); return np.expm1(m - m.min()).astype(np.float32)


def turn(root, r, k, K):
    """The picture's shift since the reference as a turn of the camera, fitted in pixels, and what a turn cannot explain (px)."""
    G = np.array(facts(root)[0][r][str(k)]["H"]); p = np.array([[x, y, 1.] for x in range(160, W, 200) for y in range(200, H, 110)]).T; f = lambda A: (A @ p)[:2] / (A @ p)[2]; Ki, goal = np.linalg.inv(K), f(G)
    e = lambda v: (f(K @ Rotation.from_rotvec(v).as_matrix() @ Ki) - goal).ravel(); v = least_squares(e, np.zeros(3), x_scale=1e-3).x; return Rotation.from_rotvec(v).as_matrix(), float(np.median(np.linalg.norm(e(v).reshape(2, -1), axis=0)))


def own(root, r, k, cal):
    """Calibration of camera k for recording r, fused frame of r to picture, from the reference calibration cal."""
    K, R, t = (np.array(x) for x in cal); Q, e = turn(root, r, k, K); T = np.array(facts(root)[1][r]["ouster128b since the reference"]["T"]); R2 = Q @ R; return (K, R2 @ T[:3, :3], R2 @ T[:3, 3] + Q @ t), e


def test(job):
    """Tile errors of one recording and camera with the shipped and with its own calibration."""
    root, r, k, cal = job; D = at(root); m = facts(root)[0][r][str(k)]
    if m is None: return r, k, None
    p = road_points(D.work, np.linalg.inv(np.array(facts(root)[1][r]["ouster128b since the reference"]["T"]))); pic = painted(cv2.imread(str(D.work / "still" / f"{r}_cam{k}.png"), 0)); c, e = own(root, r, k, cal)
    a, b = (size_of(tiles(p, x, pic, 44 if x is not c else 20)) for x in (D.calib(r, k), c)); return r, k, dict(shipped=a.tolist(), own=b.tolist(), not_a_turn_px=e)


if __name__ == "__main__":
    cv2.setNumThreads(1); root, mode = sys.argv[1:3]; D = at(root); M, L, C = facts(root); ok = lambda c, k: M[c["name"]][str(k)] and M[c["name"]][str(k)]["agree"] >= 18
    if mode == "fit":
        p = road_points(D.work); res = {}
        for k in (1, 2, 3, 4):
            day = [c["name"] for c in C if c["light"] == "day" and "09" <= c["start"][:2] <= "13" and ok(c, k)]; day = day[:: max(1, len(day) // 25)]; night = [c["name"] for c in C if c["light"] != "day" and ok(c, k)]; A, N = (median_picture(root, k, x) for x in (day, night))
            for n, x in (("day", A), ("night", N)): cv2.imwrite(str(D.work / f"median_cam{k}_{n}.png"), np.clip(x / np.percentile(x, 99) * 255, 0, 255).astype(np.uint8))
            cal = D.calib(REF, k); V = dict(day=painted(A), night=painted(N)); P, z = check(p, cal, (V["day"] + V["night"]) / 2, V); fixed = change(*cal, P); q = lambda x: f"{np.median(x):.1f} (90% {np.percentile(x, 90):.1f}, {len(x)} tiles)" if len(x) else "none"
            print(f"camera {k}: {len(day)} day and {len(night)} night pictures, correction: turn {np.degrees(P[:3]).round(2)} deg, move {P[3:6].round(2)} m, focal {100 * P[6]:+.2f}%")
            for n, e in z.items(): print(f"   {n:5s} px, median: shipped {q(e['shipped'])}, corrected {q(e['corrected'])}, on blocks left out {q(e['left_out'])}", flush=True)
            res[k] = dict(K=fixed[0].tolist(), R=fixed[1].tolist(), t=fixed[2].tolist(), px={n: {c: np.array(v).tolist() for c, v in e.items()} for n, e in z.items()})
        json.dump(res, open(D.work / "cameras.json", "w"))
    if mode == "test":
        cal = json.load(open(D.work / "cameras.json")); day = [c for c in C if c["light"] == "day"]; S = day[::8] + [c for c in C if c["light"] != "day"]
        with ProcessPoolExecutor(4) as ex: R_ = [x for x in ex.map(test, [(root, c["name"], k, [cal[str(k)][q] for q in "KRt"]) for c in S for k in (1, 2, 3, 4)], chunksize=2)]
        json.dump([x for x in R_ if x[2]], open(D.work / "cameras_test.json", "w")); light = {c["name"]: c["light"] for c in C}
        for name, sel in (("day", ("day",)), ("dusk and night", ("dusk", "night"))):
            for k in (1, 2, 3, 4):
                x = [v for r, c, v in R_ if c == k and v and light[r] in sel and len(v["shipped"]) >= 4 and len(v["own"]) >= 4]
                if x: a, b = (np.array([np.median(v[q]) for v in x]) for q in ("shipped", "own")); print(f"{name}, camera {k}: {len(x)} recordings | median tile error per recording, px: shipped {np.median(a):.1f} (worst {a.max():.1f}), own calibration {np.median(b):.1f} (worst {b.max():.1f}) | picture turn against a pure rotation {np.median([v['not_a_turn_px'] for v in x]):.2f} px")

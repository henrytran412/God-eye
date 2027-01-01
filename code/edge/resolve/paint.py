"""Sideways check of two LiDARs by road paint: the brightness of the road, pooled over many recordings. No labels.

Needs work/lidars.json (each recording's small motion since the reference).

  python paint.py <RESOLVE folder> [every n-th recording]     -> work/paint.npz (brightness relief; count, brightness and height sums), work/paint.json and a table
"""
import json
import os
os.environ.setdefault("OMP_NUM_THREADS", "1")
import sys
from concurrent.futures import ProcessPoolExecutor

import cv2
import numpy as np
from scipy.optimize import minimize
from scipy.spatial import cKDTree
from scipy.spatial.transform import Rotation

from data import at
from lidars import CENTRE, REF

cv2.setNumThreads(1)
M, HALF = 0.05, 45                                 # cell and half width of the map, metres


def one(job):
    """Per Ouster the road cells it filled, with count and sums of brightness and height, in the reference recording's fused frame."""
    root, r, move = job; D = at(root); A = {x: np.array(D.state(x)["t128_128b_matrix"]) for x in (r, REF)}; out = []
    for l in ("ouster128b", "ouster128", "ouster64b", "ouster64"):
        z = np.load(D.work / "still" / f"{r}_{l}.npz"); p, i = z["p"].astype(float), z["i"].astype(float); B = l[-1] == "b"; T = np.array(move["ouster128b" if B else "ouster128"])
        T = T if B else T @ A[REF] @ np.linalg.inv(A[r]); p = p @ T[:3, :3].T + T[:3, 3]; k = np.hypot(*(p[:, :2] - CENTRE).T) < HALF; p, i = p[k], i[k]
        c = np.linalg.lstsq(np.c_[p[:, :2], np.ones(len(p))], p[:, 2], rcond=None)[0]
        for _ in range(20): e = p[:, 2] - np.c_[p[:, :2], np.ones(len(p))] @ c; w = np.where(e > .1, .02, np.where(e < -.3, 0, 1.)); c = np.linalg.lstsq(np.c_[p[:, :2], np.ones(len(p))] * w[:, None], p[:, 2] * w, rcond=None)[0]
        k = abs(p[:, 2] - np.c_[p[:, :2], np.ones(len(p))] @ c) < 0.25; p, i = p[k], np.log1p(i[k]); n = int(2 * HALF / M); u = ((p[:, :2] - CENTRE + HALF) / M).astype(int).clip(0, n - 1); g = u[:, 0] * n + u[:, 1]
        c, v = np.unique(g, return_inverse=True); out.append((c, np.bincount(v), np.bincount(v, i), np.bincount(v, p[:, 2])))
    return out


def pool(P, i):
    """Sums of brightness, count and height over recordings for LiDAR i, as maps."""
    n = int(2 * HALF / M); N, S, Z = (np.zeros(n * n, np.float32) for _ in range(3))
    for p in P: c, a, b, z = p[i]; N[c] += a; S[c] += b; Z[c] += z
    return S.reshape(n, n), N.reshape(n, n), Z.reshape(n, n)


def relief(S, N):
    """Brightness against its surroundings: paint is positive, asphalt near zero, unseen cells zero."""
    b = lambda x, s: cv2.GaussianBlur(x, (0, 0), s); seen = b(N, 1.5) > 0.02; f = b(S, 1.5) / np.maximum(b(N, 1.5), 1e-6); g = b(S, 24) / np.maximum(b(N, 24), 1e-6)
    return np.where(seen, np.clip(f - g, -0.5, 1.0), 0).astype(np.float32), seen


def points(z, l):
    """Measured cells only: x, y, z, relief. Between its rings a LiDAR has seen nothing."""
    S, N, Z = (z[f"{l}_{k}"] for k in "SNZ"); i, j = np.nonzero(N); return np.c_[CENTRE[0] - HALF + (i + .5) * M, CENTRE[1] - HALF + (j + .5) * M, Z[i, j] / N[i, j], relief(S, N)[0][i, j]]


def sample(m, row, col):
    """Bilinear values of map m at any number of points (remap takes at most 32,767 a row, so they are folded)."""
    n = len(row); k = -(-n // 1000) * 1000; f = lambda q: np.pad(q, (0, k - n), constant_values=-9).astype(np.float32).reshape(-1, 1000)
    return cv2.remap(m, f(col), f(row), cv2.INTER_LINEAR, borderValue=0).ravel()[:n]


def agree(p, v, near, w, x):
    """Correlation of the brightness of points p, moved by x = (dx, dy, yaw) about the middle, with the other LiDAR's map."""
    c, s = np.cos(x[2]), np.sin(x[2]); u, t = p[:, 0], p[:, 1]; i, j = (c * u - s * t + x[0] + HALF) / M - .5, (s * u + c * t + x[1] + HALF) / M - .5
    k = sample(w, i, j) > .5
    if k.sum() < 300: return 0.
    a, b = v[k] - v[k].mean(), sample(near, i[k], j[k]); b = b - b.mean(); return float((a * b).sum() / np.sqrt((a * a).sum() * (b * b).sum() + 1e-9))


def rigid(P, S, N):
    """Shift and turn that lay one LiDAR's paint on the other's."""
    f, _ = relief(S, N); b = lambda x: cv2.GaussianBlur(x, (0, 0), 1.2); w = (b((N > 0).astype(np.float32)) > .12).astype(np.float32); p, v = P[:, :2] - CENTRE, P[:, 3]; best = (-1, None)
    for yaw in np.radians(np.arange(-1, 1.01, .5)):
        for dx in np.arange(-1, 1.01, .1):
            for dy in np.arange(-1, 1.01, .1): best = max(best, (agree(p[::3], v[::3], f, w, (dx, dy, yaw)), (dx, dy, yaw)))
    z = minimize(lambda x: -agree(p, v, f, w, x * [1, 1, .03]), np.array(best[1]) / [1, 1, .03], method="Nelder-Mead", options=dict(initial_simplex=np.array(best[1]) / [1, 1, .03] + np.r_[np.zeros((1, 3)), np.eye(3) * .08], xatol=1e-4, fatol=1e-6))
    return z.x * [1, 1, .03], -z.fun, lambda m: minimize(lambda x: -agree(p[m], v[m], f, w, x * [1, 1, .03]), z.x, method="Nelder-Mead", options=dict(initial_simplex=z.x + np.r_[np.zeros((1, 3)), np.eye(3) * .05], xatol=1e-4, fatol=1e-6)).x * [1, 1, .03]


if __name__ == "__main__":
    rng = np.random.default_rng(0); n = int(2 * HALF / M); g = cv2.GaussianBlur((rng.random((n, n)) > .999).astype(np.float32), (0, 0), 4); g /= g.max(); i, j = rng.integers(300, n - 300, (2, 30000))         # self-check: a known shift and turn come back
    q = np.c_[(i + .5) * M - HALF, (j + .5) * M - HALF]; x = np.array([.3, -.2, .004]); c, s_ = np.cos(x[2]), np.sin(x[2]); q = (q - x[:2]) @ np.array([[c, -s_], [s_, c]]); one_ = np.ones_like(g); assert np.abs(rigid(np.c_[q + CENTRE, q[:, 0] * 0, relief(g, one_)[0][i, j]], g, one_)[0] - x).max() < .01
    root = sys.argv[1]; D = at(root); L = json.load(open(D.work / "lidars.json")); R = sorted(L)[:: int(sys.argv[2]) if len(sys.argv) > 2 else 1]
    J = [(root, r, {l: L[r][f"{l} since the reference"]["T"] for l in ("ouster128b", "ouster128")}) for r in R]
    if not (D.work / "paint.npz").exists():
        with ProcessPoolExecutor(4) as ex: P = list(ex.map(one, J, chunksize=2))
        names = ("ouster128b", "ouster128", "ouster64b", "ouster64"); Q = {l: pool(P, i) for i, l in enumerate(names)}; maps = {l: relief(q[0], q[1]) for l, q in Q.items()}
        np.savez_compressed(D.work / "paint.npz", **{l: m for l, (m, _) in maps.items()}, **{f"{l}_{k}": v for l, q in Q.items() for k, v in zip("SNZ", q)}); print(len(R), "recordings pooled")
    z = np.load(D.work / "paint.npz"); res = {}
    for a, b in (("ouster128", "ouster128b"), ("ouster64b", "ouster128b"), ("ouster64", "ouster128")):
        P = points(z, a); x, score, part = rigid(P, z[f"{b}_S"], z[f"{b}_N"]); ang = np.arctan2(P[:, 1] - CENTRE[1], P[:, 0] - CENTRE[0]); far = np.hypot(*(P[:, :2] - CENTRE).T)
        halves = [part(m) for m in (np.cos(2 * ang) > 0, np.sin(2 * ang) > 0, rng.random(len(P)) < .5, rng.random(len(P)) < .5)]; c, s = np.cos(x[2]), np.sin(x[2]); T = np.eye(4); T[:2, :2] = [[c, -s], [s, c]]; T[:2, 3] = CENTRE + x[:2] - T[:2, :2] @ CENTRE
        A = points(z, b); tree = cKDTree(A[:, :2])
        def heights(T):                            # height of a's road above b's, where both measured within 15 cm
            q = P[:, :3] @ T[:3, :3].T + T[:3, 3]; d, j = tree.query(q[:, :2], distance_upper_bound=.15); k = np.isfinite(d); return q[k], q[k, 2] - A[j[k], 2], far[k]
        q, e, _ = heights(T); G = np.c_[q[:, :2] - CENTRE, np.ones(len(q))]; w = np.ones(len(q))
        for _ in range(20): g = np.linalg.lstsq(G * w[:, None], e * w, rcond=None)[0]; r_ = e - G @ g; w = 1 / (1 + (r_ / .02) ** 2)
        L = np.eye(4); L[:3, :3] = Rotation.from_rotvec([-g[1], g[0], 0]).as_matrix(); ctr = np.r_[CENTRE, np.median(q[:, 2])]; L[:3, 3] = ctr - L[:3, :3] @ ctr - [0, 0, g[2]]; T2 = L @ T
        side = lambda lo, hi: part((far >= lo) & (far < hi)) if ((far >= lo) & (far < hi)).sum() > 3000 else None; rows = []
        for lo, hi in ((0, 15), (15, 25), (25, 35), (35, 45)):
            m = (far >= lo) & (far < hi); old = P[m, :2] @ T[:2, :2].T + T[:2, 3] - P[m, :2]; h0, h1 = (np.abs(v[1][(v[2] >= lo) & (v[2] < hi)]) for v in (heights(np.eye(4)), heights(T2))); y = side(lo, hi)
            left = np.nan
            if y is not None: cc, ss = np.cos(y[2]), np.sin(y[2]); mv = (P[m, :2] - CENTRE) @ np.array([[cc, ss], [-ss, cc]]) + y[:2] + CENTRE; left = np.median(np.linalg.norm(mv - (P[m, :2] + old), axis=1))
            rows.append((lo, hi, 100 * np.median(np.linalg.norm(old, axis=1)), 100 * left, 100 * np.median(h0) if len(h0) > 50 else np.nan, 100 * np.median(h1) if len(h1) > 50 else np.nan, len(h1)))
        res[f"{a} on {b}"] = dict(T=T2.tolist(), x=x.tolist(), score=score, halves=np.array(halves).tolist(), by_distance=rows); sp = np.array(halves)
        print(f"{a} on {b}: needs x {100*x[0]:+.0f} cm, y {100*x[1]:+.0f} cm, turn {np.degrees(x[2]):+.2f} deg, tilt {np.degrees(np.hypot(g[0], g[1])):.2f} deg, height {-100*g[2]:+.1f} cm about the middle of the junction; correlation {score:.2f}; four halves spread {100*np.ptp(sp[:,0])/2:.0f} cm, {100*np.ptp(sp[:,1])/2:.0f} cm, {np.degrees(np.ptp(sp[:,2]))/2:.2f} deg")
        for r in rows: print("   %2d-%2d m: sideways error shipped %.0f cm, left after the fit %.0f cm | height shipped %.1f cm, left %.1f cm (cells %d)" % r)
    P = points(z, "ouster64"); x = rigid(P, z["ouster64b_S"], z["ouster64b_N"])[0]; T = {k: np.array(v["T"]) for k, v in res.items()}; chain = np.linalg.inv(T["ouster64b on ouster128b"]) @ T["ouster128 on ouster128b"] @ T["ouster64 on ouster128"]
    res["ouster64 on ouster64b"] = dict(T=chain.tolist(), direct=x.tolist()); print("ouster64 on ouster64b, by way of the two 128s (the pair itself shares too few cells for heights):")
    for d in (10, 20, 30, 40):
        a = np.linspace(0, 2 * np.pi, 24, endpoint=False); p = d * np.c_[np.cos(a), np.sin(a)]; c, s = np.cos(x[2]), np.sin(x[2]); q = (p + CENTRE) @ chain[:2, :2].T + chain[:2, 2] * -5.5 + chain[:2, 3]
        print(f"   {d} m: shipped off by {100 * np.median(np.linalg.norm(q - p - CENTRE, axis=1)):.0f} cm; the pair's own paint disagrees with this route by {100 * np.median(np.linalg.norm(q - CENTRE - p @ np.array([[c, s], [-s, c]]) - x[:2], axis=1)):.0f} cm")
    json.dump(res, open(D.work / "paint.json", "w"))

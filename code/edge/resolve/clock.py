"""Clock gap between cameras and LiDARs from moving vehicles. No labels.

A vehicle's LiDAR returns, projected, are compared with its box in the picture. A time error moves every vehicle along
its own motion; a calibration error moves all of them the same way; so both are fitted together.

  python clock.py <RESOLVE folder> pairs     -> work/clock_pairs.npz, one row per vehicle, scan and picture
  python clock.py <RESOLVE folder> fit       -> work/clock.json: the gap at any time, and how exact it is
"""
import json
import os
os.environ.setdefault("OMP_NUM_THREADS", "1")
import pickle
import sys
from concurrent.futures import ProcessPoolExecutor

import numpy as np

from data import at, stamp

LIDARS = ("ouster128b", "ouster128")
CAL = None


def box(p, K, R, t):
    """Outline (x1, y1, x2, y2) of projected points, or None behind the camera or off the picture."""
    q = p @ R.T + t
    if q[:, 2].min() < 3: return None
    uv = q @ K.T; uv = uv[:, :2] / uv[:, 2:]; lo, hi = np.percentile(uv, [2, 98], axis=0)
    return None if lo[0] < 15 or hi[0] > 1905 or lo[1] < 15 or hi[1] > 1065 else np.r_[lo, hi]


def one(job):
    global CAL
    root, r, k = job; D = at(root); CAL = CAL or json.load(open(D.work / "calibration.json")); cal = CAL[r]; rows = []
    if str(k) not in cal: return r, np.zeros((0, 13))
    K, R, t = (np.array(cal[str(k)][q]) for q in "KRt"); fix = np.array(cal["ouster128"]); c = D.calib_names(r, k); g0 = float(np.median(c[:, 0] - c[:, 1]))
    B = {stamp(n): np.array(b).reshape(-1, 6) for n, b in json.load(open(D.work / "boxes2d" / f"{r}_cam{k}.json")).items()}; T = pickle.load(open(D.work / "tracks" / f"{r}.pkl", "rb"))
    for a, lidar in enumerate(LIDARS):
        put = (lambda p: p) if a == 0 else (lambda p: p @ fix[:3, :3].T + fix[:3, 3]); o3 = np.array(cal["origin"][lidar])
        for n, tr in enumerate(T[lidar]["tracks"]):
            O = [box(put(p.astype(float)), K, R, t) for p in tr["pts"]]; ok = np.array([o is not None for o in O])
            for tc, b in B.items():
                x = tc - g0; i = np.searchsorted(tr["t"], x)
                if not len(b) or i == 0 or i == len(tr["t"]) or not (ok[i - 1] and ok[i]) or tr["t"][i] - tr["t"][i - 1] > 0.25: continue
                dt = tr["t"][i] - tr["t"][i - 1]; w = (x - tr["t"][i - 1]) / dt; o = O[i - 1] * (1 - w) + O[i] * w; cen = lambda q: np.array([(q[0] + q[2]) / 2, (q[1] + q[3]) / 2])
                v = (cen(O[min(i + 1, len(O) - 1)] if ok[min(i + 1, len(O) - 1)] else O[i]) - cen(O[i - 1])) / ((tr["t"][min(i + 1, len(O) - 1)] if ok[min(i + 1, len(O) - 1)] else tr["t"][i]) - tr["t"][i - 1])
                lo, hi = np.maximum(b[:, :2], o[:2]), np.minimum(b[:, 2:4], o[2:]); s = np.prod(np.maximum(hi - lo, 0), 1); iou = s / (np.prod(b[:, 2:4] - b[:, :2], 1) + np.prod(o[2:] - o[:2]) - s); j = int(iou.argmax())
                if iou[j] < 0.35 or (iou > 0.2).sum() > 1 or b[j, 0] < 8 or b[j, 2] > 1912 or b[j, 3] > 1072: continue
                e = cen(b[j]) - cen(o); p = tr["xy"][i] - o3[:2]; rows.append([a, k, n, tc, g0, *e, *v, np.arctan2(p[1], p[0]), np.hypot(*p), b[j, 2] - b[j, 0], iou[j]])
    return r, np.array(rows).reshape(-1, 13)


COL = dict(lidar=0, cam=1, track=2, tc=3, g0=4, eu=5, ev=6, vu=7, vv=8, az=9, rng=10, wide=11, iou=12)


def solve(M, when, iters=25, prior=None):
    """Time corrections (s) from e = offset - v * correction, where correction = when @ x. Every camera and LiDAR pair also gets
    a pixel offset (a LiDAR sees one side of a car). Large misfits lose weight, and a vehicle counts once, however many
    pictures show it. prior: rows and goals that hold x, in units of their own uncertainty."""
    grp = np.unique(M[:, 0] * 10 + M[:, 1], return_inverse=True)[1]; n, m, N = when.shape[1], grp.max() + 1, len(M); A = np.zeros((2 * N, n + 2 * m)); i = np.arange(N); y = np.r_[M[:, 5], M[:, 6]]
    A[:N, :n], A[N:, :n] = -M[:, 7:8] * when, -M[:, 8:9] * when; A[i, n + grp] = 1; A[N + i, n + m + grp] = 1; car = M[:, 13].astype(int); base = np.tile(np.sqrt(1 / np.bincount(car)[car]), 2); w, s = base.copy(), 10.0
    P, g = prior if prior else (np.zeros((0, n)), np.zeros(0)); P = np.c_[P, np.zeros((len(P), 2 * m))]
    for _ in range(iters):
        B = A * (w ** 2 / s ** 2)[:, None]; x = np.linalg.solve(B.T @ A + P.T @ P + 1e-9 * np.eye(n + 2 * m), B.T @ y + P.T @ g); r = (y - A @ x).reshape(2, N); e = np.hypot(*r); s = max(1.2 * np.median(e), 1); z = (e < 6 * s) / np.maximum(e / (1.5 * s), 1); w = base * np.sqrt(np.r_[z, z])
    return x[:n], x[n:].reshape(2, m).T, r.T


def model(D, M, rec):
    """Gap = value of the day + drift within the day + a fixed part per camera and LiDAR. Returns it for every recording."""
    C = {c["name"]: c for c in json.load(open(D.work / "catalogue.json"))}; R = sorted(C); t = np.array([D.times(r, "128_128b")[0] for r in R]); day = np.array([C[r]["day"] for r in R]); U = sorted(set(day)); start = np.array([t[day == u].min() for u in U]); di = np.searchsorted(U, day); pair = np.array([(a, k) for k in (1, 2, 3, 4) for a in (0, 1)])
    row = {r: i for i, r in enumerate(R)}; ri = np.array([row[r] for r in rec]); nd = len(U); n = nd + 1 + len(pair); hours = (t - start[di]) / 3600; first = np.array([D.calib_names(r, 1) for r in [R[np.flatnonzero(day == u)[0]] for u in U]], object)
    guess = np.array([np.median([np.median(np.diff(D.calib_names(r, k), axis=1)) * -1 for r in np.array(R)[day == u] for k in (1, 2, 3, 4)]) for u in U])          # from file names, good to about 0.1 s
    def rows(ri, a, k): X = np.zeros((len(ri), n)); X[np.arange(len(ri)), di[ri]] = 1; X[:, nd] = hours[ri]; X[np.arange(len(ri)), nd + 1 + [(int(p), int(q)) for p, q in pair].index((a, k))] = 1; return X
    X = np.concatenate([rows(np.array([i]), int(m[0]), int(m[1])) for i, m in zip(ri, M)]); M = M.copy(); ref = guess[di[ri]]; M[:, 5:7] += M[:, 7:9] * (ref - M[:, 4])[:, None]          # errors against the day's guess
    P, g = [], []                                  # what is known beforehand: the clock runs away by about 0.685 s a day, give or take 25 ms per day; it was set once, near 21 November
    for j in range(nd - 1):
        dt = (start[j + 1] - start[j]) / 86400
        if guess[j + 1] < guess[j]: continue
        q = np.zeros(n); q[j + 1], q[j] = 1, -1; sd = .025 * np.sqrt(dt); P.append(q / sd); g.append((.685 * dt - (guess[j + 1] - guess[j])) / sd)
    q = np.zeros(n); q[nd] = 1 / .005; P.append(q); g.append(.0285 / .005)                                   # drift within a day, s per hour
    for p in range(len(pair)): q = np.zeros(n); q[nd + 1 + p] = 1 / .03; P.append(q); g.append(0)          # the fixed parts are small
    prior = np.array(P), np.array(g); x, off, e = solve(M, X, prior=prior); gap = lambda x: np.array([[[guess[di[i]] + (rows(np.array([i]), a, k) @ x)[0] for a in (0, 1)] for k in (1, 2, 3, 4)] for i in range(len(R))])
    return R, day, gap, x, off, e, lambda keep: solve(M[keep], X[keep], prior=prior)[0], M, ri, X, nd, prior


if __name__ == "__main__":
    rng = np.random.default_rng(0); F = np.zeros((400, 14)); F[:, 13] = np.arange(400); F[:, 7:9] = rng.normal(0, 400, (400, 2)); q = np.eye(2)[np.repeat([0, 1], 200)]; F[:, 5:7] = [6, -3] - F[:, 7:9] * (q @ [.031, -.02])[:, None] + rng.normal(0, 4, (400, 2))
    assert np.abs(solve(F, q)[0] - [.031, -.02]).max() < .002          # self-check: two known gaps come back
    root, mode = sys.argv[1:3]; D = at(root); R = [c["name"] for c in json.load(open(D.work / "catalogue.json"))]
    if mode == "pairs":
        J = [(root, r, k) for r in R for k in (1, 2, 3, 4) if (D.work / "boxes2d" / f"{r}_cam{k}.json").exists()]
        with ProcessPoolExecutor(4) as ex: P = list(ex.map(one, J, chunksize=8))
        np.savez(D.work / "clock_pairs.npz", rec=np.concatenate([[r] * len(m) for r, m in P]), m=np.concatenate([m for _, m in P])); print(len(J), "recording-camera pairs,", sum(len(m) for _, m in P), "rows")
    if mode == "fit":
        z = np.load(D.work / "clock_pairs.npz"); M, rec = z["m"], z["rec"]; car = np.unique([f"{r} {int(m[0])} {int(m[1])} {int(m[2])}" for r, m in zip(rec, M)], return_inverse=True)[1]; M = np.c_[M, car]; names, day, gap, x, off, e, again, M2, ri, X, nd, PRIOR = model(D, M, rec); G = gap(x)
        half = []                                  # how exact: two fits on separate vehicles. Half their difference is the error of the full fit
        for _ in range(8): h = rng.random(car.max() + 1)[car] < .5; half.append((gap(again(h)) - gap(again(~h))) / 2)
        half = np.array(half); err = np.sqrt((half ** 2).mean(0)); seen = np.array([[len(set(car[(rec == r) & (M[:, 1] == k)])) for k in (1, 2, 3, 4)] for r in names]); use = np.array([k for k in range(4) if seen[:, k].sum()])
        out = {r: {str(k + 1): dict(gap=float(G[i, k, 0 if k in (1, 3) else 1]), gap_both=float(G[i, k].mean()), error=float(err[i, k].mean())) for k in range(4)} for i, r in enumerate(names)}; json.dump(out, open(D.work / "clock.json", "w"))
        print(f"{len(M)} rows, {car.max() + 1} vehicle views, {len(set(rec))} recordings, cameras {(use + 1).tolist()} | drift within a day {1e3 * x[nd]:.1f} ms an hour | fixed parts, ms (camera: 128b, 128): " + ", ".join(f"{k + 1}: {1e3 * x[nd + 1 + 2 * k]:+.0f} {1e3 * x[nd + 2 + 2 * k]:+.0f}" for k in use))
        q = err[:, use].mean((1, 2)); print(f"error of the gap by split halves: median {1e3 * np.median(q):.0f} ms, 90% {1e3 * np.percentile(q, 90):.0f} ms, worst {1e3 * q.max():.0f} ms; recordings under 20 ms: {(q < .02).sum()} of {len(q)}"); n = seen.sum(1); own = []
        for i in np.flatnonzero(n >= 6):           # a second look: what one recording alone says against the model made without it
            k = ri == i; x1, o1, _ = solve(M2[~k], X[~k], prior=PRIOR); v, m = M2[k, 7:9], M2[k]; pairs = [(int(a), int(c)) for a, c in np.unique(M2[~k, :2], axis=0)]; r = m[:, 5:7] - o1[[pairs.index((int(a), int(c))) for a, c in m[:, :2]]] + v * (X[k] @ x1)[:, None]; dt = np.zeros(1); w = np.ones(len(m)) / np.bincount(m[:, 13].astype(int))[m[:, 13].astype(int)]; u = w
            for _ in range(20): dt = -(u[:, None] * r * v).sum() / (u[:, None] * v * v).sum(); q_ = np.hypot(*(r + v * dt).T); u = w / np.maximum(q_ / max(1.8 * np.median(q_), 1), 1)
            own.append((abs(dt), (day == day[i]).sum() > 1))
        own = np.array(own)
        for f, t in ((1, "days with another recording"), (0, "days with this recording only, so the line between days")):
            q = own[own[:, 1] == f, 0]
            if len(q) > 3: print(f"one recording's own vehicles against the model made without it, {t}: median {1e3 * np.median(q):.0f} ms, 90% {1e3 * np.percentile(q, 90):.0f} ms ({len(q)} recordings with 6 or more vehicles)")
        N_ = {r: np.array([np.median(np.subtract(*D.calib_names(r, k).T)) for k in (1, 2, 3, 4)]) for r in names}; d = np.abs(np.array([[N_[r][k] - G[i, k].mean() for k in use] for i, r in enumerate(names)])); print(f"gap by calibration file names against this fit: median {1e3 * np.median(d):.0f} ms, 90% {1e3 * np.percentile(d, 90):.0f} ms, worst {1e3 * d.max():.0f} ms")
        one_day = [np.ptp(G[day == u][:, use[0], 0]) for u in sorted(set(day)) if (day == u).sum() > 1]; print(f"change of the gap within one day: up to {1e3 * max(one_day):.0f} ms, over 20 ms on {sum(q > .02 for q in one_day)} of {len(one_day)} days with two or more recordings")

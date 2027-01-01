"""How many different vehicles does a test set hold? Counted from tracks, without labels, for the size of gain it can show.

Driving vehicles: the moving tracks of both 128-beam LiDARs (tracks.py), joined where they run together or one continues the
other. Waiting vehicles: car-sized still groups on the driving area that the shared empty-road map (empty.npz) does not hold.
Only vehicles within RADIUS of the middle of the junction that touch the camera's picture count.

  python vehicles.py <RESOLVE folder> [camera]     -> work/vehicles_cam<k>.json
"""
import json
import os
os.environ.setdefault("OMP_NUM_THREADS", "1")
import pickle
import sys

import numpy as np
from sklearn.cluster import DBSCAN

from data import at
from empty import HALF, LOW, N, NZ, V
from lidars import CENTRE

RADIUS, JOIN = 50.0, 3.0
AWAY = ("rosbag2_2025_10_17-09_29_02", "rosbag2_2025_10_17-09_29_32")      # the open recording, and the next one with the same cars


def seen(p, K, R, t):
    """Points of vehicle height that fall into the picture, a little over the edge allowed."""
    q = p @ R.T + t; uv = q @ K.T; uv = uv[:, :2] / np.maximum(uv[:, 2:], 1e-6); return (q[:, 2] > 3) & (uv[:, 0] > -60) & (uv[:, 0] < 1980) & (uv[:, 1] > -60) & (uv[:, 1] < 1140)


def joined(T):
    """Number of vehicles behind tracks (t, xy, v): two are one where they overlap in time within JOIN, or one picks up where the other ends."""
    g = list(range(len(T)))
    def root(i):
        while g[i] != i: i = g[i]
        return i
    for i, a in enumerate(T):
        for j, b in enumerate(T[:i]):
            lo, hi = max(a[0][0], b[0][0]), min(a[0][-1], b[0][-1])
            if hi > lo: s = np.linspace(lo, hi, 8); d = np.median(np.hypot(*(np.interp(s, a[0], a[1][:, c]) - np.interp(s, b[0], b[1][:, c]) for c in (0, 1))))
            else: f, l = (a, b) if a[0][-1] <= b[0][0] else (b, a); dt = l[0][0] - f[0][-1]; d = np.hypot(*(f[1][-1] + f[2][-1] * dt - l[1][0])) if dt < 2 else 99
            if d < JOIN: g[root(i)] = root(j)
    return [root(i) for i in range(len(T))]


def main(root, k):
    D = at(root); C, cal = (json.load(open(D.work / f"{n}.json")) for n in ("catalogue", "calibration")); m = np.load(D.work / "empty.npz"); bg = np.unpackbits(m["background"], count=N * N * NZ).reshape(N, N, NZ).astype(bool); road, lane = m["road"], m["lanes"]; out = {}
    for c in C:
        r = c["name"]; K, R, t = (np.array(cal[r][str(k)][q]) for q in "KRt"); M, fix = np.array(cal[r]["to_reference"]), np.array(cal[r]["ouster128"]); tr = pickle.load(open(D.work / "tracks" / f"{r}.pkl", "rb")); T, still = [], []
        for l in ("ouster128b", "ouster128"):
            A = np.eye(4) if l[-1] == "b" else fix; mv = lambda p, A=A: p @ A[:3, :3].T + A[:3, 3]
            for x in tr[l]["tracks"]:
                xy = np.c_[x["xy"], np.full(len(x["xy"]), -4.5)]; p = mv(xy); ok = seen(p, K, R, t) & (np.hypot(*(p[:, :2] - CENTRE).T) < RADIUS)
                if ok.sum() >= 5: T.append((x["t"][ok], p[ok, :2], x["v"][ok]))
            s = np.load(D.work / "still" / f"{r}_{l}.npz")["p"].astype(float); p = mv(s); q = p @ M[:3, :3].T + M[:3, 3]; i = np.floor((q - [*(CENTRE - HALF), LOW]) / V).astype(int); g = np.floor(q[:, :2] - CENTRE + HALF).astype(int).clip(0, 2 * HALF - 1); ok = ((i >= 0) & (i < (N, N, NZ))).all(1)
            h = q[:, 2] - road[g[:, 0], g[:, 1]]; ok[ok] &= ~bg[tuple(i[ok].T)]; ok &= lane[g[:, 0], g[:, 1]] & (h > .3) & (h < 2.6) & seen(p, K, R, t) & (np.hypot(*(p[:, :2] - CENTRE).T) < RADIUS); still.append(p[ok])
        P = np.concatenate(still); w = 0
        if len(P) >= 10:
            l = DBSCAN(eps=.8, min_samples=5).fit_predict(P)
            for n in range(l.max() + 1):           # an unsplit row of waiting cars counts by its length
                x = P[l == n]; e = np.ptp(x[:, :2] @ np.linalg.svd(x[:, :2] - x[:, :2].mean(0), full_matrices=False)[2].T, axis=0)
                if len(x) >= 10 and e[0] > 1.2 and np.ptp(x[:, 2]) > .4: w += max(1, round(e[0] / 7))
        out[r] = dict(driving=len(set(joined(T))), waiting=int(w), light=c["light"], seconds=c["seconds"], day=c["day"])
    json.dump(out, open(D.work / f"vehicles_cam{k}.json", "w")); sets = {"by day, 10 s or more": [r for r, v in out.items() if v["light"] == "day" and v["seconds"] >= 10 and r not in AWAY], "dusk and night": [r for r, v in out.items() if v["light"] != "day"], "the open recording": [AWAY[0]]}
    for name, R_ in sets.items():
        a = np.array([(out[r]["driving"], out[r]["waiting"]) for r in R_]); print(f"camera {k}, {name}: {len(R_)} recordings, {a[:, 0].sum()} driving + {a[:, 1].sum()} waiting = {a.sum()} vehicles; per recording median {np.median(a.sum(1)):.0f}, {(a.sum(1) == 0).sum()} without any")


if __name__ == "__main__":
    t = np.arange(0, 2, .1); line = lambda a, b, s: (t + s, np.c_[a + 10 * (t + s), b + 0 * t], np.tile([10., 0], (len(t), 1)))
    assert len(set(joined([line(0, 0, 0), line(.5, .5, 0), line(0, 0, 2.3), line(0, 8, 0)]))) == 2          # self-check: seen twice and picked up again is one vehicle, 8 m beside is another
    main(sys.argv[1], int(sys.argv[2]) if len(sys.argv) > 2 else 4)

"""LiDAR returns on the vehicles each camera sees, for the choice of a camera and LiDAR pair. No labels.

A vehicle is a YOLO box at least 20 px high, clear of the picture's edge and of bigger boxes in front. Its returns are the largest
group inside the box that stands 0.3-2.5 m above the road and is not background (work/empty.npz).

  python returns.py <RESOLVE folder> [cameras]
"""
import json
import os
os.environ.setdefault("OMP_NUM_THREADS", "1")
import sys

import numpy as np
from sklearn.cluster import DBSCAN

from data import at, stamp
from empty import HALF, LOW, N, NZ, V
from lidars import CENTRE

SETS = {"128 of its own mast": lambda k: ["ouster128b" if k in (2, 4) else "ouster128"], "128 across": lambda k: ["ouster128" if k in (2, 4) else "ouster128b"], "both 128": lambda k: ["ouster128b", "ouster128"], "64 of its own mast": lambda k: ["ouster64b" if k in (2, 4) else "ouster64"]}


def main(root, cams):
    D = at(root); cal, clock, C = (json.load(open(D.work / f"{n}.json")) for n in ("calibration", "clock", "catalogue")); m = np.load(D.work / "empty.npz"); bg = np.unpackbits(m["background"], count=N * N * NZ).reshape(N, N, NZ).astype(bool); road = m["road"]; rows = []
    for c in C[::3]:
        r = c["name"]; T, fix = np.array(cal[r]["to_reference"]), np.array(cal[r]["ouster128"])
        for k in cams:
            f = D.work / "boxes2d" / f"{r}_cam{k}.json"
            if str(k) not in cal[r] or not f.exists(): continue
            K, R, t = (np.array(cal[r][str(k)][q]) for q in "KRt"); B = list(json.load(open(f)).items())[1::6]; cache = {}
            for name, b in B:
                b = np.array(b).reshape(-1, 6); x = stamp(name) - clock[r][str(k)]["gap_both"]; P = {}
                for l in ("ouster128b", "ouster128", "ouster64b", "ouster64"):
                    ts = D.times(r, l); j = int(np.abs(ts - x).argmin()); p = D.cloud(r, l, D.names(r, l)[j])[:, :3].astype(float); p = p if l[-1] == "b" else p @ fix[:3, :3].T + fix[:3, 3]; q = p @ T[:3, :3].T + T[:3, 3]
                    i = np.floor((q - [*(CENTRE - HALF), LOW]) / V).astype(int); ok = ((i >= 0) & (i < (N, N, NZ))).all(1); g = np.floor(q[:, :2] - CENTRE + HALF).astype(int).clip(0, 2 * HALF - 1); h = q[:, 2] - road[g[:, 0], g[:, 1]]; ok[ok] &= ~bg[tuple(i[ok].T)]; ok &= (h > .3) & (h < 2.5); z = p[ok] @ R.T + t; f_ = z[:, 2] > 3; uv = z[f_] @ K.T; P[l] = np.c_[uv[:, :2] / uv[:, 2:], p[ok][f_]]
                for a, o in enumerate(b):
                    w, hgt = o[2] - o[0], o[3] - o[1]
                    if hgt < 20 or o[0] < 5 or o[2] > 1915 or o[3] > 1075: continue
                    lo, hi = np.maximum(b[:, :2], o[:2]), np.minimum(b[:, 2:4], o[2:4]); cover = np.prod(np.maximum(hi - lo, 0), 1) / (w * hgt); cover[a] = 0
                    if (cover[b[:, 3] > o[3]] > .3).any(): continue
                    row = [k, c["light"] != "day", hgt]
                    for s, pick in SETS.items():
                        q = np.concatenate([P[l] for l in pick(k)]); q = q[(q[:, 0] > o[0] + .05 * w) & (q[:, 0] < o[2] - .05 * w) & (q[:, 1] > o[1]) & (q[:, 1] < o[3]), 2:]; n = 0
                        if len(q) >= 2: y = DBSCAN(eps=1.2, min_samples=2).fit_predict(q); n = np.bincount(y[y >= 0]).max() if (y >= 0).any() else 0
                        row.append(n)
                    rows.append(row)
    A = np.array(rows, float); np.save(D.work / "returns.npy", A); print("returns per vehicle: median, and share with 5 or more")
    for k in cams:
        for lo, hi, name in ((20, 9999, "all"), (20, 50, "20-50 px high, far"), (50, 110, "50-110 px"), (110, 9999, "over 110 px, near")):
            x = A[(A[:, 0] == k) & (A[:, 2] >= lo) & (A[:, 2] < hi)]
            if len(x) > 20: print(f"camera {k}, {name:18s} {len(x):5d} sightings | " + " | ".join(f"{s}: {np.median(x[:, 3 + i]):.0f}, {(x[:, 3 + i] >= 5).mean():.0%}" for i, s in enumerate(SETS)))


if __name__ == "__main__":
    main(sys.argv[1], [int(k) for k in (sys.argv[2] if len(sys.argv) > 2 else "2,4").split(",")])

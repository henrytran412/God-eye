"""Label-free agreement check: do road returns sit on the estimated surface? The plane and
the estimates share a cloud, so this measures agreement, not held-out accuracy.

Compares v5's ground map and road_map with a plane fitted (median residual, three trims) to
the static low returns within 3 m, at random road spots. Positive = the estimate is too low.
"""
import argparse
import pickle

import numpy as np

import propose as R

ap = argparse.ArgumentParser(); ap.add_argument("config"); ap.add_argument("--bg", required=True)
a = ap.parse_args()
_, R.ds = R.dev.dev_dataset(a.config); R.bg = pickle.load(open(a.bg, "rb"))
rng, res = np.random.default_rng(0), {"v5": [], "road": []}
for i in range(30, 1620, 40):
    P = R.load(i)[0]; Q = P[R.background(P, i) & (P[:, 0] > 5) & (P[:, 2] < 3)]
    maps = {}
    R.T.CELL = 4.0; maps["v5"] = (R.T.ground_map(P), 4.0)
    maps["road"] = (R.road_map(P), 2.0)
    for c in Q[rng.choice(len(Q), 40)]:
        N = Q[np.hypot(*(Q[:, :2] - c[:2]).T) < 3]
        N = N[N[:, 2] < np.percentile(N[:, 2], 10) + 0.4]
        for _ in range(3):
            if len(N) < 30:
                break
            A = np.c_[N[:, :2] - c[:2], np.ones(len(N))]; k = np.linalg.lstsq(A, N[:, 2], rcond=None)[0]
            r = N[:, 2] - A @ k; N = N[np.abs(r) < 2.5 * max(np.median(np.abs(r)) * 1.48, 0.02)]
        if len(N) < 30 or np.hypot(*k[:2]) > 0.1:
            continue
        for m, (g, cell) in maps.items():
            R.T.CELL = cell; res[m].append(k[2] - R.T.ground_at(g, c[:2], np.nan))
for m, v in res.items():
    v = np.array(v); v = v[np.isfinite(v)]
    print(f"ROAD {m}: plane minus estimate, metres: median {np.median(v):+.3f}, p10 {np.percentile(v,10):+.3f}, p90 {np.percentile(v,90):+.3f}, n {len(v)}")

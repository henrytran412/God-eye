"""Moving vehicles in the LiDAR scans, without labels: returns off the still cells, grouped and linked over time.

  python tracks.py <RESOLVE folder>     -> work/tracks/<recording>.pkl: per LiDAR a list of dict(t, xy, v, pts)
Each 128-beam LiDAR is treated alone, because the two see a car at different moments of their turn.
"""
import json
import os
os.environ.setdefault("OMP_NUM_THREADS", "1")
import pathlib
import pickle
import sys
from concurrent.futures import ProcessPoolExecutor

import numpy as np
from scipy.spatial import cKDTree
from sklearn.cluster import DBSCAN

from data import Resolve, at

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / "jetson_patches" / "final"))
import geom


def road(p, centre=(-22, 0)):
    """Road height as a plane z = a x + b y + c through the lowest still points near the junction."""
    k = (np.hypot(p[:, 0] - centre[0], p[:, 1] - centre[1]) < 45) & (p[:, 2] < -3); q = p[k]; w = np.ones(len(q)); A = np.c_[q[:, :2], np.ones(len(q))]
    for _ in range(30):                            # the road is the lower envelope: points above it lose weight quickly
        c = np.linalg.lstsq(A * w[:, None], q[:, 2] * w, rcond=None)[0]; e = q[:, 2] - A @ c; w = np.where(e > 0.1, 0.02, np.where(e < -0.3, 0, 1.0))
    return c


def moving(clouds, t, s, centre=(-22, 0), reach=60):
    """Tracks of driving vehicles in one LiDAR's scans, and the road plane. s: the still points of the same recording."""
    tree, plane, C = cKDTree(s), road(s, centre), []
    for p in clouds:
        h = p[:, 2] - p[:, :2] @ plane[:2] - plane[2]; p = p[(h > 0.35) & (h < 3) & (np.hypot(p[:, 0] - centre[0], p[:, 1] - centre[1]) < reach)]; p = p[tree.query(p, distance_upper_bound=0.3)[0] > 0.29] if len(p) else p
        l = DBSCAN(eps=0.9, min_samples=5).fit_predict(p) if len(p) >= 5 else np.zeros(0, int); C.append([p[l == k] for k in range(l.max() + 1 if len(l) else 0)])
    C = [[c for c in cs if len(c) >= 12 and np.ptp(c[:, :2], 0).max() < 7.5] for cs in C]
    dets = [np.array([[*(c[:, :2].min(0) + c[:, :2].max(0)) / 2, .4, .4, 1] for c in cs]).reshape(-1, 5) for cs in C]; T = []
    for tr in geom.track(dets, t - t[0]):
        k = tr["det"] >= 0; X = tr["state"]; f = tr["frames"][k]
        if k.sum() < 6 or np.hypot(*X[:, 2:].T).max() < 3 or np.hypot(*(X[-1, :2] - X[0, :2])) < 4: continue
        T.append(dict(t=t[f], xy=X[k, :2], v=X[k, 2:], pts=[C[a][b].astype(np.float32) for a, b in zip(f, tr["det"][k])]))
    return dict(tracks=T, road=plane)


def one(job):
    root, r = job; D = at(root); out = D.work / "tracks" / f"{r}.pkl"
    if out.exists(): return
    res = {l: moving((D.cloud(r, l, x)[:, :3].astype(float) for x in D.names(r, l)), D.times(r, l), np.load(D.work / "still" / f"{r}_{l}.npz")["p"].astype(float)) for l in ("ouster128b", "ouster128")}
    part = out.with_suffix(".part"); pickle.dump(res, open(part, "wb")); os.replace(part, out)


if __name__ == "__main__":
    root = sys.argv[1]; D = Resolve(root); (D.work / "tracks").mkdir(exist_ok=True); R = [c["name"] for c in json.load(open(D.work / "catalogue.json")) if D.here(c["name"])]
    with ProcessPoolExecutor(4) as ex: list(ex.map(one, [(root, r) for r in R], chunksize=2))
    n = {l: [len(pickle.load(open(D.work / "tracks" / f"{r}.pkl", "rb"))[l]["tracks"]) for r in R] for l in ("ouster128b", "ouster128")}
    print({l: f"{sum(v)} moving tracks, {sum(x == 0 for x in v)} of {len(v)} recordings without" for l, v in n.items()})

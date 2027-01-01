"""Empty road, road height and driving area from unlabelled recordings: how many recordings must be put together?

Every recording is moved into the frame of the reference recording first (calibration.json, lidars.json). A voxel is
empty-road background when it is still in at least half of the pooled recordings. The yardstick is the same map made from
all other recordings.

  python empty.py <RESOLVE folder> maps      -> work/empty.npz: road height, background voxels, driving area from all recordings
  python empty.py <RESOLVE folder> pooling   -> a table: errors against the number of recordings pooled
"""
import json
import os
os.environ.setdefault("OMP_NUM_THREADS", "1")
import pickle
import sys

import numpy as np
from scipy.ndimage import binary_dilation, label

from data import at
from lidars import CENTRE

V, HALF, NZ = 0.25, 60, 40                         # voxel, half width of the map, layers (10 m)
N = int(2 * HALF / V); LOW = -8.0


def load(root):
    """Per recording: still points of both LiDARs and the paths of moving vehicles, all in the reference frame."""
    D = at(root); L = json.load(open(D.work / "lidars.json")); cal = json.load(open(D.work / "calibration.json")); out = {}
    for r in cal:
        T = np.array(L[r]["ouster128b since the reference"]["T"]); A = T @ np.array(cal[r]["ouster128"]); mv = lambda p, M: p @ M[:3, :3].T + M[:3, 3]; still, paths = [], []
        tr = pickle.load(open(D.work / "tracks" / f"{r}.pkl", "rb"))
        for l, M in (("ouster128b", T), ("ouster128", A)):
            still.append(mv(np.load(D.work / "still" / f"{r}_{l}.npz")["p"].astype(float), M)); paths += [mv(np.c_[x["xy"], np.full(len(x["xy"]), -5.)], M)[:, :2] for x in tr[l]["tracks"]]
        out[r] = (np.concatenate(still), paths)
    return out


def voxels(p):
    """Filled voxels; a point near a border also fills the neighbour, so a surface does not flicker between two."""
    G = np.zeros((N, N, NZ), bool); q = (p - [*(CENTRE - HALF), LOW]) / V
    for d in ((0, 0, 0), (.4, 0, 0), (-.4, 0, 0), (0, .4, 0), (0, -.4, 0), (0, 0, .4), (0, 0, -.4)):
        i = np.floor(q + d).astype(int); k = ((i >= 0) & (i < (N, N, NZ))).all(1); G[tuple(i[k].T)] = True
    return G


def heights(P):
    """Road height per 1 m cell: median of each recording's lowest layer, then the median over recordings. Far away one or two
    beams meet a cell, so a single point counts; the median over recordings removes vehicles."""
    n = 2 * HALF; Z = np.full((len(P), n, n), np.nan, np.float32)
    for a, p in enumerate(P):
        i = np.floor(p[:, :2] - CENTRE + HALF).astype(int); k = ((i >= 0) & (i < n)).all(1) & (p[:, 2] < -2); g, z = i[k, 0] * n + i[k, 1], p[k, 2]; o = np.lexsort((z, g)); g, z = g[o], z[o]; u, s, c = np.unique(g, return_index=True, return_counts=True)
        for b, e, m in zip(u, s, c): w = z[e:e + m]; Z[a].flat[b] = np.median(w[w < w[m // 20] + .2])
    return np.nanmedian(Z, 0), (~np.isnan(Z)).sum(0)


def lanes(paths):
    G = np.zeros((2 * HALF, 2 * HALF), bool)
    for x in paths: i = np.floor(x - CENTRE + HALF).astype(int); k = ((i >= 0) & (i < 2 * HALF)).all(1); G[tuple(i[k].T)] = True
    return binary_dilation(G, iterations=2)


if __name__ == "__main__":
    import warnings; warnings.simplefilter("ignore", RuntimeWarning)
    root, mode = sys.argv[1:3]; D = at(root); X = load(root); R = list(X); G = {r: np.packbits(voxels(X[r][0])) for r in R}; un = lambda r: np.unpackbits(G[r], count=N * N * NZ).reshape(N, N, NZ); ALL = np.zeros((N, N, NZ), np.int16)
    for r in R: ALL += un(r)
    if mode == "maps":
        z, c = heights([X[r][0] for r in R]); np.savez_compressed(D.work / "empty.npz", road=z, road_recordings=c, background=np.packbits(ALL >= .5 * len(R)), lanes=lanes([p for r in R for p in X[r][1]])); print(len(R), "recordings:", int((~np.isnan(z)).sum()), "road cells of 1 m,", int((ALL >= .5 * len(R)).sum()), "background voxels,", sum(len(X[r][1]) for r in R), "vehicle paths")
    if mode == "pooling":
        m = np.load(D.work / "empty.npz"); z, lane = m["road"], m["lanes"]; k = lane & ~np.isnan(z); up = lambda g: np.repeat(np.repeat(g, int(1 / V), 0), int(1 / V), 1); zc = LOW + (np.arange(NZ) + .5) * V; H = zc[None, None] - up(np.nan_to_num(z, nan=99))[..., None]; body = up(k)[..., None] & (H > .4) & (H < 2.2)          # where a car body would be
        C = {c["name"]: c for c in json.load(open(D.work / "catalogue.json"))}; rng = np.random.default_rng(0); days = {}; [days.setdefault(C[r]["day"], []).append(r) for r in R]
        def trial(S):
            A = np.zeros((N, N, NZ), np.int16)
            for r in S: A += un(r)
            near = binary_dilation((ALL - A) >= .3 * (len(R) - len(S)), iterations=1); E = A >= .5 * len(S); wrong = E & body & ~near; n, c = label(binary_dilation(wrong.any(2), iterations=1)); size = np.bincount(n.ravel())[1:]; T = ((ALL - A) >= .7 * (len(R) - len(S))) & up(k)[..., None]
            h, _ = heights([X[r][0] for r in S]); e = np.abs(h - z)[k]; L = lanes([p for r in S for p in X[r][1]]); return (size > 12).sum(), 1 - (binary_dilation(E) & T).sum() / T.sum(), np.nanmedian(e) * 100, np.nanpercentile(e, 95) * 100, np.isnan(e).mean(), (L & lane).sum() / lane.sum()
        print("pooled | waiting vehicles left in the map | background missing | road height error cm, median and 95% | road cells missing | driving area seen")
        for name, pick, NS in (("any days", lambda n: rng.choice(R, n, replace=False), (1, 2, 3, 5, 8, 12, 20, 40)), ("one day ", lambda n: rng.choice(days[rng.choice([d for d in days if len(days[d]) >= n])], n, replace=False), (2, 3, 5, 8))):
            for n in NS: t = np.array([trial(pick(n)) for _ in range(12)]); print(f"{name} {n:3d} | {t[:, 0].mean():5.2f} (in {(t[:, 0] > 0).mean():.0%} of draws) | {t[:, 1].mean():6.1%} | {t[:, 2].mean():5.1f} {t[:, 3].mean():6.1f} | {t[:, 4].mean():6.1%} | {t[:, 5].mean():5.0%}", flush=True)

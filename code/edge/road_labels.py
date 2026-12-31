"""How far does every label float above the road, or sink into it? Labels and raw returns only.

A vehicle stands on the road, but many TUMTraf label boxes do not. This script fits a plane to the returns of both LiDARs
around each label and writes the height of the label's bottom above that plane. A scorer can then put the bottom back on the
road (label height, place, size and heading stay as shipped). It never reads a prediction or the pipeline's road map.

Meant for a second, descriptive table, for all versions alike. It never replaces the shipped labels: our own boxes stand on a
road measured by the same LiDARs, so this table is friendlier to them than to a detector that guesses the height.

Rule, fixed on 31 December 2026 before the next scored run:
1. Road points of a recording: every STEP-th sweep (every sweep if there are fewer than 100), without the returns over any
   label box grown by GROW. They are sorted into cells of CELL (x, y, z). A cell hit in OFTEN or more of these sweeps stays,
   as the mean of its returns. The road stands still, so this fills what one sweep misses on a wet road.
2. Per label: the points within RADIUS of its centre. Start height is the LOW percentile of those within START of the
   label's bottom. Points further than BAND from it are left out.
3. Need at least MIN points, on two opposite sides of the label. Otherwise the label stays as shipped.
4. Fit a plane by reweighted least squares (ITER rounds, scale SCALE). A point above the plane counts as twice as far off,
   because kerbs, grass and other cars only add returns above a road. A plane steeper than SLOPE is refused.
5. float = label bottom minus the plane's height at the label's centre.

  python code/edge/road_labels.py raw/dataset/TUMTraf transforms.json out.json     (transforms.json from align_lidars.py)
  python code/edge/road_labels.py                                                  (self-check on made-up data)
"""
import json
import pathlib
import shutil
import sys
import tempfile
from concurrent.futures import ProcessPoolExecutor

import numpy as np

STEP, GROW, CELL, OFTEN = 10, 0.3, np.array([0.25, 0.25, 0.10]), 3
RADIUS, START, LOW, BAND, MIN, ITER, SCALE, SLOPE = 4.0, 2.0, 20, 0.5, 12, 15, 0.05, 0.10
FIRST, DEV = {"s02": 282, "s03": 564, "s04": 1597}, 540      # first frame number of each recording; earlier frames stay closed
SOUTH, NORTH = "s110_lidar_ouster_south", "s110_lidar_ouster_north"


def inside(P, b, grow):
    """Which points lie over the box b = x, y, z centre, qx, qy, qz, qw, length, width, height; any height."""
    yaw = np.arctan2(2 * (b[6] * b[5] + b[3] * b[4]), 1 - 2 * (b[4] ** 2 + b[5] ** 2))
    d, c, s = P[:, :2] - b[:2], np.cos(yaw), np.sin(yaw)
    return (np.abs(d @ [c, s]) < b[7] / 2 + grow) & (np.abs(d @ [-s, c]) < b[8] / 2 + grow)


def road_at(G, x, y, bottom):
    """Height of the road under (x, y) from road points G; nan when it cannot be told."""
    d = G[:, :2] - [x, y]
    k = np.hypot(*d.T) < RADIUS
    d, z = d[k], G[k, 2]
    k = np.abs(z - bottom) < START
    if k.sum() < MIN:
        return np.nan
    k = np.abs(z - np.percentile(z[k], LOW)) < BAND
    d, z = d[k], z[k]
    side = np.bincount((np.arctan2(d[:, 1], d[:, 0]) // (np.pi / 2)).astype(int) + 2, minlength=4) > 0
    if len(z) < MIN or not ((side[0] and side[2]) or (side[1] and side[3])):
        return np.nan
    A, w = np.c_[d, np.ones(len(z))], np.ones(len(z))
    for _ in range(ITER):
        p = np.linalg.solve(A.T @ (A * w[:, None]) + np.diag([1e-2, 1e-2, 1e-6]), A.T @ (w * z))
        e = z - A @ p
        w = 1 / (1 + (np.where(e > 0, 2 * e, e) / SCALE) ** 2)
    return p[2] if np.hypot(*p[:2]) < SLOPE else np.nan


def boxes(label):
    f = next(iter(json.loads(pathlib.Path(label).read_text())["openlabel"]["frames"].values()))
    return {k: np.array(o["object_data"]["cuboid"]["val"], float) for k, o in f["objects"].items()}


def cells(job):
    """The cells one sweep of both LiDARs fills outside the labels: cell, number of returns, sum of the returns."""
    from align_lidars import cloud
    label, south, north, T = job
    P = np.r_[cloud(south), cloud(north) @ T[:3, :3].T + T[:3, 3]]
    for b in boxes(label).values():
        P = P[~inside(P, b, GROW)]
    c, i, n = np.unique(np.floor(P / CELL).astype(np.int32), axis=0, return_inverse=True, return_counts=True)
    return c, n, np.stack([np.bincount(i.ravel(), P[:, k], len(c)) for k in range(3)], 1)


def road_points(parts):
    """Mean point of every cell that is filled in at least OFTEN sweeps."""
    c, i, n = np.unique(np.concatenate([p[0] for p in parts]), axis=0, return_inverse=True, return_counts=True)
    m = np.bincount(i.ravel(), np.concatenate([p[1] for p in parts]), len(c))
    q = np.stack([np.bincount(i.ravel(), np.concatenate([p[2][:, k] for p in parts]), len(c)) for k in range(3)], 1) / m[:, None]
    return q[n >= OFTEN]


def floats(job):
    label, G = job
    G, out = np.load(G), {}
    for k, b in boxes(label).items():
        bottom = b[2] - b[9] / 2
        r = road_at(G, b[0], b[1], bottom)
        out[k] = None if np.isnan(r) else round(float(bottom - r), 3)
    return out


def main(root, transforms, out):
    T = np.array(json.load(open(transforms))["s03"])          # the transform T1 uses for every recording
    stamp = lambda p: int(p.name[:10]) + int(p.name[11:20]) * 1e-9
    R, tmp = {}, pathlib.Path(tempfile.mkdtemp())
    with ProcessPoolExecutor(12) as ex:
        for seq, first in FIRST.items():
            b = pathlib.Path(root) / f"a9_dataset_r02_{seq}" / f"a9_dataset_r02_{seq}"
            S, N = (sorted((b / "point_clouds" / x).glob("*.pcd"), key=stamp) for x in (SOUTH, NORTH))
            L = sorted((b / "labels_point_clouds" / SOUTH).glob("*.json"), key=stamp)
            assert L and [stamp(p) for p in L] == [stamp(p) for p in S], "labels and sweeps differ, or the folder is wrong"
            S, L, first = S[max(DEV - first, 0):], L[max(DEV - first, 0):], max(DEV, first)
            t = np.array([stamp(n) for n in N])
            jobs = [(str(l), str(s), str(N[np.abs(t - stamp(s)).argmin()]), T) for l, s in zip(L, S)]
            G = road_points(list(ex.map(cells, jobs[::STEP if len(jobs) >= 100 else 1])))
            np.save(tmp / f"{seq}.npy", G)
            for i, r in enumerate(ex.map(floats, [(str(l), str(tmp / f"{seq}.npy")) for l in L], chunksize=8)):
                R[first + i] = r
            v = [x for i in range(len(L)) for x in R[first + i].values()]
            k = np.array([x for x in v if x is not None])
            print(f"{seq}: {len(L)} sweeps, {len(G)} road points, {len(v)} labels, {len(k) / len(v):.0%} with a road plane; "
                  f"float median {np.median(k):+.2f} m, beyond 0.2 m {np.mean(np.abs(k) > .2):.0%}, beyond 0.4 m {np.mean(np.abs(k) > .4):.0%}")
    shutil.rmtree(tmp)
    assert list(R) == list(range(DEV, 2160)), "not the 1,620 development frames"
    json.dump(R, open(out, "w"))


def self_test():
    """A sloping road with a kerb and a car beside it; the label floats 0.3 m."""
    rng = np.random.default_rng(0)
    G = np.c_[rng.uniform(-4, 4, (300, 2)), np.zeros(300)]
    G[:, 2] = 0.02 * G[:, 0] - 5 + rng.normal(0, .02, 300)
    G[G[:, 1] > 2.5, 2] += 0.15                                        # kerb
    G = np.r_[G, np.c_[rng.uniform(2, 4, (60, 1)), rng.uniform(-3, -2, (60, 1)), rng.uniform(-4.7, -3.5, (60, 1))]]
    b = np.array([0, 0, -5 + .3 + .75, 0, 0, np.sin(.2), np.cos(.2), 4.3, 1.9, 1.5])
    k = ~inside(G, b, GROW)
    assert inside(np.array([[2 * np.cos(.4), 2 * np.sin(.4), 0]]), b, 0)[0] and not inside(np.array([[0, 1.5, 0]]), b, 0)[0]
    assert abs((b[2] - b[9] / 2) - road_at(G[k], 0, 0, b[2] - b[9] / 2) - .3) < .03
    assert np.isnan(road_at(G[k][:8], 0, 0, -4.7)) and np.isnan(road_at(G[k & (G[:, 0] > 1) & (G[:, 1] > 1)], 0, 0, -4.7))
    one = (np.array([[0, 0, 0], [1, 0, 0]]), np.array([1, 2]), np.array([[.1, .1, .05], [.6, .2, .1]]))
    assert np.allclose(road_points([one] * 3), [[.1, .1, .05], [.3, .1, .05]]) and len(road_points([one] * 2)) == 0
    print("road_labels.py ok")


if __name__ == "__main__":
    main(*sys.argv[1:4]) if len(sys.argv) > 1 else self_test()

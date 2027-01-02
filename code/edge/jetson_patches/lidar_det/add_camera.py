"""Version 8: add the second camera's cars to a version that already has the LiDAR detector's. No label is read, no box is moved.

The second camera's part (join.py of T2) stores its cars after our own boxes in every frame. One of them is added if
1. it holds at least POINTS returns of its own sweep, both LiDARs, counted as in T2's checks.py, and
2. no car that is already there lies within 2 m.
Its place, size, heading and score stay as T2 made them.

  python3 add_camera.py v7.pkl --camera t2_south2.pkl --ours t1_both.pkl --root ~/data/tumtraf-dair --north DIR --out v8.pkl
"""
import argparse
import copy
import os
import sys
from multiprocessing import Pool

import numpy as np

CAR, GATE, POINTS = 0, 2.0, 5


def returns(P, b, grow=.1):
    """Returns in the box x y z_bottom w l h yaw, from 0.25 m above its bottom."""
    d, c, s = P[:, :2] - b[:2], np.cos(b[6]), np.sin(b[6])
    return int(((np.abs(d @ [c, s]) < b[4] / 2 + grow) & (np.abs(d @ [-s, c]) < b[3] / 2 + grow) & (P[:, 2] > b[2] + .25) & (P[:, 2] < b[2] + b[5] + grow)).sum())


def choose(new, points, cars):
    """What happens to each camera car: too few points, already there, or added. cars: (m, 2+) places of all cars of the version so far."""
    return ["few points" if n < POINTS else "already there" if len(cars) and np.hypot(*(cars[:, :2] - b[:2]).T).min() < GATE else "added" for b, n in zip(new, points)]


def count(job):
    from detect import cloud
    root, north, f, new = job
    return [returns(cloud(root, f, "both", north)[:, :3].astype(float), b) for b in new] if len(new) else []


def table(r):
    return np.c_[r["boxes_3d"].tensor.numpy(), r["scores_3d"].numpy()], r["labels_3d"].numpy()


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("version"); ap.add_argument("--workers", type=int, default=5)
    for k in ("camera", "ours", "root", "north", "out"):
        ap.add_argument(f"--{k}", required=True)
    a = ap.parse_args()
    import mmcv
    import torch
    V, C, O = (mmcv.load(p) for p in (a.version, a.camera, a.ours)); tok = [r["metas"]["token"] for r in V]; assert all([r["metas"]["token"] for r in x] == tok for x in (C, O)), "other frames"
    names = [t.rsplit("/", 1)[-1].split(".")[0] for t in tok]; assert int(names[0]) >= 540 or os.environ.get("FINAL_HELDOUT") == "approved", "frames 0-539 are held out"; new = []
    for v, c, o in zip(V, C, O):
        (v, lv), (c, lc), (o, lo) = table(v), table(c), table(o); n = len(o)
        assert np.array_equal(c[:n], o) and np.array_equal(v[:n, :9], o[:, :9]) and np.array_equal(lv[:n], lo) and (lc[n:] == CAR).all(), "both versions must start with our own boxes"
        new.append(c[n:].astype(float))
    with Pool(a.workers) as pool:
        N = pool.map(count, [(a.root, a.north, f, b) for f, b in zip(names, new)], chunksize=8)
    out, fate = [], []
    for f, r, o, b, n in zip(names, V, O, new, N):
        T, L = table(r); k = choose(b, n, T[L == CAR]); mine = len(o["scores_3d"]); parts = T[mine:][L[mine:] == CAR]
        fate += [(int(f) >= 1597, x, y[9] > .45, len(parts) > 0 and np.hypot(*(parts[:, :2] - y[:2]).T).min() < GATE, m >= POINTS) for x, y, m in zip(k, b, n)]
        T = np.r_[T, b[np.array([x == "added" for x in k], bool)]].astype(np.float32); r = copy.deepcopy(r)
        r["boxes_3d"].tensor = torch.from_numpy(T[:, :9]); r["scores_3d"] = torch.from_numpy(T[:, 9])
        r["labels_3d"] = torch.from_numpy(np.r_[L, np.full(len(T) - len(L), CAR)].astype(np.int64)); out.append(r)
    mmcv.dump(out, a.out); print(f"{a.out}: {len(out)} frames, {sum(len(b) for b in new)} camera cars, {sum(x[1] == 'added' for x in fate)} added; every earlier box is unchanged")
    for v, name in ((False, "day"), (True, "night")):
        q = [x for x in fate if x[0] == v]; nf = sum((int(f) >= 1597) == v for f in names); s = lambda w: [x for x in q if x[1] == w]
        print(f"{name}: {len(q)} camera cars; " + ", ".join(f"{w} {len(s(w))} ({sum(x[2] for x in s(w))} above 0.45)" for w in ("few points", "already there", "added"))
              + f"; added per frame {len(s('added')) / max(nf, 1):.2f}; also proposed by the LiDAR detector {sum(x[3] for x in q)}, with {POINTS} or more points {sum(x[3] and x[4] for x in q)}")


def self_test():
    b = np.array([20., 0, -2, 2, 4, 1.5, np.pi / 2, 0, 0, .5]); P = np.array([[20, 1.9, -1.], [20, 2.2, -1], [21.05, 0, -1], [20, 0, -1.8], [20, 0, -.45], [20, 0, -.3]])
    assert returns(P, b) == 3                                                    # length along y; one beside it, one on the road and one above it do not count
    B = np.array([[20., 0], [30, 0], [40, 0], [50, 0]]); assert choose(B, [5, 4, 9, 5], np.array([[21.9, 0], [38, 0]])) == ["already there", "few points", "added", "added"]
    assert choose(B[:1], [5], np.zeros((0, 10))) == ["added"] and choose(B[:0], [], B) == []; print("add_camera.py ok")


if __name__ == "__main__":
    self_test() if len(sys.argv) == 1 else main()

"""Still pictures and still LiDAR points of every recording, with the traffic averaged away. No labels.

  python still.py <RESOLVE folder>     -> work/still/<recording>_cam<k>.png (median of 15 pictures, grey, full size)
                                          work/still/<recording>_<lidar>.npz (cells filled in most scans: mean point, intensity)
"""
import json
import os
os.environ.setdefault("OMP_NUM_THREADS", "1")
import sys
from concurrent.futures import ProcessPoolExecutor

import numpy as np

from data import Resolve, at

CELL, OFTEN = 0.1, 0.5


def pictures(job):
    root, r, k = job; D = at(root); out = D.work / "still" / f"{r}_cam{k}.png"
    if out.exists(): return
    from PIL import Image
    n = D.names(r, f"axis{k}"); A = [np.asarray(D.image(r, k, n[i]).convert("L")) for i in np.unique(np.linspace(0, len(n) - 1, 15).astype(int))]
    Image.fromarray(np.median(A, 0).astype(np.uint8)).save(part := out.with_suffix(".part"), "png"); os.replace(part, out)      # whole files only


def steady(X):
    """Scans (n, 4) -> mean x y z brightness and count of the 10 cm cells that are filled in most of them."""
    s = np.repeat(np.arange(len(X)), [len(x) for x in X]); m = len(X); X = np.concatenate(X).astype(float)
    key = np.floor(X[:, :3] / CELL).astype(np.int64) + 5000; key = (key[:, 0] << 40) | (key[:, 1] << 20) | key[:, 2]
    u, inv = np.unique(key, return_inverse=True); seen = np.bincount(np.unique(inv * m + s) // m, minlength=len(u)); k = seen >= OFTEN * m; c = np.bincount(inv)
    return np.stack([np.bincount(inv, X[:, j]) / c for j in range(4)], 1)[k], c[k]


def points(job):
    """Still points of up to 60 scans of one recording."""
    root, r, lidar = job; D = at(root); out = D.work / "still" / f"{r}_{lidar}.npz"
    if out.exists(): return
    n = D.names(r, lidar); X = [D.cloud(r, lidar, n[i]) for i in np.unique(np.linspace(0, len(n) - 1, 60).astype(int))]
    M, c = steady([x[(np.linalg.norm(x[:, :3], axis=1) > 1) & np.isfinite(x).all(1)] for x in X]); part = out.with_suffix(".part")
    with open(part, "wb") as f: np.savez(f, p=M[:, :3].astype(np.float32), i=M[:, 3].astype(np.float32), n=c)
    os.replace(part, out)


if __name__ == "__main__":
    root = sys.argv[1]; D = Resolve(root); (D.work / "still").mkdir(exist_ok=True)
    R = [c["name"] for c in json.load(open(D.work / "catalogue.json")) if D.here(c["name"])]
    with ProcessPoolExecutor(int(os.environ.get("WORKERS", 4))) as ex:
        list(ex.map(pictures, [(root, r, k) for r in R for k in (1, 2, 3, 4)], chunksize=4))
        list(ex.map(points, [(root, r, l) for r in R for l in ("ouster128b", "ouster128", "ouster64b", "ouster64")], chunksize=4))
    print(len(R), "recordings")

"""Static background of each development recording, from unlabeled point clouds.

OFFLINE: the map of a recording uses the frame being processed and frames after it. With
--share s02 it is known beforehand for s03 and s04, which were recorded later.

The mast does not move, so a 0.25 m voxel that is occupied in most sampled frames is road,
pole or wall. A car that waits through less than half of the recording stays foreground.

  python3 background.py <config> --out bg.pkl [--every 4] [--persist 0.5]
"""
import argparse
import pickle
from multiprocessing import get_context

import numpy as np

import propose as R


def keys(i):
    P = R.load(i)[0]
    k = np.unique(R.T_key(P, R.a.voxel))
    # a surface near a voxel border flickers between neighbours, so each return marks both
    near = [np.unique(R.T_key(P + d, R.a.voxel)) for d in np.r_[np.eye(3), -np.eye(3)] * R.a.voxel / 2]
    return np.unique(np.concatenate([k, *near]))


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("config"); ap.add_argument("--out", required=True)
    ap.add_argument("--share", default="", help="use this recording's map for all, e.g. s02, the earliest")
    ap.add_argument("--every", type=int, default=4); ap.add_argument("--persist", type=float, default=0.5)
    ap.add_argument("--voxel", type=float, default=0.25)
    R.a = ap.parse_args()
    _, R.ds = R.dev.dev_dataset(R.a.config)
    out = {}
    with get_context("fork").Pool(5) as pool:
        for s, (lo, hi) in R.frames.recordings(R.dev.tokens(R.ds.infos)).items():
            fr = range(lo, hi, 1 if hi - lo < 100 else R.a.every)       # a short recording gives every sweep
            k, n = np.unique(np.concatenate(pool.map(keys, fr, chunksize=8)), return_counts=True)
            out[s] = dict(size=R.a.voxel, keys=k[n >= R.a.persist * len(fr)])
            print(s, len(fr), "frames,", len(k), "voxels seen,", len(out[s]["keys"]), "static")
    if R.a.share:
        out = {s: out[R.a.share] for s in out}
    pickle.dump(out, open(R.a.out, "wb"))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

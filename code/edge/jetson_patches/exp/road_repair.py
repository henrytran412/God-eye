"""Corrects a stored road map where steady returns prove it too high, and nowhere else. No label.

Near a mast the lowest beam passes above the road. Cells there only see cars, and roadmap.py's plane test and its growing step then lift the good
cells beside them. A steady return (road_steady.py) can lie on the road or on something that stands on it, never below it. So only a steady height
more than LIMIT below the stored one corrects a cell. A cell beside corrected ones that sees nothing steady takes the plane through the measured
cells within ROUND metres, if there are enough of them. Every other cell keeps its value bit for bit, and no cell is added or removed.

  python road_repair.py road.pkl 'sweeps/*.npy' --out repaired.pkl       sweeps: (n, 3+) points in the map's frame; the map must be one for all recordings
  python road_repair.py                                                   self-test
"""
import argparse
import glob
import pickle
import sys

import numpy as np

from road_steady import steady

LIMIT, ROUND, RING, NEED, SPREAD = .15, 3., 3, 8, .5        # m; m; corrected cells near; measured cells near; m, their smaller spread


def repair(road, seen):
    """road, seen: {cell: height}, cells of 1 m. Returns the new map, the corrected cells and the cells that took a plane."""
    low = {c for c, h in road.items() if c in seen and seen[c] < h - LIMIT}; sure = {c: seen[c] for c, h in road.items() if c in seen and (c in low or abs(seen[c] - h) <= LIMIT)}
    K, Z, L = np.array(list(sure)), np.array(list(sure.values())), np.array(sorted(low)).reshape(-1, 2); new, plane = dict(road), set(); new.update({c: seen[c] for c in low})
    for c in road:
        if c in seen or not len(L) or (np.hypot(*(L - c).T) <= ROUND).sum() < RING:
            continue
        n = np.hypot(*(K - c).T) <= ROUND
        if n.sum() < NEED:
            continue
        k = K[n] - np.array(c, float)
        if np.linalg.svd(k - k.mean(0), compute_uv=False)[-1] / np.sqrt(len(k)) >= SPREAD:
            new[c] = float(np.linalg.lstsq(np.c_[k, np.ones(len(k))], Z[n], rcond=None)[0][2]); plane.add(c)
    return new, low, plane


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("road"); ap.add_argument("sweeps"); ap.add_argument("--out", required=True); a = ap.parse_args()
    d = pickle.load(open(a.road, "rb")); road = next(iter(d["maps"].values())); assert d["cell"] == 1. and all(m == road for m in d["maps"].values()), "needs one shared map with cells of 1 m"
    files = sorted(glob.glob(a.sweeps)); assert files, "no sweeps"; new, low, plane = repair(road, steady((np.load(f) for f in files), road))
    pickle.dump(dict(cell=d["cell"], maps={s: new for s in d["maps"]}), open(a.out, "wb")); v = np.array([new[c] - road[c] for c in low | plane])
    print(f"{a.out}: {len(files)} sweeps, {len(low)} cells corrected, {len(plane)} by a plane, {len(road) - len(low) - len(plane)} unchanged" + (f"; change median {np.median(v):+.2f} m, largest {v[np.abs(v).argmax()]:+.2f}" if len(v) else ""))


def self_test():
    """A sloping road; the stored map is 0.3 m too high for x < 5; six cells there see nothing, one cell holds a parked car."""
    h = lambda x, y: -2. + .02 * x; truth = {(x, y): h(x, y) for x in range(20) for y in range(20)}; road = {c: z + .3 * (c[0] < 5) for c, z in truth.items()}; blind = {(a, b) for a in (1, 2) for b in (8, 9, 10)}
    seen = {c: z for c, z in truth.items() if c not in blind}; seen[15, 15] = -1.; new, low, plane = repair(road, seen)
    assert set(new) == set(road) and len(low) == 94 and plane == blind and max(abs(new[c] - truth[c]) for c in truth) < 1e-9 and all(new[c] == road[c] for c in road if c not in low | plane)
    assert repair(truth, seen) == (truth, set(), set()), "a right map must not change"; print("road_repair.py ok")


if __name__ == "__main__":
    self_test() if len(sys.argv) == 1 else main()

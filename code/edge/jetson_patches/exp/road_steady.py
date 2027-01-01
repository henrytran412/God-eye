"""Is a road map right? Cell by cell against the lowest height that the LiDAR sees steadily. No label, no trust in the map.

The lowest returns of a cell are not always the road: near a mast the lowest beam passes above the road, and such a cell only ever sees cars.
They come and go, the road stays. So a cell counts only if at least half of the sweeps have a return within the same 10 cm, and the lowest such
10 cm are its height. Give sweeps that the map was not made from. A car that stands there for most of the sweeps still fakes a height:
--also names sweeps of another day, and then only cells that agree within 5 cm count.

  python road_steady.py road.pkl 'sweeps/*.npy' [--also 'other_day/*.npy'] [--limit 0.15]       sweeps: (n, 3+) points in the map's frame
  python road_steady.py                                                                          self-test
"""
import argparse
import glob
import pickle
import sys

import numpy as np
from scipy import ndimage

STEP, DEEP = .02, 5                                         # height steps of 2 cm; five of them make the 10 cm


def steady(sweeps, cells, size=1., share=.5):
    """{cell: height}. sweeps: an iterable of (n, 3+) points."""
    K = np.array(sorted(cells)); lo, n = K.min(0), K.max(0) - K.min(0) + 1; want = np.zeros(n, bool); want[tuple((K - lo).T)] = True; z = np.array([cells[tuple(k)] for k in K.tolist()]); z0 = z.min() - 2.; high = int((z.max() + 2. - z0) / STEP) + 2 * DEEP
    H = np.zeros((*n, high), np.uint16); m = 0
    for P in sweeps:
        c = np.floor(P[:, :2] / size).astype(int) - lo; b = np.floor((P[:, 2] - z0) / STEP).astype(int); k = ((c >= 0) & (c < n)).all(1) & (b >= DEEP) & (b < high - DEEP); c, b = c[k], b[k]; k = want[c[:, 0], c[:, 1]]; g = (c[k, 0] * n[1] + c[k, 1]) * high + b[k]
        H.ravel()[np.unique(np.concatenate([g - o for o in range(DEEP)]))] += 1; m += 1                                   # step b: a return in b .. b + 4 in this sweep
    out = {}
    for x, y in zip(*np.nonzero((H >= share * m).any(2))):
        b = int(np.argmax(H[x, y] >= share * m)); w = H[x, y, b:b + DEEP + 1]; e = np.flatnonzero(w == w.max()); out[int(x + lo[0]), int(y + lo[1])] = z0 + STEP * (b + e.mean() + DEEP / 2)
    return out


def places(road, ref, limit=.15):
    """Connected cells where the map is off by more than limit: [(cells, x from, x to, y from, y to, median of map minus returns)], largest first"""
    bad = np.array([c for c in road if c in ref and abs(road[c] - ref[c]) > limit]).reshape(-1, 2)
    if not len(bad):
        return []
    G = np.zeros(bad.max(0) - bad.min(0) + 1, bool); G[tuple((bad - bad.min(0)).T)] = True; lab, n = ndimage.label(G, np.ones((3, 3))); out = []
    for q in range(1, n + 1):
        c = np.argwhere(lab == q) + bad.min(0); out.append((len(c), *np.c_[c.min(0), c.max(0)].ravel().tolist(), float(np.median([road[tuple(k)] - ref[tuple(k)] for k in c.tolist()]))))
    return sorted(out, reverse=True)


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("road"); ap.add_argument("sweeps"); ap.add_argument("--also"); ap.add_argument("--limit", type=float, default=.15); a = ap.parse_args()
    d = pickle.load(open(a.road, "rb")); road = next(iter(d["maps"].values())); load = lambda g: (np.load(f) for f in sorted(glob.glob(g))); ref = steady(load(a.sweeps), road, d["cell"]); seen = len(ref)
    if a.also:
        two = steady(load(a.also), road, d["cell"]); ref = {c: h for c, h in ref.items() if c in two and abs(h - two[c]) <= .05}
    e = np.array([road[c] - h for c, h in ref.items()]); assert len(e), "no cell to compare: other frame, or too few sweeps"
    print(f"{len(road)} cells, {seen} with a steady height, {len(e)} compared: median {np.median(e):+.3f} m, 90% within {np.percentile(abs(e), 90):.3f}; off by over {a.limit} m: {(abs(e) > a.limit).sum()} ({np.mean(abs(e) > a.limit):.1%}), too high {(e > a.limit).sum()}")
    for p in places(road, ref, a.limit)[:15]:
        print("  %4d cells, x %d to %d, y %d to %d, map minus returns %+.2f m" % p)


def self_test():
    """A flat road with 1% slope, a mast at 0: cells nearer than 15 m only see cars that pass; one map is right, one is lifted there."""
    rng = np.random.default_rng(0); h = lambda x: -2. + .01 * x; S = []
    for k in range(40):
        q = rng.uniform([15, -10], [40, 10], (9000, 2)); P = np.c_[q, h(q[:, 0]) + rng.normal(0, .01, len(q))]
        if k % 4 == 0:
            c = rng.uniform([8, -10], [15, 10], (600, 2)); P = np.r_[P, np.c_[c, h(c[:, 0]) + .1 * (15 - c[:, 0]) + rng.uniform(0, .3, 600)]]
        S.append(P)
    good = {(x, y): h(x + .5) for x in range(8, 40) for y in range(-10, 10)}; bad = {c: z + (.3 if 15 <= c[0] < 18 else 0) for c, z in good.items()}; ref = steady(S, good)
    assert min(c[0] for c in ref) == 15 and len(ref) > 450 and max(abs(good[c] - z) for c, z in ref.items()) < .03, "cells without a road must not count"
    assert places(good, ref) == [] and [p[:5] for p in places(bad, ref)] == [(60, 15, 17, -10, 9)]; print("road_steady.py ok")


if __name__ == "__main__":
    self_test() if len(sys.argv) == 1 else main()

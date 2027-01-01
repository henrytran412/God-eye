"""In which direction do cars drive at each place? Learned from earlier recordings, without labels, as part of the set-up like the road map.

A car that waits and was not seen driving gives no direction of travel, and its few visible points give a poor heading. It takes the
direction in which others drove there. The idea and most constants are from the live version (live_closer.py, repair 1); how they were checked
on driving cars is in results_jetson/teacher/DIRECTIONS.md. If no earlier driver passed near, or all of them went another way, nothing changes.

  python3 places.py boxes.props [more.props] --index frame_index.json --out places.pkl [--only s03 s04]       from finished runs of final_both.sh
  python3 places.py                                                                                           self-test
--only names the recordings to learn from. For the locked frames that is s03 and s04: the end of s02 shows cars of the locked part.
"""
import argparse
import pickle
import sys

import numpy as np

WAY, BACK = 3., 2.2              # a car drives if it covers 3 m within 2.2 s (live_closer.Path)
REACH = 3.                       # m: how near a driver must have passed (headings.py and live_closer.Places)
AGREE = np.deg2rad(15)           # drivers this close to each other go the same way (live_closer.settle)
LIMIT = np.deg2rad(30)           # further than this from the car's own fitted heading, the drivers say nothing about it
VIEWS = 10                       # a driver counts in the map after this many driving views


def turned(a, b):
    """Angle between headings that are known modulo 180 degrees"""
    return np.abs((a - b + np.pi / 2) % np.pi - np.pi / 2)


def mean(h, w=1.):
    h = np.asarray(h, float); return .5 * np.arctan2((w * np.sin(2 * h)).sum(), (w * np.cos(2 * h)).sum())


def travel(t, xy):
    """Direction of travel for each view, from the newest place at least WAY back; nan where the car does not drive"""
    out = np.full(len(t), np.nan)
    for k in range(len(t)):
        j = np.flatnonzero((t[:k] >= t[k] - BACK) & (np.hypot(*(xy[:k] - xy[k]).T) >= WAY))
        if len(j): d = xy[k] - xy[j[-1]]; out[k] = np.arctan2(d[1], d[0])
    return out


class Places:
    """drivers: (first frame, last frame, (n, 3) x y direction). frames: the numbers of the frames of this run; whoever was seen in them is left
    out, so that no car can confirm its own heading."""
    def __init__(self, drivers, frames=()):
        lo, hi = (min(frames), max(frames)) if len(frames) else (1, 0); use = [d for a, b, d in drivers if lo > hi or b < lo or a > hi]; self.n = len(use)
        self.all = np.concatenate([np.c_[np.asarray(d), np.full(len(d), i)] for i, d in enumerate(use)]) if use else np.zeros((0, 4))

    def heading(self, x, y, own):
        """The common direction of the drivers here that is nearest to the car's own fitted heading, or None"""
        k = self.all[np.hypot(self.all[:, 0] - x, self.all[:, 1] - y) < REACH]
        if not len(k): return None
        h = np.array([mean(k[k[:, 3] == i, 2]) for i in np.unique(k[:, 3])]); h = mean(h[turned(h, h[turned(h, own).argmin()]) < AGREE])
        return float(h) if turned(h, own) < LIMIT else None

    def waiting(self, t, xy, rows):
        """For a visit that is not seen driving: its heading from the map, or None. rows: its views as in propose.py (n, 19)"""
        k = rows[:, 10] == 0
        if k.sum() < 3 or not np.isnan(travel(t, xy)).all(): return None
        return self.heading(*np.median(xy, 0), mean(rows[k, 6], rows[k, 9]))


def load(path, tokens):
    import frames
    return Places(pickle.load(open(path, "rb")), frames.numbers(tokens)) if path else None


def drivers(path, index, only=()):
    """The driving cars of one finished run, tracked as in assemble.py. only: these recordings, or all"""
    import assemble
    import frames
    import geom
    d = pickle.load(open(path, "rb")); n, t, out = frames.numbers(d["tokens"]), frames.times(d["tokens"], index), []
    for name, (lo, hi) in frames.recordings(d["tokens"], index).items():
        if only and name not in only: continue
        for tr in geom.track(assemble.to_dets(d["props"][lo:hi], .6), t[lo:hi]):
            f = lo + tr["frames"]; xy = tr["state"][:, :2]; h = travel(t[f], xy); k = ~np.isnan(h)
            if k.sum() >= VIEWS: out.append((int(n[f[0]]), int(n[f[-1]]), np.c_[xy, h][k].tolist()))         # plain numbers: the file travels between NumPy versions
    return out


def self_test():
    t = np.arange(40) / 10; xy = np.c_[np.r_[np.zeros(10), np.arange(30) * .8], np.zeros(40)]; h = travel(t, xy + np.random.default_rng(0).normal(0, .05, (40, 2)))
    assert np.isnan(h[:13]).all() and np.nanmax(turned(h, 0.)) < .1 and np.isnan(travel(t, xy * .1)).all(), "waits, then drives; creeping is not driving"
    line = lambda x, y, a: np.array([[x + k * np.cos(a), y + k * np.sin(a), a] for k in range(-5, 6)]); D = [(0, 50, line(20, 0, .1)), (60, 90, line(20, 0, .2)), (100, 150, line(20, 0, 1.6)), (200, 210, line(60, 0, .1))]; P = Places(D)
    assert abs(P.heading(20, 0, .3) - .15) < 1e-6 and abs(P.heading(20, 0, .15 + np.pi) - .15) < 1e-6 and turned(P.heading(20, 0, 1.5), 1.6) < 1e-6, "the common direction, modulo 180 degrees"
    assert P.heading(20, 0, .8) is None and P.heading(40, 0, .1) is None and Places([]).heading(20, 0, .1) is None, "another way, nobody near, empty map"
    assert abs(Places(D, range(55, 95)).heading(20, 0, .3) - .1) < 1e-6 and Places(D, range(0, 300)).n == 0, "whoever is seen in this run is left out"
    r = np.zeros((40, 19)); r[:, 6], r[:, 9] = .3, .5; w = np.tile([20., 0], (40, 1)); assert abs(P.waiting(t, w, r) - .15) < 1e-6 and P.waiting(t, xy, r) is None; r[2:, 10] = 1; assert P.waiting(t, w, r) is None, "a driving car, or too few fits"
    print("places.py ok")


if __name__ == "__main__":
    if len(sys.argv) == 1: self_test(); raise SystemExit
    ap = argparse.ArgumentParser(); ap.add_argument("props", nargs="+"); ap.add_argument("--index", required=True); ap.add_argument("--out", required=True); ap.add_argument("--only", nargs="+", default=()); a = ap.parse_args()
    D = [x for p in a.props for x in drivers(p, a.index, a.only)]; pickle.dump(D, open(a.out, "wb")); print(f"{a.out}: {len(D)} driving cars, {sum(len(x[2]) for x in D)} places")

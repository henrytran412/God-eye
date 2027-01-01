"""Scores the visits of a stored window (laptop_window.py) by any rule, without running the chain again. No label.

T4b gives a car one score for its whole visit, in three places: our cars, the detector's cars, and the detector's cars after our fit.
Places and sizes do not depend on that score. So the tracker runs once here, and a rule only has to turn the views of a visit into a number.
"""
import pathlib
import pickle
import sys
from types import SimpleNamespace

import numpy as np

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import laptop_window

CAR = 0


def visits(call):
    """The tracker's boxes (frame, x y z w l h yaw 0 0, visit, filled gap?) and each visit's views: frames, scores, distance, row in the frame;
    still: it never left one spot; gaps: how often it was lost in between; part: "ours", "detector" or "fitted", the three places"""
    import assemble
    P, times, a = call; V, mean = [], np.nanmean
    track = assemble.geom.track
    def spy(D, t):                                                 # tracked() asks for the tracks of one recording at a time
        for tr in track(D, t):
            lo = next(lo for lo, hi in a["seq"] if t[0] == times[lo]); ok = tr["det"] >= 0; f = tr["frames"][ok]; j = tr["det"][ok]
            r = np.array([P[lo + x][y] for x, y in zip(f, j)]); w = r[:, 9] * np.where(r[:, 10] == 1, a["mono_weight"], 1.)
            V.append(SimpleNamespace(f=lo + f, j=j, w=w, d=np.hypot(r[:, 0], r[:, 1]), t=times[lo + f], start=times[lo], end=times[lo + len(D) - 1], own=min(1., len(f) / a["min_hits"]), still=assemble.geom.is_still(tr), gaps=int((np.diff(f) > 1).sum()))); yield tr
    assemble.geom.track = spy; assemble.np.nanmean = lambda w: len(V)          # the score becomes the visit's number, negative in a filled gap
    try:
        out = assemble.tracked(P, times, SimpleNamespace(**{**a, "gap_weight": -1., "min_hits": 1, "filled": 0, "steady": 0}))
    finally:
        assemble.geom.track, assemble.np.nanmean = track, mean
    B = np.concatenate([np.c_[np.full(len(b), f), b[:, :9], np.abs(b[:, 9]) - 1, b[:, 9] < 0] for f, b in enumerate(out)])
    return B, list(V)


class Window:
    def __init__(self, path):
        import refit
        r = pickle.load(open(path, "rb")) if not isinstance(path, dict) else path; self.first, self.end, self.stored = r["first"], r["end"], r["t4b"]
        (self.A, self.Av), (self.D, self.Dv) = visits(r["calls"][0]), visits(r["calls"][1]); P, t, a = r["calls"][2]; n = self.end - self.first
        D = [self.D[self.D[:, 0] == f] for f in range(n)]; at = np.r_[0, np.cumsum([len(d) for d in D])]
        self.row = [at[f] + r["of"][f] for f in range(n)]           # which detector box a fitted one came from
        self.part = [np.sqrt(p[:, 12]) * (.5 + .5 * np.minimum(p[:, 11] / 10, 1)) for p in P]
        self.B, self.Bv = visits((P, t, a)); keep = []
        for V, part in ((self.Av, "ours"), (self.Dv, "detector"), (self.Bv, "fitted")):
            for v in V: v.part = part              # refit.finish without its last step, which looks at the scores
        for f in range(n):
            k = np.flatnonzero(self.B[:, 0] == f); b = self.B[k, 1:].copy(); F, L = r["both"][f]; d = D[f][:, 1:]
            b = np.c_[b[:, :9], np.ones(len(b)), k]; old = refit.MAX_CAR
            m = refit.new_cars(b, F, L); b = b[m]
            if len(d):
                near = np.array([np.hypot(*(d[:, :2] - x[:2]).T).argmin() for x in b], int); b[:, 6] = d[near, 6]; b = b[refit.new_cars(d, F, L)[near]]
            b = b[np.array([refit.touches(x, *r["calib"][f]) for x in b], bool)]; self.B[b[:, 10].astype(int), 7] = b[:, 6]; keep += b[:, 10].astype(int).tolist()
        self.B, self.close = self.B[sorted(keep)], refit.MAX_CAR

    def score(self, rule, gap=.7):
        """Our cars and the added ones: (frame, x y z w l h yaw, score, visit); added visits are numbered from 10000"""
        put = lambda B, c: c[B[:, 10].astype(int)] * np.where(B[:, 11] == 1, gap, 1.) if len(B) else np.zeros(0)
        a = put(self.A, np.array([rule(v, v.w) for v in self.Av])); d = put(self.D, np.array([rule(v, v.w) for v in self.Dv])) if self.Dv else np.zeros(0)
        w = [d[r] * p for r, p in zip(self.row, self.part)]; views = [np.array([w[f][j] for f, j in zip(v.f, v.j)]) for v in self.Bv]
        b = put(self.B, np.array([rule(v, x) / v.own for v, x in zip(self.Bv, views)])); out = [np.c_[self.A[:, :8], a, self.A[:, 10]]]
        for f in np.unique(self.B[:, 0]):
            k = np.flatnonzero(self.B[:, 0] == f); keep = []
            for i in k[np.argsort(-b[k], kind="stable")]:
                if all(np.hypot(*(self.B[i, 1:3] - self.B[j, 1:3])) >= self.close for j in keep): keep.append(i)
            k = sorted(keep); out.append(np.c_[self.B[k, :8], b[k], self.B[k, 10] + 10000])
        return np.concatenate(out)


def mean(v, w):
    """T4b's rule today"""
    return w.mean() * v.own


def steady(full=10):
    """assemble.steady for our own cars"""
    def rule(v, w):
        m = mean(v, w)
        return m if v.part != "ours" or not v.still or (v.t[0] - v.start >= 1 and v.end - v.t[-1] >= 1) else 1 - (1 - min(m, 1)) ** (1 + min(1, max(0, (v.t[-1] - v.t[0]) / full - v.gaps)))
    return rule


def self_test():
    """assemble.steady on made-up visits of 101 frames in a recording of 30 s"""
    from assemble import steady as S
    def f(first=0, lost=(), drive=0., conf=.4, n=101):
        ok = ~np.isin(np.arange(n), lost); tr = dict(frames=np.arange(first, first + n), state=np.c_[np.arange(n) * drive, np.zeros((n, 3))]); return round(float(S(conf, tr, ok, .1 * tr["frames"], 0, 30, 10)), 4)
    assert f() == f(first=199) == .64 and f(first=100) == .4, "cut at either end counts twice after 10 s, a whole visit stays"
    assert f(drive=.5) == .4 and f(lost=[50]) == .4 and f(lost=[50, 51]) == .4, "a moving car stays, one gap takes 10 s away"
    assert f(n=51) == round(1 - .6 ** 1.5, 4) and abs(f(n=201, lost=[50]) - .64) < 1e-9 and f(conf=1.2) == 1, "half the time counts half, 20 s forgive one gap"
    print("replay.py ok")


if __name__ == "__main__":
    laptop_window.libraries()
    if len(sys.argv) == 1: self_test()
    for p in sys.argv[1:]:
        W = Window(p); S = W.score(mean); worst = 0; n = 0          # proof: today's rule gives the stored boxes
        for f, (b, l) in enumerate(W.stored):
            x, y = b[l == CAR][:, [0, 1, 2, 3, 4, 5, 6, 9]], S[S[:, 0] == f][:, 1:9]; assert len(x) == len(y), (p, f, len(x), len(y)); n += len(x)
            if len(x): worst = max(worst, np.abs(x - y).max())
        import assemble                                             # and the new rule gives what the chain's own code gives
        P, t, a = pickle.load(open(p, "rb"))["calls"][0]; B = np.concatenate([b[:, 9] for b in assemble.tracked(P, t, SimpleNamespace(**{**a, "steady": 10, "filled": 0}))]); R = W.score(steady()); R = R[R[:, 9] < 10000][:, 8]; up = (R > W.score(mean)[:len(R), 8] + .01).sum(); assert len(R) == len(B) and np.abs(R - B).max() < 1e-6
        print(f"{pathlib.Path(p).name}: {n} cars, {len(W.Av)} visits of ours, {len(W.Bv)} added; largest difference to the chain {worst:.1e}; new rule as in the chain, {up} boxes raised")

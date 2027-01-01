"""The intervals of score.paired for all systems at once: the same digits, in minutes instead of a day.

Between draws only one thing changes: how often a recording counts. evaluate.bootstrap.draw repeats every box that often and counts again. Here each
system keeps, for each measure and each group of frames, how many hits and false alarms lie above each rank. A draw is then a product with the groups'
weights, in whole numbers and therefore exact. The last steps are those of evaluate/metrics.py, operation by operation. Every system is drawn once per
grouping and not once per pair, because score.paired starts from the same seed each time.

  paired_all(T, pairs, g, draws, seed)     {(a, b): what score.paired(T[a], T[b], g, draws, seed) returns}
  python fast.py                           the test: against evaluate.bootstrap.draw and score.paired, to the last digit (needs code/edge on the path)
"""
import warnings

import numpy as np

from evaluate.bootstrap import bounds, draw
from evaluate.matching import FP, IGNORE, MEASURES
from evaluate.metrics import GRID, R40

NAMES = (*(m[0] for m in MEASURES), "centre", "recall")                            # the order in which draw() returns them


def above(member, n, at, side="left"):
    """(n, len(at)): how many places of each group lie before the places `at`. member: the group of each place, -1 for none."""
    return np.array([np.searchsorted(np.flatnonzero(member == i), at, side) for i in range(n)], np.float32)


class System:
    """One system's table, made ready for many draws. g: the group of each frame, n: the number of groups."""
    def __init__(self, table, g, n):
        d = g[table.frame]; self.frames, self.labels = np.bincount(g, minlength=n), np.array([table.count[g == i].sum() for i in range(n)]); self.measures = []
        assert n * max(np.bincount(d, minlength=n).max(), self.frames.max()) < 2 ** 24, "too many boxes for whole numbers in single precision"          # a draw holds at most the largest group n times
        for row in table.owner:
            use = row != IGNORE; hit, q = row[use] >= 0, d[use]; k = np.flatnonzero(hit); k = k[np.r_[np.diff(k) > 1, True]] if len(k) else k          # hits without a false alarm between them share a place
            self.measures.append((above(np.where(hit, q, -1), n, k, "right"), above(np.where(hit, -1, q), n, k), np.bincount(q[hit], minlength=n), np.bincount(q, minlength=n)))
        row = table.owner[2]; wrong, right = np.flatnonzero(row == FP), np.flatnonzero(row >= 0)          # for the share of cars found: 2 m
        self.wrong, self.before = d[wrong], np.r_[0, self.measures[2][1].sum(0), len(wrong)].astype(int)          # the false alarms' groups, and how many lie before each place
        self.surer, self.right = np.searchsorted(-table.score[right], -table.score[wrong]), np.r_[np.zeros((1, n)), above(np.where(row >= 0, d, -1), n, right, "right").T]          # hits with more confidence than each false alarm

    def values(self, w):
        """draw() for many draws. w (draws, groups): how often each group counts. Returns (draws, NAMES)."""
        f, total = w.astype(np.float32), w @ self.labels; T, out = np.maximum(total, 1)[:, None], np.zeros((len(w), len(NAMES))); at2m = f @ self.measures[2][1]
        low = np.floor(GRID * T); low += (low + 1) / T <= GRID; low -= low / T > GRID          # the largest number of hits whose share is not above GRID
        top = np.ceil(R40 * T); top -= (top - 1) / T >= R40; top += top / T < R40             # the smallest number whose share reaches R40
        for m, (hits, misses, found, size) in enumerate(self.measures):
            h, found, size = f @ hits, (w @ found)[:, None], (w @ size)[:, None]; places = h.shape[1]
            if not places:
                continue
            if m < 4:                                                                         # np.interp between the last box before the next hit and that hit
                k = np.array([np.searchsorted(x, y) for x, y in zip(h, (low + 1).astype(np.float32))]); n = low + np.einsum("bkg,bg->bk", misses.T[np.minimum(k, places - 1)], f); x0, y0 = low / T, low / np.maximum(n, 1)
                p = ((low + 1) / (n + 1) - y0) / ((low + 1) / T - x0) * (GRID - x0) + y0; p[n == 0] = 1.          # a hit comes first of all
                p = np.where(low < found, p, np.where((low == found) & (x0 == GRID), found / np.maximum(size, 1), 0.)); out[:, m] = (np.maximum(p - .1, 0) / .9).mean(1) * 100
            else:                                                                             # the best precision from each share on
                best = np.zeros((len(w), len(R40)))
                for b, (x, y, z) in enumerate(zip(h, f @ misses, top.astype(np.float32))):     # one draw at a time stays in the processor's cache
                    k = np.searchsorted(x, z); k = k[k < places]
                    if len(k): x = x[k[0]:].astype(float); best[b, :len(k)] = np.maximum.reduceat(x / (x + y[k[0]:]), k - k[0])
                out[:, m] = np.maximum.accumulate(best[:, ::-1], 1)[:, ::-1].mean(1) * 100
        out[:, 8] = out[:, :4].mean(1)
        for b, (v, budget, found) in enumerate(zip(w, w @ self.frames, w @ self.measures[2][2])):          # one false alarm a frame: where the next one would be too many
            k = np.searchsorted(at2m[b], np.float32(budget), "right"); i, j = self.before[k], self.before[k + 1]; n = np.searchsorted((at2m[b][k - 1] if k else 0) + np.cumsum(v[self.wrong[i:j]]), budget, "right")
            if total[b]: out[b, 9] = 100 * int(found if i + n == len(self.wrong) else v @ self.right[self.surer[i + n]]) / total[b]
        out[total == 0] = 0; return out


def paired_all(T, pairs, g, draws=10000, seed=11, batch=200):
    """score.paired for many pairs of systems. T: {system: table}, g: group number of each frame. If anything goes wrong here, or a digit differs from draw(),
    the slow way is taken: this runs when the labels are open, and must not stop."""
    rng = np.random.default_rng(seed); n = g.max() + 1; W = np.array([np.bincount(rng.integers(n, size=n), minlength=n) for _ in range(draws)]); W = np.r_[np.ones((1, n), int), 1 - np.eye(n, dtype=int), W]; V = {}          # all once, without each group, then the draws
    for name in {s for p in pairs for s in p}:
        slow = lambda w: list(draw(T[name], w[g]).values())
        try:
            s = System(T[name], g, n); V[name] = np.concatenate([s.values(W[i:i + batch]) for i in range(0, len(W), batch)]); wrong = any(slow(W[i]) != V[name][i].tolist() for i in (0, 1, n + 1, len(W) - 1)) and "another digit than draw()"
        except Exception as e:
            wrong = repr(e)
        if wrong:
            warnings.warn(f"fast.py, {name}: {wrong}. Drawn the slow way"); V[name] = np.array([slow(w) for w in W])
    out = {}
    for a, b in pairs:
        D = V[a] - V[b]; alone = D[1:n + 1].min(0) if n > 1 else np.full(len(NAMES), np.nan); out[a, b] = {k: dict(change=float(p), alone=float(l), **bounds(c)) for k, p, c, l in zip(NAMES, D[0], D[n + 1:].T, alone)}
    return out


def slowly(a, b, g, draws, seed):
    """What paired_all must give, one draw after the other: score.paired as it was in pull request #37."""
    rng = np.random.default_rng(seed); n = g.max() + 1; d = lambda w: (lambda x, y: [x[k] - y[k] for k in x])(draw(a, w), draw(b, w)); R = np.array([d(np.bincount(rng.integers(n, size=n), minlength=n)[g]) for _ in range(draws)])
    L = np.array([d((g != i).astype(int)) for i in range(n)]).min(0) if n > 1 else np.full(len(NAMES), np.nan)
    return {k: dict(change=p, alone=float(l), **bounds(c)) for k, p, c, l in zip(draw(a, np.ones(len(g), int)), d(np.ones(len(g), int)), R.T, L)}


def made_up(rng, groups, frames, boxes, cars, good, levels, ignored=.1):
    """A table as evaluate.matching.build makes it, of random matches. levels: how many different confidences there are, 0 for all different."""
    from evaluate.matching import Table
    F = groups * frames; count = rng.integers(0, cars + 1, F) if cars else np.zeros(F, int); frame, owner = [], []
    for i in range(F):
        m = rng.poisson(boxes); frame += [i] * m; o = np.where(rng.random((8, m)) < ignored, IGNORE, FP)
        for row in o:                                                                      # a label is found once at most
            k = rng.permutation(m)[:count[i]]; k = k[rng.random(len(k)) < good]; row[k] = np.arange(len(k))
        owner.append(o)
    s = rng.random(len(frame)); s = np.ceil(s * levels) / levels if levels else s; k = np.argsort(-s, kind="stable")
    return Table([(f"r{i // frames}", str(i), i * .1) for i in range(F)], [], None, count, np.array(frame, int)[k], s[k], np.concatenate(owner, 1)[:, k] if F else np.zeros((8, 0), int), None, [])


def test():
    from unittest import mock
    rng, n = np.random.default_rng(0), 0
    for trial in range(400):
        G, F = int(rng.integers(1, 9)), int(rng.integers(1, 30)); t = made_up(rng, G, F, rng.choice([0, .2, 2, 8]), int(rng.choice([0, 1, 1, 4, 10])), rng.choice([0, .3, .9, 1]), int(rng.choice([0, 1, 2, 5, 50])), rng.choice([0, .1, .9])); g = np.repeat(rng.integers(0, G, G) if trial % 2 else np.arange(G), F); g = np.unique(g, return_inverse=True)[1]; k = g.max() + 1
        W = np.r_[np.ones((1, k), int), np.zeros((1, k), int), 1 - np.eye(k, dtype=int), np.eye(k, dtype=int) * 3, [np.bincount(rng.integers(k, size=k), minlength=k) for _ in range(12)]]; V = System(t, g, k).values(W)
        for w, v in zip(W, V):
            want = draw(t, w[g]); assert tuple(want) == NAMES and list(want.values()) == v.tolist(), (trial, w, want, v); n += 1
    T = {s: made_up(rng, 6, 20, 4, 5, q, c) for s, q, c in (("a", .8, 20), ("b", .6, 0), ("c", .3, 3))}
    for s in T: T[s].count = T["a"].count
    for g in (np.repeat(np.arange(6), 20), np.repeat([0, 0, 1, 1, 1, 2], 20), np.zeros(120, int)):
        got = paired_all(T, [("a", "b"), ("a", "c"), ("c", "b")], g, 60, 5)
        for p in got: assert repr(got[p]) == repr(slowly(T[p[0]], T[p[1]], g, 60, 5)), p
    off = type("Off", (System,), dict(values=lambda s, w, right=System.values: right(s, w) + 1e-13))      # a fault in the fast way: the result must not change
    for fault in (lambda *a: 1 / 0, off):
        with mock.patch.dict(globals(), System=fault), warnings.catch_warnings(record=True) as said:
            warnings.simplefilter("always"); assert repr(paired_all(T, [("a", "b")], g, 20, 5)["a", "b"]) == repr(slowly(T["a"], T["b"], g, 20, 5)) and len(said) == 2
    print(f"fast.py ok: {n} draws of 400 made-up tables and 9 pairs, every digit as evaluate.bootstrap.draw gives it")


if __name__ == "__main__":
    test()

"""The gate for the score of cars that wait while a short recording begins or ends. Agreement with T4b from the long recordings, no label.

  python gate.py SESSION_FOLDER first|second [seconds]     windows of that half; cars that the long recordings show in both halves are left out
"""
import gc
import pathlib
import sys

import numpy as np

import laptop_window
import replay
from agree import measures, pairs

HALVES = {(564, 1597): (1064, 1097), (1597, 2160): (1867, 1890)}          # recording: the first half ends, the second begins
KINDS = (("Day, 27 s", 270, False), ("Day, 10 s", 100, False), ("Night, 27 s", 270, True), ("Night, 10 s", 100, True))


def teacher(w):
    """T4b from a long recording: absolute frames, and in the last column a car number. A visit that begins within 3 s and 3 m of the end
    of another one is the same car"""
    T = w.score(replay.mean); ids = np.unique(T[:, 9]); V = [T[T[:, 9] == i][:, :3] for i in ids]; car = list(range(len(V)))
    def root(i):
        while car[i] != i: i = car[i]
        return i
    for i, a in enumerate(V):
        for j, b in enumerate(V):
            if i != j and 0 <= b[0, 0] - a[-1, 0] <= 30 and np.hypot(*(b[0, 1:] - a[-1, 1:])) < 3: car[root(j)] = root(i)
    T[:, 9] = [root(i) for i in np.searchsorted(ids, T[:, 9])]; T[:, 0] += w.first
    return T


class Case:
    """One window: the pairs of its boxes with the teacher's, without the cars of both halves"""
    def __init__(self, w, T, both):
        T = T[(T[:, 0] >= w.first) & (T[:, 0] < w.end)].copy(); T[:, 0] -= w.first; self.w, self.T, self.both = w, T, both; self.old = self.rows(replay.mean)

    def rows(self, rule):
        """Columns of pairs(), and the car: the teacher's, or -1 - visit for a box that only the window has"""
        s, T = self.w.score(rule), self.T; p = pairs(T, s); t, k = p[:, 2].astype(int), p[:, 3].astype(int); car = np.where(t >= 0, T[t, 9], -1 - s[k, 9]); out = np.isin(car, self.both)
        X = T[np.isin(T[:, 9], self.both)]                          # a box only the window has, at the place of such a car, goes with it
        for i in np.flatnonzero(t < 0): x = X[X[:, 0] == s[k[i], 0]]; out[i] = len(x) > 0 and (np.hypot(*(x[:, 1:3] - s[k[i], 1:3]).T) < 2).any()
        return np.c_[p, car][~out]


def load(S, half):
    out = {}
    for (a, b), (end, begin) in HALVES.items():
        T = teacher(replay.Window(str(S / f"win/long/{a}_{b}.pkl"))); both = np.intersect1d(T[T[:, 0] < end, 9], T[T[:, 0] >= begin, 9])
        for p in sorted((S / "win" / half).glob("*.pkl")):
            x, y = map(int, p.stem.split("_")); gc.collect()
            if a <= x < b: assert y <= end if half == "first" else x >= begin, p; out[x, y] = Case(replay.Window(str(p)), T, both)
    return out


def pool(rows):
    """One list for several windows, so that one limit holds for all of them"""
    return np.concatenate([np.c_[r[:, :2], np.where(r[:, 2:4] >= 0, r[:, 2:4] + 1e5 * n, -1)] for n, r in enumerate(rows)])


if __name__ == "__main__":
    laptop_window.libraries(); S, half, full = pathlib.Path(sys.argv[1]), sys.argv[2], float(sys.argv[3]) if len(sys.argv) > 3 else 10; C = load(S, half); rule = replay.steady(full); cars = []
    print(f"{half} half, {full:g} s\n\n| | Windows, where the rule acts | Order there, today -> new | Best half there | Order, all windows | Best half, all windows |\n|---|---:|---:|---:|---:|---:|")
    for name, n, night in KINDS:
        K = [k for k in C if k[1] - k[0] == n and (k[0] >= 1597) == night]; R = [(C[k].old, C[k].rows(rule)) for k in K]; act = [i for i, (a, b) in enumerate(R) if len(a) != len(b) or not np.array_equal(a[:, 1], b[:, 1])]
        cell = lambda I: [f"{x[m]:.3f} -> {y[m]:.3f} ({y[m] - x[m]:+.3f})" for x, y in [[measures(pool([R[i][j] for i in I])) for j in (0, 1)]] for m in ("order", "top")] if I else ["no change"] * 2
        print(f"| {name} | {len(K)}, {len(act)} | " + " | ".join(cell(act) + cell(range(len(R)))) + " |")
        for i in act:
            a, b = R[i]; assert len(a) == len(b), "a box went away"; d = np.abs(a[:, 1] - b[:, 1]) > 1e-9
            for c in np.unique(a[d, 4]): x = d & (a[:, 4] == c); cars.append((name, K[i][0], int(c), int(x.sum()), *(float(np.median(v[x])) for v in (a[:, 1], b[:, 1], a[:, 0]))))
    print("\n| Window | From | Car | Boxes | Today | New | Long recording | Closer? |\n|---|---:|---:|---:|---:|---:|---:|---|"); [print(f"| {n} | {f} | {c} | {k} | {a:.2f} | {b:.2f} | {t:.2f} | {'yes' if abs(b - t) < abs(a - t) else 'no'} |") for n, f, c, k, a, b, t in cars]
    for (a, b), (end, begin) in HALVES.items():                     # the long recordings: this half's frames, or all of them
        w = replay.Window(str(S / f"win/long/{a}_{b}.pkl")); t, s = w.score(replay.mean), w.score(rule); same = len(t) == len(s) and np.array_equal(t[:, :8], s[:, :8]); f = lambda x: x[x[:, 0] < end - a] if half == "first" else x
        m = measures(pairs(f(t), f(s))); print(f"\nLong recording {a}-{b - 1}{', first half' if half == 'first' else ''}: order {m['order']:.4f}, best half {m['top']:.4f}, {len(f(t))} boxes, same boxes: {same}")

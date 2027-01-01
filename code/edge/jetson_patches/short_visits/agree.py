"""How well does T4b from a short window agree with T4b from the whole recording, on the same frames? No label.

  order   rank correlation of the two scores over all car boxes of either version; a box without partner within 1 m has score 0 on the other side
  top     the teacher's best N boxes, N = half of its boxes: how many of them are among the short version's best N?
  low     median of short minus long score, for boxes that both have
"""
import numpy as np
from scipy.stats import rankdata

NEAR = 1.


def pairs(T, S):
    """T, S: (n, 10) as Window.score gives them, same frame numbers. Rows (long score, short score, long row, short row), -1 for no partner."""
    out = []
    for f in np.union1d(T[:, 0], S[:, 0]):
        t, s = np.flatnonzero(T[:, 0] == f), np.flatnonzero(S[:, 0] == f); d = np.hypot(T[t, None, 1] - S[None, s, 1], T[t, None, 2] - S[None, s, 2]); a, b = set(t), set(s)
        while d.size and d.min() < NEAR:
            i, j = np.unravel_index(d.argmin(), d.shape); d[i] = np.inf; d[:, j] = np.inf; a.discard(t[i]); b.discard(s[j]); out.append((T[t[i], 8], S[s[j], 8], t[i], s[j]))
        out += [(T[i, 8], 0, i, -1) for i in a] + [(0, S[j, 8], -1, j) for j in b]
    return np.array(out).reshape(-1, 4)


def measures(p, w=None):
    """p: rows of pairs(), w: weights (how often a block of time is drawn)"""
    if w is not None: p = np.repeat(p, w, 0)
    a, b = rankdata(p[:, 0]), rankdata(p[:, 1]); n = max((p[:, 2] >= 0).sum() // 2, 1); order = np.corrcoef(a, b)[0, 1]
    top = len(set(np.argsort(-p[:, 0], kind="stable")[:n]) & set(np.argsort(-p[:, 1], kind="stable")[:n])) / n; both = (p[:, 2] >= 0) & (p[:, 3] >= 0)
    return dict(order=order, top=top, low=float(np.median(p[both, 1] - p[both, 0])))


if __name__ == "__main__":
    T = np.zeros((6, 10)); T[:, 0] = [0, 0, 0, 1, 1, 1]; T[:, 1] = [0, 10, 20] * 2; T[:, 8] = [.9, .5, .1, .8, .6, .2]; S = T.copy(); m = measures(pairs(T, S)); assert abs(m["order"] - 1) < 1e-9 and m["top"] == 1 and m["low"] == 0
    S[:, 8] *= .5; assert abs(measures(pairs(T, S))["order"] - 1) < 1e-9, "a common factor does not change the order"
    S = T[1:]; p = pairs(T, S); assert len(p) == 6 and (p[:, 3] == -1).sum() == 1 and measures(p)["top"] < 1
    S = T.copy(); S[:, 8] = T[::-1, 8]; assert measures(pairs(T, S))["order"] < .5; print("agree.py ok")

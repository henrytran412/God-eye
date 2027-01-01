"""Frame weights for a paired block bootstrap: circular time intervals, drawn within each recording. D is the number of draws."""
import numpy as np
from ev import N, SEQ, TIME
from span import SEQS as SQ
D = 10000
def wC(sec, seed):
    rng = np.random.default_rng(seed); W = np.zeros((D, N))
    for q in SQ:
        ix = np.where(SEQ == q)[0]; t = TIME[ix]-TIME[ix[0]]; S = t[-1]+.1; n = len(ix)
        if sec >= S: W[:, ix] = 1; continue
        k = int(S//sec); L = np.r_[np.full(k, sec), S-k*sec]; s = rng.uniform(0, S, (D, k+1)); e = s+L; row = np.repeat(np.arange(D), k+1); X = np.zeros((D, n+1))
        lo = np.searchsorted(t, s.ravel(), "left"); wrap = e.ravel() > S; hi = np.where(wrap, n, np.searchsorted(t, e.ravel(), "left")); np.add.at(X, (row, lo), 1); np.add.at(X, (row, hi), -1); np.add.at(X, (row[wrap], 0), 1); np.add.at(X, (row[wrap], np.searchsorted(t, e.ravel()[wrap]-S, "left")), -1); W[:, ix] = X.cumsum(1)[:, :n]
    return W

"""How large a gain can 540 frames show? Estimated from development recordings only, with versions that were scored before.

The one-time test has two recordings of 282 and 258 frames. Here many pairs of development windows of that length are cut out, and the
common evaluator compares two versions on each pair, exactly as it will in the test. For every comparison and measure:
  gain    the change in the windows, median (lowest to highest)
  shown   share of window pairs with the whole 95% interval above zero at 2, 5 and 10 s blocks, with and without the north-only rule
  margin  how far the lowest interval end lies below the change, median and 90%: about the gain that is needed to be shown

  python one_time/power.py [draws [out.json [new:ref ...]]]     in code/edge/jetson_patches, CHECKED_DATA and NORTH_ONLY as for the scorers; 4 processes
"""
import json
import os
import pathlib
import sys
from concurrent.futures import ProcessPoolExecutor

import numpy as np

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[2]))
from evaluate.bootstrap import draw, weights
from evaluate.matching import build
from evaluate.records import tumtraf

LONG, SHORT = 282, 258                            # frames of s01 and s02 in the test
PAIRS = (("t4b", "det_south"), ("t4b", "det_both"), ("t4b", "t4_alone_both"), ("t4b", "k01_no_seeds"), ("t4b", "t1_both"), ("det_both", "det_south"), ("v8_cut", "t4b"), ("v8_cut", "det_south"))
PAIRS = [tuple(a.split(":")) for a in sys.argv[3:]] or PAIRS
MEASURES = ("3d@0.5", "bev@0.5", "centre", "recall")
F = {}


def windows(rng, day=1033, night=563):
    """Places (recording, first frame in it) of both windows. They never overlap."""
    out = []
    while len(out) < 16:
        a, b = rng.integers(0, day - LONG + 1), rng.integers(0, day - SHORT + 1)
        if a + LONG <= b or b + SHORT <= a:
            out.append(("two day windows", ("s03", int(a)), ("s03", int(b))))
    while len(out) < 24:
        out.append(("day and night", ("s03", int(rng.integers(0, day - LONG + 1))), ("s04", int(rng.integers(0, night - SHORT + 1)))))
    return out


def cut(frames, place, n, name):
    q, k = place; w = [f for f in frames if f["seq"] == q][k:k + n]; assert len(w) == n
    return [dict(f, seq=name) for f in w]


def init():
    for n in sorted({x for p in PAIRS for x in p}):
        F[n] = tumtraf(os.environ["CHECKED_DATA"], n, os.environ["NORTH_ONLY"])


def one(job):
    (kind, a, b), draws = job; out = []
    for north in (True, False):
        T = {n: build(cut(f, a, LONG, "a") + cut(f, b, SHORT, "b"), north=north, leave_one=False) for n, f in F.items()}; keys = next(iter(T.values())).keys; W = {s: weights(keys, s, 11, draws) for s in (2, 5, 10)}
        D = {n: {s: np.array([[draw(t, w)[m] for m in MEASURES] for w in np.r_[np.ones((1, len(keys)), int), W[s]]]) for s in W} for n, t in T.items()}
        for p, q in PAIRS:
            lows = []
            for s in W:
                d = D[p][s] - D[q][s]; lows.append(np.percentile(d[1:], 2.5, axis=0))
            out.append((kind, north, p, q, d[0], np.min(lows, 0)))
    return out


if __name__ == "__main__":
    draws = int(sys.argv[1]) if len(sys.argv) > 1 else 400; jobs = [(w, draws) for w in windows(np.random.default_rng(0))]
    with ProcessPoolExecutor(4, initializer=init) as ex:
        R = [r for x in ex.map(one, jobs) for r in x]
    res = []
    for kind in ("two day windows", "day and night"):
        print(f"\n### {kind}: {sum(w[0][0] == kind for w in jobs)} window pairs, {draws} draws\n\n| Comparison | Measure | Gain | Shown | Shown in both scorings | Margin, median / 90% |\n|---|---|---:|---:|---:|---:|")
        for p, q in PAIRS:
            on, off = ([r for r in R if r[:4] == (kind, n, p, q)] for n in (True, False))
            for k, m in enumerate(MEASURES):
                g, lo, lo2 = (np.array([r[i][k] for r in x]) for x, i in ((on, 4), (on, 5), (off, 5))); mar = g - lo
                row = dict(kind=kind, new=p, ref=q, measure=m, gain=[float(x) for x in np.percentile(g, [50, 0, 100])], shown=float((lo > 0).mean()), both=float(((lo > 0) & (lo2 > 0)).mean()), margin=[float(x) for x in np.percentile(mar, [50, 90])]); res.append(row)
                print(f"| {p} - {q} | {m} | {row['gain'][0]:+.1f} ({row['gain'][1]:+.1f} to {row['gain'][2]:+.1f}) | {row['shown']:.0%} | {row['both']:.0%} | {row['margin'][0]:.1f} / {row['margin'][1]:.1f} |")
    if len(sys.argv) > 2:
        json.dump(res, open(sys.argv[2], "w"), indent=1)

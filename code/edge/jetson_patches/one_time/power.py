"""How large a gain can 540 frames show, and how likely is each claim? Estimated from development recordings only, with versions scored before.

The one-time test has two recordings of 282 and 258 frames. Here 24 pairs of development windows of that length are cut out, and the
common evaluator judges the claims of table.py on each pair, exactly as it will in the test.
  gain    the change in the windows, median (lowest to highest)
  shown   share of window pairs with the whole 95% interval above zero at 2, 5 and 10 s blocks, and a gain without any one car, in both scorings
  margin  how far the lowest interval end lies below the change, median and 90%: about the gain that is needed to be shown
  cover   share of day window pairs whose interval holds the gain of the whole day recording: 95% if the intervals are wide enough
The chances are upper limits: the windows overlap and share their cars, and our versions were chosen on these recordings.

  python one_time/power.py OUT.json [draws]       in code/edge/jetson_patches, CHECKED_DATA and NORTH_ONLY as for the scorers; 4 processes
"""
import json
import os
import sys
from concurrent.futures import ProcessPoolExecutor

import numpy as np

from table import BLOCKS, CLAIMS, MEASURES, verdict, worse
from evaluate.bootstrap import draw, weights
from evaluate.matching import build
from evaluate.metrics import without
from evaluate.records import tumtraf

LONG, SHORT = 282, 258                            # frames of s01 and s02 in the test
FILES = dict(det_own="r0_baseline", det_both="det_both", pillars="t4_alone_both", k01_no_seeds="k01_no_seeds", t1_both="t1_both", t4b="t4b", t4b_cam="v8_cut")
F = {}


def windows(rng, day=1033, night=563):
    """Places (recording, first frame in it) of both windows. They never overlap."""
    out = []
    while len(out) < 16:
        a, b = rng.integers(0, day - LONG + 1), rng.integers(0, day - SHORT + 1)
        if a + LONG <= b or b + SHORT <= a:
            out.append((0, ("s03", int(a)), ("s03", int(b))))
    while len(out) < 24:
        out.append((1, ("s03", int(rng.integers(0, day - LONG + 1))), ("s04", int(rng.integers(0, night - SHORT + 1)))))
    return out


def cut(frames, place, n, name):
    w = [f for f in frames if f["seq"] == place[0]][place[1]:place[1] + n]; assert len(w) == n
    return [dict(f, seq=name) for f in w]


def init():
    F.update({k: tumtraf(os.environ["CHECKED_DATA"], n, os.environ["NORTH_ONLY"]) for k, n in FILES.items()})


def one(job):
    """{(claim, measure): (changes, lower ends, upper ends, smallest change without any one car)}, rows = main and second scoring."""
    (kind, a, b), draws = job; out = {}
    for north in (True, False):
        T = {n: build(cut(f, a, LONG, "a") + cut(f, b, SHORT, "b"), north=north) for n, f in F.items()}; L = {n: np.array([[v[m] for m in list(MEASURES)[:3]] + [np.nan] for v in (without(t, i) for i in range(len(t.ids)))]) for n, t in T.items()}; keys = T["t4b"].keys; W = [np.r_[np.ones((1, len(keys)), int), weights(keys, s, 11, draws)] for s in BLOCKS]
        D = {n: np.array([[[v[m] for m in MEASURES] for v in (draw(t, w) for w in x)] for x in W]) for n, t in T.items()}          # block length, draw, measure
        for i, (p, q, *_) in enumerate(CLAIMS):
            d = D[p] - D[q]; lo, hi = np.percentile(d[:, 1:], [2.5, 97.5], axis=1)
            for j, m in enumerate(MEASURES):
                x = out.setdefault((i, m), ([], [], [], [])); x[0].append(d[0, 0, j]); x[1].append(lo[:, j]); x[2].append(hi[:, j]); x[3].append((L[p] - L[q])[:, j].min())
    return kind, out


def whole_day():
    """{(claim, measure): (main, second)}: the changes on all frames of the day recording."""
    init(); out = {}
    for north in (True, False):
        T = {n: build([x for x in f if x["seq"] == "s03"], north=north, leave_one=False) for n, f in F.items()}; V = {n: draw(t, np.ones(len(t.keys), int)) for n, t in T.items()}
        for i, (p, q, *_) in enumerate(CLAIMS):
            for m in MEASURES:
                out.setdefault((i, m), []).append(V[p][m] - V[q][m])
    return out


if __name__ == "__main__":
    draws = int(sys.argv[2]) if len(sys.argv) > 2 else 200
    with ProcessPoolExecutor(4, initializer=init) as ex:
        R = list(ex.map(one, [(w, draws) for w in windows(np.random.default_rng(0))]))
    res, chain = [], [np.ones(sum(k == kind for k, _ in R), bool) for kind in (0, 1)]
    print("| | Claim | Measure | Gain by day, median (range) | Shown, day / day and night | Margin by day, median / 90% |\n|---|---|---|---:|---:|---:|")
    links = []
    for i, (p, q, better, guard) in enumerate(CLAIMS):
        holds = []
        for kind in (0, 1):
            X = [o for k, o in R if k == kind]; holds.append(np.array([all(verdict(x[i, m][0], np.ravel(x[i, m][1]), x[i, m][3]) == "shown" for m in better) and all(worse(x[i, m][2]) == "not worse" for m in guard) for x in X])); chain[kind] &= holds[kind]
        links.append([float(x.mean()) for x in (*holds, *chain)])
        for m in list(MEASURES)[:3]:
            r = []
            for kind in (0, 1):
                X = [o[i, m] for k, o in R if k == kind]; g = np.array([x[0][0] for x in X]); mar = g - [np.min(x[1][0]) for x in X]
                r.append(dict(gain=[float(v) for v in np.percentile(g, [50, 0, 100])], shown=float(np.mean([verdict(x[0], np.ravel(x[1]), x[3]) == "shown" for x in X])), worse=float(np.mean([worse(x[2]) == "shown worse" for x in X])), margin=[float(v) for v in np.percentile(mar, [50, 90])]))
            res.append(dict(claim=i + 1, new=p, ref=q, measure=m, day=r[0], day_and_night=r[1])); d, n = r; name = f"**{MEASURES[m]}**" if m in better else f"{MEASURES[m]}, must not be worse" if m in guard else f"{MEASURES[m]}, no claim"
            print(f"| {i + 1} | `{p}` - `{q}` | {name} | {d['gain'][0]:+.1f} ({d['gain'][1]:+.1f} to {d['gain'][2]:+.1f}) | {d['shown']:.0%} / {n['shown']:.0%}" + (f", worse {d['worse']:.0%} / {n['worse']:.0%}" if m in guard else "") + f" | {d['margin'][0]:.1f} / {d['margin'][1]:.1f} |")
    G = whole_day(); cover = []
    print("\n| | Claim | Measure | Whole day recording, main / second | Intervals that hold it, main, 2 / 5 / 10 s | Second |\n|---|---|---|---:|---:|---:|")
    for i, (p, q, better, guard) in enumerate(CLAIMS):
        for m in better + guard:
            c = np.array([[(np.array(o[i, m][1][k]) <= G[i, m][k]) & (G[i, m][k] <= np.array(o[i, m][2][k])) for k in (0, 1)] for kind, o in R if kind == 0]).mean(0); cover.append(dict(claim=i + 1, measure=m, whole=G[i, m], cover=c.tolist()))
            print(f"| {i + 1} | `{p}` - `{q}` | {MEASURES[m]} | {G[i, m][0]:+.1f} / {G[i, m][1]:+.1f} | {' / '.join(f'{x:.0%}' for x in c[0])} | {' / '.join(f'{x:.0%}' for x in c[1])} |")
    print("\n| | Claim | Holds by itself, day / day and night | The chain gets this far and it holds |\n|---|---|---:|---:|")
    for i, ((p, q, *_), (a, b, c, d)) in enumerate(zip(CLAIMS, links)): print(f"| {i + 1} | `{p}` better than `{q}` | {a:.0%} / {b:.0%} | {c:.0%} / {d:.0%} |")
    json.dump(dict(draws=draws, measures=res, links=links, cover=cover), open(sys.argv[1], "w"), indent=1)

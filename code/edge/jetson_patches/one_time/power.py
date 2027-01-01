"""How large a gain can 540 frames show, and how likely is each claim? Estimated from development recordings only, with versions scored before.

The one-time test has two recordings of about 27 s. Here every pair of development windows of 270 frames (11 windows, windows.sh) plays their
part, and the common evaluator judges the claims of table.py on each pair, exactly as it will in the test. Our versions were made from each
window alone, because an offline version learns from its recording; the detectors look at single frames, so theirs are cut out.
  gain    the change in the windows, median (lowest to highest)
  shown   share of window pairs with the whole 95% interval above zero at 2, 5 and 10 s blocks, and a gain without any one car, in both scorings
  margin  how far the lowest interval end lies below the change, median and 90%: about the gain that is needed to be shown
  cover   share of day pairs whose interval holds the mean change of all day pairs: 95% if the intervals are wide enough
The chances are upper limits: the windows overlap and share their cars, and our versions were chosen on these recordings.

A claim about a version that has no boxes in WINDOWS is left out. WINDOWS/<row>.pkl takes the place of a stored detector file.

  python one_time/power.py WINDOWS OUT.json [draws]     in code/edge/jetson_patches, CHECKED_DATA and NORTH_ONLY as for the scorers; 2 processes
"""
import json
import os
import sys
from concurrent.futures import ProcessPoolExecutor
from itertools import combinations

import numpy as np

from table import BLOCKS, CLAIMS, MEASURES, printed, verdict, worse
from evaluate.bootstrap import draw, weights
from evaluate.matching import build
from evaluate.metrics import without
from evaluate.records import detections, tumtraf
from evaluate_checked import loadpkl

LENGTH, DAY, NIGHT = 270, (564, 673, 782, 891, 1000, 1109, 1218, 1327), (1597, 1743, 1890)
STORED, F = dict(det_own="r0_baseline", det_both="det_both", pillars="t4_alone_both"), {}
KINDS = ("two day windows", "day and night")


def pairs():
    """(kind, first window, second window); day windows of a pair never overlap."""
    return [(0, a, b) for a, b in combinations(DAY, 2) if b - a >= LENGTH] + [(1, a, b) for a in DAY for b in NIGHT]


def asked(folder):
    """The claims whose versions are there"""
    return [c for c in CLAIMS if all(n in STORED or os.path.exists(f"{folder}/{DAY[0]}/{n}.pkl") for n in c[:2])]


def init(folder):
    """F[version][first frame]: the window's frames with the version's boxes."""
    for n, file in STORED.items():
        if os.path.exists(f"{folder}/{n}.pkl"): file = os.path.abspath(f"{folder}/{n}")
        f = {x["frame"]: x for x in tumtraf(os.environ["CHECKED_DATA"], file, os.environ["NORTH_ONLY"])}; F[n] = {a: [f[i] for i in range(a, a + LENGTH)] for a in DAY + NIGHT}
    for n in {n for c in asked(folder) for n in c[:2]} - set(STORED):
        F[n] = {}
        for a in DAY + NIGHT:
            P, tok = loadpkl.load(f"{folder}/{a}/{n}.pkl", True); assert [int(t[6:12]) for t in tok] == list(range(a, a + LENGTH)), (n, a)
            F[n][a] = [dict(x, dets=list(detections(p))) for x, p in zip(F["det_own"][a], P)]


def one(job):
    """{(claim, measure): (changes, lower ends, upper ends, smallest change without any one car)}, rows = main and second scoring."""
    (kind, a, b), draws, claims = job; out = {}; name = lambda w, q: [dict(x, seq=q) for x in w]
    for north in (True, False):
        T = {n: build(name(f[a], "a") + name(f[b], "b"), north=north) for n, f in F.items()}; L = {n: np.array([[v[m] for m in list(MEASURES)[:3]] + [np.nan] for v in (without(t, i) for i in range(len(t.ids)))]) for n, t in T.items()}; keys = T["t4b"].keys; W = [np.r_[np.ones((1, len(keys)), int), weights(keys, s, 11, draws)] for s in BLOCKS]
        D = {n: np.array([[[v[m] for m in MEASURES] for v in (draw(t, w) for w in x)] for x in W]) for n, t in T.items()}          # block length, draw, measure
        for i, (p, q, *_) in enumerate(claims):
            d = D[p] - D[q]; lo, hi = np.percentile(d[:, 1:], [2.5, 97.5], axis=1)
            for j, m in enumerate(MEASURES):
                x = out.setdefault((i, m), ([], [], [], [])); x[0].append(d[0, 0, j]); x[1].append(lo[:, j]); x[2].append(hi[:, j]); x[3].append((L[p] - L[q])[:, j].min())
    return kind, out


if __name__ == "__main__":
    draws = int(sys.argv[3]) if len(sys.argv) > 3 else 200; every = CLAIMS; CLAIMS = asked(sys.argv[1]); assert CLAIMS == list(every[:len(CLAIMS)]), "only the last claims may be left out"
    with ProcessPoolExecutor(2, initializer=init, initargs=(sys.argv[1],)) as ex:
        R = list(ex.map(one, [(w, draws, CLAIMS) for w in pairs()]))
    N = [sum(k == kind for k, _ in R) for kind in (0, 1)]; print(f"{N[0]} pairs of {KINDS[0]}, {N[1]} of {KINDS[1]}, {draws} draws\n")
    res, links, cover, chain = [], [], [], [np.ones(n, bool) for n in N]
    print("| | Claim | Measure | Gain by day, median (range) | Gain, day and night | Shown, day / day and night | Margin, day / day and night* |\n|---|---|---|---:|---:|---:|---:|")
    for i, (p, q, better, guard) in enumerate(CLAIMS):
        holds = []
        for kind in (0, 1):
            X = [o for k, o in R if k == kind]; holds.append(np.array([all(verdict(x[i, m][0], np.ravel(x[i, m][1]), x[i, m][3]) == "shown" for m in better) and all(worse(x[i, m][2]) == "not worse" for m in guard) for x in X])); chain[kind] &= holds[kind]
        links.append([float(x.mean()) for x in (*holds, *chain)])
        for m in (m for m in printed(i) if m != "recall"):
            r = []
            for kind in (0, 1):
                X = [o[i, m] for k, o in R if k == kind]; g = np.array([x[0][0] for x in X]); mar = g - [np.min(x[1][0]) for x in X]
                r.append(dict(gain=[float(v) for v in np.percentile(g, [50, 0, 100])], shown=float(np.mean([verdict(x[0], np.ravel(x[1]), x[3]) == "shown" for x in X])), worse=float(np.mean([worse(x[2]) == "shown worse" for x in X])), margin=[float(v) for v in np.percentile(mar, [50, 90])]))
            res.append(dict(claim=i + 1, new=p, ref=q, measure=m, day=r[0], day_and_night=r[1])); d, n = r; name = f"**{MEASURES[m]}**" if m in better else f"{MEASURES[m]}, must not be worse" if m in guard else f"{MEASURES[m]}, no claim"
            print(f"| {i + 1} | `{p}` - `{q}` | {name} | " + " | ".join(f"{x['gain'][0]:+.1f} ({x['gain'][1]:+.1f} to {x['gain'][2]:+.1f})" for x in r) + f" | {d['shown']:.0%} / {n['shown']:.0%}" + (f", worse {d['worse']:.0%} / {n['worse']:.0%}" if m in guard else "") + f" | {d['margin'][0]:.1f} / {n['margin'][0]:.1f} |")
    print("\n| | Claim | Measure | Mean gain of the day pairs, main / second | Intervals that hold it, main, 2 / 5 / 10 s | Second |\n|---|---|---|---:|---:|---:|")
    for i, (p, q, better, guard) in enumerate(CLAIMS):
        for m in better + guard:
            X = [o[i, m] for kind, o in R if kind == 0]; G = [float(np.mean([x[0][k] for x in X])) for k in (0, 1)]; c = np.array([[(x[1][k] <= G[k]) & (G[k] <= x[2][k]) for k in (0, 1)] for x in X]).mean(0); cover.append(dict(claim=i + 1, measure=m, mean=G, cover=c.tolist()))
            print(f"| {i + 1} | `{p}` - `{q}` | {MEASURES[m]} | {G[0]:+.1f} / {G[1]:+.1f} | {' / '.join(f'{x:.0%}' for x in c[0])} | {' / '.join(f'{x:.0%}' for x in c[1])} |")
    print("\n| | Claim | Holds by itself, day / day and night | The chain gets this far and it holds |\n|---|---|---:|---:|")
    for i, ((p, q, *_), (a, b, c, d)) in enumerate(zip(CLAIMS, links)): print(f"| {i + 1} | `{p}` better than `{q}` | {a:.0%} / {b:.0%} | {c:.0%} / {d:.0%} |")
    json.dump(dict(draws=draws, pairs=N, measures=res, links=links, cover=cover), open(sys.argv[2], "w"), indent=1)

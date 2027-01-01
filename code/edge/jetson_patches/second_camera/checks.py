"""What does the second camera add? Looks at boxes, points and times only, never at a label. Run before any score.

  PYTHONPATH=<final folder> LIDARS=both NORTH=... python3 checks.py CONFIG ours.pkl joined.pkl south2_boxes.json --out checks.json
"""
import argparse
import json
from multiprocessing import get_context

import mmcv
import numpy as np

import propose as R

NIGHT, BINS = 1597, (0, 20, 30, 40, 50, 60, 110)


def inside(P, b, grow=.1):
    """Returns in a box, from 0.25 m above its bottom, as in the fit."""
    d, c, s = P[:, :2] - b[:2], np.cos(b[6]), np.sin(b[6])
    return (np.abs(d @ [c, s]) < b[4] / 2 + grow) & (np.abs(d @ [-s, c]) < b[3] / 2 + grow) & (P[:, 2] > b[2] + .25) & (P[:, 2] < b[2] + b[5] + grow)


def covers(a, b):
    """Share of b's footprint that lies in a: two real cars share nothing."""
    g = np.stack(np.meshgrid(np.linspace(-.45, .45, 11), np.linspace(-.45, .45, 7)), -1).reshape(-1, 2) * [b[4], b[3]]; c, s = np.cos(b[6]), np.sin(b[6])
    d = g @ np.array([[c, s], [-s, c]]) + b[:2] - a[:2]; c, s = np.cos(a[6]), np.sin(a[6])
    return ((np.abs(d @ [c, s]) < a[4] / 2) & (np.abs(d @ [-s, c]) < a[3] / 2)).mean()


def points(job):
    i, rows = job; P = R.load(i)[0]; return [int(inside(P, np.array(b)).sum()) for b in rows]


def q(x, p=(50, 90)):
    return "none" if not len(x) else " / ".join(f"{v:.2f}" for v in np.percentile(x, p))


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("config"); ap.add_argument("ours"); ap.add_argument("joined"); ap.add_argument("boxes"); ap.add_argument("--out", required=True)
    a = ap.parse_args(); ours, joined, rows = mmcv.load(a.ours), mmcv.load(a.joined), json.load(open(a.boxes)); _, R.ds = R.dev.dev_dataset(a.config)
    tok = R.dev.tokens(R.ds.infos); f0 = R.frames.numbers(tok)[0]; t0, sweep = R.frames.times(tok), cloud_times(tok); by = {}
    assert [r["metas"]["token"] for r in ours] == tok == [r["metas"]["token"] for r in joined]
    for r in rows:
        by.setdefault(r["frame"] - f0, []).append(r)
    with get_context("fork").Pool(5) as pool:
        for i, n in zip(by, pool.map(points, [(i, [r["box"] for r in by[i]]) for i in by], chunksize=8)):
            for r, k in zip(by[i], n):
                r["points"] = k
    A = [(r["boxes_3d"].tensor.numpy()[r["labels_3d"].numpy() == 0], r["scores_3d"].numpy()[r["labels_3d"].numpy() == 0]) for r in ours]
    allb = [r["boxes_3d"].tensor.numpy() for r in ours]
    for r in rows:
        i, b = r["frame"] - f0, np.array(r["box"]); r["range"] = float(np.hypot(*b[:2]))
        if r["ours"] is not None:
            m = allb[i][r["ours"]]; u = m[:2] / np.hypot(*m[:2]); d = b[:2] - m[:2]
            r["farther"], r["left"], r["our_score"] = float(d @ u), float(d @ [-u[1], u[0]]), float(ours[i]["scores_3d"][r["ours"]])
        elif r["fate"] == "added":
            r["on_ours"] = max([covers(m, b) for m in A[i][0]], default=0.)
            r["next"] = min([(float(np.hypot(*(m[:2] - b[:2]))), k) for k in (i - 1, i + 1) if 0 <= k < len(A) and abs(t0[k] - t0[i]) < .3 for m in A[k][0]], default=(99., 0))[0]
    for name, lo, hi in (("day (s02 tail and s03)", f0, NIGHT), ("night (s04)", NIGHT, 2160)):
        S = [r for r in rows if lo <= r["frame"] < hi]; n = hi - lo; G = {k: [r for r in S if r["fate"] == k] for k in ("ours kept", "added", "outside")}; add = G["added"]
        print(f"{name}: {n} frames, our cars {sum(len(A[i][0]) for i in range(lo - f0, hi - f0)) / n:.2f} per frame, south2's cars {len(S) / n:.2f}: same car {len(G['ours kept']) / n:.2f}, added {len(add) / n:.2f}, outside our picture {len(G['outside']) / n:.2f}")
        print(f"  added: {len(add)}; score above 0.45: {sum(r['score'] > .45 for r in add)}; with 5 or more points {np.mean([r['points'] >= 5 for r in add]):.0%}, none {np.mean([r['points'] == 0 for r in add]):.0%}; "
              f"median score {np.median([r['score'] for r in add]):.2f}; on top of one of our boxes (a tenth or more of the footprint) {sum(r['on_ours'] >= .1 for r in add)}; one of our cars within 2 m in the sweep before or after {sum(r['next'] < 2 for r in add)}")
        print("  added by range " + ", ".join(f"{a_}-{b_} m: {sum(a_ <= r['range'] < b_ for r in add)}" for a_, b_ in zip(BINS, BINS[1:])))
        for a_, b_ in zip(BINS, BINS[1:]):
            m = [r for r in G["ours kept"] if a_ <= r["range"] < b_]
            if m:
                g = lambda k: np.array([r[k] for r in m]); print(f"  same car {a_}-{b_} m: {len(m)} pairs, apart {q(g('apart'))} m (median / 90%); south2 farther by {np.median(g('farther')):+.2f}, left by {np.median(g('left')):+.2f} (medians); score south2 {np.median(g('score')):.2f}, ours {np.median(g('our_score')):.2f}")
        dt = [abs(r["time"] - sweep[r["frame"] - f0]) for r in S]; print(f"  south2 picture against the south sweep: {q(1e3 * np.array(dt), (50, 95))} ms (median / 95%)")
    json.dump(rows, open(a.out, "w"))


def cloud_times(tok):
    """Seconds of each south sweep, from its file name."""
    f = R.frames.numbers(tok); return [int(s) + int(n) * 1e-9 for s, n in (r["source"].rsplit("/", 1)[1].split("_")[:2] for r in json.load(open(R.frames.INDEX))[f[0]:f[0] + len(f)])]


if __name__ == "__main__":
    b = np.array([0, 0, 0, 2, 4, 1.5, np.pi / 2]); assert covers(b, b) == 1
    assert covers(b, b + [0, 9, 0, 0, 0, 0, 0]) == 0 and inside(np.array([[0, 1.9, 1.], [1.9, 0, 1.], [0, 0, .1]]), b).tolist() == [True, False, False]
    main()

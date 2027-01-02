"""Do the boxes of every row look like boxes of that row? Asked before the marker, without labels: a hollow or mixed-up file would
otherwise pass and could win a claim for us.

  python3 limits.py check PKL_FOLDER limits.json "first end"                              exit code 1 and a list if a row falls outside
  python3 limits.py measure limits.json row=pkl ... row=window_folder ...                 from the development windows of windows.sh

limits.json holds, per row, the smallest and largest number of cars a frame in 11 development windows of 27 s (8 by day, 3 at night), and
the largest share of frames without a car. A recording may have a third of the smallest to three times the largest number, and 30 points
more frames without a car: dusk lies between day and night, and the detectors differ tenfold between those two. Sizes must be above zero
and classes known, because the evaluator stops otherwise. No two rows may be the same; only a row that adds to another one may equal it.
"""
import itertools
import json
import os
import pathlib
import sys

import numpy as np

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[2]))
os.environ.setdefault("CHECKED_FRAMES", "540 2160")
from evaluate.records import CLASSES, LazyPredictions
from evaluate_checked.span import START, span

LESS, MORE, EMPTY = 1 / 3, 3., 30.
MAY_EQUAL = {("t4b", "t4b_cam"), ("t4b", "t4b_wait")}          # nothing to add, no car that waits: possible, and then it is printed
SAME_LIMITS = {"t4b_wait": "t4b"}                              # the same boxes with other scores


def load(path):
    """{frame: (n, 11) x y z w l h yaw . . score class}"""
    get = lambda v: v.tolist() if hasattr(v, "tolist") else v()
    with open(path, "rb") as f:
        rows = LazyPredictions(f).load()
    return {int(r["metas"]["token"].rsplit("/", 1)[-1][:6]): np.c_[np.array(get(r["boxes_3d"].tensor), float).reshape(-1, 9), get(r["scores_3d"]), get(r["labels_3d"])] for r in rows}


def numbers(rows):
    """(cars a frame, percent of frames without one)"""
    n = np.array([(b[:, 10] == 0).sum() for b in rows]); return float(n.mean()), 100 * float((n == 0).mean())


def judge(P, limits, first, end, seqs):
    """Everything that looks wrong, as sentences. P: {row: load()}"""
    bad, note, names = [], [], list(START)
    for n, R in P.items():
        lim = limits.get(SAME_LIMITS.get(n, n))
        if lim is None:
            bad.append(f"{n}: no limits are known for this row"); continue
        B = np.concatenate([R[i] for i in range(first, end)] + [np.zeros((0, 11))])
        if not ((B[:, 3:6] > 0).all() and np.isin(B[:, 10], range(len(CLASSES))).all()):
            bad.append(f"{n}: a box with a side of length 0 or less, or an unknown class")
        for s in seqs:
            lo, hi = max(START[s], first), min(START[names[names.index(s) + 1]], end); cars, empty = numbers([R[i] for i in range(lo, hi)]); a, b = lim["cars"][0] * LESS, lim["cars"][1] * MORE; note.append(f"{n}, {s}: {cars:.2f} cars a frame ({a:.2f} to {b:.2f}), {empty:.0f}% of the frames without one (at most {min(lim['empty'] + EMPTY, 100):.0f})")
            if not a <= cars <= b or empty > lim["empty"] + EMPTY:
                bad.append("OUTSIDE " + note[-1])
    for a, b in itertools.combinations(sorted(P), 2):
        if all(np.array_equal(P[a][i], P[b][i]) for i in range(first, end)):
            (note if (a, b) in MAY_EQUAL else bad).append(f"{a} and {b} hold the same boxes")
    return bad, note


def measure(out, pairs):
    """Limits from windows of 270 frames. A row is a folder with one sub-folder a window, or a file with all 1,620 frames."""
    W = sorted({int(p.name) for n, f in pairs if pathlib.Path(f).is_dir() for p in pathlib.Path(f).iterdir()}); res = {}
    for n, f in pairs:
        whole = None if pathlib.Path(f).is_dir() else load(f); x = []
        for a in W:
            R = whole or load(f"{f}/{a}/{n}.pkl"); x.append(numbers([R[i] for i in range(a, a + 270)]))
        res[n] = dict(cars=[round(min(v[0] for v in x), 3), round(max(v[0] for v in x), 3)], empty=round(max(v[1] for v in x), 1)); print(n, res[n])
    json.dump(dict(windows=W, rows=res), open(out, "w"), indent=1)


def self_test():
    rng = np.random.default_rng(0); box = lambda n, kind=0, side=2.: np.c_[rng.normal(size=(n, 3)), np.full((n, 3), side), rng.normal(size=(n, 4)), np.full(n, kind)]; lim = dict(a=dict(cars=[2., 6.], empty=10.), b=dict(cars=[2., 6.], empty=10.), t4b=dict(cars=[2., 6.], empty=10.))
    row = lambda f: {i: f(i) for i in range(1590, 1610)}; ok = lambda P: judge(P, lim, 1590, 1610, ("s03", "s04"))[0]; good = row(lambda i: box(4))
    assert ok(dict(a=good, b=row(lambda i: box(4)))) == [] and len(ok(dict(a=row(lambda i: box(0))))) == 2 and len(ok(dict(a=row(lambda i: box(4 if i < 1597 else 0))))) == 1          # hollow; hollow in one recording
    assert len(ok(dict(a=row(lambda i: box(40))))) == 2 and len(ok(dict(a=row(lambda i: box(8 if i % 2 else 0))))) == 2 and len(ok(dict(a=row(lambda i: box(4, side=-1.))))) == 1 and len(ok(dict(a=row(lambda i: np.r_[box(4), box(1, 12)])))) == 1
    assert ok(dict(a=good, b=good)) == ["a and b hold the same boxes"] and ok(dict(t4b=good, t4b_wait=good)) == [] and len(ok(dict(c=good))) == 1; print("limits.py ok")


if __name__ == "__main__":
    if len(sys.argv) == 1:
        self_test()
    elif sys.argv[1] == "measure":
        measure(sys.argv[2], [a.split("=", 1) for a in sys.argv[3:]])
    else:
        folder, lim, frames = sys.argv[2:5]; P = {p.stem: load(p) for p in sorted(pathlib.Path(folder).glob("*.pkl"))}
        bad, note = judge(P, json.load(open(lim))["rows"], *span(frames, os.environ.get("FINAL_HELDOUT") == "approved")); print("\n".join(note + ["", *(bad or ["every row lies inside its limits"])])); raise SystemExit(1 if bad else 0)

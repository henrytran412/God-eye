"""How large a difference can a test with n cars show? From our TUMTraf development results; RESOLVE's labels are not used.

n cars are drawn with replacement from TUMTraf's 79, each with all its hits, misses and confidences in both systems. At RESOLVE no
car stays longer than a recording, so a car counts for at most CAP sweeps. False alarms are drawn in 5 s blocks and kept at
TUMTraf's rate per car sighting. Our versions lose points when a recording is short; "folder:name" therefore takes name.pkl from
recordings cut short, one folder per window (windows.sh of pull request #34), and "folder:10s" T4b from the 10 s windows of
laptop_window.py (pull request #38). Cars of one recording share light and weather, which this cannot know: true intervals are wider.

  PYTHONPATH=<folder of evaluate/> python power.py <TUMTraf checker folder> <north_only.json> new reference [new reference ...]
"""
import pathlib
import pickle
import sys

import numpy as np

from evaluate import records
from evaluate.matching import FP, MEASURES, build
from evaluate.metrics import GRID, R40
from evaluate.records import tumtraf

CAP, DRAWS, SIZES = 100, 600, (50, 100, 200, 300, 400)
SHOW = {"strict 3D": "3d@0.5", "BEV": "bev@0.5"}


whole = records.predictions


def predictions(root, name):
    """Every frame from the window whose middle is nearest. Frames without a window come from the long recording: the 24 of s02, and with
    10 s windows 56 more."""
    if ":" not in name: return whole(root, name)
    folder, name = name.rsplit(":", 1); P, best = list(whole(root, "t4b" if name == "10s" else name)), {}
    for p in [q for d in ("first", "second") for q in pathlib.Path(folder, d).glob("*_*.pkl")] if name == "10s" else []:          # its other folders hold trials
        a, b = map(int, p.stem.split("_")); assert a >= 540
        if b - a == 100:
            for i, (B, L) in zip(range(a, b), pickle.load(open(p, "rb"))["t4b"]):
                if abs(i - (a + b - 1) / 2) < best.get(i, (1e9,))[0]: best[i] = abs(i - (a + b - 1) / 2), (B[:, :9].tolist(), B[:, 9].tolist(), [int(x) for x in L])
    for p in sorted(pathlib.Path(folder).glob(f"*/{name}.pkl")):
        with open(p, "rb") as f: R = records.LazyPredictions(f).load()
        n = [int(r["metas"]["token"].rsplit("/", 1)[-1][:6]) for r in R]; mid = (n[0] + n[-1]) / 2; assert n[0] >= 540
        for i, r in zip(n, R):
            if abs(i - mid) < best.get(i, (1e9,))[0]: best[i] = abs(i - mid), r
    get = lambda v: v.tolist() if hasattr(v, "tolist") else v()
    for i, (_, r) in best.items(): P[i - 540] = r if name == "10s" else tuple(get(v) for v in (r["boxes_3d"].tensor, r["scores_3d"], r["labels_3d"]))
    assert len(P) == 1620 and len(best) == (1540 if name == "10s" else 1596), len(best); return P


records.predictions = predictions


def ap(w, hit, total, distance):
    tp, n = np.cumsum(w * hit), np.cumsum(w); k = n > 0; r, p = tp[k] / total, tp[k] / n[k]
    if not len(r): return 0.
    if distance: return float((np.maximum(np.interp(GRID, r, p, right=0) - .1, 0) / .9).mean() * 100)
    return float(np.append(np.maximum.accumulate(p[::-1])[::-1], 0)[np.searchsorted(r, R40)].mean() * 100)


def score(t, car, block, frame_block):
    """centre distance, strict 3D, BEV and cars found at one false alarm a frame, with weights per car and per block of frames"""
    views = (t.views * car).sum(); fw = block[frame_block]; rate = views / max((t.count * fw).sum(), 1e-9); out = []                # false alarms follow the number of sightings
    def w(o): return np.where(o >= 0, car[np.maximum(o, 0)], np.where(o == FP, fw[t.frame] * rate, 0.))
    v = {key: ap(w(t.owner[i]), t.owner[i] >= 0, views, axis == 0) for i, (key, axis, _) in enumerate(MEASURES)}
    o = t.owner[2]; x = w(o); bad = np.cumsum(x * (o == FP)); n = np.searchsorted(bad, rate * fw.sum(), side="right"); return np.array([np.mean([v[f"cd{d}"] for d in (.5, 1, 2, 4)]), v["3d@0.5"], v["bev@0.5"], 100 * (x * (o >= 0))[:n].sum() / views])


if __name__ == "__main__":
    root, north, *runs = sys.argv[1:]; rng = np.random.default_rng(0); T = {n: build(tumtraf(root, n, north), leave_one=False) for n in set(runs)}; t0 = T[runs[0]]; seq = [k[0] for k in t0.keys]; tm = np.array([k[2] for k in t0.keys])
    fb = np.unique([f"{s}{int((x - tm[seq.index(s)]) // 5)}" for s, x in zip(seq, tm)], return_inverse=True)[1]; nb = fb.max() + 1; cap = np.minimum(1, CAP / t0.views); same = score(t0, np.ones(len(t0.ids)), np.ones(nb), fb); from evaluate.metrics import average_precisions as plain
    q = plain(t0.owner, t0.count.sum()); assert np.allclose(same[:3], [q["centre"], q["3d@0.5"], q["bev@0.5"]], atol=.02), (same, q)          # equal weights give the evaluator's own values
    for a, b in zip(runs[::2], runs[1::2]):
        print(f"{a} minus {b}: half width of the 95% interval, and in brackets the true gain that is shown in 4 of 5 tests"); base = score(T[a], cap, np.ones(nb), fb) - score(T[b], cap, np.ones(nb), fb); print("   difference with each car capped: centre distance %.1f, strict 3D %.1f, BEV %.1f, cars found %.1f" % tuple(base))
        for n in SIZES:
            d = np.array([score(T[a], c, f, fb) - score(T[b], c, f, fb) for c, f in ((np.bincount(rng.integers(len(cap), size=n), minlength=len(cap)) * cap, np.bincount(rng.integers(nb, size=nb), minlength=nb).astype(float)) for _ in range(DRAWS))]); s = d.std(0)
            print(f"   {n:3d} cars: centre distance {1.96 * s[0]:.1f} ({2.8 * s[0]:.1f}), strict 3D {1.96 * s[1]:.1f} ({2.8 * s[1]:.1f}), BEV {1.96 * s[2]:.1f} ({2.8 * s[2]:.1f}), cars found {1.96 * s[3]:.1f} ({2.8 * s[3]:.1f})", flush=True)

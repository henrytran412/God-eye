"""T5 source-only experiment. Calibrate on train, evaluate validation once."""
import argparse
from collections import Counter
from dataclasses import dataclass
import json
import math
from pathlib import Path

import numpy as np

SEED, DRAWS = 20261231, 10000
METHODS = ("rf", "df", "yolo+rf", "yolo+df")


def iou(a, b):
    w = min(a[2], b[2])-max(a[0], b[0])
    h = min(a[3], b[3])-max(a[1], b[1])
    if min(w, h) <= 0:
        return 0.
    area = (a[2]-a[0])*(a[3]-a[1]) + (b[2]-b[0])*(b[3]-b[1])
    return w*h/(area-w*h)


def rank(dets, method, shift):
    # A constant shift to the alternative's log odds adjusts priority in a union.
    ranked = []
    for priority, name in enumerate(method.split("+")):
        for *box, p in dets[name]:
            score = p
            if priority:
                score = p/(p+(1-p)*math.exp(-shift))
            ranked.append((-score, priority, tuple(box)))
    kept = [[], []]
    for neg, source, box in sorted(ranked):
        if any(iou(box, other) >= .6 for other in kept[1-source]):
            continue
        kept[source].append(box)
        yield -neg, box


def events(row, mode, method, shift):
    targets = row["labels"]
    free = {j for j, b in enumerate(targets) if b[3]-b[1] >= 25}
    small = [b for b in targets if b[3]-b[1] < 25]
    for score, box in rank(row[mode], method, shift):
        fit, j = max(((iou(box, targets[j]), -j) for j in free), default=(0, 0))
        if fit >= .5:
            free.remove(-j)
            yield score, -j
        elif not any(iou(box, b) >= .5 for b in small):
            yield score, -1


@dataclass
class Curve:
    score: np.ndarray
    frame: np.ndarray
    label: np.ndarray

    @property
    def fp(self):
        return self.label < 0

    def prefix(self, budget):
        """All detections before the first FP in excess of the budget."""
        if self.fp.sum() < budget:
            raise ValueError("Prediction cache cannot reach the YOLO false-alarm budget")
        return int(np.searchsorted(self.fp.cumsum(), budget, side="right"))

    def hits(self, end):
        return {(int(f), int(j)) for f, j in zip(self.frame[:end], self.label[:end]) if j >= 0}


def curve(rows, mode, method, shift=0.):
    ranked = sorted(((-score, i, k, j) for i, row in enumerate(rows)
                     for k, (score, j) in enumerate(events(row, mode, method, shift))))
    return Curve(np.array([-s for s, *_ in ranked]), np.array([i for _, i, _, _ in ranked], int),
                 np.array([j for *_, j in ranked], int))


def counts(c, n, threshold):
    use = c.score >= threshold
    return (np.bincount(c.frame[use & ~c.fp], minlength=n),
            np.bincount(c.frame[use & c.fp], minlength=n))


def train(rows):
    out = {}
    for mode in ("day", "dark"):
        _, fp = counts(curve(rows, mode, "yolo"), len(rows), .30)
        out[mode] = {}
        for method in METHODS:
            trials = []
            for shift in (np.arange(-2, 2.01, .5) if "+" in method else [0.]):
                c = curve(rows, mode, method, shift)
                end = c.prefix(fp.sum())
                cut = float(c.score[end-1]) if end else 2.
                # If the boundary splits a tie, use the conservative threshold.
                if 0 < end < len(c.score) and cut == c.score[end]:
                    cut = math.nextafter(cut, math.inf)
                t, p = counts(c, len(rows), cut)
                trials.append(dict(hits=int(t.sum()), fp=int(p.sum()), cut=cut, shift=float(shift)))
            best = max(trials, key=lambda x: (x["hits"], -abs(x["shift"]), -x["shift"]))
            out[mode][method] = dict(**best, budget=int(fp.sum()))
    return out


def categories(rows, new):
    count = Counter()
    for i, j in new:
        h, w = rows[i]["size"]
        x1, y1, x2, y2, distance, occ, trunc = rows[i]["labels"][j]
        height = y2-y1
        count["small" if height < 50 else "mid" if height < 100 else "large"] += 1
        count["near" if distance < 40 else "middle" if distance < 80 else "far"] += 1
        count["hidden"] += occ > 0
        count["edge"] += trunc > 0 or min(x1, y1, w-x2, h-y2) <= 1
    return dict(count)


def interval(c, base_hits, base_fp, npos):
    """Paired frame draws. Recompute the YOLO budget in each draw."""
    rng = np.random.default_rng(SEED)
    fp, frame = c.fp, c.frame
    gains = np.empty(DRAWS)
    for k in range(DRAWS):
        n = len(npos)
        w = np.bincount(rng.integers(n, size=n), minlength=n)
        budget = w @ base_fp
        den = w @ npos
        weight = w[frame]
        cumulative = np.cumsum(weight*fp)
        if not den or not len(cumulative) or cumulative[-1] < budget:
            raise ValueError("Insufficient labels or predictions for a paired draw")
        end = int(np.searchsorted(cumulative, budget, side="right"))
        hits = weight[:end].sum() - (cumulative[end-1] if end else 0)
        gains[k] = 100*(hits - w @ base_hits)/den
    return np.percentile(gains, [2.5, 97.5]).tolist()


def evaluate(rows, settings):
    n = len(rows)
    npos = np.array([sum(b[3]-b[1] >= 25 for b in row["labels"]) for row in rows])
    out = dict(views=int(npos.sum()), frames=n, draws=DRAWS, seed=SEED)
    for mode in ("day", "dark"):
        base = curve(rows, mode, "yolo")
        t, p = counts(base, n, .30)
        baseline = base.hits(int((base.score >= .30).sum()))
        result = {"yolo": dict(hits=len(baseline), recall=100*len(baseline)/out["views"],
                               fp=int(p.sum()), fp_per_image=float(p.mean()))}
        for method in METHODS:
            s = settings[mode][method]
            c = curve(rows, mode, method, s["shift"])
            end = c.prefix(p.sum())
            found = c.hits(end)
            new = found-baseline
            fixed, alarms = counts(c, n, s["cut"])
            result[method] = dict(hits=len(found), recall=100*len(found)/out["views"],
                                  gain=100*(len(found)-len(baseline))/out["views"],
                                  fp=int(c.fp[:end].sum()), interval=interval(c, t, p, npos),
                                  new=len(new), lost=len(baseline-found), profile=categories(rows, new),
                                  fixed_hits=int(fixed.sum()), fixed_fp=int(alarms.sum()))
        out[mode] = result
    out["pass"] = {m: out["dark"][m]["gain"] >= 5 and out["dark"][m]["interval"][0] > 0
                   and out["day"][m]["gain"] >= -1 for m in METHODS}
    return out


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("folder", type=Path)
    parser.add_argument("part", choices=["train", "val"])
    args = parser.parse_args()
    root, part = args.folder, args.part
    manifest = json.loads((root/"sample.json").read_text())
    keys = sorted(manifest[part])
    assert len(set(keys)) == len(keys) == 600
    rows = [json.loads((root/part/(key+".json")).read_text()) for key in keys]
    assert [r["key"] for r in rows] == keys
    settings = root/"settings.json"
    result = train(rows) if part == "train" else evaluate(rows, json.loads(settings.read_text()))
    path = settings if part == "train" else root/"result.json"
    path.write_text(json.dumps(result, indent=2, allow_nan=False))
    print(path.read_text())


if __name__ == "__main__":
    main()

"""Pooled DAIR car calibration. Put code/edge/t5 from PR 29 on PYTHONPATH."""
import json
from pathlib import Path
import sys

import numpy as np

from score import curve


def table(folder):
    keys = sorted(json.loads((folder/"sample.json").read_text())["train"])
    assert len(set(keys)) == len(keys) == 600
    rows = [json.loads((folder/"train"/(key+".json")).read_text()) for key in keys]
    assert [r["key"] for r in rows] == keys
    def alarms(model):
        curves = [curve(rows, mode, model) for mode in ("day", "dark")]
        return np.sort(np.concatenate([c.score[c.fp] for c in curves]))[::-1]

    yolo, rf = alarms("yolo"), alarms("rf")
    # The midpoint between adjacent false alarms leaves exactly k false alarms.
    # If YOLO steps share k, keep the first threshold (always preserve 0.30).
    anchors = {}
    for level in [30, *range(5, 100, 5)]:
        k = int(np.sum(yolo >= level/100))
        assert k < len(rf)
        if k:
            anchors.setdefault(k, level/100)
    points = [(0., 0.)]
    for k in sorted(anchors, reverse=True):
        x = float((rf[k-1]+rf[k])/2)
        assert rf[k] < x <= rf[k-1]
        points.append((x, anchors[k]))
    points.append((1., 1.))
    x, y = np.array(points).T
    assert np.all(np.diff(x) > 0) and np.all(np.diff(y) > 0)
    budget = int(np.sum(yolo >= .30))
    assert np.sum(np.interp(rf, x, y) >= .30) == budget
    return dict(rf=x.tolist(), yolo=y.tolist(), at_030=budget)


if __name__ == "__main__":
    values = table(Path(sys.argv[1]))
    Path(sys.argv[2]).write_text(json.dumps(values, indent=2))
    print(values)

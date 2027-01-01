"""Test the default TensorRT builder on source training pictures only."""
import argparse
import json
from pathlib import Path

import numpy as np


def compare(reference, candidate, cut):
    """Pair nearest edges first within 20 px. Count unmatched boxes separately."""
    a, b = [np.array([r for r in rows if r[4] >= cut]).reshape(-1, 5)
            for rows in (reference, candidate)]
    diff = np.abs(a[:, None, :] - b[None, :, :])
    edge, score = diff[:, :, :4].max(2), diff[:, :, 4]
    used_a, used_b = set(), set()
    changed = position = confidence = 0
    for k in np.argsort(edge, axis=None, kind="stable"):
        i, j = np.unravel_index(k, edge.shape)
        if edge[i, j] > 20:
            break
        if i in used_a or j in used_b:
            continue
        used_a.add(i)
        used_b.add(j)
        moved = edge[i, j] > 1
        rescored = score[i, j] > .01
        position += int(moved)
        confidence += int(rescored)
        changed += int(moved or rescored)
    pairs = len(used_a)
    return np.array([len(a), pairs, position, confidence, changed, len(a)-pairs, len(b)-pairs])


def main():
    import cv2
    import torch
    from source import OUT, image, darken
    from detect import Detector, benchmark

    parser = argparse.ArgumentParser()
    parser.add_argument("folder", type=Path)
    parser.add_argument("build", choices=["fast16", "fast32"])
    parser.add_argument("--time", action="store_true")
    args = parser.parse_args()
    cv2.setNumThreads(1)
    torch.set_num_threads(1)
    keys = json.loads((OUT/"sample.json").read_text())["train"]
    assert len(set(keys)) == len(keys) == 600
    with torch.inference_mode():
        net = Detector("rf", args.folder/args.build)
        if args.time:
            benchmark([net], [image(key) for key in keys[:25]]*4)
            return
        totals = {}
        for i, key in enumerate(keys):
            row = json.loads((OUT/"train"/(key+".json")).read_text())
            assert row["key"] == key
            im = image(key)
            for mode, data in (("day", im), ("dark", darken(im, key))):
                pred = net(data)
                if not all(torch.isfinite(t).all() for t in net.outputs.values()):
                    raise ValueError(f"Nonfinite output on {key}")
                for cut in (.05, .30, .4703792333602905 if mode == "day" else .418507844209671):
                    counts = compare(row[mode]["rf"], pred, cut)
                    totals.setdefault((mode, cut), np.zeros(7, int))[:] += counts
            if (i+1) % 100 == 0:
                print(i+1, flush=True)
        print("reference pairs edge confidence either lost added")
        for (mode, cut), counts in totals.items():
            print(args.build, mode, cut, *counts)


if __name__ == "__main__":
    main()

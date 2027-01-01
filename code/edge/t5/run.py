"""Run a bounded, resumable DAIR job from the queue. Read each validation image once."""
import argparse
import json
import time

import cv2
import numpy as np
import torch

from source import OUT, darken, image, labels, split
from detect import Detector, benchmark, preprocess


def smoke(models, key):
    im = image(key)
    for model in models:
        data = preprocess(model.name, im)
        out = model.forward(data)
        arrays = {k: v.cpu().numpy() for k, v in out.items()}
        assert all(np.isfinite(v).all() for v in arrays.values())
        np.savez(OUT/(model.name+"-check.npz"), images=data, **arrays)
        print(model.name, im.shape, [v.shape for v in arrays.values()], len(model(im)), flush=True)


def record(models, key):
    im = image(key)
    dim = darken(im, key)
    out = {"key": key, "size": im.shape[:2], "labels": labels(key)}
    for mode, data in (("day", im), ("dark", dim)):
        out[mode] = {m.name: m(data) for m in models}
    return out


@torch.inference_mode()
def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("part", choices=["smoke", "train", "val", "time"])
    parser.add_argument("start", type=int, nargs="?", default=0)
    parser.add_argument("stop", type=int, nargs="?", default=600)
    args = parser.parse_args()
    cv2.setNumThreads(1)
    torch.set_num_threads(1)
    samples = split()
    assert samples == json.loads((OUT/"sample.json").read_text())
    models = [Detector(k, OUT) for k in ("yolo", "rf", "df")]
    if args.part == "smoke":
        return smoke(models, samples["train"][0])
    if args.part == "time":
        # Keep only a small ring of decoded pictures in shared memory.
        images = [image(k) for k in samples["train"][:25]]
        benchmark(models, images*4)
        return
    assert 0 <= args.start < args.stop <= 600
    path = OUT/args.part
    path.mkdir(exist_ok=True)
    start = time.monotonic()
    for i in range(args.start, args.stop):
        key = samples[args.part][i]
        target = path/(key+".json")
        if target.exists():
            assert json.loads(target.read_text())["key"] == key
            continue
        if time.monotonic()-start > 750:
            raise TimeoutError(f"Resume at {i}")
        data = record(models, key)
        tmp = target.with_suffix(".tmp")
        tmp.write_text(json.dumps(data, allow_nan=False))
        tmp.replace(target)
        if (i+1) % 25 == 0:
            print(args.part, i+1, "elapsed seconds", round(time.monotonic()-start, 2), flush=True)
    print(args.part, args.start, args.stop, "complete", flush=True)


if __name__ == "__main__":
    main()

"""DAIR camera labels and a deterministic low-exposure simulation."""
import hashlib
import json
from pathlib import Path

import cv2
import numpy as np

DATA = Path("/home/sjsujetson/data/dair-v2x/single-infrastructure-side")
OUT = Path("/home/sjsujetson/godeye/out/exp/t5")
SEED = 20261231
LUT = np.rint(255 * ((np.arange(256) / 255)**2.2 / 8)**(1/2.2)).astype(np.uint8)


def split():
    ids = json.loads((DATA / "split_data.json").read_text())
    ids = ids.get("batch_split", ids)
    samples = {}
    for i, part in enumerate(("train", "val")):
        pool = sorted(ids[part])
        if len(set(pool)) != len(pool):
            raise ValueError("Duplicate frame")
        rng = np.random.default_rng(SEED+i)
        samples[part] = [pool[j] for j in rng.choice(len(pool), 600, replace=False)]
    if set(samples["train"]) & set(samples["val"]):
        raise ValueError("Split overlap")
    return samples


def image(key):
    im = cv2.imread(str(DATA/"image"/(key+".jpg")))
    if im is None:
        raise FileNotFoundError(key)
    return im


def darken(im, key):
    # Three stops in linear light with gamma 2.2, then shared luma read noise.
    rng = np.random.default_rng(SEED+int(key))
    noise = np.rint(rng.standard_normal(im.shape[:2], dtype=np.float32)*5).astype(np.int16)
    low = cv2.LUT(im, LUT)
    return np.clip(low + noise[:, :, None], 0, 255).astype(np.uint8)


def labels(key):
    boxes = []
    for o in json.loads((DATA/"label"/"camera"/(key+".json")).read_text()):
        if o["type"] not in ("Car", "Van"):
            continue
        box = [float(o["2d_box"][k]) for k in ("xmin", "ymin", "xmax", "ymax")]
        loc = o["3d_location"]
        distance = float(np.hypot(float(loc["x"]), float(loc["y"])))
        boxes.append([*box, distance, int(o["occluded_state"]), int(o["truncated_state"])])
    return boxes


if __name__ == "__main__":
    cv2.setNumThreads(1)
    samples = split()
    manifest = OUT / "sample.json"
    manifest.write_text(json.dumps(samples))
    print("sample SHA256", hashlib.sha256(manifest.read_bytes()).hexdigest())
    for index, key in enumerate(samples["train"][:3]):
        im = image(key)
        print(key, im.shape, len(labels(key)), "cars and vans")
        preview = np.concatenate((im, darken(im, key)), axis=1)
        assert cv2.imwrite(str(OUT / f"example{index+1}.jpg"),
                           cv2.resize(preview, None, fx=.5, fy=.5, interpolation=cv2.INTER_AREA))

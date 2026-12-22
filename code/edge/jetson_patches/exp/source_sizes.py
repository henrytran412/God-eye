"""Car size priors and clip ranges from DAIR-V2X-I TRAINING labels (source domain only).

DAIR labels every car twice: label/camera (fitted for the camera view) and
label/virtuallidar (fitted in the LiDAR frame). The two disagree on width and height.
v5's hand-typed prior, 4.25 x 1.70 x 1.40 m, matches the camera set. A car on the road is
the size its LiDAR-frame box says: production cars are about 1.75-1.9 m wide and
1.45-1.65 m tall, and almost none are 1.36 m tall.

Writes size_<set>.json (medians, in lidar_size_stats.py's layout) and clip_<set>.json
(1st-99th percentile) for each set.

  python3 source_sizes.py <single-infrastructure-side> --out DIR
"""
import argparse
import json
import os

import numpy as np

ap = argparse.ArgumentParser(); ap.add_argument("root"); ap.add_argument("--out", required=True)
a = ap.parse_args()
assert "dair-v2x" in a.root
split = json.load(open(os.path.join(a.root, "split_data.json")))
ids = split.get("batch_split", split)["train"]
for name in ("camera", "virtuallidar"):
    S, types = {}, {}
    for i in ids[::5]:
        for o in json.load(open(os.path.join(a.root, "label", name, i + ".json"))):
            d = o["3d_dimensions"]
            S.setdefault(o["type"], []).append([float(d["l"]), float(d["w"]), float(d["h"])])
    for t in ("Car", "Van", "Truck", "Bus"):
        v = np.array(S.get(t, np.zeros((0, 3)))); v = v[(v > 0).all(1)] if len(v) else v
        if len(v):
            print(f"SIZES {name} {t} n={len(v)} L/W/H p1 p50 p99", np.percentile(v, [1, 50, 99], 0).round(2).T.tolist())
        if len(v):
            q = np.percentile(v, [1, 50, 99], 0).round(3)
            types[t] = {k: q[:, j].tolist() for j, k in enumerate(("length", "width", "height"))}
        if t == "Car":
            q = np.percentile(v, [1, 50, 99], 0).round(3)
            K = ("length", "width", "height")
            json.dump({k: {"median": float(q[1, j])} for j, k in enumerate(K)}, open(f"{a.out}/size_{name}.json", "w"))
            json.dump({k: [float(q[0, j]), float(q[2, j])] for j, k in enumerate(K)}, open(f"{a.out}/clip_{name}.json", "w"))
    json.dump(types, open(f"{a.out}/types_{name}.json", "w"))

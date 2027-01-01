"""Two constants for combine.py, from DAIR-V2X-I only: what a score is worth, and where cars end and trucks begin.

The model was trained on DAIR's training frames, so its scores are judged on the validation frames. Length comes from training labels.

  python3 source_score.py dair.pkl source_score.json
"""
import json
import pickle
import sys

import numpy as np
from evaluators.kitti_utils.eval import d3_box_overlap
from sklearn.isotonic import IsotonicRegression

from dair_gate import camera_boxes, truth
from detect import calib

d = pickle.load(open(sys.argv[1], "rb")); root = d["args"]["root"]
cars, big = [], []
for f in json.load(open(f"{root}/split_data.json"))["train"][::5]:
    for o in json.load(open(f"{root}/label/virtuallidar/{f}.json")):
        if o["type"] in ("Car", "Van", "Truck", "Bus"):
            (cars if o["type"] in ("Car", "Van") else big).append(float(o["3d_dimensions"]["l"]))
grid = np.arange(4, 9, .05)
length = float(grid[np.argmin([np.mean(np.array(cars) > g) + np.mean(np.array(big) <= g) for g in grid])])
S, Y = [], []
for f, (b, s, c) in d["boxes"].items():
    k = (c == 2) & (b[:, 4] <= length); b, s = b[k], s[k]
    if not len(b):
        continue
    K, R, t = calib(root, f); _, G = truth(root, f, R, t)
    kind = [o["type"] in ("Car", "Van") for o in json.load(open(f"{root}/label/virtuallidar/{f}.json")) if float(o["3d_dimensions"]["l"]) > 0]
    G = G[np.array(kind, bool)]; free = np.ones(len(G), bool)
    row = lambda q: np.c_[camera_boxes(q, R, t)[0], camera_boxes(q, R, t)[1], camera_boxes(q, R, t)[2]].astype(np.float64)
    I = d3_box_overlap(row(b), row(G)) if len(G) else np.zeros((len(b), 0))
    for i in np.argsort(-s):                                 # one label answers for one box
        j = int(np.argmax(I[i] * free)) if len(G) else -1; ok = j >= 0 and free[j] and I[i, j] >= .5
        if ok:
            free[j] = False
        S.append(float(s[i])); Y.append(ok)
S, Y = np.array(S), np.array(Y, float)
q = np.linspace(.1, 1, 19); conf = IsotonicRegression(y_min=.01, y_max=.99, out_of_bounds="clip").fit(S, Y).predict(q)
json.dump(dict(max_car_length=round(length, 2), score_q=q.round(3).tolist(), conf_q=conf.round(4).tolist(), boxes=len(S)), open(sys.argv[2], "w"))
print(f"{len(S)} car boxes; longest car {length:.2f} m: {100 * np.mean(np.array(cars) > length):.1f}% of {len(cars)} cars are longer, {100 * np.mean(np.array(big) <= length):.1f}% of {len(big)} trucks and buses shorter")
for a, b in zip(q[:-1:2], q[2::2]):
    k = (S >= a) & (S < b); print(f"  score {a:.2f}-{b:.2f}: {k.sum():6d} boxes, right (3D IoU 0.5) {100 * Y[k].mean() if k.any() else 0:.0f}%")

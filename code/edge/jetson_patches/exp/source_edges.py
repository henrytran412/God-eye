"""How a YOLO box differs from the projected cuboid of the same car, measured on SOURCE data.

A labelled cuboid has square corners; a car does not, so the cuboid's outline reaches past
the box a 2D detector draws. Fitting a cuboid to the raw 2D box therefore pushes it away
from the camera. This measures the four edge offsets on DAIR-V2X-I training images with
their labels, as fractions of the 2D box. It opens no target image, cloud or label.

  python3 source_edges.py <source config> --weights yolo.pt --out edges.json [--n 400]
"""
import argparse
import json
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
import mmcv
import numpy as np
from torchpack.utils.config import configs
from ultralytics import YOLO
from mmdet3d.datasets import build_dataset
from mmdet3d.utils import recursive_eval

import label_free_teacher as T

ap = argparse.ArgumentParser()
ap.add_argument("config"); ap.add_argument("--weights", required=True); ap.add_argument("--out", required=True)
ap.add_argument("--n", type=int, default=400); ap.add_argument("--imgsz", type=int, default=640)
a = ap.parse_args()
configs.load(a.config, recursive=True)
cfg = mmcv.Config(recursive_eval(configs), filename=a.config)
d = cfg.data.test
d["dataset"]["ann_file"] = d["dataset"]["ann_file"].replace("infos_val", "infos_train")
assert "dair-v2x" in d["dataset"]["ann_file"]
ds = build_dataset(d); W, H = d["dataset"]["W"], d["dataset"]["H"]
model, E, down = YOLO(a.weights), [], []
for i in np.linspace(0, len(ds) - 1, a.n).astype(int):
    info, cam = ds.infos[i], ds.choose_cams()[0]
    sid = info["sample_token"].rsplit("/", 1)[-1].split(".")[0]
    # LiDAR-frame labels: the camera set that get_gt returns has cars about 0.2 m too short
    g = np.array([[*(float(o["3d_location"][k]) for k in "xyz"), *(float(o["3d_dimensions"][k]) for k in "wlh"),
                   float(o["rotation"])] for o in json.load(open(os.path.join(ds.data_root, "label/virtuallidar", sid + ".json")))
                  if o["type"] == "Car"])
    if not len(g):
        continue
    K = np.asarray(info["cam_infos"][cam]["calibrated_sensor"]["camera_intrinsic"], float)
    l2c = np.asarray(ds.load_lidar2camera_mat(info["lidar_infos"]["LIDAR_TOP"]["filename"], ds.data_root), float)
    p = np.stack([T.project_boxes(b[:1], b[1:2], b[2] - b[5] / 2, b[6:7], b[3], b[4], b[5], K, l2c, W, H)[0][0] for b in g])
    r = model.predict(os.path.join(ds.data_root, info["cam_infos"][cam]["filename"]), conf=0.3, classes=[2],
                      imgsz=a.imgsz, verbose=False)[0].boxes
    for q in r.xyxy.cpu().numpy():
        iw = np.clip(np.minimum(p[:, 2], q[2]) - np.maximum(p[:, 0], q[0]), 0, None)
        ih = np.clip(np.minimum(p[:, 3], q[3]) - np.maximum(p[:, 1], q[1]), 0, None)
        iou = iw * ih / ((p[:, 2] - p[:, 0]) * (p[:, 3] - p[:, 1]) + (q[2] - q[0]) * (q[3] - q[1]) - iw * ih)
        o = np.sort(iou)
        # one clear partner, away from the image border and from other cars
        if o[-1] < 0.6 or (len(o) > 1 and o[-2] > 0.1) or q[0] < 5 or q[1] < 5 or q[2] > W - 5 or q[3] > H - 5:
            continue
        w, h = q[2] - q[0], q[3] - q[1]
        E.append((p[iou.argmax()] - q) / [w, h, w, h])
        gb = g[iou.argmax()]
        down.append(np.degrees(np.arctan2(np.linalg.inv(l2c)[2, 3] - (gb[2] - gb[5] / 2), np.hypot(gb[0], gb[1]))))
E, down = np.array(E), np.array(down)
print(len(E), "matched source cars; edge offsets (left, top, right, bottom), fraction of 2D box")
print("  median", np.median(E, 0).round(3), " IQR", (np.percentile(E, 75, 0) - np.percentile(E, 25, 0)).round(3))
bins = []
for lo, hi in ((0, 5), (5, 10), (10, 20), (20, 90)):
    m = (down >= lo) & (down < hi)
    if m.sum() > 20:
        bins.append([lo, hi, np.median(E[m], 0).round(4).tolist()])
        print(f"  looking down {lo}-{hi} deg: n {m.sum()}, median", np.median(E[m], 0).round(3))
json.dump({"bins": bins, "edges": np.median(E, 0).round(4).tolist(), "n": len(E), "weights": os.path.basename(a.weights),
           "imgsz": a.imgsz}, open(a.out, "w"))

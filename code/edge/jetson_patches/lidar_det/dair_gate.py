"""Does the port reproduce the published DAIR-V2X-I result? Follows dair2kitti.py and mmdetection3d 0.17.1's KittiDataset.

0.17.1 only computes 11-point AP, so the published car numbers (63.07 / 54.00 / 54.01) are 11-point. R40 is printed next to it.

  python3 dair_gate.py dair.pkl [more.pkl]      needs ~/bevfusion on the path for the KITTI evaluator
"""
import json
import pickle
import sys

import numpy as np
from evaluators.kitti_utils.eval import eval_class, get_mAP, get_mAP_R40

from detect import H, W, calib
from pointpillars import CLASSES

NAMES = ("Car", "Pedestrian", "Cyclist")                    # the evaluator's order
IOU = np.array([[[.5, .25, .25]] * 3])                      # [overlap set, metric, class]
PUBLISHED = dict(Car=(63.07, 54.00, 54.01), Pedestrian=(38.53, 37.20, 37.28), Cyclist=(38.46, 22.60, 22.49))


def camera_boxes(b, R, t):
    """x, y, bottom z, w, l, h, yaw -> KITTI's location, (l, h, w) and rotation_y, with dair2kitti's swapped sides."""
    return b[:, :3] @ R.T + t, b[:, [3, 5, 4]], -b[:, 6]


def image_boxes(loc, dim, ry, K):
    s = np.array([(x, y, z) for x in (-.5, .5) for y in (-1, 0) for z in (-.5, .5)])
    p = dim[:, None] * s[None]; c, n = np.cos(ry)[:, None], np.sin(ry)[:, None]
    q = np.stack([c * p[..., 0] + n * p[..., 2], p[..., 1], -n * p[..., 0] + c * p[..., 2]], -1) + loc[:, None]
    uv = q @ K.T; uv = uv[..., :2] / uv[..., 2:]
    return np.concatenate([uv.min(1), uv.max(1)], 1)


def truth(root, frame, R, t):
    L = [o for o in json.load(open(f"{root}/label/virtuallidar/{frame}.json")) if float(o["3d_dimensions"]["l"]) > 0]
    v = lambda o, k, n: [float(o[k][x]) for x in n]
    b = np.array([v(o, "3d_location", "xyz") + v(o, "3d_dimensions", "wlh") + [float(o["rotation"])] for o in L]).reshape(-1, 7)
    b[:, 2] -= b[:, 5] / 2
    loc, dim, ry = camera_boxes(b, R, t); name = [o["type"].title() for o in L]
    return dict(name=np.array(["Car" if n in ("Truck", "Van", "Bus") else n for n in name]), location=loc, dimensions=dim, rotation_y=ry,
                bbox=np.array([v(o, "2d_box", ("xmin", "ymin", "xmax", "ymax")) for o in L]).reshape(-1, 4), alpha=np.zeros(len(L)),
                truncated=np.array([float(o["truncated_state"]) for o in L]), occluded=np.array([float(o["occluded_state"]) for o in L])), b


def predicted(b, s, c, K, R, t):
    loc, dim, ry = camera_boxes(b, R, t); q = image_boxes(loc, dim, ry, K)
    k = (q[:, 0] < W) & (q[:, 1] < H) & (q[:, 2] > 0) & (q[:, 3] > 0) & ((b[:, :3] > (0, -40, -3)) & (b[:, :3] < (70.4, 40, 0))).all(1)
    q = np.clip(q, 0, [W, H, W, H])[k]
    return dict(name=np.array([CLASSES[i] for i in c[k]]), location=loc[k], dimensions=dim[k], rotation_y=ry[k], score=s[k],
                bbox=q, alpha=np.zeros(k.sum()), truncated=np.zeros(k.sum()), occluded=np.zeros(k.sum()))


def main(path):
    d = pickle.load(open(path, "rb")); gt, dt, err = [], [], []
    for f, (b, s, c) in d["boxes"].items():
        K, R, t = calib(d["args"]["root"], f); g, G = truth(d["args"]["root"], f, R, t); gt.append(g); dt.append(predicted(b, s, c, K, R, t))
        car = G[g["name"] == "Car"]                          # convention check in the LiDAR frame: confident cars against the nearest label
        for x in b[(c == 2) & (s > .5)]:
            e = np.hypot(*(car[:, :2] - x[:2]).T)
            if len(e) and e.min() < 1:
                y = car[e.argmin()]; err.append([*(x[:6] - y[:6]), abs((x[6] - y[6] + np.pi / 2) % np.pi - np.pi / 2)])
    p = eval_class(gt, dt, [0, 1, 2], [0, 1, 2], 2, IOU)["precision"][:, :, 0]
    print(f"{path}: {len(gt)} frames, 3D AP easy / moderate / hard")
    for i, n in enumerate(NAMES):
        f3 = lambda v: " / ".join(f"{x:6.2f}" for x in v)
        print(f"  {n:11s} 11-point {f3(get_mAP(p[i]))}   published {f3(PUBLISHED[n])}   R40 {f3(get_mAP_R40(p[i]))}")
    print("  confident cars minus nearest label, median (x, y, bottom z, w, l, h, yaw mod 180):", np.round(np.median(err, 0), 3), len(err), "pairs", flush=True)


if __name__ == "__main__":
    for path in sys.argv[1:]:
        main(path)

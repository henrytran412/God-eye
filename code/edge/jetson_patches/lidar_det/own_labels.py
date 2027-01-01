"""A run's own cars in place of labels, in the form the checked scoring reads (evaluate_checked/). So a live run can be measured against our
offline boxes, and no label file is opened. What both runs get wrong stays invisible.

  python own_labels.py RUN.pkl DATASET OUT [--cut 0.45]       DATASET holds calib/ and frame_index.json (frames 540-2159 are used)
  echo {} > OUT/none.json; mkdir OUT/pkl; cp NEW.pkl OLD.pkl OUT/pkl/
  CHECKED_DATA=OUT NORTH_ONLY=OUT/none.json python score_fixed.py NEW OLD      and compare_fixed.py; RUN itself must get 100
Needs final/ and evaluate_checked/ on PYTHONPATH.
"""
import argparse
import json
import os

import numpy as np

import frames
import geom
from loadpkl import load

FIRST, LAST = 540, 2160


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("run"); ap.add_argument("dataset"); ap.add_argument("out"); ap.add_argument("--cut", type=float, default=.45); a = ap.parse_args()
    run, tokens = load(a.run, True); tokens = list(tokens); index = f"{a.dataset}/frame_index.json"; assert frames.numbers(tokens) == list(range(FIRST, LAST)), "other frames"
    times, rec = frames.times(tokens, index), frames.recordings(tokens, index); os.makedirs(f"{a.out}/ev/label_2", exist_ok=True); n = 0
    cars = [np.array([[*b[:7], s] for b, s, l in zip(B, S, L) if l == 0 and s > a.cut], float).reshape(-1, 8) for B, S, L in run]
    for s, (lo, hi) in rec.items():
        name = [[""] * len(c) for c in cars[lo:hi]]                       # one name per car, so that a comparison can leave out one car
        for tr in geom.track([np.c_[c[:, :2], np.tile([.6, .4], (len(c), 1)), c[:, 7]] for c in cars[lo:hi]], times[lo:hi], max_gap=3.):
            n += 1
            for f, d in zip(tr["frames"], tr["det"]):
                if d >= 0:
                    name[f][d] = f"car{n}"
        rows = []
        for i in range(lo, hi):
            f = f"{FIRST + i:06d}"; c = json.load(open(f"{a.dataset}/calib/virtuallidar_to_camera/{f}.json")); R, t = np.array(c["rotation"], float).reshape(3, 3), np.array(c["translation"], float).reshape(3)
            K = np.array(json.load(open(f"{a.dataset}/calib/camera_intrinsic/{f}.json"))["cam_K"], float).reshape(3, 3); objs, lines = [], []
            for (x, y, z, w, l, h, yaw, _), car in zip(cars[i], name[i - lo]):
                co, si = np.cos(yaw), np.sin(yaw); p = np.array([(x + co * u * l / 2 - si * v * w / 2, y + si * u * l / 2 + co * v * w / 2, z + q * h) for u in (1, -1) for v in (1, -1) for q in (0, 1)]) @ R.T + t
                e = p @ K.T; e = np.clip(e[:, :2] / e[:, 2:], 0, [1919, 1199]); m = R @ [x, y, z] + t; objs.append([car, "Car", x, y, z + h / 2, l, w, h, yaw])
                lines.append("Car 0 0 0 " + " ".join(f"{v:.6f}" for v in (*e.min(0), *e.max(0), h, w, l, *m, .5 * np.pi - yaw)))
            open(f"{a.out}/ev/label_2/{f}.txt", "w").write("\n".join(lines)); rows.append(dict(frame=FIRST + i, seq=s, t=float(times[i]), R=R.tolist(), tr=t.tolist(), K=K.tolist(), objs=objs))
        json.dump(rows, open(f"{a.out}/obj_{s}.json", "w"))
    print(f"{a.out}: {sum(map(len, cars))} boxes of {n} cars")


if __name__ == "__main__":
    main()

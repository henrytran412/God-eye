"""Time of the live version, one frame at a time: from a picture and its points in memory to tracked 3D cars. Run it alone on the board.

  python3 live_time.py CONFIG ENGINE [--lidars south|both] [--detector WEIGHTS] [--frames N] [--out boxes.pkl]

Reading the files is not counted, since a live system gets both from the sensors. V2XFusion itself is not run: in the live version the cars do
not depend on it. --detector also runs the published LiDAR detector (lidar_det/) after the picture, the way T4b needs it.
With both LiDARs, NORTH is the folder of aligned north points and NORTH4 the same with intensity, which the detector needs.
"""
import argparse
import os
import pickle
import resource
import time

import cv2
import numpy as np
import torch

import live_step
import propose as P
from yolo_trt import Yolo


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("config"); ap.add_argument("engine"); ap.add_argument("--detector"); ap.add_argument("--out")
    ap.add_argument("--lidars", default="south", choices=["south", "both"]); ap.add_argument("--frames", type=int, default=0, help="first N of each recording; 0: all")
    a = ap.parse_args(); os.environ["LIDARS"] = a.lidars; todo, ds, times = live_step.recordings(a.config); net, cam = Yolo(a.engine), ds.choose_cams()[0]
    free = lambda: int(next(x for x in open("/proc/meminfo") if x.startswith("MemAvailable")).split()[1]) / 1024
    if a.detector:
        import detect
        from pointpillars import PointPillars
        pp, plane = PointPillars(a.detector), detect.road_plane(os.environ.get("ROAD", os.path.join(live_step.HERE, "inputs/road_s02.pkl")))
        lift = lambda q: (detect.SOURCE_ROAD - q[:, :2] @ plane[:2] - plane[2]).astype(np.float32); root = ds.data_root
    ms, out, low = [], {}, free()
    for name, live, fr in todo:
        for i in fr[:a.frames or None]:
            info = ds.infos[i]; f = f"{i + 540:06d}"; im = cv2.imread(os.path.join(ds.data_root, info["cam_infos"][cam]["filename"])); pts = P.load(i)[0]; assert im is not None
            if a.detector:
                Q = detect.cloud(root, f, a.lidars, os.environ.get("NORTH4")); cal = detect.calib(root, f)
            if not ms and not out:                          # the first call of everything is slow and says nothing about later ones
                for _ in range(5): net(im)
                if a.detector: pp(Q[detect.in_image(Q, *cal)])
            t = [time.perf_counter()]; boxes = net(im); t.append(time.perf_counter()); out[i] = live.step(times[i], pts, [b[:5] for b in boxes]); t.append(time.perf_counter())
            if a.detector:
                Q = Q[detect.in_image(Q, *cal)]; Q[:, 2] += lift(Q); b, *_ = pp(Q); b[:, 2] -= lift(b); t.append(time.perf_counter())
            ms.append((i, name, *(1e3 * np.diff(t)), 1e3 * (t[-1] - t[0]))); low = min(low, free())
    head = ["image detector", "box step", *(["LiDAR detector"] if a.detector else []), "all"]; V = np.array([m[2:] for m in ms]); day = np.array([m[1] != "s04" for m in ms]); n2 = np.array([len(out[m[0]]) for m in ms])
    print(f"LiDARs: {a.lidars}; {len(ms)} frames, one at a time; {n2.mean():.1f} cars a frame"); print(f"{'ms':16s}" + "".join(f"{x:>10s}" for x in ("median", "mean", "95%", "max", "day mean", "night mean")))
    for k, h in enumerate(head):
        print(f"{h:16s}" + "".join(f"{x:10.1f}" for x in (*np.percentile(V[:, k], 50, keepdims=True), V[:, k].mean(), *np.percentile(V[:, k], 95, keepdims=True), V[:, k].max(), V[day, k].mean(), V[~day, k].mean())))
    print(f"frames over 100 ms: {(V[:, -1] > 100).mean():.1%}; memory of this process {resource.getrusage(resource.RUSAGE_SELF).ru_maxrss / 1024:.0f} MB, PyTorch's GPU share {torch.cuda.max_memory_reserved() / 2**20:.0f} MB, lowest free memory of the board {low:.0f} MB")
    if a.out:
        pickle.dump(dict(boxes=out, ms=ms, head=head), open(a.out, "wb"))


if __name__ == "__main__":
    main()

"""Time of the live version, one frame at a time: from a picture and its points in memory to tracked 3D cars. Run it alone on the board.

  python3 live_time.py CONFIG ENGINE [--lidars south|both] [--detector WEIGHTS [--engine2 ENGINE] [--plan one|box|all]
      [--ten OURS.pkl SOURCE.json]] [--frames N] [--out boxes.pkl]

Reading the files is not counted, since a live system gets both from the sensors. V2XFusion itself is not run: in the live version the cars do
not depend on it. --detector also runs the published LiDAR detector (lidar_det/) after the picture, the way T4b needs it.
--plan: the LiDAR detector after the rest (one), at the same time as the box step (box: one uses the GPU, the other the CPU), or from the start (all).
--ten: with the refit step, which makes it the live version 10. OURS.pkl only gives V2XFusion's trucks and buses, which that step needs.
With both LiDARs, NORTH is the folder of aligned north points and NORTH4 the same with intensity, which the detector needs.
"""
import argparse
import gc
import os
import pickle
import resource
import time
from concurrent.futures import ThreadPoolExecutor

import cv2
import numpy as np
import torch

import live_step
import propose as P
from yolo_trt import Yolo


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("config"); ap.add_argument("engine"); ap.add_argument("--detector"); ap.add_argument("--out")
    ap.add_argument("--engine2", help="TensorRT engine of the LiDAR detector; without it PyTorch"); ap.add_argument("--plan", default="one", choices=["one", "box", "all"]); ap.add_argument("--ten", nargs=2)
    ap.add_argument("--lidars", default="south", choices=["south", "both"]); ap.add_argument("--frames", type=int, default=0, help="first N of each recording; 0: all")
    a = ap.parse_args(); os.environ["LIDARS"] = a.lidars; todo, ds, times = live_step.recordings(a.config); net, cam = Yolo(a.engine), ds.choose_cams()[0]
    free = lambda: int(next(x for x in open("/proc/meminfo") if x.startswith("MemAvailable")).split()[1]) / 1024
    if a.detector:
        import detect
        from pointpillars import PointPillars
        from pointpillars_trt import fast
        pp, plane = fast(a.detector, a.engine2) if a.engine2 else PointPillars(a.detector), detect.road_plane(os.environ.get("ROAD", os.path.join(live_step.HERE, "inputs/road_s02.pkl")))
        lift = lambda q: (detect.SOURCE_ROAD - q[:, :2] @ plane[:2] - plane[2]).astype(np.float32); root = ds.data_root
    if a.ten:
        import json

        import mmcv
        from refit_step import Refit
        source = json.load(open(a.ten[1])); other = [(r["labels_3d"].numpy(), np.c_[r["boxes_3d"].tensor.numpy(), r["scores_3d"].numpy()]) for r in mmcv.load(a.ten[0])]
        other = [(q[v != 0], v[v != 0]) for v, q in other]

    def timed(f, *x):
        t = time.perf_counter(); return f(*x), 1e3 * (time.perf_counter() - t)

    def lidar(Q, cal):
        Q = Q[detect.in_image(Q, *cal)]; Q[:, 2] += lift(Q); b, s, c = pp(Q); b[:, 2] -= lift(b); return b, s, c
    ms, out, found, low, side = [], {}, {}, free(), ThreadPoolExecutor(1)
    for name, live, fr in todo:
        ten = a.ten and Refit(live, source, None)
        for i in fr[:a.frames or None]:
            info = ds.infos[i]; f = f"{i + 540:06d}"; im = cv2.imread(os.path.join(ds.data_root, info["cam_infos"][cam]["filename"])); pts = P.load(i)[0]; assert im is not None
            if a.detector:
                Q = detect.cloud(root, f, a.lidars, os.environ.get("NORTH4")); cal = detect.calib(root, f)
            if not ms:                                      # the first call of everything is slow and says nothing about later ones
                for _ in range(5): net(im); a.detector and side.submit(lidar, Q, cal).result()
                gc.collect(); gc.freeze()                   # what was loaded stays for good: looking through it again costs up to 0.4 s in one frame
            t = time.perf_counter(); job = a.detector and a.plan == "all" and side.submit(timed, lidar, Q, cal); boxes, t1 = timed(net, im)
            if a.detector and a.plan == "box":
                job = side.submit(timed, lidar, Q, cal)
            out[i], t2 = timed(live.step, times[i], pts, [b[:5] for b in boxes]); row = [t1, t2]
            if a.detector:
                found[i], t3 = job.result() if job else timed(lidar, Q, cal); row.append(t3)
            if ten:
                (F, L), ten.calib = other[i], cal; F, L = np.r_[F, out[i][:, :10]].astype(np.float32), np.r_[L, np.zeros(len(out[i]), int)]; N, t4 = timed(ten.step, times[i], found[i], F, L); row.append(t4); out[i] = np.r_[out[i], np.c_[N, np.zeros(len(N))]]
            ms.append((i, name, *row, 1e3 * (time.perf_counter() - t))); low = min(low, free())
    head = ["image detector", "box step", *(["LiDAR detector"] if a.detector else []), *(["refit"] if a.ten else []), "all"]; V = np.array([m[2:] for m in ms]); day = np.array([m[1] != "s04" for m in ms]); n2 = np.array([len(out[m[0]]) for m in ms])
    print(f"LiDARs: {a.lidars}; {len(ms)} frames, one at a time, plan {a.plan}; {n2.mean():.1f} cars a frame"); print(f"{'ms':16s}" + "".join(f"{x:>10s}" for x in ("median", "mean", "95%", "max", "day mean", "night mean")))
    for k, h in enumerate(head):
        print(f"{h:16s}" + "".join(f"{x:10.1f}" for x in (*np.percentile(V[:, k], 50, keepdims=True), V[:, k].mean(), *np.percentile(V[:, k], 95, keepdims=True), V[:, k].max(), V[day, k].mean(), V[~day, k].mean())))
    print(f"frames over 100 ms: {(V[:, -1] > 100).mean():.1%}; memory of this process {resource.getrusage(resource.RUSAGE_SELF).ru_maxrss / 1024:.0f} MB, PyTorch's GPU share {torch.cuda.max_memory_reserved() / 2**20:.0f} MB, lowest free memory of the board {low:.0f} MB")
    if a.out:
        pickle.dump(dict(boxes=out, lidar=found, ms=ms, head=head), open(a.out, "wb"))


if __name__ == "__main__":
    main()

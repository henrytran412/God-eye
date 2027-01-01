"""Time of the live version, one frame at a time: from a picture and its points in memory to tracked 3D cars. Run it alone on the board.

  python3 live_time.py CONFIG ENGINE [--lidars south|both] [--detector WEIGHTS [--engine2 ENGINE] [--plan one|box|all]
      [--twelve SOURCE.json [--others V2XFUSION.pkl]]] [--clock] [--frames N] [--out boxes.pkl]

Reading the files is not counted, since a live system gets both from the sensors. V2XFusion itself is not run: in the live version the cars do
not depend on it. --detector also runs the published LiDAR detector (lidar_det/).
--twelve: the live version 12 (lidar_det/live_closer.py) instead of December's box step. --others: with V2XFusion's trucks and buses, from its stored file; else without.
--plan: one thing after the other (one), the LiDAR detector at the same time as the box step (box: one uses the GPU, the other the CPU), or from the start (all).
--clock: see live_step.full_clock().
With both LiDARs, NORTH is the folder of aligned north points and NORTH4 the same with intensity, which the detector needs.
"""
import argparse
import gc
import os
import pickle
import resource
import time
from concurrent.futures import Future, ThreadPoolExecutor

import cv2
import numpy as np
import torch

import live_step
import propose as P
from yolo_trt import Yolo


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("config"); ap.add_argument("engine"); ap.add_argument("--detector"); ap.add_argument("--out")
    ap.add_argument("--engine2", help="TensorRT engine of the LiDAR detector; without it PyTorch"); ap.add_argument("--plan", default="one", choices=["one", "box", "all"]); ap.add_argument("--twelve"); ap.add_argument("--others"); ap.add_argument("--clock", action="store_true")
    ap.add_argument("--lidars", default="south", choices=["south", "both"]); ap.add_argument("--frames", type=int, default=0, help="first N of each recording; 0: all")
    a = ap.parse_args(); os.environ["LIDARS"] = a.lidars; todo, ds, times = live_step.recordings(a.config); net, cam = Yolo(a.engine), ds.choose_cams()[0]
    free = lambda: int(next(x for x in open("/proc/meminfo") if x.startswith("MemAvailable")).split()[1]) / 1024
    if a.detector:
        import detect
        from pointpillars import PointPillars
        from pointpillars_trt import fast
        pp, plane = fast(a.detector, a.engine2) if a.engine2 else PointPillars(a.detector), detect.road_plane(os.environ.get("ROAD", os.path.join(live_step.HERE, "inputs/road_s02.pkl")))
        lift = lambda q: (detect.SOURCE_ROAD - q[:, :2] @ plane[:2] - plane[2]).astype(np.float32); root = ds.data_root
    if a.twelve:
        import json

        import live_closer
        source, places, other = json.load(open(a.twelve)), live_closer.Places(), [(np.zeros((0, 10), np.float32), np.zeros(0, int))] * len(ds.infos)
        if a.others:
            import frames
            import mmcv
            other = [(r["labels_3d"].numpy(), np.c_[r["boxes_3d"].tensor.numpy(), r["scores_3d"].numpy()]) for r in frames.part(mmcv.load(a.others), [x["sample_token"] for x in ds.infos])]
            other = [(q[v != 0], v[v != 0]) for v, q in other]

    def timed(f, *x):
        t = time.perf_counter(); return f(*x), 1e3 * (time.perf_counter() - t)

    def lidar(Q, cal):
        if a.engine2:
            return pp.sweep(Q, *cal, plane)
        Q = Q[detect.in_image(Q, *cal)]; Q[:, 2] += lift(Q); b, s, c = pp(Q); b[:, 2] -= lift(b); return b, s, c
    ms, out, found, seen, low, side = [], {}, {}, {}, free(), ThreadPoolExecutor(1)
    for name, live, fr in todo:
        if a.twelve:
            live = live_closer.Closer(live, source, places)
        for i in fr[:a.frames or None]:
            info = ds.infos[i]; f = f"{i + 540:06d}"; im = cv2.imread(os.path.join(ds.data_root, info["cam_infos"][cam]["filename"])); pts = P.load(i)[0]; assert im is not None
            if a.detector:
                Q = detect.cloud(root, f, a.lidars, os.environ.get("NORTH4")); cal = detect.calib(root, f)
            if not ms:                                      # the first call of everything is slow and says nothing about later ones
                for _ in range(5): net(im); a.detector and side.submit(lidar, Q, cal).result()
                clock = a.clock and live_step.full_clock(); gc.collect(); gc.freeze()                   # what was loaded stays for good: looking through it again costs up to 0.4 s in one frame
            t = time.perf_counter(); job = a.detector and a.plan == "all" and side.submit(timed, lidar, Q, cal); boxes, t1 = timed(net, im)
            if a.detector and a.plan == "box":
                job = side.submit(timed, lidar, Q, cal)
            seen[i] = boxes; cars = [b[:5] for b in boxes]
            if a.twelve:                                    # needs the LiDAR detector's boxes, but not at once
                if not job:
                    job = Future(); job.set_result(timed(lidar, Q, cal))
                both, t2 = timed(live.step, times[i], pts, cars, lambda: job.result()[0], *other[i], cal); out[i] = np.concatenate(both).astype(np.float32)
            else:
                out[i], t2 = timed(live.step, times[i], pts, cars)
            row = [t1, t2]
            if a.detector:
                found[i], t3 = job.result() if job else timed(lidar, Q, cal); row.append(t3)
            ms.append((i, name, *row, 1e3 * (time.perf_counter() - t))); low = min(low, free())
    head = ["image detector", "box step", *(["LiDAR detector"] if a.detector else []), "all"]; V = np.array([m[2:] for m in ms]); day = np.array([m[1] != "s04" for m in ms]); n2 = np.array([len(out[m[0]]) for m in ms])
    print(f"LiDARs: {a.lidars}; {len(ms)} frames, one at a time, plan {a.plan}{', full clock asked for and ' + ('granted' if clock else 'REFUSED') if a.clock else ''}; {n2.mean():.1f} cars a frame{", without V2XFusion" if a.twelve and not a.others else ""}"); print(f"{'ms':16s}" + "".join(f"{x:>10s}" for x in ("median", "mean", "95%", "max", "day mean", "night mean")))
    for k, h in enumerate(head):
        print(f"{h:16s}" + "".join(f"{x:10.1f}" for x in (*np.percentile(V[:, k], 50, keepdims=True), V[:, k].mean(), *np.percentile(V[:, k], 95, keepdims=True), V[:, k].max(), V[day, k].mean(), V[~day, k].mean())))
    print(f"frames over 100 ms: {(V[:, -1] > 100).mean():.1%}; memory of this process {resource.getrusage(resource.RUSAGE_SELF).ru_maxrss / 1024:.0f} MB, PyTorch's GPU share {torch.cuda.max_memory_reserved() / 2**20:.0f} MB, lowest free memory of the board {low:.0f} MB")
    if a.out:
        pickle.dump(dict(boxes=out, lidar=found, image=seen, ms=ms, head=head), open(a.out, "wb"))


if __name__ == "__main__":
    main()

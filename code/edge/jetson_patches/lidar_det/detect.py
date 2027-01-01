"""Run the published PointPillars on frames in DAIR layout. Reads points and calibration, never a label.

Points outside the camera image are removed, as for the published model ("velodyne_reduced").
Output pickle: {frame: (boxes (m, 7) x, y, bottom z, w, l, h, yaw; scores; class ids)} and the time per frame.

  python3 detect.py weights.pth --root ~/data/dair-v2x/single-infrastructure-side --split val --out dair.pkl
  python3 detect.py weights.pth --root ~/data/tumtraf-dair --frames 540 2160 --lidars both --north DIR --road road_s03b.pkl
"""
import argparse
import json
import os
import pickle
import time

import numpy as np
import torch
from pypcd import pypcd

from pointpillars import RANGE, PointPillars

W, H = 1920, 1080
SOURCE_ROAD = -1.71          # median bottom of a labelled car, DAIR training frames; flat to 5 cm from 0 to 60 m


def calib(root, frame):
    c = json.load(open(f"{root}/calib/virtuallidar_to_camera/{frame}.json"))
    K = np.array(json.load(open(f"{root}/calib/camera_intrinsic/{frame}.json"))["cam_K"], float).reshape(3, 3)
    return K, np.array(c["rotation"], float).reshape(3, 3), np.array(c["translation"], float).reshape(3)


def cloud(root, frame, lidars="south", north=None):
    """(n, 4), intensity 0..1. DAIR stores 0-255; raw Ouster values have a similar median and a long tail, cut at 255."""
    out = []
    if lidars != "north":
        d = pypcd.PointCloud.from_path(f"{root}/velodyne/{frame}.pcd").pc_data
        out.append(np.stack([d["x"], d["y"], d["z"], d["intensity"]], 1).astype(np.float32))
    if lidars != "south":
        out.append(np.load(os.path.join(north, f"{frame}.npy")).astype(np.float32))
    P = np.concatenate(out)
    P[:, 3] = np.minimum(P[:, 3], 255) / 255
    return P


def road_plane(path):
    """a, b, c of road height = a x + b y + c, from the final version's label-free road map (one map, shared by all recordings)."""
    m = pickle.load(open(path, "rb")); v = next(iter(m["maps"].values()))
    assert all(o == v for o in m["maps"].values()), "recordings have different maps"
    A = np.array([[(i + .5) * m["cell"], (j + .5) * m["cell"], z] for (i, j), z in v.items()])
    A = A[(A[:, 0] > RANGE[0]) & (A[:, 0] < RANGE[3]) & (A[:, 1] > RANGE[1]) & (A[:, 1] < RANGE[4])]
    return np.linalg.lstsq(np.c_[A[:, :2], np.ones(len(A))], A[:, 2], rcond=None)[0]


def in_image(P, K, R, t):
    q = P[:, :3] @ R.T + t
    z = np.maximum(q[:, 2], 1e-3); u, v = q @ K[0] / z, q @ K[1] / z
    return (q[:, 2] > 1e-3) & (q[:, 2] < 100) & (u >= 0) & (u < W) & (v >= 0) & (v < H)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("weights"); ap.add_argument("--root", required=True); ap.add_argument("--out", required=True)
    ap.add_argument("--split"); ap.add_argument("--frames", type=int, nargs=2)
    ap.add_argument("--lidars", choices=["south", "north", "both"], default="south"); ap.add_argument("--north")
    ap.add_argument("--fixed-order", action="store_true", help="the GPU adds in a fixed order, so two runs give the same bits; needs CUBLAS_WORKSPACE_CONFIG=:4096:8")
    ap.add_argument("--road", help="road map; heights are shifted so that its plane lies where DAIR's road does")
    a = ap.parse_args()
    if a.split:
        assert "tumtraf" not in a.root, "splits are for DAIR"
        frames = json.load(open(f"{a.root}/split_data.json"))[a.split]
        frames = [f for f in frames if os.path.exists(f"{a.root}/velodyne/{f}.pcd")]
    else:
        assert "tumtraf" not in a.root or a.frames[0] >= 540 or os.environ.get("FINAL_HELDOUT") == "approved", "frames 0-539 are held out"
        frames = [f"{i:06d}" for i in range(*a.frames)]
    torch.use_deterministic_algorithms(a.fixed_order)
    plane = road_plane(a.road) if a.road else np.array([0, 0, SOURCE_ROAD])
    lift = lambda p: (SOURCE_ROAD - p[:, :2] @ plane[:2] - plane[2]).astype(np.float32)
    net = PointPillars(a.weights); out, ms, points = {}, [], []
    torch.cuda.reset_peak_memory_stats()
    for f in frames:
        P = cloud(a.root, f, a.lidars, a.north)
        t0 = time.perf_counter()
        P = P[in_image(P, *calib(a.root, f))]
        P[:, 2] += lift(P)
        b, s, c = net(P)                                    # returns NumPy, so the GPU has finished
        b[:, 2] -= lift(b)
        ms.append(1e3 * (time.perf_counter() - t0)); points.append(len(P)); out[f] = (b, s, c)
    pickle.dump(dict(args=vars(a), boxes=out, ms=ms), open(a.out, "wb"))
    print(f"{a.out}: {len(out)} frames, {np.mean([len(b[0]) for b in out.values()]):.1f} boxes and {np.mean(points):.0f} points a frame; "
          f"crop + network ms median {np.median(ms):.1f}, 95th {np.percentile(ms, 95):.1f}; "
          f"GPU peak {torch.cuda.max_memory_allocated() / 2**20:.0f} MiB allocated, {torch.cuda.max_memory_reserved() / 2**20:.0f} reserved")


if __name__ == "__main__":
    main()

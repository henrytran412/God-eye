"""What would the mast's second LiDAR (north) and second camera (south2) add to the pair we use (south, south1)?

Diagnosis only: it reads target labels, so nothing it computes may enter the method. Development recordings s03 and
s04 only; frames 0-539 (s01, s02) are never opened. Points per car are the num_points field shipped with the labels.
The two label sets are laid over each other with one rigid transform per recording, fitted on label centres of the
odd frames; the residual is measured on the even frames. A method has to register the two clouds itself.

  python code/edge/second_sensors.py raw/dataset/TUMTraf [car_diagnostics.csv]

The optional table (22 Dec audit, one row per labelled car and frame) adds the cars south1 never proposed.
"""
import csv
import json
import pathlib
import sys
from concurrent.futures import ProcessPoolExecutor

import numpy as np

SOUTH, NORTH = "s110_lidar_ouster_south", "s110_lidar_ouster_north"
CAM1, CAM2 = "s110_camera_basler_south1_8mm", "s110_camera_basler_south2_8mm"
VEHICLES = ("CAR", "VAN", "TRUCK", "BUS", "TRAILER")
FIRST_FRAME = {"s03": 564, "s04": 1597}  # index of each recording's first frame in the converted set
W, H = 1920, 1200


def read(path):
    """Camera models and vehicles (x, y, z, points, is_car) of one label file, in that LiDAR's frame."""
    d = json.loads(pathlib.Path(path).read_text())["openlabel"]
    cams = {c: (np.array(d["coordinate_systems"][c]["pose_wrt_parent"]["matrix4x4"], float).reshape(4, 4),
                np.array(d["streams"][c]["stream_properties"]["intrinsics_pinhole"]["camera_matrix_3x4"],
                         float).reshape(3, 4)[:, :3]) for c in (CAM1, CAM2)}
    rows = []
    for ob in next(iter(d["frames"].values()))["objects"].values():
        od = ob["object_data"]
        if od["type"] in VEHICLES:
            n = next(a["val"] for a in od["cuboid"]["attributes"]["num"] if a["name"] == "num_points")
            rows.append([*od["cuboid"]["val"][:3], n, od["type"] == "CAR"])
    return cams, np.array(rows, float).reshape(-1, 5)


def stamp(path):
    s, ns = path.name.split("_")[:2]
    return int(s) + int(ns) * 1e-9


def move(T, p):
    return p @ T[:3, :3].T + T[:3, 3]


def in_image(cam, p):
    """Is the box centre inside the picture (shipped calibration)?"""
    T, K = cam
    uvw = move(T, p) @ K.T
    z = np.where(uvw[:, 2] > 0.5, uvw[:, 2], np.nan)
    u, v = uvw[:, 0] / z, uvw[:, 1] / z
    return (u >= 0) & (u < W) & (v >= 0) & (v < H)


def match(a, b, radius):
    """One-to-one nearest pairs, closest first."""
    d, out = np.linalg.norm(a[:, None] - b[None], axis=2), []
    while d.size and d.min() < radius:
        i, j = np.unravel_index(d.argmin(), d.shape)
        out.append((i, j, d[i, j]))
        d[i], d[:, j] = np.inf, np.inf
    return out


def rigid(p, q):
    """Least-squares rotation and translation taking p to q."""
    cp, cq = p.mean(0), q.mean(0)
    u, _, vt = np.linalg.svd((p - cp).T @ (q - cq))
    T = np.eye(4)
    T[:3, :3] = vt.T @ np.diag([1, 1, np.sign(np.linalg.det(vt.T @ u.T))]) @ u.T
    T[:3, 3] = cq - T[:3, :3] @ cp
    return T


def main(root, table=None):
    # self-check of the fit: a known pose must come back
    p = np.random.default_rng(0).normal(size=(20, 3)) * 20
    T0 = np.array([[0.8, -0.6, 0, 3], [0.6, 0.8, 0, -2], [0, 0, 1, 1], [0, 0, 0, 1.0]])
    assert np.allclose(rigid(p, move(T0, p)), T0)

    audit = list(csv.DictReader(open(table))) if table else []
    for seq, first in FIRST_FRAME.items():
        base = root / f"a9_dataset_r02_{seq}" / f"a9_dataset_r02_{seq}" / "labels_point_clouds"
        sfiles, nfiles = (sorted((base / x).glob("*.json"), key=stamp) for x in (SOUTH, NORTH))
        tn = np.array([stamp(f) for f in nfiles])
        pairs = [nfiles[np.abs(tn - stamp(f)).argmin()] for f in sfiles]
        with ProcessPoolExecutor(6) as ex:
            S = list(ex.map(read, sfiles, chunksize=40))
            N = list(ex.map(read, pairs, chunksize=40))
        cams = S[0][0]
        print(f"\n{seq}: {len(S)} frames. Distance from our camera: south LiDAR "
              f"{np.linalg.norm(cams[CAM1][0][:3, 3]):.1f} m, north LiDAR "
              f"{np.linalg.norm(N[0][0][CAM1][0][:3, 3]):.1f} m")

        T = np.linalg.inv(cams[CAM1][0]) @ N[0][0][CAM1][0]  # start: north -> camera -> south
        for radius in (3, 3, 2, 2, 1.5, 1.5, 1, 1, 1):
            hits = [(n[j, :3], s[i, :3]) for (_, s), (_, n) in list(zip(S, N))[1::2]
                    for i, j, _ in match(s[:, :3], move(T, n[:, :3]), radius)]
            T = rigid(np.array([h[0] for h in hits]), np.array([h[1] for h in hits]))

        cars, only_north, residual, north_points = [], [], [], []
        for k, ((_, s), (_, n)) in enumerate(zip(S, N)):
            nxyz = move(T, n[:, :3])
            m = match(s[:, :3], nxyz, 2.0)
            residual += [d for _, _, d in m] if k % 2 == 0 else []
            pts = np.zeros(len(s))
            for i, j, _ in m:
                pts[i] = n[j, 3]
            north_points.append(pts)
            keep = (s[:, 4] == 1) & in_image(cams[CAM1], s[:, :3])
            cars += list(zip(s[keep, 3], pts[keep]))
            free = np.setdiff1d(np.arange(len(n)), [j for _, j, _ in m])
            only_north += list(n[free, 3][(n[free, 4] == 1) & in_image(cams[CAM1], nxyz[free])])
        cars = np.array(cars)
        print(f"  label sets agree to {np.median(residual):.2f} m (median, frames not used for the fit)")
        print(f"  {len(cars)} labelled cars in the south1 picture; points per car:")
        for name, v in (("south", cars[:, 0]), ("north", cars[:, 1]), ("both", cars.sum(1))):
            print(f"    {name:5s} median {np.median(v):3.0f}   at least 20: {(v >= 20).mean():.0%}")
        print(f"  cars labelled only for the north LiDAR, in the south1 picture: {len(only_north)}")

        missed, seen, unjoined = 0, 0, 0
        for r in (r for r in audit if r["seq"] == seq):
            s = S[int(r["frame"]) - first][1]
            d = np.hypot(s[:, 0] - float(r["gt_x"]), s[:, 1] - float(r["gt_y"]))
            if d.min() > 0.05:
                unjoined += 1
            elif r["car30_match3"] not in ("True", "1"):
                missed += 1
                seen += bool(in_image(cams[CAM2], s[[d.argmin()], :3])[0])
        if audit:
            print(f"  cars without an accepted south1 proposal: {missed}; inside the south2 picture: {seen} "
                  f"({seen / missed:.0%}); rows not joined: {unjoined}")


if __name__ == "__main__":
    main(pathlib.Path(sys.argv[1]), *sys.argv[2:3])

"""Make the folder in which a person marks cars that have no label. One picture per second, only labels drawn.

It reads pictures, label files and calibration. It never reads boxes, scores or any other output of our versions, and the choice
of pictures follows the clock alone (every 10th sweep), so nothing in the folder can hint at what a version found.

  python prepare.py <raw/dataset/TUMTraf> <calib_A.json> <north_to_south.json> <output folder>

calib_A.json: corrected calibration of the first camera. north_to_south.json: from align_lidars.py. The output folder holds pictures
of the dataset: keep it out of git.
"""
import json
import pathlib
import shutil
import sys

import numpy as np

SOUTH, NORTH = "s110_lidar_ouster_south", "s110_lidar_ouster_north"
CAMS = "s110_camera_basler_south1_8mm", "s110_camera_basler_south2_8mm"
FIRST, DEV, STEP, W, H, SHIFT = {"s02": 282, "s03": 564, "s04": 1597}, 540, 10, 1920, 1200, 5.23
EDGES = [(0, 1), (1, 3), (3, 2), (2, 0), (4, 5), (5, 7), (7, 6), (6, 4), (0, 4), (1, 5), (2, 6), (3, 7)]


def stamp(p):
    return int(p.name[:10]) + int(p.name[11:20]) * 1e-9


def openlabel(path):
    return json.loads(pathlib.Path(path).read_text())["openlabel"]


def corners(v, T=np.eye(4)):
    """Eight corners of a cuboid x, y, z centre, quaternion, length, width, height, moved by T."""
    x, y, z, w = v[3:7]
    R = np.array([[1 - 2 * (y * y + z * z), 2 * (x * y - z * w), 2 * (x * z + y * w)], [2 * (x * y + z * w), 1 - 2 * (x * x + z * z), 2 * (y * z - x * w)],
                  [2 * (x * z - y * w), 2 * (y * z + x * w), 1 - 2 * (x * x + y * y)]])
    u = np.array([(a, b, c) for a in (-.5, .5) for b in (-.5, .5) for c in (-.5, .5)]) * v[7:10]
    return (u @ R.T + v[:3]) @ T[:3, :3].T + T[:3, 3]


def camera(label, seq, calib):
    """K and the 3 x 4 matrix from the south LiDAR's own frame, corrected."""
    d = openlabel(label); fix = json.load(open(calib))[seq]
    M = np.array(d["coordinate_systems"][CAMS[0]]["pose_wrt_parent"]["matrix4x4"], float).reshape(4, 4)[:3]
    if "l2c" in fix:                                       # given for the frame that lies SHIFT higher
        M = np.array(fix["l2c"], float)[:3].copy(); M[:, 3] += M[:, :3] @ [0, 0, SHIFT]
    else:
        M = np.array(fix["R"], float) @ M
    return np.array(fix["K"], float), M


def outline(p, K, M):
    """Lines of a box in the picture, or None if it is behind the camera or outside."""
    q = (p @ M[:, :3].T + M[:, 3]) @ K.T
    if (q[:, 2] < .5).any():
        return None
    q = q[:, :2] / q[:, 2:]
    if (q.max(0) < 0).any() or (q.min(0) > [W, H]).any():
        return None
    return [[round(float(v), 1) for v in (*q[a], *q[b])] for a, b in EDGES]


def main(root, calib, transforms, out):
    T, out = np.array(json.load(open(transforms))["s03"]), pathlib.Path(out)
    (out / "pictures").mkdir(parents=True, exist_ok=True); shots = []
    for seq, first in FIRST.items():
        b = pathlib.Path(root) / f"a9_dataset_r02_{seq}" / f"a9_dataset_r02_{seq}"
        L, N = (sorted((b / "labels_point_clouds" / x).glob("*.json"), key=stamp) for x in (SOUTH, NORTH)); tn = np.array([stamp(p) for p in N])
        for i in range(max(DEV - first, 0), len(L), STEP):
            frame, d = first + i, openlabel(L[i]); f = next(iter(d["frames"].values())); K, M = camera(L[i], seq, calib)
            names = {c: next(n for n in f["frame_properties"]["image_file_names"] if c in n) for c in CAMS}; lines = []
            north = next(iter(openlabel(N[np.abs(tn - stamp(L[i])).argmin()])["frames"].values()))
            for objects, move in ((f["objects"], np.eye(4)), (north["objects"], T)):
                for o in objects.values():
                    q = outline(corners(np.array(o["object_data"]["cuboid"]["val"], float), move), K, M)
                    if q:
                        lines.append(q)
            for c, n in names.items():
                shutil.copyfile(b / "images" / c / n, out / "pictures" / f"{frame:06d}_{1 + CAMS.index(c)}.jpg")
            shots.append(dict(frame=frame, seq=seq, night=seq == "s04", lines=lines))
    json.dump(shots, open(out / "pictures.json", "w"))
    here = pathlib.Path(__file__).parent
    for n in ("server.py", "page.html", "START.bat"):
        shutil.copyfile(here / n, out / n)
    print(len(shots), "pictures,", sum(len(s["lines"]) for s in shots), "label outlines")


if __name__ == "__main__":
    main(*sys.argv[1:5])

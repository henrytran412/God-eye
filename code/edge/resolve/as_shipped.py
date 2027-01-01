"""lidar_det/detect.py with the place's brightness as shipped: the factor of convert.py is taken back before detect.cloud cuts at 255.
detect.py itself stays as it is, because it is frozen.

  python3 as_shipped.py <1 / brightness_factor> <detect.py> <detect.py's own arguments>
"""
import importlib
import os
import pathlib
import sys

import numpy as np


def shipped(detect, back):
    """detect.cloud with every brightness times back. Same files, same order of points."""
    def cloud(root, frame, lidars="south", north=None):
        out = []
        if lidars != "north": d = detect.pypcd.PointCloud.from_path(f"{root}/velodyne/{frame}.pcd").pc_data; out.append(np.stack([d["x"], d["y"], d["z"], d["intensity"]], 1).astype(np.float32))
        if lidars != "south": out.append(np.load(os.path.join(north, f"{frame}.npy")).astype(np.float32))
        P = np.concatenate(out); P[:, 3] = np.minimum(P[:, 3] * back, 255) / 255; return P
    return cloud


if __name__ == "__main__":
    back, script = float(sys.argv[1]), pathlib.Path(sys.argv[2]).resolve(); sys.argv = sys.argv[2:]; sys.path.insert(0, str(script.parent)); detect = importlib.import_module(script.stem); real = detect.cloud; new = shipped(detect, back)
    def cloud(*a):
        if not cloud.checked: assert np.array_equal(shipped(detect, 1)(*a), real(*a)), "detect.cloud has changed"; cloud.checked = True          # with factor 1 it must be detect.py's own cloud
        return new(*a)
    cloud.checked = False; detect.cloud = cloud; detect.main()

"""The north LiDAR's points for every development frame, in the frame the pipeline uses (south LiDAR, z + 5.23 m).

Writes one float32 x y z intensity .npy per original frame number, 540-2159; earlier frames are never opened. Each south sweep
gets the north sweep nearest in time. s03's transform is used for all: its fit has the most still points.

  python code/edge/north_points.py raw/dataset/TUMTraf transforms.json out_dir
"""
import json
import pathlib
import sys
from concurrent.futures import ProcessPoolExecutor

import numpy as np

from align_lidars import NORTH, SOUTH, cloud

Z_SHIFT, FIRST = 5.23, {"s02": 282, "s03": 564, "s04": 1597}  # as in tumtraf_to_dair.py


def one(job):
    src, dst, T = job
    p = cloud(src, 4)
    p[:, :3] = p[:, :3] @ T[:3, :3].T + T[:3, 3] + [0, 0, Z_SHIFT]
    np.save(dst, p.astype(np.float32))


def main(root, transforms, out):
    T, out = np.array(json.load(open(transforms))["s03"]), pathlib.Path(out)
    out.mkdir(parents=True, exist_ok=True)
    stamp = lambda p: int(p.name[:10]) + int(p.name[11:20]) * 1e-9
    jobs, gap = [], []
    for seq, first in FIRST.items():
        b = pathlib.Path(root) / f"a9_dataset_r02_{seq}" / f"a9_dataset_r02_{seq}" / "point_clouds"
        S, N = (sorted((b / x).glob("*.pcd"), key=stamp) for x in (SOUTH, NORTH))
        t = np.array([stamp(n) for n in N])
        for i, s in enumerate(S):
            if first + i >= 540:
                j = np.abs(t - stamp(s)).argmin()
                gap.append(abs(t[j] - stamp(s)))
                jobs.append((N[j], out / f"{first + i:06d}.npy", T))
    assert [int(j[1].stem) for j in jobs] == list(range(540, 2160))
    with ProcessPoolExecutor(8) as ex:
        list(ex.map(one, jobs, chunksize=20))
    print(len(jobs), f"frames; time gap median {1e3 * np.median(gap):.0f} ms, 95% {1e3 * np.quantile(gap, .95):.0f} ms")


if __name__ == "__main__":
    main(*sys.argv[1:4])

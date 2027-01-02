"""The north LiDAR's points for every development frame, in the frame the pipeline uses (south LiDAR, z + 5.23 m).

Writes one float32 x y z intensity .npy per original frame number, 540-2159 or the given frames; frames below 540 are refused
unless FINAL_HELDOUT=approved. Each south sweep gets the north sweep nearest in time; gaps.json holds the difference in ms.
s03's transform is used for all: its fit has the most still points.

  python code/edge/north_points.py raw/dataset/TUMTraf transforms.json out_dir ["first end"]
"""
import json
import os
import pathlib
import sys
from concurrent.futures import ProcessPoolExecutor

import numpy as np

from align_lidars import NORTH, SOUTH, cloud
from evaluate_checked.span import START, span

Z_SHIFT = 5.23  # as in tumtraf_to_dair.py


def one(job):
    src, dst, T = job
    p = cloud(src, 4)
    p[:, :3] = p[:, :3] @ T[:3, :3].T + T[:3, 3] + [0, 0, Z_SHIFT]
    np.save(dst, p.astype(np.float32))


def main(root, transforms, out, frames="540 2160"):
    lo, hi, seqs = span(frames, os.environ.get("FINAL_HELDOUT") == "approved")
    T, out = np.array(json.load(open(transforms))["s03"]), pathlib.Path(out)
    out.mkdir(parents=True, exist_ok=True)
    stamp = lambda p: int(p.name[:10]) + int(p.name[11:20]) * 1e-9
    jobs, gap = [], {}
    for seq in seqs:
        b = pathlib.Path(root) / f"a9_dataset_r02_{seq}" / f"a9_dataset_r02_{seq}" / "point_clouds"
        S, N = (sorted((b / x).glob("*.pcd")) for x in (SOUTH, NORTH))  # by name, not by time: some files are 1 ns apart, which a float cannot hold, and then the disk's order decided
        t = np.array([stamp(n) for n in N])
        for i, s in enumerate(S):
            if lo <= START[seq] + i < hi:
                j = np.abs(t - stamp(s)).argmin()
                gap[f"{START[seq] + i:06d}"] = round(1e3 * abs(t[j] - stamp(s)), 2)
                jobs.append((N[j], out / f"{START[seq] + i:06d}.npy", T))
    assert [int(j[1].stem) for j in jobs] == list(range(lo, hi))
    with ProcessPoolExecutor(4) as ex:
        list(ex.map(one, jobs, chunksize=20))
    (out / "gaps.json").write_text(json.dumps(gap))
    g = list(gap.values())
    print(len(jobs), f"frames; time gap median {np.median(g):.0f} ms, 95% {np.quantile(g, .95):.0f} ms")


if __name__ == "__main__":
    main(*sys.argv[1:5])

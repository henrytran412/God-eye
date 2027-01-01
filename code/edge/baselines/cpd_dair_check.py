"""Does the adapter feed CPD correctly? Single DAIR-V2X-I training sweeps, source labels only.

DAIR has no consecutive sweeps, so each sweep is its own short recording of three equal sweeps: tracking over time is not tested.
  python cpd_dair_check.py CPD_REPOSITORY DAIR/single-infrastructure-side WORK [sweeps]
"""
import json
import re
import sys
from pathlib import Path

import numpy as np

import cpd_labels as adapter

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from evaluate.geometry import quality  # noqa: E402

VEHICLE = {"Car", "Van", "Truck", "Bus"}


def lzf(data, size):
    """PCD files of DAIR are compressed with LZF."""
    out, i = bytearray(), 0
    while i < len(data):
        c = data[i]
        i += 1
        if c < 32:
            out += data[i:i+c+1]
            i += c+1
            continue
        n = c >> 5
        if n == 7:
            n += data[i]
            i += 1
        back = len(out)-((c & 31) << 8)-data[i]-1
        i += 1
        if back+n+2 <= len(out):
            out += out[back:back+n+2]
        else:
            for k in range(back, back+n+2):
                out.append(out[k])
    assert len(out) == size
    return bytes(out)


def cloud(path):
    raw = Path(path).read_bytes()
    i = raw.index(b"DATA binary_compressed\n")+23
    n = int(re.search(rb"POINTS (\d+)", raw[:i])[1])
    small, size = np.frombuffer(raw, "<u4", 2, i)
    p = np.frombuffer(lzf(raw[i+8:i+8+small], size), "<f4").reshape(4, n).T[:, :3]
    return p[np.isfinite(p).all(1) & (np.linalg.norm(p, axis=1) > 3)]


def main(repo, dair, work, n=40):
    dair, total = Path(dair), np.zeros(3)
    train = json.loads((dair/"split_data.json").read_text())["train"]
    names = [train[i] for i in np.linspace(0, len(train)-1, int(n)).astype(int)]
    found = {.3: 0, .5: 0, .7: 0}
    scores, far = [], []
    for name in names:
        p = cloud(dair/"velodyne"/f"{name}.pcd")
        T, _ = adapter.road(p)
        adapter.write(Path(work)/name, "scene", [p]*3, T)
        adapter.run(repo, Path(work)/name, "scene")
        kind, score, b = list(adapter.result(Path(work)/name, "scene"))[1]
        labels = [[float(o["3d_location"][k]) for k in "xyz"]+[float(o["3d_dimensions"][k]) for k in "lwh"]+[float(o["rotation"])]
                  for o in json.loads((dair/"label"/"virtuallidar"/f"{name}.json").read_text()) if o["type"] in VEHICLE]
        side = [np.arctan2(y, x) for x, y, *_ in labels]
        if len(labels) < 3:
            continue
        seen = (kind == "Vehicle") & (np.arctan2(b[:, 1], b[:, 0]) > min(side)-.02) & (np.arctan2(b[:, 1], b[:, 0]) < max(side)+.02)     # labels exist only in the picture
        b, score = b[seen], score[seen]
        q = np.array([[quality(tuple(x), tuple(g))[1] for g in labels] for x in b]).reshape(len(b), len(labels))
        for t in found:
            free, hits = q.copy(), np.zeros(len(b), bool)
            for k in np.argsort(-score):
                j = free[k].argmax()
                if free[k, j] >= t:
                    hits[k], free[:, j] = True, 0
            found[t] += hits.sum()
            if t == .5:
                scores += zip(score, hits)
                far += [(np.hypot(x, y), not free[:, j].any() and q[:, j].max(initial=0) >= t) for j, (x, y, *_) in enumerate(labels)]
        total += len(labels), len(b), 1
    s = np.array(scores)
    print(f"{int(total[2])} DAIR training sweeps, {int(total[0])} labelled vehicles, {int(total[1])} boxes")
    print("3D IoU:    "+"   ".join(f"{t}" for t in found))
    print("recall:    "+"  ".join(f"{100*v/total[0]:.1f}" for v in found.values())+"     paper, Waymo, Table 6: 45.66 39.33 20.54")
    print("precision: "+"  ".join(f"{100*v/total[1]:.1f}" for v in found.values())+"     paper, Waymo, Table 6: 34.17 28.22 14.74")
    far = np.array(far)
    for lo, hi in ((0, 30), (30, 50), (50, 70), (70, 200)):
        k = (far[:, 0] >= lo) & (far[:, 0] < hi)
        print(f"  {lo}-{hi} m: {k.sum()} vehicles, {100*far[k, 1].mean():.0f}% found at 3D IoU 0.5")
    print(f"score 0: {np.mean(s[:, 0] == 0):.0%} of the boxes; mean score of right boxes {s[s[:, 1] == 1, 0].mean():.2f}, of wrong ones {s[s[:, 1] == 0, 0].mean():.2f}")


if __name__ == "__main__":
    main(*sys.argv[1:])

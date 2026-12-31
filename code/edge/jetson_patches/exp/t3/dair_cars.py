"""T3 gate input: LiDAR returns of clearly seen cars, cut out of DAIR-V2X-I TRAINING clouds (source labels only).

  python3 dair_cars.py <single-infrastructure-side> --out dair_cars.npz
"""
import argparse, json, os, struct
from multiprocessing import Pool

import lzf
import numpy as np

ap = argparse.ArgumentParser(); ap.add_argument("root"); ap.add_argument("--out", required=True); a = ap.parse_args()
assert "dair-v2x" in a.root


def cloud(p):
    raw = open(p, "rb").read(); i = raw.index(b"DATA binary_compressed\n") + 23
    n = int(next(x for x in raw[:i].split(b"\n") if x.startswith(b"POINTS")).split()[1]); c, u = struct.unpack("II", raw[i:i + 8])
    return np.frombuffer(lzf.decompress(raw[i + 8:i + 8 + c], u), np.float32).reshape(4, n)[:3].T


def one(i):
    L = [o for o in json.load(open(f"{a.root}/label/virtuallidar/{i}.json")) if o["type"] == "Car" and int(o["occluded_state"]) == 0]
    P, out = cloud(f"{a.root}/velodyne/{i}.pcd"), []
    for o in L:
        l, w, h = (float(o["3d_dimensions"][k]) for k in "lwh"); x, y, z = (float(o["3d_location"][k]) for k in "xyz"); r = float(o["rotation"])
        d = P - [x, y, z]; c, s = np.cos(r), np.sin(r); u, v = d[:, 0] * c + d[:, 1] * s, -d[:, 0] * s + d[:, 1] * c
        k = (abs(u) < l / 2 + .1) & (abs(v) < w / 2 + .1) & (d[:, 2] > -h / 2 + .15) & (d[:, 2] < h / 2 + .1)
        if k.sum() >= 150 and 10 < np.hypot(x, y) < 60 and 3 < l < 6:
            out.append(([x, y, z, l, w, h, r, int(i)], P[k]))
    return out


if __name__ == "__main__":
    split = json.load(open(f"{a.root}/split_data.json")); ids = split.get("batch_split", split)["train"][::7]
    with Pool(4) as p:
        C = [c for f in p.imap(one, ids, chunksize=8) for c in f]
    n = np.array([len(c[1]) for c in C]); B = np.array([c[0] for c in C])
    np.savez_compressed(a.out, box=B, n=n, xyz=np.concatenate([c[1] for c in C]))
    print(len(ids), "frames,", len(C), "cars; points p10/50/90", np.percentile(n, [10, 50, 90]), "range", np.percentile(np.hypot(B[:, 0], B[:, 1]), [10, 50, 90]).round(1))

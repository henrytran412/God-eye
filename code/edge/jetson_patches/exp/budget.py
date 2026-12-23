"""Error budget: which field of the teacher's boxes costs strict 3D AP? DIAGNOSIS ONLY.

Reads target labels. Each LiDAR-fitted box is paired one-to-one with the nearest car within
2 m, some of its fields are replaced by the label's, and AP is scored again. The gain says
where points are lost, in the official tilted frame and in a level one (score.to_ground), where
distance and height errors do not mix. It must never supply a constant to the method.

  python3 budget.py <config> proposals.props|predictions.pkl --base int8.pkl --work DIR --out budget.json
"""
import argparse
import json
import os
import pathlib
import pickle
from multiprocessing import get_context

os.environ.setdefault("NUMBA_NUM_THREADS", "2")
import mmcv
import numpy as np
import dev
import score
from score import SUBSETS

ap = argparse.ArgumentParser()
ap.add_argument("config"); ap.add_argument("props"); ap.add_argument("--base", required=True)
ap.add_argument("--work", required=True); ap.add_argument("--out", required=True)
a = ap.parse_args()
cfg, ds = dev.dev_dataset(a.config, a.work)
CAR = 0
full, only = ds.evaluator.gt_label_path, os.path.join(a.work, "label_caronly")
if a.props.endswith(".pkl"):          # finished predictions, for example tracked ones: every car box
    r = mmcv.load(a.props); assert [x["metas"]["token"] for x in r] == dev.tokens(ds.infos)
    props = [(lambda k, x: np.c_[x["boxes_3d"].tensor.numpy()[k], x["scores_3d"].numpy()[k]])(x["labels_3d"].numpy() == CAR, x) for x in r]
else:
    d = pickle.load(open(a.props, "rb")); assert d["tokens"] == dev.tokens(ds.infos)
    props = [p[p[:, 10] == 0] for p in d["props"]]
base = mmcv.load(a.base); base = base[540:] if len(base) == 2160 else base

pairs, res = [], []
for p, info in zip(props, ds.infos):
    g, gl = (x.numpy() for x in ds.get_gt(info, ds.choose_cams()))
    g = g[gl == CAR] if len(g) else np.zeros((0, 9))
    free, m = np.ones(len(g), bool), {}
    for i in np.argsort(-p[:, 9]):
        if free.any():
            e = np.hypot(*(g[:, :2] - p[i, :2]).T); e[~free] = np.inf; j = int(e.argmin())
            if e[j] < 2:
                free[j] = False
                b = g[j].copy(); b[2] -= b[5] / 2                          # label centre to bottom face
                b[6] = p[i, 6] + (b[6] - p[i, 6] + np.pi / 2) % np.pi - np.pi / 2
                m[i] = b
    pairs.append(m)
FIELDS = ("z", "h", "size", "along", "across", "yaw")
VARIANTS = [(), ("z",), ("h",), ("size",), ("along",), ("across",), ("yaw",), ("z", "h"), ("z", "size"), ("along", "across"),
            ("size", "along"), ("along", "across", "yaw"), ("z", "size", "along"), ("z", "size", "along", "across"),
            ("size", "along", "across", "yaw"), FIELDS]


def swap(b, g, what):
    b = b.copy()
    u = g[:2] / np.linalg.norm(g[:2]); v = np.array([-u[1], u[0]]); e = g[:2] - b[:2]
    b[:2] += ("along" in what) * (e @ u) * u + ("across" in what) * (e @ v) * v
    if "z" in what: b[2] = g[2]
    if "h" in what or "size" in what: b[5] = g[5]
    if "size" in what: b[3:5] = g[3:5]
    if "yaw" in what: b[6] = g[6]
    return b


def run(job):
    what, cars, ground = job
    det = []
    for r, p, m in zip(base, props, pairs):
        B, S, L = r["boxes_3d"].tensor.numpy(), r["scores_3d"].numpy(), r["labels_3d"].numpy()
        k = L != CAR
        q = np.array([swap(p[i, :9], m[i], what) if i in m else p[i, :9] for i in range(len(p))], np.float32).reshape(-1, 9)
        det.append((np.r_[B[k], q], np.r_[S[k], p[:, 9]], np.r_[L[k], np.full(len(p), CAR)]))
    score.FAST[:] = [(det, calib, pathlib.Path(only if cars else full), (1, 3) if cars else (), 0.45, 0.5, SUBSETS, ground)]
    return score.fast_job(0)


if __name__ == "__main__":
    calib = score.read_calib(ds)
    jobs = [(w, c, g) for w in VARIANTS for c, g in ((0, False), (0, True), (1, False))]
    with get_context("fork").Pool(5) as pool:
        out = pool.map(run, jobs, chunksize=1)
    table = {}
    for (w, c, g), x in zip(jobs, out):
        t = table.setdefault("+".join(w) or "none", {})
        for q in SUBSETS if not c else ("all",):
            t[q + ("_ground" if g else "") + ("_cars" if c else "")] = list(x[q].values())[::-1]
    json.dump(table, open(a.out, "w"), indent=1)
    n = sum(map(len, pairs)); print(f"BUDGET {sum(map(len, props))} fitted boxes, {n} paired. 3D@0.5 / BEV@0.5")
    for k, t in table.items():
        print(f"BUDGET {k:<26}" + "".join(f" | {s} {x[0]:6.2f} {x[1]:6.2f}" for s, x in t.items()))
    E = {"day": [], "night": []}
    for i, (p, m) in enumerate(zip(props, pairs)):
        E["day" if i < 1057 else "night"] += [m[k][2] - p[k, 2] for k in m]
    for k, e in E.items():
        print(f"BUDGET bottom height, label minus box, {k}: median {np.median(e):+.2f} m, p10 {np.percentile(e,10):+.2f}, p90 {np.percentile(e,90):+.2f}")

"""Is the hand-written ranking formula right? Tested, and refitted, on SOURCE data only.

assemble.py --georank scores a fitted box conf x sqrt(projected IoU) x (0.5 + 0.5 min(n/10, 1)).
The form came from an agent's proposal (method-research TECHNIQUES.md, A2) as an engineering
default; nobody measured it. Here the same YOLO and the same V3 fit run on DAIR-V2X-I training
frames, thinned to the target's point density (9,508 of 37,930 points, ATTRIBUTION.md), and
DAIR's LiDAR-frame labels say which boxes pass 3D IoU 0.5. A logistic fit of "is it right" on
the first half of the frames is compared with the formula and with plain confidence on the
second half. No target frame is opened.

  python3 source_rank.py <source config> --weights yolo11m.pt --out rank_source.json [--n 600]
"""
import argparse
import json
import os
from multiprocessing import get_context
from types import SimpleNamespace

import numpy as np

import bootstrap_iou as BI
import propose as R


def level(b):
    """x, y, bottom z, w, l, h, yaw to the row layout BI.overlaps takes, in the level frame."""
    return np.column_stack([b[:, 0], -b[:, 2], b[:, 1], b[:, 4], b[:, 5], b[:, 3], -b[:, 6]])


def thin_load(i):
    P, K, l2c = FULL(i)
    keep = np.random.default_rng(i).random(len(P)) < 9508 / 37930
    return P[keep], K, l2c


def labels(i):
    sid = R.ds.infos[i]["sample_token"].rsplit("/", 1)[-1].split(".")[0]
    L = [o for o in json.load(open(os.path.join(R.ds.data_root, "label/virtuallidar", sid + ".json"))) if o["type"] in ("Car", "Van")]
    g = np.array([[*(float(o["3d_location"][k]) for k in "xyz"), *(float(o["3d_dimensions"][k]) for k in "wlh"), float(o["rotation"])]
                  for o in L]).reshape(-1, 7)
    g[:, 2] -= g[:, 5] / 2
    return g


def work(i):
    p = R.frame(i); p = p[p[:, 10] == 0]; g = labels(i); ok = np.zeros(len(p), bool)
    if len(p) and len(g):
        pair = sorted(((v, a, j) for a, c in enumerate(BI.overlaps(level(g), level(p.astype(float)))["3D"]) for j, v in c), reverse=True)
        used = set()
        for v, a, j in pair:
            if a not in used and not ok[j]:
                used.add(a); ok[j] = True
    return np.c_[np.full(len(p), i), p[:, 9], p[:, 12], p[:, 11], ok]


def features(c, q, n):
    c = np.clip(c, 0.01, 0.99)
    return np.c_[np.ones(len(c)), np.log(c / (1 - c)), np.log(np.clip(q, 0.05, 1)), np.log1p(np.minimum(n, 50))]


def logistic(X, y, ridge=1.0):
    w = np.zeros(X.shape[1]); D = np.diag([0] + [ridge] * (X.shape[1] - 1))
    for _ in range(50):
        p = 1 / (1 + np.exp(-X @ w)); H = X.T @ (X * (p * (1 - p))[:, None]) + D
        w = w - np.linalg.solve(H, X.T @ (p - y) + D @ w)
    return w


def ap(s, y):
    y = y[np.argsort(-s, kind="stable")]; return 100 * float((np.cumsum(y) / np.arange(1, len(y) + 1))[y > 0].mean())


if __name__ == "__main__":
    t = argparse.ArgumentParser(); t.add_argument("config"); t.add_argument("--weights", required=True)
    t.add_argument("--out", required=True); t.add_argument("--n", type=int, default=600); a = t.parse_args()
    from torchpack.utils.config import configs
    from mmdet3d.datasets import build_dataset
    from mmdet3d.utils import recursive_eval
    import mmcv
    from ultralytics import YOLO
    configs.load(a.config, recursive=True); cfg = mmcv.Config(recursive_eval(configs), filename=a.config); d = cfg.data.test
    d["dataset"]["ann_file"] = d["dataset"]["ann_file"].replace("infos_val", "infos_train"); assert "dair-v2x" in d["dataset"]["ann_file"]
    R.ds = build_dataset(d); R.W, R.H = d["dataset"]["W"], d["dataset"]["H"]; FULL, R.load = R.load, thin_load
    ids = np.linspace(0, len(R.ds) - 1, a.n).astype(int).tolist(); cam, m, R.yolo = R.ds.choose_cams()[0], YOLO(a.weights), {}
    for i in ids:
        r = m.predict(os.path.join(R.ds.data_root, R.ds.infos[i]["cam_infos"][cam]["filename"]), conf=0.3, classes=[2], verbose=False)[0].boxes
        R.yolo[str(i)] = [[*map(float, b), float(c), 2] for b, c in zip(r.xyxy.cpu().numpy(), r.conf.cpu().numpy())]
    del m
    R.a = SimpleNamespace(coco={2}, min_conf=0.3, shrink=0.08, road=True, fuse=True, faces="", retry=[], thin=False, seeds=False)
    R.T.CELL = 2.0; R.T.CAR_L, R.T.CAR_W, R.T.CAR_H = 4.259, 1.873, 1.545
    with get_context("fork").Pool(5) as pool:
        D = np.concatenate(pool.map(work, ids, chunksize=4))
    half = D[:, 0] <= np.median(ids); X, y = features(D[:, 1], D[:, 2], D[:, 3]), D[:, 4]; w = logistic(X[half], y[half])
    new, hand = X @ w, D[:, 1] * np.sqrt(D[:, 2]) * (0.5 + 0.5 * np.minimum(D[:, 3] / 10, 1)); T = ~half
    print(f"RANK {len(D)} fitted source boxes, {100*y.mean():.1f}% right at 3D IoU 0.5; test half {T.sum()}")
    print(f"RANK average precision on the test half: confidence {ap(D[T,1],y[T]):.2f}, hand formula {ap(hand[T],y[T]):.2f}, source fit {ap(new[T],y[T]):.2f}")
    g = np.random.default_rng(0); fr = np.unique(D[T, 0]); idx = {f: np.where(T & (D[:, 0] == f))[0] for f in fr}; B = []
    for _ in range(500):
        k = np.concatenate([idx[f] for f in g.choice(fr, len(fr))]); c = ap(D[k, 1], y[k]); B.append((ap(hand[k], y[k]) - c, ap(new[k], y[k]) - c, ap(new[k], y[k]) - ap(hand[k], y[k])))
    for n, b in zip(("hand - confidence", "fit - confidence", "fit - hand"), np.array(B).T):
        print(f"RANK {n}: {np.mean(b):+.2f} [{np.percentile(b,2.5):+.2f}, {np.percentile(b,97.5):+.2f}]")
    print("RANK weights: bias, logit confidence, log projected IoU, log(1 + points up to 50):", w.round(3).tolist())
    # keep confidence's own scale, so that reordering does not move boxes across the evaluator's 0.45 cut
    q = np.linspace(0, 1, 101)
    json.dump(dict(weights=w.tolist(), score_q=np.quantile(new, q).tolist(), conf_q=np.quantile(D[:, 1], q).tolist(), n=len(D)), open(a.out, "w"))

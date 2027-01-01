"""Does the LiDAR detector's vote (combine.py --score-only) order our boxes better? Tested on DAIR-V2X-I before any TUMTraf score.

Our boxes: exp/source_rank.py's fits (same YOLO, same fit, clouds thinned to the target's density), but on VALIDATION frames, because
the detector was trained on the training frames. Our score: the final version's ranking formula (assemble.py --georank).
The detector's votes: its stored DAIR boxes through combine.py's own steps. DAIR's validation frames are not one recording, so neither
side is tracked. A box is right if source_rank.py says so: 3D IoU 0.5 with a car, one to one.

The detector knows DAIR, so this check can only rule the vote out. Marks, fixed before the first run:
  1. AUC of the voted score at least 0.03 above ours;
  2. votes taken from another frame bring nothing: mean AUC change over 20 random pairings below 0.005, so 0.00 when rounded.

  PYTHONPATH=<exp> python3 vote_check.py <source config> --dets dair_real.pkl --source source_score.json --weights yolo11m.pt
"""
import argparse
import functools
import json
import os
import pickle
from multiprocessing import get_context
from types import SimpleNamespace

import numpy as np
from sklearn.metrics import roc_auc_score as auc

import bootstrap_iou as BI
import propose as R
import source_rank as S
from combine import CAR, fuse

GAIN, NOTHING = 0.03, 0.005


def work(i):
    """x y z w l h yaw 0 0 our score, frame, right in 3D, footprint IoU of 0.5 with any car (for information)."""
    q = S.work(i); p = R.frame(i); p = p[p[:, 10] == 0]; g = S.labels(i); foot = np.zeros(len(p))
    if len(p) and len(g):
        for c in BI.overlaps(S.level(g), S.level(p.astype(float)))["BEV"]:
            for j, v in c:
                foot[j] = max(foot[j], v)
    ours = q[:, 1] * np.sqrt(q[:, 2]) * (0.5 + 0.5 * np.minimum(q[:, 3] / 10, 1))
    return np.c_[p[:, :7], np.zeros((len(p), 2)), ours, q[:, 0], q[:, 4], foot >= .5]


def main():
    t = argparse.ArgumentParser(); t.add_argument("config"); t.add_argument("--dets", required=True); t.add_argument("--source", required=True)
    t.add_argument("--weights", required=True); t.add_argument("--n", type=int, default=600); a = t.parse_args()
    import mmcv
    from mmdet3d.datasets import build_dataset
    from mmdet3d.utils import recursive_eval
    from torchpack.utils.config import configs
    from ultralytics import YOLO
    # set-up as in source_rank.py, on the validation frames
    configs.load(a.config, recursive=True); cfg = mmcv.Config(recursive_eval(configs), filename=a.config); d = cfg.data.test
    assert "dair-v2x" in d["dataset"]["ann_file"] and "infos_val" in d["dataset"]["ann_file"]
    R.ds = build_dataset(d); R.W, R.H = d["dataset"]["W"], d["dataset"]["H"]; S.FULL, R.load = R.load, S.thin_load
    ids = np.linspace(0, len(R.ds) - 1, a.n).astype(int).tolist(); cam, m, R.yolo = R.ds.choose_cams()[0], YOLO(a.weights), {}
    for i in ids:
        r = m.predict(os.path.join(R.ds.data_root, R.ds.infos[i]["cam_infos"][cam]["filename"]), conf=0.3, classes=[2], verbose=False)[0].boxes
        R.yolo[str(i)] = [[*map(float, b), float(c), 2] for b, c in zip(r.xyxy.cpu().numpy(), r.conf.cpu().numpy())]
    del m
    R.a = SimpleNamespace(coco={2}, min_conf=0.3, shrink=0.08, road=True, fuse=True, faces="", retry=[], thin=False, seeds=False)
    R.T.CELL = 2.0; R.T.CAR_L, R.T.CAR_W, R.T.CAR_H = 4.259, 1.873, 1.545
    R.frame = functools.lru_cache(maxsize=1)(R.frame)                  # work() and source_rank.work() use the same fits
    with get_context("fork").Pool(5) as pool:
        P = dict(zip(ids, pool.map(work, ids, chunksize=4)))

    src, det = json.load(open(a.source)), pickle.load(open(a.dets, "rb"))["boxes"]; D = {}
    for i in ids:
        b, s, c = det[R.ds.infos[i]["sample_token"].rsplit("/", 1)[-1].split(".")[0]]; k = (c == 2) & (b[:, 4] <= src["max_car_length"])
        D[i] = np.c_[b[k], np.zeros((k.sum(), 2)), np.interp(s[k], src["score_q"], src["conf_q"])]
    vote = lambda pair: np.concatenate([fuse(P[i][:, :10], np.full(len(P[i]), CAR), D[pair[i]], True)[0][:, 9] for i in ids])
    A = np.concatenate([P[i] for i in ids]); ours, frame, right, foot = A[:, 9], A[:, 10], A[:, 11], A[:, 12]
    voted = vote({i: i for i in ids}); g = np.random.default_rng(0); other = []
    for _ in range(20):
        k = g.permutation(ids); other.append(vote(dict(zip(k.tolist(), np.roll(k, 1).tolist()))))
    seen = voted > ours
    print(f"VOTE {len(ids)} DAIR validation frames, {len(A)} fitted boxes, {100 * right.mean():.1f}% right; the detector votes for "
          f"{100 * seen[right > 0].mean():.0f}% of the right and {100 * seen[right == 0].mean():.0f}% of the wrong ones")
    at = [np.where(frame == i)[0] for i in ids]
    for name, y in (("right in 3D (decides)", right), ("good footprint (information)", foot)):
        gain = auc(y, voted) - auc(y, ours); shuffled = [auc(y, v) - auc(y, ours) for v in other]; B = []
        for _ in range(500):
            k = np.concatenate([at[j] for j in g.integers(0, len(at), len(at))]); B.append(auc(y[k], voted[k]) - auc(y[k], ours[k]))
        print(f"VOTE {name}: AUC ours {auc(y, ours):.3f}, voted {auc(y, voted):.3f}, change {gain:+.3f} [{np.percentile(B, 2.5):+.3f}, {np.percentile(B, 97.5):+.3f}]; "
              f"votes from another frame {np.mean(shuffled):+.4f} (20 pairings, {min(shuffled):+.4f} to {max(shuffled):+.4f})")
        if y is right:
            ok = gain >= GAIN and np.mean(shuffled) < NOTHING
    print("VOTE check", "PASSED" if ok else "FAILED")
    raise SystemExit(0 if ok else 1)


if __name__ == "__main__":
    main()

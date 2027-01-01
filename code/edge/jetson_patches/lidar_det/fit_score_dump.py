"""Our fits on DAIR-V2X-I with everything a score needs: boxes, 2D boxes, thinned points, calibration, and right or wrong. Based on exp/source_rank.py.
  python3 fit_score_dump.py <source config> --weights yolo11m.pt --split train|val --n 800 --out x.npz"""
import argparse, os, sys
from multiprocessing import get_context
from types import SimpleNamespace
import numpy as np
import propose as R
import source_rank as S
def work(i):
    p = R.frame(i); p = p[p[:, 10] == 0]; q = S.work(i); assert len(p) == len(q); P, K, l2c = R.load(i); c = (l2c @ np.c_[P, np.ones(len(P))].T).T[:, :3]; u = (K @ c.T).T; z = np.maximum(c[:, 2], 1e-3)
    see = (c[:, 2] > .5) & (u[:, 0] / z > -50) & (u[:, 0] / z < R.W + 50) & (u[:, 1] / z > -50) & (u[:, 1] / z < R.H + 50)
    return i, p.astype(np.float32), q[:, 4], P[see].astype(np.float32), P[::7].astype(np.float32), K, l2c, np.array([b[:5] for b in R.yolo[str(i)]], np.float32).reshape(-1, 5)
if __name__ == "__main__":
    t = argparse.ArgumentParser(); t.add_argument("config"); t.add_argument("--weights", required=True); t.add_argument("--split", required=True); t.add_argument("--n", type=int, default=800); t.add_argument("--out", required=True); a = t.parse_args()
    import mmcv; from mmdet3d.datasets import build_dataset; from mmdet3d.utils import recursive_eval; from torchpack.utils.config import configs; from ultralytics import YOLO
    configs.load(a.config, recursive=True); cfg = mmcv.Config(recursive_eval(configs), filename=a.config); d = cfg.data.test; d["dataset"]["ann_file"] = d["dataset"]["ann_file"].replace("infos_val", f"infos_{a.split}"); assert "dair-v2x" in d["dataset"]["ann_file"] and f"infos_{a.split}" in d["dataset"]["ann_file"]
    R.ds = build_dataset(d); R.W, R.H = d["dataset"]["W"], d["dataset"]["H"]; S.FULL, R.load = R.load, S.thin_load; ids = np.linspace(0, len(R.ds) - 1, a.n).astype(int).tolist(); cam, m, R.yolo = R.ds.choose_cams()[0], YOLO(a.weights), {}
    for i in ids:
        r = m.predict(os.path.join(R.ds.data_root, R.ds.infos[i]["cam_infos"][cam]["filename"]), conf=0.3, classes=[2], verbose=False)[0].boxes; R.yolo[str(i)] = [[*map(float, b), float(c), 2] for b, c in zip(r.xyxy.cpu().numpy(), r.conf.cpu().numpy())]
    del m; R.a = SimpleNamespace(coco={2}, min_conf=0.3, shrink=0.08, road=True, fuse=True, faces="", retry=[], thin=False, seeds=False); R.T.CELL = 2.0; R.T.CAR_L, R.T.CAR_W, R.T.CAR_H = 4.259, 1.873, 1.545
    with get_context("fork").Pool(5) as pool: D = pool.map(work, ids, chunksize=4)
    cat = lambda k: np.concatenate([x[k] for x in D]); num = lambda k: np.array([len(x[k]) for x in D])
    np.savez_compressed(a.out, ids=np.array(ids), boxes=cat(1), nbox=num(1), right=cat(2), pts=cat(3), npts=num(3), far=cat(4), nfar=num(4), K=np.array([x[5] for x in D]), l2c=np.array([x[6] for x in D]), det=cat(7), ndet=num(7), size=np.array([R.W, R.H]))
    print(f"DUMP {a.split}: {len(ids)} frames, {len(cat(1))} fitted boxes, {100*cat(2).mean():.1f}% right, {len(cat(3))} points")

"""T4b made from one short window alone, on a computer without the Jetson's libraries. It runs the candidate's own scripts
(final/, lidar_det/refit.py); only the libraries around them are replaced, and the worker pools run one after the other.
What looks at single frames only is cut out of a full run of final_both.sh: unchanged detector, 2D boxes, first proposals, PointPillars.

  python laptop_window.py FULL DATA OUT FIRST END [FIRST END ...]          PLACES=places.pkl adds the driving directions (final/places.py)
    FULL  work folder of final_both.sh on frames 540-2159
    DATA  root/calib, root/frame_index.json, root/final/inputs, root/lidar_det/source_score.json, pc/<frame>.npy (south), north/<frame>.npy
    OUT   gets <first>_<end>.pkl: the boxes, and what the tracker was given, so that replay.py can score the visits by another rule
"""
import contextlib
import copy
import json
import multiprocessing
import os
import pathlib
import pickle
import runpy
import sys
import tempfile
import time
import types

for v in ("OMP_NUM_THREADS", "OPENBLAS_NUM_THREADS", "MKL_NUM_THREADS"):
    os.environ[v] = "1"
import numpy as np

HERE = pathlib.Path(__file__).resolve().parent.parent
sys.path[:0] = [str(HERE / "final"), str(HERE / "lidar_det")]


class Serial:
    """A worker pool without workers"""
    def __init__(self, *a): pass
    def __enter__(self): return self
    def __exit__(self, *a): pass
    def map(self, f, jobs, chunksize=1): return [f(j) for j in jobs]


class Frames(types.SimpleNamespace):
    """What the scripts use of the Jetson's dataset class"""
    def __len__(self): return len(self.infos)


def module(name, **k):
    m = types.ModuleType(name); m.__dict__.update(k); sys.modules[name] = m
    return m


def libraries():
    """Stand-ins for what the scripts import on the Jetson"""
    boxes = type("LiDARInstance3DBoxes", (), {}); boxes.__module__ = "mmdet3d.core.bbox.structures.lidar_box3d"
    for n in ("mmdet3d", "mmdet3d.core", "mmdet3d.core.bbox", "mmdet3d.core.bbox.structures", "torchpack", "torchpack.utils"): module(n)
    module(boxes.__module__, LiDARInstance3DBoxes=boxes); module("torchpack.utils.config", configs=None); module("mmdet3d.datasets", build_dataset=None); module("mmdet3d.utils", recursive_eval=None)
    module("pyquaternion", Quaternion=None); module("pypcd", pypcd=None); module("pointpillars", RANGE=None, PointPillars=None)
    module("mmcv", load=lambda p: pickle.load(open(p, "rb")), dump=lambda x, p: pickle.dump(x, open(p, "wb")))
    multiprocessing.get_context = lambda *a: types.SimpleNamespace(Pool=Serial); multiprocessing.Pool = Serial


def run(script, *args):
    """A script as its own program would run it, silent"""
    old = sys.argv; sys.argv = [script, *map(str, args)]
    with contextlib.redirect_stdout(open(os.devnull, "w")):
        try:
            runpy.run_path(str(HERE / "final" / script), run_name="__main__")
        except SystemExit as e:
            assert not e.code, e.code
    sys.argv = old


def window(full, data, first, end):
    import assemble
    import detect
    import dev
    import frames
    import mmcv
    import propose
    import refit
    root, I = data / "root", data / "root/final/inputs"; i, n = first - 540, end - first; assert first >= 540
    frames.times.__defaults__ = frames.recordings.__defaults__ = (str(root / "frame_index.json"),); propose.SEQS.clear()
    infos = pickle.load(open(full / "infos.pkl", "rb"))[i:i + n]; index = ("--index", root / "frame_index.json"); went = ("--places", os.environ["PLACES"]) if os.environ.get("PLACES") else ()
    south = lambda f: np.load(data / f"pc/{int(f)}.npy")
    def l2c(lid, _):
        K, R, t = detect.calib(root, pathlib.Path(lid).stem); return np.vstack([np.c_[R, t], [0, 0, 0, 1]])
    def dataset(*_):          # a fresh one for each step, because the corrected calibration is written into it
        d = Frames(infos=copy.deepcopy(infos), data_root=str(root), load_pcd=lambda p: (south(pathlib.Path(p).stem),), choose_cams=lambda: ["CAM_FRONT"], load_lidar2camera_mat=l2c)
        return types.SimpleNamespace(data=types.SimpleNamespace(test=dict(dataset=dict(W=1920, H=1200)))), d
    dev.dev_dataset = dataset
    detect.cloud = lambda r, f, lidars, north: np.pad(np.concatenate([south(f)[:, :3], np.load(data / f"north/{f}.npy")[:, :3]]).astype(np.float32), ((0, 0), (0, 1)))
    os.environ.update(LIDARS="both", NORTH=str(data / "north")); log, tracked = [], assemble.tracked
    with tempfile.TemporaryDirectory() as w:
        w = pathlib.Path(w); cut = lambda p: pickle.load(open(full / p, "rb"))
        b = cut("base.props"); pickle.dump({**b, "tokens": b["tokens"][i:i + n], "props": b["props"][i:i + n]}, open(w / "base.props", "wb"))
        mmcv.dump(mmcv.load(full / "det_own.pkl")[i:i + n], w / "det_own.pkl")
        y = json.load(open(full / "yolo.json")); json.dump({**{str(k): y[str(i + k)] for k in range(n)}, "tokens": y["tokens"][i:i + n]}, open(w / "yolo.json", "w"))
        d = cut("lidar.pkl"); pickle.dump(dict(args={**d["args"], "root": str(root)}, boxes={k: v for k, v in d["boxes"].items() if first <= int(k) < end}), open(w / "lidar.pkl", "wb"))
        run("headings.py", w / "base.props", "--out", w / "heads.pkl", *index, *went); run("links.py", w / "base.props", "--out", w / "links.pkl", "--clip", I / "clip_virtuallidar.json", *index)
        run("background.py", "site.yaml", "--out", w / "bg.pkl"); propose.SEQS.clear()
        sys.argv = list(map(str, ["propose.py", "site.yaml", "--yolo", w / "yolo.json", "--size", I / "size_virtuallidar.json", "--roadmap", I / "road_s03b.pkl", "--calib", I / "calib_A.json", "--fuse", "--heads", w / "heads.pkl", "--links", w / "links.pkl", "--bg", w / "bg.pkl", "--out", w / "boxes.props"]))
        assemble.tracked = lambda P, t, a: log.append(([p.copy() for p in P], t, {**vars(a), "still": {}})) or tracked(P, t, a)
        with contextlib.redirect_stdout(open(os.devnull, "w")):
            propose.main()
            sys.argv = list(map(str, ["assemble.py", w / "boxes.props", "--base", w / "det_own.pkl", "--track", "--georank", *index, *went, "--out", w / "both.pkl"])); assemble.main()
            whole, of = refit.refit, []                                  # row by row, to know which detector car a fitted one came from
            def rows(P, still, D, F, L, *k):
                r = [whole(P, still, D[j:j + 1], F, L, *k) for j in range(len(D))]; of.append(np.array([j for j, x in enumerate(r) if len(x)], int)); return np.concatenate([np.zeros((0, 19), np.float32), *r])
            refit.refit = rows
            sys.argv = list(map(str, ["refit.py", w / "lidar.pkl", "--base", w / "both.pkl", "--bg", w / "bg.pkl", "--source", root / "lidar_det/source_score.json", "--final", data / "root/final", "--north", data / "north", "--out", w / "t4b.pkl", *went])); refit.main()
            refit.refit = whole; assemble.tracked = tracked
        arr = lambda p: [(np.c_[r["boxes_3d"].tensor.numpy(), r["scores_3d"].numpy()], r["labels_3d"].numpy()) for r in mmcv.load(p)]
        K = [detect.calib(root, f"{f:06d}") for f in range(first, end)]; assert len(log) == 3
        return dict(first=first, end=end, t4b=arr(w / "t4b.pkl"), both=arr(w / "both.pkl"), calls=log, of=of, own=arr(w / "det_own.pkl"), calib=K)


if __name__ == "__main__":
    full, data, out = map(pathlib.Path, sys.argv[1:4]); libraries(); F = list(map(int, sys.argv[4:]))
    for a, b in zip(F[::2], F[1::2]):
        t = time.time(); r = window(full, data, a, b); pickle.dump(r, open(out / f"{a}_{b}.pkl", "wb")); print(f"{a}-{b - 1}: {sum(len(x) for x, _ in r['both'])} boxes, T4b {sum(len(x) for x, _ in r['t4b'])}, {time.time() - t:.0f} s", flush=True)

"""Candidate 1's data access: the frames of the given config (see frames.py for the guard)."""
import json

import mmcv
import numpy as np
from pyquaternion import Quaternion
from torchpack.utils.config import configs
from mmdet3d.datasets import build_dataset
from mmdet3d.utils import recursive_eval

import frames


def tokens(infos):
    return [x["sample_token"] for x in infos]


def dev_dataset(config, result_root=None):
    """Config and dataset; held-out frames are refused unless explicitly approved."""
    configs.load(config, recursive=True)
    cfg = mmcv.Config(recursive_eval(configs), filename=config)
    d = cfg.data.test["dataset"]
    if result_root:
        d["result_root"] = result_root
    ds = build_dataset(cfg.data.test)
    frames.numbers(tokens(ds.infos))
    return cfg, ds


def correct_calibration(ds, path):
    """Replace a recording's shipped camera calibration in the METHOD's inputs.

    path holds {"s04": {"K": 3x3, "R": 3x3}, "s03": {"K": 3x3, "l2c": 4x4}}: K replaces the
    intrinsics; l2c replaces LiDAR-to-camera, or R premultiplies it. Estimated without labels. The evaluator reads its own
    calibration files, so scoring, labels and the in-image filter do not change.
    """
    fix, seq = json.load(open(path)), frames.recordings(tokens(ds.infos))
    missing = set(seq) - set(fix)
    assert not missing, f"no checked calibration for {sorted(missing)}: see exp/calibration/METHOD.md, step 1"
    fix = {s: fix[s] for s in seq}
    load, by_file = ds.load_lidar2camera_mat, {}
    for s, c in fix.items():
        K, full = np.array(c["K"], float), "l2c" in c
        R = np.array(c["l2c"], float)[:3, :3] if full else np.array(c["R"], float)
        assert np.allclose(R @ R.T, np.eye(3), atol=1e-4) and np.linalg.det(R) > 0, "R is not a rotation"
        for i in range(*seq[s]):
            info = ds.infos[i]; lid = info["lidar_infos"]["LIDAR_TOP"]["filename"]
            cs = info["cam_infos"][ds.choose_cams()[0]]["calibrated_sensor"]
            old = np.asarray(load(lid, ds.data_root), float); new = np.array(c["l2c"], float) if full else np.vstack([R @ old[:3], old[3]])
            assert np.abs(new - old).max() < 0.3, "far from the shipped pose: wrong frame or z shift?"
            c2l = np.eye(4); c2l[:3, 3] = cs["translation"]
            c2l[:3, :3] = cs["rotation_matrix"] if "rotation_matrix" in cs else Quaternion(cs["rotation"]).rotation_matrix
            assert np.allclose(c2l @ old, np.eye(4), atol=2e-3), "camera pose is not the inverse of LiDAR-to-camera"
            inv = np.linalg.inv(new)
            cs["camera_intrinsic"], cs["rotation_matrix"], cs["translation"] = K.tolist(), inv[:3, :3].tolist(), inv[:3, 3].tolist()
            by_file[lid] = new
    ds.load_lidar2camera_mat = lambda f, root: by_file[f] if f in by_file else load(f, root)
    print(f"calibration corrected for {', '.join(fix)}: {len(by_file)} frames")

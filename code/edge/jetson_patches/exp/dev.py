"""The development split, and nothing else: every script opens its data through here."""
import json

import mmcv
import numpy as np
from pyquaternion import Quaternion
from torchpack.utils.config import configs
from mmdet3d.datasets import build_dataset
from mmdet3d.utils import recursive_eval


def tokens(infos):
    return [x["sample_token"] for x in infos]


def dev_dataset(config, result_root=None):
    """Config and dataset for original frames 540-2159, refused if it is any other split."""
    configs.load(config, recursive=True)
    cfg = mmcv.Config(recursive_eval(configs), filename=config)
    d = cfg.data.test["dataset"]
    assert d["ann_file"].endswith("tumtraf_infos_evalsplit.pkl"), d["ann_file"]
    if result_root:
        d["result_root"] = result_root
    ds = build_dataset(cfg.data.test)
    frame = [int(t.rsplit("/", 1)[-1].split(".")[0]) for t in tokens(ds.infos)]
    assert frame == list(range(540, 2160)), "not exactly frames 540-2159"
    return cfg, ds


SEQ = {"s02": (0, 24), "s03": (24, 1057), "s04": (1057, 1620)}     # recordings, by dataset index


def correct_calibration(ds, path):
    """Replace a recording's shipped camera calibration in the METHOD's inputs.

    path holds {"s04": {"K": 3x3, "R": 3x3}, "s03": {"K": 3x3, "l2c": 4x4}}: K replaces the
    intrinsics; l2c replaces LiDAR-to-camera, or R premultiplies it. Estimated without labels. The evaluator reads its own
    calibration files, so scoring, labels and the in-image filter do not change.
    """
    fix = json.load(open(path)); assert set(fix) <= set(SEQ), list(fix)
    load, by_file = ds.load_lidar2camera_mat, {}
    for s, c in fix.items():
        K, full = np.array(c["K"], float), "l2c" in c
        R = np.array(c["l2c"], float)[:3, :3] if full else np.array(c["R"], float)
        assert np.allclose(R @ R.T, np.eye(3), atol=1e-4) and np.linalg.det(R) > 0, "R is not a rotation"
        for i in range(*SEQ[s]):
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

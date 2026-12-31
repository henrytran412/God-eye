"""Run a script of the final version on the second camera (south2). The code is the same; only the picture and its calibration change.

  PYTHONPATH=<final folder> python3 south2.py yolo_cache.py|propose.py <that script's own arguments>

--calib names calibrate.py's output here. From the label files only the picture's file name is read. Frames before 540
are refused by the final version's own guard, before any file is opened.
"""
import importlib
import json
import os
import sys

import numpy as np

import dev
import frames

CAM, RAW = "s110_camera_basler_south2_8mm", os.environ.get("TUMTRAF_RAW", "/home/sjsujetson/data/tumtraf")
CAM1 = "s110_camera_basler_south1_8mm"
real = dev.dev_dataset


def pictures(tokens, cam=CAM):
    """Path of this camera's picture for every frame, as paired by the dataset."""
    f = frames.numbers(tokens); rows = json.load(open(frames.INDEX))[f[0]:f[0] + len(f)]; out = []
    for r in rows:
        p = os.path.join(RAW, r["source"]); fr = next(iter(json.load(open(p))["openlabel"]["frames"].values()))
        n = fr["frame_properties"]["image_file_names"]; n = json.loads(n.replace("'", '"')) if isinstance(n, str) else n
        out.append(os.path.join(p.split("/labels_point_clouds/")[0], "images", cam, next(x for x in n if cam in x)))
    return out


def stamp(path):
    """Seconds in a file name, as two integers' sum."""
    s, ns = os.path.basename(path).split("_")[:2]; return int(s) + int(ns) * 1e-9


def dev_dataset(config, result_root=None):
    cfg, ds = real(config, result_root); cam = ds.choose_cams()[0]
    for info, p in zip(ds.infos, pictures(dev.tokens(ds.infos))):
        info["cam_infos"][cam]["filename"] = p                       # absolute, so data_root does not matter
    return cfg, ds


def calibration(ds, path):
    """Like dev.correct_calibration, but the pose belongs to another camera, so it is set, not corrected."""
    fix, by_file, cam = json.load(open(path)), {}, ds.choose_cams()[0]
    for s, (lo, hi) in frames.recordings(dev.tokens(ds.infos)).items():
        K, T = np.array(fix[s]["K"], float), np.array(fix[s]["l2c"], float); R = T[:3, :3]
        assert np.allclose(R @ R.T, np.eye(3), atol=1e-4) and np.linalg.det(R) > 0, "not a rotation"
        assert np.linalg.norm(-R.T @ T[:3, 3] - [.1, 2.7, 5.2]) < 1.5, "this is not south2's place on the mast"
        for i in range(lo, hi):
            info = ds.infos[i]; info["cam_infos"][cam]["calibrated_sensor"]["camera_intrinsic"] = K.tolist()
            by_file[info["lidar_infos"]["LIDAR_TOP"]["filename"]] = T
    ds.load_lidar2camera_mat = lambda f, root: by_file[f]
    print(f"south2's calibration set for {len(by_file)} frames")


if __name__ == "__main__":
    name = sys.argv[1]; assert name in ("yolo_cache.py", "propose.py"), name
    assert name != "propose.py" or "--calib" in sys.argv, "south2 needs its own calibration"
    dev.dev_dataset, dev.correct_calibration = dev_dataset, calibration
    sys.argv = sys.argv[1:]; raise SystemExit(importlib.import_module(name[:-3]).main())

"""Info file for a folder written by convert.py, made by the same function as TUMTraf's, and a loading test with the
pipeline's own dataset class and propose.load. Runs inside the container, from ~/bevfusion. Runs no detector and no method.

  python3 infos.py <converted folder> <config> <folder of final/> <info file>        the config must name this info file
"""
import json
import os
import pathlib
import sys
import types

import mmcv
import numpy as np

import scripts.gen_info_tumtraf as gen

if __name__ == "__main__":
    out, config, final = pathlib.Path(sys.argv[1]), sys.argv[2], sys.argv[3]; split = json.load(open(out / "tumtraf-split-data.json"))
    gen.mmcv = types.SimpleNamespace(load=lambda _: split); I = gen.generate_info_dair(str(out), "val")      # the function asks for TUMTraf's split file by name
    for x in I: x["cam_infos"]["CAM_FRONT"]["height"] = 1080
    mmcv.dump(I, sys.argv[4]); sys.path.insert(0, final)
    import dev, frames, propose as R
    _, R.ds = dev.dev_dataset(config); tok = dev.tokens(R.ds.infos); index = json.load(open(out / "frame_index.json")); rec = frames.recordings(tok, out / "frame_index.json"); print(len(tok), "frames;", rec); worst = 0
    for i in np.linspace(0, len(tok) - 1, 12).astype(int):
        P, K, l2c = R.load(i); f = tok[i][6:12]; raw = (out / "velodyne" / (f + ".pcd")).read_bytes(); p = np.frombuffer(raw[raw.index(b"DATA binary\n") + 12:], np.float32).reshape(-1, 4); p = np.r_[p, np.load(out / "north" / (f + ".npy"))] if os.environ.get("LIDARS") == "both" else p; c = json.load(open(out / "calib/virtuallidar_to_camera" / (f + ".json")))
        assert len(P) == len(p), (len(P), len(p)); worst = max(worst, np.abs(P - p[:, :3]).max(), np.abs(l2c[:3, :3] - c["rotation"]).max(), np.abs(l2c[:3, 3:] - c["translation"]).max(), np.abs(K - np.reshape(json.load(open(out / "calib/camera_intrinsic" / (f + ".json")))["cam_K"], (3, 3))).max())
    print("largest difference between what the pipeline loads and what was written:", worst); assert worst < 1e-3

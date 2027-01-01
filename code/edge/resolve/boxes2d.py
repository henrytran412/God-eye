"""Vehicle boxes of the frozen image detector (YOLO11m, COCO weights) on up to 24 pictures per recording and camera.

  python boxes2d.py <RESOLVE folder> [cameras, e.g. 2,4] [every n-th recording]     -> work/boxes2d/<recording>_cam<k>.json: {picture name: [[x1, y1, x2, y2, score, class], ...]}
"""
import json
import os
os.environ.setdefault("OMP_NUM_THREADS", "1")
import sys
from concurrent.futures import ProcessPoolExecutor

import numpy as np

from data import Resolve

NET, D = None, None


def start(root):
    global NET, D
    import torch
    from ultralytics import YOLO
    torch.set_num_threads(1); D = Resolve(root); NET = YOLO(str(D.work / "yolo11m.pt"))


def one(job):
    r, k = job; out = D.work / "boxes2d" / f"{r}_cam{k}.json"
    if out.exists(): return
    n = D.names(r, f"axis{k}"); n = [n[i] for i in np.unique(np.linspace(0, len(n) - 1, 24).astype(int))]; B = {}
    for x in n:
        b = NET.predict(D.image(r, k, x), imgsz=640, conf=0.3, classes=[2, 3, 5, 7], verbose=False, device="cpu")[0].boxes
        B[x] = np.c_[b.xyxy.numpy(), b.conf.numpy(), b.cls.numpy()].round(2).tolist()
    part = out.with_suffix(".part"); part.write_text(json.dumps(B)); os.replace(part, out)


if __name__ == "__main__":
    root = sys.argv[1]; cams = [int(k) for k in (sys.argv[2] if len(sys.argv) > 2 else "2,4").split(",")]; S = Resolve(root); (S.work / "boxes2d").mkdir(exist_ok=True)
    J = [(c["name"], k) for k in cams for c in json.load(open(S.work / "catalogue.json"))[:: int(sys.argv[3]) if len(sys.argv) > 3 else 1] if S.here(c["name"])]
    with ProcessPoolExecutor(4, initializer=start, initargs=(root,)) as ex: list(ex.map(one, J, chunksize=2))
    print(len(J), "recording-camera pairs")

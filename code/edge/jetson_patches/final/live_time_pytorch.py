"""live_time.py with the image detector in PyTorch, as final.sh runs it: the starting point, in the same chain.

  python3 live_time_pytorch.py CONFIG yolo11m.pt [options of live_time.py]
"""
import torch
from ultralytics import YOLO

import live_time


class Yolo:
    def __init__(self, weights):
        self.model = YOLO(weights)

    def __call__(self, im, conf=.3, classes=(2,)):
        b = self.model.predict(im, conf=conf, imgsz=640, classes=list(classes), verbose=False)[0].boxes
        return torch.cat([b.xyxy, b.conf[:, None], b.cls[:, None]], 1).cpu().numpy().astype(float).tolist()


if __name__ == "__main__":
    live_time.Yolo = Yolo
    live_time.main()

"""Cache RF-DETR car proposals in final.sh format for the first camera only."""
import json
from pathlib import Path
import sys
import time

import cv2
import numpy as np
import torch

from detect import Detector
import dev
import frames


@torch.inference_mode()
def main(config, engine_folder, table, output):
    cv2.setNumThreads(1)
    torch.set_num_threads(1)
    _, ds = dev.dev_dataset(config)
    tokens = dev.tokens(ds.infos)
    numbers = frames.numbers(tokens)
    if numbers != list(range(540, 2160)):
        raise ValueError("Only development frames are allowed")
    mapping = json.loads(Path(table).read_text())
    net = Detector("rf", Path(engine_folder))
    cache = {"tokens": tokens}
    camera = ds.choose_cams()[0]
    print(camera, numbers[0], numbers[-1], flush=True)
    start = time.monotonic()
    for i, info in enumerate(ds.infos):
        path = Path(ds.data_root)/info["cam_infos"][camera]["filename"]
        if int(path.stem) != numbers[i]:
            raise ValueError("Camera timestamp mapping changed")
        im = cv2.imread(str(path))
        if im is None:
            raise ValueError(path)
        cars = net(im)
        if not all(torch.isfinite(t).all() for t in net.outputs.values()):
            raise ValueError(f"Nonfinite output at {numbers[i]}")
        cache[str(i)] = [[*box, float(np.interp(p, mapping["rf"], mapping["yolo"])), 2]
                         for *box, p in cars]
        if (i+1) % 200 == 0:
            print(i+1, round(time.monotonic()-start, 1), flush=True)
    Path(output).write_text(json.dumps(cache, allow_nan=False))
    print("candidates >= 0.30", sum(b[4] >= .30 for i in range(len(tokens))
                                    for b in cache[str(i)]))


if __name__ == "__main__":
    main(*sys.argv[1:])

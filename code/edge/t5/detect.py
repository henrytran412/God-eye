"""Jetson batch-one TensorRT inference. Accept only our locally built ONNX engines."""
import time

import cv2
import numpy as np
import torch
import tensorrt as trt

SIZE = {"rf": (576, 576), "df": (640, 640), "yolo": (384, 640)}
MEAN = np.array([.485, .456, .406], np.float32)
STD = np.array([.229, .224, .225], np.float32)


def preprocess(name, im):
    h, w = SIZE[name]
    if name == "yolo":
        ih, iw = im.shape[:2]
        r = min(640/ih, 640/iw)
        nw, nh = round(iw*r), round(ih*r)
        if (nh+31)//32*32 != h or (nw+31)//32*32 != w:
            raise ValueError(f"Unexpected aspect ratio {iw} x {ih}")
        rgb = np.full((h, w, 3), 114, dtype=np.uint8)
        y, x = (h-nh)//2, (w-nw)//2
        rgb[y:y+nh, x:x+nw] = cv2.resize(im, (nw, nh))[:, :, ::-1]
    else:
        rgb = cv2.resize(im, (w, h), interpolation=cv2.INTER_LINEAR)[:, :, ::-1]
    data = rgb.astype(np.float32)/255
    if name == "rf":
        data = (data-MEAN)/STD
    return np.ascontiguousarray(data.transpose(2, 0, 1)[None])


def yolo_boxes(raw, cls, shape):
    from ultralytics.utils.nms import non_max_suppression
    from ultralytics.utils.ops import scale_boxes
    h, w = SIZE["yolo"]
    grid, strides = [], []
    for s in (8, 16, 32):
        a, b = h//s, w//s
        grid.append(torch.stack([torch.arange(b).repeat(a)+.5,
                                 torch.arange(a).repeat_interleave(b)+.5]))
        strides.append(torch.full((a*b,), s))
    grid = torch.cat(grid, 1).to(raw.device)
    stride = torch.cat(strides).to(raw.device)
    bins = torch.arange(16., device=raw.device)[None, :, None]
    dist = (raw.view(4, 16, -1).softmax(1)*bins).sum(1)
    low, high = grid-dist[:2], grid+dist[2:]
    rows = torch.cat([(low+high)/2*stride, (high-low)*stride, cls[0].sigmoid()])[None]
    keep = non_max_suppression(rows, .05, .7, classes=[2, 3, 5, 7], max_det=300)[0]
    keep = keep[keep[:, 5] == 2, :5]
    keep[:, :4] = scale_boxes((h, w), keep[:, :4], shape)
    return keep


def detr_boxes(boxes, logits, shape, car):
    h, w = shape
    scores, flat = logits[0].flatten().sigmoid().topk(300)
    keep = ((flat % logits.shape[2]) == car) & (scores >= .005)
    xywh = boxes[0, flat[keep] // logits.shape[2]]
    xy, half = xywh[:, :2], xywh[:, 2:]/2
    xyxy = torch.cat([xy-half, xy+half], 1).clamp(0, 1)
    xyxy *= xyxy.new_tensor([w, h, w, h])
    return torch.cat([xyxy, scores[keep, None]], 1)


class Detector:
    def __init__(self, name, folder):
        self.name = name
        self.logger = trt.Logger(trt.Logger.ERROR)
        self.runtime = trt.Runtime(self.logger)
        self.engine = self.runtime.deserialize_cuda_engine((folder/(name+".engine")).read_bytes())
        self.context = self.engine.create_execution_context()
        self.outputs = {}
        for i in range(self.engine.num_io_tensors):
            key = self.engine.get_tensor_name(i)
            shape = tuple(self.engine.get_tensor_shape(key))
            assert self.engine.get_tensor_dtype(key) == trt.DataType.FLOAT
            tensor = torch.empty(shape, dtype=torch.float32, device="cuda")
            if self.engine.get_tensor_mode(key) == trt.TensorIOMode.INPUT:
                assert shape == (1, 3, *SIZE[name])
                self.input = tensor
            else:
                self.outputs[key] = tensor
            assert self.context.set_tensor_address(key, tensor.data_ptr())

    def forward(self, data):
        self.input.copy_(torch.from_numpy(data))
        if not self.context.execute_async_v3(torch.cuda.current_stream().cuda_stream):
            raise RuntimeError("TensorRT inference failed")
        return self.outputs

    def __call__(self, im):
        out = self.forward(preprocess(self.name, im))
        if self.name == "yolo":
            raw, cls = sorted(out.values(), key=lambda t: t.shape[1])
            rows = yolo_boxes(raw, cls, im.shape[:2])
        else:
            rows = detr_boxes(out["boxes"], out["logits"], im.shape[:2],
                              3 if self.name == "rf" else 2)
        data = rows.cpu().numpy()
        if not np.isfinite(data).all():
            raise ValueError("Non-finite detections")
        return data.tolist()


def benchmark(models, images):
    # Decode and darkness simulation happen outside timing. Warm every model.
    for net in models:
        for im in images[:10]:
            net(im)
        torch.cuda.synchronize()
        elapsed = []
        for im in images:
            start = time.perf_counter()
            net(im)
            torch.cuda.synchronize()
            elapsed.append(1000*(time.perf_counter()-start))
        print(net.name, len(images), "mean/median/p95 ms", np.mean(elapsed),
              *np.percentile(elapsed, [50, 95]), flush=True)

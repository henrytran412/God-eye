"""The frozen YOLO11m as a TensorRT engine. The chosen build is full precision: FP16 is faster but moves more boxes (T8_SPEED.md). Same picture preparation and box filter as ultralytics' predict at 640 px, which pads these
pictures to 416 x 640. The engine ends before the boxes are decoded. Half precision knows positions above 512 only to 0.5, which is 1.5 px in the
picture, so decoding is done here in full precision.

  python3 yolo_trt.py export yolo11m.pt yolo11m_raw.onnx                       on a computer with ultralytics, onnx and internet
  trtexec --onnx=yolo11m_raw.onnx --saveEngine=yolo11m_fp32.engine             in the container, about 5 minutes; with --fp16 10
  python3 yolo_trt.py ENGINE CONFIG yolo.json          are the boxes those of the stored PyTorch run? Every difference is listed
  python3 yolo_trt.py cache ENGINE CONFIG out.json     the same file as yolo_cache.py, made by the engine
  python3 yolo_trt.py test                             the choice of the boxes against ultralytics', on made-up outputs
"""
import sys

import cv2
import numpy as np
import torch

H, W = 416, 640
RAW = "/model.23/Concat_output_0", "/model.23/Concat_1_output_0"         # 64 distance values and 80 class scores per place, before decoding


def export(weights, out):
    import onnx.utils
    from ultralytics import YOLO
    onnx.utils.extract_model(YOLO(weights).export(format="onnx", imgsz=(H, W), opset=17), out, ["images"], list(RAW))


def choose(d, conf, classes):
    """ultralytics' non_max_suppression of one picture's output (1, 84, places), on the CPU and only for the places above conf, which is faster for so few.
    It reads an input of exactly 6 places as the output of another kind of network. Hence the 7 empty places, which it drops."""
    from ultralytics.utils.nms import non_max_suppression
    d = torch.cat([d[:, :, d[0, 4:].amax(0) > conf].cpu(), torch.zeros(1, d.shape[1], 7)], 2); return non_max_suppression(d, conf, 0.7, classes=list(classes), max_det=300)[0]


def test():
    """choose() against non_max_suppression on everything, for 0 to 40 places above the limit, and for very many."""
    from ultralytics.utils.nms import non_max_suppression
    torch.manual_seed(0); boxes = 0
    for n in (*range(41), 300, 2000, 5460):
        for conf, classes in ((.3, (2,)), (.05, (2, 3, 5, 7))):
            for _ in range(5):
                d = torch.rand(1, 84, 5460) * torch.tensor([640, 416, 90, 60, *[conf * .9] * 80])[None, :, None]; k = torch.randperm(5460)[:n]; d[0, 4 + torch.randint(0, 8, (n,)), k] = conf + (1 - conf) * torch.rand(n); d[0, :2, k] = d[0, :2, k] / 8 + 200
                a, b = non_max_suppression(d.clone(), conf, 0.7, classes=list(classes), max_det=300)[0], choose(d, conf, classes); assert torch.equal(a, b), (n, conf); boxes += len(a)
    print("yolo_trt.py ok:", boxes, "boxes the same")


class Yolo:
    def __init__(self, path):
        import tensorrt as trt
        cv2.setNumThreads(4)                                # shrinking the picture on one core takes 6 ms
        self.engine = trt.Runtime(trt.Logger(trt.Logger.ERROR)).deserialize_cuda_engine(open(path, "rb").read())
        self.run = self.engine.create_execution_context()
        self.x, self.raw, self.cls = (torch.empty(q, device="cuda") for q in ((1, 3, H, W), (1, 64, 5460), (1, 80, 5460)))
        for n, t in zip(("images", *RAW), (self.x, self.raw, self.cls)):
            assert tuple(self.engine.get_tensor_shape(n)) == tuple(t.shape) and self.engine.get_tensor_dtype(n) == trt.DataType.FLOAT, n
            self.run.set_tensor_address(n, t.data_ptr())
        grid = [(s, H // s, W // s) for s in (8, 16, 32)]; self.bins = torch.arange(16., device="cuda")[None, :, None]
        self.stride = torch.cat([torch.full((h * w,), float(s)) for s, h, w in grid]).cuda()
        self.place = torch.cat([torch.stack([torch.arange(w).repeat(h) + .5, torch.arange(h).repeat_interleave(w) + .5]) for _, h, w in grid], 1).cuda()

    def decode(self):
        """ultralytics' Detect head: distances to the four sides, then centre and size in pixels, and class scores."""
        d = (self.raw.view(4, 16, -1).softmax(1) * self.bins).sum(1); a, b = self.place - d[:2], self.place + d[2:]
        return torch.cat([(a + b) / 2 * self.stride, (b - a) * self.stride, self.cls[0].sigmoid()])[None]

    def __call__(self, bgr, conf=0.3, classes=(2,)):
        """Rows x1 y1 x2 y2 confidence class, as in yolo_cache.py. A higher conf gives the same boxes as filtering afterwards."""
        from ultralytics.utils.ops import scale_boxes
        h, w = bgr.shape[:2]; r = min(H / h, W / w); nw, nh = round(w * r), round(h * r); top, left = (H - nh) // 2, (W - nw) // 2
        im = np.full((H, W, 3), 114, np.uint8); im[top:top + nh, left:left + nw] = cv2.resize(bgr, (nw, nh), interpolation=cv2.INTER_LINEAR)
        self.x.copy_(torch.from_numpy(im).cuda().flip(2).permute(2, 0, 1)[None].float() / 255)
        assert self.run.execute_async_v3(torch.cuda.current_stream().cuda_stream), "TensorRT failed"
        d = choose(self.decode(), conf, classes)
        return torch.cat([scale_boxes((H, W), d[:, :4], (h, w)), d[:, 4:6]], 1).numpy().astype(float).tolist()


def main(engine, config, stored, keep=0.3, vehicles=(2, 3, 5, 7)):
    import json
    import os

    import dev
    _, ds = dev.dev_dataset(config); old = json.load(open(stored)); net = Yolo(engine); cam = ds.choose_cams()[0]
    assert old["tokens"] == dev.tokens(ds.infos); px, sc, lone, n = [], [], [], 0
    for i, info in enumerate(ds.infos):
        a = [b for b in old[str(i)] if b[5] in vehicles]; b = net(cv2.imread(os.path.join(ds.data_root, info["cam_infos"][cam]["filename"])), 0.05, vehicles)
        free = set(range(len(b)))
        for p in sorted(a, key=lambda q: -q[4]):
            j = min((j for j in free if b[j][5] == p[5]), key=lambda j: np.abs(np.subtract(b[j][:4], p[:4])).max(), default=None); d = None if j is None else np.abs(np.subtract(b[j][:4], p[:4])).max()
            if d is not None and d < 20:
                free.discard(j)
                if (p[4] >= keep) != (b[j][4] >= keep):
                    lone.append((i + 540, int(p[5]), round(p[4], 4), round(b[j][4], 4), round(d, 2)))
                elif p[4] >= keep:
                    n += 1; px.append(d); sc.append(abs(p[4] - b[j][4]))
                    if d > 1 or sc[-1] > .01: print(f"  over the limit: frame {i + 540} class {int(p[5])}, {d:.2f} px, confidence {p[4]:.4f} -> {b[j][4]:.4f}")
            elif p[4] >= keep:
                lone.append((i + 540, int(p[5]), round(p[4], 4), None, None))
        lone += [(i + 540, int(b[j][5]), None, round(b[j][4], 4), None) for j in free if b[j][4] >= keep]
    print(f"{len(ds.infos)} pictures, {n} vehicle boxes at {keep} or more in both: box edge differs by {np.median(px):.3f} px (median), {np.percentile(px, 99):.3f} (99%), {max(px):.3f} (largest); "
          f"confidence {np.median(sc):.5f}, {np.percentile(sc, 99):.5f}, {max(sc):.5f}; over 1 px or 0.01: {sum(p > 1 or s > .01 for p, s in zip(px, sc))}")
    print(f"only on one side of {keep}: {len(lone)} (frame, class, PyTorch, TensorRT, px)", *lone, sep="\n  ")


def cache(engine, config, out):
    """The file yolo_cache.py writes, from the engine: final.sh reads it with FINAL_DEV=1 YOLO_CACHE=out."""
    import json
    import os

    import dev
    _, ds = dev.dev_dataset(config); net, cam = Yolo(engine), ds.choose_cams()[0]
    B = {i: net(cv2.imread(os.path.join(ds.data_root, f["cam_infos"][cam]["filename"])), 0.05, (2, 3, 5, 7)) for i, f in enumerate(ds.infos)}
    json.dump({**B, "tokens": dev.tokens(ds.infos)}, open(out, "w")); print(f"wrote {out}: {len(B)} frames, {sum(map(len, B.values()))} vehicle boxes")


if __name__ == "__main__":
    {"export": export, "cache": cache, "test": test}.get(sys.argv[1], lambda *a: main(sys.argv[1], *a))(*sys.argv[2:])

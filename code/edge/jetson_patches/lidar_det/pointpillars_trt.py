"""pointpillars.py with its 2D network (backbone, neck, heads) as a TensorRT engine. Pillars, box decoding and NMS stay as they were.

  python3 pointpillars_trt.py export pointpillars.pth grid.onnx                 on a computer with onnx
  trtexec --onnx=grid.onnx --saveEngine=grid_fp32.engine                        in the container; --fp16, or --noTF32 for strict full precision
  python3 pointpillars_trt.py detect ENGINE <arguments of detect.py>            the file detect.py writes, made with the engine
  python3 pointpillars_trt.py same OLD.pkl NEW.pkl                              every difference between two such files
"""
import pickle
import sys

import numpy as np
import torch
from torch import nn

NY, NX, OUT = 496, 432, (("cls", 18), ("reg", 42), ("way", 12))          # as in pointpillars.py


def conv(i, o, stride=1):
    return [nn.Conv2d(i, o, 3, stride, 1, bias=False), nn.BatchNorm2d(o, eps=1e-3), nn.ReLU()]


class Grid(nn.Module):
    """SECOND, SECONDFPN and the three heads in plain PyTorch, with the names of the published file. Needs no mmdet3d."""
    def __init__(self, weights):
        super().__init__(); self.backbone, self.neck, self.bbox_head = nn.Module(), nn.Module(), nn.Module()
        self.backbone.blocks = nn.ModuleList(nn.Sequential(*conv(i, o, 2), *(m for _ in range(n) for m in conv(o, o))) for i, o, n in ((64, 64, 3), (64, 128, 5), (128, 256, 5)))
        self.neck.deblocks = nn.ModuleList(nn.Sequential(nn.ConvTranspose2d(i, 128, k, k, bias=False), nn.BatchNorm2d(128, eps=1e-3), nn.ReLU()) for i, k in ((64, 1), (128, 2), (256, 4)))
        self.bbox_head.conv_cls, self.bbox_head.conv_reg, self.bbox_head.conv_dir_cls = (nn.Conv2d(384, k, 1) for _, k in OUT)
        s = torch.load(weights, map_location="cpu", weights_only=True)["state_dict"]
        self.load_state_dict({k: v for k, v in s.items() if not k.startswith("voxel_encoder.")}, strict=True); self.eval()

    def forward(self, x):
        up = []
        for block, lift in zip(self.backbone.blocks, self.neck.deblocks):
            x = block(x); up.append(lift(x))
        x = torch.cat(up, 1); return self.bbox_head.conv_cls(x), self.bbox_head.conv_reg(x), self.bbox_head.conv_dir_cls(x)


def export(weights, out):
    torch.onnx.export(Grid(weights), torch.zeros(1, 64, NY, NX), out, opset_version=17, input_names=["grid"], output_names=[n for n, _ in OUT], dynamo=False)


def fast(weights, engine):
    """A PointPillars whose 2D network is the engine."""
    import tensorrt as trt
    from pointpillars import PointPillars, pillars
    net = PointPillars(weights); del net.backbone, net.neck, net.conv_cls, net.conv_reg, net.conv_dir_cls; torch.cuda.empty_cache()
    e = trt.Runtime(trt.Logger(trt.Logger.ERROR)).deserialize_cuda_engine(open(engine, "rb").read()); run = e.create_execution_context()
    room = {"grid": torch.zeros(1, 64, NY, NX, device="cuda"), **{n: torch.empty(1, k, NY // 2, NX // 2, device="cuda") for n, k in OUT}}
    for n, t in room.items():
        assert tuple(e.get_tensor_shape(n)) == tuple(t.shape) and e.get_tensor_dtype(n) == trt.DataType.FLOAT, n
        run.set_tensor_address(n, t.data_ptr())
    flat = room["grid"].view(64, -1)

    def heads(points):
        f, cells = pillars(points); flat.zero_(); flat[:, cells] = net.pfn(f).t()
        assert run.execute_async_v3(torch.cuda.current_stream().cuda_stream), "TensorRT failed"
        return [room[n][0].permute(1, 2, 0).reshape(-1, k // 6) for n, k in OUT]
    net.heads, net.engine = heads, (e, run); return net


def detect(engine, *args):
    import detect as D
    D.PointPillars = lambda weights: fast(weights, engine); sys.argv = ["detect.py", *args]; D.main()


def same(old, new, metres=.01, degrees=.1, score=.01):
    A, B = (pickle.load(open(p, "rb"))["boxes"] for p in (old, new)); assert A.keys() == B.keys(), "other frames"; D, lone, over = [], [], 0
    for f in A:
        (a, s, c), (b, q, d) = A[f], B[f]; free = set(range(len(b)))
        for i in np.argsort(-s):
            j = min((j for j in free if d[j] == c[i]), key=lambda j: np.hypot(*(a[i, :2] - b[j, :2])), default=None)
            if j is None or np.hypot(*(a[i, :2] - b[j, :2])) > 1:
                lone.append((f, int(c[i]), "only old", round(float(s[i]), 3))); continue
            free.discard(j); turn = abs((a[i, 6] - b[j, 6] + np.pi) % (2 * np.pi) - np.pi)
            D.append((np.abs(a[i, :6] - b[j, :6]).max(), np.degrees(turn), abs(s[i] - q[j])))
            if D[-1][0] > metres or D[-1][1] > degrees or D[-1][2] > score:
                over += 1; print(f"  over the limit: frame {f} class {c[i]} score {s[i]:.3f} -> {q[j]:.3f}, {D[-1][0]:.3f} m, {D[-1][1]:.2f} degrees")
        lone += [(f, int(d[j]), "only new", round(float(q[j]), 3)) for j in sorted(free)]
    D = np.array(D); show = lambda k: "/".join(f"{x:.5f}" for x in (*np.percentile(D[:, k], (50, 99)), D[:, k].max()))
    print(f"{len(A)} frames, {len(D)} boxes in both; median/99%/largest: position or size {show(0)} m, heading {show(1)} degrees, score {show(2)}; over {metres} m, {degrees} degrees or {score}: {over}")
    print(f"only on one side: {len(lone)} (class 2 = car: {sum(x[1] == 2 for x in lone)})", *lone, sep="\n  ")


if __name__ == "__main__":
    dict(export=export, detect=detect, same=same)[sys.argv[1]](*sys.argv[2:])

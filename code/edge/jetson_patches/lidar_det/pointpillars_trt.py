"""pointpillars.py with its 2D network (backbone, neck, heads) as a TensorRT engine. The rest is in pillars.c and runs on the CPU: crop to the picture,
pillars and their small network, decoding of the 100 best anchors, NMS. Only the grid, the engine and the search for the best anchors use the GPU.

  python3 pointpillars_trt.py export pointpillars.pth grid.onnx                 on a computer with onnx
  trtexec --onnx=grid.onnx --saveEngine=grid_fp32.engine                        in the container; --fp16, or --noTF32 for strict full precision
  python3 pointpillars_trt.py detect ENGINE <arguments of detect.py>            the file detect.py writes, made with the engine
  python3 pointpillars_trt.py same OLD.pkl NEW.pkl                              every difference between two such files
  python3 pointpillars_trt.py test [WEIGHTS]                                    pillars.c against the PyTorch it replaces, on made-up data
"""
import ctypes
import hashlib
import os
import pickle
import subprocess
import sys
import tempfile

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


def library():
    """pillars.c, compiled once per source text."""
    src = os.path.join(os.path.dirname(os.path.abspath(__file__)), "pillars.c"); so = os.path.join(tempfile.gettempdir(), f"pillars_{hashlib.sha256(open(src, 'rb').read()).hexdigest()[:16]}.so")
    if not os.path.exists(so):
        new = f"{so}.{os.getpid()}"; subprocess.run(["gcc", "-O3", "-ffp-contract=off", "-fno-math-errno", "-shared", "-fPIC", "-o", new, src, "-lm"], check=True); os.replace(new, so)      # two processes may start at once
    c = ctypes.CDLL(so); ptr, num, whole = ctypes.c_void_p, ctypes.c_double, ctypes.c_int
    c.crop.argtypes, c.encode.argtypes = [ptr, whole, *[ptr] * 4, *[num] * 3, ptr], [ptr, whole, *[ptr] * 8]; c.boxes.argtypes = [ptr, ptr, whole, ctypes.c_float, ctypes.c_float, whole, ptr]; c.overlap.argtypes, c.overlap.restype = [ptr, ptr], ctypes.c_float; c.rank.argtypes = [ptr, whole, ptr]
    return c


def norm_numbers(w):
    """(4, 64) for pillars.c: the small network's mean, scale, 1 / sqrt(variance + eps) and shift. The GPU rounds the root in its own way, so with a GPU
    it is read off a trial: the neighbour of the exact value with which ((x - mean) * scale) * root + shift, rounded once at the end, gives the GPU's answer."""
    mean, scale, var, shift = (w[f"norm.{k}"].float() for k in ("running_mean", "weight", "running_var", "bias")); root = (1 / (var.double() + np.float32(1e-3)).sqrt()).float()
    if torch.cuda.is_available():
        net = nn.BatchNorm1d(64, eps=1e-3); net.load_state_dict({f"{k}": w[f"norm.{k}"] for k in ("weight", "bias", "running_mean", "running_var")} | {"num_batches_tracked": torch.tensor(0)}); net.cuda().eval()
        x = torch.randn(64, 64, 32, generator=torch.Generator().manual_seed(0)) * var.sqrt()[:, None] * 3 + mean[:, None]
        with torch.no_grad():
            z = net(x.cuda()).cpu()
        near = torch.stack([(root.view(torch.int32) + k).view(torch.float32) for k in range(-4, 5)]); got = (((x - mean[:, None]) * scale[:, None]).double() * near[:, None, :, None].double() + shift[:, None].double()).float() == z
        same = got.double().mean((1, 3)); assert same.amax(0).min() > .999, "the GPU rounds in another way"; root = near.gather(0, same.argmax(0)[None])[0]
    return np.ascontiguousarray(torch.stack([mean, scale, root, shift]).numpy())


class Around:
    """Everything of PointPillars but its 2D network, in C. weights: the published state dict."""
    def __init__(self, weights):
        from pointpillars import anchors
        w = {k: weights[f"voxel_encoder.pfn_layers.0.{k}"].cpu() for k in ("linear.weight", "norm.weight", "norm.bias", "norm.running_mean", "norm.running_var")}; self.C, self.W, self.norm = library(), np.ascontiguousarray(w["linear.weight"].t().numpy()), norm_numbers(w)
        self.anchors, self.where = anchors("cpu").numpy(), np.zeros(NY * NX, np.int32); self.room(1 << 15)

    def room(self, n):
        """Memory for n points. The two arrays for the GPU are page-locked, if there is a GPU."""
        gpu = torch.cuda.is_available(); self.most, self.slot, self.num, self.sum, self.kept = n, np.empty(n, np.int32), np.empty(n, np.int32), np.empty((n, 3), np.float32), np.empty((n, 4), np.float32); self.cell, self.out = torch.empty(n, dtype=torch.int64, pin_memory=gpu), torch.empty(n, 64, pin_memory=gpu)

    def crop(self, P, K, R, t, plane):
        """detect.in_image and the lift of detect.main: the points in the picture, with the road where DAIR's is. Valid until the next call."""
        from detect import H, SOURCE_ROAD, W
        P = np.ascontiguousarray(P, np.float32); assert P.ndim == 2 and P.shape[1] == 4, "points must be x y z intensity"; len(P) > self.most and self.room(len(P)); v = [np.ascontiguousarray(x, float) for x in (K, R, t, plane)]
        return self.kept[:self.C.crop(P.ctypes.data, len(P), *(x.ctypes.data for x in v), SOURCE_ROAD, W, H, self.kept.ctypes.data)]

    def encode(self, Q):
        """pillars() and PillarNet: (cells,), (cells, 64), on the CPU. Valid until the next call."""
        Q = np.ascontiguousarray(Q, np.float32); assert Q.ndim == 2 and Q.shape[1] == 4, "points must be x y z intensity"
        if len(Q) > self.most:
            Q = Q.copy(); self.room(len(Q))
        m = self.C.encode(Q.ctypes.data, len(Q), self.W.ctypes.data, self.norm.ctypes.data, self.where.ctypes.data, self.slot.ctypes.data, self.num.ctypes.data, self.sum.ctypes.data, self.cell.data_ptr(), self.out.data_ptr()); return self.cell[:m], self.out[:m]

    @staticmethod
    def best(cls, reg, way):
        """The network's three outputs -> the 100 best anchors: their numbers and class scores, box and direction, (100, 13) on the same device."""
        from pointpillars import NMS_PRE
        c, r, w = cls.view(6, 3, -1), reg.view(6, 7, -1), way.view(6, 2, -1); k = c.amax(1).t().reshape(-1).sigmoid().topk(NMS_PRE)[1]; j, i = k % 6, k // 6
        return torch.cat([k[:, None].float(), c[j, :, i], r[j, :, i], w[j, :, i]], 1)

    def boxes(self, V):
        """Rows of best() as NumPy -> what PointPillars returns."""
        from pointpillars import MAX_BOXES, NMS_IOU, SCORE, to_ours
        A, V, out = self.anchors[V[:, 0].astype(int)], np.ascontiguousarray(V[:, 1:]), np.empty((MAX_BOXES, 9), np.float32)
        o = out[:self.C.boxes(A.ctypes.data, V.ctypes.data, len(V), SCORE, NMS_IOU, MAX_BOXES, out.ctypes.data)]; return to_ours(o[:, :7]), o[:, 7].copy(), o[:, 8].astype(int)


class Fast(Around):
    """net(Q) as PointPillars: Q (n, 4) in the picture and lifted. net.sweep(P, K, R, t, plane): the whole sweep, boxes at the height of the real road."""
    def __init__(self, weights, engine):
        import tensorrt as trt
        super().__init__(torch.load(weights, map_location="cpu", weights_only=True)["state_dict"])
        e = trt.Runtime(trt.Logger(trt.Logger.ERROR)).deserialize_cuda_engine(open(engine, "rb").read()); self.run = e.create_execution_context(); self.engine = e
        self.at = {"grid": torch.zeros(1, 64, NY, NX, device="cuda"), **{n: torch.empty(1, k, NY // 2, NX // 2, device="cuda") for n, k in OUT}}
        for n, t in self.at.items():
            assert tuple(e.get_tensor_shape(n)) == tuple(t.shape) and e.get_tensor_dtype(n) == trt.DataType.FLOAT, n
            self.run.set_tensor_address(n, t.data_ptr())
        self.flat, self.used = self.at["grid"].view(64, -1), None

    @torch.no_grad()
    def __call__(self, Q):
        cells, x = (v.to("cuda", non_blocking=True) for v in self.encode(Q))
        if self.used is not None:
            self.flat.index_fill_(1, self.used, 0.)                       # only what the last sweep filled: the whole grid is 55 MB
        self.flat.index_copy_(1, cells, x.t()); self.used = cells
        assert self.run.execute_async_v3(torch.cuda.current_stream().cuda_stream), "TensorRT failed"
        return self.boxes(self.best(*(self.at[n] for n, _ in OUT)).cpu().numpy())

    def sweep(self, P, K, R, t, plane):
        from detect import SOURCE_ROAD
        b, s, c = self(self.crop(P, K, R, t, plane)); b[:, 2] -= (SOURCE_ROAD - b[:, :2] @ plane[:2] - plane[2]).astype(np.float32); return b, s, c


def fast(weights, engine):
    return Fast(weights, engine)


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


def rectangles_overlap(a, b):
    """Overlap of two turned rectangles (x1, y1, x2, y2, clockwise angle), by cutting one polygon with the other's sides. For the test, apart from pillars.c."""
    def corners(r):
        x, y, c, s = (r[0] + r[2]) / 2, (r[1] + r[3]) / 2, np.cos(r[4]), np.sin(r[4]); d = np.array([(u - x, v - y) for u, v in ((r[0], r[1]), (r[2], r[1]), (r[2], r[3]), (r[0], r[3]))]); return d @ [[c, -s], [s, c]] + [x, y]
    area = lambda p: abs(sum(p[i - 1][0] * p[i][1] - p[i][0] * p[i - 1][1] for i in range(len(p)))) / 2
    A, B = corners(np.asarray(a, float)), corners(np.asarray(b, float)); p, q, turn = list(A), B, np.sign(np.linalg.det([B[1] - B[0], B[2] - B[1]]))
    for i in range(4):
        side = [turn * ((q[i] - q[i - 1])[0] * (v - q[i - 1])[1] - (q[i] - q[i - 1])[1] * (v - q[i - 1])[0]) for v in p]; new = []
        for j in range(len(p)):
            if side[j - 1] * side[j] < 0:
                new.append(p[j - 1] + (p[j] - p[j - 1]) * side[j - 1] / (side[j - 1] - side[j]))
            if side[j] >= 0:
                new.append(p[j])
        p = new
        if len(p) < 3:
            return 0.
    return area(p) / (area(A) + area(B) - area(p))


def test(weights=None):
    """pillars.c against the PyTorch it replaces. With a GPU the references run there, with its own NMS."""
    import detect as D
    import pointpillars as R
    torch.backends.cuda.matmul.allow_tf32 = False           # large products would run in TF32 here; those of a real sweep do not
    gpu = torch.cuda.is_available(); dev = "cuda" if gpu else "cpu"; exact = []; rng = np.random.default_rng(0); pfn = R.PillarNet()
    if weights:
        pfn.load_state_dict({k[len("voxel_encoder.pfn_layers.0."):]: v for k, v in torch.load(weights, map_location="cpu", weights_only=True)["state_dict"].items() if k.startswith("voxel_encoder.")})
    else:
        pfn.norm.running_mean.normal_(); pfn.norm.running_var.uniform_(.1, 2); pfn.norm.weight.data.uniform_(.2, 2); pfn.norm.bias.data.normal_()
    pfn.to(dev).eval(); net = Around({f"voxel_encoder.pfn_layers.0.{k}": v.cpu() for k, v in pfn.state_dict().items()}); cells = worst = 0
    for m in (40000, 90000, 300, 1, 0):                     # more points than there is room for, few, one, none; some cells with over 32 points
        P = np.c_[rng.uniform(-5, 75, m), rng.uniform(-45, 45, m), rng.normal(-1.5, 1.2, m), rng.random(m)].astype(np.float32); P[: m // 4, :2] = np.round(P[: m // 4, :2]) + rng.uniform(0, .1, (m // 4, 2))
        edge = np.abs((P[:, :2] - R.RANGE[:2]) / R.CELL % 1 - .5) < .4999; P = P[edge.all(1)]          # on a border the CPU, which divides, and the GPU, which multiplies, may disagree
        K, T, t, plane = np.array([[1300., 0, 960], [0, 1310, 600], [0, 0, 1]]), np.array([[0., -1, 0], [-.1736, 0, -.9848], [.9848, 0, -.1736]]), np.array([.1, .2, .3]), np.array([.011, -.004, -2.3])
        want = P[D.in_image(P, K, T, t)]; want[:, 2] += (D.SOURCE_ROAD - want[:, :2] @ plane[:2] - plane[2]).astype(np.float32); got = net.crop(P, K, T, t, plane); assert got.shape == want.shape and np.abs(got - want).max(initial=0) < 1e-6, "crop"
        for Q in (P, got.copy()):
            c, x = net.encode(Q)
            if not len(c):
                continue
            with torch.no_grad():
                f, d = R.pillars(torch.as_tensor(Q, device=dev)); y = pfn(f).cpu()
            o = c.argsort(); assert torch.equal(c[o], d.cpu()), "other cells"; cells += len(c); worst = max(worst, float((x[o] - y).abs().max())); exact.append((x[o] == y).float().mean().item())
    assert cells and worst < 5e-4 and not net.where.any(), worst
    near = [(rng.uniform(0, 3, 2), rng.uniform(.5, 5, 2), rng.uniform(-4, 4)) for _ in range(4000)]; near = np.array([[x, y, x + w, y + l, a] for (x, y), (w, l), a in near], np.float32); gap = max(abs(net.C.overlap(near[i].ctypes.data, near[i + 1].ctypes.data) - rectangles_overlap(near[i], near[i + 1])) for i in range(0, 4000, 2)); assert gap < 1e-3, gap
    for m in range(1, 101):                                 # many equal scores: the same order as the GPU's sort
        v, o = np.round(rng.random(m), 1).astype(np.float32), np.empty(m, np.int32); net.C.rank(v.ctypes.data, m, o.ctypes.data); assert (np.diff(v[o]) <= 0).all() and (not gpu or o.tolist() == torch.from_numpy(v).cuda().sort(0, descending=True)[1].tolist()), m
    if not gpu:
        def nms(b, s, limit):
            keep = []
            for i in s.argsort(descending=True).tolist():
                if all(rectangles_overlap(b[j], b[i]) <= limit for j in keep): keep.append(i)
            return torch.tensor(keep)
        R.nms_gpu = nms
    ref = type("", (), dict(anchors=R.anchors(dev)))(); found, off = 0, 0.
    for k in range(12):                                     # made-up answers of the network: a few groups of good anchors that overlap, and noise
        cls, reg, way = (torch.from_numpy(rng.normal(0, v, (1, n, NY // 2, NX // 2)).astype(np.float32)).to(dev) for v, (_, n) in zip((.5, .1, 1.), OUT)); cls -= 6.
        for _ in range(4 * k):
            y, x = rng.integers(0, NY // 2 - 3), rng.integers(0, NX // 2 - 3); cls[0, :, y:y + 3, x:x + 3] += float(rng.uniform(3, 9))
        ref.heads = lambda points: [v[0].permute(1, 2, 0).reshape(-1, n // 6) for v, (_, n) in zip((cls, reg, way), OUT)]; a = R.PointPillars.forward(ref, np.zeros((1, 4), np.float32)); b = net.boxes(net.best(cls, reg, way).cpu().numpy()); assert a[0].shape == b[0].shape and (a[2] == b[2]).all(), (k, len(a[0]), len(b[0]))
        found += len(a[0]); d = np.abs(a[0] - b[0]); d[:, 6] = np.abs((a[0][:, 6] - b[0][:, 6] + np.pi) % (2 * np.pi) - np.pi) if len(d) else 0; off = max(off, d.max(initial=0), np.abs(a[1] - b[1]).max(initial=0))
    assert found > 100 and off < 1e-4, off; print(f"pillars.c ok against PyTorch on the {'GPU' if gpu else 'CPU'}: crop the same, {cells} cells (largest difference {worst:.1e}, {min(exact):.1%} or more bit for bit), overlap {gap:.1e}, {found} boxes ({off:.1e})")


if __name__ == "__main__":
    dict(export=export, detect=detect, same=same, test=test)[sys.argv[1]](*sys.argv[2:])

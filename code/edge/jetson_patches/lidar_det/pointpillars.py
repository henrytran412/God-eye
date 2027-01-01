"""DAIR-V2X-I's published PointPillars (mmdetection3d 0.17.1), inference only.

Backbone and neck come from the BEVFusion fork. Its pillar encoder has an extra BatchNorm and swapped
grid axes, and it has no anchor head, so those two parts are written here to match 0.17.1.

  python3 pointpillars.py weights.pth        loads every weight and runs one synthetic cloud
"""
import sys

import numpy as np
import torch
from torch import nn

from mmdet3d.models.backbones.second import SECOND
from mmdet3d.models.necks.second import SECONDFPN
from mmdet3d.ops.iou3d.iou3d_utils import nms_gpu

RANGE = (0, -39.68, -3, 69.12, 39.68, 1)
CELL, NX, NY, MAX_POINTS = 0.16, 432, 496, 32
CLASSES = ("Pedestrian", "Cyclist", "Car")
ANCHORS = ((.6, .8, 1.73, -.6), (.6, 1.76, 1.73, -.6), (1.6, 3.9, 1.56, -1.78))     # w, l, h, z of the bottom
NMS_PRE, NMS_IOU, SCORE, MAX_BOXES = 100, 0.01, 0.1, 50                             # the published test_cfg


def pillars(p):
    """Points (n, 4) to (pillars, 32, 9) features and their grid cells."""
    lo, hi = p.new_tensor(RANGE[:3]), p.new_tensor(RANGE[3:])
    p = p[((p[:, :3] > lo) & (p[:, :3] < hi)).all(1)]
    c = ((p[:, :2] - lo[:2]) / CELL).long()
    cell, order = torch.sort(c[:, 1] * NX + c[:, 0], stable=True)       # stable: a pillar keeps its first 32 points
    p = p[order]
    cells, v, n = torch.unique_consecutive(cell, return_inverse=True, return_counts=True)
    rank = torch.arange(len(p), device=p.device) - (n.cumsum(0) - n)[v]
    k = rank < MAX_POINTS
    p, v, rank, n = p[k], v[k], rank[k], n.clamp(max=MAX_POINTS)
    mean = p.new_zeros(len(n), 3).index_add_(0, v, p[:, :3]) / n[:, None]
    off = p[:, :2] - (torch.stack([cells % NX, cells // NX], 1)[v] + .5) * CELL - lo[:2]
    f = p.new_zeros(len(n), MAX_POINTS, 9)                              # empty slots stay zero and do enter the max, as in 0.17.1
    f[v, rank] = torch.cat([off, p[:, 2:4], p[:, :3] - mean[v], off], 1)     # "legacy" encoder: x, y are overwritten by the offsets
    return f, cells


class PillarNet(nn.Module):
    def __init__(self):
        super().__init__()
        self.linear = nn.Linear(9, 64, bias=False)
        self.norm = nn.BatchNorm1d(64, eps=1e-3, momentum=0.01)

    def forward(self, f):
        return self.norm(self.linear(f).transpose(1, 2)).relu().max(2)[0]


def anchors(device):
    """(y, x, class, rotation, 7) in 0.17.1's order; its x range ends at 70.4, not at 69.12."""
    y, x = torch.linspace(RANGE[1], RANGE[4], NY // 2), torch.linspace(0, 70.4, NX // 2)
    a = torch.zeros(NY // 2, NX // 2, 3, 2, 7)
    a[..., 0], a[..., 1] = x[None, :, None, None], y[:, None, None, None]
    for i, (w, l, h, z) in enumerate(ANCHORS):
        a[..., i, :, 2:6] = torch.tensor([z, w, l, h])
    a[..., 1, 6] = 1.57
    return a.reshape(-1, 7).to(device)


class PointPillars(nn.Module):
    def __init__(self, weights=None, device="cuda"):
        super().__init__()
        self.pfn = PillarNet()
        self.backbone = SECOND(in_channels=64, layer_nums=[3, 5, 5], layer_strides=[2, 2, 2], out_channels=[64, 128, 256])
        self.neck = SECONDFPN(in_channels=[64, 128, 256], upsample_strides=[1, 2, 4], out_channels=[128, 128, 128])
        self.conv_cls, self.conv_reg, self.conv_dir_cls = (nn.Conv2d(384, 6 * k, 1) for k in (3, 7, 2))
        if weights:
            s = torch.load(weights, map_location="cpu", weights_only=True)["state_dict"]
            s = {k.replace("voxel_encoder.pfn_layers.0.", "pfn.").replace("bbox_head.", ""): v for k, v in s.items()}
            self.load_state_dict(s, strict=True)
        self.to(device).eval()
        self.register_buffer("anchors", anchors(device), persistent=False)

    def heads(self, points):
        f, cells = pillars(points)
        x = points.new_zeros(64, NY * NX)
        x[:, cells] = self.pfn(f).t()
        x = self.neck(self.backbone(x.view(1, 64, NY, NX)))[0]
        return [h(x)[0].permute(1, 2, 0).reshape(-1, k) for h, k in
                ((self.conv_cls, 3), (self.conv_reg, 7), (self.conv_dir_cls, 2))]

    @torch.no_grad()
    def forward(self, points):
        """(n, 4) x, y, z, intensity in 0..1 -> boxes (m, 7) x, y, bottom z, w, l, h, yaw; scores; labels.

        Output yaw is counter-clockwise from +x along l, the fork's convention for our stored boxes.
        """
        points = torch.as_tensor(points, dtype=torch.float32, device=self.anchors.device)
        cls, reg, way = self.heads(points)
        s = cls.sigmoid()
        k = s.max(1)[0].topk(NMS_PRE)[1]
        a, r, s, way = self.anchors[k], reg[k], s[k], way[k].argmax(1)
        d = torch.hypot(a[:, 3], a[:, 4])
        size = a[:, 3:6] * r[:, 3:6].exp()
        z = r[:, 2] * a[:, 5] + a[:, 2] + a[:, 5] / 2 - size[:, 2] / 2
        b = torch.cat([r[:, :2] * d[:, None] + a[:, :2], z[:, None], size, (r[:, 6] + a[:, 6])[:, None]], 1)
        corner = torch.cat([b[:, :2] - b[:, 3:5] / 2, b[:, :2] + b[:, 3:5] / 2, b[:, 6:7]], 1)
        out = []
        for c in range(3):
            i = torch.where(s[:, c] > SCORE)[0]
            if len(i):
                i = i[nms_gpu(corner[i], s[i, c], NMS_IOU)]
                out.append((i, s[i, c], torch.full_like(i, c)))
        if not out:
            return np.zeros((0, 7), np.float32), np.zeros(0, np.float32), np.zeros(0, int)
        i, score, label = (torch.cat(v) for v in zip(*out))
        o = score.argsort(descending=True)[:MAX_BOXES]
        i, b = i[o], b[i[o]]
        yaw = b[:, 6] - torch.floor(b[:, 6] / np.pi + 1) * np.pi + np.pi * way[i]
        return to_ours(torch.cat([b[:, :6], yaw[:, None]], 1).cpu().numpy()), score[o].cpu().numpy(), label[o].cpu().numpy()


def to_ours(b):
    """0.17.1 turns clockwise with l along -y at yaw 0. Its DAIR labels also swap w and l, so the longer side becomes l."""
    b = b.copy(); swap = b[:, 3] > b[:, 4]
    b[swap, 3], b[swap, 4] = b[swap, 4].copy(), b[swap, 3].copy()
    b[:, 6] = np.where(swap, -b[:, 6], -b[:, 6] - np.pi / 2)
    b[:, 6] = (b[:, 6] + np.pi) % (2 * np.pi) - np.pi
    return b


if __name__ == "__main__":
    # the same rectangle in both conventions
    def corners_old(w, l, r):
        x, y = np.array([[w, w, -w, -w], [l, -l, -l, l]]) / 2
        return np.stack([x * np.cos(r) + y * np.sin(r), -x * np.sin(r) + y * np.cos(r)], 1)

    def corners_new(w, l, r):
        u, v = np.array([[l, l, -l, -l], [w, -w, -w, w]]) / 2
        return np.stack([u * np.cos(r) - v * np.sin(r), u * np.sin(r) + v * np.cos(r)], 1)
    for w, l, r in ((1.8, 4.5, .3), (4.5, 1.8, .3), (4.5, 1.8, -2.)):
        n = to_ours(np.array([[0, 0, 0, w, l, 1.5, r]]))[0]
        d = np.linalg.norm(corners_old(w, l, r)[:, None] - corners_new(n[3], n[4], n[6])[None], axis=2)
        assert d.min(1).max() < 1e-6 and n[4] > n[3], (w, l, r)
    # pillars: at most 32 points, first come first kept, padding zero
    q = torch.tensor([[1.0, 0.0, -1.0, .1 * (i % 9)] for i in range(40)] + [[5.0, 5.0, 0., .5], [99., 0, 0, 0]])
    f, c = pillars(q)
    assert f.shape == (2, 32, 9) and torch.allclose(f[0, :, 3], q[:32, 3]) and (f[1, 1:] == 0).all()
    if len(sys.argv) > 1:
        m = PointPillars(sys.argv[1])
        rng = np.random.default_rng(0)
        print("all weights loaded;", [len(v) for v in m(np.c_[rng.uniform((0, -39, -2), (69, 39, 0), (20000, 3)), np.full(20000, .1)])])
    print("pointpillars.py ok")

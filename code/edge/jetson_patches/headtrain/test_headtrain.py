"""PC checks with a small stand-in head (torch and numpy only): python test_headtrain.py"""
import json
import math
import tempfile

import numpy as np
import torch
from torch import nn

import cache_features as C
import train_head as H

CFG = dict(point_cloud_range=[0, -51.2, -5, 102.4, 51.2, 3], voxel_size=[0.2, 0.2, 8], out_size_factor=4)
# x, y, bottom z, width, length, height, yaw, vx, vy: width and length differ on purpose
CARS = np.array([[20.3, -3.1, -1.7, 1.87, 4.6, 1.55, 0.4, 0, 0], [51.9, 10.2, -1.2, 1.7, 3.9, 1.9, -2.0, 0, 0]], np.float32)


def rot_map(yaw):
    return torch.stack([torch.full((128, 128), math.sin(yaw)), torch.full((128, 128), math.cos(yaw))])


class Task(nn.Module):
    def __init__(self):
        super().__init__()
        for name, n in (("reg", 2), ("height", 1), ("dim", 3), ("rot", 2), ("vel", 2), ("heatmap", 5)):
            stem = nn.Sequential(nn.Conv2d(8, 8, 3, padding=1, bias=False), nn.BatchNorm2d(8), nn.ReLU())
            self.add_module(name, nn.Sequential(stem, nn.Conv2d(8, n, 3, padding=1)))


class Head(nn.Module):
    def __init__(self):
        super().__init__()
        self.task_heads = nn.ModuleList([Task(), Task()])


class Forward(Task):
    def forward(self, x):                                         # as SeparateHead returns its branches
        return {name: branch(x) for name, branch in self.named_children()}


class MixedHead(nn.Module):
    """The head's parts in their own precisions, as on the board."""
    def __init__(self, shared, tasks):
        super().__init__()
        self.shared_conv = nn.Conv2d(8, 8, 1).to(shared)          # registered first, as in CenterHead
        self.task_heads = nn.ModuleList([Forward(), Forward()]).to(tasks)

    def get_bboxes(self, preds, metas):
        self.seen = [p[0] for p in preds]
        return [(torch.zeros(0, 9), torch.zeros(0), torch.zeros(0))]


def test_mixed_precision():
    torch.manual_seed(0)
    half, full = torch.float16, torch.float32
    for shared, tasks, odd in ((half, full, None), (full, half, None), (half, half, full)):
        head = MixedHead(shared, tasks).eval()
        if odd:                                       # one branch unlike the rest of its task head
            head.task_heads[0].rot.to(odd)
        feat = torch.randn(1, 8, 16, 16).to(shared)   # what shared_conv hands on
        with torch.no_grad():
            H.decode(head, feat, {})
            for task, got in zip(head.task_heads, head.seen):
                for name, branch in task.named_children():
                    want = branch(feat.to(branch[-1].weight.dtype))
                    assert got[name].dtype == want.dtype and torch.equal(got[name], want), (shared, tasks, name)
        assert not any(m._forward_pre_hooks for m in head.modules()), "hooks left behind"


def test_round_trip():
    cells, tgt, wgt, kept = H.targets(CARS, np.array([.9, .8]), np.ones((2, 8), np.float32), rot_map(0.4), CFG)
    assert len(cells) == 2
    for (ix, iy), t, car in zip(cells.tolist(), tgt.numpy(), CARS):
        # the decoder: row is x, column is y, z is the centre and comes down by half the height
        x, y = (ix + t[0]) * 0.8 + 0.0, (iy + t[1]) * 0.8 - 51.2
        dim = np.exp(t[3:6])
        assert np.allclose([x, y, t[2] - dim[2] / 2, *dim], car[:6], atol=1e-4)
        assert np.isclose(t[2], car[2] + car[5] / 2) and np.isclose(t[3], math.log(car[3]))     # width first
        yaw = math.atan2(t[6], t[7])
        assert abs(math.remainder(yaw - float(car[6]), math.pi)) < 1e-5       # same axis
        assert abs(math.remainder(yaw - 0.4, 2 * math.pi)) <= math.pi / 2     # the end the head already had
    near = np.r_[CARS[:1], CARS[:1] + [0.5, 0, 0, 0, 0, 0, 0, 0, 0], [[-5, 0, 0, 2, 4, 1.5, 0, 0, 0]]].astype(np.float32)
    assert len(H.targets(near, np.array([.5, .9, .7]), np.ones((3, 8)), rot_map(0), CFG)[0]) == 1   # duplicate, off grid


def test_unknown_is_not_background():
    cells, tgt, wgt, _ = H.targets(CARS[:1], np.ones(1), np.ones((1, 8)), rot_map(0), CFG)   # second car omitted
    other, _, _, _ = H.targets(CARS[1:], np.ones(1), np.ones((1, 8)), rot_map(0), CFG)
    orig = torch.full((128, 128), -2.0)
    out = {"car": orig.clone()[None, None].requires_grad_(True)}
    out.update({b: torch.zeros(1, n, 128, 128) for b, n in (("reg", 2), ("height", 1), ("dim", 3), ("rot", 2))})
    hard, soft, _ = H.losses(out, orig, cells, tgt, wgt)
    g = torch.autograd.grad(hard, out["car"], retain_graph=True)[0][0, 0]
    (ix, iy), (ox, oy) = cells[0].tolist(), other[0].tolist()
    assert g[ix, iy] < 0 and g[ox, oy] == 0 and int((g != 0).sum()) == 1
    assert torch.autograd.grad(soft, out["car"])[0].abs().max() == 0       # nothing moves it while unchanged
    raised = {**out, "car": (orig + 1)[None, None].requires_grad_(True)}           # every score moved up
    g = torch.autograd.grad(H.losses(raised, orig, cells, tgt, wgt)[1], raised["car"])[0][0, 0]
    assert g[ix, iy] == 0 and g[ox, oy] > 0        # targets are exempt; an omitted car is only held where it was
    none = torch.zeros(0, 2, dtype=torch.long), torch.zeros(0, 8), torch.zeros(0, 8)
    hard, _, box = H.losses(out, orig, *none)
    assert hard == 0 and box == 0


def test_teacher_rows():
    row = lambda **k: np.array([10, 0, -1, *k.get("size", (1.9, 4.5, 1.7)), 0, 0, 0, k.get("conf", .8),
                                k.get("kind", 0), k.get("n", 30), .7, 0, 0, 9, 9, k.get("cls", 0), k.get("top", 1.68)])
    prior = (1.87, 4.26, 1.55)
    rows = np.array([row(), row(kind=1), row(kind=3), row(conf=.2), row(n=4), row(cls=1),
                     row(size=prior, top=1.0), row(top=2.6)], np.float32)
    boxes, conf, w = H.teacher_boxes(rows, prior)
    assert len(boxes) == 3                                       # mono, LiDAR-only, weak, sparse, truck: unknown
    assert (w[0] == 1).all()
    assert w[1].tolist() == [1, 1, .25, .25, .25, .25, 0, 0]     # template size, unseen roof, no heading
    assert w[2, 2] == 0 and w[2, 5] == 0                         # returns above the box


def test_frozen():
    torch.manual_seed(0)
    head = Head()
    before = {k: v.clone() for k, v in head.state_dict().items()}
    cells, tgt, wgt, _ = H.targets(CARS, np.ones(2), np.ones((2, 8)), rot_map(0), CFG)
    feat = torch.randn(1, 8, 128, 128)
    H.fit(head, lambda i: (feat, torch.full((128, 128), -2.0)), [(cells, tgt, wgt)] * 3, [0, 1, 2], log=lambda s: None)
    after = head.state_dict()
    changed = {k for k in after if not torch.equal(after[k], before[k])}
    car = "task_heads.0.heatmap.1."
    allowed = {car + "weight", car + "bias"} | {f"task_heads.0.{b}.{n}" for b in H.BRANCHES
                                                for n in ("0.0.weight", "1.weight", "1.bias")}
    assert changed == allowed, changed ^ allowed
    for p in ("weight", "bias"):
        assert torch.equal(after[car + p][1:], before[car + p][1:])     # the other four class rows
        assert not torch.equal(after[car + p][0], before[car + p][0])
    snapshot, names = {k: v.clone() for k, v in head.state_dict().items()}, H.trainable(head)[0]
    H.check_frozen(head, snapshot, names)
    with torch.no_grad():
        head.task_heads[1].dim[1].bias[0] += 1
    refused(H.check_frozen, head, snapshot, names, error=RuntimeError)


def refused(f, *args, error=ValueError):
    try:
        f(*args)
    except error:
        return
    raise AssertionError(f"{f.__name__}{args[:1]} was accepted")


def test_frames():
    H.guard([564, 900, 1183], H.TRAIN)
    for bad in (0, 539, 540, 563, 1184, 1339, 2159):
        refused(H.guard, [600, bad], H.TRAIN)
    refused(H.guard, [539], range(0, 2160))                       # below 540 whatever the list says
    assert len(H.TRAIN) == 620 and len(H.SCORE_S03) == 258 and len(H.SCORE_S04) == 563
    with tempfile.TemporaryDirectory() as d:                      # a cache holding a scored frame
        json.dump(dict(frames=[dict(token="x/000600.pcd"), dict(token="x/001339.pcd")]), open(f"{d}/manifest.json", "w"))
        refused(H.load_cache, d, H.TRAIN)


def test_parity():
    class Boxes:
        def __init__(self, a): self.tensor = torch.tensor(a, dtype=torch.float32).reshape(-1, 9)
    out = lambda b, s: dict(boxes_3d=Boxes(b), scores_3d=torch.tensor(s), labels_3d=torch.zeros(len(s)))
    a = out(CARS.tolist(), [.6, .1001])
    assert C.same(a, a) and C.same(a, out(CARS[:1].tolist(), [.6001]))     # a box at the floor may come and go
    assert not C.same(a, out((CARS[:1] + 0.2).tolist(), [.6]))
    assert not C.same(out([], []), a)


if __name__ == "__main__":
    test_round_trip(); test_unknown_is_not_background(); test_teacher_rows(); test_frozen(); test_frames(); test_parity()
    test_mixed_precision()
    print("ok")

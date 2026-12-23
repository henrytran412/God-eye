"""Head-only Car adaptation on cached features: build targets, train, write predictions.

  python3 train_head.py train --arm self|teacher --cache DIR --teacher b6.props --size size.json --out DIR [--smoke]
  python3 train_head.py predict --cache DIR --base tumtraf_int8_outputs.pkl [--state HEAD.pt] --out preds.pkl

Reads cached features, the teacher's proposal file and detector outputs. It imports no dataset
module and reads no target annotation.

THE TEACHER IN USE (run.sh default: b6.props, the boxes of run c01_size_lidarlbl)
  Offline: nothing. A frame's boxes come from that frame's image boxes and LiDAR sweep.
  Label-informed: (1) the size prior is the median of DAIR-V2X-I LiDAR-frame training labels
  (source domain), but that label set was preferred knowing the target medians sit closer to
  it; (2) the teacher's recipe and constants were compared using target labels on development
  frames 540-2159, which include the training AND the scored frames here. Every number from this
  pipeline is therefore a development number, not a held-out one.
  Point run.sh at another teacher and this paragraph no longer describes it; the script prints
  the teacher's arguments and says OFFLINE when they use later or pooled frames.
"""
import argparse
import contextlib
import hashlib
import io
import json
import math
import os
import pickle
import time

import numpy as np
import torch
import torch.nn.functional as F

TRAIN = range(564, 1184)          # the only frames that are ever trained on
SCORE_S03 = range(1339, 1597)     # scored; frames 1184-1338 are a gap that nothing uses
SCORE_S04 = range(1597, 2160)
SCORE = range(SCORE_S03.start, SCORE_S04.stop)
STEPS, SEED, LR, DECAY, CAP = len(TRAIN), 0, 5e-5, 0.01, 5.0
BRANCHES = ("reg", "height", "dim", "rot")


def frame_of(token):
    return int(token.rsplit("/", 1)[-1].split(".")[0])


def guard(frames, allowed):
    bad = [f for f in frames if f < 540 or f not in allowed]
    if bad:
        raise ValueError(f"refused frames {bad[:5]}: below 540 or outside {allowed}")


def used_gib():                     # CPU and GPU share this memory on the board
    m = dict(line.split()[:2] for line in open("/proc/meminfo"))
    return (int(m["MemTotal:"]) - int(m["MemAvailable:"])) / 2 ** 20


def swapped():                      # pages moved to or from swap since boot
    return sum(int(line.split()[1]) for line in open("/proc/vmstat") if line.startswith("pswp"))


def sha(path):
    return hashlib.sha256(open(path, "rb").read()).hexdigest()


def load_cache(folder, allowed):
    man = json.load(open(os.path.join(folder, "manifest.json")))
    guard([frame_of(e["token"]) for e in man["frames"]], allowed)

    def get(i):
        e = man["frames"][i]
        raw = open(os.path.join(folder, e["file"]), "rb").read()
        assert hashlib.sha256(raw).hexdigest() == e["sha256"], f"{e['file']} changed on disk"
        x = torch.load(io.BytesIO(raw), map_location="cpu", weights_only=False)
        assert x["token"] == e["token"], e["file"]
        return x
    return man, get


def teacher_boxes(rows, prior):
    """propose.py rows (n, 19) -> boxes, confidences, weights on (x, y, z, w, l, h, sin, cos).

    Positives are COCO-car LiDAR fits with confidence >= 0.30 and a cluster of >= 5 points;
    ground-plane and LiDAR-only proposals are left unknown. prior is (width, length, height).
    """
    r = rows[(rows[:, 17] == 0) & (rows[:, 10] == 0) & (rows[:, 9] >= 0.3) & (rows[:, 11] >= 5)]
    w = np.ones((len(r), 8), np.float32)
    template = np.abs(r[:, 3:6] - np.asarray(prior)) < 1e-3       # size left at the source prior
    top, h = r[:, 18], r[:, 5]                                    # highest returns above the road
    z = np.where(template[:, 2] & (top < h - 0.2), 0.25, 1.0)     # roof not seen: weak
    z[~np.isfinite(top) | (top > h + 0.2)] = 0                    # unsupported or inconsistent
    w[:, 2] = w[:, 5] = z
    w[:, 3:5] = np.where(template[:, :2], 0.25, 1.0)
    w[:, 6:8] = ~template[:, 1:2]                                 # heading only if the length was seen
    return r[:, :9], r[:, 9], w


def targets(boxes, conf, weights, rot, cfg):
    """One target per car in CenterHead's own encoding (CenterHead.get_targets; board-checked).

    boxes are [x, y, bottom z, width, length, height, yaw, vx, vy]; rot is the unchanged head's
    (2, X, Y) sin and cos, which decides between a heading and its opposite. Velocity is never a
    target. Returns cells (k, 2), targets (k, 8), weights (k, 8) and the kept boxes (k, 9).
    """
    f = np.float32
    pc, vox, factor = cfg["point_cloud_range"], cfg["voxel_size"], f(cfg["out_size_factor"])
    cells, tgt, wgt, kept = [], [], [], []
    for i in np.argsort(-conf, kind="stable"):
        b = np.array(boxes[i], f)
        if not np.isfinite(b[:7]).all() or (b[3:6] <= 0).any():
            continue
        c = [(b[k] - f(pc[k])) / f(vox[k]) / factor for k in (0, 1)]
        ix, iy = int(c[0]), int(c[1])                          # truncation, as the native code
        if not (0 <= ix < rot.shape[1] and 0 <= iy < rot.shape[2]):
            continue
        if any(np.hypot(*(b[:2] - o[:2])) < 2.0 for o in kept):   # the decoder keeps one within 2 m
            continue
        heading = math.atan2(float(rot[0, ix, iy]), float(rot[1, ix, iy]))
        b[6] += math.pi * round((heading - float(b[6])) / math.pi)
        b[7:] = 0
        cells.append([ix, iy]); kept.append(b); wgt.append(weights[i])
        tgt.append([c[0] - ix, c[1] - iy, b[2] + b[5] / 2, *np.log(b[3:6]), np.sin(b[6]), np.cos(b[6])])
    return (torch.tensor(cells, dtype=torch.long).reshape(-1, 2),
            torch.from_numpy(np.array(tgt, f).reshape(-1, 8)),
            torch.from_numpy(np.array(wgt, f).reshape(-1, 8)),
            np.array(kept, f).reshape(-1, 9))


def trainable(head):
    """Freeze everything; open the four regression branches of task 0 and a copy of its Car row."""
    head.requires_grad_(False)
    task = head.task_heads[0]
    names = [f"task_heads.0.{b}.{n}.{p}" for b in BRANCHES for n, m in getattr(task, b).named_modules()
             if isinstance(m, torch.nn.Conv2d) for p, _ in m.named_parameters(recurse=False)]
    params = dict(head.named_parameters())
    for n in names:
        params[n].requires_grad_(True)
    last = task.heatmap[-1]
    car = [torch.nn.Parameter(last.weight[:1].detach().clone()), torch.nn.Parameter(last.bias[:1].detach().clone())]
    return names, [params[n] for n in names], car


def run_head(head, car, feat):
    task = head.task_heads[0]
    out = {b: getattr(task, b)(feat) for b in BRANCHES}
    with torch.no_grad():
        stem = task.heatmap[:-1](feat)
    out["car"] = F.conv2d(stem, car[0], car[1], task.heatmap[-1].stride, task.heatmap[-1].padding)
    return out


def losses(out, orig, cells, tgt, wgt):
    """(hard, soft, box). Unknown is not background: the hard focal loss touches target cells
    only; every other cell is held, weakly, to the unchanged head's own score."""
    logit, (ix, iy), k = out["car"][0, 0], cells.T, len(cells)
    p = logit[ix, iy].sigmoid().clamp(1e-4, 1 - 1e-4)
    hard = -((1 - p) ** 2 * (p + 1e-12).log()).sum() / max(k, 1)
    other = torch.ones_like(logit, dtype=torch.bool)
    other[ix, iy] = False
    soft = 0.1 * F.binary_cross_entropy_with_logits(logit[other], orig.sigmoid().detach()[other])
    pred = torch.cat([out[b] for b in BRANCHES], 1)[0][:, ix, iy].T
    box = 0.25 * ((pred - tgt).abs() * wgt).sum() / (k + 1e-4)
    return hard, soft, box


def peaks(logit):
    p = logit.sigmoid()
    return (p == F.max_pool2d(p[None, None], 3, 1, 1)[0, 0]) & (p > 0.45)


def check_frozen(head, before, names):
    """Every tensor and buffer outside the allowlist is bit for bit what it was."""
    task = head.task_heads[0]
    car_row = f"task_heads.0.heatmap.{len(task.heatmap) - 1}."
    for k, v in head.state_dict().items():
        if k in names:
            continue
        a, b = before[k], v.detach().cpu()
        if k in (car_row + "weight", car_row + "bias"):
            a, b = a[1:], b[1:]
        if a.numpy().tobytes() != b.numpy().tobytes():
            raise RuntimeError(f"ABORT: frozen tensor {k} changed")


def fit(head, get, tgts, order, log=print):
    """get(i) -> (features, unchanged Car logits); tgts[i] -> (cells, targets, weights)."""
    head.float().eval()                    # every BN keeps its statistics and affine weights
    names, params, car = trainable(head)
    before = {k: v.detach().cpu().clone() for k, v in head.state_dict().items()}
    opt = torch.optim.AdamW(params + car, lr=LR, weight_decay=DECAY)
    probe = range(0, len(tgts), max(len(tgts) // 20, 1))          # fixed, training frames only
    reg = head.task_heads[0].reg[-1].weight
    for step, i in enumerate(order):
        feat, orig = get(i)
        cells, tgt, wgt = (v.to(feat.device) for v in tgts[i])
        terms = losses(run_head(head, car, feat), orig, cells, tgt, wgt)
        loss = sum(terms)
        if not torch.isfinite(loss):
            raise RuntimeError(f"ABORT step {step}: nonfinite loss")
        loss.backward()
        if len(cells) and not all(p.grad is not None and p.grad.abs().sum() > 0 for p in (car[0], reg)):
            raise RuntimeError(f"ABORT step {step}: no gradient on a supervised frame")
        if not torch.isfinite(torch.nn.utils.clip_grad_norm_(params + car, CAP)):
            raise RuntimeError(f"ABORT step {step}: nonfinite gradient")
        opt.step()
        opt.zero_grad(set_to_none=True)
        if step % 100 == 0:
            log(f"step {step}: {len(cells)} cars, hard {terms[0]:.3f} soft {terms[1]:.4f} box {terms[2]:.3f}")
        if step < 50 and step % 10 == 9:
            n = n0 = 0
            for j in probe:
                feat, orig = get(j)
                with torch.no_grad():
                    out = run_head(head, car, feat)
                p = peaks(out["car"][0, 0])
                n, n0 = n + int(p.sum()), n0 + int(peaks(orig).sum())
                if not torch.isfinite(out["dim"][0][:, p].exp()).all():
                    raise RuntimeError(f"ABORT step {step}: nonfinite Car dimensions")
            log(f"probe after step {step}: {n} Car peaks over 0.45, unchanged head {n0}")
            if not 0.5 * n0 <= n <= 2 * max(n0, 1):
                raise RuntimeError(f"ABORT step {step}: Car peaks {n} outside 0.5-2x of {n0}")
    with torch.no_grad():
        head.task_heads[0].heatmap[-1].weight[0] = car[0][0]
        head.task_heads[0].heatmap[-1].bias[0] = car[1][0]
    check_frozen(head, before, names)


@contextlib.contextmanager
def own_precision(head, autocast=False):
    """Run the task heads as the full model does: every convolution gets its input in its own
    weights' precision (shared_conv, the task heads and their branches need not match), and
    under autocast when the full model ran the head under it."""
    def cast(conv, inputs):
        return (inputs[0].to(conv.weight.dtype),)
    hooks = [m.register_forward_pre_hook(cast) for m in head.task_heads.modules()
             if isinstance(m, torch.nn.modules.conv._ConvNd)]
    try:
        with torch.autocast("cuda", enabled=autocast):
            yield
    finally:
        for h in hooks:
            h.remove()


def decode(head, feat, meta, autocast=False):
    """The stock head after its shared convolution, and the stock decoder."""
    with own_precision(head, autocast):
        boxes, scores, labels = head.get_bboxes([[t(feat)] for t in head.task_heads], [meta])[0]
    return {"boxes_3d": boxes.to("cpu"), "scores_3d": scores.cpu(), "labels_3d": labels.cpu(), "metas": meta}


def native_check(head, meta, cells, tgt, kept, shape):
    """Board only: targets() equals CenterHead.get_targets, and a perfect output decodes back."""
    from mmdet3d.core.bbox import LiDARInstance3DBoxes
    k, (nx, ny) = len(kept), shape
    gt = LiDARInstance3DBoxes(torch.from_numpy(kept), box_dim=9)
    _, anno, ind, mask = head.get_targets([gt], [torch.zeros(k, dtype=torch.long)])
    assert int(mask[0].sum()) == k and torch.equal(ind[0][0, :k].cpu(), cells[:, 0] * ny + cells[:, 1])
    assert torch.allclose(anno[0][0, :k, :8].cpu(), tgt, atol=1e-4), "targets differ from get_targets"
    size = dict(reg=2, height=1, dim=3, rot=2, vel=2)
    preds = [[{**{b: torch.zeros(1, n, nx, ny).cuda() for b, n in size.items()},
               "heatmap": torch.full((1, c, nx, ny), -20.0).cuda()}] for c in head.num_classes]
    ix, iy = cells[0].tolist()
    preds[0][0]["heatmap"][0, 0, ix, iy] = 10
    for b, part in zip(BRANCHES, tgt[0].split([2, 1, 3, 2])):
        preds[0][0][b][0, :, ix, iy] = part.cuda()
    got = head.get_bboxes(preds, [meta])[0][0].tensor.cpu().numpy()
    assert len(got) == 1 and np.abs(got[0, :6] - kept[0, :6]).max() < 1e-3, ("decode", got, kept[0])
    assert abs(math.remainder(float(got[0, 6] - kept[0, 6]), 2 * math.pi)) < 1e-3, ("yaw", got, kept[0])


def train(a):
    torch.manual_seed(SEED)
    torch.backends.cudnn.deterministic, torch.backends.cudnn.benchmark = True, False
    swap0, peak = swapped(), used_gib()
    man, get = load_cache(a.cache, TRAIN)
    n = len(man["frames"])
    assert a.smoke or [frame_of(e["token"]) for e in man["frames"]] == list(TRAIN), "cache is not all of TRAIN"
    head = torch.load(os.path.join(a.cache, "head.pt"), weights_only=False).float().cuda().eval()
    teacher = pickle.load(open(a.teacher, "rb"))
    assert teacher.get("schema") == 4, "old proposal layout"
    offline = [k for k in ("roadmap", "bg", "links", "heights") if teacher["args"].get(k)]
    print(f"TEACHER {sha(a.teacher)[:12]} {'OFFLINE ' + str(offline) if offline else 'per-frame'}: {teacher['args']}")
    size = json.load(open(a.size))
    prior = [size[k]["median"] for k in ("width", "length", "height")]
    where = {t: i for i, t in enumerate(teacher["tokens"])}

    tgts, frames, checked = [], [], 0
    for i, e in enumerate(man["frames"]):
        x = get(i)
        if a.arm == "teacher":
            boxes, conf, wgt = teacher_boxes(teacher["props"][where[e["token"]]], prior)
        else:                       # the unchanged head's own cars: > 0.45 and a LiDAR cluster
            boxes, conf = x["self"]
            wgt = np.ones((len(boxes), 8), np.float32)
        cells, tgt, wgt, kept = targets(boxes, conf, wgt, x["rot"], head.train_cfg)
        tgts.append((cells, tgt, wgt))
        frames.append(dict(token=e["token"], boxes=kept.tolist(), weights=wgt.tolist()))
        if len(kept) and checked < 20:
            native_check(head, x["meta"], cells, tgt, kept, x["rot"].shape[1:])
            checked += 1
    total = sum(len(t[0]) for t in tgts)
    empty = sum(len(t[0]) == 0 for t in tgts)
    print(f"TARGETS {a.arm}: {total} cars on {n} frames, {empty} frames with none; native check on {checked}")
    assert total and checked, "no positive target at all"

    order = np.random.default_rng(SEED).permutation(n)[:10 if a.smoke else STEPS].tolist()
    os.makedirs(a.out, exist_ok=True)
    stem = os.path.join(a.out, a.arm)
    with open(stem + "_targets.json", "x") as f:          # frozen before the first step
        json.dump(dict(arm=a.arm, seed=SEED, order=order, teacher_sha256=sha(a.teacher),
                       cache_sha256=sha(os.path.join(a.cache, "manifest.json")), frames=frames), f)

    stamps = []

    def feats(i):
        nonlocal peak
        stamps.append(time.time())
        x = get(i)
        peak = max(peak, used_gib())
        return x["feat"].float().cuda(), x["car"].float().cuda()

    t0 = time.time()
    fit(head, feats, tgts, order)
    # the gate times steps 2-9: after warm-up, before the first probe
    step = (stamps[9] - stamps[1]) / 8 if a.smoke and len(stamps) > 9 else (time.time() - t0) / len(order)
    peak = max(peak, used_gib())
    pages = swapped() - swap0
    print(f"TRAINED {len(order)} steps, {step:.3f} s each, peak used {peak:.2f} GiB, {pages} swap pages; frozen tensors identical")
    if a.smoke:
        worst, pages = max(peak, man["peak_used_gib"]), pages + man["swapped"]
        # 2 trainings; 3 predictions, taken to cost a step per frame; 4 scorings of about 90 s each
        minutes = (man["sec_per_frame"] * (len(TRAIN) + len(SCORE))
                   + (2 * STEPS + 3 * len(SCORE)) * step + 4 * 90) / 60
        print(f"GATE peak {worst:.2f} GiB (limit 6.1), swap pages {pages}, projected {minutes:.0f} min (limit 45)")
        assert worst <= 6.1 and pages < 1000 and minutes <= 45, "GATE failed"
        return
    with open(stem + "_head.pt", "xb") as f:              # never overwrites a checkpoint
        torch.save(dict(state_dict={k: v.cpu() for k, v in head.state_dict().items()}, arm=a.arm,
                        base_sha256=man["checkpoint_sha256"], targets_sha256=sha(stem + "_targets.json")), f)
    print(f"wrote {stem}_head.pt {sha(stem + '_head.pt')[:12]}")


def predict(a):
    """Predictions for the scored frames; every other development frame is left empty."""
    import mmcv
    from mmdet3d.core.bbox import LiDARInstance3DBoxes
    assert not os.path.exists(a.out), f"{a.out} exists"
    man, get = load_cache(a.cache, SCORE)
    assert [frame_of(e["token"]) for e in man["frames"]] == list(SCORE), "cache is not all of SCORE"
    head = torch.load(os.path.join(a.cache, "head.pt"), weights_only=False).float().cuda().eval()
    if a.state:
        s = torch.load(a.state, map_location="cpu", weights_only=False)
        assert s["base_sha256"] == man["checkpoint_sha256"], "head was trained on another extractor"
        head.load_state_dict(s["state_dict"])
    from cache_features import same
    stored = mmcv.load(a.base)[540:2160]
    empty = dict(boxes_3d=LiDARInstance3DBoxes(torch.zeros(0, 9), box_dim=9),
                 scores_3d=torch.zeros(0), labels_3d=torch.zeros(0, dtype=torch.int32))
    outs = [{**r, **empty} for r in stored]
    count, matched = np.zeros(10, int), 0
    with torch.no_grad():
        for i, e in enumerate(man["frames"]):
            r = outs[frame_of(e["token"]) - 540]
            assert r["metas"]["token"] == e["token"], "base outputs are for other frames"
            x = get(i)
            d = decode(head, x["feat"].cuda(), x["meta"], man.get("autocast", False))
            matched += same(d, stored[frame_of(e["token"]) - 540])
            r.update({k: d[k] for k in ("boxes_3d", "scores_3d", "labels_3d")})
            count += np.bincount(d["labels_3d"][d["scores_3d"] > 0.45].numpy(), minlength=10)
    mmcv.dump(outs, a.out)
    if not a.state:            # the reference should be the detector whose scores are on record
        print(f"unchanged head equals the stored detector outputs on {matched} of {len(man['frames'])} frames")
    print(f"wrote {a.out}; boxes over 0.45 by class on scored frames {count.tolist()}")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("mode", choices=["train", "predict"])
    ap.add_argument("--cache", required=True); ap.add_argument("--out", required=True)
    ap.add_argument("--arm", choices=["self", "teacher"]); ap.add_argument("--teacher"); ap.add_argument("--size")
    ap.add_argument("--smoke", action="store_true", help="10 disposable steps, no checkpoint, gate on memory and time")
    ap.add_argument("--base"); ap.add_argument("--state")
    a = ap.parse_args()
    (train if a.mode == "train" else predict)(a)


if __name__ == "__main__":
    main()

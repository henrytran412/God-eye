"""Could the frozen detector's head be trained on teacher boxes on this board? A probe only.

Takes 10 development frames through the frozen network, keeps the head's input features,
and times one forward and backward pass of the head per frame against v5's boxes (no
target label). There is no optimiser: no weight changes and nothing is saved.

  python3 head_probe.py <config> <checkpoint> --teacher v5.pkl
"""
import argparse
import time
from functools import partial

import mmcv
import torch
from mmdet3d.core.bbox import LiDARInstance3DBoxes
from mmdet3d.datasets import v2x_dataset as V

import dev

ap = argparse.ArgumentParser()
ap.add_argument("config"); ap.add_argument("checkpoint"); ap.add_argument("--teacher", required=True)
a = ap.parse_args()
gib = lambda b: round(b / 2 ** 30, 2)
rss = lambda: round(int(next(l for l in open("/proc/self/status") if l.startswith("VmHWM")).split()[1]) / 2 ** 20, 2)
_, ds = dev.dev_dataset(a.config)
frames = list(range(100, 1600, 150))
teacher = mmcv.load(a.teacher)
model = torch.load(a.checkpoint, map_location="cuda", weights_only=False)
model = getattr(model, "module", model).cuda().eval()
head = model.heads["object"]
print("PROBE checkpoint", a.checkpoint.split("/")[-1], "head parameters",
      sum(p.numel() for p in head.parameters()), "of", sum(p.numel() for p in model.parameters()),
      "dtypes", {str(p.dtype) for p in head.parameters()})
feats, hook = [], head.register_forward_pre_hook(lambda m, x: feats.append(x[0].detach().cpu()))
loader = torch.utils.data.DataLoader(torch.utils.data.Subset(ds, frames), batch_size=1, num_workers=2,
                                     collate_fn=partial(V.collate_fn, is_return_depth=False))
t0 = time.time()
with torch.no_grad():
    for d in loader:
        d = {k: v.cuda() if torch.is_tensor(v) else [x.cuda() if torch.is_tensor(x) else x for x in v]
             if isinstance(v, list) and k == "points" else v for k, v in d.items()}
        model(return_loss=False, **d)
hook.remove()
f = feats[0]
print(f"PROBE export {len(feats)} features {tuple(f.shape)} {f.dtype}, {(time.time()-t0)/len(feats):.2f} s/frame with loading, "
      f"peak GPU {gib(torch.cuda.max_memory_allocated())} GiB; 1620 frames in FP16 = {gib(f.numel()*2*1620)} GiB on disk")
del model
torch.cuda.empty_cache(); torch.cuda.reset_peak_memory_stats()
before = [p.detach().clone() for p in head.parameters()]
head = head.float().train()
for p in head.parameters():
    p.requires_grad_(True)
times = []
for i, x in zip(frames, feats):
    b, l = teacher[i]["boxes_3d"].tensor.float(), teacher[i]["labels_3d"]
    gb = LiDARInstance3DBoxes(b, box_dim=9)                    # teacher z is already the bottom face
    torch.cuda.synchronize(); t = time.time()
    loss = sum(head.loss([gb.to("cuda")], [l.cuda()], head(x.float().cuda(), None)).values())
    loss.backward(); torch.cuda.synchronize(); times.append(time.time() - t)
    g = sum(p.grad is not None and float(p.grad.abs().sum()) > 0 for p in head.parameters())
    head.zero_grad(set_to_none=True)
step = sorted(times[1:])[len(times[1:]) // 2]
assert all(torch.equal(p.float(), q.float()) for p, q in zip(head.parameters(), before)), "weights moved"
print(f"PROBE step median {step:.3f} s (first {times[0]:.2f}), loss {float(loss):.2f} finite {bool(torch.isfinite(loss))}, "
      f"{g} tensors with gradient, peak GPU {gib(torch.cuda.max_memory_allocated())} GiB, peak process {rss()} GiB")
print(f"PROBE projected: {step*1620/60:.0f} min per epoch of 1620 frames from cached features, excluding disk reads "
      f"and the optimiser update; weights unchanged and discarded")

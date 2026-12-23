"""Run the frozen INT8 extractor once and keep what the head needs.

  python3 cache_features.py <config> <checkpoint> --set train|score --out DIR [--limit N] [--source fp16.pth]

Per frame: the shared head features (1, 64, 128, 128), the unchanged head's Car logits and
heading, and for training frames its confident Car boxes that hold a LiDAR cluster (the
self-training labels). The head is saved beside them, so training never loads the extractor.
The dataset runs in test mode and its annotations are deleted first. Every frame is decoded
again from the cache and compared with the full model's boxes: FP16 where that reproduces
them, FP32 for a frame where it does not.
"""
import argparse
import json
import os
import time
from functools import partial

import numpy as np
import torch

import train_head as H


def same(a, b, cut=0.15):
    """Every box scoring over cut in either output has a twin in the other."""
    A, B = ([o[k] for k in ("boxes_3d", "scores_3d", "labels_3d")] for o in (a, b))
    A, B = ([x[0].tensor.numpy(), x[1].numpy(), x[2].numpy()] for x in (A, B))
    for (P, S, L), (Q, R, M) in ((A, B), (B, A)):
        for p, s, l in zip(P, S, L):
            if s < cut:
                continue
            turn = np.abs((Q[:, 6] - p[6] + np.pi) % (2 * np.pi) - np.pi)
            if not ((M == l) & (np.abs(R - s) < 0.01) & (np.abs(Q[:, :6] - p[:6]).max(1) < 0.05) & (turn < 0.02)).any():
                return False
    return True


def supported(box, P, gmap, gfb):
    """The teacher's evidence rule on the raw points inside a box: a cluster of >= 5 of them."""
    import label_free_teacher as T
    c, s = np.cos(box[6]), np.sin(box[6])
    d = P[:, :2] - box[:2]
    m = (np.abs(d @ [c, s]) <= box[4] / 2 + 0.2) & (np.abs(d @ [-s, c]) <= box[3] / 2 + 0.2)
    fit = T.fit_box(P[m], gmap, gfb, 0.0, return_cluster=True) if m.sum() >= 5 else None
    return fit is not None and len(np.unique(fit[1][:, :3], axis=0)) >= 5


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("config"); ap.add_argument("checkpoint")
    ap.add_argument("--set", choices=["train", "score"], required=True); ap.add_argument("--out", required=True)
    ap.add_argument("--limit", type=int, default=0)
    ap.add_argument("--source", default="", help="source FP16 model: report whether its head is this one")
    a = ap.parse_args()
    allowed = H.TRAIN if a.set == "train" else H.SCORE
    frames = list(allowed)[:a.limit or None]
    H.guard(frames, allowed)
    os.makedirs(a.out)                            # fails rather than reuse a cache

    import label_free_teacher as T
    from mmdet3d.datasets import v2x_dataset as V
    import dev
    swap0, peak = H.swapped(), H.used_gib()
    _, ds = dev.dev_dataset(a.config)
    for info in ds.infos:
        info.pop("ann_infos", None)               # no label can be read from here on
    model = torch.load(a.checkpoint, map_location="cuda", weights_only=False)
    model = getattr(model, "module", model).cuda().eval()
    head, got = model.heads["object"], {}
    hooks = [head.shared_conv.register_forward_hook(lambda m, i, o: got.update(feat=o.detach())),
             head.task_heads[0].register_forward_hook(
                 lambda m, i, o: got.update(car=o["heatmap"][0, 0].detach().clone(), rot=o["rot"][0].detach().clone(),
                                            autocast=torch.is_autocast_enabled()))]
    loader = torch.utils.data.DataLoader(torch.utils.data.Subset(ds, [f - 540 for f in frames]), batch_size=1,
                                         num_workers=2, collate_fn=partial(V.collate_fn, is_return_depth=False))
    entries, t0, drift, wide = [], None, 0.0, 0
    with torch.no_grad():
        for frame, d in zip(frames, loader):
            d = {k: v.cuda() if torch.is_tensor(v) else [x.cuda() for x in v] if k == "points" else v
                 for k, v in d.items()}
            full = model(return_loss=False, **d)[0]
            meta, token = full["metas"], full["metas"]["token"]
            assert H.frame_of(token) == frame, (token, frame)
            feat, car, rot, auto = (got[k] for k in ("feat", "car", "rot", "autocast"))   # decode() fires hooks again
            if not entries:                       # what the full model really runs in, for the log
                print(f"HEAD precision: features {feat.dtype}, autocast {auto}, weights "
                      f"{sorted({f'{n.split(chr(46))[0]} {p.dtype}' for n, p in head.named_parameters()})}")
            for dtype in (torch.float16, torch.float32):
                kept = feat.to(dtype)
                if same(full, H.decode(head, kept, meta, auto)):
                    break
            else:
                raise SystemExit(f"frame {frame}: the cached features do not give the full model's boxes")
            wide += dtype == torch.float32
            with H.own_precision(head, auto):
                again = head.task_heads[0](kept)["heatmap"][0, 0]
            drift = max(drift, float((again - car).abs().max()))
            rec = dict(token=token, meta=meta, feat=kept.cpu(), car=car.float().cpu(), rot=rot.float().cpu())
            if a.set == "train":
                P = d["points"][0].cpu().numpy()[:, :3].astype(np.float64)
                gmap, gfb = T.ground_map(P), float(np.percentile(P[:, 2], 5))
                B, S = full["boxes_3d"].tensor.numpy(), full["scores_3d"].numpy()
                k = [i for i in np.where((full["labels_3d"].numpy() == 0) & (S > 0.45))[0]
                     if supported(B[i], P, gmap, gfb)]
                rec["self"] = (B[k].astype(np.float32), S[k])
            path = os.path.join(a.out, f"{frame}.pt")
            torch.save(rec, path)
            entries.append(dict(token=token, file=f"{frame}.pt", sha256=H.sha(path), dtype=str(kept.dtype)))
            peak = max(peak, H.used_gib())
            t0 = t0 or time.time()                # the first frame is warm-up
    spf = (time.time() - t0) / max(len(frames) - 1, 1)

    for h in hooks:
        h.remove()
    head.cpu()
    torch.save(head, os.path.join(a.out, "head.pt"))
    if a.source:
        try:
            s = torch.load(a.source, map_location="cpu", weights_only=False)
            s = getattr(s, "module", s).heads["object"].state_dict()
            equal = all(torch.equal(v.float(), s[k].float()) for k, v in head.state_dict().items())
            print(f"HEAD equals the source model's head: {equal}")
        except Exception as e:                    # a report only; the INT8 file's head is what is used
            print(f"HEAD source check could not run: {e!r}")
    swaps = H.swapped() - swap0
    with open(os.path.join(a.out, "manifest.json"), "x") as f:
        json.dump(dict(set=a.set, checkpoint_sha256=H.sha(a.checkpoint), head_sha256=H.sha(os.path.join(a.out, "head.pt")),
                       shape=list(feat.shape), autocast=auto, sec_per_frame=spf, peak_used_gib=peak,
                       swapped=swaps, frames=entries), f)
    print(f"CACHED {len(entries)} {a.set} frames {tuple(feat.shape)}, {wide} needed FP32, "
          f"max Car logit drift {drift:.4f}, {spf:.2f} s/frame, peak used {peak:.2f} GiB, {swaps} swap pages")


if __name__ == "__main__":
    main()

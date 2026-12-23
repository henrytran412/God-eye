"""Run unchanged V2XFusion with the target image rescaled to the source focal length.

TUMTraf's lens is 1.69x wider than DAIR's (fx 1293 against 2183). The camera branch learned
how appearance maps to height and depth at DAIR's focal length. Cars are not too small
overall: at the median depths (31.6 m against 68.3 m) target cars already cover 1.28x more
pixels than source cars, and enlarging makes that 2.16x. So the test is whether matching
the focal length helps, and it could just as well hurt near cars and help far ones.

This enlarges the image, cuts DAIR-sized 1920x1080 windows, updates the intrinsics to match
and reruns the same weights. One window cannot hold the enlarged image, so four corner
windows cover it. A box counts from any window that sees its centre; duplicates across
windows go to the window that sees it furthest from an inner border.

--sham is the control: the same four windows, resampling and merging, but each window is
shrunk back to its own place on a mean-coloured full frame, so the focal length is unchanged.
--tiles none leaves the input alone and must reproduce the stored baseline.

  python3 zoom_infer.py <config> <checkpoint> --out preds.pkl [--scale 1.688] [--limit N]
"""
import argparse
import copy
import types
import warnings
from functools import partial

import mmcv
import numpy as np
import torch
from mmcv.parallel import MMDataParallel
from PIL import Image
from mmdet3d.datasets import v2x_dataset as V

import dev
import geom

warnings.filterwarnings("ignore")
WINDOW = None                         # (scale, x0, y0) for the item being loaded
SHAM = False


def open_zoomed(path):
    img = Image.open(path)
    if WINDOW is None:
        return img
    s, x0, y0 = WINDOW
    box = (x0 / s, y0 / s, min((x0 + 1920) / s, img.size[0]), min((y0 + 1080) / s, img.size[1]))
    big = img.convert("RGB").resize((1920, 1080), Image.BICUBIC, box=box)
    if not SHAM:
        return big
    x, y, x2, y2 = (round(v) for v in box)
    full = Image.new("RGB", img.size, (104, 116, 124))      # normalises to zero: the loader swaps R and B
    full.paste(big.resize((x2 - x, y2 - y), Image.BICUBIC), (x, y))
    return full


class Tiled(torch.utils.data.Dataset):
    def __init__(self, ds, frames, tiles, s):
        self.ds, self.s, self.items = ds, s, [(i, t) for i in frames for t in tiles]

    def __len__(self):
        return len(self.items)

    def __getitem__(self, k):
        global WINDOW
        i, t = self.items[k]
        info = self.ds.infos[i]
        try:
            if t is not None:
                WINDOW = (self.s, *t)
            if t is not None and not SHAM:
                info2 = copy.deepcopy(info)
                for c in info2["cam_infos"].values():
                    cs = c["calibrated_sensor"]
                    cs["camera_intrinsic"] = geom.zoom_K(np.asarray(cs["camera_intrinsic"], float), self.s, *t).tolist()
                self.ds.infos[i] = info2
            return self.ds[i]
        finally:
            self.ds.infos[i], WINDOW = info, None


def main() -> int:
    global SHAM
    ap = argparse.ArgumentParser()
    ap.add_argument("config"); ap.add_argument("checkpoint")
    ap.add_argument("--out", required=True)
    ap.add_argument("--scale", type=float, default=2183 / 1293)
    ap.add_argument("--tiles", choices=["corners", "none"], default="corners")
    ap.add_argument("--calib", default="", help="corrected camera calibration, see dev.correct_calibration")
    ap.add_argument("--sham", action="store_true")
    ap.add_argument("--nms", type=float, default=2.0, help="metres between duplicates of one vehicle; "
                    "half that for people and cycles. Two cars cannot be closer than a car's width")
    ap.add_argument("--seq", choices=list(dev.SEQ), help="rerun one recording; --rest supplies the others")
    ap.add_argument("--rest", default="", help="stored output of the unchanged detector")
    ap.add_argument("--limit", type=int, default=0)
    a = ap.parse_args()
    SHAM = a.sham

    _, ds = dev.dev_dataset(a.config)
    if a.calib:
        dev.correct_calibration(ds, a.calib)
    frames = range(*dev.SEQ[a.seq]) if a.seq else range(a.limit or len(ds))
    rest = mmcv.load(a.rest) if a.rest else None
    if rest is not None and len(rest) == 2160:
        rest = rest[540:]
    assert bool(a.seq) == bool(rest), "--seq needs --rest"
    if a.tiles == "none":
        tiles = [None]
    else:
        W, H = ds.ida_aug_conf["W"], ds.ida_aug_conf["H"]
        tiles = geom.tiles_for(W, H, a.scale)
        if not a.sham:
            ds.ida_aug_conf["H"] = 1080                   # windows are DAIR-shaped
        V.Image = types.SimpleNamespace(**{k: getattr(Image, k) for k in
                                           ("new", "LANCZOS", "BICUBIC", "FLIP_LEFT_RIGHT")}, open=open_zoomed)
    print("scale", a.scale, "tiles", tiles)
    loader = torch.utils.data.DataLoader(Tiled(ds, frames, tiles, a.scale), batch_size=1, num_workers=4,
                                         collate_fn=partial(V.collate_fn, is_return_depth=False))
    model = torch.load(a.checkpoint, map_location="cuda", weights_only=False).cuda().eval()
    if not isinstance(model, MMDataParallel):
        model = MMDataParallel(model, device_ids=[0])

    outs, group = [], []
    with torch.no_grad():
        for k, data in enumerate(loader):
            group.append(model(return_loss=False, rescale=True, **data)[0])
            if len(group) < len(tiles):
                continue
            i = frames[k // len(tiles)]
            r = copy.deepcopy(group[0])
            if tiles[0] is not None:
                info = ds.infos[i]
                cam = ds.choose_cams()[0]
                K = np.asarray(info["cam_infos"][cam]["calibrated_sensor"]["camera_intrinsic"], float)
                l2c = np.asarray(ds.load_lidar2camera_mat(info["lidar_infos"]["LIDAR_TOP"]["filename"], ds.data_root))
                B, S, L, M = [], [], [], []
                for t, g in enumerate(group):
                    b, s, l = g["boxes_3d"].tensor.cpu().numpy(), g["scores_3d"].cpu().numpy(), g["labels_3d"].cpu().numpy()
                    if not len(b):
                        continue
                    c = np.c_[b[:, :2], b[:, 2] + b[:, 5] / 2, np.ones(len(b))] @ l2c.T
                    uv = (c[:, :3] @ geom.zoom_K(K, a.scale, 0, 0).T); uv = uv[:, :2] / np.maximum(uv[:, 2:], 1e-3)
                    mg = geom.margin(uv, tiles[t], W * a.scale, H * a.scale)
                    m = (mg > 0) & (c[:, 2] > 0.5)
                    B.append(b[m]); S.append(s[m]); L.append(l[m]); M.append(np.c_[mg[m], np.full(m.sum(), t)])
                B = np.concatenate(B) if B else np.zeros((0, 9), np.float32)
                S = np.concatenate(S) if S else np.zeros(0, np.float32)
                L = np.concatenate(L) if L else np.zeros(0, np.int64)
                M = np.concatenate(M) if M else np.zeros((0, 2))
                keep = np.array([], int)
                for grp, rad in ((L < 5, a.nms), (L >= 5, a.nms / 2)):     # vehicles, then the rest
                    q = np.where(grp)[0]
                    keep = np.r_[keep, q[geom.cross_tile_nms(B[q, :2], M[q, 0], M[q, 1], rad)]]
                r["boxes_3d"].tensor = torch.from_numpy(B[keep]); r["scores_3d"] = torch.from_numpy(S[keep])
                r["labels_3d"] = torch.from_numpy(L[keep])
            outs.append(r); group = []
            if len(outs) % 100 == 1:
                print(f"  {len(outs)}/{len(frames)}", flush=True)
    if rest:
        for i, o in zip(frames, outs):
            assert o["metas"]["token"] == rest[i]["metas"]["token"], "frame order"
        outs = rest[:frames[0]] + outs + rest[frames[-1] + 1:]
    mmcv.dump(outs, a.out)
    print(f"wrote {a.out}: {len(outs)} frames, {sum(len(o['scores_3d']) for o in outs)/len(outs):.1f} boxes/frame")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

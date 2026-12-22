"""Score a prediction pickle on the development frames, whole and per sequence.

Frames 540-2159 only: the config's test split holds nothing else. Prints one JSON line
and appends it to --ledger. Car IoU metrics come from bootstrap_iou.py, which reproduces the
project's KITTI evaluator exactly and takes seconds; --official runs that evaluator itself,
into its own folder, and is needed for Pedestrian and Cyclist. CD-AP is cd_ap.nusc_ap.

The evaluator drops every box scoring <= 0.45. That cut means different things for
different score scales, so the *_nocut entries repeat the IoU metrics without it.

*_ground is an EXTRA, not the project's metric: the same AP with height measured vertically
(see to_ground). The official 3D@0.5 stays the headline.

KITTI "Car" here also contains trucks and buses, in labels and predictions alike, while
centre-distance AP counts only cars. `caronly` and `caronly_nocut` repeat the IoU metrics
with both removed. cover2m is nearest-box coverage (one box may cover two cars); draw
conclusions from rec_1fp, one-to-one recall within 2 m at one false positive per frame.

  python3 score.py <config> <pkl> --name RUN --work DIR --ledger FILE [--start 540] [--classes 3]
"""
import argparse
import contextlib
import hashlib
import io
import json
import os
import pathlib
import re
import shutil
import sys
import time
from multiprocessing import get_context

os.environ.setdefault("NUMBA_NUM_THREADS", "2")   # five evaluations share six cores
os.environ["KITTI_CAR_LOOSE"] = "1"          # adds the IoU 0.25 Car row
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
import mmcv
import numpy as np
import bootstrap_iou as BI
import dev
import evaluators.result2kitti as r2k
from cd_ap import THRESHOLDS, as_np, nusc_ap

# dataset index = frame - 540
SUBSETS = {"all": (0, 1620), "s03": (564 - 540, 1597 - 540), "s04": (1597 - 540, 2160 - 540)}


def parse(text, cls="Car"):
    """Moderate BEV and 3D AP at each IoU, from the evaluator's text report."""
    out = {}
    for block in re.split(rf"(?={cls} AP@)", text)[1:]:
        iou = block.split("AP@")[1].split(",")[1].strip()
        for key, tag in (("bev", "BEV"), ("3d", "3D")):
            m = re.search(rf"^{key}\s+AP:([\d.]+), ([\d.]+)", block, re.M)
            out[f"{tag}@{float(iou):g}"] = round(float(m.group(2)), 2)
    return out


IOU = None                                   # set in main; forked workers inherit it


def call(job):
    return IOU(*job)


def to_ground(b, P):
    """KITTI camera boxes in the LiDAR's level frame, in the same row layout.

    The evaluator measures height along the camera's own vertical axis, but this camera looks
    down by about 29 degrees, so an error in distance leaks into its height and the reverse.
    """
    p = (b[:, :3] - P[:3, 3]) @ P[:3, :3]
    return np.column_stack([p[:, 0], -p[:, 2], p[:, 1], b[:, 3:6], b[:, 6] - 0.5 * np.pi])


def fast_job(job):
    """AP for every frame subset from one (labels, cut, IoU, frame) preparation."""
    outs, calib, folder, drop, cut, iou, subsets, ground = FAST[job]
    BI.MIN_IOU = iou
    gts = [BI.read_labels(folder / f"{540 + i:06d}.txt") for i in range(1620)]
    dts = []
    for (b, s, l), (K, P) in zip(outs, calib):
        k = ~np.isin(l, drop); dts.append(BI.to_kitti(b[k], s[k], l[k], K, P, cut))
    if ground:
        gts = [(to_ground(b, P), i) for (b, i), (_, P) in zip(gts, calib)]
        dts = [(to_ground(b, P), s, i) for (b, s, i), (_, P) in zip(dts, calib)]
    pre, nv = BI.prepare(gts, dts), np.array([(~g).sum() for _, g in gts])
    res = {}
    for t, (lo, hi) in subsets.items():
        w = np.zeros(1620, int); w[lo:hi] = 1
        res[t] = {f"{m}{'_ground' * ground}@{iou:g}": round(BI.ap(pre[m], nv, w), 2) for m in BI.METRICS}
    return res


FAST = []


def read_calib(ds):
    """The evaluator's own (shipped) calibration of each development frame."""
    root, calib = pathlib.Path(ds.data_root), []
    for f in range(540, 2160):
        K = json.loads((root / f"calib/camera_intrinsic/{f:06d}.json").read_text())["cam_K"]
        p = json.loads((root / f"calib/virtuallidar_to_camera/{f:06d}.json").read_text())
        calib.append((np.reshape(K, (3, 3)), np.hstack([p["rotation"], p["translation"]])))
    return calib


def fast_iou(ds, outs, full, only):
    FAST.clear()
    calib = read_calib(ds)
    det = [(as_np(o["boxes_3d"].tensor), as_np(o["scores_3d"]), as_np(o["labels_3d"])) for o in outs]
    for iou in (0.5, 0.25):
        for cut, end in ((0.45, ""), (-1.0, "_nocut")):
            FAST.append((det, calib, pathlib.Path(full), (), cut, iou,
                         {(("nocut" if end else "all") if t == "all" else t + end): r for t, r in SUBSETS.items()}, False))
            FAST.append((det, calib, pathlib.Path(only), (1, 3), cut, iou,
                         {("caronly" if t == "all" else f"caronly_{t}") + end: r for t, r in SUBSETS.items()}, False))
    FAST.append((det, calib, pathlib.Path(full), (), 0.45, 0.5, SUBSETS, True))
    FAST.append((det, calib, pathlib.Path(only), (1, 3), 0.45, 0.5, {"caronly": SUBSETS["all"]}, True))
    out = {}
    with get_context("fork").Pool(5) as pool:
        for part in pool.map(fast_job, range(len(FAST)), chunksize=1):
            for t, x in part.items():
                out.setdefault(t, {}).update(x)
    return out


def matches(ss, fr, xy, gts, thr=2.0):
    """One-to-one greedy matching by descending score, as in nusc_ap. Returns the score order,
    whether each box matched, and which cars were found."""
    taken, order = {f: np.zeros(len(g), bool) for f, g in gts.items()}, np.argsort(-ss, kind="stable")
    tp = np.zeros(len(ss), bool)
    for k, i in enumerate(order):
        g = gts[fr[i]]
        if len(g):
            d = np.hypot(*(g - xy[i]).T); d[taken[fr[i]]] = np.inf
            if d.min() < thr:
                taken[fr[i]][int(d.argmin())] = tp[k] = True
    return order, tp, taken


def recall_at_fp(ss, order, tp, ng, budget):
    """Share of cars found before the false positives exceed budget. Equal scores stand or
    fall together, since no threshold can separate them."""
    s, end = ss[order], len(ss)
    over = np.where(np.cumsum(~tp) > budget)[0]
    if len(over):
        end = int(np.searchsorted(-s, -s[over[0]], side="left"))
    return round(100 * tp[:end].sum() / max(ng, 1), 1)


def car_only_labels(ds, src, dst):
    """KITTI labels with trucks and buses removed. dair2kitti.py merged both into Car."""
    os.makedirs(dst, exist_ok=True)
    kept = gone = 0
    for t in dev.tokens(ds.infos):
        sid = t.rsplit("/", 1)[-1].split(".")[0]
        assert 540 <= int(sid) < 2160
        raw = json.load(open(os.path.join(ds.data_root, "label/camera", sid + ".json")))
        lines = open(os.path.join(src, sid + ".txt")).read().splitlines()
        assert len(raw) == len(lines), sid
        out = []
        for o, ln in zip(raw, lines):
            f = ln.split()
            assert abs(float(f[8]) - o["3d_dimensions"]["h"]) < 2e-3 and abs(float(f[10]) - o["3d_dimensions"]["l"]) < 2e-3, sid
            heavy = o["type"] in ("Truck", "Bus")
            gone += heavy; kept += f[0] == "Car" and not heavy
            if not heavy:
                out.append(ln)
        open(os.path.join(dst, sid + ".txt"), "w").write("".join(x + "\n" for x in out))
    print(f"car-only ground truth: {kept} cars kept, {gone} trucks and buses removed")


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("config"); ap.add_argument("pkl")
    ap.add_argument("--name", required=True)
    ap.add_argument("--work", required=True)
    ap.add_argument("--ledger", required=True)
    ap.add_argument("--start", type=int, default=0, help="540 for a pickle covering all 2160 frames")
    ap.add_argument("--official", action="store_true", help="run the original evaluator")
    ap.add_argument("--check", default="", help="ledger holding an official row of this name: compare and stop")
    ap.add_argument("--classes", type=int, default=1, help="3 also scores Pedestrian and Cyclist")
    a = ap.parse_args()
    t0 = time.time()

    cfg, ds = dev.dev_dataset(a.config, a.work)
    outs = mmcv.load(a.pkl)[a.start:a.start + 1620]
    assert len(outs) == len(ds) == 1620, (len(outs), len(ds))
    # a pickle paired with the wrong frames would still score, just meaninglessly
    assert all(o["metas"]["token"] == inf["sample_token"] for o, inf in zip(outs, ds.infos)), "frame order"
    ds.evaluator.current_classes = ["Car", "Pedestrian", "Cyclist"][:a.classes]
    car, pcr = list(ds.classes).index("car"), cfg.point_cloud_range

    def rng(b):
        return (b[:, 0] >= pcr[0]) & (b[:, 0] <= pcr[3]) & (b[:, 1] >= pcr[1]) & (b[:, 1] <= pcr[4])

    G, B, S = [], [], []
    for r, info in zip(outs, ds.infos):
        g, gl = map(as_np, ds.get_gt(info, ds.choose_cams()))
        g = g.reshape(-1, 9)[gl == car] if g.size else np.zeros((0, 9))
        b, s, l = as_np(r["boxes_3d"].tensor), as_np(r["scores_3d"]), as_np(r["labels_3d"])
        b, s = b[l == car].reshape(-1, 9), s[l == car]
        G.append(g[rng(g)]); m = rng(b); B.append(b[m]); S.append(s[m])

    global IOU

    full, only = ds.evaluator.gt_label_path, os.path.join(a.work, "label_caronly")
    if not os.path.exists(only + ".done"):
        car_only_labels(ds, full, only); open(only + ".done", "w").close()
    HEAVY = [list(ds.classes).index(c) for c in ("truck", "bus")]

    def iou_ap(lo, hi, cut, tag):
        d = os.path.join(a.work, a.name, tag)
        shutil.rmtree(d, ignore_errors=True); os.makedirs(d)     # stale frames would be scored
        r2k._SCORE_THR, ds.evaluator.output_dir = cut, d
        part = outs[lo:hi]
        det = [[as_np(o["boxes_3d"].tensor), as_np(o["scores_3d"]), as_np(o["labels_3d"])] for o in part]
        ds.evaluator.gt_label_path = only if "caronly" in tag else full
        if "caronly" in tag:
            det = [[x[~np.isin(l, HEAVY)] for x in (b, s, l)] for b, s, l in det]
        with contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()):
            _, text = ds.evaluator.evaluate(det, [o["metas"] for o in part], out_dir=d)
        open(os.path.join(a.work, a.name, tag + ".txt"), "w").write(text)
        shutil.rmtree(d)
        res = parse(text)
        for c in ds.evaluator.current_classes[1:]:
            res[c[:3] + "3D@0.25"] = parse(text, c)["3D@0.25"]
        return res

    IOU = iou_ap
    jobs = [(0, 1620, 0.45, "all"), (0, 1620, -1.0, "nocut"), (*SUBSETS["s03"], 0.45, "s03"),
            (*SUBSETS["s04"], 0.45, "s04"), (*SUBSETS["s03"], -1.0, "s03_nocut"), (*SUBSETS["s04"], -1.0, "s04_nocut"),
            (0, 1620, 0.45, "caronly"), (0, 1620, -1.0, "caronly_nocut")]
    if a.official or a.classes > 1:
        with get_context("fork").Pool(5) as pool:
            iou = dict(zip([j[3] for j in jobs], pool.map(call, jobs, chunksize=1)))
    else:
        iou = fast_iou(ds, outs, full, only)

    row = {"name": a.name, "time": time.strftime("%Y-%m-%d %H:%M:%S"), "pkl": a.pkl,
           "sha": hashlib.sha256(open(a.pkl, "rb").read()).hexdigest()[:12]}
    for tag, (lo, hi) in SUBSETS.items():
        gts = {i - lo: G[i][:, :2] for i in range(lo, hi)}
        ss, xy = np.concatenate(S[lo:hi]), np.concatenate(B[lo:hi])[:, :2]
        fr = np.repeat(np.arange(hi - lo), [len(s) for s in S[lo:hi]])
        per = [100 * nusc_ap(ss, fr, xy, gts, t) for t in THRESHOLDS]
        ng = sum(map(len, gts.values()))
        order, tp, found = matches(ss, fr, xy, gts)
        far = np.concatenate([np.hypot(*gts[i].T) for i in gts]); got = np.concatenate([found[i] for i in gts])
        bands = {f"{p}-{q}m": [round(100 * float(got[(far >= p) & (far < q)].mean()), 1), int(((far >= p) & (far < q)).sum())]
                 for p, q in ((0, 30), (30, 50), (50, 150)) if ((far >= p) & (far < q)).any()}
        # diagnostics, never a source of constants: signed error of the nearest box within 2 m
        rad, lat, yaw, hit = [], [], [], 0
        for i in range(lo, hi):
            for g in G[i]:
                if not len(B[i]):
                    continue
                e = B[i][:, :2] - g[:2]; k = int(np.argmin(np.hypot(*e.T)))
                if np.hypot(*e[k]) < 2:
                    hit += 1; u = g[:2] / np.linalg.norm(g[:2])
                    rad.append(e[k] @ u); lat.append(e[k] @ [-u[1], u[0]])
                    yaw.append(abs((B[i][k, 6] - g[6] + np.pi / 2) % np.pi - np.pi / 2))
        row[tag] = {**iou[tag], "CD": round(float(np.mean(per)), 2),
                    "CD_per": [round(p, 2) for p in per], "gt": ng, "pred": len(ss),
                    "cover2m": round(100 * hit / ng, 1),
                    "rec_1fp": recall_at_fp(ss, order, tp, ng, hi - lo),
                    "rec_all": round(100 * tp.sum() / ng, 1), "rec_by_range": bands,
                    "radial_med_mad": [round(float(np.median(rad)), 2), round(float(np.median(np.abs(rad - np.median(rad)))), 2)],
                    "lateral_med_mad": [round(float(np.median(lat)), 2), round(float(np.median(np.abs(lat - np.median(lat)))), 2)],
                    "yaw_med_deg": round(float(np.rad2deg(np.median(yaw))), 1)}
    row.update({t: x for t, x in iou.items() if t not in SUBSETS})
    row["sec"] = round(time.time() - t0)
    if a.check:
        ref = [r for r in map(json.loads, open(a.check)) if r["name"] == a.name and "caronly" in r][-1]
        gap = {f"{t}.{k}": round(row[t][k] - v, 2) for t in ref if isinstance(ref[t], dict) for k, v in ref[t].items()
               if k in row.get(t, {}) and k.split("@")[0] in ("3D", "BEV", "CD")}
        print(f"FASTCHECK {a.name}: {len(gap)} values, largest gap {max(map(abs, gap.values())):.2f}, {row['sec']}s")
        return 0
    line = json.dumps(row)
    print("SCORE " + line)
    with open(a.ledger, "a") as f:
        f.write(line + "\n")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

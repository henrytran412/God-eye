"""Does the LiDAR's brightness alone break the two ready-trained detectors? DAIR-V2X-I TRAINING sweeps, source labels, no target.

The brightness is multiplied by a factor before anything else sees it. Rule, factors and expectation: results_jetson/brightness/DAIR_TEST.md

  on the Jetson, in the container, from the V2XFusion folder:
  python3 bright_dair.py frames DAIR OUT [val]                            600 sweeps, evenly spaced, with their labels
  python3 bright_dair.py pillars DAIR OUT weights.pth                     PointPillars, all factors
  python3 bright_dair.py v2x OUT config.yaml weights.pth FACTOR           the unchanged detector, one factor
  anywhere, from code/edge:
  python jetson_patches/lidar_det/bright_dair.py score OUT                the table
"""
import json
import sys
from pathlib import Path

import numpy as np

FACTORS, SWEEPS = (.4, 1., 4., 8.5, 17.), 600
VEHICLES = ("Car", "Van", "Truck", "Bus")                 # both detectors learned them as one class or as neighbours, so here they count as one
RADIUS, BLOCK, DRAWS, SEED = 70, 10, 2000, 11             # metres (PointPillars sees no further); neighbouring sweeps per block


def chosen(names, n=SWEEPS):
    return [names[i] for i in np.linspace(0, len(names)-1, n).astype(int)]


def frames(dair, out, split="train"):
    import mmcv
    out.mkdir(parents=True, exist_ok=True)
    name = lambda info: Path(info["lidar_infos"]["LIDAR_TOP"]["filename"]).stem
    allowed = set(json.loads((dair/"split_data.json").read_text())[split])
    infos = {name(i): i for i in mmcv.load(str(dair/f"dair_12hz_infos_{split}.pkl"))}
    assert set(infos) <= allowed, f"only sweeps of the {split} split"
    use = chosen(sorted(infos))
    mmcv.dump([infos[f] for f in use], str(out/"infos.pkl"))
    mast = {Path(r["pointcloud_path"]).stem: r["intersection_loc"] for r in json.loads((dair/"data_info.json").read_text())}
    labels = {}
    for f in use:
        rows = [o for o in json.loads((dair/"label"/"virtuallidar"/f"{f}.json").read_text()) if o["type"] in VEHICLES and float(o["3d_dimensions"]["l"]) > 0]
        labels[f] = [[float(o["3d_location"][k]) for k in "xyz"]+[float(o["3d_dimensions"][k]) for k in "lwh"]+[float(o["rotation"])] for o in rows]
    (out/"labels.json").write_text(json.dumps(dict(labels=labels, mast={f: mast[f] for f in use})))
    print(len(use), "sweeps,", sum(map(len, labels.values())), "vehicles")


def save(path, rows):
    """rows: per sweep (frame, boxes x y bottom w l h yaw, scores). Stored as one table: frame, box, score."""
    np.savez_compressed(path, frame=np.concatenate([[f]*len(s) for f, _, s in rows]), box=np.concatenate([np.asarray(b)[:, :7] for _, b, _ in rows]).astype(np.float32),
                        score=np.concatenate([s for _, _, s in rows]).astype(np.float32))
    print(path, sum(len(s) for _, _, s in rows), "boxes", flush=True)


def pillars(dair, out, weights, factors=FACTORS, change=None, name="pillars"):
    import detect
    from pointpillars import PointPillars
    net, use = PointPillars(weights), list(json.loads((out/"labels.json").read_text())["labels"])
    rows = {k: [] for k in factors}
    for f in use:
        raw = detect.pypcd.PointCloud.from_path(f"{dair}/velodyne/{f}.pcd").pc_data
        P = np.stack([raw["x"], raw["y"], raw["z"], raw["intensity"]], 1).astype(np.float32)
        P = P[detect.in_image(P, *detect.calib(dair, f))]
        if change:
            P = change(P, f)
        for k in factors:
            Q = P.copy()
            Q[:, 3] = np.minimum(Q[:, 3]*k, 255)/255      # as detect.cloud
            b, s, c = net(Q)
            rows[k].append((f, b[c == 2], s[c == 2]))
    for k in factors:
        save(out/f"{name}_{k:g}.npz", rows[k])


def v2x(out, config, weights, factor, change=None, name=None):
    from functools import partial

    import mmcv
    import torch
    from eval_repair import patch_points
    from mmcv.parallel import MMDataParallel
    from mmdet3d.apis import single_gpu_test
    from mmdet3d.datasets import build_dataloader, build_dataset
    from mmdet3d.datasets.v2x_dataset import collate_fn
    from mmdet3d.utils import recursive_eval
    from torchpack.utils.config import configs
    configs.load(config, recursive=True)
    cfg = mmcv.Config(recursive_eval(configs), filename=config)
    cfg.data.test.dataset.ann_file = str(out/"infos.pkl")
    data = build_dataset(cfg.data.test)
    use = list(json.loads((out/"labels.json").read_text())["labels"])
    assert len(data) == len(use)
    patch_points(data, scale=factor)
    if change:
        change(data)                                      # reason_dair.py: fewer points, smaller picture
    loader = build_dataloader(data, samples_per_gpu=1, workers_per_gpu=2, dist=False, shuffle=False)
    loader.collate_fn = partial(collate_fn, is_return_depth=False)
    model = MMDataParallel(torch.load(weights, map_location="cuda", weights_only=False).cuda().eval(), device_ids=[0])
    if not hasattr(model, "CLASSES"):
        model.CLASSES = data.classes
    rows = []
    for f, r in zip(use, single_gpu_test(model, loader)):
        assert Path(r["metas"]["token"]).stem == f, "other order"
        k = r["labels_3d"].numpy() < 5                    # car, truck, construction vehicle, bus, trailer
        rows.append((f, r["boxes_3d"].tensor.numpy()[k], r["scores_3d"].numpy()[k]))
    save(out/f"v2x_{name or format(factor, 'g')}.npz", rows)


def measured(labels, file):
    """The common evaluator's matches: per box its sweep, and per measure hit or false."""
    from evaluate import matching
    z = np.load(file)
    dets = {f: [] for f in labels}
    for f, (x, y, low, w, l, h, yaw), s in zip(z["frame"], z["box"].tolist(), z["score"].tolist()):
        dets[str(f)].append((s, "car", x, y, low+h/2, l, w, h, yaw))
    rows = [dict(seq=f, frame=f, t=0., objs=[[f"{f}-{i}", "car", *b] for i, b in enumerate(L)], dets=dets[f]) for f, L in labels.items()]
    return matching.build(rows, leave_one=False, radius=RADIUS), float(np.mean(z["score"] > .45)*len(z["score"])/len(labels))


def values(t, w):
    """Strict 3D, centre distance and vehicles found (one false alarm per sweep) if sweep i was drawn w[i] times."""
    from evaluate import matching
    from tables.scores import common_ap
    name, c, total = [m[0] for m in matching.MEASURES], w[t.frame], int((w*t.count).sum())
    ap = lambda m: common_ap(t.owner[name.index(m)] >= 0, t.owner[name.index(m)] == matching.FP, c, total, m[:2] == "cd")
    hit, false = t.owner[name.index("cd2")] >= 0, t.owner[name.index("cd2")] == matching.FP
    end = np.searchsorted(np.cumsum(c*false), w.sum(), side="right")
    return np.array([ap("3d@0.5"), np.mean([ap(f"cd{d}") for d in matching.DISTANCES]), 100*(c*hit)[:end].sum()/total])


def score(out):
    d = json.loads((out/"labels.json").read_text())
    labels, n = d["labels"], len(d["labels"])
    rng, blocks = np.random.default_rng(SEED), int(np.ceil(n/BLOCK))
    W = [np.bincount(rng.integers(0, blocks, blocks), minlength=blocks).repeat(BLOCK)[:n] for _ in range(DRAWS)]
    mast = np.array(list(d["mast"].values()))
    print(f"{n} sweeps, {sum(map(len, labels.values()))} vehicles, up to {RADIUS} m. Change against factor 1, 95% from {DRAWS} draws of blocks of {BLOCK} neighbouring sweeps.")
    print("| | Factor | Strict 3D | Change | Centre distance | Change | Found | Change | Sure boxes a sweep | Centre distance changes per mast |\n|---|---:|---:|---|---:|---|---:|---|---:|---|")
    for net in ("v2x", "pillars"):
        runs = {k: measured(labels, out/f"{net}_{k:g}.npz") for k in FACTORS}
        draws = {k: np.array([values(t, w) for w in W]) for k, (t, _) in runs.items()}
        point = {k: values(t, np.ones(n, int)) for k, (t, _) in runs.items()}
        order = {k: np.array([x[0] for x in t.keys]) for k, (t, _) in runs.items()}
        for k, (t, sure) in runs.items():
            lo, hi = np.percentile(draws[k]-draws[1.], [2.5, 97.5], axis=0)
            cells = [f"{point[k][i]:.1f} | "+("" if k == 1 else f"{point[k][i]-point[1.][i]:+.1f} ({lo[i]:+.1f} to {hi[i]:+.1f})") for i in range(3)]
            place = np.array([d["mast"][f] for f in order[k]])
            per = [values(t, (place == m).astype(int))[1]-values(runs[1.][0], (place == m).astype(int))[1] for m in sorted(set(mast)) if (mast == m).sum() >= 30]
            print(f"| {net} | {k:g} | "+" | ".join(cells)+f" | {sure:.2f} | "+("" if k == 1 else " ".join(f"{x:+.0f}" for x in per))+" |", flush=True)


def self_test():
    """Perfect boxes score 100, a moved half scores less, and the blocks cover every sweep."""
    import tempfile
    rng = np.random.default_rng(0)
    with tempfile.TemporaryDirectory() as tmp:
        out = Path(tmp)
        labels = {f"{i:06d}": [[10+5*j, rng.uniform(-20, 20), -1, 4.3, 1.9, 1.5, rng.uniform(-3, 3)] for j in range(5)] for i in range(40)}
        (out/"labels.json").write_text(json.dumps(dict(labels=labels, mast={f: "a" for f in labels})))
        good = [(f, np.array([[x, y, z-h/2, w, l, h, yaw] for x, y, z, l, w, h, yaw in L]), np.linspace(.9, .5, 5)) for f, L in labels.items()]
        save(out/"good.npz", good)
        save(out/"bad.npz", [(f, b+[[3*(j % 2), 0, 0, 0, 0, 0, 0] for j in range(5)], s) for f, b, s in good])
        one = np.ones(40, int)
        a, b = (values(measured(labels, out/f"{n}.npz")[0], one) for n in ("good", "bad"))
        assert np.allclose(a, 100) and b[0] < 70 and b[1] < 80, (a, b)
        assert np.allclose(values(measured(labels, out/"good.npz")[0], one*2), 100)
    assert len(set(chosen(list(range(5042))))) == SWEEPS
    print("bright_dair.py ok")


if __name__ == "__main__":
    what, a = (sys.argv[1], sys.argv[2:]) if len(sys.argv) > 1 else ("", [])
    if what in ("", "score"):
        sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
    if what == "frames":
        frames(Path(a[0]), Path(a[1]), *a[2:])
    elif what == "pillars":
        pillars(a[0], Path(a[1]), a[2])
    elif what == "v2x":
        v2x(Path(a[0]), a[1], a[2], float(a[3]))
    elif what == "score":
        score(Path(a[0]))
    else:
        self_test()

"""CPD, label generation only (no training), on a standing roadside sensor. An adapter around the authors' own code.

Wu et al., "Commonsense Prototype for Outdoor Unsupervised 3D Object Detection", CVPR 2024, https://github.com/hailanyi/CPD, commit 5bbf0d0.
That repository has no licence file, so nothing of it is copied here. Clone it yourself and pass its folder. What the adapter changes: README.md.

  python cpd_labels.py prepare RAW/TUMTraf north_to_south.json WORK both       both LiDARs, or south
  python cpd_labels.py moving  WORK NEW_WORK                                   the same sweeps without the still background
  python cpd_labels.py run     CPD_REPOSITORY WORK s03 [small=0.5 ...]         once per recording: s02 s03 s04; published settings unless given
  python cpd_labels.py collect WORK CHECKED_DATA NAME                          one prediction file for the evaluators (needs torch)
  python cpd_labels.py scene   CPD_REPOSITORY WORK                             made-up road with known cars, prints what comes out
"""
import json
import pickle
import sys
import types
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
FIRST = {"s02": 540, "s03": 564, "s04": 1597}             # first frame used; s02 has 258 earlier sweeps, which stay closed
SKIP = {"s02": 258, "s03": 0, "s04": 0}
SEQ = {"s02": "segment-00000002", "s03": "segment-00000003", "s04": "segment-00000004", "scene": "segment-00000009"}     # CPD reads digits 8 to 16
Z_SHIFT, PICTURE = 5.23, (1920, 1200)


def road(points):
    """Transform that puts the road at z = 0 under the sensor at x = y = 0. Plane through the lowest points, without labels."""
    r = np.hypot(points[:, 0], points[:, 1])
    p = points[(r > 10) & (r < 60)]
    cell = np.floor(p[:, :2]).astype(int)
    order = np.lexsort((p[:, 2], cell[:, 1], cell[:, 0]))
    cell, p = cell[order], p[order]
    low = p[np.r_[True, np.any(np.diff(cell, axis=0), axis=1)]]
    rng, best = np.random.default_rng(0), None
    for _ in range(500):
        a, b, c = low[rng.choice(len(low), 3, replace=False)]
        n = np.cross(b-a, c-a)
        if abs(n[2]) < .98*np.linalg.norm(n) or np.linalg.norm(n) < 20:
            continue
        near = np.abs((low-a)@n/np.linalg.norm(n)) < .1
        if best is None or near.sum() > best.sum():
            best = near
    x = np.linalg.lstsq(np.c_[low[best][:, :2], np.ones(best.sum())], low[best][:, 2], rcond=None)[0]
    up = np.array([-x[0], -x[1], 1])/np.linalg.norm([x[0], x[1], 1])
    side = np.cross(up, [1, 0, 0])
    side /= np.linalg.norm(side)
    T = np.eye(4)
    T[:3, :3] = [np.cross(side, up), side, up]
    T[:3, 3] = -T[:3, :3]@[0, 0, x[2]]
    return T, best.mean()


def move(T, p):
    return p@T[:3, :3].T+T[:3, 3]


def write(work, seq, sweeps, T):
    folder = Path(work)/SEQ[seq]
    folder.mkdir(parents=True)                            # a new folder each time: CPD reuses whatever lies there
    for i, p in enumerate(sweeps):
        np.save(folder/f"{i:04d}.npy", move(T, p).astype(np.float32))
    (folder/f"{SEQ[seq]}.pkl").write_bytes(pickle.dumps([dict(pose=np.eye(4)) for _ in range(i+1)]))      # the sensor stands still
    np.save(folder/"to_road.npy", T)


def prepare(raw, transforms, work, which):
    sys.path.insert(0, str(HERE.parent))
    from align_lidars import NORTH, SOUTH, cloud
    north = np.array(json.loads(Path(transforms).read_text())["s03"])
    stamp = lambda p: int(p.name[:10])+int(p.name[11:20])*1e-9
    for q in FIRST:
        base = Path(raw)/f"a9_dataset_r02_{q}"/f"a9_dataset_r02_{q}"/"point_clouds"
        south, other = sorted((base/SOUTH).glob("*.pcd"))[SKIP[q]:], sorted((base/NORTH).glob("*.pcd"))[SKIP[q]:]
        t = np.array([stamp(p) for p in other])

        def sweep(f):
            p = cloud(f)
            if which == "both":
                p = np.r_[p, move(north, cloud(other[np.abs(t-stamp(f)).argmin()]))]
            return p+[0, 0, Z_SHIFT]
        T, share = road(np.concatenate([sweep(f) for f in south[::max(1, len(south)//20)]]))
        write(work, q, map(sweep, south), T)
        print(f"{q}: {len(south)} sweeps, road {T[2, 3]:.2f} m below the zero of our frame, tilt {np.degrees(np.arccos(T[2, 2])):.2f} degrees, {share:.0%} of the lowest points on it", flush=True)


def moving(work, new):
    """The same sweeps without the still background: cells that are still by day AND at night, so a waiting car stays."""
    work, T = Path(work), {q: np.load(Path(work)/SEQ[q]/"to_road.npy") for q in FIRST}
    files = {q: sorted((work/SEQ[q]).glob("[0-9]*.npy")) for q in FIRST}
    day = {q: T["s03"]@np.linalg.inv(T[q]) for q in FIRST}                    # one frame for all recordings
    cells = still(move(day["s03"], np.load(f)) for f in files["s03"][::5]) & still(move(day["s04"], np.load(f)) for f in files["s04"][::5])
    for q in FIRST:
        gone = []

        def rest(f):
            p = np.load(f)
            k = on_still(cells, move(day[q], p))
            gone.append(k.mean())
            return p[~k]
        folder = Path(new)/SEQ[q]
        write(new, q, map(rest, files[q]), np.eye(4))
        np.save(folder/"to_road.npy", T[q])
        print(f"{q}: {len(gone)} sweeps, {np.mean(gone):.0%} of the points were still background ({len(cells)} cells)", flush=True)


def cpd(repo):
    """The authors' modules and published settings, unchanged. Their package start is skipped: it calls git and loads the detector."""
    package = types.ModuleType("cpd")
    package.__path__ = [str(Path(repo)/"cpd")]
    sys.modules["cpd"] = package
    import yaml
    from cpd.unsupervised_core import compute_outline_box
    from cpd.unsupervised_core.precompute_ppscore import save_pp_score
    from easydict import EasyDict
    import socket

    def closed(*a, **k):
        raise OSError("this code gets no network")
    socket.socket = closed
    return save_pp_score, compute_outline_box, EasyDict(yaml.safe_load((Path(repo)/"tools/cfgs/dataset_configs/waymo_unsupervised/waymo_unsupervised_cproto.yaml").read_text()))


def thin(p, size=.1):
    """The points voxel_sampling of the authors returns, in the same order, in 0.1 s instead of 5 s. `scene` tests that."""
    cell = ((p[:, :3]-p[:, :3].min(0)).astype(float)//size).astype(np.int64)
    key = (cell[:, 0]*(cell[:, 1].max()+1)+cell[:, 1])*(cell[:, 2].max()+1)+cell[:, 2]
    _, first, which = np.unique(key, return_index=True, return_inverse=True)
    last = np.zeros(len(first), int)
    last[which] = np.arange(len(p))                       # a later point of the same cell replaces an earlier one
    return p[last[np.argsort(first)]]


def still(sweeps, size=.3, often=.5):
    """Cells above the road that hold points in at least half of the sweeps of a sensor that does not move."""
    seen, n = {}, 0
    for p in sweeps:
        for c in np.unique(np.floor(p[p[:, 2] > .3]/size).astype(int), axis=0).tolist():
            seen[tuple(c)] = seen.get(tuple(c), 0)+1
        n += 1
    return {c for c, k in seen.items() if k >= often*n}


def on_still(cells, p, size=.3):
    """The road itself is kept: CPD needs it to find the height of an object."""
    return np.array([tuple(c) in cells for c in np.floor(p/size).astype(int).tolist()], bool) & (p[:, 2] > .3)


def run(repo, work, seq, small=.8, vehicle=1., points=10, radius=.5, noise=.2):
    """The defaults are the published settings. Others are set from outside, in the settings or in the module's names."""
    score, boxes, settings = cpd(repo)
    from cpd.unsupervised_core import c_proto_refine, mfcf, outline_utils
    from sklearn.cluster import DBSCAN
    mfcf.voxel_sampling = thin
    own = settings.GeneratorConfig
    own.cls_H.Dis_Small, own.cls_H.Vehicle, own.cluster_dis = [0, small], [vehicle, 3], radius
    outline_utils.DBSCAN = lambda eps, min_samples: DBSCAN(eps, min_samples=int(points))
    c_proto_refine.smooth_points = lambda p: outline_utils.smooth_points(p, noise)
    pp = settings.PPScoreConfig
    score(SEQ[seq], work, max_win=pp.max_win_size, win_inte=pp.win_interval, max_neighbor_dist=pp.max_neighbor_dist)
    boxes(SEQ[seq], work, settings)


def result(work, seq):
    """Per sweep: class, score and box (x y z l w h yaw, centre) of the refined labels, in our frame."""
    folder = Path(work)/SEQ[seq]
    back = np.linalg.inv(np.load(folder/"to_road.npy"))
    turn = np.arctan2(back[1, 0], back[0, 0])
    for r in pickle.loads((folder/f"{SEQ[seq]}_outline_C_PROTO.pkl").read_bytes()):
        b = np.array(r["outline_box"], float).reshape(-1, 7)
        b[:, :3], b[:, 6] = move(back, b[:, :3]), b[:, 6]+turn
        yield np.array(r["outline_cls"]), np.array(r["outline_score"], float), b


def in_picture(b, R, t, K):
    """The rule that decides which labels count (evaluate_checked/make_objects.py)."""
    x, y, z, l, w, h, yaw = b
    c, s = np.cos(yaw), np.sin(yaw)
    p = np.array([(x+c*e*l/2-s*f*w/2, y+s*e*l/2+c*f*w/2, z+g*h/2) for e in (1, -1) for f in (1, -1) for g in (1, -1)])@R.T+t
    p = p[p[:, 2] > .1]@K.T
    u, v = p[:, 0]/p[:, 2], p[:, 1]/p[:, 2]
    return len(p) > 0 and min(PICTURE[0], u.max()) > max(0, u.min()) and min(PICTURE[1], v.max()) > max(0, v.min())


def collect(work, checked, name):
    import torch

    class LiDARInstance3DBoxes:
        pass
    LiDARInstance3DBoxes.__module__ = "mmdet3d.core.bbox.structures.lidar_box3d"
    LiDARInstance3DBoxes.__qualname__ = "LiDARInstance3DBoxes"
    for m in ("mmdet3d", "mmdet3d.core", "mmdet3d.core.bbox", "mmdet3d.core.bbox.structures", LiDARInstance3DBoxes.__module__):
        sys.modules[m] = types.ModuleType(m)
    sys.modules[LiDARInstance3DBoxes.__module__].LiDARInstance3DBoxes = LiDARInstance3DBoxes
    rows, all_boxes = [], 0
    for q in FIRST:
        for r, (kind, score, b) in zip(json.loads((Path(checked)/f"obj_{q}.json").read_text()), result(work, q), strict=True):
            R, t, K = (np.array(r[k]) for k in ("R", "tr", "K"))             # only the calibration is used
            car = kind == "Vehicle"
            keep = [i for i in np.flatnonzero(car) if in_picture(b[i], R, t, K)]
            all_boxes += car.sum()
            b = b[keep]
            box = LiDARInstance3DBoxes()
            box.tensor = torch.tensor(np.c_[b[:, :2], b[:, 2]-b[:, 5]/2, b[:, 4], b[:, 3], b[:, 5], b[:, 6], np.zeros((len(b), 2))], dtype=torch.float32)
            rows.append(dict(boxes_3d=box, scores_3d=torch.tensor(score[keep], dtype=torch.float32), labels_3d=torch.zeros(len(b), dtype=torch.int64), metas=dict(token=f"{r['frame']:06d}.bin")))
    path = Path(checked)/"pkl"/f"{name}.pkl"
    with path.open("xb") as f:
        pickle.dump(rows, f)
    print(f"{path.name}: {len(rows)} sweeps, {sum(len(r['scores_3d']) for r in rows)} cars in the picture of {all_boxes} around the mast")


def made_up(n=40, masts=((0, 0, 7.5), (1.4, -13.9, 7.85)), noise=.02):
    """Two LiDARs on masts with the beams and the number of returns of ours, a flat road, two standing and two driving cars."""
    rng = np.random.default_rng(0)
    up, turn = np.meshgrid(np.radians(np.linspace(-22.5, 0, 64)), np.arange(2048)*2*np.pi/2048)
    ray = np.stack([np.cos(up)*np.cos(turn), np.cos(up)*np.sin(turn), np.sin(up)], -1).reshape(-1, 3)
    start = np.array([[28, 4, 0, 0, 0], [33, -9, 1.2, 0, 0], [22, -3, 0, 8, 0], [45, 8, np.pi, 10, 0]], float)     # x, y, heading, speed
    sweeps, truth = [], []
    for i in range(n):
        boxes = np.array([(x+np.cos(a)*v*i/10, y+np.sin(a)*v*i/10, .75, 4.4, 1.85, 1.5, a) for x, y, a, v, _ in start])
        points = []
        for mast in np.array(masts, float):
            with np.errstate(divide="ignore", invalid="ignore"):
                ground = far = np.where(ray[:, 2] < 0, -mast[2]/ray[:, 2], np.inf)
                for x, y, z, l, w, h, a in boxes:
                    c, s = np.cos(a), np.sin(a)
                    M = np.array([[c, s, 0], [-s, c, 0], [0, 0, 1]])
                    o, d = M@(mast-[x, y, z]), ray@M.T
                    lo, hi = (-np.array([l, w, h])/2-o)/d, (np.array([l, w, h])/2-o)/d
                    near, out = np.minimum(lo, hi).max(1), np.maximum(lo, hi).min(1)
                    far = np.where((near < out) & (near > 0), np.minimum(far, near), far)
            k = (far < ground) | (far < 90) & (rng.random(len(far)) < 18000/(far < 90).sum())      # a dark road sends little back: 18,000 points
            points.append(mast+ray[k]*(far[k]+rng.normal(0, noise, k.sum()))[:, None])
        sweeps.append(np.concatenate(points))
        truth.append(boxes)
    return sweeps, truth


def scene(repo, work):
    sweeps, truth = made_up()
    cpd(repo)
    from cpd.unsupervised_core.outline_utils import voxel_sampling
    some = np.concatenate(sweeps[:3]).astype(np.float32)
    assert np.array_equal(thin(some), voxel_sampling(some))
    tilt = np.radians(1)                                  # the road is neither level nor at zero, so the change of frame is tested too
    M = np.array([[np.cos(tilt), 0, np.sin(tilt)], [0, 1, 0], [-np.sin(tilt), 0, np.cos(tilt)]])
    sweeps = [s@M.T-[0, 0, 2.3] for s in sweeps]
    T, _ = road(np.concatenate(sweeps[::10]))
    write(work, "scene", sweeps, T)
    run(repo, work, "scene")
    ours = list(result(work, "scene"))
    for c, text in enumerate(("standing, 28 m", "standing, 34 m, turned", "driving 8 m/s", "driving 10 m/s, oncoming")):
        rows = []
        for (kind, score, b), t in zip(ours, truth):
            true = t[c].copy()
            true[:3] = M@true[:3]-[0, 0, 2.3]
            b, score = b[kind == "Vehicle"], score[kind == "Vehicle"]
            if len(b) and np.hypot(*(b[:, :2]-true[:2]).T).min() < 2:
                j = np.hypot(*(b[:, :2]-true[:2]).T).argmin()
                rows.append([np.hypot(*(b[j, :2]-true[:2])), b[j, 2]-true[2], *(b[j, 3:6]-true[3:6]), np.degrees(abs((b[j, 6]-true[6]+np.pi/2) % np.pi-np.pi/2)), score[j]])
        m = np.median(rows, 0) if rows else [np.nan]*7
        print(f"{text}: found in {len(rows)} of {len(truth)} sweeps; median error: place {m[0]:.2f} m, height {m[1]:+.2f} m, length {m[2]:+.2f}, width {m[3]:+.2f}, tallness {m[4]:+.2f} m, heading {m[5]:.1f} degrees; score {m[6]:.2f}")
    print("vehicles per sweep:", np.mean([(k == "Vehicle").sum() for k, _, _ in ours]).round(2), "of 4")


if __name__ == "__main__":
    extra = {k: float(v) for k, v in (x.split("=") for x in sys.argv[2:] if "=" in x)}      # other settings for run, e.g. small=0.5
    dict(prepare=prepare, moving=moving, run=run, collect=collect, scene=scene)[sys.argv[1]](*(x for x in sys.argv[2:] if "=" not in x), **extra)

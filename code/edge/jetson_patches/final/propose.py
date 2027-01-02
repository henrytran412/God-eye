"""Stage 1: one 3D car box per 2D box. Defaults reproduce teacher v5 exactly.

Every departure from v5 is an option, so each can be tested alone. Reads images' cached 2D
boxes, point clouds and calibration; never a label. Writes, per frame, an (n, 19) array:
box (9), 2D confidence, kind (0 LiDAR fit, 1 ground-plane, 3 LiDAR cluster without a confident
2D box), points used, projected IoU, 2D box (4), class index (0 car, 1 truck, 3 bus),
height of the highest returns above the road (nan without a LiDAR fit).

  python3 propose.py <config> --yolo yolo.json --size size.json --out props.pkl [options]
"""
import argparse
import hashlib
import json
import os
import pickle
import sys
import time

for v in ("OMP_NUM_THREADS", "OPENBLAS_NUM_THREADS", "MKL_NUM_THREADS"):
    os.environ.setdefault(v, "1")                  # one thread per worker process
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
from multiprocessing import get_context

import numpy as np
from sklearn.cluster import DBSCAN

import dev
import frames
import fusefit
import geom
import label_free_teacher as T

SEQS = {}                        # recordings of this run, filled in main
SCHEMA = 4                       # assemble.py refuses anything else
V5_YOLO = "9a899afbd59787a0800df04a87710c3a2889b0e2b6b119168e726862929fd082"
ds = a = yolo = bg = edges = links = heavy = tall = roads = heads = None
W = H = 0


def load(i):
    info = ds.infos[i]
    lid = info["lidar_infos"]["LIDAR_TOP"]["filename"]
    P = ds.load_pcd(os.path.join(ds.data_root, lid))[0][:, :3].astype(np.float64)
    lidars = os.environ.get("LIDARS", "south")          # experiment T1: south, north or both
    if lidars != "south":
        assert lidars in ("north", "both"), lidars
        frame = int(info["sample_token"].rsplit("/", 1)[-1].split(".")[0])
        N = np.load(os.path.join(os.environ["NORTH"], f"{frame:06d}.npy"))[:, :3].astype(np.float64)
        P = N if lidars == "north" else np.concatenate([P, N])
    K = np.asarray(info["cam_infos"][ds.choose_cams()[0]]["calibrated_sensor"]["camera_intrinsic"], float)
    l2c = np.asarray(ds.load_lidar2camera_mat(lid, ds.data_root), float).reshape(-1, 4, 4)[0]
    return P, K, l2c


def proj_iou(b, q, K, l2c):
    """Image IoU between the projected 3D box and the 2D box it came from."""
    p = T.project_boxes(b[:1], b[1:2], b[2], b[6:7], b[3], b[4], b[5], K, l2c, W, H)[0][0]
    i = max(min(p[2], q[2]) - max(p[0], q[0]), 0) * max(min(p[3], q[3]) - max(p[1], q[1]), 0)
    return i / max((p[2] - p[0]) * (p[3] - p[1]) + (q[2] - q[0]) * (q[3] - q[1]) - i, 1e-6)


def fit(F, gmap, gfb, low=0.25, few=5):
    """T.fit_box with its ground cut and point minimum exposed; the defaults are v5's."""
    if low == 0.25 and few == 5:
        return T.fit_box(F, gmap, gfb, 0.0, return_cluster=True)
    g = T.ground_at(gmap, np.median(F[:, :2], axis=0), gfb)
    F = F[(F[:, 2] > g + low) & (F[:, 2] < g + 3.0)]
    if len(F) < few:
        return None
    lab = DBSCAN(eps=0.9, min_samples=few - 1).fit_predict(F[:, :3])
    if not (lab >= 0).any():
        return None
    C = F[lab == np.bincount(lab[lab >= 0]).argmax()]
    if len(C) < few:
        return None
    centre, phi, L, Wd = T.min_area_rect(C[:, :2])
    a1 = np.array([np.cos(phi), np.sin(phi)]); b1 = np.array([-a1[1], a1[0]])
    l = np.clip(L if L >= T.L_RANGE[0] else T.CAR_L, *T.L_RANGE)
    w = np.clip(Wd if Wd >= 1.5 else T.CAR_W, *T.W_RANGE)
    centre = centre + np.sign(centre @ a1 or 1.0) * (l - L) / 2 * a1 + np.sign(centre @ b1 or 1.0) * (w - Wd) / 2 * b1
    h = np.clip(max(np.percentile(C[:, 2], 97) - g, T.CAR_H), *T.H_RANGE)
    return np.array([*centre, g, w, l, h, phi, 0, 0], np.float32), C


def refine_faces(bx, box2d, C, K, l2c):
    """v5's search, scored also on whether the sensor-facing sides meet the points."""
    x1, y1, x2, y2 = box2d
    bw, bh, tgt = max(x2 - x1, 1.0), max(y2 - y1, 1.0), np.array(box2d)
    w, l, h, z, pts = bx[3], bx[4], bx[5], bx[2], C[:, :2]

    def score(X, Y, Yaw):
        img, ok = T.project_boxes(X, Y, z, Yaw, w, l, h, K, l2c, W, H)
        e = np.abs(img - tgt)
        e2d = (e[:, 0] + e[:, 2]) / bw + (e[:, 1] + e[:, 3]) / bh
        c, s = np.cos(Yaw), np.sin(Yaw)
        dx, dy = pts[None, :, 0] - X[:, None], pts[None, :, 1] - Y[:, None]
        out = np.mean((np.abs(dx * c[:, None] + dy * s[:, None]) > l / 2 + 0.2)
                      | (np.abs(-dx * s[:, None] + dy * c[:, None]) > w / 2 + 0.2), axis=1)
        return np.where(ok, e2d + out + geom.face_cost(X, Y, Yaw, w, l, pts, a.faces == "one"), np.inf)

    best = (np.inf, bx[0], bx[1], bx[6])
    for span, step, yaws in ((3.0, 0.25, bx[6] + np.deg2rad(np.arange(0, 180, 7.5))), (0.3, 0.05, None)):
        g = np.arange(-span, span + 1e-6, step)
        ys = yaws if yaws is not None else best[3] + np.deg2rad(np.arange(-6, 6.1, 2))
        X, Y, Yaw = (v.ravel() for v in np.meshgrid(best[1] + g, best[2] + g, ys, indexing="ij"))
        sc = score(X, Y, Yaw); k = int(np.argmin(sc))
        if sc[k] < best[0]:
            best = (sc[k], X[k], Y[k], Yaw[k])
    out = bx.copy(); out[0], out[1], out[6] = best[1:]
    return out


def background(P, i):
    """True where a point sits in a voxel that is occupied most of the time."""
    v = bg[seq_of(i)]
    return np.isin(T_key(P, v["size"]), v["keys"])


def road_map(P):
    """Road height per 2 m cell: the median return of the lowest layer, not its lower edge.

    v5 took the 5th percentile over 4 m cells, which sits below the surface by the range
    noise plus any slope across the cell. A ray at a mast's grazing angle turns 0.1 m of
    that into several tenths of a metre of range.
    """
    ij = np.floor(P[:, :2] / 2.0).astype(np.int64)
    key = ij[:, 0] * 100003 + ij[:, 1]
    o = np.argsort(key); key, z, ij = key[o], P[o, 2], ij[o]
    _, st = np.unique(key, return_index=True)
    out = {}
    for s, e in zip(st, np.r_[st[1:], len(key)]):
        if e - s >= 8:
            low = np.percentile(z[s:e], 5)
            out[(ij[s, 0], ij[s, 1])] = np.median(z[s:e][z[s:e] < low + 0.25])
    return out


class Near(dict):
    """Road cells that answer for the nearest known cell within 15 m, so ground_at's 3 x 3
    neighbourhood is never empty. The old fallback, the sweep's 5th height percentile, was
    about 1.4 m too low far from the junction."""
    def __init__(self, m):
        super().__init__(m); self.k = np.array(list(m)); self.z = np.array(list(m.values()))

    def __contains__(self, c):
        return super().__contains__(c) or self.find(c) is not None

    def __getitem__(self, c):
        return super().__getitem__(c) if super().__contains__(c) else self.find(c)

    def find(self, c):
        d = np.abs(self.k - c).max(1); j = int(d.argmin())
        return float(self.z[j]) if d[j] <= 15 else None


def T_key(P, size):
    q = np.floor(P / size).astype(np.int64) + 4096
    return (q[:, 0] << 26) | (q[:, 1] << 13) | q[:, 2]


def seq_of(i):
    """The recording of frame i of this run."""
    return next(s for s, (lo, hi) in SEQS.items() if lo <= i < hi)


def one_box(P, sel, box, still, extra, b2, ref, conf, label, gmap, gfb, K, l2c, prior=None):
    """The 3D box for one 2D box under the current size prior, as an output row."""
    res = None
    if bg:                                       # moving points first; a stopped car falls through
        mv = sel & ~still
        if mv.sum() + len(extra) >= 5:           # pooled sweeps hold only the tracked car, so they join either way
            res = T.fit_box(np.r_[P[mv], extra], gmap, gfb, 0.0, return_cluster=True)
    if res is None and sel.sum() + len(extra) >= 5:
        res = T.fit_box(np.r_[P[sel], extra], gmap, gfb, 0.0, return_cluster=True)
    for gate in a.retry:                         # rejected fits only, one relaxed gate at a time
        if res is None:
            s, low, few = {"inset": (box, 0.25, 5), "ground": (sel, 0.10, 5), "four": (sel, 0.25, 4),
                           "all": (box, 0.10, 4)}[gate]
            res = fit(P[s], gmap, gfb, low, few) if s.sum() >= few else None
    if res is None and a.thin:
        res = thin_fit(P[box], gmap, gfb)
    if res is None:
        b = T.mono_box(ref, K, l2c, gmap, gfb, W, H)
        if b is None:
            return None
        kind, n, top = 1, 0, np.nan
    else:
        b, C = res
        if a.fuse:                                # near sides give distance, the image the rest
            b = b.copy(); b[:7] = fusefit.fit(C, ref, b[2], (T.CAR_W, T.CAR_L, T.CAR_H), K, l2c, (W, H), prior)
        else:
            b = refine_faces(b, ref, C, K, l2c) if a.faces else T.refine_with_2d(b, ref, C, K, l2c, W, H)
        kind, n, top = 0, len(C), np.percentile(C[:, 2], 97) - b[2]
        if len(extra):                           # support counts this sweep's own returns
            n = len(set(map(tuple, C)) & set(map(tuple, P[sel])))
    return np.r_[b[:9], conf, kind, n, proj_iou(b, ref, K, l2c), b2, label, top]


def set_prior(p):
    """Point label_free_teacher's module-level priors at one vehicle type (one per process)."""
    T.CAR_L, T.CAR_W, T.CAR_H, T.L_RANGE, T.W_RANGE, T.H_RANGE = p


def seeds(i, P, uv, still, gmap, gfb, rows, K, l2c):
    """Moving clusters that no fitted box explains (A3). Kept with a weak 2D box's confidence
    when one overlaps, otherwise at a confidence below every image-backed box."""
    m = ~still & (uv[:, 0] >= 0) & (uv[:, 0] < W) & (uv[:, 1] >= 0) & (uv[:, 1] < H)
    for r in rows:
        c, s = np.cos(r[6]), np.sin(r[6]); d = P[:, :2] - r[:2]
        m &= (np.abs(d @ [c, s]) > r[4] / 2 + 0.5) | (np.abs(d @ [-s, c]) > r[3] / 2 + 0.5)
    Q = P[m]
    if len(Q) < 10:
        return []
    g = np.array([T.ground_at(gmap, q, gfb) for q in Q[:, :2]])
    Q = Q[(Q[:, 2] > g + 0.25) & (Q[:, 2] < g + 3.0)]
    if len(Q) < 10:
        return []
    out, lab = [], DBSCAN(eps=0.9, min_samples=4).fit_predict(Q)
    for k in range(lab.max() + 1):
        C = Q[lab == k]
        if len(C) < 10:
            continue
        L, Wd = T.min_area_rect(C[:, :2])[2:]
        if not (2.0 <= L <= T.L_RANGE[1] + 0.5 and Wd <= T.W_RANGE[1] + 0.5):   # a person or bicycle, or a wall
            continue
        b = T.fit_box(C, gmap, gfb, 0.0)
        if b is None:
            continue
        ious = [(proj_iou(b, q[:4], K, l2c), q) for q in yolo.get(str(i), []) if int(q[5]) in a.coco and q[4] < a.min_conf]
        iou, q = max(ious, key=lambda t: t[0], default=(0, None))
        weak = iou > 0.3
        out.append(np.r_[b, q[4] if weak else 0.05, 3, len(C), iou if weak else 0, q[:4] if weak else np.zeros(4), 0,
                         np.percentile(C[:, 2], 97) - b[2]])
    return out


def pooled(i, b2):
    """The same tracked car's points in the two previous sweeps, moved to its place now (A9)."""
    out = []
    for q, j, shift, box in links.get(i, []):
        if np.allclose(q, b2, atol=0.01):
            Pj = load(j)[0]
            c, s = np.cos(box[6]), np.sin(box[6]); d = Pj[:, :2] - box[:2]
            m = (np.abs(d @ [c, s]) < box[4] / 2 + 0.5) & (np.abs(d @ [-s, c]) < box[3] / 2 + 0.5)
            out.append(Pj[m] + [*shift, 0])
    return np.concatenate(out) if out else np.zeros((0, 3))


def frame(i):
    P, K, l2c = load(i)
    Pc = (l2c @ np.c_[P, np.ones(len(P))].T).T[:, :3]
    front = Pc[:, 2] > 0.5
    uv = np.full((len(P), 2), -1e9)
    uv[front] = (K @ Pc[front].T).T[:, :2] / Pc[front, 2:3]
    gmap, gfb = (road_map(P) if a.road else T.ground_map(P)), float(np.percentile(P[:, 2], 5))
    if roads is not None:                        # pooled over the recording instead
        gmap = roads[seq_of(i)]
    still = background(P, i) if bg else None
    rows = []
    for x1, y1, x2, y2, conf, cls in yolo.get(str(i), []):
        kinds = heavy[int(cls)] if heavy and int(cls) in heavy else heavy["car"] if heavy else [(0, None)]
        if not (int(cls) in a.coco or (heavy and int(cls) in heavy)) or conf < a.min_conf:
            continue
        b2 = (x1, y1, x2, y2)
        ref = b2
        if edges is not None:                    # where a cuboid around this car would project
            w2, h2 = x2 - x1, y2 - y1
            ray = l2c[:3, :3].T @ np.linalg.solve(K, [(x1 + x2) / 2, y2, 1.0])
            down = np.degrees(np.arcsin(-ray[2] / np.linalg.norm(ray)))     # the offset depends on the view
            e = next((e for lo, hi, e in edges if lo <= down < hi), edges[0][2])
            ref = (x1 + e[0] * w2, y1 + e[1] * h2, x2 + e[2] * w2, y2 + e[3] * h2)
            ref = tuple(np.clip(ref, 0, [W - 1, H - 1, W - 1, H - 1]))
        mx, my = a.shrink * (x2 - x1), a.shrink * (y2 - y1)
        sel = (uv[:, 0] >= x1 + mx) & (uv[:, 0] <= x2 - mx) & (uv[:, 1] >= y1 + my) & (uv[:, 1] <= y2 - my)
        box = (uv[:, 0] >= x1) & (uv[:, 0] <= x2) & (uv[:, 1] >= y1) & (uv[:, 1] <= y2)
        if tall is not None:                     # this vehicle's own height, from its whole track
            h = next((h for q, h in tall.get(i, []) if np.allclose(q, b2, atol=0.01)), own_h)
            T.CAR_H, T.H_RANGE = h, ((h, h) if h != own_h else own_range)
        extra = pooled(i, b2) if links is not None else np.zeros((0, 3))
        lean = next((h for q, h in heads.get(i, []) if np.allclose(q, b2, atol=0.01)), None) if heads else None
        best = None
        for label, prior in kinds:               # one try unless --heavy: which vehicle size fits best?
            if prior is not None:
                set_prior(prior)
            r = one_box(P, sel, box, still, extra, b2, ref, conf, label, gmap, gfb, K, l2c, lean)
            if r is not None and (best is None or r[12] > best[12] + 0.02):
                best = r
        if best is not None:
            rows.append(best)
    if a.seeds:
        if heavy:
            set_prior(heavy["car"][0][1])
        rows += seeds(i, P, uv, still, gmap, gfb, rows, K, l2c)
    return np.asarray(rows, np.float32).reshape(-1, 19)


def thin_fit(F, gmap, gfb):
    """Boxes v5 drops: two or more returns above the road anchor depth; size stays at the prior."""
    if len(F) == 0:
        return None
    g = T.ground_at(gmap, np.median(F[:, :2], axis=0), gfb)
    F = F[(F[:, 2] > g + 0.25) & (F[:, 2] < g + 3.0)]
    if len(F) < 2:
        return None
    lab = DBSCAN(eps=1.5, min_samples=1).fit_predict(F[:, :2])
    C = F[lab == np.bincount(lab).argmax()]
    if len(C) < 2:
        return None
    m = C[:, :2].mean(0); u = m / max(np.linalg.norm(m), 1e-6)
    c = m + u * T.CAR_W / 2                       # returns come from the near side
    return np.array([c[0], c[1], g, T.CAR_W, T.CAR_L, T.CAR_H, np.arctan2(u[1], u[0]), 0, 0], np.float32), C


def main() -> int:
    global ds, a, yolo, bg, edges, links, heavy, tall, roads, heads, own_h, own_range, W, H
    ap = argparse.ArgumentParser()
    ap.add_argument("config")
    ap.add_argument("--yolo", required=True); ap.add_argument("--size", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--coco", default="2"); ap.add_argument("--min-conf", type=float, default=0.3)
    ap.add_argument("--calib", default="", help="corrected camera calibration, see dev.correct_calibration")
    ap.add_argument("--shrink", type=float, default=0.08)
    ap.add_argument("--clip", default="", help="JSON size ranges from source_sizes.py; default v5's")
    ap.add_argument("--faces", nargs="?", const="both", default="", choices=["", "both", "one"],
                    help="sensor-facing sides must meet the points; one: only points outside cost")
    ap.add_argument("--fuse", action="store_true", help="fusefit.fit: LiDAR sides and 2D edges by their own noise")
    ap.add_argument("--heads", default="", help="likely headings from headings.py (offline), for --fuse")
    ap.add_argument("--retry", default="", help="comma list of inset, ground, four, all")
    ap.add_argument("--thin", action="store_true", help="anchor depth on as few as two returns")
    ap.add_argument("--seeds", action="store_true", help="add moving clusters YOLO missed; needs --bg")
    ap.add_argument("--links", default="", help="previous positions from links.py: pool three sweeps")
    ap.add_argument("--heights", default="", help="per-vehicle heights from links.py (offline)")
    ap.add_argument("--heavy", default="", help="source_sizes.py types JSON: also lift YOLO trucks and buses, "
                    "choosing car, van, truck or bus size by projected IoU")
    ap.add_argument("--road", action="store_true", help="road_map instead of v5's ground map")
    ap.add_argument("--roadmap", default="", help="pooled road height from roadmap.py (offline)")
    ap.add_argument("--edges", default="", help="2D-box to cuboid offsets from source_edges.py")
    ap.add_argument("--edge-bins", action="store_true", help="offsets by how steeply the camera looks down")
    ap.add_argument("--bg", default="", help="background voxels from background.py (offline)")
    ap.add_argument("--limit", type=int, default=0); ap.add_argument("--workers", type=int, default=5)
    a = ap.parse_args()
    a.coco = {int(c) for c in a.coco.split(",")}
    a.retry = [g for g in a.retry.split(",") if g]
    cfg, ds = dev.dev_dataset(a.config); SEQS.update(frames.recordings(dev.tokens(ds.infos)))
    if a.calib:
        dev.correct_calibration(ds, a.calib)
    W, H = cfg.data.test["dataset"]["W"], cfg.data.test["dataset"]["H"]
    raw = open(a.yolo, "rb").read(); yolo = json.loads(raw)
    if "tokens" in yolo:
        assert yolo["tokens"] == dev.tokens(ds.infos), "2D boxes belong to other frames"
    else:                        # v5's cache predates tokens; a1/a2 showed it pairs correctly
        assert hashlib.sha256(raw).hexdigest() == V5_YOLO, "unidentified 2D cache"
    sz = json.load(open(a.size)); T.CAR_L, T.CAR_W, T.CAR_H = (sz[k]["median"] for k in ("length", "width", "height"))
    if a.clip:
        c = json.load(open(a.clip)); T.L_RANGE, T.W_RANGE, T.H_RANGE = c["length"], c["width"], c["height"]
    if a.road:
        T.CELL = 2.0
    if a.roadmap:
        d = pickle.load(open(a.roadmap, "rb")); one = next(iter(d["maps"].values())); T.CELL = d["cell"]
        assert all(m == one for m in d["maps"].values()), "the final version uses one shared road map"
        one = Near(one); roads = {k: one for k in SEQS}
    edges = json.load(open(a.edges)) if a.edges else None
    if edges is not None:
        edges = edges["bins"] if a.edge_bins else [[-90, 90, edges["edges"]]]
    bg = pickle.load(open(a.bg, "rb")) if a.bg else None
    if bg and set(bg) == {"any"}:                # one background for every recording
        bg = {k: bg["any"] for k in SEQS}
    assert bg or not a.seeds, "--seeds needs --bg"
    if a.links:
        d = pickle.load(open(a.links, "rb")); links = d["links"]
        assert d["tokens"] == dev.tokens(ds.infos)[:len(d["tokens"])], "links belong to other frames"
    if a.heads:
        d = pickle.load(open(a.heads, "rb")); heads = d["heads"]
        assert a.fuse and d["tokens"] == dev.tokens(ds.infos)[:len(d["tokens"])], "headings belong to other frames"
    if a.heights:
        d = pickle.load(open(a.heights, "rb")); tall, own_h, own_range = d["heights"], T.CAR_H, T.H_RANGE
        assert d["tokens"] == dev.tokens(ds.infos)[:len(d["tokens"])], "heights belong to other frames"
        assert not a.heavy, "--heights and --heavy both set the size prior"
    if a.heavy:
        t = json.load(open(a.heavy))
        size = {k: (*(t[k][x][1] for x in ("length", "width", "height")),
                    *((t[k][x][0], t[k][x][2]) for x in ("length", "width", "height"))) for k in ("Van", "Truck", "Bus")}
        own = (T.CAR_L, T.CAR_W, T.CAR_H, T.L_RANGE, T.W_RANGE, T.H_RANGE)
        light = [(0, own), (0, size["Van"])]
        heavy = {"car": light[:1], 7: light + [(1, size["Truck"]), (3, size["Bus"])], 5: [(3, size["Bus"]), (1, size["Truck"])]}
    t0, n = time.time(), a.limit or len(ds)
    with get_context("fork").Pool(a.workers) as pool:
        props = pool.map(frame, range(n), chunksize=8)
    pickle.dump(dict(schema=SCHEMA, tokens=dev.tokens(ds.infos)[:n], args=vars(a), props=props), open(a.out, "wb"))
    A = np.concatenate(props)
    print(f"wrote {a.out}: {n} frames, {len(A)} boxes, {int((A[:,10]==0).sum())} LiDAR-fitted, "
          f"{int((A[:,10]==1).sum())} ground-plane, size {T.CAR_L}/{T.CAR_W}/{T.CAR_H} "
          f"clip {T.L_RANGE}{T.W_RANGE}{T.H_RANGE}, {time.time()-t0:.0f}s")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

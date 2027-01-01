"""The live version (final.sh with MODE=live) one frame at a time: 2D boxes and points in, tracked 3D cars out. Same boxes as the four scripts
it replaces (propose, links, propose, assemble), which each go through a whole recording.

  python3 live_step.py CONFIG RUN.pkl          proof on every frame, against RUN.pkl and RUN.pkl.work/ of an old live run
  python3 live_step.py test                    each new routine against the one it replaces, on made-up data

- Both box passes happen in one step. They share the points and the 2D masks, and a fit with the same input is not repeated.
- The two trackers keep only what later frames need. Live boxes never looked at later frames, so nothing else changes.
- The grid searches and the clustering are in boxfit.c. fit_box's rectangle search is skipped: --fuse overwrites its answer.
"""
import ctypes
import json
import math
import os
import pickle
import subprocess
import sys
import tempfile
import time

import numpy as np

import fusefit
import geom
import propose as P

T, SIGMA = P.T, {0: (.6, .4), 1: (2., .6)}                  # SIGMA: assemble.py, LiDAR fit and ground-plane box
HERE = os.path.dirname(os.path.abspath(__file__))


def library():
    """boxfit.c, compiled once per source text."""
    import hashlib
    src = os.path.join(HERE, "boxfit.c"); so = os.path.join(tempfile.gettempdir(), f"boxfit_{hashlib.sha256(open(src, 'rb').read()).hexdigest()[:16]}.so")
    if not os.path.exists(so):
        new = f"{so}.{os.getpid()}"; subprocess.run(["gcc", "-O3", "-fopenmp", "-shared", "-fPIC", "-o", new, src, "-lm"], check=True); os.replace(new, so)      # two processes may start at once
    return ctypes.CDLL(so)


C = library(); ptr, num, whole = ctypes.c_void_p, ctypes.c_double, ctypes.c_int
for name, back, *args in (("fuse", None, ptr, whole, ptr, ptr, num, num, num, ptr, whole, ptr, *[num] * 6, ptr, whole, whole, ptr), ("ground", None, ptr, num, ptr, whole, ptr, num, num, ptr), ("cluster", whole, ptr, ptr, whole, ptr),
                          ("percentile", num, ptr, whole, whole, num, ptr), ("project", whole, ptr, whole, ptr, num, num, ptr, ptr), ("inside", whole, ptr, whole, *[num] * 5, ptr),
                          ("fits", None, whole, ptr, ptr, ptr, ptr, ptr, ptr, ptr, ptr, ptr, whole, ptr, whole, ptr, ptr, whole, ptr), ("middles", None, whole, ptr, ptr, whole, ptr), ("clusters", None, whole, ptr, ptr, ptr, whole, ptr, ptr),
                          ("insides", None, whole, ptr, ptr, ptr, whole, ptr, ptr), ("common", whole, ptr, whole, ptr, whole), ("follow", None, ptr, ptr, num, num, ptr, ptr), ("drivers", whole, whole, ptr, ptr, *[num] * 4, whole, ptr),
                          ("edges_of", whole, ptr, ptr, num, num, ptr, whole, ptr), ("grounds", None, whole, ptr, ptr, ptr, ptr, num, num, whole, ptr)):
    getattr(C, name).argtypes, getattr(C, name).restype = args, back
CUBE = np.array([(a, b, c) for a in (-.5, .5) for b in (-.5, .5) for c in (0., 1.)])


def full_clock():
    """Asks Linux to run this program's threads at the highest clock the power mode allows, and only while they compute (uclamp). Needs no rights and changes nothing for
    other programs. Without it the clock falls while the program waits for the GPU, and the box step takes 1.7 times as long. Later threads inherit it. Returns whether it was granted."""
    import platform
    import struct
    number = dict(aarch64=274, x86_64=314).get(platform.machine()); ask = ctypes.create_string_buffer(struct.pack("<IIQiIQQQII", 56, 0, 0x38, 0, 0, 0, 0, 0, 1024, 1024)); call = ctypes.CDLL(None, use_errno=True).syscall           # sched_setattr: keep all but the lowest clock
    return number is not None and all([call(number, int(k), ask, 0) == 0 for k in os.listdir("/proc/self/task")])


def percentile(Q, column, p):
    """np.percentile(Q[:, column], 100 * p) of a contiguous (n, 3) float64 array."""
    room = np.empty(len(Q))                                 # a name of its own: C must not outlive it
    return C.percentile(Q.ctypes.data + 8 * column, len(Q), 3, p, room.ctypes.data)


def no_skew(K):
    """label_free_teacher.project_boxes ignores a skew in K; fusefit does not."""
    return np.array([[K[0, 0], 0, K[0, 2]], [0, K[1, 1], K[1, 2]], [0, 0, 1.]])


def rows(K, l2c):
    """The projection as boxfit.c wants it: u = row 0 / depth, v = row 1 / depth, depth = row 2; then the three offsets."""
    return np.r_[(K @ l2c[:3, :3]).ravel(), K @ l2c[:3, 3]]


def fuse(Q, box2d, z, size, M, WH, prior=(), hard=False):
    """fusefit.fit."""
    q, (w, l, h) = np.array(box2d, float), (float(s) for s in size); sd = fusefit.EDGE * np.tile([max(q[2] - q[0], 1), max(q[3] - q[1], 1)], 2)
    m = np.array([percentile(Q, 0, .5), percentile(Q, 1, .5)]); best = np.array([*(m + m / max(np.linalg.norm(m), 1e-6)), 0.])
    margin, fsd = next((a, s) for n, a, s in fusefit.MARGIN if len(Q) < n); fsd = np.hypot(fsd, fusefit.AZ_STEP * np.linalg.norm(Q[:, :2].mean(0)) / 12 ** .5)
    S, pts, lean = np.ascontiguousarray(fusefit.SHAPE * [l, w, h]), np.ascontiguousarray(Q[:, :2]), np.array(prior, float)
    C.fuse(pts.ctypes.data, len(pts), q.ctypes.data, sd.ctypes.data, float(z), w, l, S.ctypes.data, len(S), M.ctypes.data, *WH, margin, fsd, fusefit.MISS_FACE, fusefit.MISS_EDGE, lean.ctypes.data, len(lean), hard, best.ctypes.data)
    return np.array([best[0], best[1], z, w, l, h, best[2]])


THREADS = int(os.environ.get("CAR_THREADS", 4))             # for the functions below, which take all cars of a frame at once
NOISE = np.array([*np.ravel(fusefit.MARGIN), *fusefit.EDGE, fusefit.AZ_STEP, fusefit.MISS_FACE, fusefit.MISS_EDGE], float)
SHAPE = np.ascontiguousarray(fusefit.SHAPE, float)


def places_of(arrays):
    """Addresses and lengths of contiguous arrays, for C. Keep the arrays alive."""
    return np.array([a.ctypes.data for a in arrays], np.uint64), np.array([len(a) for a in arrays], np.int32)


def fits(sets, boxes2d, z, size, M, WH, priors=None, hard=False, flat=None):
    """fuse() for many cars: x y z w l h yaw, and the overlap with the 2D box if flat (Live.flat) is given."""
    n = len(sets); P, m = places_of(sets); priors = priors or [()] * n; lean = np.array([r for p in priors for r in p], float).reshape(-1, 3); start = np.cumsum([0, *map(len, priors)]).astype(np.int32); out = np.zeros((n, 8))
    q, z, size, M, WH = np.ascontiguousarray(boxes2d, float).reshape(n, 4), np.array(z, float), np.array(size, float), np.ascontiguousarray(np.broadcast_to(M, (n, 12))), np.ascontiguousarray(np.broadcast_to(np.array(WH, float), (n, 2)))
    C.fits(n, P.ctypes.data, m.ctypes.data, q.ctypes.data, z.ctypes.data, size.ctypes.data, M.ctypes.data, WH.ctypes.data, lean.ctypes.data, start.ctypes.data, hard, SHAPE.ctypes.data, len(SHAPE), NOISE.ctypes.data, None if flat is None else flat.ctypes.data, THREADS, out.ctypes.data)
    return out


def clusters(sets, gmap, low):
    """cluster() for many point sets of at least 5 points."""
    if not sets:
        return []
    n = len(sets); P, m = places_of(sets); mid, count, room = np.empty((n, 2)), np.empty(n, np.int32), [np.empty((len(F), 3)) for F in sets]; C.middles(n, P.ctypes.data, m.ctypes.data, THREADS, mid.ctypes.data)
    g = np.array([ground_at(gmap, c, low) for c in mid.tolist()], float); out, _ = places_of(room); C.clusters(n, P.ctypes.data, m.ctypes.data, g.ctypes.data, THREADS, out.ctypes.data, count.ctypes.data)
    return [(F[:k], h) if k else None for F, h, k in zip(room, g.tolist(), count.tolist())]


def insides(sets, boxes):
    """Row numbers of the points of each set inside its box: x y yaw, half length, half width."""
    if not len(boxes):
        return []
    n = len(boxes); P, m = places_of(sets); boxes, count, room = np.ascontiguousarray(boxes, float), np.empty(n, np.int32), [np.empty(k, np.int32) for k in m.tolist()]; out, _ = places_of(room)
    C.insides(n, P.ctypes.data, m.ctypes.data, boxes.ctypes.data, THREADS, out.ctypes.data, count.ctypes.data); return [r[:k] for r, k in zip(room, count.tolist())]


def ground(bx, box2d, _, K, l2c, W, H, **__):
    """label_free_teacher.refine_with_2d as mono_box calls it: no points, every yaw open, 4 m either way."""
    q, S, best = np.array(box2d, float), np.ascontiguousarray(CUBE * [float(bx[4]), float(bx[3]), float(bx[5])]), np.array([bx[0], bx[1], bx[6]], float)
    M = rows(no_skew(K), l2c)
    C.ground(q.ctypes.data, float(bx[2]), S.ctypes.data, 8, M.ctypes.data, W, H, best.ctypes.data); out = bx.copy(); out[0], out[1], out[6] = best; return out


def on_road(boxes2d, K, l2c, gmap, low, WH):
    """label_free_teacher.mono_box for many 2D boxes: a box or None for each."""
    c2l, back = np.linalg.inv(l2c), np.linalg.inv(K); o, out, todo = c2l[:3, 3], [None] * len(boxes2d), []
    for i, (x1, _, x2, y2) in enumerate(boxes2d):
        d = c2l[:3, :3] @ (back @ np.array([(x1 + x2) / 2, y2, 1.])); g = low
        if d[2] >= -1e-6:                                   # the ray never comes down to the road
            continue
        for _ in range(2):
            t = (g - o[2]) / d[2]; p = o + t * d; g = ground_at(gmap, p[:2], low)
        if t > 0 and np.linalg.norm(p[:2] - o[:2]) <= 120:
            h = d[:2] / max(np.linalg.norm(d[:2]), 1e-6); c = p[:2] + h * (T.CAR_W / 2 + .3); out[i] = np.array([c[0], c[1], g, T.CAR_W, T.CAR_L, T.CAR_H, np.arctan2(h[1], h[0]), 0, 0], np.float32); todo.append(i)
    if todo:
        B = np.array([out[i] for i in todo], float); q, z, S, best, M = np.array([boxes2d[i] for i in todo], float), B[:, 2].copy(), np.ascontiguousarray(CUBE * B[0, [4, 3, 5]]), np.ascontiguousarray(B[:, [0, 1, 6]]), rows(no_skew(K), l2c)
        C.grounds(len(todo), q.ctypes.data, z.ctypes.data, S.ctypes.data, M.ctypes.data, *WH, THREADS, best.ctypes.data)
        for i, b in zip(todo, best):
            out[i][[0, 1, 6]] = b
    return out


slow_ground_at, slow_refine, HEIGHT = T.ground_at, T.refine_with_2d, {}


def ground_at(gmap, xy, fallback):
    """label_free_teacher.ground_at with its answers kept: they depend on the cell only. For one fixed road map per process."""
    cell = math.floor(xy[0] / T.CELL), math.floor(xy[1] / T.CELL)
    if cell not in HEIGHT:
        HEIGHT[cell] = slow_ground_at(gmap, xy, None)
    return fallback if HEIGHT[cell] is None else HEIGHT[cell]


T.refine_with_2d, T.ground_at = ground, ground_at           # mono_box uses both


def cluster(F, gmap, low):
    """fit_box up to the cluster: (points of the car, road height), or None. F (n, 3) contiguous."""
    g = ground_at(gmap, (percentile(F, 0, .5), percentile(F, 1, .5)), low); F = F[(F[:, 2] > g + .25) & (F[:, 2] < g + 3.)]
    if len(F) < 5:
        return None
    order, keep = np.argsort(F[:, 0]).astype(np.int32), np.zeros(len(F), bool)
    return (F[keep], g) if C.cluster(F.ctypes.data, order.ctypes.data, len(F), keep.ctypes.data) >= 5 else None


class Tracker:
    """geom.track one frame at a time. A track is a dict: post (state, covariance) now, last seen, and what its user stores."""
    def __init__(self):
        self.live, self.time = [], None

    def step(self, t, p):
        """p: proposal rows. Returns (track, row number) for every track; row number -1: not seen."""
        xy = np.array(p[:, :2], float, order="C"); u = xy / np.maximum(np.linalg.norm(xy, axis=1), 1e-6)[:, None]; n = u[:, ::-1] * [-1, 1]; s = np.array([SIGMA[int(k)] for k in p[:, 10]]).reshape(-1, 2)
        R = (s[:, 0] ** 2)[:, None, None] * u[:, :, None] * u[:, None] + (s[:, 1] ** 2)[:, None, None] * n[:, :, None] * n[:, None]         # geom.meas_cov
        self.live = [tr for tr in self.live if not t - tr["last"] > 1.0]; got, out = {}, []
        if self.live:
            dt = max(t - self.time, 1e-3); F = np.eye(4); F[0, 2] = F[1, 3] = dt; G = np.array([[dt * dt / 2, 0], [0, dt * dt / 2], [dt, 0], [0, dt]])
            X = np.array([tr["post"][0] for tr in self.live]) @ F.T; V = F @ np.array([tr["post"][1] for tr in self.live]) @ F.T + G @ G.T * 3.0 ** 2
            for a, tr in enumerate(self.live):
                tr["post"] = X[a], V[a]
            E = xy[None] - X[:, None, :2]; a, b = np.nonzero(np.hypot(E[..., 0], E[..., 1]) < 5.0); cost = np.full(E.shape[:2], 1e6)
            if len(a):
                e = E[a, b]; m = (e * np.linalg.solve(V[a, :2, :2] + R[b], e[:, :, None])[:, :, 0]).sum(1); cost[a, b] = np.where(m < 3.5 ** 2, m, 1e6)
                got = {a: b for a, b in zip(*geom.linear_sum_assignment(cost)) if cost[a, b] < 1e6}
        a, b = (np.fromiter(v, int) for v in (got.keys(), got.values())); gain = dict(zip(got, np.linalg.solve(V[a, :2, :2] + R[b], V[a, :2]))) if got else {}          # geom.track's own formula: with cars in one place the last digit decides who is who
        for a, tr in enumerate(self.live):
            b = got.get(a, -1)
            if b >= 0:
                x, V = tr["post"]; K = gain[a].T; tr["post"], tr["last"] = (x + K @ (xy[b] - x[:2]), V - K @ V[:2]), t
            out.append((tr, b))
        for b in sorted(set(range(len(p))) - set(got.values())):
            V = np.diag([0, 0, 100., 100.]); V[:2, :2] = R[b]; self.live.append(dict(post=(np.array([*xy[b], 0, 0.]), V), last=t)); out.append((self.live[-1], b))
        self.time = t
        return out


class Live:
    """One recording. calib (K, LiDAR to camera), WH picture size, road and back from roadmap.py and background.py. T's size prior must be set."""
    def __init__(self, calib, WH, road, back):
        self.K, self.l2c = calib; self.WH, self.road, self.size, self.keys = WH, road, back["size"], np.unique(back["keys"]); self.first, self.second, self.sweeps = Tracker(), Tracker(), {}
        self.M, self.flat = rows(self.K, self.l2c), rows(no_skew(self.K), self.l2c)

    def overlap(self, b, q):
        """propose.proj_iou: the projected 3D box against its 2D box."""
        X = CUBE * [b[4], b[3], b[5]]; c, s = math.cos(b[6]), math.sin(b[6]); X = np.c_[b[0] + X[:, 0] * c - X[:, 1] * s, b[1] + X[:, 0] * s + X[:, 1] * c, b[2] + X[:, 2]]
        u, v, z = self.flat[:9].reshape(3, 3) @ X.T + self.flat[9:, None]; z = np.maximum(z, 1e-3); u, v = (np.clip(a / z, 0, n - 1) for a, n in zip((u, v), self.WH)); x1, y1, x2, y2 = u.min(), v.min(), u.max(), v.max()
        i = max(min(x2, q[2]) - max(x1, q[0]), 0) * max(min(y2, q[3]) - max(y1, q[1]), 0); return i / max((x2 - x1) * (y2 - y1) + (q[2] - q[0]) * (q[3] - q[1]) - i, 1e-6)

    def still(self, Q):
        """propose.background for a few points."""
        k = P.T_key(Q, self.size); return self.keys[np.minimum(np.searchsorted(self.keys, k), len(self.keys) - 1)] == k

    def row(self, got, fits, b2, conf, seen, extra):
        """One output row of propose.py from a cluster, or from the 2D box alone. fits: what this 2D box was already fitted with."""
        key = "ground" if got is None else (got[1], got[0].tobytes())          # the same cluster can come with another road height
        if key not in fits:
            if got is None:
                b = T.mono_box(b2, self.K, self.l2c, self.road, self.low, *self.WH)
            else:
                b = np.zeros(9, np.float32); b[:7] = fuse(got[0], b2, np.float32(got[1]), (T.CAR_W, T.CAR_L, T.CAR_H), self.M, self.WH)
            fits[key] = b, None if b is None else self.overlap(b.tolist(), b2)
        b, iou = fits[key]
        if b is None:
            return None
        if got is None:
            return [*b, conf, 1, 0, iou, *b2, 0, np.nan]
        n = len(set(map(tuple, got[0].tolist())) & set(map(tuple, seen.tolist()))) if len(extra) else len(got[0])          # this sweep's own points
        return [*b, conf, 0, n, iou, *b2, 0, percentile(got[0], 2, .97) - b[2]]

    def links(self, t, p):
        """links.py --causal for this frame: {row: [(time of an earlier sweep, shift to here, box there)]}."""
        out = {}
        for tr, j in self.first.step(t, p):
            if j < 0:
                continue
            x, V = tr["post"]; v = x[2:]; hits = tr.get("hits", ()); tr["seen"] = seen = tr.get("seen", 0) + 1
            if np.hypot(*v) > 2 and geom.sure_speed(v, V):
                tr["head"] = np.arctan2(v[1], v[0])
            head = tr.get("head")
            for s, xy, q, h in hits[::-1] if seen > 2 else ():
                turn = abs((head - h + np.pi) % (2 * np.pi) - np.pi) if head is not None and h is not None else 0
                if t - s > .35 or turn > np.deg2rad(10):
                    break
                out.setdefault(j, []).append((s, x[:2] - xy, (*xy, q[3], q[4], h if h is not None else q[6])))
            tr["hits"] = (*hits[-1:], (t, x[:2], p[j], head))
        return out

    def pooled(self, links):
        """The same car's points in the two sweeps before, moved to its place now."""
        out = []
        for s, shift, (x, y, w, l, yaw) in links:
            Q = self.sweeps[s]; room = np.empty(len(Q), np.int32); out.append(Q[room[:C.inside(Q.ctypes.data, len(Q), x, y, yaw, l / 2 + .5, w / 2 + .5, room.ctypes.data)]] + [*shift, 0])
        return np.concatenate(out) if out else np.zeros((0, 3))

    def step(self, t, pts, boxes2d):
        """t seconds, pts (n, 3), boxes2d rows x1 y1 x2 y2 confidence of cars. Returns rows x y z w l h yaw 0 0 score 0.
        self.a and self.b hold the rows of the two old passes: without and with the sweeps before and the background."""
        pts = np.ascontiguousarray(pts, float); assert pts.ndim == 2 and pts.shape[1] == 3, "points must be x y z"           # boxfit.c reads them row by row
        self.sweeps = {s: v for s, v in self.sweeps.items() if t - s <= .35}; self.sweeps[t] = pts; self.room = np.empty(max(map(len, self.sweeps.values())), np.int32)
        self.low, uv = percentile(pts, 2, .05), np.empty((len(pts), 2)); n = C.project(pts.ctypes.data, len(pts), self.M.ctypes.data, *self.WH, self.room.ctypes.data, uv.ctypes.data)
        k, (u, v), cars, a, b = self.room[:n].copy(), uv[:n].T.copy(), [], [], []
        for x1, y1, x2, y2, conf in boxes2d:
            mx, my = .08 * (x2 - x1), .08 * (y2 - y1); Q = pts[k[(u >= x1 + mx) & (u <= x2 - mx) & (v >= y1 + my) & (v <= y2 - my)]]; fits, got = {}, cluster(Q, self.road, self.low) if len(Q) >= 5 else None
            r = self.row(got, fits, (x1, y1, x2, y2), conf, Q, ()); cars.append((None if r is None else len(a), Q, fits, got, (x1, y1, x2, y2), conf))
            if r is not None:
                a.append(r)
        self.a = np.array(a, np.float32).reshape(-1, 19); links = self.links(t, self.a)
        for j, Q, fits, whole_, b2, conf in cars:
            extra, moving, got = self.pooled(links.get(j, ())), Q[~self.still(Q)], None
            if len(moving) + len(extra) >= 5:               # moving points first; a stopped car falls through
                got = whole_ if not len(extra) and len(moving) == len(Q) else cluster(np.concatenate([moving, extra]), self.road, self.low)
            if got is None and len(Q) + len(extra) >= 5:
                got = whole_ if not len(extra) else cluster(np.concatenate([Q, extra]), self.road, self.low)
            b.append(self.row(got, fits, b2, conf, Q, extra))
        self.b = np.array([r for r in b if r is not None], np.float32).reshape(-1, 19)
        return self.output(t, self.b.copy())

    def output(self, t, p):
        """assemble.py --track --lag 0 --sure --georank for this frame. Every live box has the prior's size, so a track's median size is that too."""
        k = p[:, 10] == 0; p[k, 9] *= np.sqrt(p[k, 12]) * (.5 + .5 * np.minimum(p[k, 11] / 10, 1)); out = []
        for tr, j in self.second.step(t, p):
            x, V = tr["post"]; v = x[2:]
            if np.hypot(*v) > 2.0 and geom.sure_speed(v, V):
                tr["fast"] = tr.get("fast", 0) + 1
                if tr["fast"] >= 3:
                    tr["way"] = np.arctan2(v[1], v[0])
            if j < 0:
                continue
            r = p[j].astype(float); mono = r[10] == 1; w = r[9] * (.3 if mono else 1.)
            tr["sum"] = s = tr.get("sum", 0) + np.array([1, r[9] * (.6 if mono else 1.), w * np.sin(2 * r[6]), w * np.cos(2 * r[6])])
            out.append([*x[:2], *r[2:6], tr["way"] if "way" in tr else .5 * np.arctan2(s[2], s[3]), 0, 0, s[1] / s[0] * min(1., s[0] / 5), 0])
        return np.array(out, np.float32).reshape(-1, 11)


def recordings(config):
    """(name, Live, frames) per recording, with the live version's fixed inputs, and the dataset. ROAD and BACK name other maps of road and background."""
    import dev
    import frames
    I = os.path.join(HERE, "inputs"); cfg, ds = dev.dev_dataset(config); dev.correct_calibration(ds, f"{I}/calib_A.json"); d = cfg.data.test["dataset"]
    z = json.load(open(f"{I}/size_virtuallidar.json")); T.CAR_L, T.CAR_W, T.CAR_H = (z[k]["median"] for k in ("length", "width", "height"))
    m = pickle.load(open(os.environ.get("ROAD", f"{I}/road_s02.pkl"), "rb")); T.CELL = m["cell"]; road = P.Near(next(iter(m["maps"].values()))); back = pickle.load(open(os.environ.get("BACK", f"{I}/bg_s02_any.pkl"), "rb")); back = next(iter(back.values()))
    P.ds, out = ds, []
    for s, (lo, hi) in frames.recordings(dev.tokens(ds.infos)).items():
        info = ds.infos[lo]; K = np.asarray(info["cam_infos"][ds.choose_cams()[0]]["calibrated_sensor"]["camera_intrinsic"], float)
        l2c = np.asarray(ds.load_lidar2camera_mat(info["lidar_infos"]["LIDAR_TOP"]["filename"], ds.data_root), float).reshape(-1, 4, 4)[0]
        out.append((s, Live((K, l2c), (d["W"], d["H"]), road, back), range(lo, hi)))
    return out, ds, frames.times(dev.tokens(ds.infos))


def gaps(new, old, name, i, worst, bad, order=False):
    """Largest difference of two row arrays, as a set if order is set."""
    if new.shape != old.shape:
        bad.append(f"frame {i + 540}, {name}: {len(new)} boxes against {len(old)}"); return
    if order:
        new, old = (v[np.lexsort(v[:, (1, 0)].round(2).T)] for v in (new, old))
    if len(new):
        assert (np.isnan(new) == np.isnan(old)).all(); d = np.nanmax(np.abs(new.astype(float) - old), 1); worst[name] = max(worst.get(name, 0), d.max())
        bad += [f"frame {i + 540}, {name}: a box differs by {x:.4f}" for x in d[d > 1e-3]]


def main(config, run):
    import mmcv
    todo, _, times = recordings(config); A, B = (pickle.load(open(f"{run}.work/{n}.props", "rb"))["props"] for n in ("base", "boxes")); Y, old = json.load(open(f"{run}.work/yolo.json")), mmcv.load(run); worst, bad, ms, n = {}, [], [], 0
    for _, live, fr in todo:
        for i in fr:
            pts, cars, t = P.load(i)[0], [b[:5] for b in Y[str(i)] if b[5] == 2 and b[4] >= .3], time.perf_counter(); out = live.step(times[i], pts, cars); ms.append(1e3 * (time.perf_counter() - t)); k = old[i]["labels_3d"].numpy() == 0; n += len(out)
            gaps(live.a, A[i], "first pass", i, worst, bad); gaps(live.b, B[i], "second pass", i, worst, bad)
            gaps(out[:, :10], np.c_[old[i]["boxes_3d"].tensor.numpy()[k][:, :9], old[i]["scores_3d"].numpy()[k]], "final boxes", i, worst, bad, True)
    print(f"{len(A)} frames, {n} final boxes; largest difference in any column (metres, radians, score): {worst}"); print("ms a frame, first look: median %.1f, mean %.1f, 95%% %.1f" % (np.median(ms), np.mean(ms), np.percentile(ms, 95))); print(f"{len(bad)} over 0.001", *bad[:30], sep="\n  ")
    return bool(bad)


def test():
    import fusefit_fast
    from sklearn.cluster import DBSCAN
    rng, n, priors, worst = np.random.default_rng(0), 0, 0, 0.
    for pts, q, z, size, K, l2c, WH, prior, hard in fusefit_fast.cases(400):                       # 1 to 400 points, outliers, wrong 2D boxes, cars behind the camera
        Q = np.c_[pts, np.zeros(len(pts))]; n += 1
        for lean in ((), prior or ()):
            worst = max(worst, np.abs(fusefit.fit(pts, q, z, size, K, l2c, WH, lean, hard) - fuse(Q, q, z, size, rows(K, l2c), WH, lean, hard)).max()); priors += len(lean) > 0
        if n % 2 and min(q[2] - q[0], q[3] - q[1]) > 5:            # a camera along the x axis makes sideways moves free, so only rounding picks the place: turn it
            l2c = l2c @ np.array([[.96, -.28, 0, 0], [.28, .96, 0, 0], [0, 0, 1, 0], [0, 0, 0, 1]]); bx = np.array([*(pts.mean(0) + rng.normal(0, 1, 2)), z, *size[:2], size[2], rng.uniform(0, 3), 0, 0], np.float32); kw = dict(yaw_grid=np.deg2rad(np.arange(0, 180, 15)), span_m=4.)
            worst = max(worst, np.abs(slow_refine(bx, q, np.zeros((0, 3)), K, l2c, *WH, **kw) - ground(bx, q, None, K, l2c, *WH, **kw)).max())
    for k in range(300):
        F = np.concatenate([rng.normal(rng.uniform(-3, 3, 3), rng.uniform(.1, .9), (int(rng.integers(1, 60)), 3)) for _ in range(int(rng.integers(1, 6)))]); F = F[rng.permutation(len(F))]
        lab = DBSCAN(eps=.9, min_samples=4).fit_predict(F); want = lab == np.bincount(lab[lab >= 0]).argmax() if (lab >= 0).any() else np.zeros(len(F), bool); got = np.zeros(len(F), np.uint8); order = np.argsort(F[:, 0]).astype(np.int32)
        C.cluster(F.ctypes.data, order.ctypes.data, len(F), got.ctypes.data); assert (got.astype(bool) == want).all(), k
        p = rng.random(); assert abs(percentile(F, 1, p) - np.percentile(F[:, 1], 100 * p)) < 1e-12
    times, D = np.cumsum(rng.choice([.1, .2, 1.3], 120, p=[.9, .08, .02])), []; path, v = rng.uniform(10, 60, (6, 2)), rng.normal(0, 6, (6, 2))
    for t in times:                                                                            # six cars, seen four times out of five
        k = rng.random(6) < .8; p = np.zeros((k.sum(), 19)); p[:, :2] = (path + v * t + rng.normal(0, .3, (6, 2)))[k]; p[:, 10] = rng.random(k.sum()) < .3; D.append(p)
    old, new, mine = geom.track([np.c_[p[:, :2], [SIGMA[int(q)] for q in p[:, 10]]] if len(p) else np.zeros((0, 4)) for p in D], times), Tracker(), {}
    for f, (t, p) in enumerate(zip(times, D)):
        for tr, b in new.step(t, p):
            if b >= 0:
                mine.setdefault(id(tr), (tr, {}))[1][f] = (b, *tr["post"][0])
    want = sorted([tuple((int(f), int(b), *np.round(x[0], 6)) for f, b, x in zip(tr["frames"], tr["det"], tr["post"]) if b >= 0) for tr in old])
    assert want == sorted(tuple((f, int(r[0]), *np.round(r[1:], 6)) for f, r in h.items()) for _, h in mine.values()), "other tracks"
    assert worst < 1e-5, worst; test_many(rng); print(f"live_step.py ok: {n} fits ({priors} with a heading prior), largest difference {worst:.1e}; clusters and {len(want)} tracks the same")


def test_many(rng):
    """The functions that take all cars at once against the ones for a single car, and the small helpers against their NumPy originals."""
    import fusefit_fast
    T.CAR_L, T.CAR_W, T.CAR_H, T.CELL = 4.27, 1.88, 1.56, 2.; L = [c for c in fusefit_fast.cases(60) if not c[8]]; K, l2c, WH = L[0][4:7]; size, M, flat = L[0][3], rows(K, l2c), rows(no_skew(K), l2c); live = Live((K, l2c), WH, None, dict(size=.5, keys=np.arange(3)))
    Q, q, lean = [np.c_[c[0], rng.uniform(-1.5, 0, len(c[0]))] for c in L], [c[1] for c in L], [c[7] or () for c in L]; z = [c[2] for c in L]
    for got, *x in zip(fits(Q, q, z, size, M, WH, lean, flat=flat), Q, q, z, lean):
        b = fuse(*x[:3], size, M, WH, x[3]); assert np.abs(got[:7] - b).max() < 1e-9 and abs(got[7] - live.overlap(np.float32([*b, 0, 0]).tolist(), x[1])) < 1e-9
    road = {(i, j): -2. + .01 * i for i in range(-40, 40) for j in range(-40, 40)}; HEIGHT.clear(); many = [v for v in Q if len(v) > 4]
    for a, b in zip(clusters(many, road, -2.), [cluster(v, road, -2.) for v in many]):
        assert (a is None) == (b is None) and (a is None or a[1] == b[1] and np.array_equal(a[0], b[0]))
    boxes = [(*rng.uniform((-100, -100), (1900, 1100)), *rng.uniform(20, 300, 2)) for _ in range(60)]; boxes = [(x, y, x + w, y + h) for x, y, w, h in boxes]; old, new = [T.mono_box(b, K, l2c, road, -2., *WH) for b in boxes], on_road(boxes, K, l2c, road, -2., WH); assert sum(b is not None for b in old) > 20
    assert all((a is None) == (b is None) and (a is None or np.array_equal(a, b)) for a, b in zip(old, new))
    a, b = rng.integers(0, 4, (2, 200, 3)).astype(float); b[3, 0] = -0.; assert C.common(a.ctypes.data, 200, b.ctypes.data, 200) == len(set(map(tuple, a)) & set(map(tuple, b)))
    V = rng.normal(0, 1, (4, 4)); V, x, N, p = V @ V.T, rng.normal(0, 5, 4), np.array([[.3, .1], [.1, .2]]), rng.normal(0, 5, 2); d = .13; F = np.eye(4); F[0, 2] = F[1, 3] = d; G = np.array([[d * d / 2, 0], [0, d * d / 2], [d, 0], [0, d]])
    y, W = F @ x, F @ V @ F.T + G @ G.T * 9.; k = np.linalg.solve(W[:2, :2] + N, W[:2]).T; y, W = y + k @ (p - y[:2]), W - k @ W[:2]; C.follow(x.ctypes.data, V.ctypes.data, d, 3., p.ctypes.data, N.ctypes.data); assert np.abs(x - y).max() < 1e-9 and np.abs(V - W).max() < 1e-9


if __name__ == "__main__":
    raise SystemExit(test() if sys.argv[1] == "test" else main(*sys.argv[1:3]))

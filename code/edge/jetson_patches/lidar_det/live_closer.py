"""Version 10 (live.sh) one frame at a time, with four repairs that bring it closer to our offline boxes. Past frames only, no label.

1. Heading. A car's direction of travel comes from its last PATH metres, not from the tracker's speed, which mistakes noise for driving. A car
   that has not driven yet, or stands now, takes the direction in which earlier cars drove at this place, the one nearest to the detector's heading.
   That heading also leads the box fit. Places may start from earlier recordings and grows with every frame.
2. Pooled sweeps. Points of a car that does not surely drive are not shifted.
3. Position. The tracker's noise is wide, so that it does not lose cars, and that makes its place lag behind a driving car. The output has its own filter.
4. Confidence. The detector's confidence is already a mean over its track, so it is not averaged a second time.

  python3 live_closer.py CONFIG --yolo Y --dets D --pred P --source S --out OUT.pkl [--places earlier.pkl]
  python3 live_closer.py                                                                                                 self-test
Needs final/ on the path; ROAD and BACK name the maps, as for live_step.py. Writes OUT.pkl.places: what each recording started with.
"""
import argparse
import json
import math
import os
import pickle
import sys
import time
from bisect import insort

import numpy as np

if len(sys.argv) == 1:
    sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "final"))
import fusefit
import geom
import live_step as S
import refit as M

T, KV = S.T, np.array(M.KV, float)
SIDE = KV @ np.array([[0, -1, 0], [0, 0, -1], [1, 0, 0]])                   # refit.side_view's camera, without the place of the car
PATH, OLD = 3., 2.2                                         # metres of way for a direction of travel, and the seconds it may take
REACH = 3.                                                  # metres: how near an earlier driver must have passed (headings.py)
SPREAD, AGREE = np.deg2rad(5.8), np.deg2rad(15)             # spread of drivers at one place (headings.py); when two directions are the same
DRIVES = 2.                                                 # m/s, as in assemble.py
TRUST = .4                                                  # the output filter's noise for a LiDAR fit, as a share of the tracker's


def edges(x, A):
    """Left, top, right, bottom of the box x in refit.py's level camera, with the projection A."""
    b, e = np.array(x[:7], float), np.empty(4); assert S.C.edges_of(b.ctypes.data, A.ctypes.data, *M.WHV, S.SHAPE.ctypes.data, len(S.SHAPE), e.ctypes.data); return e


def turned(a, b):
    """angle between two headings, modulo 180 degrees"""
    return abs((a - b + math.pi / 2) % math.pi - math.pi / 2)


def settle(own, there, seen):
    """Heading of a car that does not drive now. own: its last direction; there: earlier drivers' directions here; seen: the detector's heading lately.
    The own one counts only if another agrees: a car that rolls to a stop leaves a short and noisy path."""
    if own is not None and (not there and seen is None or any(turned(own, h) < AGREE for h in there) or seen is not None and turned(own, seen) < AGREE):
        return own
    return (min(there, key=lambda h: turned(h, seen)) if there else seen) if seen is not None else own


class Path:
    """Direction of travel: from the newest place at least PATH metres back. now: does it drive at this moment?"""
    def __init__(self):
        self.way, self.head, self.now = [], None, False

    def step(self, t, x):
        self.way = [w for w in self.way if t - w[0] <= OLD]; self.now = False
        for _, a, b in reversed(self.way):
            if math.hypot(x[0] - a, x[1] - b) >= PATH:
                self.head, self.now = math.atan2(x[1] - b, x[0] - a), True; break
        self.way.append((t, float(x[0]), float(x[1]))); return self.head


class Places:
    """Directions in which cars drove so far, at each place."""
    def __init__(self):
        self.cells, self.cars = {}, 0

    def name(self):
        self.cars += 1; return self.cars

    def add(self, car, x, y, head):
        c = int(x // REACH), int(y // REACH); self.cells.setdefault(c, {}).setdefault(car, []).append((x, y, head)); self.table(c, (x, y, math.sin(2 * head), math.cos(2 * head), car))

    def table(self, c, row=None):
        """The rows of cell c for boxfit.c, with room to grow: (array, rows used). row: one more."""
        T_ = self.__dict__.setdefault("tables", {}); v = T_.get(c)
        if v is None:                                       # also for places that were stored before
            A = [(x, y, math.sin(2 * h), math.cos(2 * h), car) for car, w in self.cells[c].items() for x, y, h in w]; v = T_[c] = [np.array(A, float).reshape(-1, 5), len(A)]
        elif row is not None:
            if v[1] == len(v[0]):
                v[0] = np.r_[v[0], np.empty((v[1] + 16, 5))]
            v[0][v[1]] = row; v[1] += 1
        return v

    def at(self, x, y, but=None):
        """One direction per car that drove within REACH."""
        i, j = int(x // REACH), int(y // REACH); near = [self.table(c) for c in [(i + a, j + b) for a in (-1, 0, 1) for b in (-1, 0, 1)] if c in self.cells]
        if not near:
            return []
        P = np.array([v.ctypes.data for v, _ in near], np.uint64); m = np.array([n for _, n in near], np.int32); out = np.empty(max(self.cars + 1, 1)); n = S.C.drivers(len(near), P.ctypes.data, m.ctypes.data, x, y, REACH, -1 if but is None else but, len(out), out.ctypes.data)
        assert n >= 0, "more cars than names"; return out[:n].tolist()


class Output:
    """assemble.delayed with --lag 0 --sure for one frame, with the repaired heading and position. sizes: a track's median size."""
    def __init__(self, hits, sizes=False):
        self.tracker, self.hits, self.sizes, self.now = S.Tracker(), hits, sizes, []

    def step(self, t, p, best):
        """p: rows of propose.py. best(row number, place, track): heading of a car that does not drive now, or None."""
        out, self.now = [], []
        for tr, j in self.tracker.step(t, p):
            if j < 0:
                continue
            x = tr["post"][0].tolist(); path = tr.setdefault("path", Path()); way = path.step(t, x); r = p[j].tolist(); mono = r[10] == 1; w = r[9] * (.3 if mono else 1.); up, along = w * math.sin(2 * r[6]), w * math.cos(2 * r[6])
            n, conf, u, v = tr.get("sum", (0, 0., 0., 0.)); tr["sum"] = n, conf, u, v = n + 1, conf + r[9] * (.6 if mono else 1.), u + up, v + along; a, b = tr.get("late", (0., 0.)); tr["late"] = a, b = .9 * a + up, .9 * b + along; tr["lately"] = .5 * math.atan2(a, b)
            if self.sizes:
                for k, d in enumerate(tr.setdefault("dims", ([], [], []))):
                    insort(d, r[3 + k]); h = len(d) // 2; r[3 + k] = d[h] if len(d) % 2 else (d[h - 1] + d[h]) / 2
            if not path.now:
                h = best(j, x, tr); way = way if h is None else h
            out.append([*self.place(tr, t, r), *r[2:6], .5 * math.atan2(u, v) if way is None else way, 0, 0, conf / n * min(1., n / self.hits), 0]); self.now.append(tr)
        return np.array(out, np.float32).reshape(-1, 11)

    def place(self, tr, t, r):
        """The same constant-velocity filter as the tracker's, with TRUST times its noise for a LiDAR fit."""
        z = np.array(r[:2]); far, side = S.SIGMA[int(r[10])]; k = TRUST if r[10] == 0 else 1.; d = max(math.hypot(*r[:2]), 1e-6); u, v, a, b = r[0] / d, r[1] / d, (far * k) ** 2, (side * k) ** 2
        N = np.array([a * u * u + b * v * v, (a - b) * u * v, (a - b) * u * v, a * v * v + b * u * u])                   # geom.meas_cov
        if "fine" not in tr:
            V = np.diag([0, 0, 100., 100.]); V[:2, :2] = N.reshape(2, 2); tr["fine"] = [t, np.array([*r[:2], 0., 0.]), V]; return r[:2]
        t0, x, V = tr["fine"]; S.C.follow(x.ctypes.data, V.ctypes.data, max(t - t0, 1e-3), 3., z.ctypes.data, N.ctypes.data); tr["fine"][0] = t; return x[:2].tolist()


class Closer(S.Live):
    """live: the recording's Live as live_step.recordings makes it. source: the detector's DAIR table. places: may hold earlier recordings."""
    def __init__(self, live, source, places):
        vars(self).update(vars(live)); self.source, self.places = source, places; self.ours, self.seen, self.added = Output(5), Output(5, True), Output(1)

    def step(self, t, pts, boxes2d, det, F, L, calib):
        """det: boxes, scores and classes of the detector, or a function that waits for them; F (n, 10), L: V2XFusion's boxes that are no cars, and their labels; calib: detect.calib.
        Returns our own cars and the added ones, rows x y z w l h yaw 0 0 confidence."""
        cars = self.first_pass(t, pts, boxes2d); b, s, c = det() if callable(det) else det; k = (c == 2) & (b[:, 4] <= self.source["max_car_length"]); r = np.zeros((k.sum(), 19), np.float32); r[:, :7], r[:, 9] = b[k], np.interp(s[k], self.source["score_q"], self.source["conf_q"])
        D = self.seen.step(t, r, lambda j, x, tr: settle(tr["path"].head, self.places.at(*x[:2]), tr["lately"]))
        p, heads = self.second_pass(t, cars); ours = self.ours.step(t, p, lambda j, x, tr: heads[j])[:, :10]
        F, L = np.r_[ours, F], np.r_[np.zeros(len(ours), int), L]; once = D.copy(); once[:, 9] = 1           # only the fit's part is averaged; the detector's confidence comes after it
        B = self.added.step(t, self.refit(self.sweeps[t], once, F, L), lambda *_: None)
        if len(B):
            B[:, 9] *= D[np.hypot(B[:, None, 0] - D[None, :, 0], B[:, None, 1] - D[None, :, 1]).argmin(1), 9]
        for n in self.new:                                  # from the next frame on
            self.places.add(*n)
        return ours, M.finish(B, D, F, L, *calib)[:, :10]

    def split(self, sets):
        """Each point set without the points of the background."""
        if not sets:
            return []
        k = ~self.still(np.concatenate(sets)); return [Q[v] for Q, v in zip(sets, np.split(k, np.cumsum([len(Q) for Q in sets])[:-1]))]

    def refit(self, P, D, F, L):
        """refit.refit: the detector's cars D fitted to the points P, as rows of propose.py. F, L: our boxes and their labels."""
        D_, F_, n = D.astype(float), F[np.isin(L, (M.CAR, 1, 3))].astype(float), len(D); free = np.ones(len(P), bool)
        rooms = S.insides([P] * (n + len(F_)), np.array([(x[0], x[1], x[6], x[4] / 2 + g, x[3] / 2 + g) for g, B in ((M.GROW, D_), (.5, F_)) for x in B]).reshape(-1, 5))
        for k in rooms[n:]:
            free[k] = False
        whole = [P[k[free[k]] if new else k] for k, new in zip(rooms, M.new_cars(D, F, L))]; got = [None] * n
        for sets in (self.split(whole), whole):              # as in propose.one_box: a stopped car falls through
            todo = [i for i in range(n) if got[i] is None and len(sets[i]) >= 5]
            for i, g in zip(todo, S.clusters([sets[i] for i in todo], self.road, 0.)):
                got[i] = g
        todo = [i for i in range(n) if got[i] is not None]
        if not todo:
            return np.zeros((0, 19), np.float32)
        X = D_[todo]; A = np.tile(np.r_[SIDE.ravel(), 0, 0, 0], (len(todo), 1)); A[:, 9:] = np.c_[X[:, 1:3], M.FAR - X[:, 0]] @ KV.T          # the projection S.rows(KV, refit.side_view(x))
        q = np.array([edges(x, a) for x, a in zip(X, A)]); B = S.fits([got[i][0] for i in todo], q, np.float32([got[i][1] for i in todo]), (T.CAR_W, T.CAR_L, T.CAR_H), A, M.WHV, [((x[6], M.SPREAD, 1.),) for x in X], True)[:, :7]; out = []
        for i, x, a, v, b in zip(todo, X, A, q, B):
            if math.hypot(b[0] - x[0], b[1] - x[1]) < M.MAX_CAR:
                p = edges(b, a); m, iou, r = len(got[i][0]), max(min(p[2], v[2]) - max(p[0], v[0]), 0) / (max(p[2], v[2]) - min(p[0], v[0])), np.zeros(19)                 # refit.agreement
                r[:7], r[9], r[11], r[12] = b, x[9] * math.sqrt(iou) * (.5 + .5 * min(m / 10, 1)), m, iou; out.append(r)
        return np.array(out, np.float32).reshape(-1, 19)

    def first_pass(self, t, pts, boxes2d):
        """Live.step up to the links: per 2D box its points, its cluster, and its row of propose.py or None."""
        pts = np.ascontiguousarray(pts, float); assert pts.ndim == 2 and pts.shape[1] == 3, "points must be x y z"
        self.sweeps = {s: v for s, v in self.sweeps.items() if t - s <= .35}; self.sweeps[t] = pts; room = np.empty(len(pts), np.int32)
        self.low, uv = S.percentile(pts, 2, .05), np.empty((len(pts), 2)); n = S.C.project(pts.ctypes.data, len(pts), self.M.ctypes.data, *self.WH, room.ctypes.data, uv.ctypes.data)
        k, (u, v), Q = room[:n], uv[:n].T.copy(), []
        for x1, y1, x2, y2, _ in boxes2d:
            mx, my = .08 * (x2 - x1), .08 * (y2 - y1); Q.append(pts[k[(u >= x1 + mx) & (u <= x2 - mx) & (v >= y1 + my) & (v <= y2 - my)]])
        got, todo = [None] * len(Q), [i for i, q in enumerate(Q) if len(q) >= 5]
        for i, g in zip(todo, S.clusters([Q[i] for i in todo], self.road, self.low)):
            got[i] = g
        return boxes2d, Q, got, self.rows(boxes2d, Q, got)

    def second_pass(self, t, cars):
        """The rest up to the tracker, led by the heading. Returns ranked rows of propose.py and a heading or None for each."""
        boxes2d, Q, whole, rows = cars; number = iter(range(len(Q))); J = [None if r is None else next(number) for r in rows]; links, lean = self.links(t, np.array([r for r in rows if r is not None], np.float32).reshape(-1, 19))
        pool = [(i, s, shift, (x, y, yaw, l / 2 + .5, w / 2 + .5)) for i, j in enumerate(J) for s, shift, (x, y, w, l, yaw) in links.get(j, ())]; extra = [[] for _ in Q]
        for (i, s, shift, _), k in zip(pool, S.insides([self.sweeps[s] for _, s, _, _ in pool], [b for *_, b in pool])):           # the same car's points in the two sweeps before, moved to its place now
            extra[i].append(self.sweeps[s][k] + [*shift, 0])
        extra = [np.concatenate(e) if e else np.zeros((0, 3)) for e in extra]; got = [None] * len(Q)
        for sets in (self.split(Q), Q):                     # moving points first; a stopped car falls through
            todo = []
            for i, (q, e) in enumerate(zip(sets, extra)):
                if got[i] is None and len(q) + len(e) >= 5:
                    if len(e) or len(q) != len(Q[i]):
                        todo.append(i)
                    else:
                        got[i] = whole[i]
            for i, g in zip(todo, S.clusters([np.concatenate([sets[i], extra[i]]) for i in todo], self.road, self.low)):
                got[i] = g
        best, prior = zip(*[lean.get(j, (None, ())) for j in J]) if J else ((), ()); rows = self.rows(boxes2d, Q, got, extra, prior, (whole, rows)); heads = [b for b, r in zip(best, rows) if r is not None]
        p = np.array([r for r in rows if r is not None], np.float32).reshape(-1, 19); k = p[:, 10] == 0; p[k, 9] *= np.sqrt(p[k, 12]) * (.5 + .5 * np.minimum(p[k, 11] / 10, 1)); return p, heads

    def rows(self, boxes2d, seen, got, extra=None, priors=None, before=None):
        """Live.row for all cars: a row of propose.py from the cluster, led by its prior headings, or from the 2D box alone. before: clusters and rows of the first pass, used again where nothing changed."""
        n = len(got); priors = priors or [()] * n; box, todo, bare = [None] * n, [], []
        for i, g in enumerate(got):
            old, r = (before[0][i], before[1][i]) if before else (None, None)
            if before and g is None and old is None:
                box[i] = None if r is None else (r[:9], r[12])
            elif g is None:
                bare.append(i)
            elif before and not priors[i] and old is not None and g[1] == old[1] and np.array_equal(g[0], old[0]):
                box[i] = r[:9], r[12]
            else:
                todo.append(i)
        for i, b in zip(bare, S.on_road([boxes2d[i][:4] for i in bare], self.K, self.l2c, self.road, self.low, self.WH) if bare else ()):
            box[i] = None if b is None else (b, self.overlap(b.tolist(), boxes2d[i][:4]))
        if todo:
            for i, b in zip(todo, S.fits([got[i][0] for i in todo], [boxes2d[i][:4] for i in todo], np.float32([got[i][1] for i in todo]), (T.CAR_W, T.CAR_L, T.CAR_H), self.M, self.WH, [priors[i] for i in todo], flat=self.flat)):
                box[i] = np.float32([*b[:7], 0, 0]), b[7]
        out = []
        for i, (g, b) in enumerate(zip(got, box)):
            (*b2, conf), (b, iou) = boxes2d[i], b or (None, None)
            if g is None:
                out.append(None if b is None else [*b, conf, 1, 0, iou, *b2, 0, np.nan]); continue
            m = S.C.common(g[0].ctypes.data, len(g[0]), seen[i].ctypes.data, len(seen[i])) if extra and len(extra[i]) else len(g[0])            # this sweep's own points
            out.append([*b, conf, 0, m, iou, *b2, 0, S.percentile(g[0], 2, .97) - b[2]])
        return out

    def links(self, t, p):
        """Live.links with the repaired shift, and per row (best heading or None, the headings that lead its fit)."""
        out, lean, self.new, seen = {}, {}, [], [q["post"][0][:2].tolist() for q in self.seen.now]
        for tr, j in self.first.step(t, p):
            if j < 0:
                continue
            x, V = tr["post"]; hits = tr.get("hits", ()); tr["n"] = tr.get("n", 0) + 1; path = tr.setdefault("path", Path()); head = path.step(t, x); X, Y = x[:2].tolist(); car = tr.get("car") or self.places.name(); tr["car"] = car
            there, near = self.places.at(X, Y, car), min(((math.hypot(a - X, b - Y), k) for k, (a, b) in enumerate(seen)), default=(9., 0))
            best = head if path.now else settle(head, there, self.seen.now[near[1]]["lately"] if near[0] < 2 else None)
            if path.now:
                self.new.append((car, *x[:2], head))
            rest = [h for h in there if best is None or turned(h, best) > SPREAD]
            lean[j] = best, ([(best, SPREAD, .7 if rest else 1.)] if best is not None else []) + [(h, SPREAD, (.3 if best is not None else 1.) / len(rest)) for h in rest]
            drives = np.hypot(*x[2:]) > DRIVES and geom.sure_speed(x[2:], V)
            for s, xy, q, h, g in hits[::-1] if tr["n"] > 2 else ():
                if t - s > .35 or head is not None and h is not None and turned(head, h) > np.deg2rad(10):
                    break
                out.setdefault(j, []).append((s, x[:2] - xy if drives else np.zeros(2), (*xy, q[3], q[4], q[6] if g is None else g)))
            tr["hits"] = (*hits[-1:], (t, x[:2], p[j], head, best))
        return out, lean


def main():
    import copy
    import mmcv
    import torch
    import frames
    from detect import calib
    ap = argparse.ArgumentParser(); ap.add_argument("config"); ap.add_argument("--places")
    for k in ("yolo", "dets", "pred", "source", "out"):
        ap.add_argument(f"--{k}", required=True)
    a = ap.parse_args(); todo, ds, times = S.recordings(a.config); tokens = [x["sample_token"] for x in ds.infos]; base = frames.part(mmcv.load(a.pred), tokens); Y = json.load(open(a.yolo)); d = pickle.load(open(a.dets, "rb")); source = json.load(open(a.source))
    names = [f"{n:06d}" for n in frames.numbers(tokens)]; assert names == list(d["boxes"]) and Y.get("tokens", tokens) == tokens and d["args"]["lidars"] == os.environ["LIDARS"] == "both", "other frames or LiDARs"
    earlier = pickle.load(open(a.places, "rb")) if a.places else {}; places, start, out, ms = Places(), {}, [], []
    for s, live, fr in todo:
        places = earlier.get(s, places); start[s] = copy.deepcopy(places); step = Closer(live, source, places)
        for i in fr:
            r = copy.deepcopy(base[i]); B, q, L = r["boxes_3d"].tensor.numpy(), r["scores_3d"].numpy(), r["labels_3d"].numpy(); k = L != M.CAR; F, L = np.c_[B, q][k], L[k]
            pts, cars = S.P.load(i)[0], [b[:5] for b in Y[str(i)] if b[5] == 2 and b[4] >= .3]; t = time.perf_counter(); ours, new = step.step(times[i], pts, cars, d["boxes"][names[i]], F, L, calib(ds.data_root, names[i])); ms.append(1e3 * (time.perf_counter() - t))
            F = np.r_[F, ours, new].astype(np.float32); r["boxes_3d"].tensor = torch.from_numpy(F[:, :9]); r["scores_3d"] = torch.from_numpy(F[:, 9]); r["labels_3d"] = torch.from_numpy(np.r_[L, np.full(len(ours) + len(new), M.CAR)].astype(np.int64)); out.append(r)
    mmcv.dump(out, a.out); pickle.dump(start, open(a.out + ".places", "wb")); print(f"{a.out}: {len(out)} frames, {sum((r['labels_3d'] == M.CAR).sum().item() for r in out)} cars; ms a frame, without the detectors: median {np.median(ms):.0f}, 95% {np.percentile(ms, 95):.0f}")


def self_test():
    rng = np.random.default_rng(0); p = Path(); assert p.step(0., (20., 5.)) is None
    for k in range(1, 40):                                  # waits with noise, drives off at 30 degrees, stops
        d = min(max(k - 10, 0) * .8, 12.); h = p.step(k / 10, np.array([20 + d * math.cos(.5236), 5 + d * math.sin(.5236)]) + rng.normal(0, .05, 2))
        assert (h is None) == (k < 14) and (h is None or turned(h, .5236) < .12), (k, h)
    for k in range(40, 70):
        h = p.step(k / 10, (30.4, 11.)); assert turned(h, .5236) < .12
    assert not p.now
    assert settle(.1, [], None) == .1 and settle(.1, [1.5], 1.4) == 1.5 and settle(.1, [.2, 1.5], 1.4) == .1 and settle(None, [.2, 1.5], 1.4) == 1.5 and settle(None, [], 1.4) == 1.4 and settle(None, [1.], None) is None
    q = Places(); [q.add(1, 10 + k, 0, .01) for k in range(5)]; q.add(2, 11, 1, 3.1); assert len(q.at(12, 0)) == 2 and len(q.at(12, 0, 1)) == 1 and q.at(30, 0) == [] and abs(q.at(14.5, 0)[0] - .01) < 1e-6
    o, e = Output(5), []                                    # a car speeds up: the output must lag less than the tracker, and take a given heading while it stands
    for k in range(60):
        t = k / 10; x = 20 + 1.5 * max(t - 2, 0) ** 2; r = np.zeros((1, 19), np.float32); r[0, :2] = x + rng.normal(0, .05), rng.normal(0, .05); r[0, 9] = .8; b = o.step(t, r, lambda j, x, tr: 1.); e.append((abs(b[0, 0] - x), abs(o.now[0]["post"][0][0] - x)))
        assert k > 30 or abs(b[0, 6] - 1) < 1e-6
    e = np.array(e)[35:]; assert turned(b[0, 6], 0.) < .05 and abs(b[0, 9] - .8) < 1e-6 and np.median(e[:, 0]) < .6 * np.median(e[:, 1]), np.median(e, 0)
    print("live_closer.py ok: lag of the output", np.median(e[:, 0]).round(3), "m, of the tracker", np.median(e[:, 1]).round(3))


if __name__ == "__main__":
    self_test() if len(sys.argv) == 1 else main()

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
from concurrent.futures import ThreadPoolExecutor

import numpy as np

if len(sys.argv) == 1:
    sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "final"))
import fusefit
import geom
import live_step as S
import refit as M

T, KV = S.T, np.array(M.KV)
PATH, OLD = 3., 2.2                                         # metres of way for a direction of travel, and the seconds it may take
REACH = 3.                                                  # metres: how near an earlier driver must have passed (headings.py)
SPREAD, AGREE = np.deg2rad(5.8), np.deg2rad(15)             # spread of drivers at one place (headings.py); when two directions are the same
DRIVES = 2.                                                 # m/s, as in assemble.py
CARS = ThreadPoolExecutor(int(os.environ.get("CAR_THREADS", 4)))                # the cars of one frame do not depend on each other, and boxfit.c runs outside Python's lock
TRUST = .4                                                  # the output filter's noise for a LiDAR fit, as a share of the tracker's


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
        self.cells.setdefault((int(x // REACH), int(y // REACH)), {}).setdefault(car, []).append((x, y, head))

    def at(self, x, y, but=None):
        """One direction per car that drove within REACH."""
        i, j, near = int(x // REACH), int(y // REACH), {}
        for a in (-1, 0, 1):
            for b in (-1, 0, 1):
                for car, v in self.cells.get((i + a, j + b), {}).items():
                    if car != but:
                        near.setdefault(car, []).extend(h for X, Y, h in v if math.hypot(X - x, Y - y) < REACH)
        return [float(geom.axial_mean(np.array(h), np.ones(len(h)))) for h in near.values() if h]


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
            x = tr["post"][0]; path = tr.setdefault("path", Path()); way = path.step(t, x); r = p[j].astype(float); mono = r[10] == 1; w = r[9] * (.3 if mono else 1.); turn = np.array([np.sin(2 * r[6]), np.cos(2 * r[6])]) * w
            tr["sum"] = s = tr.get("sum", 0) + np.array([1, r[9] * (.6 if mono else 1.), *turn]); tr["late"] = z = .9 * tr.get("late", 0) + turn; tr["lately"] = .5 * np.arctan2(*z)
            if self.sizes:
                tr.setdefault("dims", []).append(r[3:6].copy()); r[3:6] = np.median(tr["dims"], 0)
            if not path.now:
                h = best(j, x, tr); way = way if h is None else h
            out.append([*self.place(tr, t, r), *r[2:6], .5 * np.arctan2(s[2], s[3]) if way is None else way, 0, 0, s[1] / s[0] * min(1., s[0] / self.hits), 0]); self.now.append(tr)
        return np.array(out, np.float32).reshape(-1, 11)

    def place(self, tr, t, r):
        """The same constant-velocity filter as the tracker's, with TRUST times its noise for a LiDAR fit."""
        z = r[:2]; s = np.array(S.SIGMA[int(r[10])]) * (TRUST if r[10] == 0 else 1.); N = geom.meas_cov(z, *s)
        if "fine" not in tr:
            V = np.diag([0, 0, 100., 100.]); V[:2, :2] = N; tr["fine"] = t, np.r_[z, 0, 0], V; return z
        t0, x, V = tr["fine"]; dt = max(t - t0, 1e-3); F = np.eye(4); F[0, 2] = F[1, 3] = dt; G = np.array([[dt * dt / 2, 0], [0, dt * dt / 2], [dt, 0], [0, dt]])
        x, V = F @ x, F @ V @ F.T + G @ G.T * 3. ** 2; K = np.linalg.solve(V[:2, :2] + N, V[:2]).T; tr["fine"] = t, x + K @ (z - x[:2]), V - K @ V[:2]; return tr["fine"][1][:2]


class Closer(S.Live):
    """live: the recording's Live as live_step.recordings makes it. source: the detector's DAIR table. places: may hold earlier recordings."""
    def __init__(self, live, source, places):
        vars(self).update(vars(live)); self.source, self.places = source, places; self.ours, self.seen, self.added = Output(5), Output(5, True), Output(1)

    def step(self, t, pts, boxes2d, det, F, L, calib):
        """det: boxes, scores and classes of the detector; F (n, 10), L: V2XFusion's boxes that are no cars, and their labels; calib: detect.calib.
        Returns our own cars and the added ones, rows x y z w l h yaw 0 0 confidence."""
        b, s, c = det; k = (c == 2) & (b[:, 4] <= self.source["max_car_length"]); r = np.zeros((k.sum(), 19), np.float32); r[:, :7], r[:, 9] = b[k], np.interp(s[k], self.source["score_q"], self.source["conf_q"])
        D = self.seen.step(t, r, lambda j, x, tr: settle(tr["path"].head, self.places.at(*x[:2]), tr["lately"]))
        p, heads = self.boxes(t, pts, boxes2d); ours = self.ours.step(t, p, lambda j, x, tr: heads[j])[:, :10]
        F, L = np.r_[ours, F], np.r_[np.zeros(len(ours), int), L]; once = D.copy(); once[:, 9] = 1           # only the fit's part is averaged; the detector's confidence comes after it
        B = self.added.step(t, self.refit(self.sweeps[t], once, F, L), lambda *_: None)
        if len(B):
            B[:, 9] *= D[np.hypot(B[:, None, 0] - D[None, :, 0], B[:, None, 1] - D[None, :, 1]).argmin(1), 9]
        for n in self.new:                                  # from the next frame on
            self.places.add(*n)
        return ours, M.finish(B, D, F, L, *calib)[:, :10]

    def near(self, P, x, grow):
        """Row numbers of the points P in the box x, made larger by grow on each side."""
        room = np.empty(len(P), np.int32); return room[:S.C.inside(P.ctypes.data, len(P), x[0], x[1], x[6], x[4] / 2 + grow, x[3] / 2 + grow, room.ctypes.data)]

    def refit(self, P, D, F, L):
        """refit.refit: the detector's cars D fitted to the points P, as rows of propose.py. F, L: our boxes and their labels."""
        free = np.ones(len(P), bool)
        for f in F[np.isin(L, (M.CAR, 1, 3))].astype(float):
            free[self.near(P, f, .5)] = False

        def one(x, new):
            k = self.near(P, x, M.GROW); Q = P[k[free[k]] if new else k]; got = None
            for C in (Q[~self.still(Q)], Q) if len(Q) else ():
                if got is None and len(C) >= 5:
                    got = S.cluster(C, self.road, 0.)
            if got is None:
                return None
            V = M.side_view(x); q = fusefit.extents(x[:1], x[1:2], x[2], x[6:7], *x[3:6], KV, V, M.WHV)[0][0]
            b = S.fuse(got[0], q, np.float32(got[1]), (T.CAR_W, T.CAR_L, T.CAR_H), S.rows(KV, V), M.WHV, [(x[6], M.SPREAD, 1.)], True)
            if np.hypot(*(b[:2] - x[:2])) < M.MAX_CAR:
                n, iou, r = len(got[0]), M.agreement(b, x), np.zeros(19); r[:7], r[9], r[11], r[12] = b, x[9] * np.sqrt(iou) * (.5 + .5 * min(n / 10, 1)), n, iou; return r
        return np.array([r for r in CARS.map(one, D.astype(float), M.new_cars(D, F, L)) if r is not None], np.float32).reshape(-1, 19)

    def boxes(self, t, pts, boxes2d):
        """Live.step up to the second pass, led by the heading. Returns ranked rows of propose.py and a heading or None for each."""
        pts = np.ascontiguousarray(pts, float); assert pts.ndim == 2 and pts.shape[1] == 3, "points must be x y z"
        self.sweeps = {s: v for s, v in self.sweeps.items() if t - s <= .35}; self.sweeps[t] = pts; self.room = np.empty(max(map(len, self.sweeps.values())), np.int32)
        self.low, uv = S.percentile(pts, 2, .05), np.empty((len(pts), 2)); n = S.C.project(pts.ctypes.data, len(pts), self.M.ctypes.data, *self.WH, self.room.ctypes.data, uv.ctypes.data)
        k, (u, v) = self.room[:n].copy(), uv[:n].T.copy()

        def first(box):
            x1, y1, x2, y2, conf = box; mx, my = .08 * (x2 - x1), .08 * (y2 - y1); Q = pts[k[(u >= x1 + mx) & (u <= x2 - mx) & (v >= y1 + my) & (v <= y2 - my)]]; fits, got = {}, S.cluster(Q, self.road, self.low) if len(Q) >= 5 else None
            return self.row(got, fits, (x1, y1, x2, y2), conf, Q, ()), (Q, fits, got, (x1, y1, x2, y2), conf)
        cars = list(CARS.map(first, boxes2d)); a = [r for r, _ in cars if r is not None]; number = iter(range(len(a))); links, lean = self.links(t, np.array(a, np.float32).reshape(-1, 19))

        def second(j, Q, fits, whole, b2, conf):
            extra, moving, got = self.pooled(links.get(j, ())), Q[~self.still(Q)], None
            if len(moving) + len(extra) >= 5:
                got = whole if not len(extra) and len(moving) == len(Q) else S.cluster(np.concatenate([moving, extra]), self.road, self.low)
            if got is None and len(Q) + len(extra) >= 5:
                got = whole if not len(extra) else S.cluster(np.concatenate([Q, extra]), self.road, self.low)
            best, prior = lean.get(j, (None, None)); return self.row(got, fits, b2, conf, Q, extra) if got is None or not prior else self.led(got, b2, conf, Q, extra, prior), best
        found = [(r, best) for r, best in CARS.map(second, *zip(*[(None if r is None else next(number), *c) for r, c in cars])) if r is not None] if cars else []; heads = [best for _, best in found]
        p = np.array([r for r, _ in found], np.float32).reshape(-1, 19); k = p[:, 10] == 0; p[k, 9] *= np.sqrt(p[k, 12]) * (.5 + .5 * np.minimum(p[k, 11] / 10, 1)); return p, heads

    def led(self, got, b2, conf, seen, extra, prior):
        """Live.row with headings (heading, spread, weight) that lead the fit."""
        b = np.zeros(9, np.float32); b[:7] = S.fuse(got[0], b2, np.float32(got[1]), (T.CAR_W, T.CAR_L, T.CAR_H), self.M, self.WH, prior)
        n = len(set(map(tuple, got[0].tolist())) & set(map(tuple, seen.tolist()))) if len(extra) else len(got[0]); return [*b, conf, 0, n, self.overlap(b.tolist(), b2), *b2, 0, S.percentile(got[0], 2, .97) - b[2]]

    def links(self, t, p):
        """Live.links with the repaired shift, and per row (best heading or None, the headings that lead its fit)."""
        out, lean, self.new = {}, {}, []
        for tr, j in self.first.step(t, p):
            if j < 0:
                continue
            x, V = tr["post"]; hits = tr.get("hits", ()); tr["n"] = tr.get("n", 0) + 1; path = tr.setdefault("path", Path()); head = path.step(t, x); car = tr.get("car") or self.places.name(); tr["car"] = car
            there, near = self.places.at(*x[:2], car), min(((math.hypot(*(q["post"][0][:2] - x[:2])), k) for k, q in enumerate(self.seen.now)), default=(9., 0))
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

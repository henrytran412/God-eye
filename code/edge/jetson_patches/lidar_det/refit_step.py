"""The second half of the live version 10 (refit.py --live) one frame at a time: the LiDAR detector's cars that our own version missed, refitted.
Same boxes as refit.py, which goes through a whole recording. Needs refit.py and final/live_step.py on the path.

  python3 refit_step.py CONFIG DETS.pkl OURS.pkl NEW.pkl --source source_score.json      proof on every frame: NEW.pkl is what refit.py --live wrote
  python3 refit_step.py test                                                             each refitted car against refit.place, on made-up points
"""
import argparse
import json
import pickle
import sys
import time

import numpy as np

import live_step as S
import refit as M

KV = np.array(M.KV)


class Refit:
    """live: the recording's Live, whose step() has already run for this frame. calib: detect.calib, the calibration the detector uses."""
    def __init__(self, live, source, calib):
        self.live, self.source, self.calib, self.seen, self.placed = live, source, calib, S.Tracker(), S.Tracker()

    def place(self, P, free, x):
        """refit.place: the box (7,) and its number of points, or None. free: the points that may be used, None for all."""
        room = np.empty(len(P), np.int32); k = room[:S.C.inside(P.ctypes.data, len(P), x[0], x[1], x[6], x[4] / 2 + M.GROW, x[3] / 2 + M.GROW, room.ctypes.data)]
        Q = P[k if free is None else k[free[k]]]; got = None
        for F in (Q[~self.live.still(Q)], Q) if len(Q) else ():
            if got is None and len(F) >= 5:
                got = S.cluster(F, self.live.road, 0.)
        if got is None:
            return None
        V = M.side_view(x); q = S.fusefit.extents(x[:1], x[1:2], x[2], x[6:7], *x[3:6], KV, V, M.WHV)[0][0]
        return S.fuse(got[0], q, np.float32(got[1]), (S.T.CAR_W, S.T.CAR_L, S.T.CAR_H), S.rows(KV, V), M.WHV, (x[6], M.SPREAD)), len(got[0])

    def step(self, t, det, F, L):
        """det: boxes, scores and classes of the detector; F (n, 10), L: our boxes and labels, trucks and buses included. Returns the cars to add."""
        b, s, c = det; k = (c == 2) & (b[:, 4] <= self.source["max_car_length"]); r = np.zeros((k.sum(), 19), np.float32)
        r[:, :7], r[:, 9] = b[k], np.interp(s[k], self.source["score_q"], self.source["conf_q"]); D = S.smooth(self.seen, t, r, 5, True)
        P = self.live.sweeps[t]; free, room, out = np.ones(len(P), bool), np.empty(len(P), np.int32), []
        for f in F[np.isin(L, (M.CAR, 1, 3))].astype(float):
            free[room[:S.C.inside(P.ctypes.data, len(P), f[0], f[1], f[6], f[4] / 2 + .5, f[3] / 2 + .5, room.ctypes.data)]] = False
        for x, new in zip(D.astype(float), M.new_cars(D, F, L)):
            got = self.place(P, free if new else None, x)
            if got is not None and np.hypot(*(got[0][:2] - x[:2])) < M.MAX_CAR:
                iou = M.agreement(got[0], x); q = np.zeros(19); q[:7], q[9], q[11], q[12] = got[0], x[9] * np.sqrt(iou) * (.5 + .5 * min(got[1] / 10, 1)), got[1], iou; out.append(q)
        B = S.smooth(self.placed, t, np.array(out, np.float32).reshape(-1, 19), 1)
        return M.finish(B, D, F, L, *self.calib).astype(np.float32)[:, :10]


def main():
    import mmcv
    from detect import calib
    ap = argparse.ArgumentParser()
    for k in ("config", "dets", "ours", "new"):
        ap.add_argument(k)
    ap.add_argument("--source", required=True); a = ap.parse_args(); d = pickle.load(open(a.dets, "rb")); det, root = list(d["boxes"].values()), d["args"]["root"]; source = json.load(open(a.source))
    ours, new = ([(np.c_[r["boxes_3d"].tensor.numpy(), r["scores_3d"].numpy()], r["labels_3d"].numpy()) for r in mmcv.load(p)] for p in (a.ours, a.new))
    todo, ds, times = S.recordings(a.config); ms, bad, worst, n = [], [], 0., 0; assert len(det) == len(ds.infos) == len(new)
    for _, live, fr in todo:
        step = Refit(live, source, None)
        for i in fr:
            live.sweeps = {times[i]: np.ascontiguousarray(S.P.load(i)[0], float)}; step.calib = calib(root, f"{i + 540:06d}"); F, L = ours[i]; t = time.perf_counter(); N = step.step(times[i], det[i], F, L); ms.append(1e3 * (time.perf_counter() - t))
            want = new[i][0][len(F):]; assert (new[i][0][:len(F)] == F).all(), "our own boxes are not the same in both files"; n += len(want)
            if len(N) != len(want):
                bad.append((i + 540, len(want), len(N))); continue
            if len(N):
                N, want = (v[np.lexsort((v[:, 1].round(2), v[:, 0].round(2)))] for v in (N, want)); e = float(np.abs(N - want).max()); worst = max(worst, e)
                if e > 1e-3:
                    bad.append((i + 540, round(e, 4)))
    print(f"{len(det)} frames, {n} added cars; largest difference in any column {worst}; refit ms a frame, first look: median {np.median(ms):.1f}, mean {np.mean(ms):.1f}, 95% {np.percentile(ms, 95):.1f}"); print(len(bad), "frames over 0.001", *bad[:60], sep="\n  ")
    return bool(bad)


def test_smooth():
    """S.smooth against assemble.tracked --lag 0 --sure: cars that stand, drive, are missed now and then, and change their size in every frame."""
    import assemble
    rng = np.random.default_rng(1); t = np.cumsum(rng.uniform(.05, .15, 150)); x, v = rng.uniform(-60, 60, (12, 2)), rng.normal(0, 6, (12, 2)) * (rng.random((12, 1)) < .6); P = []
    for u in t:
        r = np.zeros((12, 19), np.float32); r[:, :2] = x + v * u + rng.normal(0, .1, (12, 2)); r[:, 2:6] = rng.normal([-2, 1.9, 4.3, 1.5], .3, (12, 4)); r[:, 6], r[:, 9], r[:, 10] = rng.uniform(-3, 3, 12), rng.random(12), rng.integers(0, 2, 12); P.append(r[rng.random(12) < .8])
    for hits in (5, 1):
        old, tracker = assemble.tracked(P, t, M.opt([(0, len(P))], **M.LIVE, min_hits=hits)), S.Tracker()
        for f, (o, p) in enumerate(zip(old, P)):
            n = S.smooth(tracker, t[f], p, hits, True); assert len(n) == len(o) == len(p); n, o = (q[np.lexsort(q[:, :2].T)] for q in (n, o)); assert np.abs(n - o).max() < 1e-4, (hits, f, np.abs(n - o).max(0))
    print("smoothing ok:", sum(map(len, P)), "boxes")


def test():
    import fusefit
    test_smooth()
    T = S.T; T.CAR_L, T.CAR_W, T.CAR_H, T.CELL = 4.27, 1.88, 1.56, 2.; rng = np.random.default_rng(0); n = worst = none = 0
    road = {(i, j): -2. for i in range(0, 40) for j in range(-20, 20)}
    live = type("", (), dict(road=road, still=lambda s, Q: Q[:, 2] > -.75))(); step = Refit(live, None, None)
    for k in range(200):                                   # a car of m points beside clutter and road, the detector's box a little off
        c, yaw, m = np.array([rng.uniform(12, 60), rng.uniform(-25, 25)]), rng.uniform(-np.pi, np.pi), int(rng.choice([3, 8, 40, 400])); u = rng.uniform(-.5, .5, (m, 2)) * [4.27, 1.88]; u[::2, 1] = -.9
        P = np.r_[np.c_[c[0] + u @ [np.cos(yaw), -np.sin(yaw)], c[1] + u @ [np.sin(yaw), np.cos(yaw)], rng.uniform(-1.7, -.6, m)], np.c_[c + rng.uniform(-5, 5, (80, 2)), rng.uniform(-2, .5, 80)]]
        x = np.array([*(c + rng.normal(0, .5, 2)), -2, 1.9, 4.3, 1.5, yaw + rng.normal(0, .1), 0, 0, .9]); free = rng.random(len(P)) < .9 if k % 2 else np.ones(len(P), bool)
        old, new = M.place(P[free], x, live.still(P)[free], road, T, fusefit), step.place(np.ascontiguousarray(P), free, x); assert (old is None) == (new is None), k
        if old is None:
            none += 1; continue
        assert len(old[1]) == new[1], k; worst = max(worst, np.abs(old[0] - new[0]).max()); n += 1
    assert worst < 1e-6, worst; print(f"refit_step.py ok: {n} refitted cars, largest difference {worst:.1e}; {none} without a fit in both")


if __name__ == "__main__":
    test() if sys.argv[1] == "test" else sys.exit(main())

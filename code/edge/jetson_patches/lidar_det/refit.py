"""T4b: the LiDAR detector says that a car is there, the final version's own fit (V3) places it on the points. No label is read.

1. Detector cars get their DAIR-calibrated confidence and go through the final version's tracker, as in combine.py.
2. A detector car within 2 m of one of our cars, or on one of our trucks or buses, is dropped. Our boxes stay exactly as they are.
3. For every other detector car: the points of both LiDARs in its box grown by GROW, moving points first, then the final version's
   road cut, clustering and fusefit.fit. There is no 2D box. The detector's box seen along x stands in for it, and only its left and
   right edges count: against our boxes these edges spread as much as fusefit.EDGE says, while its x is off by 0.4 m.
   Heading: the track's direction of travel, or the detector's heading if the car does not drive (assemble.tracked).
   Points inside one of our boxes (0.5 m margin, as in propose.seeds) cannot support a new car.
4. No fit (under 5 points in the cluster, or 2 m or more from the detector's box): no box in this frame. The tracker fills gaps up to
   0.35 s, as it does for our cars.
5. Confidence: the final version's formula (--georank) with the detector's confidence in place of YOLO's, then the tracker's mean.
   The track's length counts once, in step 1.
6. Dropped at the end: boxes that do not touch the picture with the shipped calibration, and the less confident of two new boxes within 2 m.
All detector cars are refitted, so that the tracker sees whole tracks. Step 2 is applied after it, to the detector's place and the fitted one.

  python3 refit.py both.pkl --base t1_both.pkl --bg bg.pkl --source source_score.json --final DIR --north DIR --out t4b.pkl

--live: both tracker passes look back only, as final.sh MODE=live does: heading and confidence are what the track has shown so far, and no
gap is filled. Then --base, --bg and --road must not use later frames either, see live.sh.
"""
import argparse
import copy
import json
import os
import pickle
import sys
from multiprocessing import Pool
from types import SimpleNamespace

for v in ("OMP_NUM_THREADS", "OPENBLAS_NUM_THREADS", "MKL_NUM_THREADS"):
    os.environ.setdefault(v, "1")
import numpy as np

CAR, MAX_CAR = 0, 2.0
GROW = 1.0                                # 95% of the detector's cars lie less than this off ours in x (label-free, TUMTraf)
SPREAD = np.deg2rad(5.8)                  # headings.py
FAR, KV, WHV = 1000., np.array([[1e5, 0, 5e3], [0, 1e5, 5e3], [0, 0, 1.]]), (10000, 10000)     # a view along x, 100 pixels a metre


def side_view(x):
    """LiDAR-to-camera for a level camera 1 km in front of the car x, looking along +x. Its left and right are the car's y."""
    return np.array([[0, -1, 0, x[1]], [0, 0, -1, x[2]], [1, 0, 0, FAR - x[0]], [0, 0, 0, 1.]])


def inside(P, b, grow=0.):
    d = P[:, :2] - b[:2]; c, s = np.cos(b[6]), np.sin(b[6])
    return (np.abs(d @ [c, s]) < b[4] / 2 + grow) & (np.abs(d @ [-s, c]) < b[3] / 2 + grow)


def new_cars(D, F, L):
    """Which detector cars D are none of ours? F: our boxes x y z w l h yaw ..., L: their labels."""
    k = np.ones(len(D), bool)
    for i, x in enumerate(D):
        k[i] = not ((np.hypot(*(F[L == CAR, :2] - x[:2]).T) < MAX_CAR).any() or any(inside(x[None], f)[0] for f in F[np.isin(L, (1, 3))]))
    return k


def place(P, x, still, road, T, fusefit):
    """Fit one car near the detector's box x (x y z w l h yaw ...). Returns the box (7,) and its points, or None."""
    sel = inside(P, x, GROW); res = None
    for S in (P[sel & ~still], P[sel]):                                  # as in propose.one_box: a stopped car falls through
        if res is None and len(S) >= 5:
            res = T.fit_box(S, road, 0., 0., return_cluster=True)
    if res is None:
        return None
    C, V = res[1], side_view(x)
    q = fusefit.extents(x[:1], x[1:2], x[2], x[6:7], *x[3:6], KV, V, WHV)[0][0]
    return fusefit.fit(C, q, float(res[0][2]), (T.CAR_W, T.CAR_L, T.CAR_H), KV, V, WHV, [(x[6], SPREAD, 1.)], hard=True), C


def agreement(b, x):
    """Overlap of the two boxes' y ranges: what proj_iou is for a 2D box."""
    from fusefit import extents
    p, q = (extents(v[:1], v[1:2], v[2], v[6:7], *v[3:6], KV, side_view(x), WHV)[0][0][[0, 2]] for v in (b, x))
    return max(min(p[1], q[1]) - max(p[0], q[0]), 0) / (max(p[1], q[1]) - min(p[0], q[0]))


def touches(b, K, R, t, W=1920, H=1200):
    """Does the box's projection overlap the picture?"""
    c, s = np.cos(b[6]), np.sin(b[6])
    q = np.array([(b[0] + c * i * b[4] / 2 - s * j * b[3] / 2, b[1] + s * i * b[4] / 2 + c * j * b[3] / 2, b[2] + k * b[5])
                  for i in (-1, 1) for j in (-1, 1) for k in (0, 1)]) @ R.T + t
    if (q[:, 2] <= .5).any():
        return False
    uv = q @ K.T; uv = uv[:, :2] / uv[:, 2:]; lo, hi = uv.min(0), uv.max(0)
    return bool(hi[0] > 0 and hi[1] > 0 and lo[0] < W and lo[1] < H)


TRACKER = dict(mono_weight=.6, lag=-1, parked="", still={}, min_hits=5, gap_weight=.7, lidar_conf=.5, fill=.35, filled=0)     # assemble.py's defaults
LIVE = dict(lag=0, sure=True, own_xy=False)                              # assemble.py --lag 0 --sure


def opt(seq, **k):
    return SimpleNamespace(**{**TRACKER, "seq": seq, **k})


def tracks(det, src, times, seq, assemble, went=None):
    """The detector's cars after the final version's tracker, as in combine.py: x y z w l h yaw 0 0 confidence kind."""
    P = []
    for b, s, c in det.values():
        k = (c == 2) & (b[:, 4] <= src["max_car_length"]); r = np.zeros((k.sum(), 19), np.float32)
        r[:, :7], r[:, 9] = b[k], np.interp(s[k], src["score_q"], src["conf_q"]); P.append(r)
    return assemble.tracked(P, times, opt(seq, places=went))


def refit(P, still, D, F, L, road, T, fusefit):
    """All detector cars of one frame as propose.py rows (n, 19), without the ones that cannot be fitted. F, L: our boxes and labels."""
    out, free = [], np.ones(len(P), bool)
    for f in F[np.isin(L, (CAR, 1, 3))]:                                 # as in propose.seeds: these points already have a car
        free &= ~inside(P, f, .5)
    for x, new in zip(D.astype(float), new_cars(D, F, L)):
        r = place(P[free], x, still[free], road, T, fusefit) if new else place(P, x, still, road, T, fusefit)
        if r is not None and np.hypot(*(r[0][:2] - x[:2])) < MAX_CAR:    # further away it is another car
            b, n = r[0], len(r[1]); iou = agreement(b, x); q = np.zeros(19)
            q[:7], q[9], q[11], q[12] = b, x[9] * np.sqrt(iou) * (.5 + .5 * min(n / 10, 1)), n, iou; out.append(q)
    return np.array(out, np.float32).reshape(-1, 19)


def finish(B, D, F, L, K, R, t):
    """Tracked refitted boxes B of one frame -> the ones to add. D: the detector's cars they came from; F, L: our boxes and labels."""
    B = B[new_cars(B, F, L)]
    if len(D):                                                           # else B holds filled gaps only
        near = np.array([np.hypot(*(D[:, :2] - b[:2]).T).argmin() for b in B], int)
        B[:, 6] = D[near, 6]                                             # its heading saw the whole track, B's only the refitted part
        B = B[new_cars(D, F, L)[near]]
    B = B[np.array([touches(b, K, R, t) for b in B], bool)]
    keep = []                                                            # one box per place, the more confident one
    for i in np.argsort(-B[:, 9], kind="stable"):
        if all(np.hypot(*(B[i, :2] - B[j, :2])) >= MAX_CAR for j in keep):
            keep.append(i)
    return B[sorted(keep)]


def one(job):
    """Pool worker: G holds everything the frames share."""
    from detect import cloud
    f, D, rec, F, L = job; P = cloud(G.root, f, "both", G.north)[:, :3].astype(float); v = G.bg[rec]
    return refit(P, np.isin(G.Q.T_key(P, v["size"]), v["keys"]), D, F, L, G.road, G.Q.T, G.fusefit)


def main():
    global G
    ap = argparse.ArgumentParser(); ap.add_argument("dets"); ap.add_argument("--workers", type=int, default=5)
    ap.add_argument("--places", default="", help="driving directions from earlier recordings (final/places.py), for cars that are not seen driving")
    for k in ("base", "bg", "source", "final", "north", "out"):
        ap.add_argument(f"--{k}", required=True)
    ap.add_argument("--live", action="store_true"); ap.add_argument("--road", help="road map; default: the final version's, from the day recording")
    a = ap.parse_args(); sys.path.insert(0, a.final)
    if a.live:
        TRACKER.update(LIVE)
    import mmcv
    import torch
    import assemble
    import frames
    import fusefit
    import places
    import propose as Q
    from detect import calib
    d = pickle.load(open(a.dets, "rb")); det, root = d["boxes"], d["args"]["root"]; base = mmcv.load(a.base); tokens = [r["metas"]["token"] for r in base]
    names = [t.rsplit("/", 1)[-1].split(".")[0] for t in tokens]; assert names == list(det) and d["args"]["lidars"] == "both", "other frames or LiDARs"
    rec = frames.recordings(tokens); times = frames.times(tokens); seq = list(rec.values()); of = [r for r, (lo, hi) in rec.items() for _ in range(lo, hi)]
    z = json.load(open(f"{a.final}/inputs/size_virtuallidar.json")); Q.T.CAR_L, Q.T.CAR_W, Q.T.CAR_H = (z[k]["median"] for k in ("length", "width", "height"))
    m = pickle.load(open(a.road or f"{a.final}/inputs/road_s03b.pkl", "rb")); Q.T.CELL = m["cell"]
    G = SimpleNamespace(root=root, north=a.north, bg=pickle.load(open(a.bg, "rb")), road=Q.Near(next(iter(m["maps"].values()))), Q=Q, fusefit=fusefit)
    D = tracks(det, json.load(open(a.source)), times, seq, assemble, places.load(a.places, tokens))
    ours = [(np.c_[r["boxes_3d"].tensor.numpy(), r["scores_3d"].numpy()], r["labels_3d"].numpy()) for r in base]
    with Pool(a.workers) as pool:                                        # forked: the workers share G
        R = pool.map(one, [(f, d, r, *o) for f, d, r, o in zip(names, D, of, ours)], chunksize=8)
    B = assemble.tracked(R, times, opt(seq, min_hits=1)); out = []
    for r, d, b, f, (F, L) in zip(base, D, B, names, ours):
        r = copy.deepcopy(r)
        N = finish(b, d, F, L, *calib(root, f)).astype(np.float32); F = np.r_[F, N[:, :10]].astype(np.float32)
        r["boxes_3d"].tensor = torch.from_numpy(F[:, :9]); r["scores_3d"] = torch.from_numpy(F[:, 9])
        r["labels_3d"] = torch.from_numpy(np.r_[L, np.full(len(N), CAR)].astype(np.int64)); out.append(r)
    mmcv.dump(out, a.out); n = [len(x["scores_3d"]) - len(y["scores_3d"]) for x, y in zip(out, base)]
    print(f"{a.out}: {len(out)} frames, {sum(map(len, D))} detector cars, {sum(map(len, R))} fitted, {sum(n)} new boxes")


def self_test():
    """A car with known pose: the detector's box is 0.5 m off in x, the fit must bring it back; then each rule of new_cars, touches and finish."""
    sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "final"))
    import fusefit
    import label_free_teacher as T
    T.CAR_L, T.CAR_W, T.CAR_H, T.CELL = 4.27, 1.88, 1.56, 2.; rng = np.random.default_rng(0); E = []
    road = {(i, j): -2. for i in range(0, 40) for j in range(-20, 20)}
    for _ in range(30):
        yaw, c = rng.uniform(0, np.pi), np.array([rng.uniform(20, 45), rng.uniform(-20, 20)]); a = np.array([np.cos(yaw), np.sin(yaw)]); b = np.array([-a[1], a[0]])
        u, v = rng.uniform(-.46, .46, (2, 60, 1)); side = rng.random((60, 1)) < .5; sa, sb = -np.sign(c @ a), -np.sign(c @ b)
        xy = np.where(side, c + a * sa * 2.0 + b * u * 1.88, c + b * sb * .81 + a * v * 4.27) + rng.normal(0, .03, (60, 2))
        P = np.r_[np.c_[xy, rng.uniform(-1.6, -.6, 60)], np.c_[rng.uniform(c - 6, c + 6, (300, 2)), rng.normal(-2, .03, 300)]]
        z, C = place(P, np.r_[c - [.5, 0], -2, 1.9, 4.3, 1.5, yaw + rng.normal(0, .05), 0, 0, .9], np.zeros(len(P), bool), road, T, fusefit); E.append(z[:2] - c)
        assert len(C) <= 60 and abs(z[2] + 2) < .01, "road points in the car"
    E = np.median(np.abs(E), 0); assert (E < .1).all(), E
    assert place(P[60:], np.r_[c, -2, 1.9, 4.3, 1.5, 0, 0, 0, .9], np.zeros(300, bool), road, T, fusefit) is None, "a car on the empty road"
    car = lambda x, y, s: np.array([x, y, -2, 1.9, 4.3, 1.5, 0, 0, 0, s, 0.]); F = np.array([car(10, 0, .5), car(30, 0, .9)])[:, :10]; F[1, 3:5] = 2.5, 10; L = np.array([0, 1])
    assert new_cars(np.array([car(11.9, 0, 1), car(12.1, 0, 1), car(34, 0, 1), car(36, 0, 1)]), F, L).tolist() == [False, True, False, True]
    K, R, t = np.array([[1300., 0, 960], [0, 1300, 600], [0, 0, 1]]), np.array([[0., -1, 0], [0, 0, -1], [1, 0, 0]]), np.zeros(3)
    assert touches(car(20, 0, 1), K, R, t) and not touches(car(20, 30, 1), K, R, t) and not touches(car(-20, 0, 1), K, R, t) and touches(car(20, 15.5, 1), K, R, t)
    B = np.array([car(20, 0, .5), car(21, 0, .6), car(12.5, 0, .9), car(20, 30, .9), car(25, 5, .3)]); D = np.array([car(20, 0, 1), car(11.5, 0, 1), car(20, 30, 1), car(25, 5, 1)])
    D[:, 6] = .3; assert finish(B, D, F, L, K, R, t)[:, [0, 6, 9]].tolist() == [[21, .3, .6], [25, .3, .3]] and len(finish(B[:0], D, F, L, K, R, t)) == 0
    assert finish(B, D[:0], F, L, K, R, t)[:, 0].tolist() == [21, 12.5, 25] and len(finish(B[:0], D[:0], F[:0], L[:0], K, R, t)) == 0
    assert abs(agreement(car(20, 0, 1), car(20.5, 0, 1)) - 1) < .01 and agreement(car(20, 0, 1), car(20, 1.9, 1)) < .01
    c = np.array([20., 0]); P = np.c_[c + rng.uniform(-.9, .9, (40, 2)), rng.uniform(-1.6, -.6, 40)]; s = np.zeros(40, bool); x = car(20, 2.5, .9)[None]     # a neighbour's points
    mine = car(20, 0, .8)[None, :10]; assert len(refit(P, s, x, mine, np.array([0]), road, T, fusefit)) == 0 and len(refit(P, s, car(20.4, .2, .9)[None], F[:0], L[:0], road, T, fusefit)) == 1
    print("refit.py ok: median error", E.round(3))


if __name__ == "__main__":
    self_test() if len(sys.argv) == 1 else main()

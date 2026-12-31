"""Checks for refit.py without a target label. Pass marks were fixed before the first run.

  python3 check_refit.py dair dair.pkl --final DIR                    push the detector's DAIR cars 0.5 m, refit, compare with DAIR's labels
  python3 check_refit.py target t4b.pkl --base t1_both.pkl --dets both.pkl --north DIR      near-side gap, points and number of the new boxes
"""
import argparse
import json
import os
import pickle
import sys

for v in ("OMP_NUM_THREADS", "OPENBLAS_NUM_THREADS", "MKL_NUM_THREADS"):
    os.environ.setdefault(v, "1")
from multiprocessing import Pool

import numpy as np

import refit
from detect import cloud

PUSH, THIN = .5, 7896 / 23759              # metres; TUMTraf's points in the picture (both LiDARs) over DAIR's


def labels(root, f):
    """DAIR cars and vans in the LiDAR frame: x y bottom z w l h yaw."""
    v = lambda o, k, n: [float(o[k][x]) for x in n]
    b = np.array([v(o, "3d_location", "xyz") + v(o, "3d_dimensions", "wlh") + [float(o["rotation"])] for o in json.load(open(f"{root}/label/virtuallidar/{f}.json"))
                  if o["type"] in ("Car", "Van") and float(o["3d_dimensions"]["l"]) > 0]).reshape(-1, 7)
    b[:, 2] -= b[:, 5] / 2
    return b


def dair_frame(f):
    import fusefit
    import propose
    T = propose.T; b, s, c = DET["boxes"][f]; b = b[(c == 2) & (s > .5) & (b[:, 4] <= 5)].astype(float); G = labels(ROOT, f); out = []
    if not len(b) or not len(G):
        return out
    full = cloud(ROOT, f)[:, :3].astype(float); rng = np.random.default_rng(int(f))
    for thin, P in ((0, full), (1, full[rng.random(len(full)) < THIN])):
        T.CELL = 2.0; road = propose.Near(propose.road_map(P)); still = np.zeros(len(P), bool)
        for x in b:
            e = np.hypot(*(G[:, :2] - x[:2]).T); y = G[e.argmin()]
            if e.min() >= 1:
                continue
            u = y[:2] / np.hypot(*y[:2])
            for way, d in enumerate((-u, np.array([-1., 0]))):
                p = x.copy(); p[:2] += PUSH * d; r = refit.place(P, p, still, road, T, fusefit)
                z, n = (r[0], len(r[1])) if r else (np.full(7, np.nan), 0); d = z[:2] - y[:2]
                out.append([thin, way, n, d @ u, d @ [-u[1], u[0]], (p[:2] - y[:2]) @ u, z[2] - y[2], np.degrees((z[6] - y[6] + np.pi / 2) % np.pi - np.pi / 2), np.hypot(*y[:2]), d[0]])
    return out


def start(path, root, size):
    """Each process reads its own inputs, so that it also works without fork."""
    global DET, ROOT
    import propose
    DET = pickle.load(open(path, "rb")); ROOT = root or DET["args"]["root"]; z = json.load(open(size)); T = propose.T
    T.CAR_L, T.CAR_W, T.CAR_H = (z[k]["median"] for k in ("length", "width", "height"))


def dair(a):
    given = (a.file, a.root, a.size or f"{a.final}/inputs/size_virtuallidar.json"); start(*given)
    with Pool(a.workers, initializer=start, initargs=given) as pool:
        R = np.array([r for q in pool.map(dair_frame, list(DET["boxes"])[::a.step], chunksize=4) for r in q])
    ok = True
    for thin, density in enumerate(("all points", f"{100 * THIN:.0f}% of the points")):
        for way, name in enumerate(("towards the LiDAR", "along -x")):
            A = R[(R[:, 0] == thin) & (R[:, 1] == way)]; B = A[~np.isnan(A[:, 3])]; m = np.median(np.abs(B[:, 3])); ok &= m <= PUSH / 3
            print(f"DAIR, pushed 0.5 m {name}, {density}: {len(A)} cars, no fit {len(A) - len(B)}, median points {np.median(B[:, 2]):.0f}\n"
                  f"  along the ray: start {np.median(A[:, 5]):+.2f}, after the fit signed {np.median(B[:, 3]):+.3f}, absolute {m:.3f} (limit {PUSH / 3:.3f}), 90% {np.percentile(np.abs(B[:, 3]), 90):.2f} m; "
                  f"across {np.median(B[:, 4]):+.3f} / {np.median(np.abs(B[:, 4])):.3f}; bottom {np.median(B[:, 6]):+.2f}; heading {np.median(np.abs(B[:, 7])):.1f} deg")
            for lo, hi in ((5, 15), (15, 40), (40, 1e9)):
                k = (B[:, 2] >= lo) & (B[:, 2] < hi)
                if k.sum() > 20:
                    print(f"    {lo}-{min(hi, 9999):.0f} points: {k.sum()} cars, signed {np.median(B[k, 3]):+.3f}, absolute {np.median(np.abs(B[k, 3])):.3f}, across absolute {np.median(np.abs(B[k, 4])):.3f}")
    print("DAIR check:", "PASS" if ok else "FAIL")


def gap(P, b):
    """T4's measure: how far the box reaches in front of its points, along the box axis closest to x. None under 15 points."""
    c, s = np.cos(b[6]), np.sin(b[6]); (a, h), (o, w) = sorted(((np.array([c, s]), b[4] / 2), (np.array([-s, c]), b[3] / 2)), key=lambda v: -abs(v[0][0]))
    a = a * np.sign(a[0]); d = P[:, :2] - b[:2]; q = d[(np.abs(d @ o) < w + .2) & (np.abs(d @ a) < h + 1)] @ a
    return np.percentile(q, 5) + h if len(q) >= 15 else None


def target_frame(job):
    f, B = job; P = cloud(ROOT, f, "both", NORTH)[:, :3].astype(float); out = []
    for b in B.astype(float):
        Q = P[(P[:, 2] > b[2] + .25) & (P[:, 2] < b[2] + 3)]; g = gap(Q, b); out.append([int(f), b[9], refit.inside(Q, b, .1).sum(), np.nan if g is None else g])
    return out


def target(a):
    global ROOT, NORTH
    import mmcv
    new, base = mmcv.load(a.file), mmcv.load(a.base); ROOT, NORTH = pickle.load(open(a.dets, "rb"))["args"]["root"], a.north; J = []; assert len(new) == len(base)
    for x, y in zip(new, base):
        n = len(y["scores_3d"]); X, Y = (np.c_[r["boxes_3d"].tensor.numpy(), r["scores_3d"].numpy(), r["labels_3d"].numpy()] for r in (x, y))
        assert x["metas"]["token"] == y["metas"]["token"] and np.array_equal(X[:n], Y), "one of our boxes changed"
        J.append((x["metas"]["token"].rsplit("/", 1)[-1].split(".")[0], X[n:]))
    with Pool(a.workers) as pool:
        R = np.array([r for q in pool.map(target_frame, J, chunksize=8) for r in q])
    print(f"our {sum(len(y['scores_3d']) for y in base)} boxes are unchanged"); ok = True; night = np.array([int(f) >= 1597 for f, _ in J])
    for name, v in (("day", False), ("night", True)):
        A = R[(R[:, 0] >= 1597) == v]; S = A[A[:, 1] > .45]; nf = (night == v).sum(); g, five = np.nanmedian(S[:, 3]), np.mean(S[:, 2] >= 5); ok &= .07 <= g <= .22 and five >= .8
        print(f"{name}: new boxes a frame {len(A) / nf:.2f}, above 0.45 {len(S) / nf:.2f}; at least 5 points: all {np.mean(A[:, 2] >= 5):.0%}, above 0.45 {five:.0%}; "
              f"median points above 0.45 {np.median(S[:, 2]):.0f}; near-side gap above 0.45 {g:.2f} m (n {np.sum(~np.isnan(S[:, 3]))}), all {np.nanmedian(A[:, 3]):.2f} m")
    print("TUMTraf check:", "PASS" if ok else "FAIL")


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("what", choices=["dair", "target"]); ap.add_argument("file"); ap.add_argument("--final", default="")
    ap.add_argument("--root", default=""); ap.add_argument("--size", default=""); ap.add_argument("--north", default="")
    ap.add_argument("--base"); ap.add_argument("--dets")
    ap.add_argument("--step", type=int, default=8); ap.add_argument("--workers", type=int, default=5)
    a = ap.parse_args()
    if a.final:
        sys.path.insert(0, a.final)
    (dair if a.what == "dair" else target)(a)


if __name__ == "__main__":
    main()

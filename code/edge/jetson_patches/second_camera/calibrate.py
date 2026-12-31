"""Calibration of the second camera (south2) without labels. Runs on the PC.

The method is the one used for south1 (results_jetson/teacher/exp/calibration/METHOD.md), in one file and with the
checks on data the fit never saw. From the label files only the sensor blocks are read: pose, intrinsics, file names.
Development frames 540-2159 only.

  python calibrate.py cache  RAW WORK      clouds of every third sweep and averaged pictures
  python calibrate.py static RAW WORK      still LiDAR points and silhouettes, still pictures registered
  python calibrate.py fit    RAW WORK      compare models, held-out checks, WORK/calib_south2.json for propose.py --calib
  python calibrate.py test   RAW WORK      self-check on made-up data (RAW and WORK are ignored)
"""
import json
import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import cv2
import numpy as np
from PIL import Image
from scipy.linalg import rq
from scipy.optimize import least_squares
from scipy.spatial import cKDTree

CAM, LID = "s110_camera_basler_south2_8mm", "s110_lidar_ouster_south"
FIRST, LAST = {"s02": 282, "s03": 564, "s04": 1597}, {"s02": 564, "s03": 1597, "s04": 2160}
PARTS = {"s02": (540, 564), "s03a": (564, 1080), "s03b": (1080, 1597), "s04": (1597, 2160)}
Z_SHIFT, W, H, AZ = 5.23, 1920, 1200, 2048
np.set_printoptions(precision=2, suppress=True, linewidth=160)


# ---- reading ----------------------------------------------------------------------
def sensors(path):
    """Shipped intrinsics, LiDAR-to-camera in the pipeline's frame, picture and cloud of one frame."""
    o = json.loads(path.read_text(encoding="utf-8"))["openlabel"]
    T = np.array(o["coordinate_systems"][CAM]["pose_wrt_parent"]["matrix4x4"], float).reshape(4, 4)
    K = np.array(o["streams"][CAM]["stream_properties"]["intrinsics_pinhole"]["camera_matrix_3x4"], float).reshape(3, 4)[:, :3]
    p = next(iter(o["frames"].values()))["frame_properties"]; names = p["image_file_names"]
    names = json.loads(names.replace("'", '"')) if isinstance(names, str) else names
    T[:3, 3] -= Z_SHIFT * T[:3, 2]
    b = path.parents[2]
    return K, T, b / "images" / CAM / next(n for n in names if CAM in n), b / "point_clouds" / LID / p["point_cloud_file_name"]


def label_files(raw):
    """{frame number: label file}; files of frames before 540 are never opened."""
    out = {}
    for s, first in FIRST.items():
        f = sorted((Path(raw) / f"a9_dataset_r02_{s}/a9_dataset_r02_{s}/labels_point_clouds/{LID}").glob("*.json"))
        assert len(f) == LAST[s] - first, s
        out.update({first + i: p for i, p in enumerate(f) if first + i >= 540})
    return out


def cloud(job):
    path, dst = job; raw = sensors(path)[3].read_bytes(); k = raw.index(b"DATA ascii") + 10
    f = next(x for x in raw[:k].decode().splitlines() if x.startswith("FIELDS")).split()[1:]
    A = np.array(raw[k:].split(), dtype=np.float64).reshape(-1, len(f))
    P = A[:, [f.index(c) for c in ("x", "y", "z", "ring", "intensity")]]; P[:, 2] += Z_SHIFT
    np.save(dst, P.astype(np.float32))


def gray(path):
    return np.asarray(Image.open(sensors(path)[2]).convert("L"))


def cache(raw, work):
    files = label_files(raw); (work / "pc").mkdir(parents=True, exist_ok=True)
    jobs = [(files[i], work / f"pc/{i}.npy") for s in ("s03a", "s03b", "s04") for i in range(*PARTS[s], 3)]
    with ProcessPoolExecutor(12) as ex:
        list(ex.map(cloud, [j for j in jobs if not j[1].exists()], chunksize=8))
        for s, (lo, hi) in PARTS.items():        # cars disappear in the median; at night the mean keeps more signal
            ids = np.linspace(lo, hi - 1, min(120 if s == "s04" else 60, hi - lo)).astype(int)
            X = np.stack(list(ex.map(gray, [files[i] for i in ids], chunksize=4)))
            np.save(work / f"avg_{s}.npy", (X.mean(0) if s == "s04" else np.median(X, 0)).astype(np.float32))
    K, T = sensors(files[564])[:2]
    assert all(np.allclose(sensors(files[i])[j], (K, T)[j]) for i in (540, 1596, 1597, 2159) for j in (0, 1))
    np.savez(work / "shipped.npz", K=K, T=T); print(len(jobs), "clouds and", len(PARTS), "averaged pictures")


# ---- still points and still pictures ------------------------------------------------
def static(job):
    """Per beam the median return over the sweeps, so moving cars drop out; and beams whose neighbour lies 1.5 m farther."""
    work, s = job; o = []
    for i in range(*PARTS[s], 3):
        P = np.load(work / f"pc/{i}.npy"); az = np.arctan2(P[:, 1], P[:, 0]); r = np.hypot(np.hypot(P[:, 0], P[:, 1]), P[:, 2] - Z_SHIFT)
        o.append(np.c_[P[:, 3], np.round(az / (2 * np.pi) * AZ * 2), P[:, :3], P[:, 4], r][(np.abs(az - .69) < 1.) & (r > 5)])
    X = np.concatenate(o); key = X[:, 0].astype(int) * 20000 + X[:, 1].astype(int) + 10000
    q = np.lexsort((X[:, 6], key)); X, key = X[q], key[q]; _, st, n = np.unique(key, return_index=True, return_counts=True); S = []
    for a, c in zip(st, n):
        B = X[a:a + c]; m = B[c // 2]; near = np.abs(B[:, 6] - m[6]) < .15 + .003 * m[6]
        if c >= 6 and near.mean() >= .6:
            S.append(np.r_[m[:2], np.median(B[near][:, 2:7], 0)])
    S, E = np.array(S), []
    for r in np.unique(S[:, 0]):
        q = S[S[:, 0] == r]; q = q[np.argsort(q[:, 1])]; d, gap = np.diff(q[:, 6]), np.diff(q[:, 1])
        E += [np.r_[q[k if d[k] > 0 else k + 1], 1 if d[k] > 0 else -1] for k in np.where((np.abs(d) > 1.5) & (gap <= 4))[0]]
    np.savez(work / f"static_{s}.npz", S=S, E=np.array(E)); return f"{s}: {len(S)} still beams, {len(E)} silhouette points"


def flat(M, night):
    lo, hi = np.percentile(M, [.5, 99]); M = np.clip((M - lo) / (hi - lo), 0, 1) ** (.5 if night else 1)
    return cv2.GaussianBlur(cv2.createCLAHE(4., (12, 12)).apply((M * 255).astype(np.uint8)), (0, 0), 1.5).astype(np.float32)


def register(A, B, Hm, win=45):
    """Matched points of two averaged pictures: patches with a sharp correlation peak, searched around homography Hm."""
    for rad in (40, 20, 10, 8):
        w = cv2.warpPerspective(B, np.linalg.inv(Hm), (W, H)); P, Q = [], []
        for y in range(80, 1130, 30):
            for x in range(80, 1850, 30):
                t, s = A[y - win:y + win + 1, x - win:x + win + 1], w[max(0, y - win - rad):y + win + rad + 1, max(0, x - win - rad):x + win + rad + 1]
                if t.shape != (2 * win + 1,) * 2 or s.shape != (2 * (win + rad) + 1,) * 2 or t.std() < 12 or (s == 0).mean() > .05:
                    continue
                c = cv2.matchTemplate(s, t, cv2.TM_CCOEFF_NORMED); _, v, _, m = cv2.minMaxLoc(c)
                if v < .55 or min(m) < 2 or max(m) > 2 * rad - 2:
                    continue
                z = c[m[1] - 2:m[1] + 3, m[0] - 2:m[0] + 3]
                if min(v - z[2, 0], v - z[2, 4], v - z[0, 2], v - z[4, 2]) < .02:      # a straight edge slides along itself
                    continue
                q = Hm @ [x + m[0] - rad, y + m[1] - rad, 1.]; P.append((x, y)); Q.append(q[:2] / q[2])
        P, Q = np.float64(P), np.float64(Q); Hm, k = homography(P, Q)
    return P, Q, k, Hm


def homography(P, Q):
    Hm, k = cv2.findHomography(P, Q, cv2.USAC_MAGSAC, 3., maxIters=20000); return Hm, k.ravel() > 0


def moved(Hm, P):
    return cv2.perspectiveTransform(np.float64(P)[None], Hm)[0]


def blocks(P, a=320, b=240):
    return (P[:, 0] // a).astype(int) * 10 + (P[:, 1] // b).astype(int)


def pictures(work):
    I = {s: flat(np.load(work / f"avg_{s}.npy"), s == "s04") for s in PARTS}; I["s03"] = I["s03a"]
    grid = np.array([[x, y] for x in (0, 960, 1919) for y in (0, 600, 1199)], float)
    for a, b in (("s03", "s04"), ("s03", "s02"), ("s03", "s03b")):
        P, Q, k, Hm = max((register(I[a], I[b], np.array([[z, 0, W / 2 * (1 - z)], [0, z, H / 2 * (1 - z)], [0, 0, 1.]])) for z in ((1., 1.05) if b == "s04" else (1.,))),
                          key=lambda r: r[2].sum())
        g = blocks(P); out = np.concatenate([np.linalg.norm(moved(homography(P[g != u], Q[g != u])[0], P[g == u]) - Q[g == u], axis=1) for u in np.unique(g)])
        s = moved(Hm, grid) - grid
        print(f"{a} -> {b}: {len(P)} patches, {k.sum()} inliers over {np.ptp(P[k], 0)} px; left-out blocks: median {np.median(out):.2f} px, 90% {np.percentile(out, 90):.2f}; "
              f"scale at centre {np.sqrt(np.linalg.det(Hm[:2, :2])):.4f}; shift over the picture up to {np.abs(s).max():.1f} px\n   shifts (3 columns x 3 rows) {s.round(1).tolist()}")
        np.savez(work / f"reg_{a}{b}.npz", P=P, Q=Q, inlier=k, H=Hm)


# ---- the fit ------------------------------------------------------------------------
def proj(X, K, T):
    c = np.c_[X, np.ones(len(X))] @ T.T; q = c[:, :3] @ K.T
    return q[:, :2] / np.maximum(q[:, 2:], 1e-3), c[:, 2] > 1


MODELS = {"rot": (0, 0), "rot+f": (1, 0), "rot+fx,fy": (2, 0), "rot+shift": (0, 3), "rot+f+shift": (1, 3), "rot+fx,fy+shift": (2, 3)}
SOUTH1 = "rot+fx,fy"             # the model that was used for south1


def apply(q, K, T, model):
    """q: rotation in mrad (3), then the focal length (one value: percent from 1300 px; two: percent change of fx and fy), then a camera shift in cm."""
    nf, ns = MODELS[model]; k, t = K.copy(), T.copy(); f = q[3:3 + nf]
    if nf == 1:
        k[0, 0] = k[1, 1] = 1300 * (1 + f[0] / 100)
    elif nf == 2:
        k[0, 0] *= 1 + f[0] / 100; k[1, 1] *= 1 + f[1] / 100
    t[:3] = cv2.Rodrigues(np.asarray(q[:3], float) * 1e-3)[0] @ T[:3]
    if ns:
        t[:3, 3] -= t[:3, :3] @ (np.asarray(q[3 + nf:]) * .01)
    return k, t


def samp(L, uv):
    return cv2.remap(L, uv[:, 0].astype(np.float32)[None], uv[:, 1].astype(np.float32)[None], cv2.INTER_LINEAR, borderValue=0)[0]


class View:
    """Still points of one part of a recording, and the layers of its averaged picture."""
    def __init__(s, work, name):
        d = np.load(work / f"static_{name}.npz"); S, E = d["S"], d["E"]; M = np.load(work / f"avg_{name}.npy")
        lo, hi = np.percentile(M, [1, 99.5]); M = np.clip((M - lo) / (hi - lo), 0, 1) ** (.6 if name == "s04" else 1)
        w = np.zeros(len(S))                     # paint: intensity over the running median along its own ring
        for r in np.unique(S[:, 0]):
            k = np.where(S[:, 0] == r)[0]; k = k[np.argsort(S[k, 1])]; v = S[k, 5] * S[k, 6] / 30
            w[k] = np.clip(v / np.maximum([np.median(v[max(0, j - 20):j + 21]) for j in range(len(k))], 1e-3) - 1.15, 0, 2)
        k = (S[:, 6] < 60) & (S[:, 4] < 1.2); s.X, s.w, s.r = S[k, 2:5], w[k], S[k, 6]
        az = np.arctan2(E[:, 3], E[:, 2]) + E[:, -1] * np.pi / AZ; r = np.hypot(E[:, 2], E[:, 3])
        s.E, s.side = np.c_[r * np.cos(az), r * np.sin(az), E[:, 4]], E[:, -1]
        hp = M - cv2.medianBlur((M * 255).astype(np.uint8), 61) / 255.; s.paint = np.clip(hp - .08, 0, .4).astype(np.float32)
        g = np.abs(cv2.Sobel(cv2.GaussianBlur(M.astype(np.float32), (0, 0), 1.2), cv2.CV_32F, 1, 0)); s.grad = np.minimum(g / (cv2.GaussianBlur(g, (0, 0), 25) + .02), 6)
        s.lay = {(n, z): cv2.GaussianBlur(getattr(s, n), (0, 0), z) for n, z in (("paint", 1.5), ("paint", 2.), ("grad", 1.2), ("grad", 2.))}


def paint_tiles(V, K, T, R, step, half, sig, least=.45, clear=.06):
    """For each picture tile the shift that best lays the LiDAR's paint on the picture's paint: rows u, v, du, dv, range, X, weight matrix."""
    uv, ok = proj(V.X, K, T); L = V.lay["paint", sig]; g = np.arange(-R, R + 1); out = []
    for y in range(80, H, step):
        for x in range(60, W, step):
            m = ok & (np.abs(uv[:, 0] - x) < half) & (np.abs(uv[:, 1] - y) < half * .8); w = V.w[m]; p = w > .2
            if m.sum() < 30 or p.sum() < 6:
                continue
            c = w - w.mean(); C = np.zeros((2 * R + 1,) * 2)
            for a, dy in enumerate(g):
                v = np.stack([samp(L, uv[m] + [dx, dy]) for dx in g]); v = v - v.mean(1, keepdims=True); C[a] = v @ c / (np.sqrt((v ** 2).sum(1) * (c ** 2).sum()) + 1e-6)
            a, b = np.unravel_index(C.argmax(), C.shape); far = C.copy(); far[max(0, a - 8):a + 9, max(0, b - 8):b + 9] = -1
            if not (2 < a < 2 * R - 2 and 2 < b < 2 * R - 2) or C[a, b] < least or far.max() > C[a, b] - clear:
                continue
            yy, xx = np.mgrid[-2:3, -2:3]; A = np.c_[np.ones(25), xx.ravel(), yy.ravel(), xx.ravel() ** 2 / 2, xx.ravel() * yy.ravel(), yy.ravel() ** 2 / 2]
            z = np.linalg.lstsq(A, C[a - 2:a + 3, b - 2:b + 3].ravel(), rcond=None)[0]; I = -np.array([[z[3], z[4]], [z[4], z[5]]])
            e, U = np.linalg.eigh(I); e = np.sqrt(np.clip(e / np.abs(e).max(), .05, 1))     # along a stripe the match is loose
            Xp = V.X[m][p].mean(0); out.append((proj(Xp[None], K, T)[0][0], np.array([b - R, a - R], float), np.hypot(*Xp[:2]), Xp, (e * U).T))
    return out


def left(cal, tiles):
    """Pixel error of a calibration on the measured tiles, along the two axes of each tile's peak."""
    if not tiles:
        return np.zeros((0, 2))
    a = proj(np.array([t[3] for t in tiles]), *cal)[0]
    return np.array([t[4] @ (p - t[0] - t[1]) for p, t in zip(a, tiles)])


def solve(tiles, K0, T0, model):
    s = np.r_[[20.] * 3, [5.] * MODELS[model][0], [10.] * MODELS[model][1]]                # weak priors: mrad, percent, cm
    return least_squares(lambda p: np.r_[left(apply(p, K0, T0, model), tiles).ravel() / 1.5, p / s], np.zeros(len(s)), loss="soft_l1", x_scale=s / 5).x


def uprights(V, K, T, r=20):
    """Poles, signs and trunks seen by the LiDAR from both sides: the sideways shift at which both sides meet picture edges."""
    g = np.arange(-r, r + 1, .5); uv, ok = proj(V.E, K, T); L = V.lay["grad", 1.2]; done = np.zeros(len(uv), bool); out = []
    for i in np.argsort(uv[:, 1]):
        if done[i] or not ok[i] or not (25 < uv[i, 0] < W - 25 and 3 < uv[i, 1] < H - 10):
            continue
        m = ok & (np.hypot(*(V.E[:, :2] - V.E[i, :2]).T) < .9) & (uv[:, 1] > 3) & (uv[:, 1] < H - 5) & (uv[:, 0] > 25) & (uv[:, 0] < W - 25); done |= m
        a, b = m & (V.side < 0), m & (V.side > 0)
        if min(a.sum(), b.sum()) < 4 or np.ptp(V.E[m][:, 2]) < 1.2:
            continue
        c = np.minimum(*(np.array([np.median(samp(L, uv[k] + [dx, 0])) for dx in g]) for k in (a, b))); j = c.argmax(); far = c.copy(); far[max(0, j - 8):j + 9] = -1
        if 2 < j < len(g) - 3 and c[j] > 1.3 and far.max() < .8 * c[j]:
            out.append((*uv[m].mean(0), np.hypot(*V.E[m][:, :2].mean(0)), g[j]))
    return np.array(out).reshape(-1, 4)


def edge_score(V, K, T):
    """How much sharper the picture is at LiDAR silhouettes than elsewhere, in standard deviations."""
    uv, ok = proj(V.E, K, T); i = ok & (uv[:, 0] > 5) & (uv[:, 0] < W - 6) & (uv[:, 1] > 5) & (uv[:, 1] < H - 6); G = V.lay["grad", 2.]
    return float((samp(G, uv)[i].mean() - G.mean()) / G.std())


def night_pose(Hm, K, T):
    """The same camera centre behind the homography: new intrinsics and a rotation."""
    k, R = rq(Hm @ K); s = np.diag(np.sign(np.diag(k))); k, R = k @ s, s @ R; t = T.copy(); t[:3] = R @ T[:3]; return k / k[2, 2], t


def med(e):
    e = np.linalg.norm(e, axis=1); return f"{np.median(e):.2f} px (90% {np.percentile(e, 90):.1f}, n {len(e)})" if len(e) else "none"


def one_view(job):
    """Tiles of one part, first from the shipped calibration with a wide search, then from cal with a narrow one."""
    work, name, wide, cal = job; V = View(work, name)
    return paint_tiles(V, *cal, 44, 110, 110, 2.) if wide else paint_tiles(V, *cal, 14, 70, 80, 1.5, .55)


def edges(job):
    work, part, name, c = job; V = View(work, part); u = uprights(V, *c); g = range(-12, 13, 2)
    s = [edge_score(V, c[0] + np.array([[0, 0, x], [0, 0, 0], [0, 0, 0]]), c[1]) for x in g]
    return (f"  {part} {name:7s}: depth-edge score {edge_score(V, *c):.2f}, best {max(s):.2f} when moved {g[int(np.argmax(s))]:+d} px sideways; "
            f"{len(u)} uprights, median |sideways| {np.median(np.abs(u[:, 3])) if len(u) else np.nan:.1f} px")


def night_paint(job):
    """Paint tiles on the night picture. own: the night's sweeps. scrambled: their brightness slid along each ring, so every tile is a false match.
    dry day: points of the day half the fit never saw. dry day, moved: the same after the day-night LiDAR motion, measured on still surfaces."""
    work, kind, seed, c, M = job; V = View(work, "s04")
    if kind == "scrambled":
        S = np.load(work / "static_s04.npz")["S"]; S = S[(S[:, 6] < 60) & (S[:, 4] < 1.2)]; rng = np.random.default_rng(seed)
        for r in np.unique(S[:, 0]):
            i = np.where(S[:, 0] == r)[0]; i = i[np.argsort(S[i, 1])]; V.w[i] = np.roll(V.w[i], rng.integers(len(i) // 4, 3 * len(i) // 4 + 1))
    if kind.startswith("dry"):
        D = View(work, "s03b"); V.w = D.w; V.X = (D.X - M[:3, 3]) @ M[:3, :3] if kind.endswith("moved") else D.X
    t = paint_tiles(V, *c, 20, 70, 100, 2.); return f"  night paint, {kind} {seed}: {med(np.array([x[4] @ x[1] for x in t]).reshape(-1, 2))}"


def lidar_motion(work):
    """Rigid motion that lays the night's still surfaces on the day's (point to plane)."""
    A, B = (np.load(work / f"static_{p}.npz")["S"][:, 2:5] for p in ("s03b", "s04")); tree = cKDTree(A); d, i = tree.query(A, 10)
    Q = A[i] - A[i].mean(1, keepdims=True); w, U = np.linalg.eigh(np.einsum("nki,nkj->nij", Q, Q)); N, flat_ = U[:, :, 0], (d[:, -1] < 2) & (w[:, 0] < .03 * w[:, 1]); p = np.zeros(6)
    for rad in (1.5, .8, .4, .25):
        d, i = tree.query(B @ cv2.Rodrigues(p[:3])[0].T + p[3:]); k = (d < rad) & flat_[i]
        p = least_squares(lambda q: np.einsum("ni,ni->n", B[k] @ cv2.Rodrigues(q[:3])[0].T + q[3:] - A[i[k]], N[i[k]]) / .03, p, loss="soft_l1").x
    print(f"LiDAR, night to day: turned {1e3 * p[:3]} mrad, shifted {100 * p[3:]} cm"); M = np.eye(4); M[:3, :3] = cv2.Rodrigues(p[:3])[0]; M[:3, 3] = p[3:]; return M


def fit(work):
    d = np.load(work / "shipped.npz"); K0, T0 = d["K"], d["T"]; pos = lambda t: blocks(np.array([x[0] for x in t])); err = {}
    with ProcessPoolExecutor(10) as ex:
        A0, B0 = ex.map(one_view, [(work, s, True, (K0, T0)) for s in ("s03a", "s03b")]); start = apply(solve(A0, K0, T0, SOUTH1), K0, T0, SOUTH1)
        A, B = ex.map(one_view, [(work, s, False, start) for s in ("s03a", "s03b")])
        print("DAY paint of the second half on image blocks left out of the fit; the fit uses the first half only")
        print(f"  shipped          narrow search {med(left((K0, T0), B))} | wide search {med(left((K0, T0), B0))}")
        for m in MODELS:
            e = [np.concatenate([left(apply(solve([x for x, k in zip(A, pos(A)) if k != u], K0, T0, m), K0, T0, m), [x for x, k in zip(t, pos(t)) if k == u]) for u in np.unique(pos(t))]) for t in (B, B0)]
            err[m] = np.median(np.linalg.norm(e[0], axis=1)); print(f"  {m:16s} narrow search {med(e[0])} | wide search {med(e[1])}")
        # the smallest error wins; within 0.1 px of it, square pixels win, because the sensor has them
        near = [m for m in sorted(err, key=err.get) if err[m] <= min(err.values()) + .1]; best = next((m for m in near if MODELS[m][0] == 1), near[0])
        q = solve(A, K0, T0, best); day = apply(q, K0, T0, best); Hm = np.load(work / "reg_s03s04.npz")["H"]; night = night_pose(Hm, *day)
        print(f"chosen: {best}, {q}")
        print(*ex.map(edges, [(work, p, n, c) for p, new in (("s03a", day), ("s03b", day), ("s04", night)) for n, c in (("shipped", (K0, T0)), ("new", new))]), sep="\n")
        M = lidar_motion(work)
        print(*ex.map(night_paint, [(work, k, s, night, M) for k, s in [("own", 0), ("dry day", 0), ("dry day, moved", 0)] + [("scrambled", s) for s in range(1, 9)]]), sep="\n")
    row = lambda c: dict(K=c[0].tolist(), l2c=c[1].tolist())
    json.dump({"s02": row(day), "s03": row(day), "s04": row(night)}, open(work / "calib_south2.json", "w"))
    print("K day", day[0].tolist(), "\nK night", night[0].tolist())


def self_test():
    """A known homography, and a known rotation and focal change, must come back from exact matches."""
    rng = np.random.default_rng(0); K = np.array([[1296., 0, 957], [0, 1338, 605], [0, 0, 1]]); T = np.eye(4); T[:3, :3] = [[.64, -.77, 0], [-.27, -.22, -.94], [.72, .6, -.35]]
    T[:3, :3] = np.linalg.svd(T[:3, :3])[0] @ np.linalg.svd(T[:3, :3])[2]; T[:3, 3] = [2, 6, .3]
    c = np.c_[rng.uniform(-12, 12, 60), rng.uniform(-6, 6, 60), rng.uniform(20, 50, 60)]; X = (c - T[:3, 3]) @ T[:3, :3]
    for m, q in (("rot+f", np.array([4., -3, 2, 1.5])), (SOUTH1, np.array([4., -3, 2, 1.5, -2]))):
        a, b = proj(X, K, T)[0], proj(X, *apply(q, K, T, m))[0]; got = solve([(p, r - p, 0, x, np.eye(2)) for p, r, x in zip(a, b, X)], K, T, m)
        assert np.abs(got - q).max() < .15, (m, got)
    Hm = np.array([[1.06, .002, -50], [-.001, 1.05, -30], [1e-6, 2e-6, 1]]); k, t = night_pose(Hm, K, T)
    assert np.abs(proj(X, k, t)[0] - moved(Hm, a)).max() < 1e-6 and abs(np.linalg.det(t[:3, :3]) - 1) < 1e-9; print("self-test ok")


if __name__ == "__main__":
    what, raw, work = sys.argv[1], sys.argv[2], Path(sys.argv[3])
    if what == "test":
        self_test()
    elif what == "cache":
        cache(raw, work)
    elif what == "static":
        with ProcessPoolExecutor(4) as ex:
            f = ex.map(static, [(work, s) for s in ("s03a", "s03b", "s04")]); pictures(work); print(*f, sep="\n")
    else:
        fit(work)

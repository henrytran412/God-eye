"""Do two LiDARs agree, and did a LiDAR move between recordings? Still points only, no labels.

The measure is that of align_lidars.py: the gap between two still clouds along the surface normal, by distance.

  python lidars.py <RESOLVE folder>     -> work/lidars.json
"""
import json
import os
os.environ.setdefault("OMP_NUM_THREADS", "1")
import sys
from concurrent.futures import ProcessPoolExecutor

import numpy as np
from scipy.spatial import cKDTree
from scipy.spatial.transform import Rotation

from data import at

REF = "rosbag2_2025_10_17-09_29_02"
CENTRE = np.array([-22.0, 0.0])                    # middle of the junction


def surfaces(p, eye):
    """Normals turned towards the LiDAR at eye, and which points lie on a locally flat surface."""
    d, j = cKDTree(p).query(p, 10); q = p[j] - p[j].mean(1, keepdims=True); w, v = np.linalg.eigh(np.einsum("nki,nkj->nij", q, q))
    n = v[:, :, 0]; n *= np.sign(((eye - p) * n).sum(1) + 1e-12)[:, None]
    return n, (d[:, -1] < 1.2) & (w[:, 0] < 0.02 * w[:, 1])


def load(root, r, lidar):
    p = np.load(at(root).work / "still" / f"{r}_{lidar}.npz")["p"].astype(float); return p[np.hypot(*(p[:, :2] - CENTRE).T) < 70]


def gaps(src, tgt, S, T=np.eye(4), reach=0.5):
    """src: points and normals. Two LiDARs 44 m apart see opposite sides of a pole, so both surfaces must face the same way."""
    tree, n, flat = S; src, m = src; q = src @ T[:3, :3].T + T[:3, 3]; d, j = tree.query(q, distance_upper_bound=reach); k = np.isfinite(d); k[k] = flat[j[k]]
    k[k] = (m[k] * n[j[k]]).sum(1) > 0.8
    return q[k], n[j[k]], ((q[k] - tgt[j[k]]) * n[j[k]]).sum(1)


def fit(src, tgt, S, T=np.eye(4)):
    """Small rigid motion of src that closes the gaps; steep surfaces get the same total weight as the road."""
    for reach in [1.0] * 8 + [0.5] * 12 + [0.3] * 12:
        q, n, e = gaps(src, tgt, S, T, reach); up = abs(n[:, 2]) > 0.8; w = 1 / (1 + (e / 0.04) ** 2); w[up] *= max((~up).sum(), 1) / max(up.sum(), 1)
        A = np.c_[np.cross(q, n), n]; x = np.linalg.lstsq(A.T @ (A * w[:, None]) + 1e-9 * np.eye(6), -A.T @ (w * e), rcond=None)[0]
        M = np.eye(4); M[:3, :3], M[:3, 3] = Rotation.from_rotvec(x[:3]).as_matrix(), x[3:]; T = M @ T
    return T


def table(src, tgt, S, T=np.eye(4)):
    """Median gap in cm, by distance from the middle of the junction, road and walls apart."""
    q, n, e = gaps(src, tgt, S, T, 1.5); up, far = abs(n[:, 2]) > 0.8, np.hypot(*(q[:, :2] - CENTRE).T)
    return {f"{lo}-{hi} m {name}": (round(100 * float(np.median(abs(e[m]))), 1), int(m.sum())) for lo, hi in ((0, 20), (20, 40), (40, 60)) for name, u in (("road", up), ("walls", ~up)) if (m := u & (far >= lo) & (far < hi)).sum() > 30}


def motion(T):
    """How far the transform moves points 25 m around the junction: median over a ring at road height, cm; and degrees."""
    a = np.linspace(0, 2 * np.pi, 16, endpoint=False); p = np.c_[CENTRE[0] + 25 * np.cos(a), 25 * np.sin(a), np.full(16, -5.5)]
    return round(100 * float(np.median(np.linalg.norm(p @ T[:3, :3].T + T[:3, 3] - p, axis=1))), 1), round(float(np.degrees(np.linalg.norm(Rotation.from_matrix(T[:3, :3]).as_rotvec()))), 3)


def one(job):
    root, r = job; D = at(root); out = {}; M = {x: np.array(D.state(x)["t128_128b_matrix"]) for x in (r, REF)}; EYE = {"b": np.zeros(3), "": M[r][:3, 3]}
    P = {l: load(root, r, l) for l in ("ouster128b", "ouster128", "ouster64b", "ouster64")}; N = {l: surfaces(p, EYE["b" if l[-1] == "b" else ""]) for l, p in P.items()}
    def pair(p, n, flat, tgt, S, name):
        a, b = ((p[i::2][flat[i::2]], n[i::2][flat[i::2]]) for i in (0, 1)); T = fit(a, tgt, S); out[name] = dict(T=T.tolist(), move=motion(T), shipped=table(b, tgt, S), fitted=table(b, tgt, S, T))
    for a, b in (("ouster128", "ouster128b"), ("ouster64", "ouster64b"), ("ouster64b", "ouster128b"), ("ouster64", "ouster128")): pair(P[a], *N[a], P[b], (cKDTree(P[b]), *N[b]), f"{a} on {b}")
    for l in ("ouster128b", "ouster128"):              # against the same LiDAR in the reference recording; the hand-changed matrix of 128 is undone
        A = np.eye(4) if l[-1] == "b" else M[REF] @ np.linalg.inv(M[r]); p = load(root, REF, l); e = EYE["b"] if l[-1] == "b" else M[REF][:3, 3]
        pair(P[l] @ A[:3, :3].T + A[:3, 3], N[l][0] @ A[:3, :3].T, N[l][1], p, (cKDTree(p), *surfaces(p, e)), f"{l} since the reference")
    return r, out


if __name__ == "__main__":
    rng = np.random.default_rng(0); a = rng.uniform(-20, 20, (9000, 3)); a[:3000, 2] = a[3000:6000, 0] = a[6000:, 1] = 0          # self-check: a known motion of three planes comes back
    K = np.eye(4); K[:3, :3], K[:3, 3] = Rotation.from_rotvec([0.004, -0.005, 0.01]).as_matrix(), [0.1, -0.1, 0.08]
    S = (cKDTree(a), *surfaces(a, np.array([50, 50, 50.0])))
    assert np.abs(fit(((a - K[:3, 3]) @ K[:3, :3], S[1] @ K[:3, :3]), a, S) - K).max() < 0.01
    root = sys.argv[1]; D = at(root); C = json.load(open(D.work / "catalogue.json")); R = [c["name"] for c in C]; R = R if len(sys.argv) < 3 else sys.argv[2].split(",")
    with ProcessPoolExecutor(4 if len(R) > 3 else 1) as ex: out = dict(ex.map(one, [(root, r) for r in R], chunksize=2))
    json.dump(out, open(D.work / "lidars.json", "w")) if len(R) > 3 else [print(r[8:], k, v["move"], "\n    shipped", v["shipped"], "\n    fitted ", v["fitted"]) for r, o in out.items() for k, v in o.items()]

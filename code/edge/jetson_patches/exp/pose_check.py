"""Did the LiDAR move between two recordings? Label-free, from fixed structures above the road.

Aligns s04's static points higher than 3.5 m above the sensor frame's road level to s03's by
point-to-plane ICP (six degrees of freedom), and reports the shift it would cause at the
road 30 m away. Near zero means one recording's road map is valid for the other.
"""
import argparse
import pickle

import numpy as np
from scipy.spatial import cKDTree

import propose as R

ap = argparse.ArgumentParser(); ap.add_argument("config"); ap.add_argument("--bg", required=True)
a = ap.parse_args()
_, R.ds = R.dev.dev_dataset(a.config); R.bg = pickle.load(open(a.bg, "rb"))


def structure(frames, zlo):
    P = np.concatenate([(lambda Q, i: Q[R.background(Q, i) & (Q[:, 2] > zlo) & (np.hypot(Q[:, 0], Q[:, 1]) < 70)])(R.load(i)[0], i)
                        for i in frames])
    return P[np.unique(np.floor(P / 0.1).astype(int), axis=0, return_index=True)[1]]


for zlo in (2.0, 3.5):
    A = structure(range(40, 1057, 85), zlo); B = structure(range(1070, 1620, 45), zlo); C = structure(range(80, 1057, 85), zlo)
    tree = cKDTree(A); nb = tree.query(A, k=12)[1]
    Q = A[nb] - A[nb].mean(1, keepdims=True); w, v = np.linalg.eigh(np.einsum("nki,nkj->nij", Q, Q))
    N, flat = v[:, :, 0], w[:, 0] < 0.05 * w[:, 1]
    for name, S in (("s03 against itself (other sweeps)", C), ("s04 against s03", B)):
        T = np.eye(4)
        for it in range(40):
            X = S @ T[:3, :3].T + T[:3, 3]; d, j = tree.query(X, distance_upper_bound=max(1.0 * 0.85 ** it, 0.15))
            k = np.isfinite(d); k[k] &= flat[j[k]]
            n, p = N[j[k]], X[k]; r = ((A[j[k]] - p) * n).sum(1)
            x = np.linalg.lstsq(np.c_[np.cross(p, n), n], r, rcond=None)[0]
            a1, a2, a3 = x[:3]; dR = np.array([[1, -a3, a2], [a3, 1, -a1], [-a2, a1, 1]]); u, _, vt = np.linalg.svd(dR)
            D = np.eye(4); D[:3, :3], D[:3, 3] = u @ vt, x[3:]; T = D @ T
        road = np.array([[30, -10, 0], [30, 10, 0], [50, 0, 0.]]); mv = road @ T[:3, :3].T + T[:3, 3] - road
        print(f"POSE z>{zlo} {name}: {k.sum()} of {len(S)} points matched, residual {np.median(np.abs(r)):.3f} m; "
              f"road points at (30,-10) (30,10) (50,0) would move by dz {mv[:, 2].round(3).tolist()}, "
              f"dxy {np.hypot(mv[:, 0], mv[:, 1]).round(3).tolist()} m")
K = [np.asarray(R.ds.load_lidar2camera_mat(R.ds.infos[i]["lidar_infos"]["LIDAR_TOP"]["filename"], R.ds.data_root)) for i in (10, 500, 1300)]
print("POSE calibration s02/s03/s04 identical:", [bool(np.allclose(K[1], k, atol=1e-6)) for k in K],
      "max difference", float(np.abs(K[1] - K[2]).max()))

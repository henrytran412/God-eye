"""Rigid transform north LiDAR -> south LiDAR from the still background. No labels are read.

Development recordings s03 and s04 only. Odd sampled sweeps fit the transform, even ones test it. The start pose
is the shipped calibration (north -> camera south1 -> south). The two recordings are 19 days apart, so their
transforms agreeing is an independent check.

  python code/edge/align_lidars.py raw/dataset/TUMTraf out.json
"""
import json
import pathlib
import sys
from concurrent.futures import ProcessPoolExecutor

import numpy as np
from scipy.spatial import cKDTree
from scipy.spatial.transform import Rotation

SOUTH, NORTH, CAM = "s110_lidar_ouster_south", "s110_lidar_ouster_north", "s110_camera_basler_south1_8mm"
VOX, SWEEPS, OFTEN = 0.2, 280, 0.3  # a wet road returns only some of the beams, so 30% is enough


def cloud(path, cols=3):
    raw = pathlib.Path(path).read_bytes()
    i = raw.index(b"DATA ascii") + 11
    n = len(next(x for x in raw[:i].split(b"\n") if x.startswith(b"FIELDS")).split()) - 1
    p = np.array(raw[i:].split(), dtype=np.float64).reshape(-1, n)[:, :cols]
    r = np.linalg.norm(p[:, :3], axis=1)
    return p[(r > 3) & (r < 90)]


def still(sweeps):
    """Mean point of every voxel that is occupied in at least OFTEN of the sweeps."""
    pts = np.concatenate(sweeps)
    sid = np.repeat(np.arange(len(sweeps)), [len(s) for s in sweeps])
    _, inv = np.unique(np.floor(pts / VOX).astype(np.int64), axis=0, return_inverse=True)
    inv = inv.ravel()
    m = inv.max() + 1
    seen = np.bincount(np.unique(inv * len(sweeps) + sid) // len(sweeps), minlength=m)
    mean = np.stack([np.bincount(inv, pts[:, k], m) for k in range(3)], 1) / np.bincount(inv, minlength=m)[:, None]
    return mean[seen >= OFTEN * len(sweeps)]


def surfaces(p):
    """Normals, and which points lie on a locally flat surface."""
    d, j = cKDTree(p).query(p, 12)
    q = p[j] - p[j].mean(1, keepdims=True)
    w, v = np.linalg.eigh(np.einsum("nki,nkj->nij", q, q))
    return v[:, :, 0], (d[:, -1] < 1.5) & (w[:, 0] < 0.02 * w[:, 1])


def pairs(T, src, tgt, tree, nrm, flat, radius):
    q = src @ T[:3, :3].T + T[:3, 3]
    d, j = tree.query(q, distance_upper_bound=radius)
    ok = np.isfinite(d)
    ok[ok] = flat[j[ok]]
    return q[ok], tgt[j[ok]], nrm[j[ok]]


def fit(T, src, tgt):
    tree, (nrm, flat) = cKDTree(tgt), surfaces(tgt)
    for radius in [2.0] * 10 + [1.0] * 15 + [0.5] * 25 + [0.3] * 30:
        q, t, n = pairs(T, src, tgt, tree, nrm, flat, radius)
        e = ((q - t) * n).sum(1)
        w = 1 / (1 + (e / 0.05) ** 2)
        up = np.abs(n[:, 2]) > 0.8  # road and walls get the same total say
        w[up] /= w[up].sum()
        w[~up] /= w[~up].sum()
        A = np.hstack([np.cross(q, n), n])
        x = np.linalg.solve(A.T @ (A * w[:, None]) + 1e-9 * np.eye(6), -A.T @ (w * e))
        S = np.eye(4)
        S[:3, :3], S[:3, 3] = Rotation.from_rotvec(x[:3]).as_matrix(), x[3:]
        T = S @ T
    return T


def test(T, src, tgt):
    """Gap along the surface normal, in cm, by distance from the south LiDAR. Matches up to 1.5 m count, so poor
    ones show. Road tests height and tilt; only walls test sideways shifts, and there are few beyond 40 m."""
    q, t, n = pairs(T, src, tgt, cKDTree(tgt), *surfaces(tgt), 1.5)
    e, up, far = np.abs(((q - t) * n).sum(1)), np.abs(n[:, 2]) > 0.8, np.hypot(q[:, 0], q[:, 1])
    out = []
    for lo, hi in ((0, 20), (20, 40), (40, 60)):
        for k, m in (("road", up), ("walls", ~up)):
            m = m & (far >= lo) & (far < hi)
            if m.sum() > 9:
                out.append(f"{lo}-{hi} m {k} {100 * np.median(e[m]):.1f} (n {m.sum()})")
    return ", ".join(out)


def main(root, out):
    rng = np.random.default_rng(0)  # self-check: a known small motion of three planes is recovered
    a = rng.uniform(0, 20, (9000, 3))
    a[:3000, 2] = a[3000:6000, 0] = a[6000:, 1] = 0
    K = np.eye(4)
    K[:3, :3], K[:3, 3] = Rotation.from_rotvec([0.01, -0.01, 0.02]).as_matrix(), [0.2, -0.1, 0.1]
    assert np.abs(fit(np.eye(4), (a - K[:3, 3]) @ K[:3, :3], a) - K).max() < 0.01

    res, data = {}, {}
    for seq in ("s03", "s04"):
        b = pathlib.Path(root) / f"a9_dataset_r02_{seq}" / f"a9_dataset_r02_{seq}"
        S, N = (sorted((b / "point_clouds" / x).glob("*.pcd")) for x in (SOUTH, NORTH))  # by name, not by time: some files are 1 ns apart, which a float cannot hold, and then the disk's order decided
        k = np.linspace(0, min(len(S), len(N)) - 1, SWEEPS).astype(int)
        with ProcessPoolExecutor(8) as ex:
            s, n = (list(ex.map(cloud, [f[i] for i in k], chunksize=8)) for f in (S, N))
        cam = []
        for x in (SOUTH, NORTH):
            d = json.loads(next((b / "labels_point_clouds" / x).glob("*.json")).read_text())["openlabel"]
            cam.append(np.array(d["coordinate_systems"][CAM]["pose_wrt_parent"]["matrix4x4"], float).reshape(4, 4))
        T0 = np.linalg.inv(cam[0]) @ cam[1]
        data[seq] = still(n[0::2]), still(s[0::2])
        T = fit(T0, still(n[1::2]), still(s[1::2]))
        res[seq] = T
        print(f"{seq}: still points north {len(data[seq][0])}, south {len(data[seq][1])}  [median gap in cm]")
        print("  shipped", test(T0, *data[seq]), "\n  fitted ", test(T, *data[seq]))
    D = np.linalg.inv(res["s03"]) @ res["s04"]
    far = np.array([[40, 0, -7, 1.]])
    print(f"s03 against s04: {np.degrees(np.linalg.norm(Rotation.from_matrix(D[:3, :3]).as_rotvec())):.3f} deg, "
          f"{100 * np.linalg.norm((far @ D.T - far)[0, :3]):.1f} cm at 40 m")
    for a, b in (("s03", "s04"), ("s04", "s03")):
        print(f"  {a}'s transform tested on {b}:", test(res[a], *data[b]))
    pathlib.Path(out).write_text(json.dumps({k: v.tolist() for k, v in res.items()}, indent=1))


if __name__ == "__main__":
    main(*sys.argv[1:3])

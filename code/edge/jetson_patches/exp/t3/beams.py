"""T3 step 1: every sweep as a range image in the LiDAR's own beams (64 rings x 2048 columns).

Development recordings s03, s04 and the last 24 sweeps of s02 only. Row i of every array is frame FIRST[seq] + i,
for the north LiDAR too: each south sweep takes the north sweep nearest in time, as in code/edge/north_points.py.

  python beams.py <raw/dataset/TUMTraf> <cache dir>
"""
import pathlib
import sys
from concurrent.futures import ProcessPoolExecutor

import numpy as np

SEQ = {"s02": (540, 564), "s03": (564, 1597), "s04": (1597, 2160)}
LIDARS, RINGS, COLS, UNIT = ("south", "north"), 64, 2048, 0.002    # uint16 steps of 2 mm reach 131 m
stamp = lambda p: int(p.name[:10]) + int(p.name[11:20]) * 1e-9


def read(path):
    raw = pathlib.Path(path).read_bytes()
    i = raw.index(b"DATA ascii") + 11
    F = next(x for x in raw[:i].split(b"\n") if x.startswith(b"FIELDS")).split()[1:]
    a = np.array(raw[i:].split(), dtype=np.float64).reshape(-1, len(F))
    return a[:, :3], a[:, F.index(b"ring")].astype(int)


def files(root, seq, lidar):
    b = pathlib.Path(root) / f"a9_dataset_r02_{seq}" / f"a9_dataset_r02_{seq}" / "point_clouds"
    S, N = (sorted((b / f"s110_lidar_ouster_{x}").glob("*.pcd"), key=stamp) for x in LIDARS)
    n = SEQ[seq][1] - SEQ[seq][0]
    S = S[-n:]                                    # s02 before frame 540 stays closed
    t = np.array([stamp(p) for p in S]); u = np.array([stamp(p) for p in N])
    return (S if lidar == "south" else [N[np.abs(u - x).argmin()] for x in t]), t


def phase(job):
    p, r = read(job)
    k = np.linalg.norm(p, axis=1) > 3
    return np.bincount(r[k], np.cos(q := np.arctan2(p[k, 1], p[k, 0]) * COLS), RINGS) + 1j * np.bincount(r[k], np.sin(q), RINGS)


def one(job):
    """Range image, and the sum of unit directions per beam."""
    path, ph = job
    p, r = read(path)
    d = np.linalg.norm(p, axis=1); k = (d > 3) & (d < 90); p, r, d = p[k], r[k], d[k]
    c = np.round(np.arctan2(p[:, 1], p[:, 0]) * COLS / (2 * np.pi) - ph[r]).astype(int) % COLS
    o = np.argsort(-d)                            # two returns in one cell: the nearer one is written last
    img = np.zeros((RINGS, COLS), np.uint16); img[r[o], c[o]] = np.round(d[o] / UNIT)
    return img, r * COLS + c, (p / d[:, None]).astype(np.float32), len(d) - (img > 0).sum()


def main(root, out):
    out = pathlib.Path(out)
    with ProcessPoolExecutor(20) as ex:
        for lidar in LIDARS:
            for seq in SEQ:
                F, t = files(root, seq, lidar)
                assert len(F) == SEQ[seq][1] - SEQ[seq][0]
                ph = np.angle(sum(ex.map(phase, F[:: max(1, len(F) // 20)]))) / (2 * np.pi)
                R = np.zeros((len(F), RINGS, COLS), np.uint16); D = np.zeros((RINGS * COLS, 3)); n = np.zeros(RINGS * COLS); lost = 0
                for i, (img, c, u, m) in enumerate(ex.map(one, [(f, ph) for f in F], chunksize=8)):
                    R[i] = img; lost += m; n += np.bincount(c, minlength=len(n))
                    for k in range(3): D[:, k] += np.bincount(c, u[:, k], len(n))
                D[n > 0] /= np.linalg.norm(D[n > 0], axis=1, keepdims=True)
                D = D.reshape(RINGS, COLS, 3)
                for r in range(RINGS):            # a beam that never returned: its ring neighbours give its direction
                    k = np.flatnonzero(n[r * COLS:(r + 1) * COLS])
                    el = np.interp(np.arange(COLS), k, np.arcsin(D[r, k, 2]), period=COLS)
                    az = (np.arange(COLS) + ph[r]) * 2 * np.pi / COLS
                    miss = np.setdiff1d(np.arange(COLS), k)
                    D[r, miss] = np.c_[np.cos(el) * np.cos(az), np.cos(el) * np.sin(az), np.sin(el)][miss]
                np.save(out / f"{seq}_{lidar}_range.npy", R); np.save(out / f"{seq}_{lidar}_dir.npy", D.astype(np.float32)); np.save(out / f"{seq}_{lidar}_time.npy", t)
                p, _ = read(F[len(F) // 2]); d = np.linalg.norm(p, axis=1); p = p[(d > 3) & (d < 90)]
                q = (R[len(F) // 2][..., None] * UNIT * D).reshape(-1, 3); q = q[(q != 0).any(1)]
                from scipy.spatial import cKDTree
                e = cKDTree(q).query(p)[0]
                print(f"{seq} {lidar}: {len(F)} sweeps, {t[-1]-t[0]:.1f} s, {(R > 0).mean() * RINGS * COLS:.0f} returns a sweep, {lost / len(F):.1f} doubled cells, "
                      f"{(n == 0).sum()} beams never return, rebuilt points off by median {np.median(e):.3f} m, 99% {np.quantile(e, .99):.3f} m", flush=True)


if __name__ == "__main__":
    main(*sys.argv[1:3])

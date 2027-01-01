"""The automatic set-up of the site from unlabelled recordings, in one file per recording. Run after still, moved, lidars,
paint, cameras; the second step also needs tracks and empty. No labels.

  python prepare.py <RESOLVE folder> calibration    -> work/calibration.json: per recording the four cameras (fused frame of that
                                                     recording to picture), the repair of ouster128, LiDAR positions, road height
  python prepare.py <RESOLVE folder> pipeline        -> work/pipeline_cam<k>/: road.pkl and bg.pkl in the camera's view frame, as
                                                     final/propose.py (--roadmap) and final/final.sh (live) read them
"""
import json
import pickle
import sys

import cv2
import numpy as np

from cameras import facts, own
from data import at
from lidars import CENTRE, REF


def repair(D, L, paint, r):
    """4x4 that puts ouster128, as shipped in recording r, into the true frame of ouster128b in r."""
    M = {x: np.array(D.state(x)["t128_128b_matrix"]) for x in (r, REF)}; T = lambda l: np.array(L[r][f"{l} since the reference"]["T"])
    return np.linalg.inv(T("ouster128b")) @ paint @ T("ouster128") @ M[REF] @ np.linalg.inv(M[r]), M[r]


def calibration(root):
    D = at(root); M, L, C = facts(root); cal = json.load(open(D.work / "cameras.json")); paint = np.array(json.load(open(D.work / "paint.json"))["ouster128 on ouster128b"]["T"]); out = {}; z = np.load(D.work / "paint.npz")
    n = z["ouster128b_N"].shape[0] // 2; a = slice(n - 160, n + 160); road = float(z["ouster128b_Z"][a, a].sum() / z["ouster128b_N"][a, a].sum())          # mean road height 8 m around the middle
    for c in C:
        r = c["name"]; A, shipped = repair(D, L, paint, r); o = A[:3, :3] @ shipped[:3, 3] + A[:3, 3]; out[r] = dict(road=road, to_reference=L[r]["ouster128b since the reference"]["T"], origin=dict(ouster128b=[0, 0, 0], ouster128=o.tolist()), ouster128=A.tolist())
        for k in (1, 2, 3, 4):
            (K, R, t), _ = own(root, r, k, [cal[str(k)][q] for q in "KRt"]); out[r][k] = dict(K=K.tolist(), R=R.tolist(), t=t.tolist())
    json.dump(out, open(D.work / "calibration.json", "w")); o = np.array([v["origin"]["ouster128"] for v in out.values()])
    print(f"{len(out)} recordings; road at {road:.2f} m; ouster128 stands at {o.mean(0).round(2)}, spread {(100 * o.std(0)).round(1)} cm; turn borrowed from a neighbour (minutes away): {[(r[8:], int(k), round(60 * m['borrowed_h'])) for r, v in M.items() for k, m in v.items() if 'borrowed_h' in m]}")
    for k in (1, 2, 3, 4):
        p = np.array([-np.array(v[k]["R"]).T @ np.array(v[k]["t"]) for v in out.values() if k in v]); d = [np.hypot(*(p.mean(0)[:2] - q[:2])) for q in (np.zeros(3), o.mean(0))]; f = np.array(out[REF][k]["R"])[2]
        print(f"camera {k}: stands at {p.mean(0).round(1)}, {d[0]:.1f} m from ouster128b, {d[1]:.1f} m from ouster128, {p.mean(0)[2] - road:.1f} m above the road, looks to {np.degrees(np.arctan2(f[1], f[0])):.0f} deg and {np.degrees(np.arcsin(-f[2])):.0f} deg down, view {2 * np.degrees(np.arctan(960 / out[REF][k]['K'][0][0])):.0f} deg")


def pipeline(root):
    from convert import view
    from empty import HALF, LOW, N, NZ, V
    D = at(root); m = np.load(D.work / "empty.npz"); z = m["road"]; bg = np.unpackbits(m["background"], count=N * N * NZ).reshape(N, N, NZ); v = (np.argwhere(bg) + .5) * V + [*(CENTRE - HALF), LOW]; i, j = np.nonzero(~np.isnan(z) & (m["road_recordings"] >= 20)); road = np.c_[i + .5 - HALF + CENTRE[0], j + .5 - HALF + CENTRE[1], z[i, j]]
    for k in (1, 2, 3, 4):
        M, out = view(root, k), D.work / f"pipeline_cam{k}"; out.mkdir(exist_ok=True); mv = lambda p: p @ M[:3, :3].T + M[:3, 3]; r = mv(road); cells = {}
        for a, b, h in zip(*np.floor(r[:, :2]).astype(int).T, r[:, 2]): cells.setdefault((int(a), int(b)), []).append(float(h))
        cells = {c: float(np.median(h)) for c, h in cells.items()}; pickle.dump(dict(cell=1.0, maps={"any": cells}), open(out / "road.pkl", "wb"))
        d = np.array([(x, y, w) for x in (-.06, .06) for y in (-.06, .06) for w in (-.06, .06)]); q = np.floor(mv((v[:, None] + d).reshape(-1, 3)) / V).astype(np.int64) + 4096          # a turned voxel touches several
        pickle.dump({"any": dict(size=V, keys=np.unique((q[:, 0] << 26) | (q[:, 1] << 13) | q[:, 2]))}, open(out / "bg.pkl", "wb")); print(f"camera {k}: {len(cells)} road cells, heights {np.percentile(list(cells.values()), [5, 50, 95]).round(2)}, {len(np.unique(q, axis=0))} background voxels")


if __name__ == "__main__":
    cv2.setNumThreads(1); dict(calibration=calibration, pipeline=pipeline)[sys.argv[2]](sys.argv[1])

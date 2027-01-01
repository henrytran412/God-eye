"""Label-free: do the detected cars sit on clusters of points, and where are they relative to the final version's cars?

  python3 check_boxes.py south.pkl north.pkl both.pkl --final k01_no_seeds.pkl
"""
import argparse
import pickle

import mmcv
import numpy as np

from detect import cloud, road_plane


def inside(P, b, grow=0.1):
    d = P[:, :2] - b[:2]; c, s = np.cos(b[6]), np.sin(b[6])
    return (np.abs(d @ [c, s]) < b[4] / 2 + grow) & (np.abs(d @ [-s, c]) < b[3] / 2 + grow)


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("dets", nargs="+"); ap.add_argument("--final", required=True); ap.add_argument("--step", type=int, default=10)
    a = ap.parse_args()
    final = {r["metas"]["token"].rsplit("/", 1)[-1].split(".")[0]: r for r in mmcv.load(a.final)}
    for path in a.dets:
        d = pickle.load(open(path, "rb")); A = d["args"]; pl = road_plane(A["road"]); rows = []; near = []; count = []
        for f in list(d["boxes"])[::a.step]:
            b, s, c = d["boxes"][f]; k = c == 2; b, s = b[k], s[k]
            P = cloud(A["root"], f, A["lidars"], A["north"]); up = P[:, 2] - P[:, :2] @ pl[:2] - pl[2]; P = P[(up > .25) & (up < 3)]
            r = final[f]; m = (r["labels_3d"].numpy() == 0) & (r["scores_3d"].numpy() > .45); F = r["boxes_3d"].tensor.numpy()[m]
            count.append([(s > t).sum() for t in (.1, .3, .5)] + [len(F)])
            for x, sc in zip(b, s):
                n = inside(P, x).sum(); ring = inside(P, x, 1.0).sum() - n
                off = [inside(P, np.r_[x[0] + 4 * np.cos(t), x[1] + 4 * np.sin(t), x[2:]]).sum() for t in np.arange(8) * np.pi / 4]     # same box, 4 m away
                rows.append([sc, n, ring, np.mean(off), x[2] - x[:2] @ pl[:2] - pl[2], *x[3:6]])
                if len(F):
                    e = np.hypot(*(F[:, :2] - x[:2]).T); j = e.argmin()
                    if sc > .3:
                        y = F[j]; near.append([e[j] < 2, *((x - y[:7]) if e[j] < 2 else np.full(7, np.nan)), e[j]])
        R = np.array(rows); N = np.array(near); print(f"\n{path}: cars a frame above 0.1 / 0.3 / 0.5: {np.mean(count, 0)[:3].round(2)}; final version {np.mean(count, 0)[3]:.2f}")
        for lo, hi in ((.1, .3), (.3, .5), (.5, 1.01)):
            q = R[(R[:, 0] >= lo) & (R[:, 0] < hi)]
            if len(q): print(f"  score {lo}-{min(hi, 1):.1f}: {len(q)} boxes; at least 5 points inside {100 * (q[:, 1] >= 5).mean():.0f}% (moved 4 m: {100 * (q[:, 3] >= 5).mean():.0f}%); "
                             f"median points {np.median(q[:, 1]):.0f}, in the 1 m around it {np.median(q[:, 2]):.0f}; bottom above road {np.median(q[:, 4]):+.2f} m; w l h {np.median(q[:, 5:], 0).round(2)}")
        if len(N):
            v = N[N[:, 0] == 1]; yaw = np.abs((v[:, 7] + np.pi / 2) % np.pi - np.pi / 2)
            print(f"  above 0.3: {100 * N[:, 0].mean():.0f}% within 2 m of a final-version car; there, median distance {np.median(v[:, 8]):.2f} m, new minus final in x y z w l h {np.median(v[:, 1:7], 0).round(2)}, yaw {np.degrees(np.median(yaw)):.0f} deg")


if __name__ == "__main__":
    main()

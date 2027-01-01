"""Combine the published LiDAR detector's cars with the final version's boxes. The rule was fixed before any TUMTraf score.

1. Detector cars get the confidence their score earned on DAIR validation frames. Boxes longer than DAIR's car/truck border are left out.
2. They go through the final version's own tracker, unchanged (assemble.tracked), so one-frame boxes lose confidence.
3. A detector car within 2 m of a final-version car is the same car: the fields are averaged, weighted by confidence (weighted box
   fusion, Solovyev et al. 2021), and the confidence is 1 - (1-a)(1-b), the plain noisy-or rule: right unless both are wrong.
   That two independent detectors which agree should raise the score is argued in Chen et al. 2022, but their Eq. 4 is another formula.
4. A detector car on a final-version truck or bus is dropped: the image knows the type.
5. All other boxes of both stay as they are.

--score-only: the detector votes on the order of the final version's cars. Step 3 changes the confidence and nothing else, and no
detector car is added.

  python3 combine.py both.pkl --base k01_no_seeds.pkl --source source_score.json --final DIR --out t4_combo.pkl   (without --base's cars: --alone)
"""
import argparse
import copy
import json
import pickle
import sys
from types import SimpleNamespace

import numpy as np

CAR, MAX_CAR = 0, 2.0


def fuse(F, L, D, score_only=False):
    """F: final boxes (n, 10) x y z w l h yaw 0 0 score, L their labels; D: detector cars. Returns new F and the detector cars to add."""
    F, used, add = F.copy(), set(), []
    for x in D[np.argsort(-D[:, 9], kind="stable")]:
        e = np.hypot(*(F[:, :2] - x[:2]).T); c, s = np.cos(F[:, 6]), np.sin(F[:, 6]); u, v = (x[:2] - F[:, :2]).T
        on = (np.abs(u * c + v * s) < F[:, 4] / 2) & (np.abs(-u * s + v * c) < F[:, 3] / 2)
        if (on & np.isin(L, (1, 3))).any():
            continue
        e[L != CAR] = np.inf; e[list(used)] = np.inf
        if not len(e) or e.min() >= MAX_CAR:
            add.append(x); continue
        j = int(e.argmin()); used.add(j); a, b = F[j, 9], x[9]; F[j, 9] = 1 - (1 - a) * (1 - b)
        if score_only:
            continue
        turn = (x[6] - F[j, 6] + np.pi / 2) % np.pi - np.pi / 2                   # headings agree up to 180 degrees; keep the final one's direction
        F[j, 6] += .5 * np.arctan2(b * np.sin(2 * turn), a + b * np.cos(2 * turn))
        F[j, :6] = (a * F[j, :6] + b * x[:6]) / (a + b)
    return F, np.array([] if score_only else add).reshape(-1, 10)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("dets"); ap.add_argument("--base", required=True); ap.add_argument("--source"); ap.add_argument("--final", required=True)
    ap.add_argument("--out", required=True); ap.add_argument("--alone", action="store_true", help="the detector's raw cars instead, nothing combined")
    ap.add_argument("--score-only", action="store_true", help="only vote on the confidence: nothing moves, nothing is added")
    a = ap.parse_args(); sys.path.insert(0, a.final)
    import mmcv
    import torch
    import assemble
    import frames
    det = pickle.load(open(a.dets, "rb"))["boxes"]; base = mmcv.load(a.base); tokens = [r["metas"]["token"] for r in base]
    names = [t.rsplit("/", 1)[-1].split(".")[0] for t in tokens]; assert names == list(det), "other frames"
    if a.alone:
        D = [np.c_[b[c == 2], np.zeros((sum(c == 2), 2)), s[c == 2]] for b, s, c in det.values()]
    else:
        src = json.load(open(a.source)); P = []
        for b, s, c in det.values():
            k = (c == 2) & (b[:, 4] <= src["max_car_length"]); r = np.zeros((k.sum(), 19), np.float32)
            r[:, :7], r[:, 9] = b[k], np.interp(s[k], src["score_q"], src["conf_q"]); P.append(r)
        opt = SimpleNamespace(seq=list(frames.recordings(tokens).values()), mono_weight=.6, lag=-1, parked="", still={}, min_hits=5,
                              gap_weight=.7, lidar_conf=.5, fill=.35, filled=0)          # assemble.py's defaults
        D = [d[:, :10] for d in assemble.tracked(P, frames.times(tokens), opt)]
    out, n = [], np.zeros(3, int)
    for r, d in zip(base, D):
        r = copy.deepcopy(r); L = r["labels_3d"].numpy(); F = np.c_[r["boxes_3d"].tensor.numpy(), r["scores_3d"].numpy()]
        if a.alone:
            F, L, add = F[:0], L[:0], d
        else:
            G, add = fuse(F, L, d, a.score_only); n += [(G[:, 9] != F[:, 9]).sum(), len(add), (add[:, 9] > .45).sum()]; F = G
        F = np.r_[F, add].astype(np.float32)
        r["boxes_3d"].tensor = torch.from_numpy(F[:, :9]); r["scores_3d"] = torch.from_numpy(F[:, 9])
        r["labels_3d"] = torch.from_numpy(np.r_[L, np.full(len(add), CAR)].astype(np.int64)); out.append(r)
    mmcv.dump(out, a.out); print(f"{a.out}: {len(out)} frames, {sum(map(len, D))} detector cars; merged {n[0]}, added {n[1]}, of these {n[2]} above 0.45")


if __name__ == "__main__":
    if len(sys.argv) == 1:
        F = np.array([[10, 0, -2, 2, 4, 1.5, 0, 0, 0, .5], [30, 0, -2, 2.5, 10, 3, 0, 0, 0, .9]]); L = np.array([0, 1])
        D = np.array([[11, 0, -2, 2, 4, 1.5, np.pi, 0, 0, .5], [33, 0, -2, 2, 4, 1.5, 0, 0, 0, .8], [50, 0, -2, 2, 4, 1.5, 0, 0, 0, .6]])
        G, add = fuse(F, L, D)
        assert np.allclose(G[0, [0, 6, 9]], [10.5, 0, .75]) and np.allclose(G[1], F[1]) and len(add) == 1 and add[0, 0] == 50
        assert len(fuse(F[:0], L[:0], D)[1]) == 3 and np.allclose(fuse(F, L, D[:0])[0], F)
        V, none = fuse(F, L, D, True)
        assert np.array_equal(V[:, :9], F[:, :9]) and np.allclose(V[:, 9], [.75, .9]) and none.shape == (0, 10)
        print("combine.py ok")
    else:
        main()

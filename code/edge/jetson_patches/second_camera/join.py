"""Join the second camera's boxes to the first camera's. No label is read.

One rule: a south2 car within 2 m of one of our cars is that car (one to one, nearest pairs first) and our box stays exactly
as it is. A south2 car without a partner is added with the score the same code gave it, if its box touches the first camera's
picture under the shipped calibration, because only such cars are labelled for scoring (tumtraf_to_dair.py, "visible").

  python3 join.py ours.pkl south2.pkl --calib CALIB_DIR --out joined.pkl --boxes south2_boxes.json     (inside the container)
  python3 join.py test

--boxes keeps camera, frame, picture time, score and fate of every south2 box; checks.py reads it.
"""
import argparse
import copy
import json
import math

import numpy as np

CAR, GATE, RANGE = 0, 2.0, (0, 102.4, -51.2, 51.2)        # RANGE: the detector's own, as in the config


def touches(b, K, T, W=1920, H=1200):
    """The scorer's rule: does the box x y z_bottom w l h yaw project onto the picture at all?"""
    c, s = np.cos(b[6]), np.sin(b[6]); u, v, z = (g.ravel() for g in np.meshgrid([-.5, .5], [-.5, .5], [0, 1], indexing="ij"))
    P = np.c_[b[0] + u * b[4] * c - v * b[3] * s, b[1] + u * b[4] * s + v * b[3] * c, b[2] + z * b[5], np.ones(8)] @ T[:3].T
    P = P[P[:, 2] > .1]
    if not len(P):
        return False
    q = P @ K.T; q = q[:, :2] / q[:, 2:]; lo, hi = np.maximum(q.min(0), 0), np.minimum(q.max(0), [W, H])
    return bool((hi > lo).all())


def match(A, B, gate=GATE):
    """One-to-one pairs (i, j, distance) of box centres closer than gate, nearest first; ties by index."""
    d = np.hypot(A[:, None, 0] - B[None, :, 0], A[:, None, 1] - B[None, :, 1]); out, a, b = [], set(), set()
    for k in np.argsort(d, axis=None, kind="stable"):
        i, j = (int(x) for x in np.unravel_index(k, d.shape))
        if d[i, j] >= gate:
            break
        if i not in a and j not in b:
            a.add(i); b.add(j); out.append((i, j, float(d[i, j])))
    return out


def shipped(folder, f):
    K = np.array(json.load(open(f"{folder}/camera_intrinsic/{f:06d}.json"))["cam_K"], float).reshape(3, 3)
    c = json.load(open(f"{folder}/virtuallidar_to_camera/{f:06d}.json"))
    return K, np.c_[np.array(c["rotation"], float), np.array(c["translation"], float).reshape(3, 1)]


def join(A, B, K, T):
    """Which of south2's cars B (n, 7+) are added to our cars A, and what happened to each: (added, fate, partner, distance)."""
    m = {j: (i, d) for i, j, d in match(A, B)}; fate = []
    for j, b in enumerate(B):
        ok = RANGE[0] <= b[0] <= RANGE[1] and RANGE[2] <= b[1] <= RANGE[3]
        fate.append("ours kept" if j in m else "outside" if not ok or not touches(b, K, T) else "added")
    return [j for j, f in enumerate(fate) if f == "added"], fate, [m.get(j, (-1, math.nan)) for j in range(len(B))]


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("ours"); ap.add_argument("south2"); ap.add_argument("--calib", required=True)
    ap.add_argument("--out", required=True); ap.add_argument("--boxes", required=True); a = ap.parse_args()
    import mmcv
    import torch
    import south2
    ours, other = mmcv.load(a.ours), mmcv.load(a.south2); tok = [r["metas"]["token"] for r in ours]; outs, rows, n = [], [], [0, 0, 0]
    assert tok == [r["metas"]["token"] for r in other], "different frames"
    for r, o, path in zip(ours, other, south2.pictures(tok)):
        f = int(r["metas"]["token"].rsplit("/", 1)[-1].split(".")[0]); r = copy.deepcopy(r)
        A, S, L = r["boxes_3d"].tensor.numpy(), r["scores_3d"].numpy(), r["labels_3d"].numpy(); k = o["labels_3d"].numpy() == CAR
        B, Q, mine = o["boxes_3d"].tensor.numpy()[k], o["scores_3d"].numpy()[k], np.where(L == CAR)[0]
        new, fate, partner = join(A[mine], B, *shipped(a.calib, f))
        for j in range(len(B)):
            i, d = partner[j]; rows.append(dict(camera="south2", frame=f, time=south2.stamp(path), score=float(Q[j]), box=B[j].astype(float).tolist(), fate=fate[j],
                                                ours=int(mine[i]) if i >= 0 else None, apart=None if i < 0 else d))
        r["boxes_3d"].tensor = torch.from_numpy(np.r_[A, B[new]].astype(np.float32).reshape(-1, A.shape[1]))
        r["scores_3d"] = torch.from_numpy(np.r_[S, Q[new]].astype(np.float32)); r["labels_3d"] = torch.from_numpy(np.r_[L, np.full(len(new), CAR)].astype(np.int64))
        assert np.array_equal(r["boxes_3d"].tensor.numpy()[:len(A)], A) and np.array_equal(r["scores_3d"].numpy()[:len(S)], S), "our boxes must stay exactly"
        outs.append(r); n = [n[0] + len(mine), n[1] + len(B), n[2] + len(new)]
    mmcv.dump(outs, a.out); json.dump(rows, open(a.boxes, "w"))
    print(f"wrote {a.out}: {len(outs)} frames, our {n[0]} cars unchanged, south2 has {n[1]}, {n[2]} added")


def test():
    K = np.array([[1000., 0, 960], [0, 1000, 600], [0, 0, 1]]); T = np.array([[0., -1, 0, 0], [0, 0, -1, 1.5], [1, 0, 0, 0]])      # looks along +x from 1.5 m up
    car = lambda x, y, yaw=0.: np.array([x, y, 0, 1.8, 4.3, 1.5, yaw, 0, 0])
    assert touches(car(20, 0), K, T) and touches(car(20, 20.5), K, T) and not touches(car(20, 25), K, T) and not touches(car(-20, 0), K, T)
    A = np.array([car(20, 0), car(21.5, 0)]); B = np.array([car(21, 0), car(20.2, 0), car(20, 10), car(20, 40), car(22.9, 0)])
    assert [(i, j) for i, j, _ in match(A, B)] == [(0, 1), (1, 0)]                      # nearest pairs first, one to one
    new, fate, _ = join(A, B, K, T); assert fate == ["ours kept", "ours kept", "added", "outside", "added"] and new == [2, 4]
    assert match(np.zeros((0, 9)), B) == [] and join(A, np.zeros((0, 9)), K, T)[0] == []; print("join.py ok")


if __name__ == "__main__":
    import sys
    test() if sys.argv[1:] == ["test"] else main()

"""What does one version find that another does not? Cars that count by PROTOCOL.md, without labels.

A car is added if the other version has none, however unsure, within 2 m. Added sightings of one vehicle are then joined over time.

  python added.py resolve <RESOLVE folder> <converted folder> <camera> new.pkl reference.pkl
  python added.py tumtraf new.pkl reference.pkl                 development frames, every car in the file
  python added.py edge <RESOLVE folder> <camera> ours.pkl calib/.../<frame>.json x 2       how often the picture's edge cuts a vehicle:
                                                                RESOLVE's day recordings from driving tracks, TUMTraf from our boxes
Needs code/edge/evaluate (pull request #24) on PYTHONPATH.
"""
import json
import pickle
import sys

import numpy as np

NEAR, SURE = 2.0, (.1, .3, .45)


def only(A, B):
    """Cars of A without a car of B within NEAR: rows (frame, x, y, confidence). A, B: per frame (n, 3) x y confidence."""
    return np.array([(i, *a) for i, (P, Q) in enumerate(zip(A, B)) for a in P if not len(Q) or np.hypot(*(Q[:, :2] - a[:2]).T).min() > NEAR]).reshape(-1, 4)


def vehicles(X):
    """Number of vehicles behind the rows of only(), by following each from frame to frame (gaps up to 5 frames)."""
    last, n = [], 0
    for i, x, y, _ in X:
        k = [v for v in last if i - v[0] <= 5 and np.hypot(x - v[1], y - v[2]) < NEAR * max(1, i - v[0])]
        if k: min(k, key=lambda v: np.hypot(x - v[1], y - v[2]))[:] = i, x, y
        else: last.append([i, x, y]); n += 1
    return n


def rows(path):
    """Our cars in a prediction file of the TUMTraf development frames."""
    from evaluate import records
    get = lambda v: v.tolist() if hasattr(v, "tolist") else v()
    with open(path, "rb") as f: return [[d for d in records.detections((get(q["boxes_3d"].tensor), get(q["scores_3d"]), get(q["labels_3d"]))) if d[1] == "car"] for q in records.LazyPredictions(f).load()[-1620:]]


def cut(b, cal, size):
    """0: box (x y z l w h yaw) outside the picture, 1: wholly inside, 2: cut by its edge."""
    K, R, t = cal; c, s = np.cos(b[6]), np.sin(b[6]); u = np.array([(i, j, k) for i in (1, -1) for j in (1, -1) for k in (1, -1)]) * b[3:6] / 2
    q = (np.c_[u[:, 0] * c - u[:, 1] * s, u[:, 0] * s + u[:, 1] * c, u[:, 2]] + b[:3]) @ R.T + t
    if (q[:, 2] <= .1).any(): return 0
    uv = q @ K.T; uv = uv[:, :2] / uv[:, 2:]; lo, hi = uv.min(0), uv.max(0); return 0 if (hi <= 0).any() or (lo >= size).any() else 2 if (lo < 0).any() or (hi > size).any() else 1


def edge(root, k, ours, intrinsic, pose):
    from data import at
    from choose import chosen
    from lidars import CENTRE
    D = at(root); C, cal = (json.load(open(D.work / f"{n}.json")) for n in ("catalogue", "calibration")); S = []; near = OWN_FRAME[int(k)]
    for r in chosen(C, "day"):
        c = tuple(np.array(cal[r][k][q]) for q in "KRt"); A = np.array(cal[r]["ouster128"]) if near == "ouster128" else np.eye(4)
        for x in pickle.load(open(D.work / "tracks" / f"{r}.pkl", "rb"))[near]["tracks"]:
            p = np.c_[x["xy"], np.full(len(x["xy"]), cal[r]["road"] + .8)] @ A[:3, :3].T + A[:3, 3]; v = x["v"] @ A[:2, :2].T
            S += [(r, cut(np.r_[q, 4.26, 1.87, 1.55, np.arctan2(w[1], w[0])], c, (1920, 1080))) for q, w in zip(p, v) if np.hypot(*(q[:2] - CENTRE)) < LIMIT]
    a = np.array([x[1] for x in S]); R = np.array([x[0] for x in S]); print(f"RESOLVE camera {k}, {len(set(R))} day recordings: {(a > 0).sum()} sightings in the picture, cut by its edge {100 * (a == 2).sum() / (a > 0).sum():.1f}%; recordings with such a sighting: {len(set(R[a == 2]))}")
    i, e = (json.load(open(f)) for f in (intrinsic, pose)); c = np.reshape(i["cam_K"], (3, 3)), np.array(e["rotation"]), np.array(e["translation"]).ravel(); B = [cut(np.array(d[2:9]), c, (1920, 1200)) for q in rows(ours) for d in q if d[0] > .3]; B = np.array(B)
    print(f"TUMTraf, our cars above 0.3: {(B > 0).sum()} sightings, cut by the picture's edge {100 * (B == 2).sum() / (B > 0).sum():.1f}%")


def table(new, ref):
    a, b = only(new, ref), only(ref, new); N, R = np.concatenate(new), np.concatenate(ref)
    for c in SURE: p, q = a[a[:, 3] > c], b[b[:, 3] > c]; r = (R[:, 2] > c).sum(); print(f"confidence above {c}: reference {r} cars in {len(ref)} frames, new {(N[:, 2] > c).sum()}; added {len(p)} ({100 * len(p) / max(r, 1):.1f}%) from {vehicles(p)} vehicles, lost {len(q)} ({100 * len(q) / max(r, 1):.1f}%) from {vehicles(q)}")
    print(f"reference {(R[:, 2] > .45).sum() / len(ref):.2f} cars a frame above 0.45, new has {100 - 100 * (b[:, 3] > .45).sum() / max((R[:, 2] > .45).sum(), 1):.0f}% of them; new {(N[:, 2] > .3).sum() / len(new):.2f} a frame above 0.3, reference has {100 - 100 * (a[:, 3] > .3).sum() / max((N[:, 2] > .3).sum(), 1):.0f}% of them")


if __name__ == "__main__":
    car = lambda *p: np.array(p, float).reshape(-1, 3); a = only([car((0, 0, .9), (9, 0, .5)), car((10, 0, .5)), car()], [car((1, 0, .1)), car((30, 0, .9)), car((5, 5, 1))]); assert a[:, 0].tolist() == [0, 1] and vehicles(a) == 1 and vehicles(np.r_[a, [[9, 12, 0, .5]]]) == 2          # self-check
    assert [cut(np.array([x, y, 0, 4, 2, 1.5, 0]), (np.array([[1000., 0, 960], [0, 1000, 540], [0, 0, 1]]), np.array([[0., -1, 0], [0, 0, -1], [1, 0, 0]]), np.zeros(3)), (1920, 1080)) for x, y in ((20, 0), (20, 19), (20, 40), (-20, 0))] == [1, 2, 0, 0]
    from score import LIMIT, OWN_FRAME, Site, stored
    if sys.argv[1] == "tumtraf": table(*([np.array([(d[2], d[3], d[0]) for d in q], float).reshape(-1, 3) for q in rows(p)] for p in sys.argv[2:4]))
    elif sys.argv[1] == "edge": edge(*sys.argv[2:])
    else:
        root, conv, k, *files = sys.argv[2:]; site = Site(root, conv, int(k)); table(*([np.array([(b[2], b[3], b[0]) for b in site.counted(x, p)], float).reshape(-1, 3) for x in site.index] for p in map(stored, files)))

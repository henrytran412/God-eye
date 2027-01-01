"""From clicks to a list of unlabelled cars: where each one is on the road in every sweep, and whether two people agree.

  python places.py <folder with pictures.json and clicks_*.json> <raw/dataset/TUMTraf> <calib_A.json> <road map .pkl> <out.json>
  python places.py                                   self-check

1. The line of sight through a click meets the road. The car's centre lies about CENTRE metres behind that point.
2. Clicks of two neighbouring seconds belong to one car if each is clearly the other's best partner (the next best is at least
   twice as far off). Between them the place is filled in evenly. Doubtful clicks stay alone and count for half a second before
   and after: a car that is not excused is better than a place nobody clicked.
3. out.json: {"clicked": [sweep, ...], "cars": {sweep: [[car, x, y], ...]}}, x and y as in the south LiDAR. In the clicked sweeps
   every place was clicked; in the sweeps between them it is filled in.
4. Use in scoring, for every version alike: match boxes and labels as always, then drop a leftover box within NEAR metres of a
   listed car (excused()). Give every score with and without the list. Nothing of any version may be read before the list is final.
5. The second person's pictures: if the two differ on more than DIFFER of the cars, the list must not be used.
"""
import json
import pathlib
import pickle
import sys

import numpy as np
from scipy.optimize import linear_sum_assignment

CENTRE, NEAR, DIFFER, UP = 1.5, 3.0, 0.10, 5.23      # half a car's width is 0.9 m, half its length 2.1 m
FASTEST, TURN, CLEAR = 20.0, 4.0, 2.0                # m/s, m, and how much worse the second best partner must be


class Road:
    """Road height in the south LiDAR's frame, from the nearest known cell of the label-free road map."""
    def __init__(self, path):
        d = pickle.load(open(path, "rb")); m = next(iter(d["maps"].values()))
        self.xy, self.z = (np.array(list(m), float) + .5) * d["cell"], np.array(list(m.values())) - UP

    def __call__(self, p):
        return self.z[np.hypot(*(self.xy - p).T).argmin()]


def on_road(click, K, M, road):
    """Where the car stands that was clicked at its lower edge; None if the line of sight never meets the road."""
    o, d = -M[:, :3].T @ M[:, 3], M[:, :3].T @ np.linalg.solve(K, [*click, 1.])
    if d[2] >= -1e-6:
        return None
    p = o + (-7 - o[2]) / d[2] * d
    for _ in range(8):
        p = o + (road(p[:2]) - o[2]) / d[2] * d
    u = d[:2] / np.hypot(*d[:2])
    return p[:2] + CENTRE * u if 0 < np.hypot(*(p[:2] - o[:2])) < 120 else None


def join(times, clicks):
    """Cars as lists of (picture, place). clicks: places per picture."""
    cars, live = [], []
    for i, P in enumerate(clicks):
        cost = np.full((len(live), len(P)), 1e6)
        for a, c in enumerate(live):
            dt = times[i] - times[c[-1][0]]
            v = (c[-1][1] - c[-2][1]) / (times[c[-1][0]] - times[c[-2][0]]) if len(c) > 1 else None
            for b, p in enumerate(P):
                far = np.hypot(*(p - c[-1][1])) if v is None else np.hypot(*(p - c[-1][1] - v * dt))
                if far < (FASTEST * dt if v is None else max(TURN, .5 * np.hypot(*v) * dt)):
                    cost[a, b] = far
        got = {b: a for a, b in zip(*linear_sum_assignment(cost)) if cost[a, b] < 1e6 and CLEAR * cost[a, b] + .5 <= min(
            np.delete(cost[a], b).min(initial=1e6), np.delete(cost[:, b], a).min(initial=1e6))} if cost.size else {}
        new = []
        for b, p in enumerate(P):
            c = live[got[b]] if b in got else []
            if not c:
                cars.append(c)
            c.append((i, p)); new.append(c)
        live = new
    return cars


def spread(cars, times, sweeps, when):
    """Place of every car in every sweep between its clicks, half a second more at both ends."""
    out = {int(s): [] for s in sweeps}
    for n, c in enumerate(cars):
        t, p = np.array([times[i] for i, _ in c]), np.array([q for _, q in c])
        for s, w in zip(sweeps, when):
            if t[0] - .5 <= w <= t[-1] + .5:
                out[int(s)].append([n, round(float(np.interp(w, t, p[:, 0])), 2), round(float(np.interp(w, t, p[:, 1])), 2)])
    return out


def excused(boxes, matched, listed):
    """Which boxes count neither for nor against: not matched to a label, and near a listed car."""
    boxes, listed = np.asarray(boxes, float).reshape(-1, 2), np.asarray(listed, float).reshape(-1, 2)
    if not len(boxes) or not len(listed):
        return np.zeros(len(boxes), bool)
    return ~np.asarray(matched, bool) & (np.hypot(*(boxes[:, None] - listed[None]).transpose(2, 0, 1)).min(1) < NEAR)


def agree(A, B):
    """Cars both people marked, and cars only one of them marked. Places per picture."""
    both = one = 0
    for a, b in zip(A, B):
        d = np.array([[np.hypot(*(p - q)) for q in b] for p in a]).reshape(len(a), len(b))
        m = sum(d[i, j] < NEAR for i, j in zip(*linear_sum_assignment(d))) if d.size else 0
        both += m; one += len(a) + len(b) - 2 * m
    return both, one


def main(folder, root, calib, road, out):
    from prepare import DEV, FIRST, SOUTH, camera, stamp
    folder, road = pathlib.Path(folder), Road(road); shots = json.load(open(folder / "pictures.json")); L = {}
    for seq, first in FIRST.items():
        b = pathlib.Path(root) / f"a9_dataset_r02_{seq}" / f"a9_dataset_r02_{seq}" / "labels_point_clouds" / SOUTH
        L[seq] = {first + i: p for i, p in enumerate(sorted(b.glob("*.json"), key=stamp)) if first + i >= DEV}

    def places(who):
        f = folder / f"clicks_{who}.json"; c = json.loads(f.read_text()) if f.exists() else {}; P = {}
        for s in shots:
            k = c.get(str(s["frame"]), {})
            if k.get("done"):
                K, M = camera(L[s["seq"]][s["frame"]], s["seq"], calib); q = [on_road(x, K, M, road) for x in k["clicks"]]; P[s["frame"]] = [x for x in q if x is not None]
                if len(P[s["frame"]]) < len(q): print(f"picture {s['frame']}: {len(q) - len(P[s['frame']])} click above the horizon left out")
        return P
    A, B = places("first"), places("second"); res, n, missing = {}, 0, [s["frame"] for s in shots if s["frame"] not in A]
    for seq in FIRST:
        F = [s["frame"] for s in shots if s["seq"] == seq and s["frame"] in A]; sw = sorted(L[seq])
        cars = join([stamp(L[seq][f]) for f in F], [A[f] for f in F])
        for s, v in spread(cars, [stamp(L[seq][f]) for f in F], sw, [stamp(L[seq][s]) for s in sw]).items():
            res[s] = [[c + n, x, y] for c, x, y in v]
        print(f"{seq}: {len(F)} pictures, {sum(len(A[f]) for f in F)} clicks, {len(cars)} cars, {sum(len(c) == 1 for c in cars)} seen in one picture only"); n += len(cars)
    json.dump(dict(clicked=sorted(A), cars=res), open(out, "w")); print("not done yet:", len(missing), "pictures. The list is NOT complete." if missing else "pictures")
    F = sorted(A.keys() & B.keys())
    if F:
        both, one = agree([A[f] for f in F], [B[f] for f in F]); share = one / max(both + one, 1)
        print(f"two people, {len(F)} pictures: {both} cars marked by both, {one} by only one ({share:.0%}) ->", "the list may be used" if share <= DIFFER else "do NOT use the list")
    else:
        print("no second person yet: the list must not be used in a score")


def self_test():
    K, M = np.array([[1300., 0, 960], [0, 1300, 600], [0, 0, 1]]), np.zeros((3, 4)); a = np.deg2rad(29)
    M[:, :3] = [[0, -1, 0], [-np.sin(a), 0, -np.cos(a)], [np.cos(a), 0, -np.sin(a)]]; road = lambda p: -7 + .02 * p[0]
    for x, y in ((20., 3.), (60., -12.)):                                  # a point on a sloping road comes back
        q = K @ (M[:, :3] @ [x, y, road((x, y))]); got = on_road(q[:2] / q[2], K, M, road); u = np.array([x, y]) / np.hypot(x, y)
        assert np.abs(got - [x, y] - CENTRE * u).max() < .05, got
    assert on_road((960, -600), K, M, road) is None
    t = np.arange(6.); P = [[np.array([10 + 12. * s, 2.]), np.array([70 - 9. * s, 6.]), np.array([40., -8.])] for s in t]      # two drive, one waits
    P[3] = P[3][:2]                                                        # the waiting one is missed once: it becomes two cars
    cars = join(t, [list(reversed(p)) if i % 2 else p for i, p in enumerate(P)])
    assert sorted(len(c) for c in cars) == [2, 3, 6, 6] and all(np.ptp(np.diff([q[0] for _, q in c])) < 1e-9 for c in cars), [len(c) for c in cars]
    S = spread(cars, t, range(0, 61), np.arange(0, 6.05, .1)); assert any(abs(x - 16) < 1e-6 and y == 2 for _, x, y in S[5]) and [len(S[k]) for k in (24, 28, 56)] == [3, 2, 0]
    assert excused([[0, 0], [0, 1], [9, 9]], [True, False, False], [[0, 2]]).tolist() == [False, True, False]
    assert agree([P[0], P[1]], [P[0], P[1][:2]]) == (5, 1)
    print("places.py ok")


if __name__ == "__main__":
    main(*sys.argv[1:6]) if len(sys.argv) > 1 else self_test()

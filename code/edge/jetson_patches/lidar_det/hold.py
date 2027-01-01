"""Keep a found car until the laser beams show that it has left. Works on the boxes of any version; adds boxes, changes none.

A car that was found and then lost is looked for at its last place, or further along the traffic path when it was driving.
Beams that stop there mean it still stands there, beams that pass mean it has left. Rule, constants and checks were fixed
beforehand, see results_jetson/teacher/hold-cars.md. No label and no training.

hold(...) needs, per sweep, the cars' boxes (x, y, bottom, w, l, h, yaw, score) and both LiDARs' range images.
live=True uses only the past: forward looks, from what the tracker knew at that sweep.

  python hold.py        self-check on a made-up road
"""
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [os.path.join(HERE, "..", "final"), os.path.join(HERE, "..", "..")]
import geom
from beam_test import aim, tally

FOUND, SLOW, LANE, SAME_WAY = 5, 2.0, 3.5, np.deg2rad(45)      # detections, m/s, m, rad
UNKNOWN, NEAR, WEIGHT, SIGMA = 1.0, 2.0, 0.7, (0.6, 0.4)       # s, m, share of the track's score, m along and across the ray


def turn(a, b):
    """Angle between two directions."""
    return np.abs((a - b + np.pi) % (2 * np.pi) - np.pi)


def ahead(p, way, paths):
    """Direction of the traffic path at p for a car that drives the direction `way`; straight on without one."""
    xy, heading = paths
    d = np.hypot(*(xy - p).T)
    k = np.flatnonzero((d < LANE) & (turn(heading, way) < SAME_WAY))
    return heading[k[d[k].argmin()]] if len(k) else way


def look(f, back, state, car, boxes, times, beams, paths, road):
    """Follow one car from sweep f on, or back in time. Yields (sweep, box, seconds since the car was last detected)."""
    p, v, (size, yaw, bottom, score) = np.array(state[:2]), np.array(state[2:]), car
    speed, way, step, seen, t0, aimed = np.hypot(*v), np.arctan2(v[1], v[0]), -1 if back else 1, times[f], times[f], None
    while 0 <= f + step < len(boxes):
        f += step
        if speed >= SLOW:
            way = ahead(p, way, paths)
            p = p + step * speed * abs(times[f] - times[f - step]) * np.array([np.cos(way), np.sin(way)])
            yaw = way
        if len(boxes[f]) and np.hypot(*(boxes[f][:, :2] - p).T).min() < NEAR:
            return
        if aimed is None or speed >= SLOW:
            z = road(p)
            z = bottom if np.isnan(z) else z
            aimed = [aim(d, o, (*p, z, size[1], size[0], yaw)) for _, d, o in beams]
        hit, passed, _ = sum(tally(b[0][f], a) for b, a in zip(beams, aimed))
        if passed > hit:
            return
        if hit > passed:
            seen = times[f]
            yield f, np.r_[p, z, size, yaw, WEIGHT * score], abs(times[f] - t0)
        elif abs(times[f] - seen) > UNKNOWN:
            return


def hold(boxes, times, beams, paths, road, touches=lambda b: True, live=False):
    """boxes: per sweep (n, 8). beams: per LiDAR (range images in metres, directions, origin). paths: places and directions of
    unlabelled traffic. road: height at a place, nan if unknown. Returns the added boxes per sweep, (m, 8)."""
    boxes = [np.asarray(b, float).reshape(-1, 8) for b in boxes]
    found = [[] for _ in boxes]
    dets = [np.c_[b[:, :2], np.tile(SIGMA, (len(b), 1)), b[:, 7]] for b in boxes]
    for tr in geom.track(dets, times):
        hit = tr["det"] >= 0
        rows = np.array([boxes[f][d] if d >= 0 else np.full(8, np.nan) for f, d in zip(tr["frames"], tr["det"])])
        for k in np.flatnonzero(hit):
            known = np.flatnonzero(hit[:k + 1]) if live else np.flatnonzero(hit)
            if len(known) < FOUND:
                continue
            car = np.median(rows[known, 3:6], 0), rows[k, 6], rows[k, 2], rows[known, 7].mean()
            state = tr["post"][k][0] if live else tr["state"][k]
            for back in (False, True):
                if (back and (live or (k > 0 and hit[k - 1]))) or (not back and k + 1 < len(hit) and hit[k + 1]):
                    continue
                for f, b, age in look(int(tr["frames"][k]), back, state, car, boxes, times, beams, paths, road):
                    found[f].append((age, b))
    out = []
    for F in found:
        keep = []
        for _, b in sorted(F, key=lambda x: x[0]):
            if touches(b) and all(np.hypot(*(b[:2] - q[:2])) >= NEAR for q in keep):
                keep.append(b)
        out.append(np.array(keep).reshape(-1, 8))
    return out


def self_test():
    """One LiDAR 7 m up. Car A stands for 6 s and is lost after 2 s; car B drives through and is lost for 1.5 s."""
    az, el = np.meshgrid(np.deg2rad(np.arange(-30, 30, .176)), np.deg2rad(np.arange(-25, -2, .7)))
    D = np.stack([np.cos(el) * np.cos(az), np.cos(el) * np.sin(az), np.sin(el)], -1).reshape(-1, 3)
    o, t, size = np.array([0, 0, 7.]), np.arange(0, 10, .1), (1.87, 4.26, 1.55)
    from beam_test import entry_exit
    R, boxes, B = np.tile(-o[2] / D[:, 2], (len(t), 1)), [], lambda f: (10 + 8 * t[f], -6.)
    for f in range(len(t)):
        cars = [(30., 5., 0.)] * int(t[f] < 6) + [(*B(f), 0.)]
        for x, y, a in cars:
            near, far = entry_exit(D, o, (x, y, 0, size[1], size[0], a))
            R[f] = np.where((far > near) & (near < R[f]), near + .05, R[f])
        lost = [t[f] >= 2] * int(t[f] < 6) + [3 <= t[f] < 4.5]
        boxes.append(np.array([[x, y, 0, *size, a, .8] for (x, y, a), q in zip(cars, lost) if not q]).reshape(-1, 8))
    paths = np.c_[np.arange(0, 90, .5), np.full(180, -6.)], np.zeros(180)
    for live in (False, True):
        A = hold(boxes, t, [(R, D, o)], paths, lambda p: 0., live=live)
        a = [f for f in range(len(t)) if any(np.hypot(b[0] - 30, b[1] - 5) < .3 for b in A[f])]
        b = [f for f in range(len(t)) if any(np.hypot(*(b[:2] - B(f))) < 1 for b in A[f])]
        assert a == list(range(20, 60)), (live, a)                                   # until it leaves, not longer
        assert b == list(range(30, 45)) and sum(map(len, A)) == 55, (live, b, sum(map(len, A)))
        assert np.allclose(A[25][0][7], .56)
    print("hold.py ok")


if __name__ == "__main__":
    self_test()

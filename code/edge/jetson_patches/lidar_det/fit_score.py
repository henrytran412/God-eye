"""How well does a fitted box fit? Two label-free numbers from one sweep. Off by default, rule and check: results_jetson/teacher/fit-score.md.

The final version scores a box confidence x sqrt(overlap) x points. The overlap compares our projected box with the 2D box and is
too low for a car that is partly hidden, because its 2D box only covers the visible part.

  A  seen_overlap   the overlap without the part of our box that something nearer hides: another found car or LiDAR returns.
                    Idea: Segment, Lift and Fit (arXiv 2407.11382), occlusion map for mask alignment
  B  passing        share of laser beams that cross the box and return from behind it (Hu et al., CVPR 2020, arXiv 1912.04986, 3.2)

Nothing moves, nothing is added, and no later sweep is used for a box. Used on a finished version, B multiplies the score of
every car by the share of beams that do NOT pass, averaged over its track (--live: over its track so far).

  python fit_score.py                                                                     self-check
  python3 fit_score.py version.pkl --root ~/data/tumtraf-dair --origins '[[0,0,5.23],[1.363,-13.885,5.557]]' \
      --north DIR --final DIR --out new.pkl [--live]        in the container; origins: place of each LiDAR, --north: the second cloud
"""
import argparse
import copy
import json
import os
import sys

import numpy as np

NEARER, CUT = 1.0, 0.25                       # m nearer to the camera to hide something; m above the road, as in the fit
CELLS = (12, 6)                               # cells across and down our projected box
INNER, LOW, HIGH = 0.8, 0.3, 1.2              # part of the box a beam must cross: share of length and width, m above the road


def corners(b):
    """Eight corners of x, y, bottom z, w, l, h, yaw."""
    u = np.array([(i, j, k) for i in (-.5, .5) for j in (-.5, .5) for k in (0, 1)]) * [b[4], b[3], b[5]]
    c, s = np.cos(b[6]), np.sin(b[6])
    return np.c_[b[0] + u[:, 0] * c - u[:, 1] * s, b[1] + u[:, 0] * s + u[:, 1] * c, b[2] + u[:, 2]]


def camera(P, K, l2c):
    """Pixels and depth of points."""
    q = P[:, :3] @ l2c[:3, :3].T + l2c[:3, 3]
    z = np.maximum(q[:, 2], 1e-3)
    return np.c_[q @ K[0] / z, q @ K[1] / z], q[:, 2]


def outline(b, K, l2c, size):
    """Our box in the picture, cut at its edge, with the nearest and the middle depth."""
    uv, z = camera(corners(b), K, l2c)
    lim = np.array(size) - 1
    return np.r_[np.clip(uv.min(0), 0, lim), np.clip(uv.max(0), 0, lim)], z.min(), z.mean()


def common(a, b):
    return max(min(a[2], b[2]) - max(a[0], b[0]), 0) * max(min(a[3], b[3]) - max(a[1], b[1]), 0)


def area(a):
    return max(a[2] - a[0], 0) * max(a[3] - a[1], 0)


def seen_overlap(boxes, rects, K, l2c, size, uv, depth, height):
    """A for all boxes of one sweep. rects: their 2D boxes. uv, depth, height: every return's pixel, depth and metres above the road."""
    views = [outline(b, K, l2c, size) for b in boxes]
    solid, out = height > CUT, np.zeros(len(boxes))
    for i, ((a, near, mid), d) in enumerate(zip(views, rects)):
        w, h = (a[2] - a[0]) / CELLS[0], (a[3] - a[1]) / CELLS[1]
        both = common(a, d)
        if w <= 0 or h <= 0:
            continue
        x, y = np.meshgrid(a[0] + w * (np.arange(CELLS[0]) + .5), a[1] + h * (np.arange(CELLS[1]) + .5), indexing="ij")
        hidden = np.zeros(CELLS, bool)
        for j, (_, _, other) in enumerate(views):
            if j != i and other <= mid - NEARER:
                r = rects[j]
                hidden |= (x >= r[0]) & (x <= r[2]) & (y >= r[1]) & (y <= r[3])
        k = solid & (depth > .5) & (depth <= near - NEARER) & (uv >= a[:2]).all(1) & (uv < a[2:]).all(1)
        c = ((uv[k] - a[:2]) / [w, h]).astype(int)
        hidden[c[:, 0].clip(0, CELLS[0] - 1), c[:, 1].clip(0, CELLS[1] - 1)] = True
        hidden &= ~((x >= d[0]) & (x <= d[2]) & (y >= d[1]) & (y <= d[3]))
        out[i] = both / max(area(a) + area(d) - both - hidden.sum() * w * h, 1e-6)
    return np.minimum(out, 1)


def passing(boxes, clouds):
    """B for all boxes of one sweep. clouds: per LiDAR its place and its returns. Share of the beams through each box that pass."""
    hit, gone = np.zeros(len(boxes)), np.zeros(len(boxes))
    for origin, P in clouds:
        v = P[:, :3] - origin
        r = np.linalg.norm(v, axis=1)
        D = v / np.maximum(r, 1e-6)[:, None]
        for i, b in enumerate(boxes):
            c, s = np.cos(b[6]), np.sin(b[6])
            T = np.array([[c, s, 0], [-s, c, 0], [0, 0, 1]])
            p, d = T @ (origin - [b[0], b[1], b[2] + (LOW + HIGH) / 2]), D @ T.T
            d = np.where(np.abs(d) < 1e-9, 1e-9, d)
            half = np.array([b[4] * INNER, b[3] * INNER, HIGH - LOW]) / 2
            lo, hi = (-half - p) / d, (half - p) / d
            near, far = np.minimum(lo, hi).max(1), np.maximum(lo, hi).min(1)
            m = (far > near) & (near > 0)
            hit[i] += (m & (r > near - .6) & (r <= far + .3)).sum()
            gone[i] += (m & (r > far + .3)).sum()
    return gone / np.maximum(hit + gone, 1)


def rescored(boxes, factor, times, live=False):
    """New scores of one recording. boxes: per sweep (n, 8), score last. factor: per sweep, share of beams that do not pass."""
    import geom                                # the final version's tracker with its defaults
    dets = [np.c_[b[:, :2], np.tile((.6, .4), (len(b), 1)), b[:, 7]] for b in boxes]
    new = [b[:, 7].copy() for b in boxes]
    for tr in geom.track(dets, times):
        at = [(f, d) for f, d in zip(tr["frames"], tr["det"]) if d >= 0]
        v = np.array([factor[f][d] for f, d in at])
        m = np.cumsum(v) / np.arange(1, len(v) + 1) if live else np.full(len(v), v.mean())
        for (f, d), x in zip(at, m):
            new[f][d] = boxes[f][d, 7] * x
    return new


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("version"); ap.add_argument("--root", required=True); ap.add_argument("--origins", required=True, type=json.loads)
    ap.add_argument("--north"); ap.add_argument("--final", required=True); ap.add_argument("--out", required=True); ap.add_argument("--live", action="store_true")
    a = ap.parse_args(); sys.path.insert(0, a.final)
    import mmcv
    import torch
    import frames
    from detect import cloud
    V = mmcv.load(a.version); tokens = [r["metas"]["token"] for r in V]; times = frames.times(tokens)
    assert len(a.origins) == (2 if a.north else 1), "one place per LiDAR"
    B, F = [], []
    for r, t in zip(V, tokens):
        name = t.rsplit("/", 1)[-1].split(".")[0]; k = r["labels_3d"].numpy() == 0
        b = np.c_[r["boxes_3d"].tensor.numpy()[k][:, :7], r["scores_3d"].numpy()[k]].astype(float)
        P = [cloud(a.root, name, "south")] + ([cloud(a.root, name, "north", a.north)] if a.north else [])
        B.append(b); F.append(1 - passing(b, [(np.array(o, float), p.astype(float)) for o, p in zip(a.origins, P)]))
    S = []
    for lo, hi in frames.recordings(tokens).values():
        S += rescored(B[lo:hi], F[lo:hi], times[lo:hi], a.live)
    out = []
    for r, s in zip(V, S):
        r = copy.deepcopy(r); v = r["scores_3d"].numpy().copy(); v[r["labels_3d"].numpy() == 0] = s
        r["scores_3d"] = torch.from_numpy(v.astype(np.float32)); out.append(r)
    mmcv.dump(out, a.out); f = np.concatenate(F)
    print(f"{a.out}: {len(out)} sweeps, {len(f)} cars; share of beams that do not pass, 10/25/50%: {np.percentile(f, [10, 25, 50]).round(2)}")


def self_test():
    a = np.deg2rad(20)
    l2c = np.eye(4); l2c[:3, :3] = [[0, -1, 0], [-np.sin(a), 0, -np.cos(a)], [np.cos(a), 0, -np.sin(a)]]; l2c[:3, 3] = -l2c[:3, :3] @ [0, 0, 7.]
    K, size = np.array([[1300., 0, 960], [0, 1300, 600], [0, 0, 1]]), (1920, 1200)
    far, close = np.array([30., 0, 0, 1.9, 4.3, 1.5, np.pi / 2]), np.array([24., 2.2, 0, 1.9, 4.3, 1.5, np.pi / 2])
    full, front = (outline(b, K, l2c, size)[0] for b in (far, close))
    none = np.zeros((0, 2)), np.zeros(0), np.zeros(0)
    one = lambda d, *q: seen_overlap([far], [d], K, l2c, size, *(q or none))[0]
    assert abs(one(full) - 1) < 1e-9                                                # a car in full view: nothing changes
    half = full.copy(); half[2] = (full[0] + full[2]) / 2                           # the camera sees its left half only
    assert abs(one(half) - .5) < .01
    u, v = np.meshgrid(np.linspace(half[2] + 2, full[2] - 2, 20), np.linspace(full[1] + 1, full[3] - 1, 20)); uv = np.c_[u.ravel(), v.ravel()]; n = np.ones(len(uv))
    assert one(half, uv, n * 15, n * 2) > .99                                       # something nearer stands in front of the other half
    assert abs(one(half, uv, n * 29.9, n * 2) - .5) < .01 and abs(one(half, uv, n * 15, n * 0) - .5) < .01      # the car itself, or the road
    cut = full.copy(); cut[0] = max(full[0], front[2]) if front[2] < full[2] else full[0]
    two = seen_overlap([far, close], [cut, front], K, l2c, size, *none)
    assert two[0] > common(full, cut) / area(full) + .05 and abs(two[1] - 1) < 1e-9, two    # hidden by another found car
    o = np.array([0, 0, 7.]); az, el = np.meshgrid(np.deg2rad(np.arange(-15, 15, .17)), np.deg2rad(np.arange(-25, -3, .7)))
    D = np.stack([np.cos(el) * np.cos(az), np.cos(el) * np.sin(az), np.sin(el)], -1).reshape(-1, 3); r = -7 / D[:, 2]
    def scene(b):
        q = o - b[:3]; c, s = np.cos(b[6]), np.sin(b[6]); T = np.array([[c, s, 0], [-s, c, 0], [0, 0, 1]]); p, d = T @ (q - [0, 0, b[5] / 2]), D @ T.T; d = np.where(abs(d) < 1e-9, 1e-9, d); h = np.array([b[4], b[3], b[5]]) / 2
        n, f = np.minimum((-h - p) / d, (h - p) / d).max(1), np.maximum((-h - p) / d, (h - p) / d).min(1); return o + np.where(f > n, n, r)[:, None] * D
    P = scene(far); moved = far.copy(); moved[1] += 1.5
    right, wrong = passing([far, moved], [(o, P)])
    assert right == 0 and wrong > .2, (right, wrong)
    sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "final"))
    t = np.arange(20) * .1; boxes = [np.array([[10 + .1 * k, 5, 0, 2, 4, 1.5, 0, .8], [30, -5, 0, 2, 4, 1.5, 0, .6]]) for k in range(20)]
    factor = [np.array([1., 0. if k < 10 else 1.]) for k in range(20)]
    whole, past = np.array(rescored(boxes, factor, t)), np.array(rescored(boxes, factor, t, True))
    assert np.allclose(whole, [.8, .3]) and np.allclose(past[:10], [.8, 0]) and abs(past[19, 1] - .3) < 1e-9 and abs(past[14, 1] - .2) < 1e-9
    print("fit_score.py ok", two.round(2), round(wrong, 2))


if __name__ == "__main__":
    main() if len(sys.argv) > 1 else self_test()

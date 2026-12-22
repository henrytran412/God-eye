"""KITTI Car AP@0.5 (BEV and 3D, moderate, R40) with paired time-block intervals.

Reproduces result2kitti.py + kitti_utils/eval.py in numpy, then resamples blocks of
consecutive time inside each sequence, as bootstrap_ci.py does. Every system is scored
on the same draw. Intervals are 95% percentile bootstrap.

A frame's TP and FP counts change only at the scores of its own detections, so they are
computed once per frame at each of those scores with the evaluator's matching. A draw
then re-weights the frames, re-derives the recall thresholds and reads off the summed
counts. This is exact: it equals running the evaluator on physically repeated frames.

  python bootstrap_iou.py --data in --names raw/dataset/TUMTraf ref=v5.pkl new=c01.pkl
  python bootstrap_iou.py --self-check

--data holds label_2, label_caronly and calib. A pickle holds either every frame of the
recording or exactly the labelled frames. "cars only" removes trucks and buses from both
the labels and the predictions.
"""
import argparse
import itertools
import json
import math
import pathlib
import re

import numpy as np

from bootstrap_ci import HELD_OUT_END, LID, interval, load_outputs, resample, time_blocks

MIN_IOU = 0.5
METRICS = ("BEV", "3D")
SUBSETS = {"merged": ("label_2", ()), "cars only": ("label_caronly", (1, 3))}  # labels dropped
CAR = (0, 1, 3)                      # car, truck, bus: written as Car by result2kitti
WRITTEN = CAR + (4, 6, 7, 8)         # the other classes it writes; the rest are dropped
IMAGE = (1920.0, 1080.0)             # result2kitti clips to this, although images are 1200 high
# accumulated the way get_thresholds does, so that rounding falls the same way
RECALL = list(itertools.accumulate([1 / 40.0] * 40, initial=0.0))

# ---------------------------------------------------------------- KITTI boxes
# Box rows are camera x, y (bottom), z, l, h, w, ry. "ignored" is clean_data's flag 1;
# objects it flags -1 never take part and are not kept.


def read_labels(path):
    """Car boxes and their ignored flag at moderate difficulty."""
    box, ign = [], []
    for line in path.read_text().splitlines():
        f = line.split()
        if not f or f[0].lower() not in ("car", "van"):
            continue
        v = [float(x) for x in f[1:15]]
        box.append(v[10:13] + [v[9], v[7], v[8], v[13]])
        ign.append(f[0].lower() == "van" or v[1] > 1 or v[0] > 0.3 or v[6] - v[4] <= 25)
    return np.array(box).reshape(-1, 7), np.array(ign, bool)


def to_kitti(boxes, scores, labels, K, T, cut):
    """result2kitti for one frame: boxes, scores and ignored flag of what can match a car."""
    boxes = np.asarray(boxes, float).reshape(-1, 9)
    scores = np.asarray(scores, float)          # as float32, 0.45 would compare differently
    k = np.isin(labels, WRITTEN) & (scores > cut)
    b, s, car = boxes[k], scores[k], np.isin(labels[k], CAR)
    x, y, z, w, l, h, yaw = b[:, :7].T
    c, sn = np.cos(yaw)[:, None], np.sin(yaw)[:, None]
    lx = l[:, None] / 2 * np.array([1, 1, -1, -1] * 2)
    ly = w[:, None] / 2 * np.array([1, -1, -1, 1] * 2)
    lz = h[:, None] * np.array([0] * 4 + [1] * 4)
    corners = np.stack([c * lx - sn * ly + x[:, None], sn * lx + c * ly + y[:, None],
                        lz + z[:, None]], 2)
    uv = (corners @ T[:3, :3].T + T[:3, 3]) @ K.T
    v = uv[..., 1] / uv[..., 2]                 # no test for corners behind the camera there
    top = np.round(np.maximum(v.min(1), 0), 4)
    bottom = np.round(np.minimum(v.max(1), IMAGE[1]), 4)
    # a small box is "ignored" whatever its class, so a small pedestrian can absorb a car
    ign = np.abs(bottom - top) < 25
    cam = b[:, :3] @ T[:3, :3].T + T[:3, 3]
    out = np.round(np.column_stack([cam, l, h, w, 0.5 * np.pi - yaw]), 4)
    s = np.array([round(v, 4) for v in s.tolist()])
    k = ign | car
    return out[k], s[k], ign[k]

# ---------------------------------------------------------------- overlaps


def rect(x, z, l, w, ry):
    """Corners, clockwise, as in rotate_iou.py."""
    c, s = math.cos(ry), math.sin(ry)
    return [(c * a + s * b + x, -s * a + c * b + z)
            for a, b in ((-l / 2, -w / 2), (-l / 2, w / 2), (l / 2, w / 2), (l / 2, -w / 2))]


def intersection(p, q):
    """Area of p clipped by each edge of the clockwise convex polygon q."""
    for k in range(4):
        (ax, ay), (bx, by) = q[k - 1], q[k]
        side = [(bx - ax) * (y - ay) - (by - ay) * (x - ax) for x, y in p]
        out = []
        for i in range(len(p)):
            d0, d1 = side[i - 1], side[i]
            if (d0 <= 0) != (d1 <= 0):
                t = d0 / (d0 - d1)
                out.append((p[i - 1][0] + t * (p[i][0] - p[i - 1][0]),
                            p[i - 1][1] + t * (p[i][1] - p[i - 1][1])))
            if d1 <= 0:
                out.append(p[i])
        p = out
        if not p:
            return 0.0
    return abs(sum(p[i - 1][0] * p[i][1] - p[i][0] * p[i - 1][1] for i in range(len(p)))) / 2


def overlaps(gt, dt):
    """{metric: per GT, [(detection, IoU)] above MIN_IOU, in detection order}."""
    out = {m: [[] for _ in gt] for m in METRICS}
    reach = np.hypot(gt[:, 3], gt[:, 5])[:, None] + np.hypot(dt[:, 3], dt[:, 5])
    near = np.hypot(gt[:, None, 0] - dt[:, 0], gt[:, None, 2] - dt[:, 2]) < reach / 2
    for i, j in np.argwhere(near).tolist():
        g, d = gt[i].tolist(), dt[j].tolist()
        inter = intersection(rect(d[0], d[2], d[3], d[5], d[6]), rect(g[0], g[2], g[3], g[5], g[6]))
        high = max(min(g[1], d[1]) - max(g[1] - g[4], d[1] - d[4]), 0.0)
        # float32 at the same places as the evaluator
        bev = float(np.float32(inter / (g[3] * g[5] + d[3] * d[5] - inter)))
        vol = high * float(np.float32(inter))
        vol = float(np.float32(vol / (g[3] * g[4] * g[5] + d[3] * d[4] * d[5] - vol)))
        for m, iou in zip(METRICS, (bev, vol)):
            if iou > MIN_IOU:
                out[m][i].append((j, iou))
    return out

# ---------------------------------------------------------------- matching and AP


def match_frame(cand, gt_ign, score, dt_ign):
    """compute_statistics_jit for one frame.

    Returns the scores that feed the recall thresholds (compute_fp=False), and
    [(score, change in TP, change in FP)] as the threshold falls (compute_fp=True).
    """
    pairs = [(i, c) for i, c in enumerate(cand) if c]
    score, dt_ign = score.tolist(), dt_ign.tolist()
    taken, matched = set(), []
    for i, c in pairs:
        free = [j for j, _ in c if j not in taken]
        if free:
            j = max(free, key=score.__getitem__)          # first of equals, as in the loop there
            taken.add(j)
            if not gt_ign[i] and not dt_ign[j]:
                matched.append(score[j])
    steps, last = [], (0, 0)
    for thr in sorted(set(score), reverse=True):
        taken, tp = set(), 0
        for i, c in pairs:
            det, best = -1, 0.0
            for j, iou in c:
                if j in taken or score[j] < thr:
                    continue
                if not dt_ign[j] and (iou > best or (det >= 0 and dt_ign[det])):
                    det, best = j, iou
                elif det < 0 and dt_ign[j]:
                    det = j
            if det >= 0:
                taken.add(det)
                tp += not gt_ign[i] and not dt_ign[det]
        fp = sum(s >= thr and not g and j not in taken
                 for j, (s, g) in enumerate(zip(score, dt_ign)))
        steps.append((thr, tp - last[0], fp - last[1]))
        last = tp, fp
    return matched, steps


def prepare(gts, dts):
    """{metric: arrays that ap() re-weights}, with scores in descending order."""
    raw = {m: ([], []) for m in METRICS}
    for f, ((gt, gt_ign), (dt, score, dt_ign)) in enumerate(zip(gts, dts, strict=True)):
        for m, cand in overlaps(gt, dt).items():
            matched, steps = match_frame(cand, gt_ign, score, dt_ign)
            raw[m][0].extend((s, f) for s in matched)
            raw[m][1].extend((s, f, tp, fp) for s, tp, fp in steps)
    out = {}
    for m, (matched, steps) in raw.items():
        matched = np.array(sorted(matched, reverse=True)).reshape(-1, 2)
        steps = np.array(sorted(steps, reverse=True)).reshape(-1, 4)
        # position of the last step whose score is >= each matched score
        at = np.searchsorted(-steps[:, 0], -matched[:, 0], side="right") - 1
        out[m] = (at, matched[:, 1].astype(int), *steps[:, 1:].T.astype(int))
    return out


def recall_points(n, npos):
    """get_thresholds: which of n matched scores, highest first, become thresholds."""
    out, i = [], 0
    for r in RECALL:
        i = max(i, min(int(r * npos - 1.5) - 1, n - 1))   # skips what the loop would reject
        while i < n - 1 and (i + 2) / npos - r < r - (i + 1) / npos:
            i += 1
        if i >= n:
            break
        out.append(i)
        i += 1
    return out


def ap(prepared, nvalid, weights):
    """R40 AP in percent, with frame f counted weights[f] times."""
    at, matched_frame, step_frame, dtp, dfp = prepared
    at = np.repeat(at, weights[matched_frame])
    if not len(at):
        return 0.0
    at = at[recall_points(len(at), int(nvalid @ weights))]
    w = weights[step_frame]
    tp, fp = np.cumsum(w * dtp)[at], np.cumsum(w * dfp)[at]
    prec = np.maximum.accumulate((tp / (tp + fp))[::-1])[::-1]
    return 100 * float(prec[1:].sum()) / 40               # R40 leaves out the first point

# ---------------------------------------------------------------- inputs


def load_data(root, names_root):
    """Frame numbers, calibration, labels, sequence and time per frame."""
    root = pathlib.Path(root)
    frames = sorted(int(p.stem) for p in (root / "label_2").glob("*.txt"))
    if not frames or frames[0] < HELD_OUT_END:
        raise SystemExit(f"no labels, or frames below {HELD_OUT_END}, which are held out")
    names = sorted(pathlib.Path(names_root).glob(         # only the names are used
        "a9_dataset_r02_s0*/a9_dataset_r02_s0*/labels_point_clouds/" + LID + "/*.json"))
    if frames[-1] >= len(names):
        raise SystemExit(f"frame {frames[-1]} but only {len(names)} files under {names_root}")
    calib, seqs, times = [], [], []
    for f in frames:
        K = json.loads((root / f"calib/camera_intrinsic/{f:06d}.json").read_text())["cam_K"]
        pose = json.loads((root / f"calib/virtuallidar_to_camera/{f:06d}.json").read_text())
        calib.append((np.reshape(K, (3, 3)), np.hstack([pose["rotation"], pose["translation"]])))
        sec, nsec = re.match(r"(\d+)_(\d+)", names[f].name).groups()
        seqs.append(names[f].parents[2].name[-3:])
        times.append(int(sec) + int(nsec) * 1e-9)
    labels = {sub: [read_labels(root / folder / f"{f:06d}.txt") for f in frames]
              for sub, (folder, _) in SUBSETS.items()}
    return frames, len(names), calib, labels, np.array(seqs), np.array(times)


def load_system(path, frames, total):
    out = load_outputs(path)
    if len(out) == total:
        out = [out[f] for f in frames]
    if len(out) != len(frames):
        raise SystemExit(f"{path}: {len(out)} results for {len(frames)} frames")
    return out

# ---------------------------------------------------------------- self-check


def self_check():
    def iou(a, b):
        i = intersection(rect(*a), rect(*b))
        return i / (a[2] * a[3] + b[2] * b[3] - i)

    assert np.isclose(iou((5, 9, 4, 2, 0.3), (5, 9, 4, 2, 0.3)), 1), "same box"
    assert np.isclose(iou((0, 0, 4, 2, 0), (2, 0, 4, 2, 0)), 1 / 3), "half shifted"
    assert np.isclose(iou((0, 0, 4, 2, 0), (0, 0, 4, 2, math.pi / 2)), 1 / 3), "crossed"
    assert np.isclose(intersection(rect(0, 0, 2, 2, 0), rect(0, 0, 2, 2, math.pi / 4)),
                      8 * (math.sqrt(2) - 1)), "octagon"
    assert iou((0, 0, 4, 2, 0), (9, 0, 4, 2, 1)) == 0, "apart"
    # a positive angle turns +x towards -z
    assert np.allclose(rect(0, 0, 2, 0, math.pi / 2)[2], (0, -1)), "direction"

    rng = np.random.default_rng(0)
    gts, dts = [], []
    for _ in range(60):
        n = rng.integers(1, 5)
        gt = np.column_stack([np.arange(n) * 5.0, np.full(n, 1.5), rng.uniform(10, 40, n),
                              np.full(n, 4.5), np.full(n, 1.5), np.full(n, 1.9),
                              rng.uniform(-3, 3, n)])
        dt = np.repeat(gt, 2, 0)
        dt[:, [0, 1, 2]] += rng.normal(0, 0.4, (2 * n, 3))
        gts.append((gt, rng.random(n) < 0.2))
        dts.append((dt, rng.permutation(1000)[:2 * n] / 1000, rng.random(2 * n) < 0.2))
    nvalid = np.array([(~g).sum() for _, g in gts])
    ones = np.ones(60, int)
    perfect = prepare(gts, [(g, rng.random(len(g)), i) for g, i in gts])
    noisy = prepare(gts, dts)
    w = resample([("q", f // 5) for f in range(60)], 1, 0)[0]
    rep = np.repeat(np.arange(60), w)
    again = prepare([gts[f] for f in rep], [dts[f] for f in rep])
    for m in METRICS:
        assert np.isclose(ap(perfect[m], nvalid, ones), 100), "perfect detector"
        assert 0 < ap(noisy[m], nvalid, ones) < 100, "noisy detector"
        assert np.isclose(ap(noisy[m], nvalid, w),
                          ap(again[m], nvalid[rep], np.ones(len(rep), int))), "replicate"
    print("self-check passed")

# ---------------------------------------------------------------- command line


def main() -> int:
    p = argparse.ArgumentParser(description=__doc__,
                                formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("systems", nargs="*", metavar="name=outputs.pkl")
    p.add_argument("--data", help="folder with label_2, label_caronly and calib")
    p.add_argument("--names", help="raw TUMTraf root; only its file names are read")
    p.add_argument("--block", default="2,5,10", help="block lengths in seconds")
    p.add_argument("--n", type=int, default=2000, help="bootstrap draws")
    p.add_argument("--seed", type=int, default=0)
    p.add_argument("--no-cut", action="store_true", help="keep predictions scoring 0.45 or less")
    p.add_argument("--self-check", action="store_true")
    args = p.parse_args()
    if args.self_check:
        self_check()
        return 0
    systems = dict(s.partition("=")[::2] for s in args.systems)
    if not (args.data and args.names and systems and all(systems.values())
            and len(systems) == len(args.systems)):
        p.error("need --data, --names and uniquely named name=outputs.pkl systems")

    frames, total, calib, labels, seqs, times = load_data(args.data, args.names)
    cut = -math.inf if args.no_cut else 0.45
    print(f"frames {frames[0]}..{frames[-1]} ({len(frames)}), Car IoU {MIN_IOU}, moderate, R40, "
          f"score cut {'none' if args.no_cut else cut}, {args.n} draws, seed {args.seed}")
    nvalid = {sub: np.array([(~ign).sum() for _, ign in gts]) for sub, gts in labels.items()}
    ones = np.ones(len(frames), int)
    prepared, point = {}, {}
    for name, path in systems.items():
        out = load_system(path, frames, total)
        for sub, (_, drop) in SUBSETS.items():
            dts = []
            for (b, s, c), (K, T) in zip(out, calib):
                k = ~np.isin(c, drop)
                dts.append(to_kitti(b[k], s[k], c[k], K, T, cut))
            for m, arrays in prepare(labels[sub], dts).items():
                prepared[name, sub, m] = arrays
                point[name, sub, m] = ap(arrays, nvalid[sub], ones)
        print(f"  {name:<12}" + "   ".join(
            f"{sub}: 3D {point[name, sub, '3D']:6.3f}  BEV {point[name, sub, 'BEV']:6.3f}"
            for sub in SUBSETS))

    for sec in map(float, args.block.split(",")):
        units = time_blocks(seqs, times, sec)
        W = resample(units, args.n, args.seed)
        boot = {k: np.array([ap(a, nvalid[k[1]], w) for w in W]) for k, a in prepared.items()}
        print(f"\ntime blocks of {sec:g} s: {len(set(units))} blocks")
        for a, b in itertools.combinations(systems, 2):
            for sub, m in itertools.product(SUBSETS, METRICS):
                d = boot[b, sub, m] - boot[a, sub, m]
                lo, hi = interval(d)
                print(f"  {b} - {a}  {sub:<9} {m:<3} {point[b, sub, m] - point[a, sub, m]:+7.3f}"
                      f"   95% [{lo:+7.3f}, {hi:+7.3f}]   draws <= 0: {100 * np.mean(d <= 0):.1f}%")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

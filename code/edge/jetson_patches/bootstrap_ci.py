"""Confidence intervals for Car centre-distance AP, and for the difference between systems.

Frames 0.1 s apart show the same cars, so single frames are never resampled. The unit
is a block of consecutive time inside one sequence (--block, seconds; blocks are drawn
within each sequence), or a whole sequence (--sequences). Every system is scored on the
same draw, so differences are paired. Intervals are 95% percentile bootstrap.

AP is cd_ap.py's definition. A prediction is matched only inside its own frame, so it
is matched once and each replicate just repeats it as often as its frame was drawn.

GT comes from the raw TUMTraf OpenLABEL files, with the same frame order, camera
scoping and car class as tumtraf_to_dair.py. Label files outside the requested frames
are not opened. numpy only: the prediction pickles are read without torch.

  python bootstrap_ci.py --labels raw/dataset/TUMTraf --start 540 --end 2160 \
      baseline=tumtraf_int8_outputs.pkl v5=yolo5_mono.pkl
  python bootstrap_ci.py --self-check

A pickle holds either every frame of the recording or exactly frames start..end-1.
"""
import argparse
import ast
import codecs
import collections
import io
import itertools
import json
import pathlib
import pickle
import re
import struct

import numpy as np

THRESHOLDS = (0.5, 1.0, 2.0, 4.0)
CAR_TYPES = {"CAR", "VAN", "EMERGENCY_VEHICLE"}       # what the evaluator calls "car"
CAR_LABEL = 0
X_RANGE, Y_RANGE = (0.0, 102.4), (-51.2, 51.2)        # point_cloud_range in the config
CAM = "s110_camera_basler_south1_8mm"
LID = "s110_lidar_ouster_south"
HELD_OUT_END = 540                                    # frames below this are held out

# ---------------------------------------------------------------- pickle loading

DTYPES = {"FloatStorage": "<f4", "DoubleStorage": "<f8", "HalfStorage": "<f2",
          "LongStorage": "<i8", "IntStorage": "<i4"}


class _Boxes:
    """Stands in for LiDARInstance3DBoxes: only its .tensor attribute is used."""


class _Inner(pickle.Unpickler):
    def find_class(self, module, name):
        if module.startswith("torch") and name in DTYPES:
            return DTYPES[name]
        if (module, name) == ("collections", "OrderedDict"):
            return collections.OrderedDict
        raise pickle.UnpicklingError(f"blocked {module}.{name}")


def _storage(blob):
    """torch's legacy storage serialisation, as a flat numpy array."""
    f, kinds = io.BytesIO(blob), {}

    def persistent(p):              # ('storage', type, key, location, numel, ...)
        kinds[p[2]] = p[1]
        return p[2]

    for _ in range(3):              # magic number, protocol version, system info
        _Inner(f).load()
    u = _Inner(f)
    u.persistent_load = persistent
    root, data = u.load(), {}
    for key in _Inner(f).load():
        n = struct.unpack("<q", f.read(8))[0]
        data[key] = np.frombuffer(f.read(n * np.dtype(kinds[key]).itemsize), kinds[key])
    return data[root]


def _tensor(storage, offset, size, stride, *_):
    idx = np.full(size, offset, np.int64)
    for step, grid in zip(stride, np.indices(size)):
        idx += step * grid
    return storage[idx]             # numpy bounds-checks a hostile offset or stride


class _Outer(pickle.Unpickler):
    ALLOWED = {
        ("mmdet3d.core.bbox.structures.lidar_box3d", "LiDARInstance3DBoxes"): _Boxes,
        ("torch._utils", "_rebuild_tensor_v2"): _tensor,
        ("torch.storage", "_load_from_bytes"): _storage,
        ("collections", "OrderedDict"): collections.OrderedDict,
        ("_codecs", "encode"): codecs.encode,
        ("numpy", "ndarray"): np.ndarray,
        ("numpy", "dtype"): np.dtype,
    }

    def find_class(self, module, name):
        if (module, name) in self.ALLOWED:
            return self.ALLOWED[module, name]
        if name == "_reconstruct" and module in ("numpy.core.multiarray", "numpy._core.multiarray"):
            return np.zeros(1).__reduce__()[0]
        raise pickle.UnpicklingError(f"blocked {module}.{name}")


def load_outputs(path):
    """[(boxes (n,9), scores, labels)] per frame."""
    with open(path, "rb") as fh:
        raw = _Outer(fh).load()
    return [(np.asarray(r["boxes_3d"].tensor), np.asarray(r["scores_3d"]),
             np.asarray(r["labels_3d"])) for r in raw]

# ---------------------------------------------------------------- ground truth


def _in_image(cub, R, t, K, W, H):
    """tumtraf_to_dair.py's camera scoping, on the unshifted cloud (same result)."""
    x, y, z, qx, qy, qz, qw, l, w, h = cub[:10]
    yaw = np.arctan2(2 * (qw * qz + qx * qy), 1 - 2 * (qy * qy + qz * qz))
    xc = np.array([1, 1, -1, -1, 1, 1, -1, -1]) * l / 2
    yc = np.array([1, -1, -1, 1, 1, -1, -1, 1]) * w / 2
    zc = np.array([1, 1, 1, 1, -1, -1, -1, -1]) * h / 2
    c, s = np.cos(yaw), np.sin(yaw)
    cam = np.stack([c * xc - s * yc + x, s * xc + c * yc + y, zc + z], 1) @ R.T + t
    front = cam[:, 2] > 0.1
    if not front.any():
        return False
    uv = cam[front] @ K.T
    uv = uv[:, :2] / uv[:, 2:3]
    lo, hi = np.maximum(uv.min(0), 0), np.minimum(uv.max(0), [W, H])
    return bool((hi > lo).all())


def in_range(xy):
    return ((xy[:, 0] >= X_RANGE[0]) & (xy[:, 0] <= X_RANGE[1])
            & (xy[:, 1] >= Y_RANGE[0]) & (xy[:, 1] <= Y_RANGE[1]))


def load_gt(root, start, end):
    """Car centres, sequence name and timestamp (s) for frames start..end-1."""
    files = sorted(pathlib.Path(root).glob(
        "a9_dataset_r02_s0*/a9_dataset_r02_s0*/labels_point_clouds/" + LID + "/*.json"))
    total = len(files)
    assert 0 <= start < end <= total, f"frames {start}..{end} of {total} label files"
    gts, seqs, times = [], [], []
    for path in files[start:end]:
        ol = json.loads(path.read_text(encoding="utf-8"))["openlabel"]
        T = np.array(ol["coordinate_systems"][CAM]["pose_wrt_parent"]["matrix4x4"]).reshape(4, 4)
        ip = ol["streams"][CAM]["stream_properties"]["intrinsics_pinhole"]
        K = np.array(ip["camera_matrix_3x4"]).reshape(3, 4)[:, :3]
        xy = []
        for ob in next(iter(ol["frames"].values())).get("objects", {}).values():
            od = ob["object_data"]
            cub = od.get("cuboid", {}).get("val")
            if cub and od["type"] in CAR_TYPES and _in_image(
                    cub, T[:3, :3], T[:3, 3], K, int(ip["width_px"]), int(ip["height_px"])):
                xy.append(cub[:2])
        xy = np.asarray(xy, np.float32).reshape(-1, 2)
        gts.append(xy[in_range(xy)])
        sec, nsec = re.match(r"(\d+)_(\d+)", path.name).groups()
        seqs.append(path.parents[2].name[-3:])
        times.append(int(sec) + int(nsec) * 1e-9)
    return gts, np.array(seqs), np.array(times), total

# ---------------------------------------------------------------- matching and AP


def car_predictions(outputs, min_score=None):
    """Concatenated (scores, frame, xy) of in-range car boxes, in cd_ap.py's order."""
    S, F, XY = [], [], []
    for i, (boxes, scores, labels) in enumerate(outputs):
        boxes = boxes.reshape(-1, boxes.shape[-1] if boxes.size else 9)
        k = (labels == CAR_LABEL) & in_range(boxes[:, :2])
        if min_score is not None:
            k &= scores > min_score
        S.append(scores[k])
        XY.append(boxes[k, :2])
        F.append(np.full(int(k.sum()), i))
    return np.concatenate(S), np.concatenate(F), np.concatenate(XY)


def match(scores, frames, xy, gts):
    """cd_ap.py's greedy matching. Returns frames in score order and tp (thr, n)."""
    order = np.argsort(-scores, kind="stable")
    tp = np.zeros((len(THRESHOLDS), len(order)))
    for t, thr in enumerate(THRESHOLDS):
        taken = [np.zeros(len(g), bool) for g in gts]
        for k, i in enumerate(order):
            f = frames[i]
            if len(gts[f]) == 0:
                continue
            d = np.linalg.norm(gts[f] - xy[i], axis=1)
            d[taken[f]] = np.inf
            j = int(np.argmin(d))
            if d[j] < thr:
                tp[t, k] = 1
                taken[f][j] = True
    return frames[order], tp


def ap_at(tp, npos):
    """cd_ap.py's precision/recall step: 101 points, floor 0.1, renormalised."""
    if npos == 0 or len(tp) == 0:
        return 0.0
    ctp = np.cumsum(tp)
    prec = ctp / np.arange(1, len(tp) + 1)
    prec_i = np.interp(np.linspace(0, 1, 101), ctp / npos, prec, right=0)[11:] - 0.1
    prec_i[prec_i < 0] = 0
    return float(np.mean(prec_i)) / 0.9


def score(matched, ngt, weights):
    """AP in percent per threshold, with frame i counted weights[i] times."""
    frames, tp = matched
    rep = np.repeat(np.arange(len(frames)), weights[frames])
    npos = int(ngt @ weights)
    return [100 * ap_at(row[rep], npos) for row in tp]

# ---------------------------------------------------------------- resampling


def time_blocks(seqs, times, seconds):
    """(stratum, unit) per frame: blocks of `seconds`, drawn within their sequence."""
    t0 = {q: times[seqs == q].min() for q in set(seqs)}
    return [(q, int((t - t0[q]) // seconds)) for q, t in zip(seqs, times)]


def whole_sequences(seqs):
    return [("all", q) for q in seqs]


def resample(units, n_boot, seed):
    """(n_boot, n_frames) frame weights: each stratum redraws its own units."""
    uniq = sorted(set(units))
    index = {u: k for k, u in enumerate(uniq)}
    of_frame = np.array([index[u] for u in units])
    strata = [np.array([k for k, u in enumerate(uniq) if u[0] == s])
              for s in sorted({u[0] for u in uniq})]
    rng = np.random.default_rng(seed)
    out = np.empty((n_boot, len(units)), np.int64)
    for b in range(n_boot):
        drawn = np.concatenate([rng.choice(ids, len(ids)) for ids in strata])
        out[b] = np.bincount(drawn, minlength=len(uniq))[of_frame]
    return out


def interval(x):
    return np.percentile(x, [2.5, 97.5])


def report(title, units, matched, ngt, n_boot, seed):
    W = resample(units, n_boot, seed)
    boot = {n: np.array([np.mean(score(m, ngt, w)) for w in W]) for n, m in matched.items()}
    point = {n: np.mean(score(m, ngt, np.ones(len(ngt), int))) for n, m in matched.items()}
    print(f"\n{title}: {len(set(units))} units, {n_boot} draws")
    for n in matched:
        lo, hi = interval(boot[n])
        print(f"  {n:<24} CD-AP {point[n]:6.2f}   95% [{lo:6.2f}, {hi:6.2f}]")
    for a, b in itertools.combinations(matched, 2):
        d = boot[b] - boot[a]
        lo, hi = interval(d)
        print(f"  {b + ' - ' + a:<24} diff  {point[b] - point[a]:+6.2f}   95% [{lo:+6.2f}, {hi:+6.2f}]"
              f"   draws <= 0: {100 * np.mean(d <= 0):.1f}%")

# ---------------------------------------------------------------- self-check


def self_check():
    # the reference is cd_ap.py's own function, lifted from its source (the module
    # itself imports mmcv and torch)
    tree = ast.parse(pathlib.Path(__file__).with_name("cd_ap.py").read_text(encoding="utf-8"))
    keep = [n for n in tree.body if (isinstance(n, ast.FunctionDef) and n.name == "nusc_ap")
            or (isinstance(n, ast.Assign) and "MIN_" in ast.dump(n.targets[0]))]
    ref = {"np": np}
    exec(compile(ast.Module(keep, []), "cd_ap.py", "exec"), ref)

    def reference(scores, frames, xy, gts, weights):
        """cd_ap on a dataset in which each drawn frame copy really is a frame."""
        ids = [f for f in range(len(gts)) for _ in range(weights[f])]
        S = np.concatenate([scores[frames == f] for f in ids])
        XY = np.concatenate([xy[frames == f] for f in ids])
        F = np.concatenate([np.full(int((frames == f).sum()), k) for k, f in enumerate(ids)])
        G = {k: gts[f] for k, f in enumerate(ids)}
        return [100 * ref["nusc_ap"](S, F, XY, G, t) for t in THRESHOLDS]

    rng = np.random.default_rng(1)
    for trial in range(20):
        gts = [rng.uniform(0, 30, (rng.integers(0, 6), 2)).astype(np.float32) for _ in range(30)]
        frames, xy = [], []
        for f, g in enumerate(gts):
            near = g[rng.random(len(g)) < 0.7] + rng.normal(0, 1.0, 2)
            junk = rng.uniform(0, 30, (rng.integers(0, 4), 2))
            p = np.concatenate([near.reshape(-1, 2), junk]).astype(np.float32)
            xy.append(p)
            frames += [f] * len(p)
        xy, frames = np.concatenate(xy), np.array(frames)
        ngt = np.array([len(g) for g in gts])
        ones = np.ones(len(gts), int)
        # ties: exact agreement, including which of two tied boxes goes first
        tied = rng.integers(0, 5, len(frames)) / 5.0
        assert np.allclose(score(match(tied, frames, xy, gts), ngt, ones),
                           reference(tied, frames, xy, gts, ones)), "point estimate"
        # distinct scores: a weighted replicate equals physically duplicated frames
        s = rng.random(len(frames))
        w = resample([("q", f // 5) for f in range(len(gts))], 1, trial)[0]
        assert np.allclose(score(match(s, frames, xy, gts), ngt, w),
                           reference(s, frames, xy, gts, w)), "replicate"

    seqs = np.repeat(["a", "b"], [40, 20])
    units = time_blocks(seqs, np.arange(60) * 0.1, 1.0)
    W = resample(units, 50, 0)
    assert (W == resample(units, 50, 0)).all(), "seeded"
    assert (W[:, :40].sum(1) == 40).all() and (W[:, 40:].sum(1) == 20).all(), "per sequence"
    assert all((W[:, k:k + 10] == W[:, [k]]).all() for k in range(0, 60, 10)), "whole blocks"
    assert set(np.unique(resample(whole_sequences(seqs), 50, 0)[:, 0])) <= {0, 1, 2}

    gts = [np.array([[10.0, 0.0]], np.float32)] * 60
    good = [(np.array([[10.0, 0, 0, 0, 0, 0, 0, 0, 0]]), np.array([0.9]), np.array([0]))] * 60
    bad = good[:20] + [(np.zeros((0, 9)), np.zeros(0), np.zeros(0, int))] * 40
    ngt = np.ones(60, int)
    a, b = (match(*car_predictions(o), gts) for o in (bad, good))
    assert np.allclose(score(b, ngt, np.ones(60, int)), 100), "perfect detector"
    diff = np.array([np.mean(score(b, ngt, w)) - np.mean(score(a, ngt, w)) for w in W])
    assert interval(diff)[0] > 0, "a better system must show a positive difference"
    assert car_predictions(good, min_score=0.9)[0].size == 0, "cut is strictly greater"

    try:
        _Outer(io.BytesIO(pickle.dumps(print))).load()
    except pickle.UnpicklingError:
        pass
    else:
        raise AssertionError("loader accepted a disallowed type")
    print("self-check passed")

# ---------------------------------------------------------------- command line


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("systems", nargs="*", metavar="name=outputs.pkl")
    ap.add_argument("--labels", help="raw TUMTraf root (holds a9_dataset_r02_s0*)")
    ap.add_argument("--start", type=int, help="first frame scored")
    ap.add_argument("--end", type=int, help="one past the last frame scored")
    ap.add_argument("--block", default="1,2,5,10,20",
                    help="block lengths in seconds, comma separated")
    ap.add_argument("--sequences", action="store_true", help="also resample whole sequences")
    ap.add_argument("--n", type=int, default=2000, help="bootstrap draws")
    ap.add_argument("--seed", type=int, default=0)
    ap.add_argument("--min-score", type=float, help="drop predictions scoring this or lower")
    ap.add_argument("--held-out", action="store_true",
                    help=f"required to score any frame below {HELD_OUT_END}")
    ap.add_argument("--self-check", action="store_true")
    args = ap.parse_args()
    if args.self_check:
        self_check()
        return 0
    if not args.systems or args.labels is None or args.start is None or args.end is None:
        ap.error("need --labels, --start, --end and at least one name=outputs.pkl")
    if args.start < HELD_OUT_END and not args.held_out:
        ap.error(f"frames below {HELD_OUT_END} are held out (see HELDOUT_PROTOCOL.md)")

    gts, seqs, times, total = load_gt(args.labels, args.start, args.end)
    ngt = np.array([len(g) for g in gts])
    ones = np.ones(len(gts), int)
    print(f"frames {args.start}..{args.end - 1}: {len(gts)} frames, {ngt.sum()} GT car, "
          f"score cut {args.min_score}, seed {args.seed}")
    matched = {}
    for spec in args.systems:
        name, sep, path = spec.partition("=")
        assert sep and name not in matched, f"bad or repeated system: {spec}"
        out = load_outputs(path)
        if len(out) == total:
            out = out[args.start:args.end]
        assert len(out) == len(gts), f"{name}: {len(out)} results for {len(gts)} frames"
        preds = car_predictions(out, args.min_score)
        matched[name] = match(*preds, gts)
        per = score(matched[name], ngt, ones)
        print(f"  {name}: {len(preds[0])} predictions  "
              + "  ".join(f"@{t:g}m {a:6.2f}" for t, a in zip(THRESHOLDS, per))
              + f"   | mean CD-AP {np.mean(per):6.2f}")

    print("\nby sequence (point estimates)")
    for q in sorted(set(seqs)):
        w = (seqs == q).astype(int)
        print(f"  {q}: {w.sum()} frames, {ngt @ w} GT  "
              + "  ".join(f"{n} {np.mean(score(m, ngt, w)):6.2f}" for n, m in matched.items()))

    for sec in map(float, args.block.split(",")):
        report(f"time blocks of {sec:g} s", time_blocks(seqs, times, sec),
               matched, ngt, args.n, args.seed)
    if args.sequences:
        report("whole sequences", whole_sequences(seqs), matched, ngt, args.n, args.seed)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

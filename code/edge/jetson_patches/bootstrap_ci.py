"""Confidence intervals for Car centre-distance AP, and for the difference between systems.

Frames 0.1 s apart show the same cars, so single frames are never resampled. The unit
is a block of consecutive time inside one sequence (--block, seconds; blocks are drawn
within each sequence), or a whole sequence (--sequences). Every system is scored on the
same draw, so differences are paired. Intervals are 95% percentile bootstrap.

Two block methods. The default resamples a fixed grid of blocks (method B). --circular adds
method C, the one a success rule uses: a block may start at any moment of its recording and
wraps round (see circular_blocks); 10,000 draws for each of the seeds 11, 22 and 33, pooled.
--iou DATA adds KITTI Car BEV and 3D AP@0.5 (merged car, truck, bus; moderate; cut 0.45) with
method C. It needs bootstrap_iou.py beside this file (branch jetson-experiments) and DATA
holding the evaluator's label_2 and calib of the scored frames.

AP is cd_ap.py's definition. A prediction is matched only inside its own frame, so it
is matched once; a replicate repeats it as often as its frame was drawn, ranked as a
dataset with copied frames would rank it (equal scores alternate by frame copy).
Also reported, descriptive only: one-to-one recall within 2 m at one false positive per
frame, per-sequence differences and the number of distinct cars.

GT comes from the raw TUMTraf OpenLABEL files, with the same frame order, camera
scoping and car class as tumtraf_to_dair.py. Label files outside the requested frames
are not opened. numpy only: the prediction pickles are read without torch.

  python bootstrap_ci.py --labels raw/dataset/TUMTraf --start 540 --end 2160 \
      baseline=tumtraf_int8_outputs.pkl v5=yolo5_mono.pkl
  python bootstrap_ci.py --self-check

A pickle holds either every frame of the recording or exactly frames start..end-1.

heldout_eval.sh also uses it on the board, before any label is scored:
  python3 bootstrap_ci.py --slice-infos val.pkl infos.pkl infos_fit.pkl --start 0 --end 540
  python3 bootstrap_ci.py --check-predictions infos.pkl --start 0 int8.pkl@0 v5=v5.pkl
To compare two prediction files exactly (frame tokens, classes, boxes, scores):
  python3 bootstrap_ci.py --same new.pkl stored.pkl@787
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
import tempfile
import types

import numpy as np

THRESHOLDS = (0.5, 1.0, 2.0, 4.0)
CAR_TYPES = {"CAR", "VAN", "EMERGENCY_VEHICLE"}       # what the evaluator calls "car"
CAR_LABEL = 0
X_RANGE, Y_RANGE = (0.0, 102.4), (-51.2, 51.2)        # point_cloud_range in the config
CAM = "s110_camera_basler_south1_8mm"
LID = "s110_lidar_ouster_south"
HELD_OUT_END = 540                                    # frames below this are held out
C_SEEDS, C_DRAWS = (11, 22, 33), 10000                # method C, fixed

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


def load_raw(path):
    with open(path, "rb") as fh:
        return _Outer(fh).load()


def load_outputs(path):
    """[(boxes (n,9), scores, labels)] per frame."""
    return [(np.asarray(r["boxes_3d"].tensor), np.asarray(r["scores_3d"]),
             np.asarray(r["labels_3d"])) for r in load_raw(path)]

# ---------------------------------------------------------------- board checks


# what a fit may read of an info entry: token, sensor files and calibration, never annotations
SENSOR_KEYS = ("sample_token", "timestamp", "scene_token", "cam_infos", "lidar_infos",
               "cam_sweeps", "lidar_sweeps", "sweeps")


def slice_infos(src, start, end, dst, fit_dst):
    """Frames start..end-1 of the board's info file, refused unless the tokens say so.

    dst keeps everything and is what scoring reads. fit_dst is what the fits' config points to:
    SENSOR_KEYS and an empty ann_infos (the loader only reads ann_infos to build ground truth,
    which it does not do in test mode).
    """
    with open(src, "rb") as fh:             # the board's own file, so plain pickle
        infos = pickle.load(fh)[start:end]
    frames = [int(i["sample_token"].rsplit("/", 1)[-1].split(".")[0]) for i in infos]
    assert frames == list(range(start, end)), f"{src} does not give frames {start}..{end - 1}"
    fit = [{**{k: i[k] for k in SENSOR_KEYS if k in i}, "ann_infos": []} for i in infos]
    for path, part in ((dst, infos), (fit_dst, fit)):
        with open(path, "wb") as fh:
            pickle.dump(part, fh)
    dropped = sorted(set().union(*infos) - set(SENSOR_KEYS))
    print(f"frames {start}..{end - 1}; withheld from the fits' file: {', '.join(dropped) or 'nothing'}")


def same_entries(a, b):
    """Raise unless both lists hold the same frames with exactly the same predictions."""
    assert len(a) == len(b) > 0, f"{len(a)} against {len(b)} frames"
    for x, y in zip(a, b):
        token = x["metas"]["token"]
        assert token == y["metas"]["token"], f"frame {token} against {y['metas']['token']}"
        for key in ("labels_3d", "boxes_3d", "scores_3d"):
            u, v = (np.asarray(e[key].tensor if key == "boxes_3d" else e[key]) for e in (x, y))
            assert np.array_equal(u, v), f"frame {token}: {key} differ"
    return sum(len(np.asarray(x["scores_3d"])) for x in a)


def check_entries(entries, tokens):
    """Raise unless there is exactly one well-formed prediction per token, in order."""
    assert len(set(tokens)) == len(tokens), "repeated frame token"
    assert len(entries) == len(tokens), f"{len(entries)} entries for {len(tokens)} frames"
    for r, token in zip(entries, tokens):
        assert r["metas"]["token"] == token, f"frame {token}: entry is for {r['metas']['token']}"
        b = np.asarray(r["boxes_3d"].tensor)
        s, labels = np.asarray(r["scores_3d"]), np.asarray(r["labels_3d"])
        assert b.ndim == 2 and b.shape[1] == 9, f"frame {token}: box shape {b.shape}, not (n, 9)"
        assert s.shape == labels.shape == (len(b),), f"frame {token}: boxes, scores, labels differ in number"
        assert np.isfinite(b).all() and np.isfinite(s).all(), f"frame {token}: non-finite box or score"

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
    """Car centres, track ids, sequence name and timestamp (s) for frames start..end-1."""
    files = sorted(pathlib.Path(root).glob(
        "a9_dataset_r02_s0*/a9_dataset_r02_s0*/labels_point_clouds/" + LID + "/*.json"))
    total = len(files)
    assert 0 <= start < end <= total, f"frames {start}..{end} of {total} label files"
    gts, ids, seqs, times = [], [], [], []
    for path in files[start:end]:
        ol = json.loads(path.read_text(encoding="utf-8"))["openlabel"]
        T = np.array(ol["coordinate_systems"][CAM]["pose_wrt_parent"]["matrix4x4"]).reshape(4, 4)
        ip = ol["streams"][CAM]["stream_properties"]["intrinsics_pinhole"]
        K = np.array(ip["camera_matrix_3x4"]).reshape(3, 4)[:, :3]
        xy, keys = [], []
        for key, ob in next(iter(ol["frames"].values())).get("objects", {}).items():
            od = ob["object_data"]
            cub = od.get("cuboid", {}).get("val")
            if cub and od["type"] in CAR_TYPES and _in_image(
                    cub, T[:3, :3], T[:3, 3], K, int(ip["width_px"]), int(ip["height_px"])):
                xy.append(cub[:2])
                keys.append(key)
        xy = np.asarray(xy, np.float32).reshape(-1, 2)
        gts.append(xy[in_range(xy)])
        ids.append([k for k, keep in zip(keys, in_range(xy)) if keep])
        sec, nsec = re.match(r"(\d+)_(\d+)", path.name).groups()
        seqs.append(path.parents[2].name[-3:])
        times.append(int(sec) + int(nsec) * 1e-9)
    return gts, ids, np.array(seqs), np.array(times), total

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
    """cd_ap.py's greedy matching. In score order: frames, tp (thr, n), tie run, scores.

    A run is the equal-scored detections of one frame, which are adjacent because
    predictions arrive frame by frame and the sort is stable.
    """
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
    f, s = frames[order], scores[order]
    run = np.cumsum(np.r_[True, (f[1:] != f[:-1]) | (s[1:] != s[:-1])])[:len(f)]
    return f, tp, run, s


def ap_at(tp, npos):
    """cd_ap.py's precision/recall step: 101 points, floor 0.1, renormalised."""
    if npos == 0 or len(tp) == 0:
        return 0.0
    ctp = np.cumsum(tp)
    prec = ctp / np.arange(1, len(tp) + 1)
    prec_i = np.interp(np.linspace(0, 1, 101), ctp / npos, prec, right=0)[11:] - 0.1
    prec_i[prec_i < 0] = 0
    return float(np.mean(prec_i)) / 0.9


def ranked(matched, weights):
    """Detection indices as a dataset with frame i copied weights[i] times ranks them.

    Within a run of equal scores the whole run is repeated (TP FP TP FP), not each
    detection (TP TP FP FP).
    """
    frames, _, run, _ = matched
    reps = weights[frames]
    rep = np.repeat(np.arange(len(frames)), reps)
    copy = np.arange(len(rep)) - np.repeat(np.cumsum(reps) - reps, reps)
    return rep[np.lexsort((copy, run[rep]))]


def score(matched, ngt, weights):
    """AP in percent per threshold, with frame i counted weights[i] times."""
    rep = ranked(matched, weights)
    npos = int(ngt @ weights)
    return [100 * ap_at(row[rep], npos) for row in matched[1]]


def recall_1fp(matched, ngt, weights):
    """Percent of cars found one-to-one within 2 m before false positives exceed one per
    frame. Equal scores stand or fall together, since no threshold separates them."""
    rep = ranked(matched, weights)
    tp, s = matched[1][THRESHOLDS.index(2.0)][rep], matched[3][rep]
    over = np.flatnonzero(np.cumsum(tp == 0) > weights.sum())
    end = np.searchsorted(-s, -s[over[0]]) if len(over) else len(s)
    return 100 * tp[:end].sum() / max(int(ngt @ weights), 1)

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


def circular_blocks(seqs, times, seconds, n_boot, seed):
    """Method C (checker/AUDIT_bootstrap.md). Each recording is a circle in time: blocks of
    `seconds` start anywhere in it, and the last is cut short so that one draw covers exactly
    the recording's duration. Every frame's expected weight is 1, also where frames are missing."""
    rng = np.random.default_rng(seed)
    W = np.zeros((n_boot, len(seqs)), np.int64)
    for q in sorted(set(seqs)):
        ix = np.flatnonzero(seqs == q)
        t, n = times[ix] - times[ix[0]], len(ix)
        span = t[-1] + 0.1                              # the last frame lasts one period
        if seconds >= span:
            W[:, ix] = 1
            continue
        k = int(span // seconds)
        length = np.r_[np.full(k, seconds), span - k * seconds]
        start = rng.uniform(0, span, (n_boot, k + 1))
        end = start + length
        row = np.repeat(np.arange(n_boot), k + 1)
        wrap = end.ravel() > span
        edge = np.zeros((n_boot, n + 1), np.int64)      # +1 where a block begins, -1 past its end
        np.add.at(edge, (row, np.searchsorted(t, start.ravel())), 1)
        np.add.at(edge, (row, np.where(wrap, n, np.searchsorted(t, end.ravel()))), -1)
        np.add.at(edge, (row[wrap], 0), 1)
        np.add.at(edge, (row[wrap], np.searchsorted(t, end.ravel()[wrap] - span)), -1)
        W[:, ix] = edge.cumsum(1)[:, :n]
    return W


def interval(x):
    return np.percentile(x, [2.5, 97.5])


def report(title, W, scorers, label):
    """Point values and paired intervals of scorers {system: f(frame weights)} over the draws W."""
    point = {n: f(np.ones(W.shape[1], int)) for n, f in scorers.items()}
    boot = {n: np.array([f(w) for w in W]) for n, f in scorers.items()}
    print(f"\n{title}: {len(W)} draws")
    matched = scorers
    for n in matched:
        lo, hi = interval(boot[n])
        print(f"  {n:<24} {label} {point[n]:6.2f}   95% [{lo:6.2f}, {hi:6.2f}]")
    for a, b in itertools.combinations(matched, 2):
        d = boot[b] - boot[a]
        lo, hi = interval(d)
        print(f"  {b + ' - ' + a:<24} diff  {point[b] - point[a]:+6.2f}   95% [{lo:+6.2f}, {hi:+6.2f}]"
              f"   draws <= 0: {100 * np.mean(d <= 0):.1f}%")

# ---------------------------------------------------------------- self-check


def iou_scorers(data, frames, outputs):
    """{metric: {system: f(frame weights) -> AP}} by bootstrap_iou.py's copy of the evaluator."""
    import bootstrap_iou as iou
    root = pathlib.Path(data)
    gts = [iou.read_labels(root / f"label_2/{f:06d}.txt") for f in frames]
    calib = []
    for f in frames:
        K = json.loads((root / f"calib/camera_intrinsic/{f:06d}.json").read_text())["cam_K"]
        pose = json.loads((root / f"calib/virtuallidar_to_camera/{f:06d}.json").read_text())
        calib.append((np.reshape(K, (3, 3)), np.hstack([pose["rotation"], pose["translation"]])))
    nvalid = np.array([(~ignored).sum() for _, ignored in gts])
    out = {"3D": {}, "BEV": {}}
    for name, system in outputs.items():
        dts = [iou.to_kitti(b, s, c, K, T, 0.45) for (b, s, c), (K, T) in zip(system, calib)]
        prepared = iou.prepare(gts, dts)
        for metric in out:
            out[metric][name] = lambda w, a=prepared[metric]: iou.ap(a, nvalid, w)
    return out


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
        # a weighted replicate equals physically duplicated frames, ties or not
        w = resample([("q", f // 5) for f in range(len(gts))], 1, trial)[0]
        for s in (rng.random(len(frames)), tied):
            assert np.allclose(score(match(s, frames, xy, gts), ngt, w),
                               reference(s, frames, xy, gts, w)), "replicate"

    # one TP and one FP tied, frame drawn twice: TP FP TP FP, not TP TP FP FP
    one = match(np.array([0.7, 0.7]), np.array([0, 0]), np.array([[0.0, 0], [9, 0]]), [np.zeros((1, 2))])
    assert one[1][0][ranked(one, np.array([2]))].tolist() == [1, 0, 1, 0]
    # recall at 1 FP/frame: a tie group that crosses the budget is left out whole
    m = match(np.array([0.9, 0.5, 0.5, 0.5]), np.zeros(4, int),
              np.array([[0.0, 0], [9, 0], [20, 0], [5, 0]]), [np.array([[0.0, 0], [5.0, 0]])])
    assert recall_1fp(m, np.array([2]), np.array([1])) == 50

    def entry(token, width=9, value=0.0):
        boxes = types.SimpleNamespace(tensor=np.full((1, width), value))
        return {"metas": {"token": token}, "boxes_3d": boxes,
                "scores_3d": np.array([0.5]), "labels_3d": np.array([0])}

    check_entries([entry("a"), entry("b")], ["a", "b"])
    for entries in ([entry("b"), entry("a")], [entry("a")], [entry("a"), entry("a")],
                    [entry("a"), entry("b", width=7)], [entry("a"), entry("b", value=np.nan)]):
        try:
            check_entries(entries, ["a", "b"])
        except AssertionError:
            pass
        else:
            raise AssertionError("bad predictions accepted")

    pair = [entry("a"), entry("b")]
    assert same_entries(pair, [entry("a"), entry("b")]) == 2
    for other in ([entry("b"), entry("a")], [entry("a")], [entry("a"), entry("b", value=1.0)],
                  [entry("a"), {**entry("b"), "labels_3d": np.array([1])}],
                  [entry("a"), {**entry("b"), "scores_3d": np.array([0.6])}]):
        try:
            same_entries(pair, other)
        except AssertionError:
            pass
        else:
            raise AssertionError("different predictions called the same")

    with tempfile.TemporaryDirectory() as tmp:
        src, full, fit = (str(pathlib.Path(tmp) / n) for n in ("all.pkl", "full.pkl", "fit.pkl"))
        with open(src, "wb") as fh:
            pickle.dump([{"sample_token": f"image/{k:06d}.jpg", "cam_infos": k, "ann_infos": [k], "gt_names": k}
                         for k in range(10)], fh)
        slice_infos(src, 3, 6, full, fit)
        with open(full, "rb") as a, open(fit, "rb") as b:
            a, b = pickle.load(a), pickle.load(b)
        assert len(a) == len(b) == 3 and a[0]["ann_infos"] == [3], "full slice"
        assert set(b[0]) == {"sample_token", "cam_infos", "ann_infos"} and b[0]["ann_infos"] == [], "fit slice"

    # method C: seeded, every frame's expected weight 1 despite a gap, a long block takes all
    seqs = np.repeat(["a", "b"], [300, 100])
    times = np.r_[np.arange(300) * 0.1 + (np.arange(300) >= 150) * 3.0, np.arange(100) * 0.1]
    W = circular_blocks(seqs, times, 5.0, 4000, 11)
    assert (W == circular_blocks(seqs, times, 5.0, 4000, 11)).all(), "seeded"
    assert np.abs(W.mean(0) - 1).max() < 0.1, "equal expected weights"
    assert (circular_blocks(seqs, times, 60.0, 3, 11) == 1).all(), "block longer than the recording"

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
    ap.add_argument("--n", type=int, default=2000, help="bootstrap draws (method B)")
    ap.add_argument("--circular", action="store_true", help="also method C, the success rule's")
    ap.add_argument("--iou", metavar="DATA", help="also BEV and 3D AP@0.5 by method C")
    ap.add_argument("--seed", type=int, default=0)
    ap.add_argument("--min-score", type=float, help="drop predictions scoring this or lower")
    ap.add_argument("--held-out", action="store_true",
                    help=f"required to score any frame below {HELD_OUT_END}")
    ap.add_argument("--self-check", action="store_true")
    ap.add_argument("--slice-infos", nargs=3, metavar=("SRC", "DST", "FIT_DST"))
    ap.add_argument("--same", nargs=2, metavar=("A", "B[@first]"),
                    help="with @first, A is compared with as many entries of B from there")
    ap.add_argument("--check-predictions", metavar="INFOS",
                    help="systems are name=pkl, or name=pkl@first_entry for a longer pickle")
    args = ap.parse_args()
    if args.self_check:
        self_check()
        return 0
    if args.slice_infos:
        slice_infos(args.slice_infos[0], args.start, args.end, *args.slice_infos[1:])
        return 0
    if args.same:
        path, at, first = args.same[1].partition("@")
        a, b = load_raw(args.same[0]), load_raw(path)
        if at:
            b = b[int(first):int(first) + len(a)]
        print(f"IDENTICAL {len(a)} frames, {same_entries(a, b)} boxes")
        return 0
    if args.check_predictions:
        with open(args.check_predictions, "rb") as fh:
            tokens = [i["sample_token"] for i in pickle.load(fh)]
        for spec in args.systems:
            name, _, path = spec.partition("=")
            path, at, offset = path.partition("@")
            entries = load_raw(path)
            if at:
                entries = entries[int(offset):int(offset) + len(tokens)]
            check_entries(entries, tokens)
            print(f"{name}: {len(entries)} frames match the tokens, boxes (n, 9), all finite")
        return 0
    if not args.systems or args.labels is None or args.start is None or args.end is None:
        ap.error("need --labels, --start, --end and at least one name=outputs.pkl")
    if args.start < HELD_OUT_END and not args.held_out:
        ap.error(f"frames below {HELD_OUT_END} are held out (see HELDOUT_PROTOCOL.md)")

    gts, ids, seqs, times, total = load_gt(args.labels, args.start, args.end)
    ngt = np.array([len(g) for g in gts])
    ones = np.ones(len(gts), int)
    def cars(q=None):
        return len({(seqs[i], k) for i, keys in enumerate(ids) if q in (None, seqs[i]) for k in keys})

    print(f"frames {args.start}..{args.end - 1}: {len(gts)} frames, {ngt.sum()} GT car, "
          f"{cars()} distinct cars, score cut {args.min_score}, seed {args.seed}")
    matched, outputs = {}, {}
    for spec in args.systems:
        name, sep, path = spec.partition("=")
        assert sep and name not in matched, f"bad or repeated system: {spec}"
        out = load_outputs(path)
        if len(out) == total:
            out = out[args.start:args.end]
        assert len(out) == len(gts), f"{name}: {len(out)} results for {len(gts)} frames"
        outputs[name] = out
        preds = car_predictions(out, args.min_score)
        matched[name] = match(*preds, gts)
        per = score(matched[name], ngt, ones)
        print(f"  {name}: {len(preds[0])} predictions  "
              + "  ".join(f"@{t:g}m {a:6.2f}" for t, a in zip(THRESHOLDS, per))
              + f"   | mean CD-AP {np.mean(per):6.2f}"
              + f"   | recall@1FP/frame {recall_1fp(matched[name], ngt, ones):5.1f}")

    print("\nby sequence (point estimates): CD-AP, and recall@1FP/frame in brackets")
    for q in sorted(set(seqs)):
        w = (seqs == q).astype(int)
        cd = {n: np.mean(score(m, ngt, w)) for n, m in matched.items()}
        rec = {n: recall_1fp(m, ngt, w) for n, m in matched.items()}
        print(f"  {q}: {w.sum()} frames, {ngt @ w} GT, {cars(q)} distinct cars  "
              + "  ".join(f"{n} {cd[n]:6.2f} ({rec[n]:.1f})" for n in matched))
        for a, b in itertools.combinations(matched, 2):
            print(f"      {b + ' - ' + a:<24} diff {cd[b] - cd[a]:+6.2f} ({rec[b] - rec[a]:+.1f})")

    seconds = [float(x) for x in args.block.split(",")]
    cd = {n: lambda w, m=m: np.mean(score(m, ngt, w)) for n, m in matched.items()}
    for sec in seconds:
        units = time_blocks(seqs, times, sec)
        report(f"method B, blocks of {sec:g} s ({len(set(units))} blocks)",
               resample(units, args.n, args.seed), cd, "CD-AP")
    if args.sequences:
        report("whole sequences", resample(whole_sequences(seqs), args.n, args.seed), cd, "CD-AP")

    scorers = {"CD-AP": cd} if args.circular else {}
    if args.iou:
        iou = iou_scorers(args.iou, range(args.start, args.end), outputs)
        scorers.update({f"{m} AP@0.5": iou[m] for m in ("3D", "BEV")})
    for sec in seconds:
        W = np.concatenate([circular_blocks(seqs, times, sec, C_DRAWS, seed) for seed in C_SEEDS]) if scorers else None
        for metric, table in scorers.items():
            report(f"method C, blocks of {sec:g} s, {metric}", W, table, metric)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

"""Count RF additions to T4b without opening any target labels or running a scorer.

Run after the T1 both-LiDAR fit. Put T1 final, T2 second_camera and T4b
lidar_det on PYTHONPATH. The fitted pickle replaces cars during assembly,
so only use it as the source of additions. Start the output from T4b.
"""
from collections import Counter
import copy
import json
import os
from pathlib import Path
import pickle
import sys

import numpy as np


def new_cars(boxes, base, classes):
    """Any T4b vehicle excludes every RF centre closer than 2 m, at any score."""
    vehicles = base[np.isin(classes, [0, 1, 3]), :2]
    d = boxes[:, None, :2].astype(float) - vehicles
    return (np.hypot(d[..., 0], d[..., 1]) >= 2.).all(axis=1)


def track_info(xy, t, start, end):
    reach = float(np.linalg.norm(xy - xy[0], axis=1).max())
    margin = float(max(t[0] - start, end - t[-1]))
    return dict(seconds=float(t[-1] - t[0]), reach=reach,
                stationary=reach < 2 and margin == 0,
                slack=reach < 2 and margin <= 1)


def identities(props, rec, times):
    """Replay assembly's associations, before filtering. Georank changes only
    column 5 of to_dets, which geom.track does not use. Check every emitted xy.
    """
    import assemble
    import geom
    import refit

    opt = refit.opt(list(rec.values()))
    ids, tracks = [[] for _ in props], {}
    for name, (lo, hi) in rec.items():
        dets = assemble.to_dets(props[lo:hi], opt.mono_weight)
        for tr in geom.track(dets, times[lo:hi]):
            key = len(tracks)
            f = lo + tr["frames"]
            xy = tr["state"][:, :2]
            hit = tr["det"] >= 0
            keep = hit | geom.fillable(hit, times[f], opt.fill)
            tracks[key] = dict(recording=name, first=int(f[0])+540, last=int(f[-1])+540,
                               hits=int(hit.sum()), emitted=int(keep.sum()),
                               **track_info(xy, times[f], times[lo], times[hi-1]))
            for i, centre in zip(f[keep], xy[keep]):
                ids[i].append((key, centre))
    return ids, tracks


def summary(rows, tracks):
    counts = Counter(r["track"] for r in rows)
    supported = [r for r in rows if r["points"] >= 5]
    strong = [r for r in supported if r["score"] > .35]
    result = dict(new=len(rows), above45=sum(r["score"] > .45 for r in rows),
                  five=len(supported), five45=sum(r["score"] > .45 for r in supported),
                  five35=len(strong), tracks=len(counts))
    for field in ("stationary", "slack"):
        excluded = {k for k in counts if tracks[k][field]}
        eligible = Counter(r["track"] for r in strong if r["track"] not in excluded)
        result[field] = dict(tracks=len(excluded), boxes=sum(counts[k] for k in excluded),
                             eligible=sum(eligible.values()), eligible_tracks=len(eligible),
                             by_track=eligible.most_common())
    if counts:
        for field in ("seconds", "emitted", "added"):
            values = [counts[k] if field == "added" else tracks[k][field] for k in counts]
            result[field] = np.percentile(values, [0, 50, 90, 100]).tolist()
    return result


def passed(night):
    gate = night["stationary"]
    return gate["eligible"] >= 100 and gate["eligible_tracks"] >= 2


def arrays(row):
    return row["boxes_3d"].tensor, row["scores_3d"], row["labels_3d"]


def append(base, fitted, indices):
    import torch
    out = copy.deepcopy(base)
    b, s, c = [torch.cat((x, y[indices])) for x, y in zip(arrays(base), arrays(fitted))]
    out["boxes_3d"].tensor, out["scores_3d"], out["labels_3d"] = b, s, c
    return out


def main(config, t4b, folder):
    import mmcv
    import torch
    import checks
    import join
    import propose as R

    if os.environ.get("LIDARS") != "both":
        raise ValueError("Need both LiDARs")
    _, R.ds = R.dev.dev_dataset(config)
    tokens = R.dev.tokens(R.ds.infos)
    numbers = R.frames.numbers(tokens)
    if numbers != list(range(540, 2160)):
        raise ValueError("Only development frames are allowed")
    for n, info in zip(numbers, R.ds.infos):
        if int(Path(info["lidar_infos"]["LIDAR_TOP"]["filename"]).stem) != n:
            raise ValueError("Mismatched point cloud")
    rec = R.frames.recordings(tokens)
    assert set(rec) == {"s02", "s03", "s04"}
    base, fitted = mmcv.load(t4b), mmcv.load(str(folder/"fitted.pkl"))
    with (folder/"fitted.pkl.work"/"boxes.props").open("rb") as stream:
        data = pickle.load(stream)
    assert data["tokens"] == tokens and data["schema"] == 4
    assert data["args"]["min_conf"] == .30 and len(data["props"]) == len(tokens)
    for run in (base, fitted):
        assert [r["metas"]["token"] for r in run] == tokens
    ids, tracks = identities(data["props"], rec, R.frames.times(tokens))
    rows, outputs = [], []
    calib = Path(R.ds.data_root)/"calib"
    xmin, xmax, ymin, ymax = join.RANGE
    for i, (n, ours, other) in enumerate(zip(numbers, base, fitted)):
        a, _, labels = arrays(ours)
        b, score, cls = arrays(other)
        car = np.flatnonzero(cls.numpy() == 0)
        boxes = b.numpy()[car]
        xy = np.array([v for _, v in ids[i]], np.float32).reshape(-1, 2)
        assert np.array_equal(xy, boxes[:, :2]), f"Track mismatch at {n}"
        assert np.isfinite(boxes).all() and np.isfinite(score.numpy()).all()
        new = new_cars(boxes, a.numpy(), labels.numpy())
        keep = []
        if new.any():
            K, T = join.shipped(calib, n)
            for j in np.flatnonzero(new):
                x, y = boxes[j, :2]
                if xmin <= x <= xmax and ymin <= y <= ymax and join.touches(boxes[j], K, T):
                    keep.append(j)
        if keep:
            points = R.load(i)[0]
            for j in keep:
                rows.append(dict(frame=n, track=ids[i][j][0], score=float(score[car[j]]),
                                 points=int(checks.inside(points, boxes[j].astype(float)).sum())))
        outputs.append(append(ours, other, car[keep].tolist()))
    path = str(folder/"joined.pkl")
    mmcv.dump(outputs, path)
    saved = mmcv.load(path)
    assert len(saved) == len(base)
    for before, after in zip(base, saved):
        assert before["metas"]["token"] == after["metas"]["token"]
        for x, y in zip(arrays(before), arrays(after)):
            assert x.dtype == y.dtype and torch.equal(x, y[:len(x)])
    assert sum(len(arrays(b)[1])-len(arrays(a)[1]) for a, b in zip(base, saved)) == len(rows)
    report = {}
    for period, night in (("day", False), ("night", True)):
        part = [r for r in rows if (tracks[r["track"]]["recording"] == "s04") == night]
        report[period] = summary(part, tracks)
    report["passed"] = passed(report["night"])
    print(json.dumps(report))
    (folder/"counts.json").write_text(json.dumps(dict(report=report, tracks=tracks, rows=rows),
                                                allow_nan=False))


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2], Path(sys.argv[3]))

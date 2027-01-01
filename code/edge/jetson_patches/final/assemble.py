"""Stage 2: turn proposals into scored predictions. Defaults reproduce teacher v5's ranking.

--track links boxes across frames and smooths them (offline: it uses future frames). A
track's boxes share one size and one confidence, take their heading from motion, and short
gaps are filled. V2XFusion's non-car predictions pass through untouched, as in v5.

  python3 assemble.py props.pkl --base tumtraf_int8_outputs.pkl --out preds.pkl [--track]
"""
import argparse
import copy
import json
import pickle

import mmcv
import numpy as np
import torch

import frames
import geom
import places

CAR = 0                                    # index in the config's object_classes


SIGMA = {0: (0.6, 0.4), 1: (2.0, 0.6), 2: (0.6, 0.6), 3: (0.6, 0.6)}   # metres along / across the ray, by box kind
# generic: LiDAR pins depth to about half a car width; a ground-plane lift does not


def fuse(p, r, add):
    """Merge V2XFusion's cars into the teacher's. The two share no training data or cues, so
    a pair within 2 m is averaged by inverse variance and its confidences combine as
    independent evidence. Unmatched V2XFusion cars join only with add, at half score."""
    k = r["labels_3d"].numpy() == CAR
    B, S = r["boxes_3d"].tensor.numpy()[k], r["scores_3d"].numpy()[k]
    p, used, new = p.copy(), set(), []
    for i in np.argsort(-S, kind="stable"):
        d = np.hypot(*(p[:, :2] - B[i, :2]).T) if len(p) else np.zeros(0)
        d[list(used)] = np.inf
        if len(d) and d.min() < 2.0:
            j = int(d.argmin()); used.add(j)
            Ca, Cb = (np.linalg.inv(geom.meas_cov(x[:2], *SIGMA[q])) for x, q in ((p[j], int(p[j, 10])), (B[i], 2)))
            p[j, :2] = np.linalg.solve(Ca + Cb, Ca @ p[j, :2] + Cb @ B[i, :2])
            p[j, 9] = 1 - (1 - p[j, 9]) * (1 - S[i])
        elif add:
            new.append(np.r_[B[i], 0.5 * S[i], 2, 0, 0, 0, 0, 0, 0, CAR, np.nan])
    return np.r_[p, np.array(new, np.float32)] if new else p


def source_features(c, q, n):
    """Must equal source_rank.features: confidence, projected IoU and points of a fitted box."""
    c = np.clip(c, 0.01, 0.99)
    return np.c_[np.ones(len(c)), np.log(c / (1 - c)), np.log(np.clip(q, 0.05, 1)), np.log1p(np.minimum(n, 50))]


def to_dets(P, mono_weight):
    """Proposal rows as geom.track wants them: x, y, two sigmas, confidence with v5's weights."""
    return [np.c_[p[:, :2], np.array([SIGMA[int(q)] for q in p[:, 10]]).reshape(-1, 2),
                  p[:, 9] * np.where(p[:, 10] == 1, mono_weight, 1.0)] for p in P]


def delayed(tr, P, lo, times, a, out):
    """tracked() for a live system: every value uses detections up to --lag seconds later only.

    Heading: direction of travel, else the last one it had while moving, else the average
    fitted heading so far. Size and confidence: the track so far. Nothing is filled.
    """
    t = times[lo + tr["frames"]]; X, H = geom.lagged_states(tr, t, a.lag)
    ok, last = tr["det"] >= 0, None
    R = np.array([P[f][d] if d >= 0 else np.full(19, np.nan) for f, d in zip(tr["frames"], tr["det"])])
    w = R[:, 9] * np.where(R[:, 10] == 1, a.mono_weight, 1.0); fast = 0
    for k, h in enumerate(H):
        v = X[k, 2:]
        drove = not a.parked or h < 10 or not geom.is_still(dict(state=np.r_[X[:k + 1], X[k:k + 1]]))
        if np.hypot(*v) > 2.0 and (not a.sure or geom.sure_speed(v, tr["post"][k][1])):
            fast += 1
            if fast >= 3 and drove:
                last = np.arctan2(v[1], v[0])
        if not ok[k]:
            continue
        s = np.where(ok[:h + 1])[0]
        yaw = last if last is not None else geom.axial_mean(R[s, 6], R[s, 9] * np.where(R[s, 10] == 1, 0.3, 1.0))
        conf = w[s].mean() * min(1.0, len(s) / a.min_hits)
        if (R[s, 10] == 3).mean() > 0.5:
            conf = a.lidar_conf if fast >= 3 and len(s) >= 10 else 0.05
        kind = np.bincount(R[s, 17].astype(int), weights=w[s] + 1e-6).argmax()
        out[lo + tr["frames"][k]].append(np.r_[R[k, :2] if a.own_xy else X[k, :2], R[k, 2], np.median(R[s, 3:6], 0), yaw, 0, 0, conf, kind])


def steady(conf, tr, ok, t, start, end, full):
    """The score of a car that waits while the recording begins or ends. A visit's score is the mean of its views. That is fair if the
    whole visit was seen. Here only the waiting was, from one spot, so its views all repeat one look at the car. Steady sight is then
    evidence of its own: after `full` seconds it counts as a second, independent look, as in fuse(); shorter sight counts in part.
    Every gap takes `full` seconds away, because a box that comes and goes is at the limit of what can be seen, however long it waits."""
    f = np.where(ok)[0]; a, b = t[f[0]], t[f[-1]]
    if (a - start >= 1 and end - b >= 1) or not geom.is_still(tr):                       # 1 s: the tracker's longest gap
        return conf
    gaps = (np.diff(tr["frames"][f]) > 1).sum()
    return 1 - (1 - min(conf, 1)) ** (1 + min(1, max(0, (b - a) / full - gaps)))


def tracked(props, times, a):
    out = [[] for _ in props]
    for lo, hi in a.seq:
        P = props[lo:min(hi, len(props))]
        if not P:
            continue
        for tr in geom.track(to_dets(P, a.mono_weight), times[lo:lo + len(P)]):
            if a.lag >= 0:
                delayed(tr, P, lo, times, a, out)
                continue
            ok = tr["det"] >= 0
            R = np.array([P[f][d] if d >= 0 else np.full(19, np.nan) for f, d in zip(tr["frames"], tr["det"])])
            yaw = geom.track_yaw(tr, R[:, 6], R[:, 9] * np.where(R[:, 10] == 1, 0.3, 1.0), guard=bool(a.parked))
            seen = [a.still[k] for k in zip((lo + tr["frames"]).tolist(), tr["det"].tolist()) if k in a.still]
            if seen:                                          # never moved: heading from its piled-up points
                yaw = np.full(len(yaw), geom.axial_mean(np.array(seen), np.ones(len(seen))))
            went = getattr(a, "places", None) and a.places.waiting(times[lo + tr["frames"][ok]], tr["state"][ok, :2], R[ok])
            if went is not None:                               # waits, and others drove there: their direction
                yaw = np.full(len(yaw), went)
            size = np.nanmedian(R[:, 3:6], 0)
            w = R[:, 9] * np.where(R[:, 10] == 1, a.mono_weight, 1.0)      # v5's weights
            conf = np.nanmean(w) * min(1.0, ok.sum() / a.min_hits)
            if (R[ok, 10] == 3).mean() > 0.5:
                # seen by LiDAR alone: a vehicle if it is longer than a bicycle (propose.seeds),
                # lasts a second and moves faster than anyone walks; otherwise ranked last
                fast = np.hypot(*tr["state"][:, 2:].T).max() > 3.0
                conf = a.lidar_conf if fast and ok.sum() >= 10 else 0.05
            t = times[lo + tr["frames"]]
            if getattr(a, "steady", 0):
                conf = steady(conf, tr, ok, t, times[lo], times[lo + len(P) - 1], a.steady)
            z = np.interp(t, t[ok], R[ok, 2])
            kind = np.bincount(R[ok, 17].astype(int), weights=w[ok]).argmax()
            fill = geom.fillable(ok, t, a.fill)
            for k, f in enumerate(tr["frames"]):
                if not (ok[k] or fill[k]):
                    continue
                a.filled += not ok[k]
                s = conf * (1.0 if ok[k] else a.gap_weight)
                out[lo + f].append(np.r_[tr["state"][k, :2], z[k], size, yaw[k], 0, 0, s, kind])
    return [np.asarray(o, np.float32).reshape(-1, 11) for o in out]


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("props"); ap.add_argument("--base", required=True); ap.add_argument("--out", required=True)
    ap.add_argument("--mono-weight", type=float, default=0.6, help="v5's value")
    ap.add_argument("--only", choices=["lidar", "mono"], help="diagnostic: one kind of box")
    ap.add_argument("--rank", default="", help="rank_source.json instead of --georank's hand-made formula")
    ap.add_argument("--no-seeds", action="store_true", help="leave out boxes that only LiDAR supports")
    ap.add_argument("--georank", action="store_true", help="conf x sqrt(projected IoU) x point support, "
                    "for LiDAR fits; ground-plane boxes keep v5's score")
    ap.add_argument("--fuse", choices=["match", "add"], help="merge V2XFusion cars")
    ap.add_argument("--track", action="store_true")
    ap.add_argument("--lag", type=float, default=-1, help="seconds of future a frame may use: 0 causal, -1 all")
    ap.add_argument("--sure", action="store_true", help="with --lag: motion heading only when the speed beats 3 sigma")
    ap.add_argument("--own-xy", action="store_true", help="with --lag: keep each frame's fitted position")
    ap.add_argument("--parked", default="", help="headings of still cars from parked.py; needs --track")
    ap.add_argument("--index", default="/home/sjsujetson/data/tumtraf-dair/frame_index.json")
    ap.add_argument("--min-hits", type=int, default=5, help="half a second of evidence for full confidence")
    ap.add_argument("--gap-weight", type=float, default=0.7)
    ap.add_argument("--lidar-conf", type=float, default=0.5, help="confidence of a moving LiDAR-only track: "
                    "just above the evaluator's 0.45 cut, below most image-backed cars")
    ap.add_argument("--places", default="", help="driving directions from earlier recordings (places.py), for cars that are not seen driving")
    ap.add_argument("--steady", type=float, default=0, help="seconds of steady sight after which a waiting car's score counts "
                    "twice, if the recording cuts its visit; 0: off")
    ap.add_argument("--fill", type=float, default=0.35, help="longest gap to fill, seconds; 0 fills none")
    a = ap.parse_args()
    d = pickle.load(open(a.props, "rb"))
    assert d.get("schema") == 4, "old proposal layout"
    props, a.filled, a.places = d["props"], 0, places.load(a.places, d["tokens"])
    base = frames.part(mmcv.load(a.base), d["tokens"]); a.seq = list(frames.recordings(d["tokens"], a.index).values())
    assert [r["metas"]["token"] for r in base] == d["tokens"], "proposals belong to other frames"
    a.still = {}
    if a.parked:
        p = pickle.load(open(a.parked, "rb")); a.still = p["yaw"]
        assert a.track and p["tokens"] == d["tokens"], "parked headings belong to other proposals"
    if a.no_seeds:
        props = [p[p[:, 10] != 3] for p in props]
    if a.only:
        props = [p[p[:, 10] == (a.only == "mono")] for p in props]
    if a.rank:                                    # fitted on source labels by source_rank.py
        r = json.load(open(a.rank))
        for p in props:
            k = p[:, 10] == 0
            s = source_features(p[k, 9], p[k, 12], p[k, 11]) @ r["weights"]
            p[k, 9] = np.interp(s, r["score_q"], r["conf_q"])       # back on the confidence scale
    if a.georank:
        for p in props:
            k = p[:, 10] == 0
            p[k, 9] *= np.sqrt(p[k, 12]) * (0.5 + 0.5 * np.minimum(p[k, 11] / 10, 1))
    if a.fuse:
        props = [fuse(p, r, a.fuse == "add") for p, r in zip(props, base)]
    if a.track:
        boxes = tracked(props, frames.times(d["tokens"], a.index), a)
    else:
        boxes = [np.c_[p[:, :9], p[:, 9] * np.where(p[:, 10] == 1, a.mono_weight, 1.0), p[:, 17]] for p in props]
    HEAVY = {int(x) for b in boxes for x in np.unique(b[:, 10])} - {CAR}     # teacher types replace V2XFusion's
    outs = []
    for r, b in zip(base, boxes):
        r = copy.deepcopy(r)
        B, S, L = r["boxes_3d"].tensor.numpy(), r["scores_3d"].numpy(), r["labels_3d"].numpy()
        k = ~np.isin(L, [CAR, *HEAVY])
        r["boxes_3d"].tensor = torch.from_numpy(np.r_[B[k], b[:, :9]].astype(np.float32).reshape(-1, 9))
        r["scores_3d"] = torch.from_numpy(np.r_[S[k], b[:, 9]].astype(np.float32))
        r["labels_3d"] = torch.from_numpy(np.r_[L[k], b[:, 10]].astype(np.int64))
        outs.append(r)
    mmcv.dump(outs, a.out)
    print(f"wrote {a.out}: {len(outs)} frames, {sum(map(len, boxes))} vehicles, {a.filled} of them filled gaps")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

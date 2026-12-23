"""Where was each tracked car one and two sweeps ago? Input to propose.py --links (A9).

For every LiDAR-backed or ground-plane box on a confirmed track, lists the previous two
detections of that track within 0.35 s, with the shift that carries their points here.
Only straight-ish motion is pooled: a heading change above 10 degrees skips the sweep.
Points come from past sweeps, but the track itself is smoothed offline.

Also gives each vehicle one height, from its own returns: a sparse sweep often misses the
roof, so the 90th percentile over the track's sweeps with 10+ returns is used, when there
are at least five such sweeps. It must fall in the source cars' 1st-99th percentile range
(--clip); otherwise, and for every other vehicle, the source prior stays.

  python3 links.py props.pkl --out links.pkl
"""
import argparse
import json
import pickle

import numpy as np

import assemble as S
import frames
import geom

ap = argparse.ArgumentParser()
ap.add_argument("props"); ap.add_argument("--out", required=True); ap.add_argument("--sweeps", type=int, default=2)
ap.add_argument("--index", default="/home/sjsujetson/data/tumtraf-dair/frame_index.json")
ap.add_argument("--clip", required=True, help="clip_virtuallidar.json from source_sizes.py")
ap.add_argument("--causal", action="store_true", help="positions and headings from past frames only")
a = ap.parse_args(); a.mono_weight = 0.6
d = pickle.load(open(a.props, "rb")); assert d["schema"] == 4
props, times, links, n = d["props"], frames.times(d["tokens"], a.index), {}, 0
lo_h, hi_h = json.load(open(a.clip))["height"]; heights, used = {}, []


def past_only(tr, P, lo, hit):
    """The same links from what was known at each frame: filtered positions, a track's third
    detection onwards, and a heading only from motion that beats 3 sigma. Without one the car
    counts as not turning, since a car that does not drive does not turn."""
    global n
    X, _ = geom.lagged_states(tr, times[lo + tr["frames"]], 0.0); last, head = None, {}
    for m, k in enumerate(hit):
        v = X[k, 2:]
        if np.hypot(*v) > 2 and geom.sure_speed(v, tr["post"][k][1]):
            last = np.arctan2(v[1], v[0])
        head[k] = last; f = lo + tr["frames"][k]
        for back in range(1, a.sweeps + 1):
            if m < 2 or m - back < 0:
                break
            p = hit[m - back]; g, q = lo + tr["frames"][p], P[tr["frames"][p]][tr["det"][p]]
            turn = abs((head[k] - head[p] + np.pi) % (2 * np.pi) - np.pi) if head[k] is not None and head[p] is not None else 0
            if times[f] - times[g] > 0.35 or turn > np.deg2rad(10):
                break
            box = np.r_[X[p, :2], q[2:6], head[p] if head[p] is not None else q[6]]
            links.setdefault(f, []).append((P[tr["frames"][k]][tr["det"][k]][13:17], g, X[k, :2] - X[p, :2], box)); n += 1


for lo, hi in frames.recordings(d["tokens"], a.index).values():
    P = props[lo:min(hi, len(props))]
    if not P:
        continue
    for tr in geom.track(S.to_dets(P, a.mono_weight), times[lo:lo + len(P)]):
        hit = np.where(tr["det"] >= 0)[0]
        if a.causal:
            past_only(tr, P, lo, hit)
            continue
        if len(hit) < 3:
            continue
        R = np.array([P[tr["frames"][k]][tr["det"][k]] for k in hit])
        yaw = geom.track_yaw(tr, np.where(tr["det"] >= 0, np.interp(np.arange(len(tr["det"])), hit, R[:, 6]), 0),
                             np.ones(len(tr["det"])))
        good = R[(R[:, 11] >= 10) & (R[:, 17] == 0), 18]
        h = np.percentile(good, 90) if len(good) >= 5 else np.nan
        if lo_h <= h <= hi_h:
            used.append(h)
            for m, k in enumerate(hit):
                heights.setdefault(lo + tr["frames"][k], []).append((R[m][13:17], float(h)))
        for m, k in enumerate(hit):
            f = lo + tr["frames"][k]
            for back in range(1, a.sweeps + 1):
                if m - back < 0:
                    break
                p = hit[m - back]; g = lo + tr["frames"][p]
                turn = abs((yaw[k] - yaw[p] + np.pi) % (2 * np.pi) - np.pi)
                if times[f] - times[g] > 0.35 or turn > np.deg2rad(10):
                    break
                box = np.r_[tr["state"][p, :2], R[m - back][2:6], yaw[p]]
                links.setdefault(f, []).append((R[m][13:17], g, tr["state"][k, :2] - tr["state"][p, :2], box)); n += 1
pickle.dump(dict(tokens=d["tokens"], links=links, heights=heights), open(a.out, "wb"))
print(f"wrote {a.out}: {n} past views for {sum(map(len, props))} boxes")
print(f"heights for {len(used)} tracks, {sum(map(len, heights.values()))} boxes: p10/50/90 {np.percentile(used or [np.nan], [10, 50, 90]).round(2)}")

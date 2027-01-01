"""Likely headings for every fitted box, from unlabeled motion. OFFLINE (whole tracks).

Port of the position study's heads.py for fusefit.fit's prior. A car whose track has five or
more frames above 2 m/s has its own nearest direction of travel (weight 0.7); the directions
of other tracks that drove within 3 m of the place share the rest. Cars that never drove
have only the second kind. Spread 5.8 degrees: the disagreement between unlabeled tracks at
the same place, as measured in that study.

  python3 headings.py props.pkl --out heads.pkl
"""
import argparse
import pickle

import numpy as np

import assemble as S
import frames
import geom
import places

SPREAD = np.deg2rad(5.8)

if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("props"); ap.add_argument("--out", required=True)
    ap.add_argument("--index", default="/home/sjsujetson/data/tumtraf-dair/frame_index.json")
    ap.add_argument("--places", default="", help="driving directions from earlier recordings (places.py), for cars that are not seen driving")
    a = ap.parse_args()
    d = pickle.load(open(a.props, "rb")); props, times = d["props"], frames.times(d["tokens"], a.index)
    rows, move, n, went = [], [], 0, places.load(a.places, d["tokens"])
    for lo, hi in frames.recordings(d["tokens"], a.index).values():
        P = [p[p[:, 10] == 0] for p in props[lo:min(hi, len(props))]]
        for tr in geom.track(S.to_dets(P, 0.6), times[lo:lo + len(P)]) if P else []:
            v = tr["state"][:, 2:]; fast = np.where(np.hypot(*v.T) > 2)[0]; n += 1
            if len(v) < 5:
                fast = fast[:0]
            head = np.arctan2(v[:, 1], v[:, 0]); own = len(fast) >= 5; ok = np.where(tr["det"] >= 0)[0]
            h = went.waiting(times[lo + tr["frames"][ok]], tr["state"][ok, :2], np.array([P[tr["frames"][k]][tr["det"][k]] for k in ok])) if went else None
            if h is not None:
                head, own, fast = np.full(len(v), h), True, np.arange(len(v))
            for k, (f, j) in enumerate(zip(tr["frames"], tr["det"])):
                if j < 0:
                    continue
                xy = tr["state"][k, :2]
                rows.append((lo + int(f), P[f][j][13:17], n, xy, head[fast[np.abs(fast - k).argmin()]] if own else None))
                if own and h is None and np.hypot(*v[k]) > 2:
                    move.append((n, *xy, head[k]))
    M, out, kinds = np.array(move).reshape(-1, 4), {}, [0, 0, 0]          # empty when nothing drives
    for f, q, t, xy, own in rows:
        near = M[(np.hypot(*(M[:, 1:3] - xy).T) < 3) & (M[:, 0] != t)]
        place = [geom.axial_mean(m[:, 3], np.ones(len(m))) for m in (near[near[:, 0] == u] for u in np.unique(near[:, 0]))]
        pr = [(own, SPREAD, 0.7 if place else 1.0)] if own is not None else []
        pr += [(h, SPREAD, (0.3 if own is not None else 1.0) / len(place)) for h in place]
        kinds[0 if own is not None else 1 if place else 2] += 1
        out.setdefault(f, []).append((q, pr))
    pickle.dump(dict(tokens=d["tokens"], heads=out), open(a.out, "wb"))
    print(f"wrote {a.out}: {n} tracks; boxes with own heading {kinds[0]}, only the place's {kinds[1]}, none {kinds[2]}")

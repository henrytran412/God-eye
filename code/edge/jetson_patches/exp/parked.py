"""Heading of cars that never move, from all their returns over the whole track. OFFLINE.

The sensor is fixed, so a parked car's points can simply be piled up. One sweep gives about
13 returns and a poor direction; hundreds of sweeps outline the sides. The direction is the
one whose rectangle hugs the outline most closely (Zhang et al. 2017, closeness criterion),
and the side longer than a car is wide (2.3 m) is its length. Without such a side the car
keeps the average of its fitted headings.

  python3 parked.py <config> props.pkl --out parked.pkl
"""
import argparse
import pickle
from multiprocessing import get_context

import numpy as np

import assemble as S
import geom
import propose as R


def hug(xy):
    """Direction of the closest-hugging rectangle, and its two extents."""
    best = None
    for deg in range(0, 90, 1):
        t = np.deg2rad(deg); u, v = xy @ [np.cos(t), np.sin(t)], xy @ [-np.sin(t), np.cos(t)]
        lo = lambda x: np.percentile(x, 1); hi = lambda x: np.percentile(x, 99)
        d = np.minimum(np.minimum(np.abs(u - lo(u)), np.abs(hi(u) - u)), np.minimum(np.abs(v - lo(v)), np.abs(hi(v) - v)))
        c = (1 / np.maximum(d, 0.05)).sum()
        if best is None or c > best[0]:
            best = (c, t, hi(u) - lo(u), hi(v) - lo(v))
    return best[1:]


def one_car(eu, ev):
    """Can one car have this outline? Its long side beats any car's width (2.3 m), and its short
    side does not (2.5 m; the source cars' 99th percentile is 2.24). A wider pile holds a
    neighbour's returns too, and its direction means nothing."""
    return 2.3 < max(eu, ev) < 6.5 and min(eu, ev) < 2.5


def look(job):
    i, boxes = job
    P, out = R.load(i)[0], []
    for k, b in boxes:
        d = P[:, :2] - b[:2]; m = (np.hypot(*d.T) < b[4] / 2 + 0.7) & (P[:, 2] > b[2] + 0.3) & (P[:, 2] < b[2] + b[5] + 0.3)
        out.append((k, P[m, :2]))
    return out


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("config"); ap.add_argument("props"); ap.add_argument("--out", required=True)
    ap.add_argument("--index", default="/home/sjsujetson/data/tumtraf-dair/frame_index.json")
    a = ap.parse_args()
    _, R.ds = R.dev.dev_dataset(a.config)
    d = pickle.load(open(a.props, "rb")); assert d["tokens"] == R.dev.tokens(R.ds.infos)[:len(d["tokens"])]
    props, times = d["props"], S.dev_times(a.index, d["tokens"]); jobs, member = {}, []
    for lo, hi in S.SEQ:
        P = props[lo:min(hi, len(props))]
        for tr in geom.track(S.to_dets(P, 0.6), times[lo:lo + len(P)]) if P else []:
            ok = np.where(tr["det"] >= 0)[0]
            if len(ok) < 10 or not geom.is_still(tr):          # a second of evidence, and never drove
                continue
            rows = np.array([P[tr["frames"][k]][tr["det"][k]] for k in ok]); b = np.median(rows[:, :9], 0)
            for k in ok[::max(1, len(ok) // 60)]:
                jobs.setdefault(lo + int(tr["frames"][k]), []).append((len(member), b))
            member.append([(lo + int(tr["frames"][k]), int(tr["det"][k])) for k in ok])
    pts = [[] for _ in member]
    with get_context("fork").Pool(5) as pool:
        for res in pool.imap_unordered(look, sorted(jobs.items()), chunksize=4):
            for k, xy in res:
                pts[k].append(xy)
    out, used = {}, 0
    for keys, xy in zip(member, pts):
        xy = np.concatenate(xy); xy = xy[np.unique(np.floor(xy / 0.05).astype(int), axis=0, return_index=True)[1]]
        if len(xy) < 40:
            continue
        t, eu, ev = hug(xy)
        fit = np.array([props[f][j][6] for f, j in keys]); z2 = np.exp(2j * fit).mean()
        piled = np.degrees(t if eu >= ev else t + np.pi / 2) % 180
        print(f"STILL frames {keys[0][0] + 540}-{keys[-1][0] + 540} n {len(keys)} at {np.round(np.median([props[f][j][:2] for f, j in keys], 0), 1).tolist()} points {len(xy)} "
              f"sides {max(eu, ev):.2f} x {min(eu, ev):.2f} piled {piled:.0f} deg | fitted mean {np.degrees(np.angle(z2) / 2) % 180:.0f} deg, agreement {abs(z2):.2f}")
        if one_car(eu, ev):
            used += 1
            out.update({k: float(t if eu >= ev else t + np.pi / 2) for k in keys})
    pickle.dump(dict(tokens=d["tokens"], yaw=out), open(a.out, "wb"))
    print(f"wrote {a.out}: {len(member)} still tracks, {used} with a clear long side, {len(out)} boxes")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

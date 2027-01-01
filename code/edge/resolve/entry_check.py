"""Entry check on the ONE open recording, with its labels (entry_labels.py): conventions, and which cloud the labels fit.

  python entry_check.py <RESOLVE folder>
"""
import collections
import json
import sys

import numpy as np

from data import at, stamp
from entry_labels import ENTRY as r


def faces(u, h):
    """How far points stick out of (+) or stay inside (-) the two long and two short sides they lie on, metres."""
    out = []
    for a in (0, 1):
        for s in (1, -1):
            x = u[(np.abs(s * u[:, a] - h[a]) < .5) & (np.abs(u[:, 1 - a]) < h[1 - a] * .8), a] * s
            if len(x) > 15: out.append((a, s, np.percentile(x, 90) - h[a]))
    return out


if __name__ == "__main__":
    D = at(sys.argv[1]); L = json.load(open(D.work / "entry_labels.json")); c = json.load(open(D.work / "calibration.json"))[r]; fix = np.array(c["ouster128"]); T = collections.defaultdict(list)
    for i, f in enumerate(L):
        for o in f["labels"]:
            if o["drawType"] == "box3d": T[o["id"]].append((i, o["label"], np.array(o["points"], float)))
    name = [f["info"].rsplit("/", 1)[1] for f in L]; t = np.array([stamp(n) for n in name]); q, size = [], collections.defaultdict(list)
    for v in T.values():
        P = np.array([x[2] for x in v]); k = np.array([x[0] for x in v]); size[v[0][1]].append(np.median(P[:, 6:], 0))
        for a in range(0, len(v) - 5, 5):
            d = P[a + 5, :2] - P[a, :2]
            if np.hypot(*d) / (t[k[a + 5]] - t[k[a]]) > 3: q.append((P[a, 5] - np.arctan2(d[1], d[0]) + np.pi) % (2 * np.pi) - np.pi)
    print(f"{len(L)} labelled scans, {len(T)} objects with a fixed id | heading minus direction of travel: median {np.degrees(np.median(q)):+.1f} deg, 5-95% {np.degrees(np.percentile(q, [5, 95])).round(1)}")
    for l, v in size.items(): print(f"   {l}: {len(v)} objects, length {min(x[0] for x in v):.1f}-{max(x[0] for x in v):.1f} m, height {min(x[2] for x in v):.1f}-{max(x[2] for x in v):.1f} m")
    E = collections.defaultdict(list)
    for i in range(0, len(L), 6):
        C = {"ouster128b": D.cloud(r, "ouster128b", name[i])[:, :3].astype(float), "ouster128, shipped": D.cloud(r, "ouster128", name[i])[:, :3].astype(float)}; C["ouster128, repaired"] = C["ouster128, shipped"] @ fix[:3, :3].T + fix[:3, 3]; C["ouster128b, moved to 128"] = (C["ouster128b"] - fix[:3, 3]) @ fix[:3, :3]
        for n, v in T.items():
            for j, l, p in v:
                if j != i or l not in ("car", "truck"): continue
                co, s = np.cos(p[5]), np.sin(p[5])
                for m, x in C.items():
                    d = x - p[:3]; u = np.c_[d[:, 0] * co + d[:, 1] * s, -d[:, 0] * s + d[:, 1] * co, d[:, 2]]; u = u[(np.abs(u[:, :2]) < p[6:8] / 2 + .5).all(1) & (u[:, 2] > -p[8] / 2 + .3) & (u[:, 2] < p[8] / 2)]
                    for a, _, e in faces(u, p[6:8] / 2): E[m, a].append((n, e))
    for (m, a), v in sorted(E.items()): x = collections.defaultdict(list); [x[n].append(e) for n, e in v]; e = np.array([np.median(z) for z in x.values()]); print(f"   {m:24s} {'front and back' if a == 0 else 'sides':14s}: points against the label's face, per vehicle: median {100 * np.median(e):+.0f} cm, typical size {100 * np.median(np.abs(e)):.0f} cm ({len(e)} vehicles)")
    print("sides, vehicle by vehicle, cm (the LiDAR with more returns on it decides what a labeller sees):")
    for n, v in T.items():
        if v[0][1] in ("car", "truck"): print(f"   {n:2d} {v[0][1]:5s} at {np.median([x[2][:2] for x in v], 0).round(0)}: " + ", ".join(f"{m} {100 * np.median(z):+.0f}" for m in C if (z := [e for k, e in E[m, 1] if k == n])))

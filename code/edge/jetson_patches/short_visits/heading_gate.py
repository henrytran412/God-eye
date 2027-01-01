"""The gate for driving directions (final/places.py): do waiting cars get a better heading in short recordings? No label.

Truth: the direction in which the long recording sees the car drive, at the moment nearest to the box (3 m of way within 2.2 s).
Judged are the cars in CARS: they wait in a window and are not seen driving there, and the long recording sees them drive. Every car counts once.

  python heading_gate.py SESSION_FOLDER --dry      which windows are needed, and how many drivers the map has for each car. Shows no heading
  python heading_gate.py SESSION_FOLDER            the gate; needs the windows made with PLACES in win/places
"""
import gc
import json
import pathlib
import pickle
import sys
from collections import Counter, defaultdict

import numpy as np

import laptop_window
import replay
from agree import pairs

CARS = {564: (57, 58, 64, 87, 174, 188, 214, 220, 238, 240, 242), 1597: (5, 10160, 10173, 10241, 10298)}     # visits of the long recordings; 10000 and up: found by the detector only
ALSO = {564: (10162,), 1597: ()}                                # fits too, but was not on the list agreed beforehand: shown, not counted
NIGHT = 1597


def seconds(S, a, b):
    ns = [int(s) * 10 ** 9 + int(n) for s, n in (r["source"].rsplit("/", 1)[1].split("_")[:2] for r in json.load(open(S / "data/root/frame_index.json"))[a:b])]; return np.array([(x - ns[0]) * 1e-9 for x in ns])


def main(S, dry):
    import places
    drivers = pickle.load(open(S / "places.pkl", "rb")); R, need = defaultdict(list), set()
    for a, b in ((564, NIGHT), (NIGHT, 2160)):
        t = seconds(S, a, b); T = replay.Window(str(S / f"win/long/{a}_{b}.pkl")).score(replay.mean); truth = np.full(len(T), np.nan)
        for c in CARS[a] + ALSO[a]:
            k = np.flatnonzero(T[:, 9] == c); s = t[T[k, 0].astype(int)]; h = places.travel(s, T[k, 1:3]); d = np.flatnonzero(~np.isnan(h)); assert len(d) >= 10, c
            truth[k] = h[d[np.abs(s[:, None] - s[d]).argmin(1)]]
        for p in sorted((S / "win/first").glob("*.pkl")) + sorted((S / "win/second").glob("*.pkl")):
            x, y = map(int, p.stem.split("_")); gc.collect()      # the windows hold cycles of arrays: without this 6 GB
            if not a <= x < b: continue
            at = np.flatnonzero((T[:, 0] >= x - a) & (T[:, 0] < y - a)); L = T[at].copy(); L[:, 0] -= x - a; s = replay.Window(str(p)).score(replay.mean); q = pairs(L, s); q = q[(q[:, 2] >= 0) & (q[:, 3] >= 0)][:, 2:].astype(int); new = None
            for i in np.unique(s[:, 9]):
                k = s[:, 9] == i
                if k.sum() < 10 or not np.isnan(places.travel(t[x - a + s[k, 0].astype(int)], s[k, 1:3])).all(): continue
                m = q[k[q[:, 1]]]
                if len(m) < 5: continue
                c = Counter(L[m[:, 0], 9]).most_common(1)[0][0]; m = m[L[m[:, 0], 9] == c]
                if c not in CARS[a] + ALSO[a]: continue
                need.add((x, y)); P = places.Places(drivers, range(x, y)); z = np.median(s[k, 1:3], 0); near = len(np.unique(P.all[np.hypot(*(P.all[:, :2] - z).T) < places.REACH, 3]))
                if dry: R[a, c].append((len(m), near, *z)); continue
                if new is None: w = replay.Window(str(S / f"win/places/{x}_{y}.pkl")).score(replay.mean)
                new = w
                for j, o in m:
                    n = w[w[:, 0] == s[o, 0]]; d = np.hypot(*(n[:, 1:3] - L[j, 1:3]).T); n = n[d.argmin()] if len(d) and d.min() < 1 else None; e = lambda box, h: np.degrees(places.turned(box[7], h)); far = lambda box: np.hypot(*(box[1:3] - L[j, 1:3]))
                    R[a, c].append((len(m), near, *z, e(s[o], truth[at[j]]), np.nan if n is None else e(n, truth[at[j]]), e(s[o], L[j, 7]), np.nan if n is None else e(n, L[j, 7]), far(s[o]), np.nan if n is None else far(n)))
    if dry:
        print("windows:", " ".join(f"{x} {y}" for x, y in sorted(need)))
        for (a, c), v in sorted(R.items()): v = np.array(v); print(f"{'night' if a == NIGHT else 'day':5s} car {int(c):5d}: {len(v)} windows, {int(v[:, 0].sum()):4d} boxes, at ({v[0, 2]:.0f}, {v[0, 3]:.0f}), drivers in the map: {int(v[:, 1].min())} to {int(v[:, 1].max())}")
        return
    print("| | Car | Place | Boxes | Drivers in the map | Error today | New | Closer? | Against the long boxes' heading | Centre from the long box, m |\n|---|---:|---|---:|---:|---:|---:|---|---|---|"); out = {0: [], 1: []}
    for (a, c), v in sorted(R.items()):
        v = np.array(v); ok = ~np.isnan(v[:, 5]); m = np.median(v[ok], 0)
        if c in CARS[a]: out[a == NIGHT].append((m[4], m[5], (~ok).sum(), len(v)))
        print(f"| {'Night' if a == NIGHT else 'Day'} | {int(c)}{'' if c in CARS[a] else ', not counted'} | ({v[0, 2]:.0f}, {v[0, 3]:.0f}) | {len(v)}{f', {(~ok).sum()} gone' if (~ok).any() else ''} | {int(v[:, 1].min())} to {int(v[:, 1].max())} | {m[4]:.1f} | {m[5]:.1f} | {'yes' if m[5] < m[4] else 'same' if m[5] == m[4] else 'no'} | {m[6]:.1f} -> {m[7]:.1f} | {m[8]:.2f} -> {m[9]:.2f} |")
    for n, v in out.items():
        v = np.array(v); print(f"\n{'Night' if n else 'Day'}: {len(v)} cars, closer {int((v[:, 1] < v[:, 0]).sum())}, unchanged {int((v[:, 1] == v[:, 0]).sum())}; median error {np.median(v[:, 0]):.1f} -> {np.median(v[:, 1]):.1f}; right before (5 deg) and now wrong by more than 10: {int(((v[:, 0] <= 5) & (v[:, 1] > 10)).sum())}; boxes gone {int(v[:, 2].sum())} of {int(v[:, 3].sum())}")


if __name__ == "__main__":
    laptop_window.libraries(); main(pathlib.Path(sys.argv[1]), "--dry" in sys.argv)

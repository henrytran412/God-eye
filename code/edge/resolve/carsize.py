"""Car size measured from unlabelled driving vehicles, at RESOLVE and, to check the rule, at TUMTraf. No label is read.

Length: extent along the direction of travel in one LiDAR alone. Width: across it, with both LiDARs where both see the vehicle
(their sweeps are up to some tens of ms apart, which moves points along, not across). Height: 98th percentile above the road.
A vehicle's value is the 90th percentile over its sweeps: a sweep can miss an end, it cannot add one. Cars are 3.5-5.3 m long and
at most 1.9 m high. The place's size is the median over its cars.

  python carsize.py resolve <RESOLVE folder>                          -> work/carsize.json
  python carsize.py tumtraf <TUMTraf folder> <north_to_south.json> <cache folder>       recording s03 (frames 564-1596) only
"""
import json
import os
os.environ.setdefault("OMP_NUM_THREADS", "1")
import pathlib
import pickle
import sys
from concurrent.futures import ProcessPoolExecutor

import numpy as np

from still import steady
from tracks import moving
from vehicles import joined

FAST, SWEEPS, RETURNS, TURN, AT_ONCE = 3.0, 8, 30, np.deg2rad(5), 0.06
CAR = ((3.5, 5.3), 1.9)                            # length range, greatest height


def sizes(A, B, plane):
    """One row (length, width, height, sweeps) per vehicle. A, B: tracks of the two LiDARs in one frame, or an empty list."""
    T = [(0, x) for x in A] + [(1, x) for x in B]; g = joined([(x["t"], x["xy"], x["v"]) for _, x in T]); out = []
    for v in sorted(set(g)):
        mine = [T[i] for i in range(len(T)) if g[i] == v]; L, W, H = [], [], []
        for l, x in mine:
            s = np.hypot(*x["v"].T); head = np.arctan2(x["v"][:, 1], x["v"][:, 0]); turn = np.abs((np.diff(head, prepend=head[0]) + np.pi) % (2 * np.pi) - np.pi)
            for i in np.flatnonzero((s > FAST) & (turn < TURN)):
                p = x["pts"][i].astype(float)
                if len(p) < RETURNS: continue
                a = np.array([np.cos(head[i]), np.sin(head[i])]); u, w = p[:, :2] @ a, p[:, :2] @ [-a[1], a[0]]; L.append(np.ptp(np.percentile(u, [1, 99]))); H.append(np.percentile(p[:, 2] - p[:, :2] @ plane[:2] - plane[2], 98))
                other = [y["pts"][j][:, :2].astype(float) @ [-a[1], a[0]] + (y["v"][j] @ [-a[1], a[0]]) * (x["t"][i] - y["t"][j]) for m, y in mine if m != l for j in [int(np.abs(y["t"] - x["t"][i]).argmin())] if abs(y["t"][j] - x["t"][i]) < AT_ONCE and len(y["pts"][j]) >= RETURNS]
                W.append(np.ptp(np.percentile(np.concatenate([w, *other]), [1, 99])))
        if len(L) >= SWEEPS: out.append([*(np.percentile(q, 90) for q in (L, W, H)), len(L)])
    return np.array(out).reshape(-1, 4)


def cars(S): return S[(S[:, 0] >= CAR[0][0]) & (S[:, 0] <= CAR[0][1]) & (S[:, 2] <= CAR[1])]


def line(name, S):
    c = cars(S); m = np.median(c[:, :3], 0); rng = np.random.default_rng(0); b = np.array([np.median(c[rng.integers(len(c), size=len(c)), :3], 0) for _ in range(2000)]); print(f"{name}: {len(S)} vehicles, {len(c)} cars, median {m[0]:.2f} x {m[1]:.2f} x {m[2]:.2f} m (95% of draws: " + ", ".join(f"{x:.2f}-{y:.2f}" for x, y in np.percentile(b, [2.5, 97.5], axis=0).T) + f"); 10-90%: length {np.percentile(c[:, 0], 10):.2f}-{np.percentile(c[:, 0], 90):.2f}, width {np.percentile(c[:, 1], 10):.2f}-{np.percentile(c[:, 1], 90):.2f}, height {np.percentile(c[:, 2], 10):.2f}-{np.percentile(c[:, 2], 90):.2f}"); return m


def pcd(path):
    raw = pathlib.Path(path).read_bytes(); i = raw.index(b"DATA ascii") + 11; n = len(next(x for x in raw[:i].split(b"\n") if x.startswith(b"FIELDS")).split()) - 1
    p = np.array(raw[i:].split(), np.float64).reshape(-1, n)[:, :4]; r = np.linalg.norm(p[:, :3], axis=1); return p[(r > 3) & (r < 90)]


def tumtraf(job):
    """Tracks of one LiDAR in s03, in the south LiDAR's frame."""
    root, lidar, T = job; stamp = lambda p: int(p.name[:10]) + int(p.name[11:20]) * 1e-9; F = sorted((pathlib.Path(root) / "a9_dataset_r02_s03" / "a9_dataset_r02_s03" / "point_clouds" / f"s110_lidar_ouster_{lidar}").glob("*.pcd")); C = []
    for f in F:
        p = pcd(f)
        if lidar == "north": p[:, :3] = p[:, :3] @ T[:3, :3].T + T[:3, 3]
        C.append(p)
    s = steady([C[i] for i in np.linspace(0, len(C) - 1, 60).astype(int)])[0][:, :3]; return moving((p[:, :3] for p in C), np.array([stamp(f) for f in F]), s, centre=(20, -5))


if __name__ == "__main__":
    a = np.array([np.cos(.4), np.sin(.4)]); rng = np.random.default_rng(0); t = np.arange(20) * .1; side = lambda y, n: np.c_[rng.uniform(-2.3, 2.3, (20, n)).ravel(), np.full(20 * n, y)].reshape(20, n, 2)          # self-check: a 4.6 x 1.9 x 1.5 m car seen from its two sides
    def seen(y): P = [np.c_[(a * (10 * ti) + q[:, :1] * a + q[:, 1:] * [-a[1], a[0]]), rng.uniform(.4, 1.5, len(q))] for ti, q in zip(t, side(y, 80))]; return dict(t=t, xy=np.outer(10 * t, a), v=np.tile(10 * a, (20, 1)), pts=P)
    z = sizes([seen(.95)], [seen(-.95)], np.zeros(3)); assert len(z) == 1 and np.abs(z[0, :3] - [4.6, 1.9, 1.5]).max() < .1, z
    place, root = sys.argv[1:3]
    if place == "tumtraf":
        cache = pathlib.Path(sys.argv[4]) / "s03_tracks.pkl"; T = np.array(json.load(open(sys.argv[3]))["s03"])
        if not cache.exists():
            with ProcessPoolExecutor(2) as ex: pickle.dump(list(ex.map(tumtraf, [(root, l, T) for l in ("south", "north")])), open(cache, "wb"))
        A, B = pickle.load(open(cache, "rb")); print(len(A["tracks"]), len(B["tracks"]), "tracks; road planes", A["road"].round(3), B["road"].round(3)); line("TUMTraf day, unlabelled", sizes(A["tracks"], B["tracks"], A["road"]))
    else:
        from data import at
        D = at(root); cal, C = (json.load(open(D.work / f"{n}.json")) for n in ("calibration", "catalogue")); R = {}
        for c in C:
            r = c["name"]; z = pickle.load(open(D.work / "tracks" / f"{r}.pkl", "rb")); fix = np.array(cal[r]["ouster128"]); mv = lambda p: p @ fix[:3, :3].T + fix[:3, 3]
            for x in z["ouster128"]["tracks"]: x["pts"] = [mv(p.astype(float)) for p in x["pts"]]; x["xy"] = mv(np.c_[x["xy"], np.full(len(x["xy"]), -5.)])[:, :2]; x["v"] = x["v"] @ fix[:2, :2].T
            R[r] = sizes(z["ouster128b"]["tracks"], z["ouster128"]["tracks"], z["ouster128b"]["road"])
        days = sorted({c["day"] for c in C}); half = lambda k: np.concatenate([R[c["name"]] for c in C if days.index(c["day"]) % 2 == k]); m = line("RESOLVE, all recordings", np.concatenate(list(R.values()))); line("   odd days", half(0)); line("   even days", half(1)); json.dump(dict(size=m.tolist(), recordings={r: v.tolist() for r, v in R.items()}), open(D.work / "carsize.json", "w"))

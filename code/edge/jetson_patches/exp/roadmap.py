"""One road-height map per recording, from many unlabeled sweeps. OFFLINE.

The mast and the road do not move, so returns from every sampled sweep can be pooled. A
single sweep sees few road points, fewest on a wet road at night, and then its lowest
returns are not the road. Per 1 m cell: the median of the lowest layer (within 0.15 m of
the 2nd percentile) of all returns; cars that pass stand above it. Cells are kept when
they hold 30+ returns and agree with a plane through their neighbourhood.

  python3 roadmap.py <config> --out road.pkl
"""
import argparse
import pickle
from multiprocessing import get_context

import numpy as np

import propose as R

CELL = 1.0


def returns(i):
    P = R.load(i)[0]
    P = P[(P[:, 0] > 0) & (P[:, 0] < 105) & (np.abs(P[:, 1]) < 55) & (P[:, 2] < 4)]
    return P.astype(np.float32)


def cells(P):
    ij = np.floor(P[:, :2] / CELL).astype(int); key = ij[:, 0] * 1000 + ij[:, 1]
    o = np.argsort(key, kind="stable"); key, z, ij = key[o], P[o, 2], ij[o]
    _, st = np.unique(key, return_index=True); out = {}
    for s, e in zip(st, np.r_[st[1:], len(key)]):
        if e - s >= 30:
            low = np.percentile(z[s:e], 2)
            out[tuple(ij[s])] = float(np.median(z[s:e][z[s:e] < low + 0.15]))
    # a kerb-side wall or a car parked all along is not road: drop cells off the local plane
    K = np.array(list(out)); Z = np.array(list(out.values())); good = {}
    for k, z0 in zip(K, Z):
        n = np.abs(K - k).max(1) <= 5
        if n.sum() < 12:
            continue
        A = np.c_[K[n] - k, np.ones(n.sum())]; w = np.ones(n.sum(), bool)
        for _ in range(3):
            c = np.linalg.lstsq(A[w], Z[n][w], rcond=None)[0]; r = Z[n] - A @ c
            # the road is the lower surface: trim what stands above the fit more readily
            w2 = (r < 0.08) & (r > -0.15)
            if w2.sum() < 8:
                break
            w = w2
        good[tuple(int(x) for x in k)] = float(c[2])
    return good


def smooth(m):
    """Keep the cells on one smooth surface (quadratic in x and y). An intersection is graded
    for drainage, so the road has no steps; islands, bushes and parked cars stand above it."""
    K, Z = (np.array(list(m)) + 0.5) * CELL / 50, np.array(list(m.values()))
    A = np.c_[np.ones(len(K)), K, K ** 2, K[:, :1] * K[:, 1:]]; w = np.ones(len(K))
    for _ in range(50):                          # expectile fit: lean on the lower surface
        c = np.linalg.lstsq(A * w[:, None], Z * w, rcond=None)[0]; r = Z - A @ c
        w = np.sqrt(np.where(r > 0, 0.1, 0.9) / np.maximum(np.abs(r), 0.05))
    k = np.abs(r) < 0.25
    return {c: z for c, z, g in zip(m, m.values(), k) if g}


def grow(raw, core):
    """Extend the trusted surface to neighbouring cells that continue it.

    One quadratic cannot follow a road that slopes away from the junction, so it drops good
    cells there, and a box over the hole gets a wrong height. A cell joins when it lies on
    the plane through the accepted cells within 4 m, to within 0.08 m plus 2% of the
    distance. Kerbs, islands and cars step up by more than that.
    """
    good, todo = dict(core), {k: z for k, z in raw.items() if k not in core}
    while True:
        K, Z = np.array(list(good)), np.array(list(good.values())); new = {}
        for k, z in todo.items():
            d = np.abs(K - k).max(1); n = d <= 4
            if n.sum() < 6 or d.min() > 1:
                continue
            A = np.c_[K[n] - k, np.ones(n.sum())]
            # a ridge keeps the slope sane when the accepted cells lie in a line
            c = np.linalg.solve(A.T @ A + np.diag([1.0, 1.0, 0]), A.T @ Z[n])
            if abs(z - c[2]) < 0.08 + 0.02 * d[n].mean() and np.hypot(*c[:2]) < 0.12:
                new[k] = z
        if not new:
            return good
        good.update(new)
        for k in new:
            del todo[k]


def main() -> int:
    ap = argparse.ArgumentParser(); ap.add_argument("config")
    ap.add_argument("--share", default="", help="use this recording's map for all of them, e.g. s03")
    ap.add_argument("--out", required=True); ap.add_argument("--every", type=int, default=4)
    R.a = a = ap.parse_args()
    _, R.ds = R.dev.dev_dataset(a.config)
    out = {}
    with get_context("fork").Pool(5) as pool:
        for s, lo, hi in (("s02", 0, 24), ("s03", 24, 1057), ("s04", 1057, 1620)):
            P = np.concatenate(pool.map(returns, range(lo, hi, 1 if s == "s02" else a.every), chunksize=8))
            raw = cells(P); core = smooth(raw); out[s] = grow(raw, core)
            print(f"ROADMAP {s}: {len(P)} returns, {len(raw)} cells, {len(core)} on the core surface, {len(out[s])} after growing")
    for p, q in (("s03", "s04"), ("s03", "s02")):
        both = [out[p][k] - out[q][k] for k in out[p] if k in out[q]]
        print(f"ROADMAP {p} minus {q}: median {np.median(both):+.3f} m, p10 {np.percentile(both,10):+.3f}, "
              f"p90 {np.percentile(both,90):+.3f} over {len(both)} shared cells")
    # how far each single-sweep estimate sits from the pooled road, day and night
    for name, build, cell in (("v5", R.T.ground_map, 4.0), ("road", R.road_map, 2.0)):
        for s, fr in (("s03", range(30, 1057, 60)), ("s04", range(1060, 1620, 40))):
            e = []
            for i in fr:
                P = R.load(i)[0]; R.T.CELL = cell; g, f = build(P), float(np.percentile(P[:, 2], 5))
                e += [z - R.T.ground_at(g, (np.array(k) + 0.5) * CELL, f) for k, z in list(out[s].items())[::25]]
            print(f"ROADMAP pooled minus {name} single sweep, {s}: median {np.median(e):+.3f} m, "
                  f"p10 {np.percentile(e,10):+.3f}, p90 {np.percentile(e,90):+.3f}")
    if a.share:
        out = {s: out[a.share] for s in out}
    pickle.dump(dict(cell=CELL, maps=out), open(a.out, "wb"))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

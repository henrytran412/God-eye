"""fusefit.fit, faster and with the same answer. Same grids, costs and tie order; only the work that cannot change the winner is skipped.

1. The face cost depends on the grid through one projection per axis, so it is computed on the (x, y, yaw) grid directly.
2. Corners are projected as a sum of a position part and a yaw part instead of one matrix product per corner.
3. The image cost has a floor (four perfect edges). Candidates whose face cost plus that floor exceeds the best total are never projected.

  python3 fusefit_fast.py [calls.pkl]      compares with fusefit.fit on synthetic fits, and on recorded ones
"""
import numpy as np

from fusefit import AZ_STEP, EDGE, MARGIN, MISS_EDGE, MISS_FACE, SHAPE, heading_cost

STAGES = tuple((np.arange(-s, s + 1e-6, d), np.deg2rad(y)) for s, d, y in
               ((3., .25, np.arange(0, 180, 5.)), (.3, .1, np.arange(-5, 5.1, 1.25)), (.1, .025, np.arange(-1, 1.1, .5))))
FACE_IN = .92 - np.log(1 - MISS_FACE)
EDGE_FLOOR = -np.log((1 - MISS_EDGE) / 2.5066 + MISS_EDGE / 20.)          # nll of a perfect edge
FIRST = 48                                                                # candidates projected before the bound is used


def nll(r, miss, wide):
    return -np.log((1 - miss) / 2.5066 * np.exp(-.5 * np.minimum(r * r, 1400)) + miss / wide)


def face_grid(x, y, yaw, w, l, pts, margin, sd):
    """fusefit.face_cost on the full grid, shape (x, y, yaw)."""
    c, s = np.cos(yaw), np.sin(yaw); cost = 0.
    for ax, ay, half in ((c, s, l / 2), (-s, c, w / 2)):
        lo, hi = np.percentile(pts[:, :1] * ax + pts[:, 1:] * ay, (5, 95), axis=0)
        p = (x[:, None] * ax)[:, None] + (y[:, None] * ay)[None]
        up = p < 0
        a, b = p + (half - hi), (lo + half) - p                           # gaps at the axis' positive and negative side
        r = (np.where(up, a, b) - margin) / sd; far = np.minimum(np.where(up, b, a), 0) / sd
        part = .5 * r * r + FACE_IN; k = r > 0; part[k] = nll(r[k], MISS_FACE, 4 / sd)
        cost = cost + part + .5 * far * far
    return cost


def fit(pts, box2d, z, size, K, l2c, WH, prior=None, hard=False):
    """See fusefit.fit."""
    pts, q, (w, l, h) = np.asarray(pts, float)[:, :2], np.asarray(box2d, float), size
    sd = EDGE * np.tile([max(q[2] - q[0], 1), max(q[3] - q[1], 1)], 2)
    m = np.median(pts, 0); u = m / max(np.linalg.norm(m), 1e-6); best = (np.inf, *(m + u), 0.)
    margin, fsd = next((a, s) for n, a, s in MARGIN if len(pts) < n)
    fsd = np.hypot(fsd, AZ_STEP * np.linalg.norm(pts.mean(0)) / 12 ** .5)
    M = np.vstack([K[0] @ l2c[:3, :3], K[1] @ l2c[:3, :3], l2c[2, :3]]); t = np.array([K[0] @ l2c[:3, 3], K[1] @ l2c[:3, 3], l2c[2, 3]])
    base = M[:, 2, None] * (z + SHAPE[:, 2] * h) + t[:, None]              # (u, v, depth) x corner
    su, sv = SHAPE[:, 0] * l, SHAPE[:, 1] * w; use = [0, 2] if hard else [0, 1, 2, 3]

    for g, yaws in STAGES:
        x, y, yaw = best[1] + g, best[2] + g, best[3] + yaws
        c = (face_grid(x, y, yaw, w, l, pts, margin, fsd) + heading_cost(yaw, prior)).ravel()
        co, si = np.cos(yaw)[:, None], np.sin(yaw)[:, None]
        turn = M[:, 0, None, None] * (su * co - sv * si) + M[:, 1, None, None] * (su * si + sv * co) + base[:, None]      # 3 x yaw x corner

        def image(k):
            i, j, a = np.unravel_index(k, (len(x), len(y), len(yaw)))
            U, V, D = ((M[r, 0] * x[i] + M[r, 1] * y[j])[:, None] + turn[r][a] for r in range(3))
            d = np.maximum(D, 1e-3); U = np.clip(U / d, 0, WH[0] - 1); V = np.clip(V / d, 0, WH[1] - 1)
            e = np.stack([U.min(1), V.min(1), U.max(1), V.max(1)], 1)
            return np.where((D > .5).all(1), c[k] + nll(((e - q) / sd)[:, use], MISS_EDGE, 20.).sum(1), np.inf)

        k = np.where(c < c.min() + 17.2)[0]
        near = k if len(k) <= FIRST else k[np.argpartition(c[k], FIRST)[:FIRST]]
        top = image(near).min()
        k = k[c[k] + len(use) * EDGE_FLOOR <= top + 1e-9]                 # ascending, so the first of equal minima still wins
        if len(k):
            v = image(k); n = int(np.argmin(v))
            if v[n] < best[0]:
                i, j, a = np.unravel_index(k[n], (len(x), len(y), len(yaw)))
                best = (v[n], x[i], y[j], yaw[a])
    return np.array([best[1], best[2], z, w, l, h, best[3]])


def cases(n=600, seed=1):
    """Synthetic fits like fusefit.self_test, plus the hard ones: 1 to 400 points, outliers, cars cut by the image edge, wrong 2D boxes, no prior."""
    from fusefit import extents
    rng = np.random.default_rng(seed); p = np.deg2rad(29)
    l2c = np.eye(4); l2c[:3, :3] = [[0, -1, 0], [-np.sin(p), 0, -np.cos(p)], [np.cos(p), 0, -np.sin(p)]]; l2c[:3, 3] = -l2c[:3, :3] @ [0, 0, 8.]
    K = np.array([[1300., 0, 960], [0, 1300, 600], [0, 0, 1]]); size, WH = (1.88, 4.27, 1.56), (1920, 1200)
    for i in range(n):
        R, az, yaw = rng.uniform(5, 70), rng.uniform(-.9, .9), rng.uniform(-np.pi, np.pi); c = R * np.array([np.cos(az), np.sin(az)])
        a = np.array([np.cos(yaw), np.sin(yaw)]); b = np.array([-a[1], a[0]]); m = int(np.exp(rng.uniform(0, 6)))
        t = rng.uniform(-.5, .5, (m, 1)); side = rng.random((m, 1)) < .4
        P = c + np.where(side, -np.sign(c @ a) * a * 2 + b * t * 1.88, -np.sign(c @ b) * b * .8 + a * t * 4.27) + rng.normal(0, .03, (m, 2))
        if i % 5 == 0:
            P += rng.normal(0, 1.5, P.shape)
        q = extents(c[:1], c[1:], 0., np.array([yaw]), *size, K, l2c, WH)[0][0] + rng.normal(0, 200 if i % 7 == 0 else 3, 4)
        prior = None if i % 3 == 0 else [(yaw + rng.normal(0, .1), .1, 1.), (rng.uniform(0, 3), .3, .5)]
        yield P, q, 0. if i % 11 else 30., size, K, l2c, WH, prior, i % 13 == 0   # z = 30: behind or above the camera, nothing projects


def compare(old, new):
    d = np.abs(old - new); turn = np.degrees(np.abs((d[6] + np.pi) % (2 * np.pi) - np.pi)); return 1e3 * d[:6].max(), turn


if __name__ == "__main__":
    import pickle
    import sys
    import time

    import fusefit
    sets = dict(synthetic=list(cases()))
    if len(sys.argv) > 1:
        sets["recorded"] = [k[:-1] for k in pickle.load(open(sys.argv[1], "rb"))["calls"]]
    for name, C in sets.items():
        t0 = time.perf_counter(); A = [fusefit.fit(*k) for k in C]; t1 = time.perf_counter(); B = [fit(*k) for k in C]; t2 = time.perf_counter()
        d = np.array([compare(x, y) for x, y in zip(A, B)]); n = np.array([len(k[0]) for k in C])
        print(f"{name}: {len(C)} fits ({(n < 5).sum()} with under 5 points); largest difference {d[:, 0].max():.6f} mm, {d[:, 1].max():.6f} deg; "
              f"{1e3 * (t1 - t0) / len(C):.2f} -> {1e3 * (t2 - t1) / len(C):.2f} ms a fit")
        assert len(C) >= 500 and d[:, 0].max() < 1 and d[:, 1].max() < .01, "different boxes"
    print("fusefit_fast.py ok")

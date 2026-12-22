"""Fit one car box to a LiDAR cluster and a 2D box, each weighted by its own source-measured noise. NumPy only, no labels.

The sensor-facing sides of a car return the points, so they fix distance to about 0.1 m; the same distance read from
the 2D box's edges is good to about 1 m at 40 m. The image fixes position across the ray and what the points leave open.
"""
import numpy as np

# DAIR-V2X-I training data only. MARGIN: how far a labelled side stands beyond the 95th percentile of the points, and its
# spread, by number of points. OUTLINE: cut corners along/across, roof inset along/across. EDGE: spread of a YOLO edge
# about that outline, as a fraction of the 2D box (left, top, right, bottom).
MARGIN = ((15, .15, .09), (40, .13, .06), (10**9, .13, .04))
OUTLINE = (.155, .233, .261, 0.)
EDGE = np.array([.065, .066, .063, .076])
AZ_STEP = 2 * np.pi / 2048            # the target LiDAR's column spacing
MISS_FACE, MISS_EDGE = .06, .10       # chance that a side is hidden (source), or a 2D edge is wrong


def outline(p=OUTLINE):
    cl, cw, rl, rw = p
    low = [(sx * (.5 - a * cl), sy * (.5 - (1 - a) * cw)) for sx in (-1, 1) for sy in (-1, 1) for a in (0, 1)]
    top = [(sx * (.5 - rl), sy * (.5 - rw), 1.) for sx in (-1, 1) for sy in (-1, 1)]
    return np.array([(*c, z) for z in (0., .6) for c in low] + top)


SHAPE = outline()


def extents(X, Y, z, yaw, w, l, h, K, l2c, WH, S=SHAPE):
    """Image left, top, right, bottom of many candidate cars, clipped to the image as a detector would see them."""
    c, s = np.cos(yaw)[:, None], np.sin(yaw)[:, None]
    u, v = S[None, :, 0] * l, S[None, :, 1] * w
    P = np.stack([X[:, None] + u * c - v * s, Y[:, None] + u * s + v * c,
                  np.broadcast_to(z + S[None, :, 2] * h, (len(X), len(S)))], -1) @ l2c[:3, :3].T + l2c[:3, 3]
    d = np.maximum(P[..., 2], 1e-3)
    U, V = np.clip(P @ K[0] / d, 0, WH[0] - 1), np.clip(P @ K[1] / d, 0, WH[1] - 1)
    return np.stack([U.min(1), V.min(1), U.max(1), V.max(1)], 1), (P[..., 2] > .5).all(1)


def nll(r, miss, wide):
    """Gaussian in units of sigma, with a flat chance `miss` of being an outlier anywhere in `wide` sigmas."""
    return -np.log((1 - miss) * np.exp(-.5 * np.minimum(r * r, 1400)) / 2.5066 + miss / wide)


def face_cost(X, Y, yaw, w, l, pts):
    """Near sides sit `margin` beyond the points; no point lies beyond a far side."""
    margin, sd = next((m, s) for n, m, s in MARGIN if len(pts) < n)
    sd = np.hypot(sd, AZ_STEP * np.linalg.norm(pts.mean(0)) / 12 ** .5)
    ys, inv = np.unique(yaw, return_inverse=True)
    cost = np.zeros(len(X))
    for ax, half in ((np.stack([np.cos(ys), np.sin(ys)]), l / 2), (np.stack([-np.sin(ys), np.cos(ys)]), w / 2)):
        q = pts @ ax
        hi, lo = np.percentile(q, 95, axis=0)[inv], np.percentile(q, 5, axis=0)[inv]
        c = X * ax[0][inv] + Y * ax[1][inv]
        up = c < 0                                                 # the sensor at (0, 0) is on this axis' positive side
        near, far = np.where(up, c + half - hi, lo - (c - half)), np.where(up, lo - (c - half), c + half - hi)
        r = (near - margin) / sd
        cost += np.where(r > 0, nll(r, MISS_FACE, 4 / sd), .5 * r * r + .92 - np.log(1 - MISS_FACE))   # hidden sides only make the gap larger
        cost += .5 * (np.minimum(far, 0) / sd) ** 2
    return cost


def heading_cost(yaw, prior):
    """prior: (heading, sigma, weight) rows, a mixture; directions modulo 180 degrees. 10% is left open."""
    if prior is None or not len(prior):
        return np.zeros(len(yaw))
    m, s, w = np.asarray(prior, float).T
    d = (yaw[:, None] - m + np.pi / 2) % np.pi - np.pi / 2
    return -np.log(.9 * (w / w.sum() * np.exp(-.5 * (d / s) ** 2) / (s * 2.5066)).sum(1) + .1 / np.pi)


def fit(pts, box2d, z, size, K, l2c, WH, prior=None, hard=False):
    """pts (n, 2+) the cluster; z road height; size (w, l, h). Returns [x, y, z, w, l, h, yaw].
    hard: the near sides alone place the car along the ray."""
    pts, q, (w, l, h) = np.asarray(pts, float)[:, :2], np.asarray(box2d, float), size
    sd = EDGE * np.tile([max(q[2] - q[0], 1), max(q[3] - q[1], 1)], 2)
    m = np.median(pts, 0); u = m / max(np.linalg.norm(m), 1e-6); best = (np.inf, *(m + u), 0.)

    def cost(X, Y, yaw):
        c = face_cost(X, Y, yaw, w, l, pts) + heading_cost(yaw, prior)
        # four 2D edges cost between 4.1 and 21.2 together, so nothing further than 17.2 above the cheapest can win
        k = np.where(c < c.min() + 17.2)[0]
        e, ok = extents(X[k], Y[k], z, yaw[k], w, l, h, K, l2c, WH)
        r = (e - q) / sd
        if hard:                                                   # drop what the image says about distance: keep left and right only
            r = r[:, [0, 2]]
        out = np.full(len(X), np.inf)
        out[k] = np.where(ok, c[k] + nll(r, MISS_EDGE, 20.).sum(1), np.inf)
        return out

    for span, step, yaws in ((3., .25, np.arange(0, 180, 5.)), (.3, .1, np.arange(-5, 5.1, 1.25)), (.1, .025, np.arange(-1, 1.1, .5))):
        g = np.arange(-span, span + 1e-6, step)
        X, Y, A = (v.ravel() for v in np.meshgrid(best[1] + g, best[2] + g, best[3] + np.deg2rad(yaws), indexing="ij"))
        c = cost(X, Y, A); k = int(np.argmin(c))
        if c[k] < best[0]:
            best = (c[k], X[k], Y[k], A[k])
    return np.array([best[1], best[2], z, w, l, h, best[3]])


def self_test():
    """Synthetic cars with known pose: a mast 8 m up, points on the two sides that face it, a 2D box from the outline."""
    rng = np.random.default_rng(0); p = np.deg2rad(29)
    l2c = np.eye(4); l2c[:3, :3] = [[0, -1, 0], [-np.sin(p), 0, -np.cos(p)], [np.cos(p), 0, -np.sin(p)]]; l2c[:3, 3] = -l2c[:3, :3] @ [0, 0, 8.]
    K = np.array([[1300., 0, 960], [0, 1300, 600], [0, 0, 1]]); size = (1.88, 4.27, 1.56); E = []
    for _ in range(40):
        R, az, yaw = rng.uniform(20, 45), rng.uniform(-.45, .45), rng.uniform(0, np.pi); c = R * np.array([np.cos(az), np.sin(az)])
        a = np.array([np.cos(yaw), np.sin(yaw)]); b = np.array([-a[1], a[0]]); sa, sb = -np.sign(c @ a), -np.sign(c @ b); t = rng.uniform(-.45, .45, (24, 1))
        P = np.r_[c + a * sa * (4.27 / 2 - .13) + b * t[:8] * 1.88, c + b * sb * (1.88 / 2 - .13) + a * t[8:] * 4.27] + rng.normal(0, .03, (24, 2))
        q = extents(c[:1], c[1:], 0., np.array([yaw]), *size, K, l2c, (1920, 1200))[0][0]; W = np.tile([q[2] - q[0], q[3] - q[1]], 2)
        f = fit(P, q + rng.normal(0, .03, 4) * W, 0., size, K, l2c, (1920, 1200), [(yaw + rng.normal(0, .05), .07, 1.)])
        r = c / R; e = f[:2] - c; E.append((e @ r, e @ [-r[1], r[0]], np.rad2deg((f[6] - yaw + np.pi / 2) % np.pi - np.pi / 2)))
    E = np.array(E); med = np.median(np.abs(E), 0)
    assert abs(np.median(E[:, 0])) < .06 and med[0] < .12 and med[1] < .15 and med[2] < 3, (np.median(E, 0), med)
    return np.median(E, 0), med


if __name__ == "__main__":
    print("self-test ok: median signed / absolute error along, across (m), heading (deg)", *(v.round(3) for v in self_test()))

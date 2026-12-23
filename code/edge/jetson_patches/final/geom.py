"""Geometry and tracking for the training-free experiments. NumPy/SciPy only, no labels."""
import numpy as np
from scipy.optimize import linear_sum_assignment

SENSOR = np.array([0.0, 0.0])      # the LiDAR's x, y; tumtraf_to_dair.py only shifts z


# ---- camera scale -----------------------------------------------------------------
def zoom_K(K, s, x0, y0):
    """Intrinsics after scaling an image by s and cutting a window whose corner is (x0, y0)."""
    return np.array([[s, 0, -x0], [0, s, -y0], [0, 0, 1.0]]) @ K


def tiles_for(W, H, s, w=1920, h=1080):
    """Corner windows of size w x h that together cover the scaled image."""
    xs, ys = sorted({0, max(0, round(W * s) - w)}), sorted({0, max(0, round(H * s) - h)})
    return [(x, y) for y in ys for x in xs]


def margin(uv, tile, W, H, w=1920, h=1080, slack=200):
    """Distance from each scaled-image point to the tile's nearest INNER border, in pixels;
    negative when the tile does not see it. The image's own edge is not an inner border: a
    car cut off there may have its centre up to `slack` pixels outside."""
    x, y = tile
    lo = lambda p, a: p + slack if a == 0 else p - a
    hi = lambda p, b, end: end + slack - p if b >= end - 2 else b - p
    return np.min([lo(uv[:, 0], x), hi(uv[:, 0], x + w, W), lo(uv[:, 1], y), hi(uv[:, 1], y + h, H)], 0)


def cross_tile_nms(xy, mg, tile, r):
    """Drop a box when another TILE has one within r that it sees with more margin."""
    keep = []
    for i in np.argsort(-mg, kind="stable"):
        if all(tile[i] == tile[j] or np.hypot(*(xy[i] - xy[j])) >= r for j in keep):
            keep.append(i)
    return np.array(sorted(keep), int)


# ---- box fit ----------------------------------------------------------------------
def face_cost(X, Y, Yaw, w, l, pts, one_sided=False):
    """How badly the box's sensor-facing sides miss the edge of the point cluster, metres.

    LiDAR returns come from the surfaces turned toward the sensor, so those two sides
    should pass through the cluster's nearest edge. Weighted by how squarely each faces it.
    one_sided charges only for points in front of a side: returns cannot come from outside
    the car, but sparse beams often miss a side, which then says nothing.
    """
    yaws, inv = np.unique(Yaw, return_inverse=True)
    A = np.stack([np.cos(yaws), np.sin(yaws)], 1)
    cost = np.zeros(len(X))
    ctr = np.stack([X, Y], 1)
    to = SENSOR - ctr
    rng = np.maximum(np.linalg.norm(to, axis=1), 1e-6)
    for ax, half in ((A, l / 2), (np.stack([-A[:, 1], A[:, 0]], 1), w / 2)):
        proj = pts @ ax.T                                  # (points, yaws)
        q = 0 if one_sided else 5
        hi, lo = np.percentile(proj, 100 - q, axis=0)[inv], np.percentile(proj, q, axis=0)[inv]
        d, c = (to * ax[inv]).sum(1), (ctr * ax[inv]).sum(1)
        miss = np.where(d > 0, c + half - hi, lo - (c - half))
        cost += np.abs(d) / rng * (np.maximum(-miss, 0) if one_sided else np.abs(miss))
    return cost


# ---- tracking (offline: uses future frames) ----------------------------------------
def axial_mean(yaw, w):
    """Mean of directions that are only known modulo 180 degrees."""
    return 0.5 * np.arctan2((w * np.sin(2 * yaw)).sum(), (w * np.cos(2 * yaw)).sum())


def meas_cov(xy, sr, sl):
    """Position noise: sr along the line of sight, sl across it."""
    u = (xy - SENSOR) / max(np.linalg.norm(xy - SENSOR), 1e-6)
    R = np.array([[u[0], -u[1]], [u[1], u[0]]])
    return R @ np.diag([sr ** 2, sl ** 2]) @ R.T


def track(dets, times, acc=3.0, gate=3.5, max_gap=1.0):
    """Link per-frame detections and smooth them with a constant-velocity Kalman/RTS pass.

    dets: one (n, 5+) array per frame: x, y, sigma_along_ray, sigma_across, confidence.
    Returns tracks, each a dict with `frames`, `det` (row index or -1 in a filled gap) and
    smoothed `state` (x, y, vx, vy).
    """
    I4, Hm = np.eye(4), np.eye(2, 4)
    live, done = [], []
    for f, D in enumerate(dets):
        still = []
        for tr in live:
            if times[f] - times[tr["last"]] > max_gap:
                done.append(tr)
            else:
                still.append(tr)
        live = still
        for tr in live:
            dt = max(times[f] - times[tr["frames"][-1]], 1e-3)
            F = I4.copy(); F[0, 2] = F[1, 3] = dt
            G = np.array([[dt * dt / 2, 0], [0, dt * dt / 2], [dt, 0], [0, dt]])
            x, P = tr["post"][-1]
            tr["pred"] = (F @ x, F @ P @ F.T + G @ G.T * acc ** 2, F)
        cost = np.full((len(live), len(D)), 1e6)
        for a, tr in enumerate(live):
            x, P, _ = tr["pred"]
            for b in range(len(D)):
                e = D[b, :2] - x[:2]
                S = P[:2, :2] + meas_cov(D[b, :2], D[b, 2], D[b, 3])
                m = e @ np.linalg.solve(S, e)
                if m < gate ** 2 and np.hypot(*e) < 5.0:
                    cost[a, b] = m
        ra, rb = linear_sum_assignment(cost) if cost.size else ([], [])
        got = {a: b for a, b in zip(ra, rb) if cost[a, b] < 1e6}
        for a, tr in enumerate(live):
            x, P, F = tr["pred"]
            b = got.get(a, -1)
            if b >= 0:
                S = P[:2, :2] + meas_cov(D[b, :2], D[b, 2], D[b, 3])
                Kg = np.linalg.solve(S, Hm @ P).T
                post = (x + Kg @ (D[b, :2] - x[:2]), (I4 - Kg @ Hm) @ P)
                tr["last"] = f
            else:
                post = (x, P)
            tr["frames"].append(f); tr["det"].append(b); tr["post"].append(post)
            tr["prior"].append((x, P, F))
        for b in set(range(len(D))) - set(got.values()):
            P0 = np.diag([0, 0, 100.0, 100.0]); P0[:2, :2] = meas_cov(D[b, :2], D[b, 2], D[b, 3])
            x0 = np.array([D[b, 0], D[b, 1], 0, 0.0])
            live.append(dict(frames=[f], det=[b], post=[(x0, P0)], prior=[None], last=f))
    out = []
    for tr in done + live:
        n = tr["frames"].index(tr["last"]) + 1              # drop the coasting tail
        xs, Ps = tr["post"][n - 1]
        S = [xs]
        for k in range(n - 2, -1, -1):
            x, P = tr["post"][k]; xp, Pp, F = tr["prior"][k + 1]
            C = np.linalg.solve(Pp, F @ P).T
            xs, Ps = x + C @ (xs - xp), P + C @ (Ps - Pp) @ C.T
            S.append(xs)
        out.append(dict(frames=np.array(tr["frames"][:n]), det=np.array(tr["det"][:n]),
                        state=np.array(S[::-1]), post=tr["post"][:n], prior=tr["prior"][:n]))
    return out


def lagged_states(tr, t, lag):
    """State of each frame using detections up to `lag` seconds after it: 0 is causal.
    Also returns the last frame index each estimate was allowed to see."""
    S, H = [], np.searchsorted(t, t + lag + 1e-6, side="right") - 1
    for k, h in enumerate(H):
        xs = tr["post"][h][0]
        for j in range(h - 1, k - 1, -1):
            x, P = tr["post"][j]; xp, Pp, F = tr["prior"][j + 1]
            xs = x + P @ F.T @ np.linalg.solve(Pp, xs - xp)
        S.append(xs)
    return np.array(S), H


def sure_speed(v, P, sigmas=3.0):
    """Is this speed real? A new track's velocity is unknown to 10 m/s, so noise alone gives it
    a speed and a direction; compare it with the filter's own uncertainty along that direction."""
    s = np.hypot(*v)
    return s > sigmas * np.sqrt(max(v @ P[2:, 2:] @ v, 0)) / max(s, 1e-9)


def is_still(tr, reach=1.5):
    """Never drove: nine tenths of the track lies within `reach` metres of one spot. Peak speed
    will not do, because half a metre of position noise looks like several metres a second."""
    p = tr["state"][:, :2]
    return np.percentile(np.hypot(*(p - np.median(p, 0)).T), 90) < reach


def track_yaw(tr, yaw, w, moving=2.0, guard=False):
    """Heading per frame: direction of travel when moving, otherwise the nearest moving
    heading in the same track, otherwise the average of the fitted yaws.
    guard: a track that never left one spot gets no motion heading."""
    v = tr["state"][:, 2:]
    fast = np.hypot(v[:, 0], v[:, 1]) > moving
    if fast.sum() >= 3 and not (guard and len(v) >= 10 and is_still(tr)):
        idx = np.where(fast)[0]
        near = idx[np.argmin(np.abs(np.arange(len(v))[:, None] - idx[None]), 1)]
        return np.arctan2(v[near, 1], v[near, 0])
    ok = tr["det"] >= 0
    return np.full(len(v), axial_mean(yaw[ok], w[ok]))


def fillable(ok, t, longest, confirm=3):
    """Missed frames worth filling: a gap no longer than `longest` seconds between
    detections, with at least `confirm` detections in the track before and after it."""
    out, hit = np.zeros(len(ok), bool), np.where(ok)[0]
    for i, (p, q) in enumerate(zip(hit[:-1], hit[1:])):
        if q > p + 1 and t[q] - t[p] <= longest and i + 1 >= confirm and len(hit) - i - 1 >= confirm:
            out[p + 1:q] = True
    return out

"""T3 gate: empty road scenes made from unlabelled sweeps, and DAIR cars inserted into them. See results_jetson/teacher/lidar-proposals.md."""

import numpy as np
from scipy.spatial import cKDTree

from groups import cluster, extent, geom         # groups puts final/ on the path
from beams import UNIT


def keys(p):
    q = np.floor(p / 0.25).astype(np.int64) + 4096
    return (q[:, 0] << 26) | (q[:, 1] << 13) | q[:, 2]


def still_voxels(site, R):
    """Per LiDAR, the 0.25 m cells filled in at least half of every fourth sweep: the old background.py."""
    still = []
    for a in range(2):
        K = []
        for f in range(0, len(site.t), 4):
            j = np.flatnonzero(R[a][f]); p = site.org[a] + (R[a][f][j] * UNIT)[:, None] * site.dir[a][j]
            K.append(np.unique(np.concatenate([keys(p + d) for d in np.r_[np.zeros((1, 3)), np.eye(3), -np.eye(3)] * 0.125])))
        k, n = np.unique(np.concatenate(K), return_counts=True); still.append(k[n >= 0.5 * len(K)])
    return still


def seeds(site, R):
    """The old moving-cluster proposals (propose.py seeds) from both LiDARs, in the layout of groups.groups."""
    still = still_voxels(site, R); rows, pts = [], []
    for f in range(len(site.t)):
        P, src = [], []
        for a in range(2):
            j = np.flatnonzero(R[a][f]); p = site.org[a] + (R[a][f][j] * UNIT)[:, None] * site.dir[a][j]; k = ~np.isin(keys(p), still[a])
            P.append(p[k]); src.append(np.c_[np.full(k.sum(), a), j[k]])
        P, src = np.concatenate(P), np.concatenate(src); h = site.height(P); k = (h > 0.25) & (h < 3) & site.inside(P); P, src = P[k], src[k]
        l = cluster(P, 0.9, 4); r, q = [], []
        for n in range(l.max() + 1 if len(l) else 0):
            i = np.flatnonzero(l == n); L, W = extent(P[i, :2])
            if len(i) >= 10 and 2.0 <= L <= 5.46 and W <= 2.74: r.append([*P[i, :2].mean(0), len(i), L, W, 0, -1, 1, *[0] * 6]); q.append((P[i], src[i]))
        rows.append(np.array(r).reshape(-1, 14)); pts.append(q)
    return rows, pts


def travellers(site, R):
    """Real road users that move, found without T3's background: voxels empty in most sweeps, linked over time."""
    still = still_voxels(site, R)
    C = []
    for f in range(len(site.t)):
        P = []
        for a in range(2):
            j = np.flatnonzero(R[a][f]); p = site.org[a] + (R[a][f][j] * UNIT)[:, None] * site.dir[a][j]; P.append(p[~np.isin(keys(p), still[a])])
        P = np.concatenate(P); h = site.height(P); P = P[(h > 0.25) & (h < 4.5)]; l = cluster(P, 0.9, 3)
        C.append([P[l == k, :2] for k in range(l.max() + 1)])
    dets = [np.array([[*c.mean(0), .6, .6, 1] for c in cs]).reshape(-1, 5) for cs in C]; T = []
    for tr in geom.track(dets, site.t):
        X = tr["state"][:, :2]; net = np.hypot(*(X[-1] - X[0])); path = np.hypot(*np.diff(X, axis=0).T).sum()
        if (tr["det"] >= 0).sum() >= 8 and net >= 4 and path <= 1.5 * net:
            T.append(dict(frames=tr["frames"], xy=X, v=tr["state"][:, 2:], pts=[C[f][d] if d >= 0 else X[k:k + 1] for k, (f, d) in enumerate(zip(tr["frames"], tr["det"]))]))
    return T


def empty(site, R, T, props):
    """R with every known road user's returns replaced by the same beam's nearest free sweep."""
    gone = [np.zeros(r.shape, bool) for r in R]; at = {}
    for tr in T:
        for k, f in enumerate(tr["frames"]): at.setdefault(f, []).append((tr["pts"][k], 0.9 if len(tr["pts"][k]) > 1 else 2.5))
    for f in range(len(site.t)):
        for a in range(2):
            j = np.flatnonzero(R[a][f]); p = site.org[a] + (R[a][f][j] * UNIT)[:, None] * site.dir[a][j]; k = np.zeros(len(j), bool)
            for q, rad in at.get(f, []): k |= cKDTree(q).query(p[:, :2], distance_upper_bound=rad)[0] < rad
            for b in props[f]:
                c, s = np.cos(b[6]), np.sin(b[6]); d = p[:, :2] - b[:2]
                k |= (abs(d @ [c, s]) < b[4] / 2 + .7) & (abs(d @ [-s, c]) < b[3] / 2 + .7)
            gone[a][f, j[k & (site.height(p) > 0.1)]] = True
    out = []
    for r, g in zip(R, gone):
        E = np.array(r)
        for j in np.flatnonzero(g.any(0)):
            free = np.flatnonzero(~g[:, j]); bad = np.flatnonzero(g[:, j])
            if len(free) == 0: E[bad, j] = 0; continue
            i = np.clip(np.searchsorted(free, bad), 1, max(len(free) - 1, 1)); lo, hi = free[i - 1], free[np.minimum(i, len(free) - 1)]
            E[bad, j] = r[np.where(bad - lo <= hi - bad, lo, hi), j]
        out.append(E)
    return out, [g.mean() for g in gone]


class Cars:
    """DAIR cars in their own frame: x forward, z up from the road."""
    def __init__(self, path, odd):
        d = np.load(path); B, n = d["box"], d["n"]; e = np.cumsum(n); self.c = []
        for i, (b, m, z) in enumerate(zip(B, n, e)):
            if i % 2 != odd: continue
            q = d["xyz"][z - m:z] - b[:3] if i == 0 else self.xyz[z - m:z] - b[:3]
            c, s = np.cos(b[6]), np.sin(b[6]); p = np.c_[q[:, 0] * c + q[:, 1] * s, -q[:, 0] * s + q[:, 1] * c, q[:, 2] + b[5] / 2]
            self.c.append((p, b[3:6], (np.arctan2(b[1], b[0]) - b[6]) % (2 * np.pi)))

    xyz = None

    @classmethod
    def load(cls, path, odd):
        cls.xyz = np.load(path)["xyz"]; return cls(path, odd)

    def pick(self, bearing, rng):
        d = np.array([abs((v - bearing + np.pi) % (2 * np.pi) - np.pi) for *_, v in self.c]); k = np.flatnonzero(d < np.deg2rad(20))
        return int(rng.choice(k)) if len(k) else int(d.argmin())


def shoot(site, a, car, x, y, yaw):
    """Which beams of LiDAR a meet the car: (beam, distance of the return or 0 where the car only hides)."""
    p, (l, w, h), _ = car; g = -site.height(np.array([[x, y, 0.0]]))[0]; c, s = np.cos(yaw), np.sin(yaw)
    q = np.c_[x + p[:, 0] * c - p[:, 1] * s, y + p[:, 0] * s + p[:, 1] * c, g + p[:, 2]] - site.org[a]
    ctr = np.array([x, y, g + h / 2]) - site.org[a]; D = site.dir[a]; n = np.linalg.norm(ctr)
    j = np.flatnonzero(D @ ctr / n > np.cos(np.arctan(3.2 / max(n, 4)))); d = D[j]
    if len(j) == 0: return j, np.zeros(0), np.zeros(0)
    along = d @ q.T; off = np.sqrt(np.maximum((q ** 2).sum(1) - along ** 2, 0)); off[along <= 0] = 9; near = np.where(off < 0.12, along, np.inf).min(1)
    ok = np.where(along < near[:, None] + 0.4, off, np.inf); k = ok.argmin(1); r = np.where(np.isfinite(near), along[np.arange(len(j)), k], 0)
    R = np.array([[c, s, 0], [-s, c, 0], [0, 0, 1]]); o = -R @ ctr; u = d @ R.T                       # slab test against the car's box
    with np.errstate(divide="ignore", invalid="ignore"):
        t1, t2 = (-np.array([l, w, h]) / 2 - o) / u, (np.array([l, w, h]) / 2 - o) / u
    lo, hi = np.minimum(t1, t2).max(1), np.maximum(t1, t2).min(1); inside = (hi > lo) & (lo > 0)
    k = (r > 0) | inside
    return j[k], r[k], np.where(r > 0, r, lo)[k]


def counts(T):
    """Distance and return count of unlabelled traffic, to thin the inserted cars to."""
    return np.array([(np.hypot(*x["xy"][k]), len(p)) for x in T if len(x["frames"]) >= 10 and np.hypot(*x["v"].T).max() > 4
                     for k, p in enumerate(x["pts"]) if len(p) >= 3 and np.ptp(p, 0).max() < 5.5])


def insert(site, E, T, cars, seed, lag, n=10, whole=False):
    """E with n cars added. Returns the ranges, a mark per return (car + 1), and the cars' places. lag: seconds
    from each south sweep to its north one. Every second pair of cars stands across the picture's edge."""
    rng = np.random.default_rng(seed); R = [e.copy() for e in E]; mark = [np.zeros(e.shape, np.uint8) for e in E]; t = site.t; info = []; N = counts(T)
    T = [x for x in T if len(x["frames"]) >= 20 and np.hypot(*x["v"].T).max() > 4]; busy = []; tries = 0
    while len(info) < n and tries < 3000:
        tries += 1; tr = T[rng.integers(len(T))]; wait = whole or len(info) % 2 == 1; m = len(tr["frames"]); sp = np.hypot(*tr["v"].T)
        if wait:
            k = rng.integers(m)
            if sp[k] < 2: continue
            dur = t[-1] if whole else rng.uniform(10, 50); t0 = 0 if whole else rng.uniform(0, max(t[-1] - dur, 0)); F = np.flatnonzero((t >= t0) & (t <= t0 + dur))
            xy = np.repeat(tr["xy"][k:k + 1], len(F), 0); yaw = np.full(len(F), np.arctan2(*tr["v"][k][::-1]))
        else:
            f0 = rng.integers(0, len(t) - m + 1); F = np.arange(f0, f0 + m); xy = tr["xy"]; good = np.flatnonzero(sp > 2)
            i = good[np.abs(good[None] - np.arange(m)[:, None]).argmin(1)]; yaw = np.arctan2(tr["v"][i, 1], tr["v"][i, 0])
        pos = dict(zip(F.tolist(), xy)); clash = any(np.hypot(*(o[f] - pos[f])) < 6.5 for o in busy for f in pos.keys() & o.keys())
        if clash: continue
        rank = rng.random(); mid = len(F) // 2; c = cars.pick((np.arctan2(xy[mid, 1], xy[mid, 0]) - yaw[mid]) % (2 * np.pi), rng); l, w, h = cars.c[c][1]
        g = -site.height(np.c_[xy, np.zeros(len(xy))]); vis = np.array([site.touches((x, y, z, w, l, h, a)) if z == z else 0 for (x, y), z, a in zip(xy, g, yaw)])
        if not (((vis > 0) & (vis < 0.7)).sum() >= 5 if len(info) % 4 >= 2 else vis[mid] >= 0.7): continue
        v = np.zeros((len(F), 2)) if wait else tr["v"]
        busy.append(pos); info.append(dict(car=c, wait=bool(wait), frames=F, xy=xy, yaw=yaw, vis=vis)); hit = {}
        for f, (x, y), h, u in zip(F, xy, yaw, v):
            D = np.sort(np.abs(N[:, 0] - np.hypot(x, y))); want = np.quantile(N[np.abs(N[:, 0] - np.hypot(x, y)) <= max(5, D[30]), 1], rank); todo = []
            for a in range(2):
                x1, y1 = (x, y) if a == 0 else (x, y) + u * lag[f]; key = (a, x1, y1, h)
                if key not in hit: hit = hit if wait else {}; hit[key] = shoot(site, a, cars.c[c], x1, y1, h)
                j, r, near = hit[key]; old = R[a][f, j] * UNIT; front = (old == 0) | (old > near); j, r = j[front], r[front]
                todo.append((a, j, r))
            keep = min(1, want / max(sum((r > 0).sum() for *_, r in todo), 1))
            for a, j, r in todo:
                back = (r > 0) & (rng.random(len(r)) < keep); R[a][f, j] = np.where(back, (r + rng.normal(0, .02, len(r))) / UNIT, 0).astype(np.uint16)
                mark[a][f, j] = np.where(back, len(info), 0)
    return R, mark, info

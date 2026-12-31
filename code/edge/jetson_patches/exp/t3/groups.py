"""T3: groups of LiDAR returns that stand in front of the empty road, found in the LiDARs' own beams. No labels.

1. Background. Per beam, a surface is background when the beam reads its distance in most 5 s blocks of the
   recording, leaving out blocks in which something nearer hid it. A leaf that flickers does that; a car that waits
   for a while does not.
2. Foreground. A return nearer than the beam's farthest background surface, not on one itself, and 0.25-3 m above
   the road. A beam without any background surface has only foreground.
3. Groups. Each LiDAR's foreground returns are clustered, too large groups are split, and groups of the two LiDARs
   that touch are joined: the sweeps are up to 75 ms apart, so a moving car stands in two places.
4. Road. A group counts only near the path of unlabelled traffic (lanes).
5. Confirmation. geom.track links groups; one counts where 3 of 5 consecutive sweeps have it.

The background uses the whole recording, so this is an offline method.
"""
import json
import os
import pickle
import sys

import numpy as np
from scipy.ndimage import distance_transform_edt, median_filter
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components
from scipy.spatial import cKDTree

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "final"))
import geom
from beams import COLS, LIDARS, RINGS, UNIT

BIN, NB, Z, W, H = 0.25, 362, 5.23, 1920, 1200
SET = dict(block=5.0, share=0.7, low=0.25, high=3.0, eps=0.9, core=3, few=4, pool=0, now=2, long=6.5, wide=3.2, top=2.7,
           lane=2.0, hits=3, window=5, min_long=0.0, min_n=0.0, life=0, min_top=0.0, min_wide=0.0, ref=0, slack=1, per=1)


class Site:
    """Fixed geometry of one recording: beams, camera, road."""
    def __init__(self, seq, cache, inputs, transforms, r):
        self.seq = seq; self.t = np.load(f"{cache}/{seq}_south_time.npy"); self.t = self.t - self.t[0]
        T = np.array(json.load(open(transforms))["s03"])
        road = pickle.load(open(f"{inputs}/road_s03b.pkl", "rb")); m = next(iter(road["maps"].values())); assert road["cell"] == 1.0
        g = np.full((130, 160), np.nan); k = np.array(list(m)); g[k[:, 0] + 10, k[:, 1] + 80] = list(m.values())
        d, j = distance_transform_edt(np.isnan(g), return_indices=True)
        self.road = np.where(d <= 15, median_filter(g[tuple(j)], 3), np.nan)
        self.shipped = np.array(r["K"]), np.c_[r["R"], r["tr"]]
        self.org, self.dir, self.use = [], [], []
        for lidar in LIDARS:
            D = np.load(f"{cache}/{seq}_{lidar}_dir.npy").reshape(-1, 3).astype(float); o = np.zeros(3)
            if lidar == "north": D, o = D @ T[:3, :3].T, T[:3, 3].copy()
            o[2] += Z; ok = np.zeros(len(D), bool)
            for r in np.arange(4, 100, 1.0):                # beams that can meet a car in the detection range
                p = o + r * D; h = self.height(p); ok |= (h > 0) & (h < 4.5) & self.inside(p)
            self.org.append(o); self.use.append(np.flatnonzero(ok)); self.dir.append(D[ok])

    def height(self, p):
        i, j = np.floor(p[:, 0]).astype(int) + 10, np.floor(p[:, 1]).astype(int) + 80
        ok = (i >= 0) & (i < 130) & (j >= 0) & (j < 160); g = np.full(len(p), np.nan); g[ok] = self.road[i[ok], j[ok]]
        return p[:, 2] - g

    def inside(self, p):
        """The detector's range. Returns outside the picture stay: a car cut by its edge still counts (touches)."""
        return (p[:, 0] >= 0) & (p[:, 0] <= 102.4) & (abs(p[:, 1]) <= 51.2)

    def touches(self, b):
        """Share of a box's projection (x, y, bottom, w, l, h, yaw) inside the picture, by the scorer's rule for labels in
        tumtraf_to_dair.py: shipped calibration, corners in front of the camera. 0: the box does not count."""
        x, y, z, w, l, h, yaw = b[:7]; c, s = np.cos(yaw), np.sin(yaw); K, M = self.shipped
        q = np.array([(x + c * u * l / 2 - s * v * w / 2, y + s * u * l / 2 + c * v * w / 2, z + t * h) for u in (1, -1) for v in (1, -1) for t in (0, 1)])
        cam = q @ M[:, :3].T + M[:, 3]; cam = cam[cam[:, 2] > 0.1]
        if len(cam) == 0: return 0.0
        uv = cam @ K.T; uv = uv[:, :2] / uv[:, 2:]; lo, hi = uv.min(0), uv.max(0)
        i = np.minimum(hi, (W, H)) - np.maximum(lo, 0); return float(np.prod(np.maximum(i, 0)) / max(np.prod(hi - lo), 1e-6))

    def ranges(self, cache):
        return [np.load(f"{cache}/{self.seq}_{l}_range.npy", mmap_mode="r").reshape(-1, RINGS * COLS)[:, u] for l, u in zip(LIDARS, self.use)]


def background(R, t, s):
    """Stable (beam, distance bin) pairs and each beam's farthest stable bin (-1: none)."""
    b = (t // s["block"]).astype(int); b = np.minimum(b, max(int(round(t[-1] / s["block"])) - 1, 0)); nb = b.max() + 1
    n = np.zeros((R.shape[1], NB), np.uint8); hid = np.zeros((R.shape[1], NB), np.uint8); every = np.arange(R.shape[1])
    for k in range(nb):
        A = R[b == k]; hit = np.zeros((R.shape[1], NB), bool); f, j = np.nonzero(A)
        hit[j, (A[f, j] * UNIT / BIN).astype(int)] = True
        last = NB - 1 - hit[:, ::-1].argmax(1); m = hit.any(1) & (last < NB - 3); hid[every[m], last[m] + 3] += 1
        hit[:, 1:-1] |= hit[:, 2:].copy() | hit[:, :-2].copy(); n += hit
    np.cumsum(hid, 1, out=hid)                       # blocks in which something nearer hid this distance do not count
    st = (n >= s["share"] * (nb - hid.astype(np.float32))) & (n >= 2)
    return st, np.where(st.any(1), NB - 1 - st[:, ::-1].argmax(1), -1)


def compare(own, other, use, use2, s):
    """Correct this recording's background with the other recording's, beam by beam (the mast and LiDARs did not move).
    A surface known there is background here too. A surface only here, with clear sight 1 m farther there, is an object."""
    (st, far), (st2, far2) = own, other; at = np.full(RINGS * COLS, -1); at[use2] = np.arange(len(use2)); k = at[use]; ok = k >= 0
    S = np.zeros_like(st); S[ok] = st2[k[ok]]; F = np.where(ok, far2[k], -1)
    for _ in range(s["slack"]): S[:, 1:-1] |= S[:, 2:].copy() | S[:, :-2].copy()
    new = st & ~S & (np.arange(NB)[None] < (F - 4)[:, None])
    if s["ref"] == 2: new |= st & ~S & (F < 0)[:, None]        # the beam met nothing lasting there, here it does
    st = (st & ~new) | S
    return st, np.where(st.any(1), NB - 1 - st[:, ::-1].argmax(1), -1)


def cluster(p, eps, core):
    """DBSCAN on few points: core points joined within eps, border points go to a core neighbour; -1 is noise."""
    n = len(p); lab = np.full(n, -1)
    if n == 0: return lab
    q = cKDTree(p).query_pairs(eps, output_type="ndarray"); c = np.bincount(q.ravel(), minlength=n) + 1 >= core
    k = c[q].all(1); comp = connected_components(coo_matrix((np.ones(k.sum()), q[k].T), (n, n)), directed=False)[1]
    lab[c] = np.unique(comp[c], return_inverse=True)[1] if c.any() else -1
    for a, b in ((0, 1), (1, 0)):
        m = ~c[q[:, a]] & c[q[:, b]]; lab[q[m, a]] = lab[q[m, b]]
    return lab


ANG = np.deg2rad(np.arange(0, 90, 3)); ROT = np.stack([np.cos(ANG), np.sin(ANG)])


def extent(xy):
    """Length and width of the smallest upright rectangle around the points."""
    u, v = xy @ ROT, xy @ np.stack([-ROT[1], ROT[0]]); du, dv = np.ptp(u, 0), np.ptp(v, 0); k = np.argmin((du + .05) * (dv + .05))
    return max(du[k], dv[k]), min(du[k], dv[k])


def split(p, h, idx, s, eps):
    if len(idx) == 0: return
    lab = cluster(p[idx], eps, s["core"])
    for k in range(lab.max() + 1):
        i = idx[lab == k]
        if len(i) < s["few"]: continue
        L, Wd = extent(p[i, :2])
        if L > s["long"] or Wd > s["wide"]:
            if eps > 0.35: yield from split(p, h, i, s, eps * 0.65)
            continue
        top = np.percentile(h[i], 97)
        if top <= s["top"]: yield i, L, Wd, top


def lanes(T):
    """Points along the paths of travellers faster than 4 m/s: where traffic drives."""
    return np.concatenate([x["xy"][np.hypot(*x["v"].T) > 2] for x in T if len(x["frames"]) >= 10 and np.hypot(*x["v"].T).max() > 4])


def join(p, h, own, s):
    """Groups of one sweep: split() per LiDAR, then groups of the two within eps are joined if they still fit one car."""
    A = [[g[0] for g in split(p, h, np.flatnonzero(own == a), {**s, "few": 2, "core": 2}, s["eps"])] for a in range(2)]; used = set()
    near = sorted((cKDTree(p[i, :2]).query(p[j, :2])[0].min(), a, b) for a, i in enumerate(A[0]) for b, j in enumerate(A[1])); out = []
    for d, a, b in near:
        if d > s["eps"] or (0, a) in used or (1, b) in used: continue
        i = np.r_[A[0][a], A[1][b]]; L, Wd = extent(p[i, :2])
        if L <= s["long"] and Wd <= s["wide"]: used |= {(0, a), (1, b)}; out.append(i)
    out += [i for k in range(2) for n, i in enumerate(A[k]) if (k, n) not in used]
    for i in out:
        if len(i) >= s["few"]: yield i, *extent(p[i, :2]), np.percentile(h[i], 97)


def groups(site, R, s, road, bg=None):
    """Groups per sweep, and each group's returns. Rows: x, y, n, length, width, top, track, 3-of-5 confirmed, then of the
    whole track: 90% length, median n, sweeps, 90% width, median top, distance moved. keep() applies the track limits."""
    road = cKDTree(road); bg = bg or [background(r, site.t, s) for r in R]; rows, pts = [], []
    F = []
    for f in range(len(R[0])):
        P, src = [], []
        for a in range(2):
            r = R[a][f]; j = np.flatnonzero(r); d = r[j] * UNIT; b = (d / BIN).astype(int); st, far = bg[a]
            k = ~st[j, b] & ((far[j] < 0) | (b < far[j])); j, d = j[k], d[k]
            P.append(site.org[a] + d[:, None] * site.dir[a][j]); src.append(np.c_[np.full(len(j), a), j])
        P, src = np.concatenate(P), np.concatenate(src); h = site.height(P); k = (h > s["low"]) & (h < s["high"]) & site.inside(P)
        F.append((P[k], h[k], src[k]))
    for f in range(len(F)):
        near = [F[f]] + [F[g] for g in range(max(f - s["pool"], 0), min(f + s["pool"] + 1, len(F))) if g != f]    # this sweep's returns come first
        P, h = (np.concatenate([x[k] for x in near]) for k in (0, 1)); m = len(F[f][0]); G = []
        own = np.concatenate([x[2][:, 0] for x in near]); each = join(P, h, own, s) if s["per"] else split(P, h, np.arange(len(P)), s, s["eps"])
        for i, L, Wd, top in each:
            i = i[i < m]
            if len(i) >= s["now"] and road.query(P[i, :2].mean(0))[0] < s["lane"]: G.append((i, L, Wd, top))
        rows.append(np.array([[*P[i, :2].mean(0), len(i), L, Wd, top, -1, 0, *[0] * 6] for i, L, Wd, top in G]).reshape(-1, 14)); pts.append([(P[i], F[f][2][i]) for i, *_ in G])
    dets = [np.c_[r[:, :2], np.full((len(r), 2), 0.6), np.ones(len(r))] for r in rows]
    for n, tr in enumerate(geom.track(dets, site.t)):
        hit = tr["det"] >= 0; c = np.convolve(hit, np.ones(s["window"]), "full")          # c[k]: hits in the window ending at k
        good = np.array([c[k:k + s["window"]].max() >= s["hits"] for k in range(len(hit))])
        X = np.array([rows[f][d] for f, d in zip(tr["frames"][hit], tr["det"][hit])])
        xy = tr["state"][:, :2]; q = (np.percentile(X[:, 3], 90), np.median(X[:, 2]), hit.sum(), np.percentile(X[:, 4], 90), np.median(X[:, 5]), np.hypot(*(xy - xy[0]).T).max())
        for f, d, g in zip(tr["frames"], tr["det"], good):
            if d >= 0: rows[f][d, 6:] = n, g, *q
    return rows, pts


def keep(r, s):
    """Which rows count: confirmed, and their track is long, dense and lasting enough."""
    return (r[:, 7] == 1) & (r[:, 8] >= s["min_long"]) & (r[:, 9] >= s["min_n"]) & (r[:, 10] >= s["life"]) & (r[:, 11] >= s["min_wide"]) & (r[:, 12] >= s["min_top"])


if __name__ == "__main__":                       # self-check on a made-up beam set
    t = np.arange(0, 60, .1); R = np.full((600, 4), 20 / UNIT, np.uint16); rng = np.random.default_rng(0)
    R[100:300, 1] = 12 / UNIT                      # a car waits 20 s in front of the road
    R[:, 2] = np.where(rng.random(600) < .3, 8, 20) / UNIT   # a leaf flickers at 8 m
    R[:, 3] = 0; R[50, 3] = 10 / UNIT                # sky, one drop
    st, far = background(R, t, SET); b = int(12 / BIN)
    assert not st[1, b] and st[2, int(8 / BIN)] and far[3] == -1 and far[1] == int(20 / BIN) + 1
    p = np.r_[rng.normal(0, .1, (8, 3)), rng.normal(5, .1, (8, 3)), [[50, 0, 0]]]; l = cluster(p, .9, 3)
    assert l.max() == 1 and l[-1] == -1 and len(set(l[:8])) == 1 and l[0] != l[8]
    s = {**SET, "slack": 1}; one = lambda *k: np.isin(np.arange(NB), k)[None]     # one beam in both recordings
    own, use = (one(40, 80), np.array([80])), np.array([7]); near = lambda *k: compare(own, (one(*k), np.array([max(k)])), use, use, s)[0][0]
    assert not near(80)[40] and near(80)[80]       # clear sight past it in the other recording: an object
    assert near(40, 80)[40] and near(42)[40:44].all()     # known there too, or nothing seen beyond it: background
    q = np.r_[rng.normal((20, 0, 1), .1, (6, 3)), rng.normal((21, 0, 1), .1, (6, 3)), rng.normal((40, 0, 1), .1, (6, 3))]; own = np.repeat([0, 1, 1], 6)
    assert sorted(len(g[0]) for g in join(q, q[:, 2], own, {**SET, "eps": 1.6})) == [6, 12]     # one car seen by both, one by the north only
    print("groups.py ok")

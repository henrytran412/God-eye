"""The DAIR check of fit_score.py: does a new score put right boxes above wrong ones more often? Rule: results_jetson/teacher/fit-score.md.

  python3 fit_score_dump.py <source config> --weights yolo11m.pt --split val --n 600 --out val.npz     on the Jetson, in the container
  python fit_score_check.py val.npz 600                                                                 anywhere

Right: 3D IoU of 0.5 with a car, one to one. The AUC is weighted until SHARE of the boxes are half-hidden, as on the target's unlabelled day sweeps."""
import sys

import numpy as np

import fit_score as F

PATH, FRAMES, ORIGIN = sys.argv[1], int(sys.argv[2]), np.array([0, 0, 5.75])       # DAIR's LiDAR in its own frame, from its scan lines
SHARE, HALF = .25, .70
class Dump:
    def __init__(s, path):
        d = np.load(path); [setattr(s, k, d[k]) for k in d.files]; cut = lambda a, n: np.split(a, np.cumsum(n)[:-1]); s.B, s.Y, s.P, s.Far, s.D = cut(s.boxes, s.nbox), cut(s.right, s.nbox), cut(s.pts, s.npts), cut(s.far, s.nfar), cut(s.det, s.ndet); s.n = len(s.ids); s.f = np.repeat(np.arange(s.n), s.nbox); s.y = s.right > 0
        b = s.boxes.astype(float); s.conf, s.iou, s.sup = b[:, 9], b[:, 12], .5+.5*np.minimum(b[:, 11]/10, 1); s.now = s.conf*np.sqrt(s.iou)*s.sup; s.ratio = np.concatenate([[F.area(q[13:17])/max(F.area(F.outline(q, s.K[i], s.l2c[i], s.size)[0]), 1) for q in s.B[i].astype(float)] for i in range(s.n)]+[[]]); s.low = s.ratio < HALF
def auc(v, y, w):
    o = np.argsort(v, kind="stable"); v, y, w = v[o], y[o], w[o]; g = np.r_[0, np.cumsum(v[1:] != v[:-1])]; P, N = np.bincount(g, w*y), np.bincount(g, w*~y); return (P*(np.cumsum(N)-N/2)).sum()/max(P.sum()*N.sum(), 1e-12)
def weight(low): p = low.mean(); return np.where(low, SHARE/max(p, 1e-9), (1-SHARE)/max(1-p, 1e-9))
def compare(d, new, draws=2000, seed=0):
    full = lambda k: (auc(new[k], d.y[k], w := weight(d.low[k]))-auc(d.now[k], d.y[k], w)); k0 = np.arange(len(d.y)); at = np.split(k0, np.cumsum(d.nbox)[:-1]); g = np.random.default_rng(seed); B = [full(np.concatenate([at[j] for j in g.integers(0, d.n, d.n)])) for _ in range(draws)]; one = np.ones(len(d.y)); v = ~d.low
    return dict(now_w=auc(d.now, d.y, weight(d.low)), new_w=auc(new, d.y, weight(d.low)), gain=full(k0), ci=np.percentile(B, [2.5, 97.5]) if draws else (np.nan, np.nan), now=auc(d.now, d.y, one), new=auc(new, d.y, one), open=auc(new[v], d.y[v], one[v])-auc(d.now[v], d.y[v], one[v]), hid=auc(new[d.low], d.y[d.low], one[d.low])-auc(d.now[d.low], d.y[d.low], one[d.low]))
def show(n, r): print(f"{n:34s} weighted {r['now_w']:.3f} -> {r['new_w']:.3f}, {r['gain']:+.3f} [{r['ci'][0]:+.3f}, {r['ci'][1]:+.3f}] | as it is {r['now']:.3f} -> {r['new']:.3f} ({r['new']-r['now']:+.3f}) | not hidden {r['open']:+.3f}, half-hidden {r['hid']:+.3f}", flush=True)
d = Dump(PATH); assert d.n == FRAMES; A_, B_ = [], []
for i in range(d.n):
    b = d.B[i].astype(float); P = d.P[i].astype(float)
    if len(b): uv, z = F.camera(P, d.K[i], d.l2c[i]); A_.append(F.seen_overlap(b, b[:, 13:17], d.K[i], d.l2c[i], d.size, uv, z, P[:, 2]+1.70)); B_.append(F.passing(b, [(ORIGIN, P)]))
a, p = np.concatenate(A_), np.concatenate(B_); print(f"{d.n} frames, {len(d.y)} boxes, {d.y.mean():.1%} right, half-hidden {d.low.mean():.1%} (weighted to {SHARE:.0%}); beams passing: right {p[d.y].mean():.3f}, wrong {p[~d.y].mean():.3f}"); print("decides: weighted AUC, now -> new, gain [95% over 2,000 draws of frames]")
ra, rb = compare(d, d.conf*np.sqrt(a)*d.sup), compare(d, d.now*(1-p)); show("A, overlap without the hidden part", ra); show("B, beams that pass", rb)
print("A", "PASS" if ra["gain"] >= .02 and ra["ci"][0] > 0 and ra["open"] >= -.005 else "FAIL", "| B", "PASS" if rb["gain"] >= .02 and rb["ci"][0] > 0 else "FAIL")

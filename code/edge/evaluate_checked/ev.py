"""Independent re-implementation of the two metrics on development frames 540-2159 (or those of span.py). numpy only."""
import os, sys, json, math
import numpy as np
from loadpkl import load
from span import FIRST, END, SEQS
C = os.environ["CHECKED_DATA"]                                       # obj_*.json, ev/label_2 and pkl: see README.md
F = [r for q in SEQS for r in json.load(open(f"{C}/obj_{q}.json")) if FIRST <= r["frame"] < END]; assert [r["frame"] for r in F] == list(range(FIRST, END))
SEQ = np.array([r["seq"] for r in F]); TIME = np.array([r["t"] for r in F]); N = len(F)
SUB = {"all": np.ones(N), **{q: (SEQ == q)*1. for q in SEQS if (SEQ == q).sum() >= 100}}          # a recording with fewer frames has no row of its own
CARS = ("car", "truck", "bus"); NAMES = {0: "car", 1: "truck", 2: "construction_vehicle", 3: "bus"}      # config order; others map to other classes

def frames(name):
    if os.path.exists(f"{C}/pc/{name}.json"): return json.load(open(f"{C}/pc/{name}.json"))      # predictions assembled on the PC
    P, tok = load(f"{C}/pkl/{name}.pkl", True)
    n = [int(t.rsplit("/", 1)[-1].split(".")[0]) for t in tok]; k = n.index(FIRST); assert n[k:k+N] == list(range(FIRST, END)), "frame order"
    return P[k:k+N]                                                    # the other entries are not used

# ---------------------------------------------------------------- centre distance
def cd_prep(P, drop=None):
    rows = [(s, i, b[0], b[1]) for i, (B, S, L) in enumerate(P) for b, s, l in zip(B, S, L) if l == 0 and 0 <= b[0] <= 102.4 and -51.2 <= b[1] <= 51.2]
    sc = np.array([r[0] for r in rows]); fr = np.array([r[1] for r in rows], int); xy = np.array([r[2:] for r in rows]).reshape(-1, 2); o = np.argsort(-sc, kind="stable")
    G = [[(o_[0], o_[2], o_[3]) for o_ in r["objs"] if o_[1] in ("Car", "Van")] for r in F]
    sc, fr, xy = sc[o], fr[o], xy[o]; hit = np.zeros((4, len(sc)), bool); who = np.full((4, len(sc)), -1)
    for t, thr in enumerate((.5, 1, 2, 4)):
        free = [list(range(len(g))) for g in G]
        for k in range(len(sc)):
            f = free[fr[k]]
            if not f: continue
            d = [math.hypot(G[fr[k]][j][1]-xy[k, 0], G[fr[k]][j][2]-xy[k, 1]) for j in f]; m = int(np.argmin(d))
            if d[m] < thr: hit[t, k] = True; who[t, k] = f.pop(m)
    if drop is not None:                                               # ignore given (seq, track): its labels and the boxes matched to it
        keep = np.array([not any(who[t, k] >= 0 and (F[fr[k]]["seq"], G[fr[k]][who[t, k]][0]) == drop for t in (3,)) for k in range(len(sc))]) if len(sc) else np.zeros(0, bool)
        sc, fr, xy, hit, who = sc[keep], fr[keep], xy[keep], hit[:, keep], who[:, keep]; ng = np.array([sum((F[i]["seq"], c[0]) != drop for c in g) for i, g in enumerate(G)])
    else: ng = np.array([len(g) for g in G])
    return dict(s=sc, f=fr, xy=xy, hit=hit, who=who, ng=ng, G=G)
RI = np.linspace(0, 1, 101)
def cd_ap(M, w, per=False, ties=False):
    ww = w[M["f"]]; k = ww > 0; ww = ww[k]; n = np.cumsum(ww); npos = (w*M["ng"]).sum(); out = []
    end = None
    if ties: s = M["s"][k]; end = np.r_[s[1:] != s[:-1], True] if len(s) else np.zeros(0, bool)
    for h in M["hit"]:
        tp = np.cumsum(ww*h[k])
        if len(n) == 0 or npos == 0: out.append(0.); continue
        r, p = tp/npos, tp/n
        if ties: r, p = r[end], p[end]
        q = np.interp(RI, r, p, right=0)[11:] - .1; out.append(100*np.clip(q, 0, None).mean()/.9)
    return out if per else float(np.mean(out))

# ---------------------------------------------------------------- KITTI car AP, moderate, R40
def corners(b): # cx, cy, x_dim, y_dim, clockwise angle
    cx, cy, a, d, r = b; c, s = math.cos(r), math.sin(r)
    return [(c*x+s*y+cx, -s*x+c*y+cy) for x, y in ((-a/2, -d/2), (-a/2, d/2), (a/2, d/2), (a/2, -d/2))]
def inter(p, q):                                                       # convex clipping, own code
    def area2(P): return sum(P[i-1][0]*P[i][1]-P[i][0]*P[i-1][1] for i in range(len(P)))
    if area2(q) < 0: q = q[::-1]
    for i in range(4):
        (ax, ay), (bx, by) = q[i-1], q[i]; out = []; side = lambda P: (bx-ax)*(P[1]-ay)-(by-ay)*(P[0]-ax)
        for j in range(len(p)):
            u, v = p[j-1], p[j]; su, sv = side(u), side(v)
            if (su >= 0) != (sv >= 0): t = su/(su-sv); out.append((u[0]+t*(v[0]-u[0]), u[1]+t*(v[1]-u[1])))
            if sv >= 0: out.append(v)
        p = out
        if len(p) < 3: return 0.
    return abs(area2(p))/2
def overlaps(D, G):                                                    # rows: x, y(down, bottom), z, l, h, w, ry
    bev, d3 = np.zeros((len(D), len(G))), np.zeros((len(D), len(G))); cd = [corners((d[0], d[2], d[3], d[5], d[6])) for d in D]; cg = [corners((g[0], g[2], g[3], g[5], g[6])) for g in G]
    for i, d in enumerate(D):
        for j, g in enumerate(G):
            if math.hypot(d[0]-g[0], d[2]-g[2]) > (math.hypot(d[3], d[5])+math.hypot(g[3], g[5]))/2: continue
            a = inter(cd[i], cg[j]);
            if a <= 0: continue
            bev[i, j] = np.float32(a/(d[3]*d[5]+g[3]*g[5]-a)); a = float(np.float32(a)); ih = min(d[1], g[1])-max(d[1]-d[4], g[1]-g[4])
            if ih > 0: d3[i, j] = np.float32(ih*a/(d[3]*d[4]*d[5]+g[3]*g[4]*g[5]-ih*a))
    return bev, d3
GT = []
for r in F:
    L = [x.split() for x in open(f"{C}/ev/label_2/{r['frame']:06d}.txt")]; assert len(L) == len(r["objs"]), r["frame"]
    for x, o in zip(L, r["objs"]): assert abs(float(x[8])-o[7]) < 2e-3 and abs(float(x[10])-o[5]) < 2e-3, "label order"
    bb = [list(map(float, x[4:8])) for x in L]
    GT.append(dict(car=[x[0] == "Car" for x in L], ign=[-1 if x[0] != "Car" else int(int(x[2]) > 1 or float(x[1]) > .3 or b[3]-b[1] <= 25) for x, b in zip(L, bb)], id=[(r["seq"], o[0]) for o in r["objs"]], ty=[o[1] for o in r["objs"]],
                   box=[[float(x[11]), float(x[12]), float(x[13]), float(x[10]), float(x[8]), float(x[9]), float(x[14])] for x in L],
                   # the same boxes in the ground (LiDAR) frame: vertical is vertical
                   gbox=[[o[2], -(o[4]-o[7]/2), o[3], o[5], o[7], o[6], -o[8]] for o in r["objs"]]))
def kitti_prep(P, cut=.45, ground=False):
    out = []
    for r, g, (B, S, L) in zip(F, GT, P):
        R, t, K = np.array(r["R"]), np.array(r["tr"]), np.array(r["K"]); D, sc, ign = [], [], []
        for b, s, l in zip(B, S, L):
            if s <= cut or NAMES.get(l) not in CARS: continue
            x, y, z, wd, ln, h, yaw = b[:7]; c, sn = math.cos(yaw), math.sin(yaw)
            q = np.array([(x+c*a*ln/2-sn*e*wd/2, y+sn*a*ln/2+c*e*wd/2, z+u*h) for a in (1, -1) for e in (1, -1) for u in (0, 1)])@R.T+t; v = q@K.T; v = v[:, :2]/v[:, 2:]
            y1, y2 = max(v[:, 1].min(), 0.), min(v[:, 1].max(), 1080.); cam = R@np.array([x, y, z])+t
            D.append([x, -z, y, ln, h, wd, -yaw] if ground else [round(float(e), 4) for e in (*cam, ln, h, wd, .5*math.pi-yaw)]); sc.append(round(s, 4)); ign.append(int(abs(round(y2, 4)-round(y1, 4)) < 25))
        bev, d3 = overlaps(D, g["gbox"] if ground else g["box"]); out.append(dict(sc=sc, ign=ign, bev=bev, d3=d3))
    return out
def match(ov, ig, idt, sc, th, fp, mo=.5):                             # KITTI's per-frame assignment
    used = set(); tp, who = [], {}; n = len(sc)
    for i, gi in enumerate(ig):
        if gi == -1: continue
        best, bj, viaign = None, -1, False
        for j in range(n):
            if j in used or (fp and sc[j] < th) or ov[j, i] <= mo: continue
            if not fp:
                if best is None or sc[j] > best: best, bj = sc[j], j
            elif idt[j] == 0 and (best is None or viaign or ov[j, i] > best): best, bj, viaign = ov[j, i], j, False
            elif idt[j] == 1 and best is None: best, bj, viaign = 0., j, True
        if bj < 0: continue
        used.add(bj)
        if gi == 1 or idt[bj] == 1: continue
        tp.append(sc[bj]); who[i] = bj
    return tp, who, (sum(idt[j] == 0 and j not in used and sc[j] >= th for j in range(n)) if fp else 0)
def kitti_table(E, key, ignore=None):                                  # per-frame step functions of the score threshold
    ts, tf, es, ef, et, ep, ng = [], [], [], [], [], [], np.zeros(N)
    for f, (e, g) in enumerate(zip(E, GT)):
        ig = [1 if (ignore is not None and a == 0 and i in ignore) else a for a, i in zip(g["ign"], g["id"])]; ng[f] = ig.count(0)
        if not e["sc"]: continue
        a = match(e[key], ig, e["ign"], e["sc"], 0, False)[0]; ts += a; tf += [f]*len(a); T = Fp = 0
        for th in sorted(set(e["sc"]), reverse=True):
            tp, _, fp = match(e[key], ig, e["ign"], e["sc"], th, True)
            if len(tp) != T or fp != Fp: es.append(th); ef.append(f); et.append(len(tp)-T); ep.append(fp-Fp); T, Fp = len(tp), fp
    o = np.argsort(-np.array(ts), kind="stable"); q = np.argsort(-np.array(es), kind="stable")
    return dict(ts=np.array(ts)[o], tf=np.array(tf, int)[o], es=np.array(es)[q], ef=np.array(ef, int)[q], et=np.array(et)[q], ep=np.array(ep)[q], ng=ng)
def kitti_ap(M, w):
    n = (w*M["ng"]).sum()
    if n == 0 or len(M["ts"]) == 0: return 0.
    s = np.repeat(M["ts"], w[M["tf"]].astype(int)); m = len(s); cur = 0.; idx = []; i = 0
    while i < m:                                                       # KITTI's 41-point threshold pick, skipping ahead
        if i < m-1:
            i = max(i, min(math.ceil(cur*n-1.5)-2, m-1))                 # jump close, then the literal test decides
            while i < m-1 and (i+2)/n-cur < cur-(i+1)/n: i += 1
        idx.append(i); cur += 1/40.; i += 1
    if not idx: return 0.
    we = w[M["ef"]]; T, P = np.cumsum(we*M["et"]), np.cumsum(we*M["ep"]); k = np.searchsorted(-M["es"], -s[idx], side="right")-1
    t, p = T[k], P[k]; pr = np.zeros(41); m = min(len(idx), 41); pr[:m] = (t/np.maximum(t+p, 1e-9))[:m]; pr = np.maximum.accumulate(pr[::-1])[::-1]
    return float(pr[1:].sum()/40*100)

"""T3 gate: how many inserted cars are found, and how many false groups appear without them.
Rules and results: results_jetson/teacher/lidar-proposals.md. Run beams.py and dair_cars.py first. In this order:

  python gate.py prep  <work dir> <checker>                              empty scenes: travellers and camera cars taken out
  python gate.py prep2 <work dir> <checker>                              road users that drove up and stopped taken out
  python gate.py tune  <work dir> <checker> '[{"eps": 1.2}, ...]' name   settings on the tuning cars
  python gate.py show  <work dir> <checker> '{"life": 10}' name tune     the same table with other track limits
  python gate.py final <work dir> <checker>                              the one reading, frozen settings
"""
import json
import os
import pickle
import sys
import time
from concurrent.futures import ProcessPoolExecutor

import numpy as np

import groups as G
import scenes as C
from beams import SEQ, UNIT

MODE, OUT, CHECK = sys.argv[1:4]
SEQS = ("s03", "s04")
FROZEN = dict(eps=1.6, ref=1, slack=3, lane=3.5)           # chosen on the tuning cars, before the reading
LIMITS = dict(s03=dict(min_wide=0.6, min_top=0.5, min_long=1.5, life=3), s04=dict(min_wide=1.3, life=40))


def site(seq):
    r = json.load(open(f"{CHECK}/obj_{seq}.json"))[0]        # shipped camera calibration only
    return G.Site(seq, f"{OUT}/cache", f"{OUT}/in", f"{OUT}/../../north_to_south.json", r)


def prep(seq):
    t0 = time.time(); st = site(seq); R = [np.array(r) for r in st.ranges(f"{OUT}/cache")]; T = C.travellers(st, R)
    props = pickle.load(open(f"{OUT}/in/boxes.props", "rb"))["props"][SEQ[seq][0] - 540:SEQ[seq][1] - 540]
    E, g = C.empty(st, R, T, props); pickle.dump(dict(E=E, T=T), open(f"{OUT}/cache/{seq}_wide.pkl", "wb"))
    return seq, f"{len(T)} travellers, {sum(len(x['frames']) for x in T)/len(st.t):.1f} per sweep; beams used {[len(u) for u in st.use]}; replaced {[round(100*x,2) for x in g]}% of cells", round(time.time() - t0)


def scene(seq, every=False):
    """Site, empty scene, half of its travellers (paths for inserts), and the driving area of the others (or of all)."""
    d, o = (pickle.load(open(f"{OUT}/cache/{q}_wide{n}.pkl", "rb")) for q, n in ((seq, 2), (SEQS[seq == "s03"], "")))
    return site(seq), d["E"], d["T"][1::2], G.lanes(o["T"] + (d["T"] if every else d["T"][::2]))


def stopped(seq):
    """Second pass: take out road users that T3's own unbroken track shows driving 8 m or more."""
    d = pickle.load(open(f"{OUT}/cache/{seq}_wide.pkl", "rb")); st = site(seq); R = [np.array(r) for r in st.ranges(f"{OUT}/cache")]
    rows, pts = G.groups(st, R, {**G.SET, "lane": 99, "eps": 1.2}, G.lanes(d["T"])); X = {}
    for f, (r, p) in enumerate(zip(rows, pts)):
        for x, (q, _) in zip(r, p):
            if x[13] >= 8 and x[10] >= 8: X.setdefault(int(x[6]), []).append((f, q[:, :2]))
    X = [dict(frames=[f for f, _ in v], pts=[q for _, q in v]) for v in X.values()]; E, g = C.empty(st, d["E"], X, [np.zeros((0, 9))] * len(st.t))
    pickle.dump(dict(E=E, T=d["T"]), open(f"{OUT}/cache/{seq}_wide2.pkl", "wb")); return f"{seq}: {len(X)} tracks that drove, {[round(100 * x, 2) for x in g]}% of cells replaced"


def learn(seq, st, R, s):
    """Background of both LiDARs; with ref also the other recording, as recorded."""
    own = [G.background(r, st.t, s) for r in R]
    if not s["ref"]: return own
    o = site(SEQS[seq == "s03"]); other = [G.background(np.array(r), o.t, s) for r in o.ranges(f"{OUT}/cache")]
    return [G.compare(a, b, u, v, s) for a, b, u, v in zip(own, other, st.use, o.use)]


def false_rows(job):
    """Group rows of the empty scene, for each settings dict."""
    seq, grid = job; st, E, _, road = scene(seq, True); bg = {}
    return [C.seeds(st, E)[0] if s.get("voxel") else G.groups(st, E, s, road, bg.setdefault((s["share"], s["ref"], s["slack"]), learn(seq, st, E, s)))[0] for s in ({**G.SET, **g} for g in grid)]


def found(job):
    """Inserted cars, one row per sweep with 5+ visible returns: recording, seed, car, waits, whole, sweep, returns, share in the picture,
    then the row (as in groups) of the group that holds it, or zeros. One table per settings dict."""
    seq, grid, seed, odd, whole = job; st, E, T, road = scene(seq); cars = C.Cars.load(f"{OUT}/dair_cars.npz", odd); bg, tables = {}, []
    R, mark, info = C.insert(st, E, T, cars, 1000 * (seq == "s04") + seed, np.load(f"{OUT}/cache/{seq}_lag.npy"), whole=whole)
    for s in ({**G.SET, **g} for g in grid):
        key = (s["share"], s["ref"], s["slack"])
        if key not in bg: bg[key] = learn(seq, st, R, s)
        rows, pts = C.seeds(st, R) if s.get("voxel") else G.groups(st, R, s, road, bg[key]); out = []
        for c, x in enumerate(info):
            for f, xy, vis in zip(x["frames"], x["xy"], x["vis"]):
                n = sum(int((m[f] == c + 1).sum()) for m in mark)
                if n < 5 or vis == 0: continue
                best = np.zeros(14); size = 0
                for r, (_, src) in zip(rows[f], pts[f]):
                    k = sum(int((mark[a][f, src[src[:, 0] == a, 1]] == c + 1).sum()) for a in range(2))
                    if k >= 3 and k > len(src) / 2 and (r[7], k) > (best[7], size): best, size = r, k
                out.append([seq == "s04", seed, c, x["wait"], whole, f, n, vis, *best])
        tables.append(np.array(out, float))
    return tables


def share(A, k):
    """Share of sweeps found, and the same averaged over cars."""
    if len(A) == 0: return np.nan, np.nan
    c = np.unique(A[:, 1] * 100 + A[:, 2], return_inverse=True)[1]
    return k.mean(), (np.bincount(c, k) / np.bincount(c)).mean()


if __name__ == "__main__":
    with ProcessPoolExecutor(int(os.environ.get("WORKERS", 8))) as ex:
        if MODE == "prep":
            for r in ex.map(prep, SEQS): print(*r, sep="\n  ")
        if MODE == "prep2": print(*ex.map(stopped, SEQS), sep="\n")
        if MODE in ("tune", "final"):
            grid, tag = (json.loads(sys.argv[4]), sys.argv[5]) if MODE == "tune" else ([FROZEN, dict(voxel=1)], "gate"); seeds, odd = ((1, 2, 3), 0) if MODE == "tune" else ((11, 12, 13), 1)
            J = [(s, grid, d, odd, w) for s in SEQS for w in (False, True) for d in (seeds if not w else seeds[:1])]
            F = ex.map(false_rows, [(s, grid) for s in SEQS]); A = list(ex.map(found, J)); F = list(F)
            pickle.dump(dict(grid=grid, false=F, found=[np.concatenate([a[i] for a in A]) for i in range(len(grid))]), open(f"{OUT}/{MODE}_{tag}.pkl", "wb"))
        if MODE == "final":                             # one reading, frozen settings, then the old voxel seeds on the same cars
            d = pickle.load(open(f"{OUT}/final_gate.pkl", "rb")); rng = np.random.default_rng(0)
            for i, g in enumerate(d["grid"]):
                print("T3, frozen" if not g.get("voxel") else "old voxel seeds")
                for q, name in enumerate(SEQS):
                    s = {**G.SET, **g, **({} if g.get("voxel") else LIMITS[name])}; A = d["found"][i]; A = A[A[:, 0] == q]; ok = (A[:, 10] > 0) & G.keep(A[:, 8:], s); st = site(name); n = []
                    for r in d["false"][q][i]:
                        r = r[G.keep(r, s)]; z = -st.height(np.c_[r[:, :2], np.zeros(len(r))]); n.append((len(r), sum(st.touches((*x[:2], h, 1.87, 4.26, 1.55, 0)) > 0 for x, h in zip(r, z) if h == h)))
                    n = np.array(n); m = A[:, 4] == 0; c = np.unique(A[m, 1] * 100 + A[m, 2], return_inverse=True)[1]; hit, size = np.bincount(c, ok[m]), np.bincount(c)
                    J = rng.integers(0, len(size), (10000, len(size))); lo, hi = np.percentile(hit[J].sum(1) / size[J].sum(1), [2.5, 97.5]); f = lambda k: "%.3f/%.3f (%d)" % (*share(A[k], ok[k]), k.sum())
                    print(f"  {name}: found {hit.sum() / size.sum():.3f} of {m.sum()} car sweeps [{lo:.2f}, {hi:.2f} over {len(size)} cars], {(hit / size).mean():.3f} per car | false groups {n[:, 0].mean():.3f} a sweep in the whole area (halves {n[:len(n)//2, 0].mean():.3f}, {n[len(n)//2:, 0].mean():.3f}), {n[:, 1].mean():.3f} touching the picture")
                    for k, t in ((A[:, 3] == 0, "driving"), (A[:, 3] == 1, "waiting"), (A[:, 7] >= .7, "70% or more in the picture"), (A[:, 7] < .7, "less than 70% in the picture"), (A[:, 6] < 10, "5-9 returns"), ((A[:, 6] >= 10) & (A[:, 6] < 20), "10-19 returns"), (A[:, 6] >= 20, "20 or more returns")): print(f"      {t}: {f(m & k)}")
                    print(f"      waits the whole recording: {f(~m)}")
        if MODE in ("tune", "show"):          # show: extra track limits as argument 4
            lim = json.loads(sys.argv[4]) if MODE == "show" else {}; d = pickle.load(open(f"{OUT}/{sys.argv[6] if MODE == 'show' else MODE}_{sys.argv[5]}.pkl", "rb"))
            for i, g in enumerate(d["grid"]):
                s = {**G.SET, **g, **lim}; A = d["found"][i]; ok = (A[:, 10] > 0) & G.keep(A[:, 8:], s); print(i, g, lim)
                for q, name in enumerate(SEQS):
                    n = np.array([G.keep(r, s).sum() for r in d["false"][q][i]]); m = (A[:, 0] == q) & (A[:, 4] == 0); w = A[:, 3] == 1; f = lambda k: "%.2f/%.2f" % share(A[k], ok[k])
                    print(f"   {name}: false {n.mean():.3f} ({n[:len(n)//2].mean():.2f}, {n[len(n)//2:].mean():.2f}) | found {f(m)} (sweeps/cars) moving {f(m & ~w)} waiting {f(m & w)} in {f(m & (A[:, 7] >= .7))} edge {f(m & (A[:, 7] < .7))} whole {f((A[:, 0] == q) & (A[:, 4] == 1))}"
                          f" | by returns 5-9 {f(m & (A[:, 6] < 10))} 10-19 {f(m & (A[:, 6] >= 10) & (A[:, 6] < 20))} 20+ {f(m & (A[:, 6] >= 20))} n {m.sum()}")

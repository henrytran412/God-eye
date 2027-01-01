"""How much single cars matter in a comparison: BEV and centre distance without any one car, and the views found when every car counts the same.

  python per_vehicle.py NEW REF        environment as for score_fixed.py; compare_fixed.py does the same for strict 3D
"""
import sys
from concurrent.futures import ProcessPoolExecutor
from score_fixed import *
from same_car import joined
V, R = sys.argv[1:3]; A = ev.SUB["all"]; P, E = {}, {}
CAR = joined(ev.F)                              # a car whose label ID changes is one car
for r in ev.F:
    for o in r["objs"]: o[0] = CAR[r["seq"], o[0]][1]
for g in FIX: g["id"] = [CAR.get(i, i) for i in g["id"]]
CUT, BUDGET = "above the 0.45 cut", "at one false alarm per frame"
def init():
    ev.GT, ev.CARS = FIX, ("car",)
    for n in (V, R): P[n] = ev.frames(n); E[n] = ev.kitti_prep(P[n])
def centre(n, drop=None):                       # score_fixed.tables' centre distance, with one car and its boxes left out
    cd = ev.cd_prep(P[n], drop); dist = np.array([min((math.hypot(a-x, b-y) for a, b in FIX[f]["xy"]), default=9e9) for f, (x, y) in zip(cd["f"], cd["xy"])])
    return {"cd": cd, "cdx": [~(~h & (dist < t)) for h, t in zip(cd["hit"], (.5, 1, 2, 4))]}
def bev(i): return i, ev.kitti_ap(ev.kitti_table(E[V], "bev", {i}), A)-ev.kitti_ap(ev.kitti_table(E[R], "bev", {i}), A)
def cd(i): return i, cd_ap(centre(V, i), A)-cd_ap(centre(R, i), A)
def views(n, how):                              # share of each car's labelled views with a box within 2 m, one to one
    M = centre(n); c = M["cd"]; h, keep = c["hit"][2], M["cdx"][2]
    k = c["s"] > .45 if how == CUT else np.cumsum(~h & keep) <= len(A)      # boxes are in score order; the budget is recall()'s
    S = {(ev.F[i]["seq"], x[0]): [0, 0] for i, G in enumerate(c["G"]) for x in G}
    for i, G in enumerate(c["G"]):
        for x in G: S[ev.F[i]["seq"], x[0]][1] += 1
    for j in np.where(h & k)[0]: f = c["f"][j]; S[ev.F[f]["seq"], c["G"][f][c["who"][2, j]][0]][0] += 1
    return {i: a/b for i, (a, b) in S.items()}
if __name__ == "__main__":
    init(); scored = sorted({i for g in FIX for i, q in zip(g["id"], g["ign"]) if q == 0}); every = sorted({(r["seq"], o[0]) for r in ev.F for o in r["objs"] if o[1] in ("Car", "Van")})
    for n in (V, R): assert abs(cd_ap(centre(n), A)-cd_ap(tables(P[n]), A)) < 1e-9
    ev.GT, ev.CARS = FIX, ("car",)
    with ProcessPoolExecutor(8, initializer=init) as ex: L = {"BEV": list(ex.map(bev, scored, chunksize=2)), "centre distance": list(ex.map(cd, every, chunksize=2))}
    print(f"{V} against {R}")
    for n, x in L.items(): x.sort(key=lambda y: y[1]); print(f"  {n:16s}change without any one of {len(x)} vehicles: smallest {x[0][1]:+.2f} (without {x[0][0][0]}:{x[0][0][1][:4]}), largest {x[-1][1]:+.2f}")
    rng = np.random.default_rng(0)
    for how in (BUDGET, CUT):
        a, b = views(V, how), views(R, how); d = np.array([a[i]-b[i] for i in every]); s = [d[rng.integers(0, len(d), len(d))].mean() for _ in range(10000)]
        print(f"  views found, every car equal, {how}: {100*np.mean(list(b.values())):.1f}% -> {100*np.mean(list(a.values())):.1f}%, change {100*d.mean():+.1f} [{100*np.percentile(s, 2.5):+.1f}, {100*np.percentile(s, 97.5):+.1f}] over {len(d)} cars; {np.sum(d > .02)} gain, {np.sum(d < -.02)} lose over 2 points; never found {sum(v == 0 for v in b.values())} -> {sum(v == 0 for v in a.values())}")

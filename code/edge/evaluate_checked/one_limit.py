"""What compare_fixed.py leaves out: night cars found at ONE confidence limit for day and night (one false alarm per frame over all frames), with
paired time blocks, and every gain without each real car (split label IDs joined by same_car.py). Uses the checked scorer unchanged.
  python one_limit.py NEW REF        in the checker's folder, with NORTH_ONLY set"""
import sys; sys.path.insert(0, ".")
from score_fixed import *; from same_car import joined; import boot3 as B, collections; from concurrent.futures import ProcessPoolExecutor
NEW, REF = sys.argv[1:3]; CAR = joined(ev.F); NIGHT, ALL = ev.SUB["s04"], ev.SUB["all"]; T, E = {}, {}
def found(M, w, sub=NIGHT, own=False):              # share of labelled cars of `sub` found; own: the limit is set on `sub` alone
    cd, k = M["cd"], M["cdx"][2]; f, h = cd["f"][k], cd["hit"][2][k]; W = w*sub if own else w; n = np.searchsorted(np.cumsum(W[f]*~h), W.sum(), side="right"); return 100*((w*sub)[f]*h)[:n].sum()/max((w*sub*cd["ng"]).sum(), 1e-9)
def without(M, same):                               # as ev.cd_prep(drop): the car's labels and the boxes matched to it within 4 m leave
    cd = M["cd"]; hit = [(ev.F[f]["seq"], cd["G"][f][w][0]) in same if w >= 0 else False for f, w in zip(cd["f"], cd["who"][3])]; k = ~np.array(hit); c = {**cd, "s": cd["s"][k], "f": cd["f"][k], "hit": cd["hit"][:, k], "ng": np.array([sum((r["seq"], g[0]) not in same for g in G) for r, G in zip(ev.F, cd["G"])])}; return dict(cd=c, cdx=[x[k] for x in M["cdx"]])
def init():
    for n in (NEW, REF): P = ev.frames(n); T[n] = tables(P); E[n] = ev.kitti_prep(P)
FNS = {"strict 3D": None, "BEV": None, "centre distance": lambda M: cd_ap(M, ALL), "night cars found, one limit": lambda M: found(M, ALL), "night cars found, night's own limit": lambda M: found(M, ALL, own=True)}
def leave(same):
    ev.GT, ev.CARS = FIX, ("car",); out = []
    for n in (NEW, REF): M = without(T[n], same) if same else T[n]; out.append([ev.kitti_ap(ev.kitti_table(E[n], k, same or None), ALL) for k in ("d3", "bev")]+[f(M) for f in list(FNS.values())[2:]])
    return np.subtract(*out)
def draws(a): s, seed = a; return s, [(found(T[NEW], w)-found(T[REF], w), found(T[NEW], w, own=True)-found(T[REF], w, own=True)) for w in B.wC(s, seed)]
if __name__ == "__main__":
    B.D = 1000; ids = sorted(set(CAR[r["seq"], o[0]] for r in ev.F for o in r["objs"] if o[1] in ("Car", "Van"))); J = [set()]+[{k for k, v in CAR.items() if v == i} for i in ids]
    with ProcessPoolExecutor(4, initializer=init) as ex:
        b = [ex.submit(draws, (s, d)) for s in (2, 5, 10) for d in (11, 22, 33)]; R = np.array(list(ex.map(leave, J, chunksize=2))); G = collections.defaultdict(list)
        for x in b: s, g = x.result(); G[s] += g
    init(); print(f"{NEW} minus {REF}, {len(ids)} real cars ({sum(i[0] == 's04' for i in ids)} at night)")
    for k, n in enumerate(FNS):
        o = np.argsort(R[1:, k]); print(f"  {n}: {R[0, k]:+.2f}; without any one car {R[1+o[0], k]:+.2f} (without {ids[o[0]][0]}:{ids[o[0]][1][:4]}) to {R[1+o[-1], k]:+.2f}", end="")
        if k > 2: print("".join(f"; {s} s [{np.percentile(np.array(G[s])[:, k-3], 2.5):+.2f}, {np.percentile(np.array(G[s])[:, k-3], 97.5):+.2f}]" for s in (2, 5, 10)), end="")
        print()
    tot = collections.Counter(CAR["s04", g[0]][1] for f in np.flatnonzero(NIGHT) for g in T[NEW]["cd"]["G"][f]); big = tot.most_common(1)[0][0]
    for n in (REF, NEW):
        for own in (False, True):
            M = T[n]; cd, k = M["cd"], M["cdx"][2]; f, h, w = cd["f"][k], cd["hit"][2][k], cd["who"][2][k]; W = NIGHT if own else ALL; c = np.searchsorted(np.cumsum(W[f]*~h), W.sum(), side="right"); x = collections.Counter(CAR["s04", cd["G"][f[i]][w[i]][0]][1] for i in range(c) if h[i] and NIGHT[f[i]])
            print(f"  {n:12s} {'own limit' if own else 'one limit'} {cd['s'][k][min(c, k.sum()-1)]:.2f}: night cars found {sum(x.values())/sum(tot.values()):.1%}; without the biggest car {(sum(x.values())-x[big])/(sum(tot.values())-tot[big]):.1%}; every car equal {np.mean([x[c_]/m for c_, m in tot.items()]):.1%}; found in 10 sweeps or more {sum(x[c_] >= 10 for c_ in tot)} of {len(tot)} | "+" ".join(f"{c_[:4]}:{x[c_]}/{m}" for c_, m in tot.most_common()))

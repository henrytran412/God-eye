"""Is NEW better than REF under the fixed scoring? Paired time blocks (method C) and leaving out each vehicle."""
import sys, time; from score_fixed import *; from same_car import joined; import boot3 as B; from concurrent.futures import ProcessPoolExecutor
V, R, D = sys.argv[1], sys.argv[2], int(sys.argv[3]) if len(sys.argv) > 3 else 10000; T = {}
def init():
    B.D = D
    for n in (V, R): T[n] = tables(ev.frames(n))
def val(M, w): return [ev.kitti_ap(M["d3"], w), ev.kitti_ap(M["bev"], w)]
def boot(a):
    s, seed, lo, hi = a; W = B.wC(s, seed)[lo:hi]; g = [np.subtract(val(T[V], w), val(T[R], w)) for w in W]; k = max(1, len(W)//10)      # centre distance is slower: every tenth draw
    return s, np.array(g), np.array([cd_ap(T[V], w)-cd_ap(T[R], w) for w in W[::10]])
def leave(a):                                   # every label ID of that car is left out together
    i, same = a
    r = []; ev.GT, ev.CARS = FIX, ("car",)
    for n in (V, R): E = P[n]; r.append(ev.kitti_ap(ev.kitti_table(E, "d3", same), ev.SUB["all"]))
    return i, r
P = {}
def init2():
    ev.GT, ev.CARS = FIX, ("car",)
    for n in (V, R): P[n] = ev.kitti_prep(ev.frames(n))
if __name__ == "__main__":
    t0 = time.time(); init(); A = ev.SUB["all"]
    for n in (R, V): print(f"{n:20s}", " ".join(f"{k} "+"/".join(f"{x:.2f}" for x in row(T[n], ev.SUB[k])) for k in ("all", "s03", "s04")))
    st = max(1, D//4); J = [(s, d, lo, lo+st) for s in (2, 5, 10) for d in (11, 22, 33) for lo in range(0, D, st)]; res = {}
    with ProcessPoolExecutor(12, initializer=init) as ex:
        for s, g, c in ex.map(boot, J): res.setdefault(s, []).append((g, c))
    for k, n in enumerate(("strict 3D", "BEV", "centre distance")):
        for s in (2, 5, 10):
            a = np.concatenate([x[0][:, k] if k < 2 else x[1] for x in res[s]]); lo, hi = np.percentile(a, [2.5, 97.5]); print(f"  {n:16s}{s:3d} s blocks: change {[*np.subtract(val(T[V], A), val(T[R], A)), cd_ap(T[V], A)-cd_ap(T[R], A)][k]:+6.2f}  [{lo:+.2f}, {hi:+.2f}] {'above zero' if lo > 0 else 'below zero' if hi < 0 else 'not shown'}")
    car = joined(ev.F); ids = sorted({car[i] for g in FIX for i, q in zip(g["id"], g["ign"]) if q == 0}); ids = [(i, {k for k, v in car.items() if v == i}) for i in ids]
    with ProcessPoolExecutor(12, initializer=init2) as ex: L = list(ex.map(leave, ids, chunksize=4))
    L.sort(key=lambda x: x[1][0]-x[1][1]); print(f"  strict 3D change without any one of {len(ids)} vehicles: smallest {L[0][1][0]-L[0][1][1]:+.2f} (without {L[0][0][0]}:{L[0][0][1][:4]}), largest {L[-1][1][0]-L[-1][1][1]:+.2f}; lowest score of {V}: {min(x[1][0] for x in L):.2f}; {time.time()-t0:.0f} s")

"""compare_fixed.py with one option: labels standing on the road. For the second, descriptive table only; it decides nothing.

  NORTH_ONLY=north_only.json ROAD_FLOATS=road_floats.json python compare_road.py NEW REF [draws]     (without ROAD_FLOATS: as compare_fixed.py)
  ... python compare_road.py --table NAME...        one row per version, shipped labels and labels on the road

road_floats.json comes from code/edge/road_labels.py. Each label moves down by its float; without a road plane it stays as shipped.
Run it with the checker folder on PYTHONPATH (ev.py, score_fixed.py, boot3.py)."""
import json, math, os, sys
import numpy as np
TABLE = sys.argv[2:] if sys.argv[1:2] == ["--table"] else []
if TABLE: sys.argv = [sys.argv[0], *TABLE[:1]*2]            # boot3 reads the command line too
import score_fixed as SF
SHIPPED = SF.FIX
def on_road(path):
    R, out, n = json.load(open(path)), [], 0
    for r, g in zip(SF.ev.F, SHIPPED):
        f, g = R[str(r["frame"])], dict(g); g["box"] = list(g["box"])
        for j, o in enumerate(r["objs"]):
            if f.get(o[0]) is not None: g["box"][j] = SF.cambox(r, o[2], o[3], o[4]-f[o[0]], *o[5:9]); n += g["ign"][j] == 0
        out.append(g)
    return out, n
if os.environ.get("ROAD_FLOATS"): SF.FIX = on_road(os.environ["ROAD_FLOATS"])[0]
import sys, time; from score_fixed import *; import boot3 as B; from concurrent.futures import ProcessPoolExecutor
V, R, D = sys.argv[1], sys.argv[2], int(sys.argv[3]) if len(sys.argv) > 3 else 10000; T = {}
def init():
    B.D = D
    for n in (V, R): T[n] = tables(ev.frames(n))
def val(M, w): return [ev.kitti_ap(M["d3"], w), ev.kitti_ap(M["bev"], w)]
def boot(a):
    s, seed, lo, hi = a; W = B.wC(s, seed)[lo:hi]; g = [np.subtract(val(T[V], w), val(T[R], w)) for w in W]; k = max(1, len(W)//10)      # centre distance is slower: every tenth draw
    return s, np.array(g), np.array([cd_ap(T[V], w)-cd_ap(T[R], w) for w in W[::10]])
def leave(i):
    r = []; ev.GT, ev.CARS = FIX, ("car",)
    for n in (V, R): E = P[n]; r.append(ev.kitti_ap(ev.kitti_table(E, "d3", {i}), ev.SUB["all"]))
    return i, r
P = {}
def init2():
    ev.GT, ev.CARS = FIX, ("car",)
    for n in (V, R): P[n] = ev.kitti_prep(ev.frames(n))
def table(a):
    n, road = a; SF.FIX = on_road(os.environ["ROAD_FLOATS"])[0] if road else SHIPPED; M = tables(ev.frames(n)); return a, [row(M, ev.SUB[k])[:2] for k in ("all", "s03", "s04")]
if __name__ == "__main__" and TABLE:
    print(f"scored labels moved onto the road: {on_road(os.environ['ROAD_FLOATS'])[1]} of {sum(i == 0 for g in SHIPPED for i in g['ign'])}")
    with ProcessPoolExecutor(8) as ex: X = dict(ex.map(table, [(n, q) for n in TABLE for q in (0, 1)]))
    for n in TABLE: print(f"{n:16s} strict 3D shipped {X[n,0][0][0]:5.2f} (day {X[n,0][1][0]:5.2f}, night {X[n,0][2][0]:5.2f}) | on the road {X[n,1][0][0]:5.2f} (day {X[n,1][1][0]:5.2f}, night {X[n,1][2][0]:5.2f}) | BEV {X[n,0][0][1]:5.2f} -> {X[n,1][0][1]:5.2f}")
    sys.exit()
if __name__ == "__main__":
    t0 = time.time(); init(); A = ev.SUB["all"]
    for n in (R, V): print(f"{n:20s}", " ".join(f"{k} "+"/".join(f"{x:.2f}" for x in row(T[n], ev.SUB[k])) for k in ("all", "s03", "s04")))
    st = max(1, D//4); J = [(s, d, lo, lo+st) for s in (2, 5, 10) for d in (11, 22, 33) for lo in range(0, D, st)]; res = {}
    with ProcessPoolExecutor(12, initializer=init) as ex:
        for s, g, c in ex.map(boot, J): res.setdefault(s, []).append((g, c))
    for k, n in enumerate(("strict 3D", "BEV", "centre distance")):
        for s in (2, 5, 10):
            a = np.concatenate([x[0][:, k] if k < 2 else x[1] for x in res[s]]); lo, hi = np.percentile(a, [2.5, 97.5]); print(f"  {n:16s}{s:3d} s blocks: change {[*np.subtract(val(T[V], A), val(T[R], A)), cd_ap(T[V], A)-cd_ap(T[R], A)][k]:+6.2f}  [{lo:+.2f}, {hi:+.2f}] {'above zero' if lo > 0 else 'below zero' if hi < 0 else 'not shown'}")
    ids = sorted({i for g in FIX for i, q in zip(g["id"], g["ign"]) if q == 0})
    with ProcessPoolExecutor(12, initializer=init2) as ex: L = list(ex.map(leave, ids, chunksize=4))
    L.sort(key=lambda x: x[1][0]-x[1][1]); print(f"  strict 3D change without any one of {len(ids)} vehicles: smallest {L[0][1][0]-L[0][1][1]:+.2f} (without {L[0][0][0]}:{L[0][0][1][:4]}), largest {L[-1][1][0]-L[-1][1][1]:+.2f}; lowest score of {V}: {min(x[1][0] for x in L):.2f}; {time.time()-t0:.0f} s")

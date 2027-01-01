"""Fixed scoring (31 Dec): cars only, and cars labelled only for the north LiDAR count neither for nor against.
Built on ev.py. old=True switches both fixes off and must return the December numbers."""
import json, math, os, sys
import numpy as np
import ev
NORTH = json.load(open(os.environ["NORTH_ONLY"]))
def cambox(r, x, y, z, l, w, h, yaw):          # z = box centre
    c = np.array(r["R"])@np.array([x, y, z-h/2])+np.array(r["tr"]); return [*c, l, h, w, .5*math.pi-yaw]
e = []                                          # the formula must reproduce the evaluator's own label boxes
for r, g in zip(ev.F, ev.GT):
    for o, b in zip(r["objs"], g["box"]):
        q = cambox(r, *o[2:9]); e.append(max(abs(a-c) for a, c in zip(q[:6], b[:6])) + abs(math.sin(q[6]-b[6])))
assert np.quantile(e, .99) < .03, np.quantile(e, [.5, .99, 1])
OLD, OLDCARS = ev.GT, ev.CARS
FIX = []
for r, g in zip(ev.F, OLD):
    ex = [o for o in NORTH.get(str(r["frame"]), []) if o[1] in ("CAR", "VAN", "EMERGENCY_VEHICLE")]
    FIX.append(dict(ign=[-1 if t in ("Truck", "Bus") else i for i, t in zip(g["ign"], g["ty"])]+[1]*len(ex), id=g["id"]+[("north", o[0]) for o in ex],
        ty=g["ty"]+["north"]*len(ex), box=g["box"]+[cambox(r, *o[2:9]) for o in ex], gbox=g["gbox"], xy=[(o[2], o[3]) for o in ex]))
def tables(P, cut=.45, old=False):
    ev.GT, ev.CARS = (OLD, OLDCARS) if old else (FIX, ("car",)); E = ev.kitti_prep(P, cut); M = {k: ev.kitti_table(E, k) for k in ("d3", "bev")}
    cd = ev.cd_prep(P)
    if not old:                                 # an unmatched box within the threshold of a north-only car is dropped
        dist = np.array([min((math.hypot(a-x, b-y) for a, b in FIX[f]["xy"]), default=9e9) for f, (x, y) in zip(cd["f"], cd["xy"])]); M["cdx"] = [~(~h & (dist < t)) for h, t in zip(cd["hit"], (.5, 1, 2, 4))]
    M["cd"] = cd; return M
def cd_ap(M, w):
    if "cdx" not in M: return ev.cd_ap(M["cd"], w)
    out = []
    for h, k in zip(M["cd"]["hit"], M["cdx"]):
        m = dict(M["cd"]); m.update(s=m["s"][k], f=m["f"][k], hit=h[None, k]); out.append(ev.cd_ap(m, w))
    return float(np.mean(out))
def recall(M, w):                               # one-to-one within 2 m at one false alarm per frame
    k = M["cdx"][2] if "cdx" in M else slice(None); h, ww = M["cd"]["hit"][2][k], w[M["cd"]["f"][k]]; fp = np.cumsum(ww*~h); n = np.searchsorted(fp, w.sum(), side="right"); return 100*(ww*h)[:n].sum()/(w*M["cd"]["ng"]).sum()
def row(M, w): return [ev.kitti_ap(M["d3"], w), ev.kitti_ap(M["bev"], w), cd_ap(M, w), recall(M, w)]
def show(n):
    P = ev.frames(n); a = row(tables(P, old=True), ev.SUB["all"]); M = tables(P); Z = tables(P, 0.); f = lambda v: " ".join(f"{x:6.2f}" for x in v)
    return f"{n:20s} old {f(a)} | fixed {f(row(M, ev.SUB['all']))} | fixed, no cut {f(row(Z, ev.SUB['all'])[:2])} | " + " | ".join(f"{dict(s03='day', s04='night').get(q, q)} {f(row(M, w))}" for q, w in ev.SUB.items() if q != "all")
if __name__ == "__main__":
    from concurrent.futures import ProcessPoolExecutor
    print("columns: strict 3D, BEV, centre distance, recall at 1 false alarm per frame")
    with ProcessPoolExecutor(5) as ex:
        for s in ex.map(show, sys.argv[1:]): print(s, flush=True)

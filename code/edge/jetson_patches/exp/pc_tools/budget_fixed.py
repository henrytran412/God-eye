"""Error budget under the fixed scoring (cars only, north-only cars ignored). DIAGNOSIS ONLY.

Reads target labels, so nothing here may set a constant of the method. Boxes above the 0.45 score
cut are paired one-to-one with the nearest car label within 2 m, best score first. One thing at a
time is then replaced by its label value and AP is scored again.

  cd <checker>; NORTH_ONLY=... python .../budget_fixed.py k01_no_seeds out.json
"""
import json, math, os, sys
from concurrent.futures import ProcessPoolExecutor
import numpy as np
NAME, OUT = sys.argv[1], sys.argv[2]
sys.path.insert(0, os.getcwd()); sys.argv = ["boot3", NAME, NAME, "2000"]     # boot3 reads argv on import
from score_fixed import FIX, ev
import boot3
ev.GT, ev.CARS = FIX, ("car",)
CUT, GEO = .45, ("along", "across", "bottom", "size", "heading")
ONE = [*GEO, "order", "missed", "false"]
ROWS = [(), *[(k,) for k in ONE], ("missed_low",), ("missed_top",), ("along", "across"), ("along", "across", "heading"),
        ("bottom", "size"), GEO, (*GEO, "order"), (*GEO, "order", "missed"), (*GEO, "missed"), (*GEO, "false"),
        ("missed", "false"), *[tuple(k for k in ONE if k != d) for d in ONE]]
ROWS = list(dict.fromkeys(ROWS))


def cars(r): return [(j, o) for j, o in enumerate(r["objs"]) if o[1] in ("Car", "Van")]


def pair(P):
    """Per frame: box index -> label index, for car boxes above the cut."""
    out = []
    for r, (B, S, L) in zip(ev.F, P):
        g = cars(r); m = {}
        for i in sorted((i for i in range(len(B)) if L[i] == 0 and S[i] > CUT), key=lambda i: -S[i]):
            d = [(math.hypot(o[2]-B[i][0], o[3]-B[i][1]), j) for j, o in g if j not in m.values()]
            if d and min(d)[0] < 2: m[i] = min(d)[1]
        out.append(m)
    return out


def change(P, M, what):
    mid = float(np.median([S[i] for (B, S, L), m in zip(P, M) for i in m])); out = []
    for r, g, (B, S, L), m in zip(ev.F, FIX, P, M):
        B, S, L = [list(b) for b in B], list(S), list(L)
        for i, j in m.items():
            _, _, x, y, z, l, w, h, yaw = r["objs"][j]; b = B[i]; n = math.hypot(x, y); u, v = (x/n, y/n), (-y/n, x/n)
            e = (x-b[0], y-b[1]); al, ac = e[0]*u[0]+e[1]*u[1], e[0]*v[0]+e[1]*v[1]
            if "along" in what: b[0] += al*u[0]; b[1] += al*u[1]
            if "across" in what: b[0] += ac*v[0]; b[1] += ac*v[1]
            if "bottom" in what: b[2] = z-h/2
            if "size" in what: b[3:6] = w, l, h
            if "heading" in what: b[6] += (yaw-b[6]+math.pi/2) % math.pi-math.pi/2
        gone = set()
        if "false" in what:                      # not paired, and not beside a car that only the north labels hold
            gone = {i for i in range(len(B)) if L[i] == 0 and S[i] > CUT and i not in m
                    and all(math.hypot(B[i][0]-a, B[i][1]-c) >= 2 for a, c in g["xy"])}
        keep = [i for i in range(len(B)) if i not in gone]
        add = next((w for w in what if w.startswith("missed")), None)
        extra = [o for j, o in cars(r) if j not in m.values()] if add else []
        s = {"missed": mid, "missed_low": .4501, "missed_top": 1.}.get(add)
        out.append([[B[i] for i in keep]+[[o[2], o[3], o[4]-o[7]/2, o[6], o[5], o[7], o[8], 0, 0] for o in extra],
                    [S[i] for i in keep]+[s]*len(extra), [L[i] for i in keep]+[0]*len(extra)])
    if "order" in what:                          # the same boxes pass the cut, ranked by their true overlap
        for q, e in zip(out, ev.kitti_prep([(B, [1.]*len(S), L) for B, S, L in out], 0.)):
            k = [i for i, l in enumerate(q[2]) if l == 0]
            for i, iou in zip(k, e["d3"].max(1) if e["d3"].shape[1] else np.zeros(len(k))):
                if q[1][i] > CUT: q[1][i] = .46+.5*float(iou)
    return out


def ap(E, key, drop=None):
    T = ev.kitti_table(E, key, drop); return T, [ev.kitti_ap(T, w) for w in ev.SUB.values()]


def init():
    global P, M, IDS, W
    P = ev.frames(NAME); M = pair(P); IDS = sorted({i for g in FIX for i, q in zip(g["id"], g["ign"]) if q == 0}); W = boot3.wC(10, 11)


def one(what):
    E = ev.kitti_prep(change(P, M, what), CUT); r = dict(what=what)
    for k in ("d3", "bev"):
        T, r[k] = ap(E, k); r[k+"_boot"] = [[ev.kitti_ap(T, w*s) for w in W] for s in ev.SUB.values()]
        r[k+"_without"] = [ap(E, k, {i})[1] for i in IDS]
    return r


if __name__ == "__main__":
    init(); r0 = {}
    with ProcessPoolExecutor(12, initializer=init) as ex:
        R = {r["what"]: r for r in ex.map(one, ROWS)}
    base = R[()]; short = lambda i: f"{i[0]}:{i[1][:4]}"
    n = dict(car_boxes=sum(l == 0 and s > CUT for B, S, L in P for s, l in zip(S, L)), paired=sum(map(len, M)), labels=sum(len(cars(r)) for r in ev.F))
    for s in ("s03", "s04"):
        f = [i for i in range(ev.N) if ev.SEQ[i] == s]; L = sum(len(cars(ev.F[i])) for i in f); m = sum(len(M[i]) for i in f)
        el = sum(FIX[i]["ign"][j] == 0 for i in f for j, _ in cars(ev.F[i])); em = sum(FIX[i]["ign"][j] == 0 for i in f for j in M[i].values())
        fa = [(i, b) for i in f for k, (b, c, l) in enumerate(zip(*P[i])) if l == 0 and c > CUT and k not in M[i] and all(math.hypot(b[0]-x, b[1]-y) >= 2 for x, y in FIX[i]["xy"])]
        tr = sum(any(o[1] not in ("Car", "Van") and math.hypot(o[2]-b[0], o[3]-b[1]) < 4 for o in ev.F[i]["objs"]) for i, b in fa)
        near = sum(any(math.hypot(o[2]-b[0], o[3]-b[1]) < 4 for _, o in cars(ev.F[i])) for i, b in fa)
        weak = sum(any(l == 0 and c <= CUT and math.hypot(o[2]-b[0], o[3]-b[1]) < 2 for b, c, l in zip(*P[i])) for i in f for j, o in cars(ev.F[i]) if j not in M[i].values())
        e = {k: [] for k in GEO}
        for i in f:
            for k, j in M[i].items():
                _, _, x, y, z, l, w, h, yaw = ev.F[i]["objs"][j]; b = P[i][0][k]; d = math.hypot(x, y); q = (b[0]-x, b[1]-y)
                for key, v in zip(GEO, ((q[0]*x+q[1]*y)/d, (-q[0]*y+q[1]*x)/d, b[2]-(z-h/2), b[4]-l, math.degrees((b[6]-yaw+math.pi/2) % math.pi-math.pi/2))): e[key].append(v)
        n[s] = dict(labels=L, paired=m, scored_labels=el, scored_paired=em, missed=L-m, missed_with_a_box_below_cut=weak, false_alarms=len(fa), false_within_4m_of_truck_or_other=tr, false_within_4m_of_a_car=near, frames=len(f),
                    error_box_minus_label={k: dict(median=round(float(np.median(v)), 3), median_abs=round(float(np.median(np.abs(v))), 3), p90_abs=round(float(np.percentile(np.abs(v), 90)), 3)) for k, v in e.items()})
    print(json.dumps(n, indent=1)); print(f"{'fixed by the label':44s}| strict 3D all day night | BEV all day night | gain 3D all (10 s blocks), day, night | without the vehicle that moves the gain most")
    for w in ROWS:
        r = R[w]; g = np.subtract(r["d3"], base["d3"]); b = np.subtract(r["d3_boot"], base["d3_boot"]); lo, hi = np.percentile(b[0], [2.5, 97.5])
        x = np.subtract(r["d3_without"], base["d3_without"]); k = int(np.argmax(np.abs(x[:, 0]-g[0]))); t = "nothing" if not w else "all but "+next(a for a in ONE if a not in w) if len(w) == 7 else "+".join(w)
        q = "; ".join(f"{s} {short(IDS[int(np.argmax(np.abs(x[:, c]-g[c])))])} {x[int(np.argmax(np.abs(x[:, c]-g[c]))), c]:+.1f}" for c, s in enumerate(("all", "day", "night")))
        print(f"{t:44s}| "+" ".join(f"{v:6.2f}" for v in r["d3"])+" | "+" ".join(f"{v:6.2f}" for v in r["bev"])+f" | {g[0]:+6.2f} [{lo:+.1f}, {hi:+.1f}] {g[1]:+6.2f} {g[2]:+6.2f} | {q}")
    for key in ("d3", "bev"):
        for c, s in enumerate(("all", "day", "night")):
            B = np.array([np.subtract(R[(k,)][key+"_boot"][c], base[key+"_boot"][c]) for k in ONE]); win = np.bincount(B.argmax(0), minlength=len(ONE))/B.shape[1]
            print(key, s, "largest single gain, share of 10 s block draws:", ", ".join(f"{k} {100*v:.0f}%" for k, v in sorted(zip(ONE, win), key=lambda a: -a[1]) if v > .005))
    i = int(np.argmax([abs(v[0]-base["d3"][0]) for v in base["d3_without"]])); print("base score without", short(IDS[i]), base["d3_without"][i])
    for r in R.values(): r.pop("d3_boot"); r.pop("bev_boot")
    json.dump(dict(counts=n, ids=IDS, rows=list(R.values())), open(OUT, "w"))
    assert abs(base["d3"][0]-27.45) < .01 or NAME != "k01_no_seeds"
    full = R[(*GEO, "order", "missed")]["d3"][0]; assert full > 95 or NAME != "k01_no_seeds", full

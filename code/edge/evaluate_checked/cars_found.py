"""Which cars does NEW find that REF does not? Share of labelled cars found within 2 m, one to one, with one false alarm per frame allowed.
Given twice: with the confidence limit each recording would choose for itself, as recall() does, and with one limit for day and night, as a real system has.
Then the 95% interval, every car counted equally, each car that changes, and the change without the cars that gain most.

  python cars_found.py NEW REF          CHECKED_DATA and NORTH_ONLY as for compare_fixed.py
"""
import sys
from score_fixed import *
import boot3 as B


def same_car():
    """{label id: first id of that car}. Some labels change their id from one sweep to the next: same size to 1 cm, same place, under 0.35 s apart."""
    T, out = {}, {}
    for r in ev.F:
        for o in r["objs"]:
            if o[1] in ("Car", "Van"): T.setdefault((r["seq"], o[0]), []).append((r["t"], *o[2:4], *o[5:8]))
    for (s, a), v in sorted(T.items(), key=lambda q: q[1][0][0]):
        for (q, b), w in T.items():
            if s == q and a != b and 0 < w[0][0]-v[-1][0] < .35 and math.hypot(w[0][1]-v[-1][1], w[0][2]-v[-1][2]) < 1.5 and max(abs(x-y) for x, y in zip(w[0][3:], v[-1][3:])) < .01: out[b] = out.get(a, a)
    return out


def table(P):                                   # recall() needs only the centre-distance part of tables()
    ev.GT, ev.CARS = FIX, ("car",); cd = ev.cd_prep(P)
    d = np.array([min((math.hypot(a-x, b-y) for a, b in FIX[f]["xy"]), default=9e9) for f, (x, y) in zip(cd["f"], cd["xy"])])
    return dict(cd=cd, cdx=[~(~h & (d < t)) for h, t in zip(cd["hit"], (.5, 1, 2, 4))])


def by_car(M, w, over=None):
    """({car: (sweeps found, sweeps labelled)}, lowest score used) in the frames w, with the limit chosen over the frames `over` (default w)."""
    cd = M["cd"]; o = w if over is None else over; k = np.flatnonzero(M["cdx"][2]); k = k[o[cd["f"][k]] > 0]
    k = k[:np.searchsorted(np.cumsum(~cd["hit"][2][k]), o.sum(), side="right")]; low = cd["s"][k[-1]]; tot, got = {}, {}; k = k[w[cd["f"][k]] > 0]
    for f in np.flatnonzero(w):
        for g in cd["G"][f]: c = ONE.get(g[0], g[0]); tot[c] = tot.get(c, 0)+1
    for i in k[cd["hit"][2][k]]: c = cd["G"][cd["f"][i]][cd["who"][2, i]][0]; c = ONE.get(c, c); got[c] = got.get(c, 0)+1
    assert over is not None or abs(100*sum(got.values())/sum(tot.values())-recall(M, w)) < 1e-6
    return {c: (got.get(c, 0), n) for c, n in tot.items()}, low


share = lambda c, no=(): 100*sum(x for g, (x, n) in c.items() if g not in no)/sum(n for g, (x, n) in c.items() if g not in no)
equal = lambda c: 100*np.mean([x/n for x, n in c.values()])
if __name__ == "__main__":
    new, ref = sys.argv[1:3]; N_, R_ = table(ev.frames(new)), table(ev.frames(ref)); B.D = 1000; ONE = same_car(); fresh = 0
    print("one car, two label ids:", ", ".join(f"{a[:4]} = {b[:4]}" for b, a in ONE.items()))
    for name, tag in (("s04", "night"), ("s03", "day")):
        m = ev.SUB[name]; (a, la), (b, lb) = by_car(N_, m), by_car(R_, m); d = sorted(a, key=lambda g: b[g][0]-a[g][0])
        print(f"{tag}, {len(a)} cars, its own limit ({lb:.2f} REF, {la:.2f} NEW): cars found {share(b):.2f} -> {share(a):.2f}", end="")
        for s in (2, 5, 10):
            lo, hi = np.percentile([recall(N_, w*m)-recall(R_, w*m) for q in (11, 22, 33) for w in B.wC(s, q) if (w*m).sum() > 0], [2.5, 97.5]); print(f"; {s} s [{lo:+.2f}, {hi:+.2f}]", end="")
        print(f"\n  every car counted equally {equal(b):.1f} -> {equal(a):.1f}; never found {sum(x == 0 for x, _ in b.values())} -> {sum(x == 0 for x, _ in a.values())}")
        print("  changed:", "; ".join(f"{g[:4]} {b[g][0]} -> {a[g][0]} of {a[g][1]}" for g in d if a[g][0] != b[g][0]) or "none")
        print("  change without", "; ".join(f"{', '.join(g[:4] for g in d[:k])}: {share(a, d[:k])-share(b, d[:k]):+.1f}" for k in (1, 2, 3)))
        new10 = [g[:4] for g in d if b[g][0] == 0 and a[g][0] >= 10]; fresh += len(new10); print("  never found by REF, now in 10 or more sweeps:", ", ".join(new10) or "none")
        (a, la), (b, lb) = by_car(N_, m, ev.SUB["all"]), by_car(R_, m, ev.SUB["all"]); d = sorted(a, key=lambda g: b[g][0]-a[g][0])
        print(f"{tag}, one limit for day and night ({lb:.2f} REF, {la:.2f} NEW): cars found {share(b):.2f} -> {share(a):.2f}; every car counted equally {equal(b):.1f} -> {equal(a):.1f}")
        print("  changed:", "; ".join(f"{g[:4]} {b[g][0]} -> {a[g][0]} of {a[g][1]}" for g in d if a[g][0] != b[g][0]) or "none")
    print("vehicles never found before:", fresh)

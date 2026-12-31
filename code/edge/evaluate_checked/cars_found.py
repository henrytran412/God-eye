"""Which cars does NEW find that REF does not? Share of labelled cars found within 2 m, one to one, with one false alarm per frame allowed in that
recording: its 95% interval, every car counted equally, each car that changes, and the change without the cars that gain most.

  python cars_found.py NEW REF          CHECKED_DATA and NORTH_ONLY as for compare_fixed.py
"""
import sys
from score_fixed import *
import boot3 as B


def table(P):                                   # recall() needs only the centre-distance part of tables()
    ev.GT, ev.CARS = FIX, ("car",); cd = ev.cd_prep(P)
    d = np.array([min((math.hypot(a-x, b-y) for a, b in FIX[f]["xy"]), default=9e9) for f, (x, y) in zip(cd["f"], cd["xy"])])
    return dict(cd=cd, cdx=[~(~h & (d < t)) for h, t in zip(cd["hit"], (.5, 1, 2, 4))])


def by_car(M, w):
    """{car: (sweeps found, sweeps labelled)} at the same working point as recall()."""
    cd = M["cd"]; k = np.flatnonzero(M["cdx"][2]); k = k[w[cd["f"][k]] > 0]; h = cd["hit"][2][k]
    k = k[:np.searchsorted(np.cumsum(~h), w.sum(), side="right")]; tot, got = {}, {}
    for f in np.flatnonzero(w):
        for g in cd["G"][f]: tot[g[0]] = tot.get(g[0], 0)+1
    for i in k[cd["hit"][2][k]]: g = cd["G"][cd["f"][i]][cd["who"][2, i]][0]; got[g] = got.get(g, 0)+1
    assert abs(100*sum(got.values())/sum(tot.values())-recall(M, w)) < 1e-6
    return {g: (got.get(g, 0), n) for g, n in tot.items()}


if __name__ == "__main__":
    new, ref = sys.argv[1:3]; N_, R_ = table(ev.frames(new)), table(ev.frames(ref)); B.D = 1000; fresh = 0
    for name, tag in (("s04", "night"), ("s03", "day")):
        m = ev.SUB[name]; print(f"{tag}: cars found {recall(R_, m):.2f} -> {recall(N_, m):.2f}", end="")
        for s in (2, 5, 10):
            lo, hi = np.percentile([recall(N_, w*m)-recall(R_, w*m) for d in (11, 22, 33) for w in B.wC(s, d) if (w*m).sum() > 0], [2.5, 97.5]); print(f"; {s} s [{lo:+.2f}, {hi:+.2f}]", end="")
        a, b = by_car(N_, m), by_car(R_, m); e = lambda c: 100*np.mean([x/n for x, n in c.values()]); d = sorted(a, key=lambda g: b[g][0]-a[g][0])
        print(f"\n  every one of {len(a)} cars counted equally {e(b):.1f} -> {e(a):.1f}; never found {sum(x == 0 for x, _ in b.values())} -> {sum(x == 0 for x, _ in a.values())}")
        print("  changed:", "; ".join(f"{g[:4]} {b[g][0]} -> {a[g][0]} of {a[g][1]}" for g in d if a[g][0] != b[g][0]) or "none")
        f = lambda c, no: 100*sum(x for g, (x, n) in c.items() if g not in no)/sum(n for g, (x, n) in c.items() if g not in no)
        print("  change without", "; ".join(f"{', '.join(g[:4] for g in d[:k])}: {f(a, d[:k])-f(b, d[:k]):+.1f}" for k in (1, 2, 3)))
        new10 = [g[:4] for g in d if b[g][0] == 0 and a[g][0] >= 10]; fresh += len(new10); print("  never found by REF, now in 10 or more sweeps:", ", ".join(new10) or "none")
    print("vehicles never found before:", fresh)

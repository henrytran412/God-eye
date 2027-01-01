"""Version 11 against T4b: is each mark met, yes or no? The marks were fixed on 1 January 2027, 05:20, before any score. Nothing is scored here that
evaluate_checked/ (the checked scorer, it decides) and evaluate/ (the common evaluator, shown beside it) do not score.

  python judge_v11.py --new V11.pkl --ref T4B.pkl --new-windows 'DIR/{}/v11.pkl' --ref-windows 'DIR/{}/t4b.pkl' --out judge.json      in code/edge
  python judge_v11.py                                                                                                                 self-test

CHECKED_DATA and NORTH_ONLY as for the scorers. --new and --ref take several files too, one per recording. {} is the first frame of a window.
Exit code: 0 every mark is met, 1 not, 2 refused, 3 a fault in the program. Two processes, about 7 minutes.

Changed by the lead on 1 January 2027, 05:52, before anybody had scored version 11: the mark "night windows, mean strict 3D at most 1 lower" says no
only if the fall stays above 1 whichever single real car is left out. One car must not decide, as for every gain. The reason is T4b against t1_both, a
step that had passed: there the checked scorer gives -3.5 and the common evaluator +12.7. All other marks stay as fixed at 05:20.
Seen in the test after the change: for that step the checked scorer still says no, no single car makes its fall. The two scorers differ there because
the checked one counts only labels of moderate difficulty, and so almost never the waiting car 7c97, which alone carries the gain in the other one.

That mark prints the change with all cars, and the lowest and the highest change without any one car. The highest decides. --out holds every car.
"Shown worse" means: with blocks of 2, 5 or 10 s the whole 95% interval is below zero. One of the three is enough, as it was for version 9.
It refuses files with other, missing or doubled frames, a version 11 that is the reference or the stored T4b under another name, and windows that
were cut out of the long run. --test allows the last two and cuts the windows out itself if none are named. Its answers are no verdict.
Boxes cannot tell whether the map of driving directions left out the cars of its window. That has to come from the manifest.
"""
import argparse
import json
import os
import subprocess
import sys
import tempfile
import traceback
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent; sys.path.insert(0, str(HERE))
FULL, LENGTH, DAY, NIGHT = (540, 2160), 270, (564, 673, 782, 891, 1000, 1109, 1218, 1327), (1597, 1743, 1890)          # the windows of one_time/power.py
MEASURES, BLOCKS, SEEDS = ("strict 3D", "BEV", "centre distance"), (2, 5, 10), (11, 22, 33)
SCORERS, RULES = ("checked", "common"), ("north-only cars excused", "not excused")


class Refused(Exception):
    pass


def read(files, first, end):
    """[(boxes, scores, classes)] of exactly the frames first..end-1, in order."""
    from evaluate_checked import loadpkl
    P, tok = [], []
    for f in files:
        if not Path(f).is_file():
            raise Refused(f"no such file: {f}")
        p, t = loadpkl.load(str(f), True); P += p; tok += [int(Path(x).stem) for x in t]
    if tok != list(range(first, end)):
        raise Refused(f"{', '.join(map(str, files))}: expected the frames {first} to {end - 1}, each once and in order; it has {len(tok)}" + (f", {min(tok)} to {max(tok)}" if tok else ""))
    return P


def same(a, b):
    """Are these the same boxes to a millimetre, in whatever order?"""
    rows = lambda p: np.c_[np.array([list(v)[:7] for v in p[0]], float).reshape(-1, 7), np.array(p[1], float), np.array(p[2], float)]

    def one(x, y):
        x, y = rows(x), rows(y); d = np.abs(x[:, None] - y[None]).max(2); return x.shape == y.shape and (not len(x) or max(d.min(0).max(), d.min(1).max()) < 1e-3)
    return len(a) == len(b) and all(one(x, y) for x, y in zip(a, b))


def part(first, end, excuse, cut, new, ref):
    """One process: both scorers on these frames under one setting of the north rule. cut: take them out of the long run. Prints JSON."""
    long = (first, end) == FULL; P = [read(f, *FULL)[first - FULL[0]:end - FULL[0]] if cut else read(f, first, end) for f in (new, ref)]; north = os.environ["REAL_NORTH"]; out = {}
    sys.path.insert(0, str(HERE / "evaluate_checked")); sys.argv = ["compare_fixed.py", "new", "ref"]
    import score_fixed as S, boot3, cars_found as F, compare_fixed as C
    from same_car import joined
    ev = S.ev; M = [S.tables(p) for p in P]; every = ev.SUB["all"]; r = [S.row(m, every) for m in M]; c = out["checked"] = {n: [r[0][i], r[1][i]] for i, n in enumerate(MEASURES)}
    from evaluate import records
    from evaluate.bootstrap import paired
    from evaluate.matching import build
    from evaluate.metrics import average_precisions, operating_point, without
    T = []
    for p in P:
        records.predictions = lambda *_: p; T.append(build(records.tumtraf(os.environ["CHECKED_DATA"], "", north), north=excuse, leave_one=first in NIGHT))
    a = [average_precisions(t.owner, t.count.sum()) for t in T]; keys = dict(zip(MEASURES, ("3d@0.5", "bev@0.5", "centre"))); d = out["common"] = {n: [a[0][k], a[1][k]] for n, k in keys.items()}
    if long:
        C.T.update(new=M[0], ref=M[1]); boot3.D = 10000; F.ONE = joined(ev.F); c["high"], d["high"] = {n: [] for n in MEASURES}, {n: [] for n in MEASURES}
        for s in BLOCKS:
            G = [C.boot((s, q, 0, boot3.D)) for q in SEEDS]; v = [np.concatenate([g[1][:, 0] for g in G]), np.concatenate([g[1][:, 1] for g in G]), np.concatenate([g[2] for g in G])]; u = paired(*T, s)["intervals"]
            for n, x in zip(MEASURES, v):
                c["high"][n].append(float(np.percentile(x, 97.5))); d["high"][n].append(u[keys[n]]["high"])
        cars = [F.by_car(m, ev.SUB["s04"], every)[0] for m in M]; big = max(cars[1], key=lambda g: cars[1][g][1]); c["night"] = [F.share(x) for x in cars]; c["night without the biggest car"] = [F.share(x, (big,)) for x in cars]
        o = [{v["id"][1]: (v["hits"], v["views"]) for v in operating_point(t, "s04")["per_vehicle"]} for t in T]; big = max(o[1], key=lambda g: o[1][g][1]); d["night"] = [F.share(x) for x in o]; d["night without the biggest car"] = [F.share(x, (big,)) for x in o]
    if first in NIGHT:                          # strict 3D without each real car; its label IDs are joined over the whole recording, so that it has one name in all windows
        car = joined(json.loads(Path(os.environ["CHECKED_DATA"], "obj_s04.json").read_text())); C.P.update(new=ev.kitti_prep(P[0]), ref=ev.kitti_prep(P[1]))
        ids = sorted({car[i] for g in S.FIX for i, q in zip(g["id"], g["ign"]) if q == 0}); c["without"] = {i[1]: C.leave((i, {k for k, v in car.items() if v == i}))[1] for i in ids}
        names = [car[i][1] for i in T[0].ids]; assert T[0].ids == T[1].ids and len(set(names)) == len(names), "one car, two names in this window"
        d["without"] = {n: [without(t, i)[keys["strict 3D"]] for t in T] for i, n in enumerate(names)}
    print("RESULT " + json.dumps(out))


def marks(R):
    """R[first frame or "full"][rule] = what part() prints. [(mark, {scorer: {rule: (met, text)}})]"""
    low = lambda x, d: x >= -d - 1e-9; out = []

    def ask(text, f):
        out.append((text, {s: {r: f(s, r) for r in RULES} for s in SCORERS}))

    def harm(n):
        def f(s, r):
            x = R["full"][r][s]; d = x[n][0] - x[n][1]; w = [b for b, h in zip(BLOCKS, x["high"][n]) if h < 0]; return low(d, .5) and not w, f"{x[n][1]:.2f} to {x[n][0]:.2f} ({d:+.2f}{', shown worse at ' + ', '.join(map(str, w)) + ' s' if w else ''})"
        return f

    def night(k):
        def f(s, r):
            x = R["full"][r][s][k]; return low(x[0] - x[1], 1), f"{x[1]:.1f} to {x[0]:.1f} ({x[0] - x[1]:+.1f})"
        return f
    diff = lambda s, r, W, n: np.array([R[a][r][s][n][0] - R[a][r][s][n][1] for a in W]); mean = lambda s, r, W, n, i: np.mean([R[a][r][s][n][i] for a in W])
    span = lambda s, r, W, n: f"{mean(s, r, W, n, 1):.2f} to {mean(s, r, W, n, 0):.2f} ({diff(s, r, W, n).mean():+.2f})"
    for n in MEASURES:
        ask(f"2. Long recordings: {n} not shown worse and at most 0.5 lower", harm(n))
    ask("2. Long recordings: night cars found at one limit, at most 1 point lower", night("night")); ask("2. The same without the biggest car", night("night without the biggest car"))
    ask("3. Day windows: mean strict 3D higher", lambda s, r: (diff(s, r, DAY, "strict 3D").mean() > 1e-9, span(s, r, DAY, "strict 3D")))
    ask("3. Day windows: strict 3D higher in at least 5 of 8", lambda s, r: ((diff(s, r, DAY, "strict 3D") > 1e-9).sum() >= 5, f"{(diff(s, r, DAY, 'strict 3D') > 1e-9).sum()} of 8 (" + " ".join(f"{x:+.2f}" for x in diff(s, r, DAY, "strict 3D")) + ")"))
    ask("3. Day windows: mean centre distance at most 0.5 lower", lambda s, r: (low(diff(s, r, DAY, "centre distance").mean(), .5), span(s, r, DAY, "centre distance")))

    def alone(s, r):
        X = [R[a][r][s] for a in NIGHT]; D = {c: np.mean([np.subtract(*x["without"].get(c, x["strict 3D"])) for x in X]) for c in sorted(set().union(*(x["without"] for x in X)))}          # a window without the car keeps its value
        a, b = min(D, key=D.get), max(D, key=D.get); return low(max(D[b], diff(s, r, NIGHT, "strict 3D").mean()), 1), f"{span(s, r, NIGHT, 'strict 3D')}; without any one car {D[a]:+.2f} (without {a[:4]}) to {D[b]:+.2f} (without {b[:4]})"
    ask("3. Night windows: mean strict 3D at most 1 lower, with all cars or without a single one (changed 05:52)", alone); return out


def look(a):
    """The refusals. Opens no label. Returns {first frame or "full": (files of version 11, files of T4b)}."""
    J = {"full": (a.new, a.ref)}; new, ref = (read(f, *FULL) for f in J["full"]); stored = read([f"{os.environ['CHECKED_DATA']}/pkl/t4b.pkl"], *FULL); twin = same(ref, stored); print(f"1. The reference {'is' if twin else 'is NOT'} the stored T4b.")
    if not a.test and (same(new, ref) or not twin and same(new, stored)):
        raise Refused("version 11 is T4b under another name")
    for w in DAY + NIGHT:
        if a.test and not a.new_windows:
            J[w] = a.new, a.ref; continue
        f = [[p.replace("{}", str(w))] for p in (a.new_windows, a.ref_windows)]; J[w] = tuple(f); x, y = (read(q, w, w + LENGTH) for q in f)
        if not a.test:
            if same(x, y):
                raise Refused(f"window {w}: version 11 is T4b under another name")
            for p, whole, name in ((x, new, "version 11"), (y, ref, "T4b")):
                if same(p, whole[w - FULL[0]:][:LENGTH]):
                    raise Refused(f"window {w}: {name} was cut out of the long run, not made from the window alone")
    return J, twin


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter); ap.add_argument("--test", action="store_true")
    for k in ("new", "ref"):
        ap.add_argument(f"--{k}", nargs="+", required=True); ap.add_argument(f"--{k}-windows")
    ap.add_argument("--out", required=True); a = ap.parse_args()
    if bool(a.new_windows) != bool(a.ref_windows) or not a.new_windows and not a.test or any(p and "{}" not in p for p in (a.new_windows, a.ref_windows)):
        ap.error("name the windows of both, with {} for the first frame")
    J, twin = look(a); R = {}
    with tempfile.TemporaryDirectory() as tmp, ThreadPoolExecutor(2) as pool:
        none = Path(tmp) / "none.json"; none.write_text("{}")

        def run(w, rule):
            first, end = FULL if w == "full" else (w, w + LENGTH); env = {k: v for k, v in os.environ.items() if k != "FINAL_HELDOUT"} | dict(CHECKED_FRAMES=f"{first} {end}", REAL_NORTH=os.environ["NORTH_ONLY"], OMP_NUM_THREADS="1")
            if rule == RULES[1]:
                env["NORTH_ONLY"] = str(none)
            p = subprocess.run([sys.executable, __file__, "part", json.dumps([first, end, rule == RULES[0], w != "full" and not a.new_windows, *J[w]])], env=env, capture_output=True, text=True); r = [x for x in p.stdout.splitlines() if x.startswith("RESULT ")]
            if p.returncode or len(r) != 1:
                raise RuntimeError(f"{w}, {rule}: {p.stderr[-1500:]}")
            return w, rule, json.loads(r[0][7:])
        for w, rule, r in pool.map(lambda x: run(*x), [(w, rule) for w in J for rule in RULES]):
            R.setdefault(w, {})[rule] = r
    M = marks(R); ok = all(m["checked"][r][0] for _, m in M for r in RULES); yes = lambda x: f"**{'yes' if x[0] else 'NO'}** {x[1]}"
    print("\n" + next(x for x in __doc__.split("\n\n") if x.startswith("Changed")) + "\n\n| Mark | " + " | ".join(f"{'Checked scorer, decides' if s == 'checked' else 'Common evaluator'}: {r}" for s in SCORERS for r in RULES) + " |\n|---|" + "---|" * 4); [print(f"| {t} | " + " | ".join(yes(m[s][r]) for s in SCORERS for r in RULES) + " |") for t, m in M]
    beside = all(m["common"][r][0] for _, m in M for r in RULES); print(f"\n4. {'TEST, NO VERDICT. ' if a.test else ''}Every mark met: {'YES' if ok else 'NO'} (common evaluator: {'yes' if beside else 'no'}).")
    Path(a.out).write_text(json.dumps(dict(test=a.test, files={str(w): f for w, f in J.items()}, reference_is_stored_t4b=twin, results={str(w): r for w, r in R.items()}, marks=[dict(mark=t, **{s: {r: dict(met=bool(v[0]), text=v[1]) for r, v in x.items()} for s, x in m.items()}) for t, m in M], all_met=bool(ok)), indent=1)); return 0 if ok else 1


def self_test():
    def made(**k):
        """Version 11 a little better everywhere; k changes one thing. full: change per measure; high: upper ends; night, big; day: 8 changes; centre, dark: changes in the windows; cars: one {car: change} per night window"""
        v = dict(full=(0, 0, 0), high=(1, 1, 1), night=0, big=0, day=[1] * 8, centre=0, dark=0) | k; cars = v.get("cars", [{"a": v["dark"]}] * 3); one = lambda s, c: {"strict 3D": [30 + s, 30], "BEV": [50, 50], "centre distance": [50 + c, 50]}
        x = {n: [30 + d, 30] for n, d in zip(MEASURES, v["full"])} | {"high": {n: [1, h, 1] for n, h in zip(MEASURES, v["high"])}, "night": [60 + v["night"], 60], "night without the biggest car": [60 + v["big"], 60]}
        R = {"full": x} | {w: one(d, v["centre"]) for w, d in zip(DAY, v["day"])} | {w: one(v["dark"], 0) | {"without": {c: [30 + x, 30] for c, x in q.items()}} for w, q in zip(NIGHT, cars)}; return [all(m["checked"][r][0] for r in RULES) for _, m in marks({w: {r: {s: y for s in SCORERS} for r in RULES} for w, y in R.items()})]
    no = lambda **k: [i for i, x in enumerate(made(**k)) if not x]
    assert no() == [] and no(full=(-.5, -.5, -.5), night=-1, big=-1, centre=-.5, dark=-1) == [], "exactly at a limit is met"
    assert no(full=(-.51, 0, 0)) == [0] and no(full=(0, -.51, 0)) == [1] and no(high=(1, 1, -.01)) == [2] and no(night=-1.01) == [3] and no(big=-1.01) == [4] and no(centre=-.51) == [7] and no(dark=-1.01) == [8]
    assert no(day=[0] * 8) == [5, 6] and no(day=[1] * 5 + [-1] * 3) == [] and no(day=[3] * 4 + [-1] * 4) == [6] and no(day=[.1] * 5 + [-1] * 3) == [5]
    assert no(dark=-3, cars=[{"a": -3, "b": -1}] * 3) == [] and no(dark=-3, cars=[{"a": -9, "b": -1.01}] * 3) == [8] and no(dark=-1, cars=[{"a": -9}] * 3) == [], "one car must not decide"
    assert no(dark=-3, cars=[{"a": -3}, {"a": -3, "b": 3.1}, {"a": -3}]) == [] and no(dark=-3, cars=[{"a": 0}, {"b": 0}, {"c": 0}]) == [8], "a car of one window, and three different cars"
    f = [([[1, 2, 3, 4, 5, 6, 0]], [.5], [0]), ([], [], [])]; assert same(f, f) and not same(f, f[:1]) and not same(f, [([[1, 2, 3, 4, 5, 6, .01]], [.5], [0]), f[1]]); print("judge_v11.py ok")


if __name__ == "__main__":
    if len(sys.argv) == 1:
        self_test()
    elif sys.argv[1] == "part":
        part(*json.loads(sys.argv[2]))
    else:
        try:
            sys.exit(main())
        except Refused as e:
            print("REFUSED:", e); sys.exit(2)
        except Exception:
            traceback.print_exc(); sys.exit(3)

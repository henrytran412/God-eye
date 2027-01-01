"""Short recordings: two versions made from each window alone, scored on that window alone. For version 11, mark 3.

  python windows.py NEW REF [OUT.json]        NEW and REF: folders with <first>_<end>.pkl as final/alone.sh writes them; the same windows are used
CHECKED_DATA and NORTH_ONLY as for score_fixed.py. Each window runs in its own process, because the scorers read their frames at the start.
Prints both settings of the north rule for the checked scorer (cut at 0.45, as always) and the common evaluator. Day is s03, night s04.
"""
import json
import os
import pathlib
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor

HERE = pathlib.Path(__file__).resolve().parent
NAMES = ("Strict 3D", "BEV", "Centre distance", "Cars found")
NIGHT = 1597


def one(*files):
    """Inside the process of one window: {scorer: [[strict 3D, BEV, centre distance, cars found] for each file]}"""
    sys.path[:0] = [str(HERE), str(HERE.parent)]
    import ev
    import score_fixed as S
    from evaluate.matching import build
    from evaluate.metrics import average_precisions, operating_point
    from evaluate.records import tumtraf
    from loadpkl import load
    out = dict(checked=[], common=[])
    for f in files:
        P, tok = load(f, True); assert [int(t.rsplit("/", 1)[-1][:6]) for t in tok] == [r["frame"] for r in ev.F], f
        out["checked"].append([float(v) for v in S.row(S.tables(P), ev.SUB["all"])])
        t = build(tumtraf(os.environ["CHECKED_DATA"], str(pathlib.Path(f).resolve().with_suffix("")), os.environ["NORTH_ONLY"]), leave_one=False); v = average_precisions(t.owner, t.count.sum())
        out["common"].append([float(v[m]) for m in ("3d@0.5", "bev@0.5", "centre")] + [float(operating_point(t)["recall"])])
    print(json.dumps(out))


def main(new, ref, out=None):
    W = sorted((int(p.stem.split("_")[0]), int(p.stem.split("_")[1])) for p in pathlib.Path(new).glob("[0-9]*_[0-9]*.pkl") if (pathlib.Path(ref) / p.name).exists()); empty = pathlib.Path(out or "windows.json").with_suffix(".empty"); empty.write_text("{}")
    def run(job):
        (a, b), north = job; r = subprocess.run([sys.executable, __file__, "--one", *(f"{d}/{a}_{b}.pkl" for d in (new, ref))], env={**os.environ, "CHECKED_FRAMES": f"{a} {b}", "NORTH_ONLY": north, "OMP_NUM_THREADS": "1"}, capture_output=True, text=True); assert r.returncode == 0, r.stderr
        return json.loads(r.stdout.strip().splitlines()[-1])
    jobs = [(w, n) for n in (os.environ["NORTH_ONLY"], str(empty.resolve())) for w in W]
    with ThreadPoolExecutor(2) as ex:
        R = dict(zip([(w, k // len(W)) for k, (w, _) in enumerate(jobs)], ex.map(run, jobs)))
    empty.unlink(); res = {}
    for s in ("checked", "common"):
        for off, rule in enumerate(("north-only cars excused", "no car excused")):
            print(f"\n{s} scorer, {rule}: new - reference\n\n| Window | " + " | ".join(NAMES) + " |\n|---|" + "---:|" * 4)
            for name, V in (("day", [w for w in W if w[0] < NIGHT]), ("night", [w for w in W if w[0] >= NIGHT])):
                X = [R[w, off][s] for w in V]
                for w, (n, o) in zip(V, X): print(f"| {name}, {w[0]} | " + " | ".join(f"{x:.1f} - {y:.1f} = {x - y:+.1f}" for x, y in zip(n, o)) + " |")
                m = [sum(x[0][j] - x[1][j] for x in X) / len(X) for j in range(4)] if X else []; up = sum(x[0][0] > x[1][0] for x in X); res[f"{s}, {rule}, {name}"] = dict(windows=V, values=X, mean=m, strict_higher=up)
                if X: print(f"| **{name}, mean** | " + " | ".join(f"**{sum(x[0][j] for x in X) / len(X):.1f} - {sum(x[1][j] for x in X) / len(X):.1f} = {m[j]:+.2f}**" for j in range(4)) + f" |\n\nStrict 3D higher in {up} of {len(X)} {name} windows.\n")
    if out: json.dump(res, open(out, "w"), indent=1)


if __name__ == "__main__":
    one(*sys.argv[2:]) if sys.argv[1] == "--one" else main(*sys.argv[1:])

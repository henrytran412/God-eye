"""The table and the verdicts of the one-time test, from finished predictions. Nothing here can change a box.

Main scoring: the common evaluator (evaluate/), cars only, cars labelled only for the north LiDAR count neither for nor against, split label
IDs joined, one confidence limit for all frames at one false alarm a frame. Second scoring: the same without excusing any car. The checked
scorer (evaluate_checked/) is printed beside them. CLAIMS are tested in this order; after the first that does not hold, the rest is description.
If the second camera's set-up check failed there is no t4b_cam.pkl: then its question is not asked, and the order goes on without it.
At the top stands every label object that could not be used. The files are written before the checked scorer runs, because that one only
describes: if it stops, the table says so and stays.
CLOSED_ROWS names rows whose score nobody may see yet. In a rehearsal they go through every step, and their values are neither printed nor
written. A claim about one of them is not asked. one_time.sh never sets it in the test.

  python3 table.py OUT          CHECKED_DATA, NORTH_ONLY, CHECKED_FRAMES as for the scorers; OUT gets TABLE.md and table.json
"""
import json
import os
import pathlib
import subprocess
import sys
from concurrent.futures import ProcessPoolExecutor

import numpy as np

EDGE = pathlib.Path(__file__).resolve().parents[2]; sys.path.insert(0, str(EDGE))
from evaluate.bootstrap import draw, weights
from evaluate.matching import build
from evaluate.metrics import average_precisions, operating_point, without
from evaluate.records import tumtraf

ROWS = (("det_own", "Unchanged detector (V2XFusion), south LiDAR"), ("det_bright", "Unchanged detector, LiDAR brightness times 2.5 (no claim)"), ("det_both", "Unchanged detector, both LiDARs"), ("pillars", "DAIR PointPillars alone, both LiDARs, our repaired road map"),
        ("k01_no_seeds", "Ours with one LiDAR (k01_no_seeds)"), ("v11_both", "The candidate before the LiDAR detector's cars come in"), ("v11", "**Candidate (version 11)**"), ("t4b", "The version before it (T4b)"), ("t4b_cam", "T4b + second camera"), ("t4b_wait", "T4b, waiting cars counted twice (no claim)"),
        ("live", "Live version 12, past frames only (no claim)"))
MAYBE = ("t4b_cam", "t4b_wait", "det_bright", "live")          # rows that may be missing; one_time.sh says why
BOTH = ("3d@0.5", "centre")                     # new, reference, measures that must be shown better, measures that must not be shown worse
CLAIMS = (("v11", "det_own", BOTH, ()), ("v11", "det_both", BOTH, ()), ("v11", "pillars", ("3d@0.5",), ()), ("v11", "v11_both", ("centre",), ()),
          ("v11", "pillars", ("centre",), ()), ("v11", "k01_no_seeds", ("bev@0.5",), ()), ("t4b_cam", "t4b", ("centre",), ("3d@0.5",)))          # the last one is not about the candidate
MEASURES = {"3d@0.5": "Strict 3D", "bev@0.5": "BEV", "centre": "Centre distance", "recall": "Cars found"}
BLOCKS, SEED = (2, 5, 10), 11
CLOSED = set(os.environ.get("CLOSED_ROWS", "").split())
BRIGHT = ("det_bright", "det_own", BOTH, 5.)    # printed, not a claim: does matching the brightness change the unchanged detector here by less than 5 points?


def verdict(change, lows, alone):
    """A claim's words for one measure: change holds both scorings' changes, lows their lower interval ends at all block lengths, alone their
    smallest changes without any one car. The last one is asked because intervals from half a minute of traffic are too narrow where few
    cars decide (power.py, cover). A broken number never counts as shown: min() may pass over a NaN."""
    return "broken number" if not np.isfinite([*change, *lows, *alone]).all() else "failed" if min(change) <= 0 else "shown" if min(lows) > 0 and min(alone) > 0 else "not shown"


def worse(highs):
    """Shown worse: in one of the scorings, the whole interval is below zero at every block length. highs: upper ends, one row a scoring."""
    return "broken number" if not np.isfinite(highs).all() else "shown worse" if (np.max(highs, axis=1) < 0).any() else "not worse"


def judge(words):
    """Fixed order: words[i] are the verdicts of claim i's measures, None if it is not asked, "closed" if a row of it is. What may be said about each claim?"""
    out, open_ = [], True
    for w in words:
        if w is None or w == "closed":
            out.append("closed in this rehearsal" if w else "not asked, the second camera's set-up check failed"); continue
        ok = all(x in ("shown", "not worse") for x in w); out.append("**holds**" if ok and open_ else "description only" if not open_ else "**does not hold**"); open_ &= ok
    return out


def stays(ends, bound):
    """The sentence about a comparison that is expected to change little. ends: every interval's two ends"""
    e = max(ends, key=abs); return f"stays within {bound:g} points" if abs(e) < bound else f"does not stay within {bound:g} points, the largest end is {e:+.1f}"


def printed(i):
    """The measures printed with claim i: its own, and with a pair's first claim also those that no claim decides."""
    same = [c for c in CLAIMS if c[:2] == CLAIMS[i][:2]]; decided = {m for c in same for m in c[2] + c[3]}
    return [m for m in MEASURES if m in CLAIMS[i][2] + CLAIMS[i][3] or m not in decided and CLAIMS[i] is same[0]]


def one(job):
    """Values, per-car values and interval draws of one system in one scoring."""
    name, north, draws = job; F = tumtraf(os.environ["CHECKED_DATA"], name, os.environ["NORTH_ONLY"]); t = build(F, north=north); op = operating_point(t); ap = lambda x: [x[m] for m in list(MEASURES)[:3]]
    rec = {}
    for q in sorted({k[0] for k in t.keys}):
        r = build([f for f in F if f["seq"] == q], north=north, leave_one=False); rec[q] = ap(average_precisions(r.owner, r.count.sum())) + [operating_point(t, q)["recall"]]
    D = {s: np.array([[draw(t, w)[m] for m in MEASURES] for w in weights(t.keys, s, SEED, draws)]) for s in BLOCKS}
    return name, north, dict(all=ap(average_precisions(t.owner, t.count.sum())) + [op["recall"]], recordings=rec, limit=op["limit"], equal=op["equal"], never=op["never"], vehicles=op["vehicles"], views=op["views"],
                             frames=op["frames"], boxes=len(t.score), cars={"/".join(t.ids[i]): (v["hits"], v["views"]) for i, v in zip(np.flatnonzero(t.views), op["per_vehicle"])}), np.array([ap(without(t, i)) for i in range(len(t.ids))]), D


def unused():
    """Lines for the table's top: label objects that the readers had to skip."""
    X = [x for p in sorted(pathlib.Path(os.environ["CHECKED_DATA"]).glob("skipped_*.json")) for x in json.load(open(p))]
    return [f"**{len(X)} label objects could not be used and were left out:**"] + [f"- frame {f}, {side} LiDAR's labels, {kind or 'kind unknown'}, ID {k}: {why}" for f, side, k, kind, why in X] if X else ["Label objects that could not be used: none."]


def write(out, L, res):
    """Both files, each whole or not at all."""
    for name, text in (("TABLE.md", "\n".join(L) + "\n"), ("table.json", json.dumps(res, indent=1))):
        p = pathlib.Path(out) / (name + ".part"); p.write_text(text, encoding="utf-8"); os.replace(p, p.with_suffix(""))


def checked(north):
    """The checked scorer's own lines, in its own process. It only describes, so its failure must not cost the table."""
    r = subprocess.run([sys.executable, "score_fixed.py", *(n for n, _ in ROWS if n not in CLOSED)], cwd=EDGE / "evaluate_checked", env={**os.environ, "NORTH_ONLY": north}, capture_output=True, text=True)
    return r.stdout.strip() if r.returncode == 0 else f"not available, the checked scorer stopped: {(r.stderr.strip().splitlines() or ['no message'])[-1]}"


def main(out, draws=10000):
    global ROWS
    ROWS = [r for r in ROWS if r[0] not in MAYBE or os.path.exists(f"{os.environ['CHECKED_DATA']}/pkl/{r[0]}.pkl")]
    with ProcessPoolExecutor(int(os.environ.get("WORKERS", 4))) as ex:
        R = {(n, k): (v, loo, D) for n, k, v, loo, D in ex.map(one, [(n, k, draws) for n, _ in ROWS for k in (True, False)])}
    L, res = [], dict(rows={}, claims=[]); v0 = R["v11", True][0]; M = list(MEASURES)
    L += [f"Frames {os.environ.get('CHECKED_FRAMES', '540 2160')} (end not included): {v0['frames']} frames, {v0['views']} car views, {v0['vehicles']} cars. {draws:,} draws, seed {SEED}.", "", *unused()]
    for k, title in ((True, "Main scoring"), (False, "Second scoring: no car is excused")):
        L += ["", f"### {title}", "", "| | " + " | ".join(MEASURES.values()) + " | Every car equal | Cars never found | Limit |", "|---" + "|---:" * 7 + "|"]
        for n, label in ROWS:
            if n in CLOSED:
                L.append(f"| {label} |" + " closed |" * 7); continue
            v = R[n, k][0]; res["rows"][f"{n}, {'main' if k else 'second'}"] = v; L.append(f"| {label} | " + " | ".join(f"{x:.2f}" for x in v["all"]) + f" | {v['equal']:.1f} | {v['never']} of {v['vehicles']} | {0 if v['limit'] is None else v['limit']:.2f} |")
    for q in v0["recordings"]:
        L += ["", f"Main scoring, recording {q}:", "", "| | " + " | ".join(MEASURES.values()) + " |", "|---" + "|---:" * 4 + "|"] + [f"| {label} |" + " closed |" * 4 if n in CLOSED else f"| {label} | " + " | ".join(f"{x:.2f}" for x in R[n, True][0]["recordings"][q]) + " |" for n, label in ROWS]
    words, parts = [], []
    for i, (a, b, claim, guard) in enumerate(CLAIMS):
        if (a, True) not in R or CLOSED & {a, b}:
            words.append("closed" if CLOSED & {a, b} else None); continue
        w = []
        for m in printed(i):
            j = M.index(m); cells, lows, highs, change, alone = [], [], [], [], []
            for k in (True, False):
                (va, la, Da), (vb, lb, Db) = R[a, k], R[b, k]; c = va["all"][j] - vb["all"][j]; I = {s: np.percentile(Da[s][:, j] - Db[s][:, j], [2.5, 97.5]) for s in BLOCKS}; change.append(c); lows += [i[0] for i in I.values()]; highs.append([i[1] for i in I.values()]); alone += [(la - lb)[:, j].min()] if j < 3 else []
                cells += [f"{c:+.2f}"] + [f"{lo:+.2f} to {hi:+.2f}" for lo, hi in I.values()] + ([f"{(la - lb)[:, j].min():+.2f} to {(la - lb)[:, j].max():+.2f}" if j < 3 else ""])
                res["claims"].append(dict(new=a, ref=b, measure=m, scoring="main" if k else "second", change=c, intervals={s: list(map(float, i)) for s, i in I.items()}, decides=m in claim + guard, without_any_one_car=[float((la - lb)[:, j].min()), float((la - lb)[:, j].max())] if j < 3 else None))
            word = verdict(change, lows, alone) if m in claim else worse(highs) if m in guard else ""; w += [word] if word else []; parts.append((len(words), f"| {a} - {b} | {'**' + MEASURES[m] + '**' if word else MEASURES[m]} | " + " | ".join(cells) + f" | {word} |"))
        words.append(w)
    J = judge(words); L += ["", "### Claims, in their fixed order", "", "Bold measures decide. Better means: above zero at 2, 5 and 10 s and without any one car, in both scorings. Not worse means: in neither scoring below zero at all three.", ""]
    L += [f"{i + 1}. {a} better than {b} in {' and '.join(MEASURES[m] for m in c)}{' and not worse in ' + ' and '.join(MEASURES[m] for m in g) if g else ''}: {j}" for i, ((a, b, c, g), j) in enumerate(zip(CLAIMS, J))]
    L += ["", "| Comparison | Measure | Main | 2 s | 5 s | 10 s | Without any one car | Second | 2 s | 5 s | 10 s | Without any one car | |", "|---|---" + "|---:" * 10 + "|---|"] + [p for _, p in parts]
    if CLOSED:
        L += ["", f"Closed in this rehearsal, because nobody may see these scores yet: {', '.join(sorted(CLOSED))}. Their boxes were made and checked."]
    if (BRIGHT[0], True) in R and BRIGHT[0] not in CLOSED:
        a, b, measures, bound = BRIGHT; L += ["", "### LiDAR brightness, description only", ""]
        for m in measures:
            j = M.index(m); I = {(k, s): np.percentile(R[a, k][2][s][:, j] - R[b, k][2][s][:, j], [2.5, 97.5]) for k in (True, False) for s in BLOCKS}; word = stays([x for i in I.values() for x in i], bound); res.setdefault("brightness", {})[m] = word
            L += [f"- {MEASURES[m]}, {a} minus {b}: {word}. Main {R[a, True][0]['all'][j]:.2f} against {R[b, True][0]['all'][j]:.2f}, " + ", ".join(f"{s} s {lo:+.2f} to {hi:+.2f}" for (k, s), (lo, hi) in I.items() if k) + "; second " + ", ".join(f"{s} s {lo:+.2f} to {hi:+.2f}" for (k, s), (lo, hi) in I.items() if not k) + "."]
        L += ["- If both scores are close to zero, this says little."]
    res["verdicts"] = J; write(out, L, res)                                # safe before the part that only describes
    empty = pathlib.Path(out) / "north_none.json"; empty.write_text("{}"); L += ["", "### The checked scorer beside it", "", "North-only cars excused, then not:", "", "```", checked(os.environ["NORTH_ONLY"]), checked(str(empty)), "```"]
    write(out, L, res); print("\n".join(L))


if __name__ == "__main__":
    if len(sys.argv) > 1:
        main(sys.argv[1], *map(int, sys.argv[2:3]))
    else:
        assert verdict([2, 1], [.1, .2], [1, 1]) == "shown" and verdict([2, 1], [.1, 0], [1, 1]) == verdict([2, 1], [.1, .2], [1, 0]) == "not shown" and verdict([2, 0], [1, 1], [1, 1]) == "failed"
        assert judge([["shown"], ["shown", "shown"], ["shown", "not shown"], ["shown"]]) == ["**holds**", "**holds**", "**does not hold**", "description only"] and judge([["failed"], ["shown"]])[1] == "description only"
        assert judge([["shown"], None, ["shown"]])[2] == judge([["shown"], "closed", ["shown"]])[2] == "**holds**" and judge(["closed"]) == ["closed in this rehearsal"] and judge([["shown", "shown worse"], ["shown"]]) == ["**does not hold**", "description only"] and judge([["shown", "not worse"]]) == ["**holds**"]
        assert stays([-4.9, 1], 5) == "stays within 5 points" and stays([-5.1, 1], 5) == "does not stay within 5 points, the largest end is -5.1"
        assert printed(2) == ["3d@0.5", "bev@0.5", "recall"] and printed(4) == ["centre"] and printed(0) == list(MEASURES)
        assert worse([[-1, -1, -.1], [1, 1, 1]]) == "shown worse" and worse([[-1, -1, .1], [1, 1, 1]]) == "not worse"
        nan = float("nan"); assert {verdict([1, 1], [1, nan, 1, 1, 1, 1], [1, 1]), verdict([1, nan], [1] * 6, [1, 1]), verdict([1, 1], [1] * 6, [1, nan]), worse([[1, 1, 1], [nan, 1, 1]])} == {"broken number"} and judge([["broken number"]]) == ["**does not hold**"]; print("table.py ok")

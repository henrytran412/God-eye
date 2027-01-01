"""One command, one table: every version under both scorers. Run from code/edge, see README.md."""
import argparse
import csv
import hashlib
import json
import multiprocessing
import os
import sys
from pathlib import Path

import numpy as np

from .scores import BLOCKS, COLUMNS, DRAWN, MEASURES, SCORERS, SETS, score

# (name in the table, prediction file). Each row is compared with the first row and with the row before it.
STEPS = [("V2XFusion unchanged, south LiDAR", "r0_baseline"), ("V2XFusion unchanged, north LiDAR", "det_north"), ("V2XFusion unchanged, both LiDARs", "det_both"),
         ("PointPillars from DAIR, south LiDAR", "t4_alone_south"), ("PointPillars from DAIR, north LiDAR", "t4_alone_north"), ("PointPillars from DAIR, both LiDARs", "t4_alone_both"),
         ("Ours: 2D boxes and south LiDAR", "k01_no_seeds"), ("Ours: + north LiDAR", "t1_both"), ("Ours: + PointPillars proposals", "t4b")]
# Steps that failed, each with the version it started from.
FAILED = [("Positions averaged with PointPillars", "t4_combo", "k01_no_seeds"), ("+ second camera", "t2_south2", "t1_both"), ("+ uncut points", "v7a", "t4b"), ("+ second camera", "v8_cut", "t4b"), ("+ beam score", "v9_beams", "t4b")]
# Published methods without training, each with our version that uses the same LiDARs (see ../baselines).
PUBLISHED = [("CPD, label generation only (no training), both LiDARs", "cpd_both", ["t4b"]),
             ("CPD, label generation only, settings adapted on DAIR, both LiDARs", "cpd_dair", ["t4b", "cpd_both"]),
             ("CPD, label generation only (no training), south LiDAR", "cpd_south", ["k01_no_seeds"])]
# What each part adds: our best version with one part left out (jetson_patches/lidar_det/leave_out.sh). Only with --parts.
WHOLE = ("Ours, nothing left out", "v11")
PARTS = [("without the second LiDAR", "l_north"), ("without the LiDAR detector's cars", "l_pillars"), ("without tracking", "l_track"),
         ("without the calibration repair", "l_calib"), ("without the road map", "l_road"),
         ("without the repair of the road map", "l_map"), ("without the driving directions", "l_directions")]
TITLE = dict(strict3d="Strict 3D", bev="BEV", centre="Centre distance", found="Cars found, one limit", equal="Every car equal", never="Cars never found")
SCORER = dict(checked="Checked scoring", common="Common evaluator")
NORTH = {True: "north-only cars excused", False: "without that rule"}


def jobs(names, north_file, draws, keep):
    """Both north rules for every run, at most four at a time. Finished jobs are read from `keep` if nothing they depend on has changed."""
    empty = keep/"no_north.json"
    empty.write_text("{}")
    here = Path(__file__).resolve().parents[1]
    root = Path(os.environ["CHECKED_DATA"])
    base = hashlib.sha256()
    for p in [*sorted(here.glob("evaluate/*.py")), *sorted(here.glob("evaluate_checked/*.py")), here/"tables"/"scores.py", *sorted(root.glob("obj_*.json")), *sorted((root/"ev"/"label_2").glob("*.txt"))]:
        base.update(p.read_bytes())
    done, todo = {}, []
    for name in names:
        for north, file in ((True, north_file), (False, empty)):
            h = base.copy()
            h.update((root/"pkl"/(name+".pkl")).read_bytes()+Path(file).read_bytes()+f"{north} {draws}".encode())
            path = keep/f"{name}-{'north' if north else 'all'}-{h.hexdigest()[:16]}.npz"
            if path.exists():
                z = np.load(path)
                done[name, north] = dict(zip([tuple(k.split("/")) for k in z["keys"]], z["values"].tolist())), {s: z[f"b{s}"] for s in BLOCKS}
            else:
                todo.append((path, (name, north, file, draws)))
    print(f"{len(done)} jobs kept from before, {len(todo)} to run", flush=True)
    os.environ["OMP_NUM_THREADS"] = "1"
    with multiprocessing.get_context("spawn").Pool(4, maxtasksperchild=1) as pool:      # the checked scorer keeps its rules per process
        for (path, _), (key, values, samples) in zip(todo, pool.imap(score, [j for _, j in todo])):
            np.savez(path, keys=["/".join(k) for k in values], values=list(values.values()), **{f"b{s}": x for s, x in samples.items()})
            done[key] = values, samples
            print("  done:", *key, flush=True)
    return done


def interval(done, a, b, north, column):
    """Change from b to a, with the 95% interval for each block length."""
    i = COLUMNS.index(column)
    (va, sa), (vb, sb) = done[a, north], done[b, north]
    return va[column]-vb[column], [np.percentile(sa[s][:, i]-sb[s][:, i], [2.5, 97.5]).tolist() for s in BLOCKS]


def markdown(done, tables):
    out = ["# Comparison table", "", "Cells: all / day / night. Changes: 10 s blocks, 95%. Bold: the same side of zero with 2, 5 and 10 s blocks."]
    for title, rows in tables:
        for scorer in SCORERS[::-1]:
            for north in (True, False):
                shown = [m for m in MEASURES if m in TITLE]
                out += ["", f"## {title}. {SCORER[scorer]}, {NORTH[north]}", "", "| | "+" | ".join(TITLE[m] for m in shown)+" |", "|---|"+"---:|"*len(shown)]
                for label, name, _ in rows:
                    cell = lambda m: " / ".join(f"{done[name, north][0][scorer, q, m]:.{0 if m == 'never' else 1}f}" for q in SETS) if name else "–"
                    out.append(f"| {label} | "+" | ".join(cell(m) for m in shown)+" |")
                out += ["", "| Change | Against | "+" | ".join(TITLE[m] for m in DRAWN)+" | Cars found, night |", "|---|---|"+"---|"*(len(DRAWN)+1)]
                for label, name, refs in rows:
                    for what, ref in refs if name else ():
                        cells = []
                        for column in [(scorer, "all", m) for m in DRAWN]+[(scorer, "night", "found")]:
                            change, iv = interval(done, name, ref, north, column)
                            text = f"{change:+.1f} ({iv[-1][0]:+.1f} to {iv[-1][1]:+.1f})"
                            cells.append(f"**{text}**" if min(lo for lo, _ in iv) > 0 or max(hi for _, hi in iv) < 0 else text)
                        out.append(f"| {label} | {what} | "+" | ".join(cells)+" |")
    return "\n".join(out)+"\n"


def write_csv(path, head, rows):
    with path.open("w", newline="", encoding="utf-8") as f:
        w = csv.writer(f, lineterminator="\n")
        w.writerow(head)
        w.writerows(rows)


def check(done, path):
    """Every number our notes quote, against the table. Writes each one that is not the same after rounding."""
    quoted = [r for r in csv.DictReader((Path(__file__).parent/"quoted.csv").open(encoding="utf-8"))]
    bad = []
    for r in quoted:
        column, north, digits = (r["scorer"], r["set"], r["measure"]), r["north"] == "on", len(r["value"].partition(".")[2])
        if r["end"] in ("low", "high"):
            new = interval(done, r["run"], r["against"], north, column)[1][BLOCKS.index(int(r["blocks"]))][r["end"] == "high"]
        elif r["against"]:
            new = interval(done, r["run"], r["against"], north, column)[0]
        else:
            new = done[r["run"], north][0][column]
        if abs(new-float(r["value"])) > .5*10**-digits+1e-6:
            bad.append((*r.values(), f"{new:.4f}"))
    write_csv(path, [*quoted[0], "table"], bad)
    ends = [b for b in bad if b[8] in ("low", "high")]
    print(f"{len(quoted)} numbers from our notes, {len(quoted)-len(bad)} the same after rounding. Different: {len(bad)-len(ends)} scores or changes, {len(ends)} ends of intervals.")
    if bad:
        print(f"Largest difference {max(abs(float(b[-1])-float(b[-2])) for b in bad):.2f}. Ends on the other side of zero: {sum(float(b[-1])*float(b[-2]) < 0 for b in bad)}. All of them: {path.name}")


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--out", type=Path, required=True, help="folder for the results")
    p.add_argument("--keep", type=Path, required=True, help="folder for finished jobs, outside Git")
    p.add_argument("--final", help="prediction file of the final offline version")
    p.add_argument("--live", help="prediction file of the final live version")
    p.add_argument("--parts", action="store_true", help="add the table with one part left out")
    p.add_argument("--draws", type=int, default=10000, help="random choices per block length")
    a = p.parse_args()
    steps = STEPS+[("Ours: final, offline", a.final), ("Ours: final, live", a.live)]
    names = [n for _, n in steps if n]+[x for r in FAILED for x in r[1:] if x not in [n for _, n in steps]]+[n for _, n, _ in PUBLISHED]
    if a.parts:
        names += [n for _, n in PARTS if n not in names]
    missing = [n for n in names if not (Path(os.environ["CHECKED_DATA"])/"pkl"/(n+".pkl")).is_file()]
    if missing:
        sys.exit("Missing prediction files: "+", ".join(n+".pkl" for n in missing))
    a.out.mkdir(parents=True, exist_ok=True)
    a.keep.mkdir(parents=True, exist_ok=True)
    done = jobs(names, Path(os.environ["NORTH_ONLY"]), a.draws, a.keep)
    rows, last = [], None
    for label, name in steps:
        refs = [("unchanged", steps[0][1])]*(last is not None)+[("row before", last)]*(last not in (None, steps[0][1]))
        rows.append((label, name, refs))
        last = name or last
    unchanged = steps[0]
    bases = {n: l for l, n in steps}
    failed = [(f"{bases[ref]} {label}" if label[0] == "+" else label, name, [("unchanged", unchanged[1]), (f"its start, {ref}", ref)]) for label, name, ref in FAILED]
    published = [(label, name, [("unchanged", unchanged[1])]+[("CPD as published" if r == "cpd_both" else f"ours, {r}", r) for r in refs]) for label, name, refs in PUBLISHED]
    tables = [("Steps", rows), ("Steps that failed", failed), ("Published method without labels", published)]
    if a.parts:
        tables.append(("One part left out", [(*WHOLE, [])]+[(label, name, [("nothing left out", WHOLE[1])]) for label, name in PARTS]))
    (a.out/"comparison.md").write_text(markdown(done, tables), encoding="utf-8", newline="\n")
    each = [(t, l, n, r) for t, rs in tables for l, n, r in rs if n]
    write_csv(a.out/"values.csv", ["table", "row", "run", "scorer", "north_rule", "set", "measure", "value"],
              [(t, l, n, s, "on" if north else "off", q, m, f"{done[n, north][0][s, q, m]:.4f}") for t, l, n, _ in each for s in SCORERS for north in (True, False) for q in SETS for m in MEASURES])
    write_csv(a.out/"changes.csv", ["table", "row", "run", "against", "scorer", "north_rule", "set", "measure", "change"]+[f"{e}_{s}s" for s in BLOCKS for e in ("low", "high")],
              [(t, l, n, ref, c[0], "on" if north else "off", *c[1:], f"{d:.4f}", *(f"{x:.4f}" for v in iv for x in v))
               for t, l, n, refs in each for _, ref in refs for north in (True, False) for c in COLUMNS for d, iv in [interval(done, n, ref, north, c)]])
    check(done, a.out/"differences.csv")


if __name__ == "__main__":
    main()

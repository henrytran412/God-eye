"""One command, three figures, from the same predictions, scorer and kept jobs as the table. Run from code/edge, see README.md.

Everything uses the common evaluator, with cars labelled only for the north LiDAR excused.
"""
import argparse
import csv
import os
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from matplotlib.lines import Line2D

from evaluate import matching, metrics, records
from .__main__ import jobs, interval
from .scores import BLOCKS, COLUMNS

WIDTH = 3.5                                               # inches, one ITSC column
INK, SOFT, GRID, TRACK = "#191919", "#666666", "#e7e7e7", "#dddddd"
UNCHANGED, SOUTH, BOTH, T4B, CPD = "r0_baseline", "k01_no_seeds", "t1_both", "t4b_alone", "cpd_dair"      # T4b as the final version is made: each recording alone
PANELS = [("strict3d", "Strict 3D"), ("bev", "BEV"), ("centre", "Centre distance")]
CD2 = [m[0] for m in matching.MEASURES].index("cd2")
plt.rcParams.update({"font.family": ["Arial", "DejaVu Sans"], "font.size": 7, "axes.titlesize": 7, "axes.labelsize": 7, "xtick.labelsize": 7,
                     "ytick.labelsize": 7, "legend.fontsize": 7, "text.color": INK, "axes.labelcolor": SOFT, "xtick.color": SOFT, "ytick.color": SOFT,
                     "axes.edgecolor": "#c2c2c2", "axes.linewidth": .6, "axes.spines.top": False, "axes.spines.right": False, "xtick.major.width": .6,
                     "ytick.major.width": .6, "xtick.major.size": 2, "ytick.major.size": 2, "pdf.fonttype": 42})


def looks(final, live):
    """One colour, line and marker per method, the same in every figure. Lines and markers differ too, for grey printing."""
    look = {UNCHANGED: ("#8c8c8c", (0, (1, 1.2)), "o"), CPD: ("#f47230", (0, (5, 1.2, 1, 1.2)), "^"), SOUTH: ("#84b9f3", "-", "s"),
            BOTH: ("#519ced", "-", "s"), T4B: ("#338ced", "-", "s"), live: ("#00b894", (0, (4, 1.5)), "D")}
    look[final] = ("#1757ac", "-", "s")
    return look


def spread(done, name, column):
    """The value, and how far its 95% interval (10 s blocks) goes down and up."""
    values, samples = done[name, True]
    low, high = np.percentile(samples[BLOCKS[-1]][:, COLUMNS.index(column)], [2.5, 97.5])
    return values[column], [[max(values[column]-low, 0)], [max(high-values[column], 0)]]


def steps(done, final, look):
    """Every step from the unchanged detector on. Filled: the gain over the row above is shown with all three block lengths."""
    rows = [("Unchanged", UNCHANGED), ("2D boxes +\nsouth LiDAR", SOUTH), ("+ north LiDAR", BOTH), ("+ PointPillars\nproposals", T4B)]
    rows += [("+ repaired map,\ndirections", final)]*(final != T4B)
    fig, axes = plt.subplots(1, 3, figsize=(WIDTH, .7+.3*len(rows)), sharey=True, layout="constrained")
    for ax, (measure, title) in zip(axes, PANELS):
        for y, (_, name) in enumerate(rows):
            column, (colour, _, marker) = ("common", "all", measure), look[name]
            value, error = spread(done, name, column)
            shown = not y or min(low for low, _ in interval(done, name, rows[y-1][1], True, column)[1]) > 0
            ax.errorbar(value, y, xerr=error, color=colour, lw=1.3, marker=marker, ms=4.2, mew=1.1, mfc=colour if shown else "white", clip_on=False, zorder=3)
        ax.set_title(title, color=INK)
        ax.set_xlim(0, 75)
        ax.set_xticks([0, 25, 50, 75])
        ax.grid(axis="x", color=GRID, lw=.5)
        ax.set_axisbelow(True)
        ax.tick_params(axis="y", length=0)
    axes[0].set_yticks(range(len(rows)), [label for label, _ in rows], color=INK)
    axes[0].set_ylim(len(rows)-.5, -.5)
    fig.supxlabel("Average precision (%), 95% interval", fontsize=7, color=SOFT)
    fig.legend(handles=[Line2D([], [], color=INK, ls="", marker="s", ms=4.2, mew=1.1, mfc=face, label=label) for face, label in ((INK, "gain over the row above shown"), ("white", "not shown"))],
               loc="outside upper right", ncols=2, frameon=False, handletextpad=.1, labelcolor=INK)
    return fig


def curve(table, seq):
    """False alarms per frame and the share of cars found, for every possible limit. Equal scores stay together."""
    of = np.array([k[0] == seq for k in table.keys])
    use = of[table.frame]
    score, owner = table.score[use], table.owner[CD2][use]
    last = np.append(np.diff(score) != 0, True)
    return np.cumsum(owner == matching.FP)[last]/of.sum(), 100*np.cumsum(owner >= 0)[last]/table.count[of].sum()


def found(done, tables, final, live, look):
    """Cars found against false alarms. The marker is the limit of the table: one false alarm per frame over day and night together."""
    fig, axes = plt.subplots(1, 2, figsize=(WIDTH, 2.3), sharey=True, layout="constrained")
    names = [("Unchanged", UNCHANGED), ("CPD, adapted", CPD), ("Ours, live", live), ("Ours, offline", final)]
    for ax, seq, part, title in zip(axes, ("s03", "s04"), ("day", "night"), ("Sunny day", "Rainy night")):
        for _, name in names:
            colour, line, marker = look[name]
            x, y = curve(tables[name], seq)
            ax.step(x, y, where="post", color=colour, ls=line, lw=1.3)
            at = metrics.operating_point(tables[name], seq)
            value, error = spread(done, name, ("common", part, "found"))
            assert abs(at["recall"]-value) < 1e-9, (name, seq)
            ax.errorbar(at["false_alarms"]/at["frames"], value, yerr=error, color=colour, lw=.8, marker=marker, ms=5.5, mec="white", mew=.7, zorder=4)
        ax.set_title(title, color=INK)
        ax.set_xscale("log")
        ax.set_xlim(.008, 5)
        ax.set_xticks([.01, .1, 1], ["0.01", "0.1", "1"])
        ax.minorticks_off()
        ax.set_ylim(0, 100)
        ax.grid(color=GRID, lw=.5)
        ax.set_axisbelow(True)
    axes[0].set_ylabel("Cars found (%)")
    fig.supxlabel("False alarms per frame", fontsize=7, color=SOFT)
    fig.legend(handles=[Line2D([], [], color=look[n][0], ls=look[n][1], lw=1.3, marker=look[n][2], ms=5, mec="white", mew=.7, label=l) for l, n in names[::-1]],
               loc="outside upper center", ncols=2, frameon=False, handlelength=3.2, labelcolor=INK)
    return fig


def night_cars(done, tables, final, look, path):
    """Each real car at night is as wide as its sightings. Filled: the share of them found at the limit of the table."""
    rows = [("Unchanged", UNCHANGED), ("Ours, both LiDARs", BOTH), ("Ours, offline", final)]
    points = {name: metrics.operating_point(tables[name], "s04") for _, name in rows}
    cars = sorted(points[UNCHANGED]["per_vehicle"], key=lambda v: (-v["views"], str(v["id"])))
    total = sum(v["views"] for v in cars)
    fig, ax = plt.subplots(figsize=(WIDTH, 1.45), layout="constrained")
    table = []
    for y, (_, name) in enumerate(rows):
        hits = {v["id"]: v["hits"] for v in points[name]["per_vehicle"]}
        value = done[name, True][0]["common", "night", "found"]
        assert abs(100*sum(hits.values())/total-value) < 1e-9 and sum(h == 0 for h in hits.values()) == done[name, True][0]["common", "night", "never"], name
        start = 0
        for car in cars:
            ax.barh(y, car["views"], left=start, height=.55, color=TRACK)
            ax.barh(y, hits[car["id"]], left=start, height=.55, color=look[name][0])
            start += car["views"]
            ax.plot([start, start], [y-.3, y+.3], color="white", lw=1.5, solid_capstyle="butt")
        table.append([name]+[hits[car["id"]] for car in cars])
        ax.text(total*1.015, y, f"{value:.0f}%", va="center", color=INK)
    start = 0
    for i, car in enumerate(cars):
        ax.text(start+car["views"]/2, -.42, str(i+1), ha="center", va="bottom", color=INK)
        start += car["views"]
    ax.text(total*1.015, -.42, "All", va="bottom", color=INK)
    ax.annotate("Car", (0, -.42), (-4.5, 0), textcoords="offset points", ha="right", va="bottom", color=INK)
    ax.set_yticks(range(len(rows)), [label for label, _ in rows], color=INK)
    ax.set_ylim(len(rows)-.55, -.75)
    ax.set_xlim(0, total*1.1)
    ax.set_xticks([0, 250, 500, 750, total], ["0", "250", "500", "750", f"{total:,}"])
    ax.tick_params(axis="y", length=0)
    ax.spines["left"].set_visible(False)
    ax.spines["bottom"].set_bounds(0, total)
    ax.set_xlabel("Sightings of the nine cars at night" if len(cars) == 9 else f"Sightings of the {len(cars)} cars at night")
    with path.open("w", newline="", encoding="utf-8") as f:
        w = csv.writer(f, lineterminator="\n")
        w.writerow(["found sightings of car", *range(1, len(cars)+1)])
        w.writerows([["all sightings"]+[car["views"] for car in cars], *table])
    return fig


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--out", type=Path, required=True, help="folder for the figures")
    p.add_argument("--keep", type=Path, required=True, help="folder for finished jobs, the same as for the table")
    p.add_argument("--final", default="v11", help="prediction file of the final offline version")
    p.add_argument("--live", default="live_closer", help="prediction file of the final live version")
    p.add_argument("--draws", type=int, default=10000, help="random choices per block length, the same as for the table")
    a = p.parse_args()
    north = Path(os.environ["NORTH_ONLY"])
    a.out.mkdir(parents=True, exist_ok=True)
    a.keep.mkdir(parents=True, exist_ok=True)
    names = list(dict.fromkeys([UNCHANGED, SOUTH, BOTH, T4B, CPD, a.final, a.live]))
    done, look = jobs(names, north, a.draws, a.keep), looks(a.final, a.live)
    tables = {n: matching.build(records.tumtraf(os.environ["CHECKED_DATA"], n, north), leave_one=False) for n in (UNCHANGED, CPD, BOTH, a.final, a.live)}
    for name, fig in (("steps", steps(done, a.final, look)), ("found", found(done, tables, a.final, a.live, look)),
                      ("night-cars", night_cars(done, tables, a.final, look, a.out/"night-cars.csv"))):
        fig.canvas.draw()
        assert min(t.get_fontsize() for t in fig.findobj(matplotlib.text.Text) if t.get_text()) >= 7, name
        fig.savefig(a.out/f"{name}.pdf", metadata=dict(CreationDate=None))
        fig.savefig(a.out/f"{name}.png", dpi=300, metadata=dict(Software=None))
        print("wrote", name)


if __name__ == "__main__":
    main()

# One table for all versions

31 December 2026. Development frames 540-2159. Nothing here is a new version and nothing was tuned.

One command builds every row from the stored predictions, with both scorers: `python -m tables` in `code/edge`, see [its guide](../../code/edge/tables/README.md).

- [comparison.md](comparison/comparison.md): all tables, with changes and intervals
- [values.csv](comparison/values.csv): every value
- [changes.csv](comparison/changes.csv): every change, with intervals for 2, 5 and 10 s blocks
- [differences.csv](comparison/differences.csv): where the table and our older notes differ

## The main rows

Common evaluator, cars labelled only for the north LiDAR excused. Cells: all / day / night.

| | Strict 3D | BEV | Centre distance | Cars found, one limit | Cars never found |
|---|---:|---:|---:|---:|---:|
| V2XFusion unchanged, south LiDAR | 1.3 / 2.0 / 0.0 | 4.7 / 6.0 / 0.0 | 7.4 / 10.1 / 0.0 | 22.9 / 26.9 / 5.2 | 32 / 26 / 3 |
| V2XFusion unchanged, both LiDARs | 1.1 / 1.7 / 0.0 | 7.0 / 9.7 / 0.3 | 15.7 / 18.5 / 4.2 | 35.4 / 38.2 / 20.5 | 25 / 22 / 2 |
| PointPillars from DAIR, both LiDARs | 5.4 / 3.8 / 16.4 | 26.5 / 25.3 / 33.6 | 38.4 / 40.3 / 34.0 | 55.8 / 56.1 / 55.7 | 23 / 19 / 1 |
| Ours: 2D boxes and south LiDAR | 25.3 / 23.2 / 32.2 | 39.7 / 39.9 / 32.4 | 48.6 / 52.9 / 26.8 | 65.3 / 72.9 / 35.0 | 27 / 19 / 5 |
| Ours: + north LiDAR | 29.7 / 30.1 / 32.3 | 47.5 / 51.0 / 32.5 | 49.7 / 55.2 / 26.9 | 67.2 / 75.3 / 35.0 | 26 / 18 / 5 |
| **Ours: + PointPillars proposals** | **30.1** / 28.9 / 42.7 | **52.7** / 52.9 / 60.7 | **55.7** / 56.7 / 58.2 | **74.6** / 77.5 / 65.8 | 22 / 17 / 2 |

There are 79 cars, 9 of them at night. The row of the final live version now holds version 12, the live version for the freeze. The row of the final offline version is still empty.

## What the table says

- **Against the unchanged detector** our last step gains 28.8 in strict 3D (20.5 to 37.7) and 48.4 in centre distance (39.8 to 57.2), with 10 s blocks.
- **Our three steps are not equally strong in strict 3D.** The first brings +19.9 over PointPillars (shown). The second LiDAR brings +4.3 and the PointPillars proposals +0.5. Both are not shown with 10 s blocks. Those two steps are shown in BEV, and the last one in centre distance and night cars too.
- **PointPillars alone beats our first two steps at night** in cars found: 55.7 against 35.0. Our third step takes this in and reaches 65.8.
- **Two cars of nine are never found at night** by our best version, and 17 by day.

## One verdict depends on the scorer: the second camera

The second camera (T2) missed one of its marks on 31 December: BEV fell by 1.36 in the checked scoring without the north rule. That scorer drops every box with a score of 0.45 or less. The common evaluator keeps them.

| Second camera minus the version it started from | Checked, rule on | Checked, rule off | Common, rule on | Common, rule off |
|---|---|---|---|---|
| Strict 3D | -0.2 (-0.4 to +1.3) | -0.5 (-1.0 to +0.9) | **+2.3** (+0.8 to +4.5) | **+1.8** (+0.5 to +3.8) |
| BEV | -0.3 (-0.9 to +2.0) | -1.4 (-2.8 to +1.2) | **+8.6** (+4.8 to +11.6) | **+7.3** (+3.5 to +10.2) |
| Centre distance | **+9.0** (+6.2 to +11.9) | **+6.4** (+3.4 to +9.9) | **+8.9** (+6.1 to +11.9) | **+6.4** (+3.4 to +9.8) |

10 s blocks. Bold: shown with 2, 5 and 10 s blocks.

- **Its verdict stays "failed".** The marks and the scorer were fixed before the score, and we do not change them afterwards.
- **The reason is known:** many of the boxes it adds have a score below 0.45, so the checked scorer does not see them.
- **It is not simply better than our best version.** Against the version with PointPillars proposals, strict 3D changes by +1.8 (not shown), and night cars found fall from 65.8 to 39.6.
- In the paper, this step needs both scorers side by side.
- **Two more failed versions are in the second table:** version 7 (uncut points) and version 8 (the second camera on top of our best version). With the common evaluator, version 8 gains +4.3 in centre distance (+2.5 to +5.8) and +4.2 in BEV (+1.6 to +6.5), and +1.0 in strict 3D (not shown). It missed its mark for night cars, so its verdict is "failed" as well. It is now a question for the one-time tests, written down before them.

## Check against our notes

470 numbers from seven notes were copied by hand and compared.

- **All scores and all changes are the same** after rounding, in both scorers.
- **148 ends of intervals differ, by 0.30 at most.** All are from the checked scoring. The notes used three random seeds, and every tenth draw for centre distance. The table uses one seed and every draw. No end changes its side of zero.
- All intervals quoted from the common evaluator's note are the same.

## How the intervals became fast enough

Every version gets the same random time blocks, so any two rows can be compared afterwards. Two steps of the scorers were written again for speed. They are tested against the originals: on 3,000 made-up cases, and on real draws in every run.

## Not checked

- The change without any one car. The older scripts do that (`compare_fixed.py`, `python -m evaluate --reference`).
- Frames 0-539 stay closed. The command reads only 540-2159.
- "Row before" is only the order of the table. Two neighbours can differ in more than one thing, for example PointPillars and our first step.

# One table for all versions

1 January 2027, with versions 11 and 12. Development frames 540-2159. Nothing here is a new version and nothing was tuned.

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
| Ours: + PointPillars proposals (T4b) | 30.1 / 28.9 / 42.7 | 52.7 / 52.9 / 60.7 | 55.7 / 56.7 / 58.2 | 74.6 / 77.5 / 65.8 | 22 / 17 / 2 |
| **Ours: final, offline** (version 11: + repaired road map, + driving directions) | 29.9 / 29.1 / 42.1 | 53.3 / 53.3 / 62.2 | 56.7 / 57.4 / 61.2 | 74.8 / 77.4 / 69.3 | 25 / 19 / 2 |
| **Ours: final, live** (version 12) | 20.5 / 19.3 / 31.9 | 46.7 / 45.2 / 57.2 | 53.9 / 54.4 / 55.0 | 71.0 / 73.5 / 62.0 | 19 / 17 / 1 |

There are 79 cars, 9 of them at night. Versions 11 and 12 are the two that go into the freeze. In version 11 each recording is made alone, so its step is compared with T4b made the same way (`t4b_alone`). That row stands in the full table.

## What the table says

- **Against the unchanged detector** version 11 gains 28.5 in strict 3D (20.3 to 37.5) and 49.4 in centre distance (40.5 to 58.9), with 10 s blocks.
- **The first three steps are not equally strong in strict 3D.** The first brings +19.9 over PointPillars (shown). The second LiDAR brings +4.3 and the PointPillars proposals +0.5. Both are not shown with 10 s blocks. Those two steps are shown in BEV, and the third one in centre distance and night cars too. Version 11, the fourth, is shown in centre distance and night cars only (next section).
- **PointPillars alone beats our first two steps at night** in cars found: 55.7 against 35.0. Our third step takes this in and reaches 65.8, version 11 reaches 69.3.
- **Two cars of nine are never found at night** by version 11, and 19 by day.

## Version 11 passes in the scorer that decides, and would miss two marks in the other

Against T4b with each recording made alone. North-only cars excused, 10 s blocks. Bold: shown with 2, 5 and 10 s blocks.

| | Checked scoring, decides | Common evaluator, used by both final tests |
|---|---|---|
| Strict 3D | 34.67 to 35.61: +0.9 (-1.0 to +1.2) | 30.10 to 29.86: -0.2 (-1.8 to +1.3) |
| BEV | 62.92 to 62.86: -0.1 (-0.7 to +1.9) | 52.75 to 53.31: +0.6 (-0.2 to +2.4) |
| Centre distance | 55.77 to 56.77: **+1.0** (+0.2 to +2.3) | 55.74 to 56.74: **+1.0** (+0.2 to +2.3) |
| Night cars found | 65.8 to 69.3: **+3.5** (+0.4 to +8.7) | the same |
| **Day windows of 27 s, strict 3D** | 24.87 to 25.63, higher in 6 of 8 | **22.30 to 20.86, higher in 2 of 8: both marks missed** |

- **Its verdict is "passed",** because the checked scorer was named before the score. The last line belongs beside it wherever version 11 is named. Most of that fall comes from one window (from frame 1000: 35.8 to 26.4).
- **The +0.9 in strict 3D is not a gain.** It is not shown, and the stored T4b had 35.70. Making each recording alone moves only 33 boxes by more than 10 cm, and this alone takes 1.0 point away in the checked scoring. So one point of strict 3D says nothing here.
- **Without the excuse for north-only cars** the gain at night is no longer shown (+3.6, -6.8 to +9.9).
- **Three more cars are never found** at the one limit: 25 against 22. They have few sightings. T4b found 13 of 13 (end of s02), 6 of 13 and 1 of 9. **It is the limit, not a fault:** the sightings that T4b found have their boxes at the same place in version 11, turned by at most 3 degrees, and the scores differ by at most 0.002. But the one limit rose from 0.376 to 0.391, because version 11 has more weak boxes without a label, and these three cars score 0.376 to 0.385. At one and the same limit both versions miss the same number of cars (23 at 0.376, 25 at 0.391).

## Another verdict depends on the scorer: the second camera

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
- **Two more failed versions are in the second table:** version 7 (uncut points) and version 8 (the second camera on top of our best version). With the common evaluator, version 8 gains +4.4 in centre distance (+2.5 to +5.8) and +4.2 in BEV (+1.6 to +6.5), and +1.0 in strict 3D (not shown). It missed its mark for night cars, so its verdict is "failed" as well. It is now a question for the one-time tests, written down before them.

## Check against our notes

470 numbers from seven notes were copied by hand and compared.

- **All scores and all changes are the same** after rounding, in both scorers.
- **148 ends of intervals differ, by 0.30 at most.** All are from the checked scoring. The notes used three random seeds, and every tenth draw for centre distance. The table uses one seed and every draw. No end changes its side of zero.
- All intervals quoted from the common evaluator's note are the same.
- **Version 11 and its reference:** all 32 numbers of the judge's program (#47) are the same here.

## How the intervals became fast enough

Every version gets the same random time blocks, so any two rows can be compared afterwards. Two steps of the scorers were written again for speed. They are tested against the originals: on 3,000 made-up cases, and on real draws in every run.

## Not checked

- The change without any one car. The older scripts do that (`compare_fixed.py`, `python -m evaluate --reference`).
- Frames 0-539 stay closed. The command reads only 540-2159.
- "Row before" is only the order of the table. Two neighbours can differ in more than one thing, for example PointPillars and our first step.

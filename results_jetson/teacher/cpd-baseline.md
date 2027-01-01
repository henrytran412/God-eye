# A published label-free method on our junction

31 December 2026. Development frames 540-2159. Three runs, each scored once.

**"CPD, label generation only (no training)" finds few cars here and is far behind our versions.** With both LiDARs it reaches 2.4 in strict 3D and finds 13.3% of the cars. Our best version reaches 30.1 and 74.6%.

**With settings adapted on DAIR it finds nearly twice as many cars, 25.0%, and is still far behind.** Strict 3D does not rise (1.4).

**This is not a verdict on CPD.** We ran only its two steps before training. The trained detector of the paper may be much better and waits for a GPU.

## What was run

Wu et al., *Commonsense Prototype for Outdoor Unsupervised 3D Object Detection*, CVPR 2024 ([paper](https://arxiv.org/abs/2404.16493), [code](https://github.com/hailanyi/CPD), commit `5bbf0d0`). It groups points over several sweeps, tracks the groups, learns car sizes from the best ones and corrects the others. It needs no labels and no camera.

- **The authors' code, unchanged.** The first row also uses their published settings. Our [adapter](../../code/edge/baselines/README.md) only changes the frame: the sensor stands still, and the road is at height zero.
- **The authors' permission is not settled.** The repository has no licence file, so nothing of it is in ours.
- **Why CPD:** peer-reviewed, public code and settings, runs on a CPU, and the paper reports these steps alone. It looks into the future, like our offline versions.

## Result

Common evaluator without a score cut, cars labelled only for the north LiDAR excused. Cells: all / day / night. This was fixed as the main measure before the score, because CPD's score is not a confidence.

| | Strict 3D | BEV | Centre distance | Cars found, one limit | Cars never found |
|---|---:|---:|---:|---:|---:|
| V2XFusion unchanged, south LiDAR | 1.3 / 2.0 / 0.0 | 4.7 / 6.0 / 0.0 | 7.4 / 10.1 / 0.0 | 22.9 / 26.9 / 5.2 | 32 / 26 / 3 |
| CPD labels only, south LiDAR | 0.0 / 0.0 / 0.0 | 1.8 / 1.9 / 0.0 | 0.0 / 0.0 / 0.0 | 6.7 / 6.5 / 3.6 | 58 / 48 / 6 |
| **CPD labels only, both LiDARs** | **2.4** / 1.3 / 7.7 | **7.6** / 6.1 / 9.9 | **1.8** / 1.5 / 1.4 | **13.3** / 13.2 / 9.2 | 43 / 36 / 5 |
| **CPD labels only, settings adapted on DAIR, both LiDARs** | **1.4** / 0.4 / 7.3 | **11.2** / 9.9 / 10.8 | **8.7** / 9.0 / 4.5 | **25.0** / 25.7 / 17.4 | 33 / 28 / 4 |
| Ours, south LiDAR | 25.3 / 23.2 / 32.2 | 39.7 / 39.9 / 32.4 | 48.6 / 52.9 / 26.8 | 65.3 / 72.9 / 35.0 | 27 / 19 / 5 |
| Ours, best version, both LiDARs | 30.1 / 28.9 / 42.7 | 52.7 / 52.9 / 60.7 | 55.7 / 56.7 / 58.2 | 74.6 / 77.5 / 65.8 | 22 / 17 / 2 |

| Change | Strict 3D | BEV | Centre distance | Cars found |
|---|---|---|---|---|
| CPD as published, against our best version | **-27.8** (-36.0 to -20.3) | **-45.2** (-58.4 to -33.9) | **-53.9** (-62.2 to -44.6) | **-61.3** (-71.6 to -50.6) |
| CPD adapted, against our best version | **-28.7** (-37.9 to -20.7) | **-41.5** (-53.6 to -31.5) | **-47.0** (-55.1 to -38.4) | **-49.6** (-60.5 to -41.9) |
| CPD as published, against the unchanged detector | +1.0 (-1.9 to +4.1) | +2.9 (-3.1 to +7.5) | **-5.6** (-9.9 to -1.0) | **-9.6** (-15.0 to -4.6) |
| CPD adapted, against the unchanged detector | +0.1 (-2.5 to +2.0) | **+6.5** (+1.4 to +10.2) | +1.4 (-3.7 to +7.2) | +2.1 (-11.0 to +8.8) |
| **CPD adapted, against CPD as published** | -1.0 (-3.7 to +0.5) | +3.7 (-0.3 to +7.1) | **+7.0** (+1.7 to +11.7) | +11.7 (-0.6 to +18.3) |

10 s blocks. Bold: shown with 2, 5 and 10 s blocks. At night the adapted version finds 12.3 points more cars than the unchanged detector (+2.0 to +20.0, shown). The checked scoring and the scoring without the north rule say the same about the distance to our version: [all tables](comparison/comparison.md).

## The settings adapted on DAIR

One row with settings for a roof LiDAR would be a weak opponent. So the settings were chosen once more, on 150 DAIR **training** sweeps from five masts, thinned to the density of our two LiDARs (43% of the points). From our junction only the number of points was used. The rule and 27 settings were written down before the first run. Three more, with the largest radius, were added after a technical trial on 5 sweeps, and before the full run.

| 150 DAIR training sweeps, 1,204 cars within 80 m | Boxes | Right | Cars found | F1 |
|---|---:|---:|---:|---:|
| Published settings | 486 | 58.8% | 23.8% | 33.8 (30.2 to 37.2) |
| **Chosen:** 5 points within 1.2 m, noise filter 0.4 m, still background removed | 1,000 | 70.5% | 58.6% | **64.0** (61.2 to 66.8) |
| Second best: the same with the height rules at 0.5 m | 1,409 | 57.6% | 67.4% | 62.2 (59.3 to 64.9) |
| Third: 5 points within 0.8 m | 896 | 71.9% | 53.5% | 61.3 (58.3 to 64.2) |
| Published settings, only the height rules at 0.5 m | 814 | 38.0% | 25.7% | 30.6 (27.1 to 33.9) |

Right: BEV IoU 0.5 with a car, one to one.

- **The best region is not flat.** The chosen radius is the largest in the grid, so a larger one might be better still. The limit of 30 settings was reached.
- **The choice holds on all five masts:** best or within 1 point of the best on each.
- **The height rules stay as published.** Lowering them alone makes CPD worse. We had expected the opposite.
- **"Still background" gives CPD what we use too,** that the sensors stand still. A cell counts only if it is still by day and at night, so waiting cars stay. In 619 of our own boxes, no more than half of the points were lost in any, and in total 100% stayed.
- **Tracking could not be tuned,** because DAIR has single sweeps.

**What the adaptation brought:** nearly twice as many cars found (13.3% to 25.0%, shown with 2 and 5 s blocks, just missed with 10 s) and +7.0 in centre distance (shown). It did not bring better boxes: where it finds a car, 21% of the boxes are right in 3D (47% before), because they are 0.48 m too narrow (median). Counted per labelled sighting with a box within 2 m, best overlap. Counted per box of CPD, with the nearest car within 2 m, it is 19% (47% before).

**Why DAIR promised more than we got.** Thinned DAIR has the same density as our clouds, but not as few points on the cars. At 30-45 m a car has 109 points there and 35 here by day, and shows 1.28 m of its height there and 0.76 m here (label box widened by 0.1 m on each side, without its lowest 0.2 m). 41% of the day cars are still taken for small objects. This also holds for other checks on thinned DAIR: they are easier than our junction.

## Is the comparison fair?

**What speaks for the run being right**

- **Made-up road** with our beams: all four cars found, in 34 to 40 of 40 sweeps, with a median place error of 0.03 to 0.21 m.
- **40 DAIR training sweeps:** 52% of its boxes are right at 3D IoU 0.5 (28% in the paper, on Waymo). It finds 72% of the vehicles within 30 m and 65% at 30-50 m, but none beyond 70 m.
- **On our junction** its boxes lie within 0.2 m of ours in the median, and the road height fits.
- **Where CPD finds a car, its box is nearly as good as ours:** 80% are right in BEV (ours 85%) and 47% in 3D (ours 57%). Counted per labelled sighting with a box within 2 m, best overlap.

**Why it finds so few with the published settings** (looked at after the score, with labels)

- **Few points.** A car at 30-45 m has 39 points from both LiDARs by day (median), and they cover about 0.7 m of its height. Here the label box is widened by 0.15 m on each side, without its lowest 0.15 m. With the tighter box used above it is 35 points, on the same 391 day sightings.
- **CPD then takes it for a small object.** Its rule calls everything up to 0.8 m tall "small". This happens to 62% of the day cars. Another 23% by day and 51% at night get no group of points at all.
- **Even with perfect naming** it could reach about 72% of the sightings at most. It found 16% at any score, our best version 78%.

**What makes the gap look larger than it is**

- **Our method was developed on these frames,** over several versions. CPD had one try with settings made for a roof LiDAR on Waymo, and one with settings chosen on DAIR.
- **We use more.** Our method also uses a camera, a 2D detector trained on labelled images, and a LiDAR detector trained on DAIR. CPD uses no human label at all.
- **Standing sensors take away one strength of CPD.** From a driving car, several sweeps show more sides of an object. Here they show the same side again.

**Left as published in both rows, though probably bad for CPD here:** the height rules (see above) and 10 sweeps a second without gaps (ours have gaps). We will not try more settings on these frames.

## For the paper

- Name the rows "CPD, label generation only (no training)" and "CPD, label generation only, settings adapted on DAIR". Show both.
- Say next to it that ours was developed on these frames and uses a camera.
- **Proposal for February or March, with a GPU:** the trained CPD detector, and OpenBox (NeurIPS 2025, [paper](https://arxiv.org/abs/2512.01352), [code](https://github.com/oliver0922/OpenBox)). OpenBox uses camera and LiDAR without self-training, so it is closer to ours.

**Two sentences for the authors, if we ask them:**

> We compare our method with the label generation of CPD (CVPR 2024) on a roadside dataset and run your code unchanged. Your repository has no licence file, so may we use the code for this comparison and publish the results, and would you add a licence?

## Not checked

- CPD's tracking on real data with known answers. DAIR has single sweeps only, and the made-up road is simple.
- The splits by reason are single numbers without intervals.
- Other methods. Of nine papers looked at, most end in a trained detector, and for two I found no code or no peer review.

## Files

`code/edge/baselines/`: `cpd_labels.py` (adapter and made-up road), `cpd_dair_check.py`, `cpd_tune.py` (the 30 settings on DAIR) and the guide. Three rows in `code/edge/tables`.

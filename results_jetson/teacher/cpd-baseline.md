# A published label-free method on our junction

31 December 2026. Development frames 540-2159. One run per set of LiDARs, each scored once.

**"CPD, label generation only (no training)" finds few cars here and is far behind our versions.** With both LiDARs it reaches 2.4 in strict 3D and finds 13.3% of the cars. Our best version reaches 30.1 and 74.6%. Against the unchanged detector it is not shown better, and it finds fewer cars.

**This is not a verdict on CPD.** We ran only its two steps before training. The trained detector of the paper may be much better and waits for a GPU.

## What was run

Wu et al., *Commonsense Prototype for Outdoor Unsupervised 3D Object Detection*, CVPR 2024 ([paper](https://arxiv.org/abs/2404.16493), [code](https://github.com/hailanyi/CPD), commit `5bbf0d0`). It groups points over several sweeps, tracks the groups, learns car sizes from the best ones and corrects the others. It needs no labels and no camera.

- **The authors' code and their published settings, unchanged.** Our [adapter](../../code/edge/baselines/README.md) only changes the frame: the sensor stands still, and the road is at height zero.
- **The authors' permission is not settled.** The repository has no licence file, so nothing of it is in ours.
- **Why CPD:** peer-reviewed, public code and settings, runs on a CPU, and the paper reports these steps alone. It looks into the future, like our offline versions.

## Result

Common evaluator without a score cut, cars labelled only for the north LiDAR excused. Cells: all / day / night. This was fixed as the main measure before the score, because CPD's score is not a confidence.

| | Strict 3D | BEV | Centre distance | Cars found, one limit | Cars never found |
|---|---:|---:|---:|---:|---:|
| V2XFusion unchanged, south LiDAR | 1.3 / 2.0 / 0.0 | 4.7 / 6.0 / 0.0 | 7.4 / 10.1 / 0.0 | 22.9 / 26.9 / 5.2 | 32 / 26 / 3 |
| CPD labels only, south LiDAR | 0.0 / 0.0 / 0.0 | 1.8 / 1.9 / 0.0 | 0.0 / 0.0 / 0.0 | 6.7 / 6.5 / 3.6 | 58 / 48 / 6 |
| **CPD labels only, both LiDARs** | **2.4** / 1.3 / 7.7 | **7.6** / 6.1 / 9.9 | **1.8** / 1.5 / 1.4 | **13.3** / 13.2 / 9.2 | 43 / 36 / 5 |
| Ours, south LiDAR | 25.3 / 23.2 / 32.2 | 39.7 / 39.9 / 32.4 | 48.6 / 52.9 / 26.8 | 65.3 / 72.9 / 35.0 | 27 / 19 / 5 |
| Ours, best version, both LiDARs | 30.1 / 28.9 / 42.7 | 52.7 / 52.9 / 60.7 | 55.7 / 56.7 / 58.2 | 74.6 / 77.5 / 65.8 | 22 / 17 / 2 |

| CPD labels only, both LiDARs, change | Strict 3D | BEV | Centre distance | Cars found |
|---|---|---|---|---|
| against ours, best version | **-27.8** (-36.0 to -20.3) | **-45.2** (-58.4 to -33.9) | **-53.9** (-62.2 to -44.6) | **-61.3** (-71.6 to -50.6) |
| against the unchanged detector | +1.0 (-1.9 to +4.1) | +2.9 (-3.1 to +7.5) | **-5.6** (-9.9 to -1.0) | **-9.6** (-15.0 to -4.6) |

10 s blocks. Bold: shown with 2, 5 and 10 s blocks. The checked scoring and the scoring without the north rule say the same: [all tables](comparison/comparison.md).

## Is the comparison fair?

**What speaks for the run being right**

- **Made-up road** with our beams: all four cars found, in 34 to 40 of 40 sweeps, with a median place error of 0.03 to 0.21 m.
- **40 DAIR training sweeps:** 52% of its boxes are right at 3D IoU 0.5 (28% in the paper, on Waymo). It finds 72% of the vehicles within 30 m and 65% at 30-50 m, but none beyond 70 m.
- **On our junction** its boxes lie within 0.2 m of ours in the median, and the road height fits.
- **Where CPD finds a car, its box is nearly as good as ours:** 80% are right in BEV (ours 85%) and 47% in 3D (ours 57%).

**Why it finds so few** (looked at after the score, with labels)

- **Few points.** A car at 30-45 m has 39 points from both LiDARs by day (median), and they cover about 0.7 m of its height.
- **CPD then takes it for a small object.** Its rule calls everything up to 0.8 m tall "small". This happens to 62% of the day cars. Another 23% by day and 51% at night get no group of points at all.
- **Even with perfect naming** it could reach about 72% of the sightings at most. It found 16% at any score, our best version 78%.

**What makes the gap look larger than it is**

- **Our method was developed on these frames,** over several versions. CPD had one try, with settings made for a roof LiDAR on Waymo.
- **We use more.** Our method also uses a camera, a 2D detector trained on labelled images, and a LiDAR detector trained on DAIR. CPD uses no human label at all.
- **Standing sensors take away one strength of CPD.** From a driving car, several sweeps show more sides of an object. Here they show the same side again.

**Settings that are probably bad for CPD here. All were left as published:** the 0.8 m and 1 m height rules, 10 points within 0.5 m for a group, 4 points within 0.2 m in the noise filter, and 10 sweeps a second without gaps (ours have gaps). It also does not use that the background stands still. We did not change them, because the method worked in both checks before the score. We will not try others on these frames.

## For the paper

- Name the row "CPD, label generation only (no training)".
- Say next to it that ours was developed on these frames and uses a camera.
- **If reviewers ask for adapted settings:** the height rule is the first one to change. Choose it on other data, for example DAIR, and write it down before a new score.
- **Proposal for February or March, with a GPU:** the trained CPD detector, and OpenBox (NeurIPS 2025, [paper](https://arxiv.org/abs/2512.01352), [code](https://github.com/oliver0922/OpenBox)). OpenBox uses camera and LiDAR without self-training, so it is closer to ours.

**Two sentences for the authors, if we ask them:**

> We compare our method with the label generation of CPD (CVPR 2024) on a roadside dataset and run your code unchanged. Your repository has no licence file, so may we use the code for this comparison and publish the results, and would you add a licence?

## Not checked

- CPD's tracking on real data with known answers. DAIR has single sweeps only, and the made-up road is simple.
- The splits by reason are single numbers without intervals.
- Other methods. Of nine papers looked at, most end in a trained detector, and for two I found no code or no peer review.

## Files

`code/edge/baselines/`: `cpd_labels.py` (adapter and made-up road), `cpd_dair_check.py` and the guide. Two rows in `code/edge/tables`.

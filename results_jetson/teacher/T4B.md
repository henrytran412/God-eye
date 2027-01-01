# T4b: the LiDAR detector finds the cars, our own fit places them

31 December 2026. Frames 540-2159, one scored run.

**Pass.** Added to the final version with both LiDARs (`t1_both`), the new boxes raise night cars found from 35 to 69, centre distance from 49.8 to 55.8 and BEV from 60.6 to 62.9. Strict 3D stays the same (35.55 to 35.70). All three gains hold at 2, 5 and 10 s blocks, without any single vehicle, and in both scorings.

**These are development results.** The idea came from the scores of T4 on the same frames, earlier the same day. There, a published PointPillars trained on DAIR found many missed cars, but averaging its positions into ours cut strict 3D from 27.45 to 18.87. A test on frames never used before is still needed.

## Scores

Cars only. Cars labelled only for the north LiDAR count neither for nor against. The last two columns give the share of labelled cars found within 2 m, with one false alarm allowed per frame.

| | Strict 3D | BEV | Centre distance | Cars found | Night: cars found |
|---|---:|---:|---:|---:|---:|
| `k01_no_seeds` (south LiDAR) | 27.45 | 49.36 | 48.67 | 65.3 | 35.3 |
| `t1_both` (both LiDARs), **the reference** | 35.55 | 60.57 | 49.78 | 67.3 | 35.3 |
| T4: positions averaged with `k01_no_seeds` | 18.87 | 68.31 | 58.19 | 73.9 | 67.7 |
| **T4b** | **35.70** | **62.86** | **55.76** | **74.6** | **69.0** |

T4b minus `t1_both`, with 95% intervals:

| | Change | 2 s blocks | 5 s blocks | 10 s blocks | Without any one vehicle |
|---|---:|---|---|---|---|
| Strict 3D | +0.15 | -0.86 to +2.01 | -0.86 to +2.24 | -0.93 to +2.47 | -1.12 to +0.98 |
| BEV | +2.28 | +1.20 to +4.77 | +0.32 to +5.41 | +0.09 to +5.55 | +1.23 to +3.98 |
| Centre distance | +5.99 | +4.42 to +7.78 | +3.95 to +8.16 | +3.27 to +8.72 | +2.56 to +6.62 |
| Night cars found | +33.7 | +25.6 to +42.4 | +22.1 to +45.5 | +19.9 to +46.6 | +12.9 to +45.4 |

Some cars change their label ID while they are in view. In the last column all IDs of one real car are left out together (`same_car.py`). *(The first version of this note counted such a car twice: ten night cars, and ranges from +4.45 and +24.6.)*

**The same without excused cars** (every box on a car labelled only for the north LiDAR is a false alarm):

| | `t1_both` | T4b | Change | 10 s blocks |
|---|---:|---:|---:|---|
| Strict 3D | 33.47 | 33.60 | +0.14 | -0.81 to +2.40 |
| BEV | 54.11 | 56.34 | +2.24 | +0.13 to +5.51 |
| Centre distance | 43.04 | 48.65 | +5.60 | +3.02 to +8.23 |
| Night cars found | 35.3 | 69.0 | +33.7 | +19.5 to +46.5 |

**With one confidence limit for day and night.** "Night cars found" above lets the night choose its own limit (0.32 for T4b). A real system has one limit. Here it is set at one false alarm per frame over all frames:

| Night cars found, one limit | Limit | All cars | Without the biggest car | Every car equal | Cars found in 10 sweeps or more |
|---|---:|---:|---:|---:|---:|
| `t1_both` | 0.36 | 35.0 | 50.6 | 28.9 | 4 of 9 |
| **T4b** | 0.37 | **65.8** | **62.8** | **51.5** | **7 of 9** |
| Second camera (T2) | 0.36 | 39.6 | 55.3 | 39.0 | 6 of 9 |

- The gain at one limit is +30.8 (+23.7 to +38.9, +20.9 to +41.9 and +18.1 to +43.3 at 2, 5 and 10 s). Without the car that helps most it is still +12.2.
- Without excused cars it is +29.0 (+1.4 to +41.4 at 10 s), and +9.6 without that car.
- One night car is 311 of the 1,009 sightings. So always read the column without it too.

**Against `k01_no_seeds`:** strict 3D +8.25, shown at 2 s blocks only. BEV +13.49 and centre distance +7.09, both shown at all three. Most of the strict 3D and BEV gain comes from the second LiDAR, not from T4b.

**What does not improve**

- **Strict 3D at night falls** from 57.27 to 54.51. I did not test whether that is more than chance. One car carries most of the night score.
- **By day, cars found** rise by 2.2. That is shown only when north-only cars are excused, so it does not count as proven.
- **The night has only nine cars.** One goes from 2 to 252 of its 311 views. Two that were never found are now found in part of their views (47 of 84 and 18 of 38). Two are still never found. With every night car counted equally, the share of views found goes from 29 to 53.

## How it works

1. Our own boxes do not change at all.
2. A detector car within 2 m of one of our cars, or on one of our trucks or buses, adds nothing.
3. For every other detector car we take the points of both LiDARs around it: its box plus 1 m. Points inside one of our boxes (plus 0.5 m) are left out. Then the final version's road cut, clustering and fit run as usual.
4. **In place of the 2D box** we use the left and right edge of the detector's box, seen along the x axis. The distance comes from the points alone.
5. The heading is the direction of travel, or the detector's heading if the car does not drive.
6. With fewer than 5 points in the cluster, there is no box in that frame.
7. A box that does not touch the camera's picture (shipped calibration) is dropped.
8. The confidence uses the final version's own formula. The detector's confidence, set on DAIR, replaces YOLO's.

**Why the side edges.** Against our boxes, the detector is off by -0.43 m in x (median). The shift stays between -0.3 and -0.5 m at every bearing, distance and heading I looked at, and y is hardly off, so it is not an error along the ray. Its side edges spread by 3 to 8% of the car's seen width, about what our fit already assumes for a 2D box edge (6.5%). I did not find the cause of the shift.

## Decided before the score

The rule, the pass marks and the code hashes were written down first. No setting was chosen with target labels.

| Check without target labels | Result | Pass mark |
|---|---|---|
| DAIR: detector cars pushed 0.5 m towards the LiDAR, median error along the ray after the fit | 0.056 m | at most 0.167 m |
| The same, points thinned to TUMTraf's density | 0.061 m | at most 0.167 m |
| TUMTraf: gap between near side and points, day / night (detector alone: 0.61 m) | 0.14 / 0.12 m | 0.07 to 0.22 m |
| New boxes above 0.45 with at least 5 points, day / night | 99% / 99% | at least 80% |
| New boxes per frame, day / night | 0.88 / 4.00 | reported only |
| Of these above 0.45, the evaluator's cut | 0.12 / 0.55 | reported only |

- The gap check is easy, because the fit puts the near side there by design. By day one waiting car gives 41 of the 131 boxes above 0.45.
- The DAIR cars are clear ones (detector score above 0.5).

**Two mistakes were found by these checks and fixed before any score.** First, the fit could slide onto a neighbouring car that we already had. Second, a short leftover piece of a track could replace a good heading; the gap check failed by day (0.04 m) because of it. Both fixes were added to the written rule with new hashes.

## What the new boxes look like (diagnosis with labels, after the score)

| New boxes above 0.45 | Number | On a labelled car | Right from above* | Right in 3D* | Bottom below the label's by |
|---|---:|---:|---:|---:|---:|
| Day | 131 | 74% | 99% | 31% | 0.30 m |
| Night | 312 | 94% | 90% | 56% | 0.22 m |

\* Overlap of at least half with the label, among the boxes on a car. Measured level with the road, so not exactly as in the score.

- **Height is what keeps strict 3D from rising.** The position is good enough: the median error is 0.2 to 0.3 m in each direction.
- **By day the difference is in the labels, not in our boxes.** The labels of these cars float 0.29 m above the road (median), measured from raw returns. Our boxes stand on it to within 2 cm. *(The first version of this note said that our boxes are too low. That was wrong for the day.)*
- **At night the cause is open.** Two thirds of the night boxes stand at one spot at the left edge, about 48 m ahead, where the road sends almost nothing back. The road in the dry recording says our boxes are 0.27 m too high there, the labels say 0.22 m too low. The roofs of the few cars there with enough points speak against lowering them. Nothing was changed.
- **Below 0.45 most new boxes are not on a labelled car** (7% of the night boxes between 0.30 and 0.45 are). Many stand still for a long time on a traffic lane. I did not find out what they are.

## Cost

The refit of all 1,620 frames with its check took 148 s on the Jetson with 5 processes, from the shared queue. This is not a speed measurement. The detector itself takes about 96 ms per frame with both LiDARs.

## Not done or not checked

- This is an offline version: the tracker and the still background use later frames. There is no live version yet.
- No other setting was scored. Where YOLO also sees a new car, its 2D box is not used.
- Not combined with the LiDAR proposals (T3). Uncut points and the second camera (T2) were tried afterwards and missed their marks: see [COMBINED.md](COMBINED.md).
- The interval for cars found is new code. It gives the known T4 values (35.3 and 67.7), but nobody else has checked it.

Code: `code/edge/jetson_patches/lidar_det/refit.py` and `check_refit.py`. Running `refit.py` without arguments runs its self-test.

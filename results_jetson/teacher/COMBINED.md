# Versions 7 and 8: two additions to T4b, both miss their mark

31 December 2026. Frames 540-2159. Each version scored once.

**Neither addition passes. T4b stays the best version.**

- **Version 7** is T4b with the LiDAR detector run on uncut points, so it also sees points outside the camera's picture. It finds more cars (at night 65.8 to 72.2 with one confidence limit), but BEV does not rise and strict 3D falls by 0.74. The mark allowed 0.5.
- **Version 8** is T4b with the second camera's cars (T2), if they hold at least 5 LiDAR points. It raises night cars found by 2.1, and by 0.6 in the second scoring. The mark was 3.

**These are development results.** All parts had been scored on the same frames before.

## Scores

Cars only. "Main" means that cars labelled only for the north LiDAR count neither for nor against. "Second" means that every box on such a car is a false alarm. Night cars found: share of labelled cars found within 2 m, with one confidence limit for day and night, set at one false alarm per frame over all frames.

| Main scoring | Strict 3D | BEV | Centre distance | Night cars found | Without the biggest car |
|---|---:|---:|---:|---:|---:|
| `k01_no_seeds` (south LiDAR) | 27.45 | 49.36 | 48.67 | 35.0 | 50.6 |
| **T4b, the reference** | **35.70** | **62.86** | 55.76 | 65.8 | 62.8 |
| Version 7 (uncut points) | 34.96 | 62.82 | 58.58 | **72.2** | **66.3** |
| Version 8 (T4b + second camera) | 35.54 | 62.45 | **60.15** | 67.9 | 64.3 |

| Second scoring | Strict 3D | BEV | Centre distance | Night cars found | Without the biggest car |
|---|---:|---:|---:|---:|---:|
| `k01_no_seeds` | 26.48 | 45.50 | 42.50 | 33.5 | 48.4 |
| **T4b, the reference** | **33.60** | 56.34 | 48.65 | 64.0 | 60.2 |
| Version 7 | 32.82 | **56.35** | **51.30** | **69.7** | **63.3** |
| Version 8 | 33.18 | 54.93 | 51.03 | 64.6 | 59.6 |

The night has only nine cars. The biggest one is 311 of the 1,009 sightings.

## Version 7 against T4b

"Shown" means that the 95% interval stays above zero at 2, 5 and 10 s blocks. The brackets give the 10 s blocks.

| | Main | Second | Mark, fixed before the score | |
|---|---|---|---|---|
| BEV | -0.04 (-0.86 to +2.09) | +0.01 (-0.84 to +1.89) | shown better | **missed** |
| Strict 3D | -0.74 (-2.00 to +0.26) | -0.79 (-1.92 to +0.22) | not shown worse, and at most 0.5 lower | **missed** |
| Centre distance | +2.81 (+1.27 to +4.54) | +2.65 (+1.16 to +4.37) | shown better, also without any one car | met |
| Night cars found | +6.34 | +5.65 | not lower | met |
| The same without the biggest car | +3.58 | +3.15 | not lower | met |

Without any one car, centre distance still gains at least +2.11 (second scoring +1.91).

**Expected before the score:** night cars found +3 to +8 (got +6.3), centre distance +0.5 to +1.5 (got +2.8), BEV 0 to +1 (got 0), strict 3D within 0.5 either way (got -0.7).

## Version 8 against T4b

The rule said beforehand: if version 7 misses, version 8 builds on T4b.

| | Main | Second | Mark, fixed before the score | |
|---|---|---|---|---|
| Night cars found | +2.08 | +0.59 | at least +3 | **missed** |
| The same without the biggest car | +1.58 | -0.57 | at least +3 | **missed** |
| Strict 3D | -0.16 (-0.31 to +0.12) | -0.42 (-0.93 to -0.03) | at most 0.5 lower | met |
| BEV | -0.40 (-0.96 to +1.24) | -1.41 (-3.03 to 0.00) | at most 0.5 lower | **missed in the second** |
| Centre distance, no mark | +4.39 (+2.53 to +5.79) | +2.38 (-0.39 to +4.69) | | |

- In the second scoring, strict 3D is shown to be worse, although the loss is within the mark.
- Without one day car (326b) the centre distance gain falls to +1.80, and to +0.03 in the second scoring.
- If the night may choose its own limit, night cars found rise by 4.96 in both scorings. A real system cannot do that.

## Against `k01_no_seeds`, main scoring

| | T4b | Version 7 | Version 8 |
|---|---:|---:|---:|
| Strict 3D | +8.25 | +7.51 | +8.09 |
| BEV | +13.49 | +13.45 | +13.09 |
| Centre distance | +7.09 | +9.90 | +11.48 |
| Night cars found, one limit | +30.8 | +37.2 | +32.9 |

For all three, strict 3D is shown at 2 s blocks only. BEV and centre distance are shown at all three block lengths. In the second scoring the gains are smaller: for T4b +7.13, +10.84 and +6.14, for version 7 +6.34, +10.85 and +8.79, for version 8 +6.71, +9.43 and +8.52. There, version 8's BEV gain is no longer shown at 10 s.

## Why they miss (diagnosis with labels, after the scores)

New boxes above 0.45, and what they stand on:

| | Boxes | On a labelled car | On a car labelled only for the north LiDAR |
|---|---:|---:|---:|
| T4b, day / night | 131 / 312 | 74% / 94% | 5% / 0% |
| Version 7, day / night | 322 / 545 | 61% / 67% | 13% / 0% |
| Camera cars in version 8, day / night | 292 / 21 | 18% / 100% | 79% / 0% |

- **Version 7 finds more cars, but it also gets sure of more boxes without a label.** At night about 180 boxes above 0.45 are not on a labelled car. In T4b it is about 19. By day, 13% of its boxes above 0.45 stand on labelled objects that are not cars. I did not check whether some of them are real cars that nobody labelled.
- **By day, most of the camera's confident boxes stand on real cars that only the north LiDAR's label files have.** In the second scoring they all count as false alarms. That fits the lower BEV there.
- **At night the camera is rarely sure.** Only 21 of its 211 added boxes are above 0.45. With one limit, the gain is mainly one car (32d8, seen in 29 instead of 18 of 38 sweeps) and a few more sweeps of the biggest car.
- **By day the camera does find cars that T4b misses.** Over day and night, 12 of 79 cars are never found, against 22 with T4b (at one false alarm per frame, main scoring). These gains do not reach strict 3D or BEV.

## What was decided beforehand

The rule, the pass marks, the choice of base for version 8 and the hashes of all files were written down before the first score.

- **Uncut points** were allowed only if the detector keeps its car result on DAIR within 2 points of 54.51. It reached 53.72. Pedestrians (44.55 to 33.52) and cyclists (25.26 to 16.97) lose a lot; they are not used here.
- **The detector's vote on our boxes** was to be part of version 7. It failed its own check on DAIR (pull request 20), so it was left out.
- **Skip rule:** version 7 would not have been scored if fewer than 5% of the new boxes above 0.45 had changed. 84% changed.
- **One amendment before any score.** My first build of version 7 also had a new table from detector score to confidence, made from the uncut DAIR run. The lead had defined version 7 as "uncut points and nothing else". So I went back to T4b's table. The first build was never scored.

**What we had already seen.** Nothing here was a blind test:

- The idea of uncut points came from a diagnosis with labels on 122 sweeps.
- The lead set the limit of 5 points after seeing T2's scores. The reason itself needs no label: 64% of T2's added day boxes hold no point at all.
- The lead had already counted T4b and the second camera together for the second scoring: 68 against 64 night cars found. Version 8 reaches 64.6. The 68 was the union of two versions, each at its own limit and without the 5-point rule, so it did not pay for the false alarms of both: it was an upper limit, not a forecast.

## Checks without target labels

| | Version 7 | Pass mark |
|---|---|---|
| DAIR: cars pushed 0.5 m towards the LiDAR, median error after the fit (points thinned) | 0.055 m (0.060 m) | at most 0.167 m |
| Gap between near side and points, day / night | 0.13 / 0.14 m | 0.07 to 0.22 m |
| New boxes above 0.45 with at least 5 points, day / night | 99% / 99% | at least 80% |

| Counts | Version 7 | Version 8 |
|---|---:|---:|
| New boxes per frame against T4b's base, day / night | 0.78 / 2.92 | T4b's 0.88 / 4.00, plus 0.62 / 0.37 from the camera |
| Of our 14,846 boxes, changed | 0 | 0 |
| Camera cars added, of 3,081 | | 866 |
| Left out: fewer than 5 points, day / night | | 1,782 / 89 |
| Left out: a car is already within 2 m, day / night | | 55 / 289 |
| Camera cars that the detector also proposes, day / night | 312 / 309 | 53 / 304 |

## Height of T4b's new boxes

The lead asked for a fix if the cause could be found without labels. It could not, so nothing was changed.

- **By day there is nothing to fix.** The boxes stand within 2 cm of the measured road.
- **At night 213 of 312 boxes stand at one spot** where the road sends almost nothing back. The dry recording and the road around it say that our road map is 0.27 m too high there. The highest returns of the few cars with enough points speak against lowering the boxes.
- I had already seen that the labels ask for the opposite: 0.22 m higher.

## Not done or not checked

- Uncut points and the second camera were not scored together. By the rule, version 8 left out the uncut points after version 7 missed.
- No other limit than 5 points and no other score table was tried.
- Why the detector is surer of boxes without a label on uncut points is open.
- This is the offline version. There is no live version and no speed measurement.
- Night cars found and the gains without any one car were counted by two separately written scripts, with the same result: `one_limit.py` here, and `cars_found.py` (pull request 19, both scorings) and `per_vehicle.py` (pull request 20, main scoring only). All of them use the same scorer.

Code: `code/edge/jetson_patches/lidar_det/add_camera.py` (version 8; without arguments it runs its self-test), `refit.py` (unchanged, SHA-256 `907269ae...`), `code/edge/evaluate_checked/one_limit.py`. Version 7 also needs `detect.py --uncut` from pull request 17.

Scored files, SHA-256: version 7 `68ba5573c96be2fa9e26bb15acd07e607a7c2e74217ef784eb1dc7934da2990b`, version 8 `7929a6440f882d96523ce02434355014b1fc22f3b0802989e1247a2f83b10cef`.

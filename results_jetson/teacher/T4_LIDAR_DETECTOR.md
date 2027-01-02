# T4: a ready-trained LiDAR detector

**T4 fails its pass mark.** Combined with our final offline version, the published DAIR-V2X PointPillars lowers strict 3D for cars from 27.45 to 18.87. The loss is shown at 2, 5 and 10 s blocks. By the plan's rule this combination is dropped.

**It is still useful, because it finds many cars we miss.** The same combination raises BEV by 19.0 and centre distance by 9.5, both shown at all three block lengths. At night the share of cars found goes from 35% to 68%. The boxes land on the right cars, but about half a metre too close to the sensor.

**What follows is T4b:** the detector only proposes cars, and our own fit places the box on the points. It is a new version with its own rule, and the idea comes partly from the scores on this page. T4b must say so.

Nothing was trained here. These are development results on frames 540-2159, cars only, scored once on 31 December 2026 with the [checked scoring](../../code/edge/evaluate_checked/README.md). Frames 0-539 were not used.

## Scores

| | Strict 3D | BEV | Centre distance | Found* | Found at night* |
|---|---:|---:|---:|---:|---:|
| Original detector (V2XFusion) | 1.89 | 4.35 | 7.38 | 22.9 | 5.2 |
| **`k01_no_seeds`, the reference** | **27.45** | 49.36 | 48.67 | 65.3 | 35.3 |
| PointPillars alone, south LiDAR | 0.28 | 26.66 | 30.89 | 48.5 | 46.9 |
| PointPillars alone, north LiDAR | 1.50 | 21.91 | 27.08 | 46.4 | 35.3 |
| PointPillars alone, both | 2.97 | 45.74 | 38.42 | 55.8 | 51.3 |
| **Combination (both LiDARs and `k01_no_seeds`)** | **18.87** | 68.31 | 58.19 | 73.9 | 67.7 |
| `t1_both`, for information | 35.55 | 60.57 | 49.78 | 67.3 | 35.3 |

\* Share of labelled cars found within 2 m, with one false alarm allowed per frame.

| Combination minus `k01_no_seeds` | Change | 2 s blocks | 5 s blocks | 10 s blocks |
|---|---:|---|---|---|
| Strict 3D | -8.58 | -13.14 to -4.94 | -14.59 to -3.62 | -15.82 to -2.66 |
| BEV | +18.95 | +14.83 to +23.13 | +13.29 to +24.62 | +11.85 to +25.52 |
| Centre distance | +9.51 | +7.09 to +11.88 | +6.49 to +12.63 | +5.68 to +12.76 |

Without any one of the 68 vehicles, the strict 3D change stays between -10.08 and -6.87. (A car whose label ID changes counts as one vehicle. Before that correction there were 71, with the same range.) Without the evaluator's 0.45 score cut, strict 3D goes from 28.71 to 18.98.

**Without the north-only rule** of the scoring (see [T1](T1_BOTH_LIDARS.md)) the verdict is the same. This was added after the run, on the same boxes:

| Combination minus `k01_no_seeds` | Scores | Change | 2 s blocks | 5 s blocks | 10 s blocks |
|---|---|---:|---|---|---|
| Strict 3D | 26.48 to 18.53 | -7.94 | -12.42 to -4.47 | -13.90 to -3.25 | -15.13 to -2.37 |
| BEV | 45.50 to 64.80 | +19.29 | +15.35 to +23.33 | +13.91 to +24.63 | +12.55 to +25.37 |
| Centre distance | 42.50 to 54.02 | +11.51 | +8.75 to +13.95 | +7.91 to +14.52 | +7.01 to +14.59 |

**Against `t1_both`** (description only, because the reference uses one LiDAR and the combination uses both): strict 3D -16.68, below zero at all three; BEV +7.74, above zero at 2 and 5 s; centre distance +8.41, above zero at all three. So part of the gain over `k01_no_seeds` can come from the second LiDAR.

## Check on DAIR first: passed for cars

2,016 validation frames, 3D AP, easy / moderate / hard:

| | Our port, 11-point | Published | Our port, R40 |
|---|---|---|---|
| Car (IoU 0.5) | 63.59 / **54.51** / 54.51 | 63.07 / **54.00** / 54.01 | 67.27 / 54.81 / 54.82 |
| Pedestrian (0.25) | 50.57 / 44.55 / 44.56 | 38.53 / 37.20 / 37.28 | 47.91 / 45.49 / 45.48 |
| Cyclist (0.25) | 47.47 / 25.26 / 27.01 | 38.46 / 22.60 / 22.49 | 45.64 / 22.60 / 23.65 |

- **AP variant:** mmdetection3d 0.17.1 only computes 11-point AP, so we take the published numbers to be 11-point. The README does not say.
- **The car check alone is weak.** 11-point AP reads about 54.5 for any precise detector that finds 50-60% of the cars.
- **Stronger evidence:** all weights load with no key missing or left over. Over 11,777 confident cars the median error is under 1.5 cm in every position and size field, and 0.03 rad in heading.
- **Not reproduced:** pedestrians are 7 to 12 points above the published values and easy cyclists 9. We did not find out why. Only cars are used here.

## How it was run

- **Model:** the PointPillars parts in the V2XFusion code cannot load these weights, because the pillar encoder and the axes differ and there is no anchor head. `pointpillars.py` reuses its backbone, neck and rotated NMS, and adds an encoder and a head that match mmdetection3d 0.17.1.
- **Weights:** from the link in the [DAIR-V2X README](https://github.com/AIR-THU/DAIR-V2X/tree/main/configs/sv3d-inf/pointpillars). 58,145,921 bytes, SHA-256 `3b0b080a36a7481454cf93f6c053e129af3eccee33eab73ee79597265393b0a3`, loaded with `weights_only=True`. No licence is stated for them, so they are not in this repository.
- **Height:** car bottoms in DAIR lie at a flat -1.71 m. The TUMTraf road slopes by 2.4%, and part of it lies below the network's floor of -3 m. So the plane of our label-free road map is moved to -1.71 m before the network, and the shift is taken off its boxes.
- **Intensity:** DAIR runs from 0 to 255, so the Ouster values are cut at 255.
- **Points:** cut to the camera's picture, as for the published model.

## Label-free look before scoring

| Cars scoring above 0.5 | South | North | Both |
|---|---:|---:|---:|
| Hold at least 5 points | 99% | 100% | 95% |
| The same box moved by 4 m does | 26% | 39% | 56% |
| Median points in the box | 28 | 76 | 54 |

**The half metre.** The gap between a box's near side and the points is 0.12 m on DAIR and 0.15-0.17 m for our final version, but 0.61-0.62 m for this detector on TUMTraf, with either LiDAR. Sideways and height differences to our boxes are small (0.13 m and 0.06 m or less). We saw this before scoring and kept the frozen rule.

- We think it is the change of site and not a bug: the same code reproduces DAIR, and only heights are changed for TUMTraf.
- One likely cause is sparse data: about 3,950 points per frame and LiDAR in the picture, against 23,760 on DAIR. We did not test this.
- The rule averages the detector's biased position into our better one. That probably explains the lost strict 3D. It is a reading of the result, not a measurement.

## The rule, written before any TUMTraf box or score of the detector was seen

> - Input to the combination: detector run on south + north points (most points, so closest to the source density of about 24,000 in the image). Base: k01_no_seeds.
> - Heights: the label-free road plane is moved to -1.71 m, the median car bottom in DAIR training labels. Intensity: min(raw, 255) / 255.
> - Confidence: detector score -> share of right boxes (3D IoU 0.5) on DAIR validation. Boxes longer than DAIR's best car/truck border are left out.
> - Tracking: the final version's own tracker with its own defaults.
> - Same car if centres are within 2 m (the final version's existing fusion distance). Fields: average weighted by confidence (weighted box fusion, Solovyev et al. 2021). Confidence: 1 - (1-a)(1-b) (probabilistic ensembling, Chen et al. 2022).
> - A detector car on a final-version truck or bus is dropped. Everything else is kept.
> - Scored once: detector alone (raw cars, no tracker) with south, north, both; and this one combination. Pass = combination minus k01_no_seeds in strict 3D above zero at 2, 5 and 10 s blocks and positive without any single vehicle. Combination against t1_both is description only.
> - Known limits, accepted now: DAIR's score calibration may be too optimistic on another sensor; the base uses the south LiDAR only, so a gain over it can come partly from the north LiDAR.

**Correction to the rule's text, found later:** 1 - (1-a)(1-b) is the plain noisy-or rule. It is not the formula of Chen et al. 2022, whose Eq. 4 divides by the class prior. The rule and the scored code used noisy-or, so no number changes.

SHA-256 of the code when the rule was written, 31 December 2026, 13:37:52. The files in [`code/edge/jetson_patches/lidar_det/`](../../code/edge/jetson_patches/lidar_det) still match (with LF line ends, as Git stores them).

```
b6d8b2137f0fe64947f74291d0db35878631f280f704a782648dba6624583f0d  check_boxes.py
6da6a5cd5038324242ef4060aabd11c42e18b2c5db88d5d901df58744d8566f6  combine.py
836cb876ebc12813577dbdf7bc28ebe40b60a6b85dfe284d6ee0e58919d57f36  dair_gate.py
3e6e1c43a86ea9ed69b1bdb50e31fe114fdf4763a6a70eb7cbdb0f1190ca1cfc  detect.py
2df799a43c379c265b0495796e0eb75ee0d57f295bddf521cd86fe6cf41c59c1  pointpillars.py
7a7cdbe60ef4953782fe8ac5a3a0e1758aa6072d97631298603636c722c1f977  source_score.py
```

The border between cars and trucks came out at 5.00 m on DAIR. The combination merged 4,091 boxes and added 9,216, of which 1,327 score above 0.45.

## Speed and memory (Jetson, 15 W mode)

| | Points in the picture | Median | 95th percentile | GPU memory, peak allocated |
|---|---:|---:|---:|---:|
| South | 3,950 | 104 ms | 152 ms | 279 MiB |
| North | 3,945 | 84 ms | 114 ms | 275 MiB |
| Both | 7,896 | 96 ms | 107 ms | 415 MiB |
| DAIR | 23,759 | 141 ms | 150 ms | 528 MiB |

Cutting the cloud, network and NMS, without loading the cloud. Plain PyTorch in 32-bit. The board was looked at and files were copied during some of these runs, so this is a first look and not the timing for the paper.

## Not done or not checked

- SECOND, the other published DAIR model, was not tried.
- No other rule, score cut or LiDAR choice for the combination was scored.
- The score calibration comes from DAIR and is probably too optimistic on TUMTraf.
- Target labels were used for the scores only, not to find out where the half metre comes from.

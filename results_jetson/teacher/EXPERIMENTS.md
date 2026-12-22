# Training-free experiments on target cars: every scored run, 22 Dec 2026

**These are development results.** All runs use original frames 540-2159 (dataset index 0-1619) and were compared using target labels on those same frames. Frames 0-539 were not run, read or scored. Nothing here is a held-out number.

- Metrics are Car, moderate, in per cent. The IoU evaluator drops boxes scoring 0.45 or lower; "no cut" repeats it without that rule. A gain that appears only with the cut is re-ranking, not new cars.
- KITTI "Car" on these frames has 8,030 labels, 2,445 of them trucks and buses, because the converter merges them. That merged class is the headline, as in all earlier numbers. "Cars only" removes them from labels and predictions. Centre-distance AP (CD-AP) counts cars only.
- Recall is one-to-one within 2 m at one false positive per frame.
- `vs X` in an expectation names the run it is compared with. From `c02` on, single changes are tested against `c01`, not v5, because size and position errors interact.
- **OFFLINE** marks methods that use later frames or whole-recording statistics.
- A review by a second agent changed the scripts before the first new technique was scored: `a0`-`a2` ran before it, everything else after.

## All runs
 

| run | 3D@.5 | BEV@.5 | 3D@.25 | BEV@.25 | CD-AP | no cut: 3D@.5 | BEV@.5 | cars only: 3D@.5 | BEV@.5 | recall, 1 FP/frame |
|---|---|---|---|---|---|---|---|---|---|---|
| `a0_baseline` | 1.83 | 3.69 | 6.26 | 9.21 | 6.45 | 2.20 | 5.10 | - | - | - |
| `a1_v5_stored` | 1.95 | 17.87 | 27.98 | 37.57 | 27.21 | 1.88 | 17.63 | - | - | - |
| `a2_v5_refit` | 1.95 | 17.87 | 27.98 | 37.57 | 27.21 | 1.88 | 17.63 | - | - | - |
| `r0_baseline` | 1.83 | 3.69 | 6.26 | 9.21 | 6.45 | 2.20 | 5.10 | 1.88 | 3.77 | 22.9 |
| `r1_v5` | 1.95 | 17.87 | 27.98 | 37.57 | 27.21 | 1.88 | 17.63 | 2.40 | 20.42 | 54.7 |
| `c00_v5_lidar_only` | 2.00 | 18.16 | 27.02 | 36.51 | 24.75 | 1.99 | 18.13 | 2.46 | 20.66 | 52.6 |
| `c00_v5_mono_only` | 0.04 | 0.02 | 0.44 | 0.51 | 0.00 | 0.04 | 0.02 | 0.04 | 0.04 | 4.8 |
| `c01_size_lidarlbl` | 4.59 | 18.40 | 28.40 | 38.22 | 27.21 | 4.48 | 18.17 | 5.19 | 21.98 | 54.7 |
| `c02b_roadmap` | 4.63 | 19.95 | 29.59 | 40.76 | 29.10 | 4.53 | 19.73 | 5.34 | 23.62 | 58.0 |
| `c02bc_roadshared` | 5.10 | 19.46 | 30.17 | 41.34 | 30.06 | 4.99 | 19.20 | 6.34 | 22.95 | 59.8 |
| `c03a_map_faces` | 6.23 | 15.90 | 32.33 | 44.01 | 28.30 | 6.48 | 15.68 | 7.76 | 19.03 | 56.3 |
| `c07_edges` | 5.06 | 18.31 | 30.72 | 38.37 | 27.67 | 4.93 | 18.08 | 5.82 | 21.79 | 55.2 |
| `c03aa_cal_map` | 7.29 | 21.67 | 30.29 | 41.45 | 31.22 | 7.16 | 21.41 | 8.15 | 25.41 | 59.8 |
| `c03ab_cal_faces` | 6.83 | 16.87 | 32.45 | 44.08 | 28.92 | 6.71 | 16.65 | 7.88 | 19.23 | 56.2 |
| `c03aad_calA` | 5.49 | 19.67 | 31.83 | 49.80 | 33.37 | 5.74 | 19.38 | 6.74 | 22.37 | 63.4 |
| `c03aae_calB` | 5.96 | 19.67 | 31.81 | 49.80 | 33.59 | 5.86 | 19.38 | 6.75 | 23.32 | 63.4 |
| `c03aah_roadgrow` | 5.42 | 19.30 | 31.41 | 49.65 | 33.30 | 5.31 | 19.01 | 6.67 | 22.78 | 63.3 |
| `c03aai_track` | 10.74 | 23.61 | 41.70 | 52.19 | 41.48 | 10.53 | 23.27 | 12.96 | 26.51 | 66.2 |
| `f01_parked_T` | 10.73 | 23.61 | 41.70 | 52.19 | 41.48 | 10.52 | 23.27 | 12.95 | 26.51 | 66.2 |
| `f03_heavy` | 5.38 | 18.74 | 30.80 | 53.50 | 33.92 | 5.28 | 18.48 | 6.69 | 22.90 | 64.0 |
| `f03_heavy_T` | 10.34 | 21.74 | 41.58 | 57.81 | 42.23 | 10.18 | 21.45 | 12.99 | 27.26 | 66.7 |
| `f02a_still_T` | 14.00 | 27.55 | 44.52 | 54.94 | 41.48 | 13.74 | 27.15 | 16.03 | 31.63 | 66.2 |
| `f02b_v3` | 15.66 | 27.03 | 35.26 | 49.27 | 34.31 | 15.46 | 27.71 | 18.11 | 32.39 | 62.5 |
| `f02b_v3_track` | 19.44 | 33.10 | 45.21 | 57.67 | 40.77 | 19.18 | 32.70 | 22.32 | 37.92 | 65.3 |
| `f02bz_v3_track` | 19.44 | 31.57 | 44.02 | 57.50 | 40.77 | 19.19 | 32.28 | 22.25 | 37.51 | 65.3 |
| `f02c_v3_nohead` | 11.15 | 28.25 | 35.23 | 46.20 | 34.58 | 10.98 | 27.88 | 13.16 | 33.63 | 62.8 |
| `f02c_v3_nohead_track` | 14.19 | 31.42 | 40.29 | 57.80 | 41.04 | 13.97 | 31.03 | 16.69 | 35.98 | 65.6 |
| `f02d_v3_causal` | 9.30 | 23.16 | 43.90 | 54.02 | 39.42 | 9.10 | 22.77 | 10.63 | 27.20 | 62.7 |
| `f02d_v3_delay05` | 11.13 | 23.50 | 43.62 | 56.44 | 40.56 | 10.93 | 24.09 | 13.12 | 27.65 | 65.2 |
| `f03b_causal` | 8.20 | 19.33 | 39.55 | 52.64 | 39.53 | 8.52 | 19.64 | 9.80 | 22.85 | 63.4 |
| `f03b_delay05` | 10.53 | 22.55 | 41.68 | 54.18 | 41.31 | 10.32 | 22.21 | 12.02 | 25.55 | 65.7 |

### By recording: s03 (sunny day) and s04 (rainy night)

| run | s03 3D@.5 | BEV@.5 | CD-AP | recall 1 FP | s04 3D@.5 | BEV@.5 | CD-AP | recall 1 FP |
|---|---|---|---|---|---|---|---|---|
| `a0_baseline` | 1.89 | 3.81 | 8.77 | - | 0.00 | 0.00 | 0.00 | - |
| `a1_v5_stored` | 1.75 | 16.90 | 29.76 | - | 9.62 | 27.52 | 14.30 | - |
| `a2_v5_refit` | 1.75 | 16.90 | 29.76 | - | 9.62 | 27.52 | 14.30 | - |
| `r0_baseline` | 1.89 | 3.81 | 8.77 | 26.9 | 0.00 | 0.00 | 0.00 | 5.2 |
| `r1_v5` | 1.75 | 16.90 | 29.76 | 50.0 | 9.62 | 27.52 | 14.30 | 31.0 |
| `c00_v5_lidar_only` | 1.80 | 17.24 | 27.48 | 50.0 | 9.62 | 27.73 | 13.20 | 30.0 |
| `c00_v5_mono_only` | 0.04 | 0.01 | 0.00 | 4.4 | 0.00 | 0.17 | 0.00 | 1.1 |
| `c01_size_lidarlbl` | 4.39 | 17.44 | 29.90 | 49.8 | 4.91 | 29.16 | 14.63 | 31.0 |
| `c02b_roadmap` | 4.67 | 18.61 | 31.79 | 57.2 | 2.35 | 39.66 | 16.00 | 34.3 |
| `c02bc_roadshared` | 4.74 | 19.75 | 33.20 | 58.2 | 11.10 | 20.36 | 14.61 | 34.5 |
| `c03a_map_faces` | 5.32 | 14.98 | 30.83 | 51.1 | 24.59 | 31.84 | 16.08 | 34.5 |
| `c07_edges` | 5.02 | 17.41 | 30.35 | 50.6 | 4.30 | 25.03 | 14.60 | 31.0 |
| `c03aa_cal_map` | 4.74 | 19.75 | 33.20 | 58.2 | 40.24 | 47.09 | 22.67 | 34.9 |
| `c03ab_cal_faces` | 5.32 | 14.98 | 30.83 | 51.1 | 28.71 | 37.15 | 20.13 | 34.9 |
| `c03aad_calA` | 3.91 | 16.88 | 35.63 | 64.3 | 40.24 | 47.09 | 22.67 | 34.9 |
| `c03aae_calB` | 3.91 | 16.88 | 35.63 | 64.3 | 42.80 | 49.36 | 25.59 | 34.9 |
| `c03aah_roadgrow` | 3.86 | 16.34 | 35.58 | 63.8 | 37.95 | 47.09 | 22.67 | 34.9 |
| `c03aai_track` | 7.96 | 19.82 | 44.09 | 70.5 | 43.61 | 49.00 | 26.09 | 35.2 |
| `f01_parked_T` | 7.96 | 19.82 | 44.09 | 70.5 | 43.61 | 49.00 | 26.09 | 35.2 |
| `f03_heavy` | 3.58 | 15.90 | 36.25 | 63.3 | 34.54 | 44.30 | 22.67 | 34.9 |
| `f03_heavy_T` | 7.31 | 18.11 | 44.93 | 68.1 | 42.80 | 49.95 | 26.11 | 35.2 |
| `f02a_still_T` | 16.03 | 31.93 | 44.09 | 70.5 | 4.44 | 7.08 | 26.09 | 35.2 |
| `f02b_v3` | 13.31 | 24.98 | 36.70 | 61.0 | 40.61 | 46.76 | 22.21 | 34.6 |
| `f02b_v3_track` | 15.73 | 30.01 | 43.70 | 69.6 | 46.28 | 49.61 | 22.89 | 35.0 |
| `f02bz_v3_track` | 15.70 | 28.73 | 43.70 | 69.6 | 46.46 | 49.61 | 22.89 | 35.0 |
| `f02c_v3_nohead` | 9.36 | 27.57 | 37.26 | 62.2 | 36.51 | 43.14 | 22.15 | 34.8 |
| `f02c_v3_nohead_track` | 10.67 | 28.73 | 44.27 | 69.6 | 45.21 | 49.79 | 23.19 | 35.2 |
| `f02d_v3_causal` | 6.54 | 19.87 | 42.55 | 66.3 | 39.01 | 46.79 | 22.04 | 35.0 |
| `f02d_v3_delay05` | 7.89 | 20.71 | 43.66 | 69.0 | 44.00 | 49.88 | 22.89 | 35.0 |
| `f03b_causal` | 6.27 | 16.42 | 42.39 | 66.8 | 42.77 | 49.31 | 24.95 | 35.1 |
| `f03b_delay05` | 7.82 | 19.51 | 44.22 | 69.4 | 43.67 | 49.42 | 25.77 | 35.0 |

## Run log

### `a0_baseline`

- **Started** 2026-12-22 14:24:30 (board clock); code `e60bce6e2a6c`; output `9e4826536110`
- **Expected, written before the score:** reproduce BEV 3.69 / CD 6.45 / 3D 1.83
- **Verdict:** Control. Reproduces the published 1.83 / 3.69 / 6.45 exactly.
- **Commands:**

```
score a0_baseline $BASE --start 540 --classes 3
```

### `a1_v5_stored`

- **Started** 2026-12-22 14:25:49 (board clock); code `e60bce6e2a6c`; output `464483286f4c`
- **Expected, written before the score:** reproduce BEV 17.87 / CD 27.21 / 3D 1.95 from the stored pickle
- **Verdict:** Control. Reproduces v5's 1.95 / 17.87 / 27.21 exactly from the stored output.
- **Commands:**

```
score a1_v5_stored $T/yolo5_mono.pkl
```

### `a2_v5_refit`

- **Started** 2026-12-22 14:27:11 (board clock); code `e60bce6e2a6c`; output `c1621f0a04e6`
- **Expected, written before the score:** refit v5 from cached YOLO boxes: identical boxes, identical scores
- **Verdict:** Control. The original script (identical to commit f600160 by hash), rerun from the cached 2D boxes, gives the same scores.
- **Commands:**

```
run python3 $R/godeye/label_free_teacher.py $CFG $BASE --start 540 --yolo $Y --mode teacher --yaw-offset-deg 0 --fit2d --size $T/size_srcLWH.json --mono --out $O/a2_v5_refit.pkl
score a2_v5_refit $O/a2_v5_refit.pkl
```

### `r0_baseline`

- **Started** 2026-12-22 14:40:03 (board clock); code `ac3b32d63657`; output `9e4826536110`
- **Expected, written before the score:** same numbers as a0 and a1 in every old column; new car-only columns differ
- **Verdict:** Control, rescored with the car-only columns. All earlier columns unchanged.
- **Commands:**

```
run python3 $X/test_exp.py
score r0_baseline $BASE --start 540 --classes 3
score r1_v5 $T/yolo5_mono.pkl
```

### `r1_v5`

- **Started** 2026-12-22 14:40:03 (board clock); code `ac3b32d63657`; output `464483286f4c`
- **Expected, written before the score:** same numbers as a0 and a1 in every old column; new car-only columns differ
- **Verdict:** Control, rescored with the car-only columns. All earlier columns unchanged.
- **Commands:**

```
run python3 $X/test_exp.py
score r0_baseline $BASE --start 540 --classes 3
score r1_v5 $T/yolo5_mono.pkl
```

### `c00_v5_lidar_only`

- **Started** 2026-12-22 14:42:25 (board clock); code `c2215be189f1`; output `94d95a6c97e8`
- **Expected, written before the score:** new pipeline with no options equals v5 on all 1620 frames; the +0.35 m offset sits mainly in ground-plane boxes
- **Verdict:** Diagnostic. v5's 4,260 LiDAR-fitted boxes alone. The expectation was wrong: the offset away from the sensor (+0.34 m) is in these boxes, not mainly in the ground-plane ones.
- **Commands:**

```
run python3 $X/propose.py $CFG --yolo $Y --size $T/size_srcLWH.json --out $O/v5.props
run python3 $X/assemble.py $O/v5.props --base $BASE --out $O/c00_v5.pkl && run python3 $X/same.py $O/c00_v5.pkl $T/yolo5_mono.pkl --n 1620
run python3 $X/assemble.py $O/v5.props --base $BASE --only lidar --out $O/c00_lidar.pkl && score c00_v5_lidar_only $O/c00_lidar.pkl
run python3 $X/assemble.py $O/v5.props --base $BASE --only mono --mono-weight 1 --out $O/c00_mono.pkl && score c00_v5_mono_only $O/c00_mono.pkl
```

### `c00_v5_mono_only`

- **Started** 2026-12-22 14:42:25 (board clock); code `c2215be189f1`; output `7a50df53fe86`
- **Expected, written before the score:** new pipeline with no options equals v5 on all 1620 frames; the +0.35 m offset sits mainly in ground-plane boxes
- **Verdict:** Diagnostic. v5's 3,702 ground-plane boxes alone match about 5% of cars, so nearly all are false positives.
- **Commands:**

```
run python3 $X/propose.py $CFG --yolo $Y --size $T/size_srcLWH.json --out $O/v5.props
run python3 $X/assemble.py $O/v5.props --base $BASE --out $O/c00_v5.pkl && run python3 $X/same.py $O/c00_v5.pkl $T/yolo5_mono.pkl --n 1620
run python3 $X/assemble.py $O/v5.props --base $BASE --only lidar --out $O/c00_lidar.pkl && score c00_v5_lidar_only $O/c00_lidar.pkl
run python3 $X/assemble.py $O/v5.props --base $BASE --only mono --mono-weight 1 --out $O/c00_mono.pkl && score c00_v5_mono_only $O/c00_mono.pkl
```

### `c01_size_lidarlbl`

- **Started** 2026-12-22 14:46:38 (board clock); code `47bdacce2c31`; output `5710cfb813dd`
- **Expected, written before the score:** DAIR LiDAR-frame size prior: 3D@0.5 up clearly (taller, wider), BEV up a few, CD up slightly
- **Verdict:** **Kept.** One change: the size prior moves from 4.25 x 1.70 x 1.40 m to the medians of DAIR's LiDAR-frame training labels, 4.26 x 1.87 x 1.55 m. Both are source labels. Caveat: we already knew the target medians are closer to the second set, so the choice is label-informed although the values are not. Independent support: DAIR's camera labels include cars 1.05 m wide and 0.61 m tall at the 1st percentile, while the LiDAR-frame set starts at 1.65 m and 1.33 m, and production cars are rarely 1.35 m tall.
- **Commands:**

```
run python3 $X/propose.py $CFG --yolo $Y --size $O/size_virtuallidar.json --out $O/c01_size_lidarlbl.props  && run python3 $X/assemble.py $O/c01_size_lidarlbl.props --base $BASE --out $O/c01_size_lidarlbl.pkl  && score c01_size_lidarlbl $O/c01_size_lidarlbl.pkl
```

### `c02b_roadmap`

- **Started** 2026-12-22 14:54:44 (board clock); code `cbfe2c3f9871`; output `588874b15fd4`
- **Expected, written before the score:** vs c01. OFFLINE. One pooled road map per recording: single-sweep ground is low by day and high at night; bottoms fall in place both ways, 3D +3 to +6
- **Verdict:** Superseded by `c02bc`. OFFLINE. One road map per recording. BEV and CD-AP rise; night 3D falls because the wet road returns few points and the s04 map rides 0.11 to 0.19 m above the same road mapped on a dry day.
- **Commands:**

```
run python3 $X/roadmap.py $CFG --out $O/road.pkl
run python3 $X/propose.py $CFG --yolo $Y --size $O/size_virtuallidar.json --roadmap $O/road.pkl --out $O/c02b_roadmap.props && run python3 $X/assemble.py $O/c02b_roadmap.props --base $BASE --out $O/c02b_roadmap.pkl && score c02b_roadmap $O/c02b_roadmap.pkl
```

### `c02bc_roadshared`

- **Started** 2026-12-22 14:58:09 (board clock); code `7327c4dc0419`; output `9aea25921e6a`
- **Expected, written before the score:** vs c01. One smooth dry-day road map for all recordings, if the pose check passes; causal for s04, offline for s03. Night bottoms drop: s04 3D up clearly; day as c02b
- **Verdict:** **Kept.** One smooth road surface mapped from s03 (dry day) and used for every recording: causal for s04, which was recorded 19 days later, OFFLINE for s03. A pose check on fixed structures shows that the LiDAR moved by at most 1.2 cm at road level between the two. CD-AP +2.86 over `c01`, 95% interval [+1.53, +4.27] at 5 s blocks and above zero at 2, 5 and 10 s. Night strict 3D recovers from 2.35 to 11.10.
- **Commands:**

```
run python3 $X/test_exp.py
run python3 $X/roadmap.py $CFG --share s03 --out $O/road_s03.pkl
run python3 $X/propose.py $CFG --yolo $Y --size $O/size_virtuallidar.json --roadmap $O/road_s03.pkl --out $O/c02bc.props && run python3 $X/assemble.py $O/c02bc.props --base $BASE --out $O/c02bc_roadshared.pkl && score c02bc_roadshared $O/c02bc_roadshared.pkl
```

### `c03a_map_faces`

- **Started** 2026-12-22 15:01:39 (board clock); code `7327c4dc0419`; output `a094c7395d98`
- **Expected, written before the score:** vs c02bc and c03. Shared road map and visible sides together: gains add, 3D near 10
- **Verdict:** **Dropped.** Forcing the sensor-facing sides through the points costs BEV 3.57 [-6.42, -0.58] and CD-AP 1.76 [-3.30, -0.29] against `c02bc`; its strict 3D gain of 1.12 is not shown [-0.88, +4.23]. Likely cause: v5 crops 8% off the 2D box, and from a mast the bottom of that box is the car's near side, so the returns that should fix the distance were already gone.
- **Commands:**

```
run python3 $X/propose.py $CFG --yolo $Y --size $O/size_virtuallidar.json --roadmap $O/road_s03.pkl --faces --out $O/c03a_map_faces.props && run python3 $X/assemble.py $O/c03a_map_faces.props --base $BASE --out $O/c03a_map_faces.pkl  && score c03a_map_faces $O/c03a_map_faces.pkl
```

### `c07_edges`

- **Started** 2026-12-22 15:04:49 (board clock); code `7327c4dc0419`; output `3c1d478f129c`
- **Expected, written before the score:** vs c01. Cuboid-to-2D-box offsets from source images, LiDAR-frame labels. Camera labels had given a smaller cuboid; expect a taller one now, and boxes nearer the sensor
- **Verdict:** Old `c01` base. CD-AP +0.46 [+0.06, +0.98] is under the 1-point bar, and neither BEV (-0.09) nor strict 3D (+0.46 [-0.56, +2.12]) is shown. Retested on the corrected base as `c03ae` and `c03af`. A first measurement with DAIR camera labels had the opposite sign, because those labels are about 0.2 m too short; this run uses the LiDAR-frame labels.
- **Commands:**

```
run "cd $R/godeye/exp/weights && python3 $X/source_edges.py $R/bevfusion/configs/V2X-I/det/centerhead/lssfpn/camera+pointpillar/resnet34/default.yaml --weights $R/godeye/weights/yolo11m.pt --out $O/edges_lidar_m640.json"
run python3 $X/propose.py $CFG --yolo $Y --size $O/size_virtuallidar.json --edges $O/edges_lidar_m640.json --out $O/c07_edges.props && run python3 $X/assemble.py $O/c07_edges.props --base $BASE --out $O/c07_edges.pkl && score c07_edges $O/c07_edges.pkl
```

### `c03aa_cal_map`

- **Started** 2026-12-22 15:08:11 (board clock); code `5f45478bb0dc`; output `f2d98aa099d0`
- **Expected, written before the score:** vs c02bc. Night camera calibration corrected from images alone. Only s04 may change; night BEV, 3D and recall up. New base for later runs
- **Verdict:** **Kept; new base.** The night recording's shipped camera calibration is wrong by about 6% in scale. The correction comes from images alone (`exp/calibration/README.md`). Day results are identical, as they must be. Against `c02bc`: strict 3D +2.19 [+0.42, +3.30], BEV +2.21 [+0.43, +4.39], CD-AP +1.16 [+0.43, +1.97]. Against v5: +5.34 [+3.28, +7.17], +3.80 [+1.78, +6.09], +4.01 [+2.48, +5.81]. All are above zero at 2, 5 and 10 s blocks. The night figures rest on the same 4 of 10 cars that v5 finds, mostly one parked car, so they show better placement, not better night detection.
- **Commands:**

```
run python3 $X/propose.py $CFG --yolo $Y --size $O/size_virtuallidar.json --roadmap $O/road_s03.pkl --calib $R/godeye/exp/calib_s04.json  --out $O/c03aa.props
run python3 $X/assemble.py $O/c03aa.props --base $BASE  --out $O/c03aa_cal_map.pkl && score c03aa_cal_map $O/c03aa_cal_map.pkl
```

### `c03ab_cal_faces`

- **Started** 2026-12-22 15:10:57 (board clock); code `a0110ab3d0b5`; output `123491788741`
- **Expected, written before the score:** vs c03a. Same correction with visible sides: only s04 may change
- **Verdict:** **Dropped**, for the record only: visible sides on the corrected base lose BEV and CD-AP by day exactly as in `c03a`.
- **Commands:**

```
run python3 $X/propose.py $CFG --yolo $Y --size $O/size_virtuallidar.json --roadmap $O/road_s03.pkl --calib $R/godeye/exp/calib_s04.json --faces --out $O/c03ab.props
run python3 $X/assemble.py $O/c03ab.props --base $BASE  --out $O/c03ab_cal_faces.pkl && score c03ab_cal_faces $O/c03ab_cal_faces.pkl
```

### `c03aad_calA`

- **Started** 2026-12-22 15:15:45 (board clock); code `fd58fc7f6824`; output `4a99ba266860`
- **Expected, written before the score:** vs c03aa. Arm A, the main one: day calibration refitted from road paint without labels, night as in c03aa. The +0.37 m offset shrinks by day; day 3D, BEV and CD up by 2 or more; night unchanged
- **Verdict:** **Kept as the base, but not as a 3D gain.** Day calibration refitted from road paint, without labels; arm A was named the main arm before scoring. Against `c03aa`: CD-AP +2.15 [+0.90, +4.09] holds at 2, 5 and 10 s blocks; BEV@0.25 and recall rise. Strict 3D -1.81 [-3.16, +1.39] and BEV@0.5 -2.00 [-4.34, +0.32] are not shown at 5 s; at 2 s the BEV loss is shown. Dropping a calibration fix because of its 3D score would be selecting on labels. The budget on it points to heading and to holes in the road map as what blocks overlap.
- **Commands:**

```
run python3 $X/propose.py $CFG --yolo $Y --size $O/size_virtuallidar.json --roadmap $O/road_s03.pkl --calib $R/godeye/exp/calib_A.json --out $O/c03aad.props
run python3 $X/assemble.py $O/c03aad.props --base $BASE  --out $O/c03aad_calA.pkl && score c03aad_calA $O/c03aad_calA.pkl
```

### `c03aae_calB`

- **Started** 2026-12-22 15:17:49 (board clock); code `fd58fc7f6824`; output `cb37b2e1211c`
- **Expected, written before the score:** vs c03aad. Arm B: same day values with the combined night values. Only night may differ; reported beside A, not chosen by score
- **Verdict:** Reported beside arm A, not chosen by score. Only night differs.
- **Commands:**

```
run python3 $X/propose.py $CFG --yolo $Y --size $O/size_virtuallidar.json --roadmap $O/road_s03.pkl --calib $R/godeye/exp/calib_B.json --out $O/c03aae.props
run python3 $X/assemble.py $O/c03aae.props --base $BASE  --out $O/c03aae_calB.pkl && score c03aae_calB $O/c03aae_calB.pkl
```

### `c03aah_roadgrow`

- **Started** 2026-12-22 15:22:23 (board clock); code `4f94de2ba4e8`; output `adfce8809c35`
- **Expected, written before the score:** vs c03aad. Same map grown past its holes: 7% of day boxes had no road cell and sat about 1.4 m too low. 3D +1 to +3 by day, CD up a little, night unchanged
- **Verdict:** **Kept, score-neutral.** 7% of day boxes had no road cell within 5 m and sat about 1.4 m too low; growing the map along the road's slope fixes that. It is a label-free correction and is kept for that reason, not for its score. The expected gain of 1 to 3 points did not appear.
- **Commands:**

```
run python3 $X/test_exp.py
run python3 $X/roadmap.py $CFG --share s03 --out $O/road_s03b.pkl
run python3 $X/propose.py $CFG --yolo $Y --size $O/size_virtuallidar.json --roadmap $O/road_s03b.pkl --calib $R/godeye/exp/calib_A.json  --out $O/c03aah.props
run python3 $X/assemble.py $O/c03aah.props --base $BASE  --out $O/c03aah_roadgrow.pkl && score c03aah_roadgrow $O/c03aah_roadgrow.pkl
```

### `c03aai_track`

- **Started** 2026-12-22 15:25:13 (board clock); code `6a45f8126dce`; output `e400542e950f`
- **Expected, written before the score:** vs c03aah. OFFLINE. Smoothing, one size per track, heading from motion, gaps up to 0.35 s: heading error falls from 11 degrees; BEV and 3D +4
- **Verdict:** **Kept. OFFLINE** (uses later frames). Tracks smooth the position, share one size, take heading from motion, and fill gaps up to 0.35 s (245 boxes). Against `c03aah`: strict 3D +5.32 [+1.73, +8.97] and CD-AP +8.18 [+5.85, +10.32] hold at 2, 5 and 10 s blocks. BEV +4.31 is shown at 2 s only, so it is not shown. Median heading error falls from 11.2 to 6.2 degrees. Distinct cars found: 43 of 62 by day against 42, and the same 4 of 10 at night, so this places and ranks known cars better and hardly finds new ones.
- **Commands:**

```
run python3 $X/assemble.py $O/c03aah.props --base $BASE --track --out $O/c03aai_track.pkl && score c03aai_track $O/c03aai_track.pkl
```

### `f01_parked_T`

- **Started** 2026-12-22 15:26:19 (board clock); code `6a45f8126dce`; output `05ea3067a8b2`
- **Expected, written before the score:** OFFLINE rows end in _T: tracking, motion heading, piled-up heading for still cars. vs c03aai. Still cars get their heading from all their returns: heading error falls further, BEV and 3D +2
- **Verdict:** Superseded by `f02a`. OFFLINE. No change from `c03aai`: the never-moved test used peak speed, which position noise breaks, so only 16 tracks and 268 boxes qualified.
- **Commands:**

```
run python3 $X/parked.py $CFG $O/c03aah.props --out $O/c03aah.parked && run python3 $X/assemble.py $O/c03aah.props --base $BASE --track --parked $O/c03aah.parked  --out $O/f01_parked_T.pkl && score f01_parked_T $O/f01_parked_T.pkl
```

### `f03_heavy`

- **Started** 2026-12-22 15:27:58 (board clock); code `6a45f8126dce`; output `0d25b9ea40df`
- **Expected, written before the score:** OFFLINE rows end in _T: tracking, motion heading, piled-up heading for still cars. vs c03aah and f01. Trucks and buses with source sizes: merged 3D and BEV up several points, cars-only flat
- **Verdict:** Not kept so far. Trucks and buses add 999 boxes with source sizes; BEV@0.25 rises from 49.65 to 53.50, but BEV@0.5 (18.74 against 19.30) and strict 3D (5.38 against 5.42) do not. No interval has been computed. The expected gain of several points did not appear.
- **Commands:**

```
run python3 $X/propose.py $CFG --yolo $Y --size $O/size_virtuallidar.json --roadmap $O/road_s03b.pkl --calib $R/godeye/exp/calib_A.json --heavy $O/types_virtuallidar.json --out $O/f03_heavyp.props
run python3 $X/assemble.py $O/f03_heavyp.props --base $BASE  --out $O/f03_heavy.pkl && score f03_heavy $O/f03_heavy.pkl
run python3 $X/parked.py $CFG $O/f03_heavyp.props --out $O/f03_heavyp.parked && run python3 $X/assemble.py $O/f03_heavyp.props --base $BASE --track --parked $O/f03_heavyp.parked  --out $O/f03_heavy_T.pkl && score f03_heavy_T $O/f03_heavy_T.pkl
```

### `f03_heavy_T`

- **Started** 2026-12-22 15:27:58 (board clock); code `6a45f8126dce`; output `c450b4112333`
- **Expected, written before the score:** OFFLINE rows end in _T: tracking, motion heading, piled-up heading for still cars. vs c03aah and f01. Trucks and buses with source sizes: merged 3D and BEV up several points, cars-only flat
- **Verdict:** Not kept. OFFLINE. Against tracking alone (`c03aai`) nothing is shown at 5 s blocks: CD-AP +0.75 [-0.07, +1.68], BEV -1.87 [-3.19, +0.35], strict 3D -0.39 [-1.71, +0.17]. BEV@0.25 rises from 52.19 to 57.81, so heavy vehicles are found but not placed well enough to pass IoU 0.5.
- **Commands:**

```
run python3 $X/propose.py $CFG --yolo $Y --size $O/size_virtuallidar.json --roadmap $O/road_s03b.pkl --calib $R/godeye/exp/calib_A.json --heavy $O/types_virtuallidar.json --out $O/f03_heavyp.props
run python3 $X/assemble.py $O/f03_heavyp.props --base $BASE  --out $O/f03_heavy.pkl && score f03_heavy $O/f03_heavy.pkl
run python3 $X/parked.py $CFG $O/f03_heavyp.props --out $O/f03_heavyp.parked && run python3 $X/assemble.py $O/f03_heavyp.props --base $BASE --track --parked $O/f03_heavyp.parked  --out $O/f03_heavy_T.pkl && score f03_heavy_T $O/f03_heavy_T.pkl
```

### `f02a_still_T`

- **Started** 2026-12-22 15:32:48 (board clock); code `fa72d4c2d44b`; output `94b4b4dc3755`
- **Expected, written before the score:** OFFLINE rows end in _T: tracking, motion heading, piled-up heading for still cars. vs f01 and c03aai. A car that stays within 1.5 m never drove, so noise no longer gives it a motion heading, and more parked cars use their piled-up outline: heading error falls, 3D and BEV +1 to +3. Reference for all later rows
- **Verdict:** **Not kept as it stands; superseded by `f02d`.** OFFLINE. A car that stays within 1.5 m gets its heading from all its piled-up returns. Point scores jump (strict 3D 14.00, BEV 27.55; day 3D 7.96 to 16.03), but the gain over `c03aai` is not shown: 3D +3.26 [-2.01, +7.07], BEV +3.94 [-2.02, +11.08] at 5 s blocks, because it rests on a few parked cars. CD-AP cannot change. Night 3D falls from 43.61 to 4.44: the pile of the one long-parked night car measures 4.79 x 3.89 m, wider than any car, so it holds a neighbour's returns.
- **Commands:**

```
run python3 $X/test_exp.py
run python3 $X/parked.py $CFG $O/c03aah.props --out $O/c03aah.parked && run python3 $X/assemble.py $O/c03aah.props --base $BASE --track --parked $O/c03aah.parked  --out $O/f02a_still_T.pkl && score f02a_still_T $O/f02a_still_T.pkl
```

### `f02b_v3`

- **Started** 2026-12-22 15:34:12 (board clock); code `fa72d4c2d44b`; output `99b7ecb2db2b`
- **Expected, written before the score:** vs c03aah and c03aai. The position study's fit V3: near LiDAR sides set distance, the image sets the rest, headings from unlabeled motion (OFFLINE). Unlike the dropped c03a it runs on corrected calibration, weighs each cue by its source-measured noise, and lets a missed side count for little. 3D +5 per frame; with tracking above 10.74
- **Verdict:** **Kept, pending the one-vehicle check.** The box fit V3 (`fusefit.py`, from the position study): the sides that LiDAR sees set the distance, the image sets the rest, each weighted by noise measured on source data, with likely headings from unlabeled motion. The headings are OFFLINE; the rest is per frame, on a road map pooled over s03. Against `c03aah`: strict 3D +10.24 [+7.04, +13.69] and BEV +7.73 [+5.40, +12.10] at 5 s blocks, both also above zero at 10 s; CD-AP +1.01 [-0.66, +1.99] is not shown. Day 3D rises from 3.86 to 13.31; night 3D is 40.61 against 37.95. It was worth another try after `c03a` because the calibration is now corrected, each cue is weighted, and a missed side costs little.
- **Commands:**

```
run python3 $X/fusefit.py
run python3 $X/test_exp.py
run python3 $X/headings.py $O/c03aah.props --out $O/heads.pkl
run python3 $X/propose.py $CFG --yolo $Y --size $O/size_virtuallidar.json --roadmap $O/road_s03b.pkl --calib $R/godeye/exp/calib_A.json --fuse --heads $O/heads.pkl --limit 40 --out $O/f02b_smoke.props
run python3 $X/propose.py $CFG --yolo $Y --size $O/size_virtuallidar.json --roadmap $O/road_s03b.pkl --calib $R/godeye/exp/calib_A.json --fuse --heads $O/heads.pkl --out $O/f02b.props
run python3 $X/assemble.py $O/f02b.props --base $BASE  --out $O/f02b_v3.pkl && score f02b_v3 $O/f02b_v3.pkl
run python3 $X/assemble.py $O/f02b.props --base $BASE --track --out $O/f02b_v3_track.pkl && score f02b_v3_track $O/f02b_v3_track.pkl
run python3 $X/budget.py $CFG $O/f02b_v3_track.pkl --base $BASE --work $O/work --out $O/budget_v3_track.json
```

### `f02b_v3_track`

- **Started** 2026-12-22 15:34:12 (board clock); code `fa72d4c2d44b`; output `268349a40fb3`
- **Expected, written before the score:** vs c03aah and c03aai. The position study's fit V3: near LiDAR sides set distance, the image sets the rest, headings from unlabeled motion (OFFLINE). Unlike the dropped c03a it runs on corrected calibration, weighs each cue by its source-measured noise, and lets a missed side count for little. 3D +5 per frame; with tracking above 10.74
- **Verdict:** OFFLINE. Same fit with a tracker that also denies parked cars a motion heading. Replaced by `f02bz`, which uses `c03aai`'s tracker unchanged.
- **Commands:**

```
run python3 $X/fusefit.py
run python3 $X/test_exp.py
run python3 $X/headings.py $O/c03aah.props --out $O/heads.pkl
run python3 $X/propose.py $CFG --yolo $Y --size $O/size_virtuallidar.json --roadmap $O/road_s03b.pkl --calib $R/godeye/exp/calib_A.json --fuse --heads $O/heads.pkl --limit 40 --out $O/f02b_smoke.props
run python3 $X/propose.py $CFG --yolo $Y --size $O/size_virtuallidar.json --roadmap $O/road_s03b.pkl --calib $R/godeye/exp/calib_A.json --fuse --heads $O/heads.pkl --out $O/f02b.props
run python3 $X/assemble.py $O/f02b.props --base $BASE  --out $O/f02b_v3.pkl && score f02b_v3 $O/f02b_v3.pkl
run python3 $X/assemble.py $O/f02b.props --base $BASE --track --out $O/f02b_v3_track.pkl && score f02b_v3_track $O/f02b_v3_track.pkl
run python3 $X/budget.py $CFG $O/f02b_v3_track.pkl --base $BASE --work $O/work --out $O/budget_v3_track.json
```

### `f02bz_v3_track`

- **Started** 2026-12-22 15:38:54 (board clock); code `bf43b4ffd7cf`; output `e9e460b345dd`
- **Expected, written before the score:** vs c03aai and f02b. V3 fit with exactly c03aai's tracker: strict 3D above 10.74. Then budget on it
- **Verdict:** **Best row. OFFLINE.** The V3 fit with exactly `c03aai`'s tracker. Against `c03aai`: strict 3D +8.71 [+3.83, +12.28] and BEV +7.96 [+3.52, +14.94] at 5 s blocks, both also above zero at 10 s; CD-AP -0.71 [-2.96, +1.16] is not shown. Against v5: +17.49 [+10.53, +24.25], +13.70 [+8.51, +20.67], +13.56 [+10.60, +16.65]. It finds 42 of 62 day cars and 4 of 10 night cars, the same as v5, so the gain is placement and ranking, not new cars. The one-vehicle check on this row is still to be done. Not usable on a live roadside unit as it stands: tracking and headings use later frames.
- **Commands:**

```
run python3 $X/assemble.py $O/f02b.props --base $BASE --track --out $O/f02bz_v3_track.pkl && score f02bz_v3_track $O/f02bz_v3_track.pkl
run python3 $X/budget.py $CFG $O/f02bz_v3_track.pkl --base $BASE --work $O/work --out $O/budget_f02bz.json
```

### `f02c_v3_nohead`

- **Started** 2026-12-22 15:40:16 (board clock); code `bf43b4ffd7cf`; output `7c1292b3e462`
- **Expected, written before the score:** vs f02b. The same fit with no heading prior, so nothing in the fit is offline: shows what the headings add
- **Verdict:** **Kept as the per-frame row without look-ahead in the fit.** V3 with no heading prior; only the road map is pooled over s03 (offline by day, causal at night). Against `c03aah` at 5 s blocks: strict 3D +5.73 [+3.46, +7.88], BEV +8.95 [+5.16, +14.25], CD-AP +1.28 [+0.26, +2.13]. By point score, the offline headings of `f02b` add 4.5 points of strict 3D and nothing to BEV; that difference has no interval yet.
- **Commands:**

```
run python3 $X/propose.py $CFG --yolo $Y --size $O/size_virtuallidar.json --roadmap $O/road_s03b.pkl --calib $R/godeye/exp/calib_A.json --fuse --out $O/f02c.props
run python3 $X/assemble.py $O/f02c.props --base $BASE  --out $O/f02c_v3_nohead.pkl && score f02c_v3_nohead $O/f02c_v3_nohead.pkl
run python3 $X/assemble.py $O/f02c.props --base $BASE --track --out $O/f02c_v3_nohead_track.pkl && score f02c_v3_nohead_track $O/f02c_v3_nohead_track.pkl
```

### `f02c_v3_nohead_track`

- **Started** 2026-12-22 15:40:16 (board clock); code `bf43b4ffd7cf`; output `c3b6d20725ef`
- **Expected, written before the score:** vs f02b. The same fit with no heading prior, so nothing in the fit is offline: shows what the headings add
- **Verdict:** OFFLINE through tracking only. Strict 3D is 5.25 points below `f02bz` and BEV and CD-AP are level, so the headings matter for strict 3D even with tracking. No interval has been computed.
- **Commands:**

```
run python3 $X/propose.py $CFG --yolo $Y --size $O/size_virtuallidar.json --roadmap $O/road_s03b.pkl --calib $R/godeye/exp/calib_A.json --fuse --out $O/f02c.props
run python3 $X/assemble.py $O/f02c.props --base $BASE  --out $O/f02c_v3_nohead.pkl && score f02c_v3_nohead $O/f02c_v3_nohead.pkl
run python3 $X/assemble.py $O/f02c.props --base $BASE --track --out $O/f02c_v3_nohead_track.pkl && score f02c_v3_nohead_track $O/f02c_v3_nohead_track.pkl
```

### `f02d_v3_causal`

- **Started** 2026-12-22 15:43:13 (board clock); code `bf43b4ffd7cf`; output `59bac167e7bb`
- **Expected, written before the score:** vs f02c and f02bz. V3 without offline headings under the causal tracker, then 0.5 s delay. The road map is still pooled over s03
- **Verdict:** Not kept as it stands. Past frames only in the tracker. Point scores against per-frame `f02c`: strict 3D 9.30 against 11.15 and BEV 23.16 against 28.25, CD-AP 39.42 against 34.58. Suspected cause, untested: a new track's velocity is mostly noise and gives a false heading; `f03a` tests that.
- **Commands:**

```
run python3 $X/assemble.py $O/f02c.props --base $BASE --track --lag 0 --out $O/f02d_v3_causal.pkl && score f02d_v3_causal $O/f02d_v3_causal.pkl
run python3 $X/assemble.py $O/f02c.props --base $BASE --track --lag 0.5 --out $O/f02d_v3_delay05.pkl && score f02d_v3_delay05 $O/f02d_v3_delay05.pkl
```

### `f02d_v3_delay05`

- **Started** 2026-12-22 15:43:13 (board clock); code `bf43b4ffd7cf`; output `a772d416df27`
- **Expected, written before the score:** vs f02c and f02bz. V3 without offline headings under the causal tracker, then 0.5 s delay. The road map is still pooled over s03
- **Verdict:** NOT YET JUDGED
- **Commands:**

```
run python3 $X/assemble.py $O/f02c.props --base $BASE --track --lag 0 --out $O/f02d_v3_causal.pkl && score f02d_v3_causal $O/f02d_v3_causal.pkl
run python3 $X/assemble.py $O/f02c.props --base $BASE --track --lag 0.5 --out $O/f02d_v3_delay05.pkl && score f02d_v3_delay05 $O/f02d_v3_delay05.pkl
```

### `f03b_causal`

- **Started** 2026-12-22 15:44:46 (board clock); code `bf43b4ffd7cf`; output `90d430b00586`
- **Expected, written before the score:** vs c03aah and f02a. Tracking for a live system: past only, then half a second of delay. Causal keeps about half of the tracking gain; 0.5 s most of it
- **Verdict:** Reference for live use on the old fit: tracker with past frames only. Point scores against per-frame `c03aah`: strict 3D 8.20 against 5.42, BEV 19.33 against 19.30, CD-AP 39.53 against 33.30. On the old fit the causal tracker helps; on V3 it lowers 3D and BEV (`f02d`).
- **Commands:**

```
run python3 $X/test_exp.py
run python3 $X/assemble.py $O/c03aah.props --base $BASE --track --lag 0 --out $O/f03b_causal.pkl && score f03b_causal $O/f03b_causal.pkl
run python3 $X/assemble.py $O/c03aah.props --base $BASE --track --lag 0.5 --out $O/f03b_delay05.pkl && score f03b_delay05 $O/f03b_delay05.pkl
```

### `f03b_delay05`

- **Started** 2026-12-22 15:44:46 (board clock); code `bf43b4ffd7cf`; output `c56668090fc4`
- **Expected, written before the score:** vs c03aah and f02a. Tracking for a live system: past only, then half a second of delay. Causal keeps about half of the tracking gain; 0.5 s most of it
- **Verdict:** NOT YET JUDGED
- **Commands:**

```
run python3 $X/test_exp.py
run python3 $X/assemble.py $O/c03aah.props --base $BASE --track --lag 0 --out $O/f03b_causal.pkl && score f03b_causal $O/f03b_causal.pkl
run python3 $X/assemble.py $O/c03aah.props --base $BASE --track --lag 0.5 --out $O/f03b_delay05.pkl && score f03b_delay05 $O/f03b_delay05.pkl
```

## Where the constants come from

- **Size prior and clip ranges:** `c01` on uses medians of DAIR's LiDAR-frame training labels (`source_sizes.py`). v5's hardcoded clip ranges (L 3.6-5.6, W 1.6-2.2, H 1.35-2.4 m) are still in use; their origin is unknown, and replacing them has not been tested.
- **Road map (`roadmap.py`), chosen by judgement, not tuned:** 1 m cells, at least 30 returns, 2nd height percentile, a 0.15 m layer, plane trims of +0.08 and -0.15 m, expectile weights 0.1 and 0.9 with a 0.25 m limit; growing accepts 0.08 m plus 2% of distance and slopes under 12%. The growing step was added after the error budget, which reads labels, showed a bottom-height tail; the holes were then confirmed without labels.
- **Tracker (`geom.py`, `assemble.py`), chosen by judgement:** acceleration 3 m/s2, gate 3.5 sigma and 5 m, links up to 1 s, position noise 0.6 and 0.4 m for LiDAR fits and 2.0 and 0.6 m for ground-plane boxes, motion heading above 2 m/s, five hits for full confidence, gaps up to 0.35 s. None was varied.
- **V3 fit (`fusefit.py`):** side margins, outline and 2D edge spreads from DAIR training data; heading spread of 5.8 degrees from unlabeled target tracks. Its five variants were named before scoring; it was developed and compared with target labels on these same frames.
- **Calibration:** images and road paint only (`exp/calibration/`).

## Errors made and corrected

- `c03a`: more trust in visible sides on a wrong calibration made boxes worse.
- `f02a`: a jump to 14.00 that came from one parked car.
- The first edge-offset measurement used DAIR's camera labels and had the wrong sign.
- `c03aag` was stopped by hand because it blocked the queue; it was not a crash.


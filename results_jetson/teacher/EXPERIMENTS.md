# Training-free experiments on target cars: every scored run, 22 Dec 2026

**These are development results.** All runs use original frames 540-2159 (dataset index 0-1619) and were compared using target labels on those same frames. Frames 0-539 were not run, read or scored. Nothing here is a held-out number.

- Metrics are Car, moderate, in per cent. The IoU evaluator drops boxes scoring 0.45 or lower; "no cut" repeats it without that rule. A gain that appears only with the cut is re-ranking, not new cars.
- KITTI "Car" on these frames has 8,030 labels, 2,445 of them trucks and buses, because the converter merges them. That merged class is the headline, as in all earlier numbers. "Cars only" removes them from labels and predictions. Centre-distance AP (CD-AP) counts cars only.
- Recall is one-to-one within 2 m at one false positive per frame.
- `vs X` in an expectation names the run it is compared with. From `c02` on, single changes are tested against `c01`, not v5, because size and position errors interact.
- **OFFLINE** marks methods that use later frames or whole-recording statistics.
- A review by a second agent changed the scripts before the first new technique was scored: `a0`-`a2` ran before it, everything else after.

## Rule for choosing the final version (fixed by the lead at 17:28 on 22 Dec 2026, copied here at 17:26, before this worker had read any k score)

It applies to both the best offline version and the live version.

1. The default final offline version is k01, the full combination (V3 fit, background mask, three-sweep pooling, geometry ranking, tracker). Its reference is candidate 1 (`f02bz`: 19.44 / 31.57 / 40.77).
2. k01 replaces candidate 1 only if, against candidate 1, strict 3D or BEV improves with the paired interval above zero at 2, 5 and 10 s, that gain survives removing any single vehicle, more than two vehicles improve, and none of 3D, BEV or centre distance is shown to be worse.
3. A piece leaves the combination only if its one-out row (k02 to k04) is SHOWN to be better than k01 by the same test. A one-out row that merely scores higher does not count.
4. If k01 fails point 2, the final offline version is candidate 1.
5. The same for the live version: default k05, reference `f03ab_live_frame` (11.21 / 28.66 / 35.02), one-out rows k06 and k07.
6. The ranking formula: k041 sets its constants from source data. If k041 is not shown worse than k01, k041 is preferred, because its constants have a stated origin. This is decided now, whatever the scores.
7. No other variant enters today. m13, m14 and the camera-scale rows are for the record only. m13_x1280_T (23.90) is not a candidate: centre distance and recall fall, as with f12.
8. After the choice: freeze with hashes, rebuild once from the frozen files, rehearse on 1327-1866. The held-out test waits for the user.

**How this worker reads it, also written before seeing a k score.** Point 1 lists the background mask but not the LiDAR-only boxes, so "k01" means the row without them, `k01_no_seeds`, and "k05" means `k05_live_no_seeds`. Their one-out rows leave those boxes out as well. `k01_combo` and `k05_live`, which include them, are for the record. For point 6, the source-fitted ranking is scored as `k042_source_rank` (offline) and `k052_live_source_rank` (live).

**Amendment 1 by the lead, 17:27:05, before any k row was scored.** "k01" means `k01_no_seeds` and "k05" means `k05_live_no_seeds`; the LiDAR-only boxes added nothing in `f04`, and their fixed 0.5 score sits just above the evaluator's cut. `k01_combo` and `k05_live` are for the record only. One-out rows are compared like with like. The no-rank and no-track rows count as one-out rows under point 3. The source-set ranking follows point 6. The rule itself was sent at 17:26:02; the time in its heading was ahead of the clock.

**Note, 17:27, still before seeing a k score.** `k03`, `k04` and `k07` were requeued without the LiDAR-only boxes, so their like-for-like partner is the no-seeds row, not `k01_combo` or `k05_live` as the amendment assumed.

**Test of s03 maps for the held-out live row, criterion fixed 18:03 before the run (lead's proposal, made precise by this worker).** Run `n01_live_s03maps` is `k05_live_no_seeds` with its road and background maps taken from s03 instead of s02. It counts as working if, on s04 alone (another day than s03), none of strict 3D, BEV and CD-AP is shown worse than `k05_live_no_seeds`, where "shown worse" means an interval below zero at 2, 5 and 10 s. Results on s03's own frames are reported and do not count. If it fails, the lead decides; no other map is tried.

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
| `f03ab_live_frame` | 11.21 | 28.66 | 35.23 | 46.36 | 35.02 | 11.05 | 29.17 | 13.30 | 34.15 | 63.0 |
| `f03ab_live_causal` | 11.39 | 26.76 | 42.27 | 52.48 | 39.64 | 11.15 | 27.16 | 13.26 | 31.10 | 63.0 |
| `f03a_causal_sure` | 11.19 | 29.21 | 42.76 | 52.66 | 39.42 | 11.36 | 29.51 | 13.33 | 33.94 | 62.7 |
| `f03a_causal_sure_ownxy` | 11.00 | 28.70 | 39.92 | 51.41 | 38.78 | 11.17 | 28.26 | 13.02 | 33.18 | 62.2 |
| `f04_lidarfirst_T` | 21.62 | 38.07 | 47.86 | 58.79 | 40.98 | 21.27 | 37.53 | 25.49 | 44.46 | 65.7 |
| `f06_nocrop` | 15.77 | 28.08 | 34.88 | 45.33 | 34.21 | 15.58 | 27.73 | 18.20 | 32.47 | 59.3 |
| `f06_nocrop_T` | 16.46 | 28.66 | 42.81 | 51.18 | 39.64 | 16.22 | 28.27 | 19.75 | 33.75 | 61.5 |
| `f07_retry` | 14.52 | 26.53 | 33.44 | 46.83 | 33.09 | 14.35 | 26.21 | 16.75 | 30.61 | 62.3 |
| `f07_retry_T` | 17.94 | 30.86 | 40.94 | 52.75 | 37.76 | 17.70 | 30.47 | 20.43 | 36.82 | 65.2 |
| `f08_georank` | 19.37 | 30.65 | 38.08 | 48.38 | 36.54 | 19.04 | 32.06 | 22.58 | 36.04 | 60.4 |
| `f08_combo1` | 19.16 | 30.64 | 38.10 | 48.22 | 36.77 | 18.82 | 32.19 | 22.43 | 35.93 | 60.6 |
| `f09_heights` | 14.98 | 26.95 | 35.25 | 49.19 | 34.10 | 14.78 | 27.63 | 17.49 | 32.29 | 62.4 |
| `f09_heights_T` | 17.97 | 31.57 | 44.07 | 57.49 | 40.63 | 17.72 | 32.31 | 21.49 | 37.44 | 65.3 |
| `f10b_heavy` | 13.59 | 25.53 | 33.53 | 51.02 | 34.92 | 13.43 | 25.21 | 17.88 | 32.35 | 63.4 |
| `f10b_heavy_T` | 17.70 | 31.00 | 42.40 | 60.11 | 41.49 | 17.49 | 30.67 | 22.14 | 37.47 | 65.3 |
| `f10c_oldmap` | 15.78 | 27.15 | 35.20 | 49.36 | 34.30 | 15.57 | 27.85 | 19.08 | 32.55 | 62.5 |
| `f10c_oldmap_T` | 19.03 | 31.85 | 43.12 | 57.03 | 40.63 | 18.77 | 31.46 | 21.87 | 36.60 | 65.2 |
| `f10_pool` | 17.10 | 32.02 | 38.41 | 46.78 | 36.46 | 17.73 | 31.64 | 20.48 | 36.40 | 64.2 |
| `f10_pool_T` | 20.76 | 37.74 | 44.53 | 53.15 | 41.03 | 20.48 | 37.29 | 23.59 | 44.60 | 65.9 |
| `c05_det_calA` | 0.19 | 0.94 | 2.62 | 4.97 | 3.96 | 0.10 | 1.16 | 0.20 | 0.98 | 19.6 |
| `f12_m1280` | 15.58 | 27.74 | 34.33 | 42.04 | 32.60 | 15.31 | 28.42 | 17.85 | 32.03 | 56.7 |
| `f12_m1280_T` | 23.44 | 36.03 | 43.38 | 52.41 | 37.29 | 23.13 | 35.61 | 26.76 | 42.31 | 56.3 |
| `f13_x1280` | 17.26 | 24.61 | 29.05 | 36.58 | 28.07 | 17.11 | 25.32 | 20.51 | 28.87 | 53.9 |
| `f13_x1280_T` | 23.90 | 31.84 | 36.29 | 46.81 | 32.52 | 23.50 | 31.41 | 27.32 | 36.50 | 55.5 |
| `k01_combo` | 23.05 | 38.30 | 45.74 | 56.64 | 42.24 | 23.46 | 38.83 | 27.21 | 44.01 | 64.1 |
| `k01_no_seeds` | 23.26 | 38.16 | 45.33 | 55.72 | 42.50 | 23.68 | 39.92 | 26.48 | 45.50 | 63.9 |
| `k01_no_rank` | 19.60 | 36.58 | 47.03 | 57.22 | 42.30 | 19.35 | 36.08 | 23.54 | 42.92 | 66.3 |
| `k01_no_track` | 22.25 | 35.60 | 39.49 | 46.36 | 40.28 | 22.51 | 38.18 | 26.62 | 41.14 | 58.6 |
| `k011_no_rank` | 19.94 | 36.77 | 45.85 | 54.21 | 41.59 | 19.66 | 36.32 | 22.99 | 41.97 | 66.1 |
| `k011_no_track` | 22.25 | 35.60 | 39.49 | 46.36 | 39.87 | 22.60 | 38.30 | 26.62 | 41.14 | 58.6 |
| `k02_no_mask` | 20.31 | 36.56 | 41.72 | 50.16 | 40.11 | 19.96 | 36.02 | 23.32 | 42.09 | 65.6 |
| `k03_no_pool` | 22.82 | 37.43 | 44.30 | 52.51 | 39.13 | 23.30 | 39.32 | 27.39 | 44.63 | 65.3 |
| `k042_source_rank` | 16.42 | 29.28 | 35.80 | 45.81 | 40.77 | 18.63 | 33.86 | 19.11 | 34.43 | 58.8 |
| `k04_no_v3` | 16.20 | 29.24 | 44.35 | 53.72 | 42.71 | 16.57 | 29.83 | 19.16 | 34.31 | 63.8 |
| `k05_live` | 18.31 | 39.49 | 45.93 | 54.32 | 42.03 | 18.58 | 40.93 | 21.99 | 47.23 | 61.1 |
| `k05_live_no_seeds` | 18.28 | 39.45 | 44.09 | 52.85 | 41.87 | 18.61 | 40.09 | 21.68 | 45.45 | 61.2 |
| `k05_live_no_rank` | 16.88 | 37.35 | 44.44 | 52.46 | 40.74 | 16.53 | 37.65 | 19.48 | 44.04 | 63.5 |
| `k05_live_no_track` | 14.27 | 33.37 | 39.35 | 45.11 | 40.37 | 14.18 | 36.88 | 16.12 | 40.37 | 57.6 |
| `k06_live_no_mask` | 18.49 | 39.37 | 44.19 | 52.83 | 41.81 | 18.63 | 39.93 | 21.74 | 45.20 | 61.3 |
| `k07_live_no_pool` | 12.70 | 30.28 | 43.22 | 54.31 | 40.11 | 12.45 | 29.81 | 15.14 | 35.61 | 62.4 |
| `k051_live_no_rank` | 17.36 | 37.90 | 44.93 | 51.55 | 40.28 | 17.10 | 37.42 | 20.19 | 43.25 | 62.8 |
| `k051_live_no_track` | 14.27 | 33.37 | 39.35 | 45.11 | 39.81 | 13.95 | 36.41 | 16.12 | 40.37 | 57.6 |
| `k052_live_source_rank` | 17.35 | 37.54 | 41.88 | 51.20 | 39.49 | 17.58 | 36.91 | 21.05 | 42.81 | 62.1 |
| `n01_live_s03maps` | 20.18 | 38.88 | 46.46 | 53.09 | 41.03 | 19.81 | 39.63 | 23.69 | 46.64 | 61.1 |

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
| `f03ab_live_frame` | 9.57 | 28.13 | 37.59 | 62.5 | 36.67 | 43.09 | 21.86 | 34.7 |
| `f03ab_live_causal` | 8.80 | 24.26 | 42.77 | 66.5 | 39.09 | 46.54 | 21.99 | 34.9 |
| `f03a_causal_sure` | 8.60 | 26.76 | 42.55 | 66.3 | 39.02 | 46.80 | 22.04 | 35.0 |
| `f03a_causal_sure_ownxy` | 8.82 | 26.68 | 41.91 | 65.7 | 32.70 | 41.43 | 21.87 | 34.8 |
| `f04_lidarfirst_T` | 18.53 | 35.79 | 43.95 | 68.9 | 46.03 | 50.89 | 22.81 | 35.0 |
| `f06_nocrop` | 13.71 | 26.36 | 36.33 | 54.1 | 40.48 | 46.45 | 23.01 | 34.6 |
| `f06_nocrop_T` | 12.79 | 27.27 | 42.05 | 55.9 | 46.69 | 49.65 | 25.14 | 35.0 |
| `f07_retry` | 12.43 | 24.65 | 35.29 | 57.0 | 39.91 | 46.62 | 22.10 | 34.6 |
| `f07_retry_T` | 14.85 | 28.32 | 40.36 | 58.5 | 46.31 | 49.67 | 22.52 | 35.0 |
| `f08_georank` | 16.33 | 28.36 | 38.45 | 61.1 | 41.44 | 46.94 | 22.83 | 34.6 |
| `f08_combo1` | 16.23 | 28.46 | 38.71 | 61.5 | 41.44 | 47.02 | 22.82 | 34.6 |
| `f09_heights` | 12.52 | 24.90 | 36.51 | 61.0 | 40.61 | 46.76 | 22.21 | 34.6 |
| `f09_heights_T` | 14.42 | 28.72 | 43.41 | 69.6 | 46.48 | 49.64 | 22.90 | 35.0 |
| `f10b_heavy` | 12.06 | 23.49 | 37.44 | 61.4 | 36.74 | 43.03 | 22.21 | 34.6 |
| `f10b_heavy_T` | 14.32 | 28.58 | 44.54 | 67.0 | 45.95 | 48.88 | 22.90 | 35.0 |
| `f10c_oldmap` | 14.36 | 25.11 | 36.63 | 61.0 | 40.65 | 46.75 | 22.15 | 34.8 |
| `f10c_oldmap_T` | 15.45 | 28.96 | 43.37 | 69.6 | 46.59 | 49.55 | 23.09 | 35.2 |
| `f10_pool` | 15.52 | 30.00 | 38.99 | 61.0 | 46.80 | 49.72 | 25.43 | 35.1 |
| `f10_pool_T` | 18.26 | 35.66 | 44.18 | 58.3 | 46.88 | 49.67 | 26.70 | 35.3 |
| `c05_det_calA` | 0.20 | 0.98 | 5.30 | 22.2 | 0.00 | 0.45 | 0.00 | 7.5 |
| `f12_m1280` | 14.26 | 26.82 | 35.67 | 56.2 | 36.18 | 43.89 | 21.26 | 34.2 |
| `f12_m1280_T` | 22.86 | 37.15 | 41.20 | 57.0 | 46.33 | 49.82 | 22.13 | 34.6 |
| `f13_x1280` | 15.12 | 22.81 | 29.77 | 52.2 | 42.05 | 46.26 | 24.03 | 37.5 |
| `f13_x1280_T` | 22.06 | 29.44 | 34.22 | 55.9 | 45.64 | 51.83 | 24.71 | 38.2 |
| `k01_combo` | 18.66 | 35.75 | 44.94 | 71.0 | 47.11 | 49.88 | 26.16 | 35.3 |
| `k01_no_seeds` | 18.61 | 35.90 | 45.00 | 71.0 | 47.11 | 49.88 | 26.71 | 35.3 |
| `k01_no_rank` | 17.34 | 35.85 | 45.56 | 57.3 | 46.44 | 50.98 | 26.44 | 35.3 |
| `k01_no_track` | 19.77 | 33.38 | 43.44 | 62.1 | 44.61 | 47.44 | 25.74 | 35.3 |
| `k011_no_rank` | 17.65 | 34.79 | 44.73 | 58.5 | 46.88 | 49.67 | 26.70 | 35.3 |
| `k011_no_track` | 19.77 | 33.38 | 42.79 | 62.1 | 44.61 | 47.44 | 25.75 | 35.1 |
| `k02_no_mask` | 16.91 | 34.58 | 42.58 | 53.1 | 47.12 | 49.87 | 26.72 | 35.3 |
| `k03_no_pool` | 17.42 | 34.46 | 40.83 | 67.6 | 46.73 | 49.82 | 23.13 | 35.0 |
| `k042_source_rank` | 13.16 | 26.29 | 43.14 | 50.4 | 46.75 | 49.67 | 26.68 | 35.3 |
| `k04_no_v3` | 11.51 | 25.41 | 44.69 | 68.6 | 46.32 | 49.07 | 26.57 | 35.3 |
| `k05_live` | 15.06 | 38.77 | 45.31 | 66.7 | 44.72 | 47.47 | 24.65 | 35.0 |
| `k05_live_no_seeds` | 14.61 | 38.63 | 44.79 | 66.2 | 44.72 | 47.46 | 24.93 | 34.9 |
| `k05_live_no_rank` | 13.79 | 36.38 | 43.33 | 64.8 | 44.25 | 46.96 | 24.91 | 35.1 |
| `k05_live_no_track` | 11.21 | 32.90 | 43.31 | 60.8 | 40.96 | 47.23 | 25.32 | 35.1 |
| `k06_live_no_mask` | 14.71 | 36.77 | 44.33 | 65.4 | 44.72 | 47.46 | 24.93 | 34.9 |
| `k07_live_no_pool` | 9.36 | 26.08 | 43.04 | 66.2 | 39.51 | 46.60 | 22.06 | 34.9 |
| `k051_live_no_rank` | 14.57 | 35.64 | 42.67 | 65.2 | 44.62 | 47.34 | 24.85 | 34.9 |
| `k051_live_no_track` | 11.21 | 32.90 | 42.84 | 60.8 | 40.96 | 47.23 | 24.84 | 34.9 |
| `k052_live_source_rank` | 13.68 | 34.82 | 41.65 | 67.0 | 44.67 | 47.43 | 25.07 | 34.9 |
| `n01_live_s03maps` | 16.14 | 38.02 | 43.55 | 65.9 | 44.41 | 47.16 | 24.54 | 35.0 |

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
- **Verdict:** Not kept. Half a second of delay on V3 without headings: CD-AP rises over the per-frame row, but strict 3D (11.13 against 11.15) and BEV (23.50 against 28.25) do not. It ran before the 3-sigma rule of `f03a`.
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
- **Verdict:** Reference on the old fit with 0.5 s of delay. The checker finds 3D +5.11 and CD-AP +8.00 over `c03aah` hold; BEV is not shown.
- **Commands:**

```
run python3 $X/test_exp.py
run python3 $X/assemble.py $O/c03aah.props --base $BASE --track --lag 0 --out $O/f03b_causal.pkl && score f03b_causal $O/f03b_causal.pkl
run python3 $X/assemble.py $O/c03aah.props --base $BASE --track --lag 0.5 --out $O/f03b_delay05.pkl && score f03b_delay05 $O/f03b_delay05.pkl
```

### `f03ab_live_frame`

- **Started** 2026-12-22 15:46:38 (board clock); code `73d81e84d793`; output `8c831a7e22fa`
- **Expected, written before the score:** vs f02c and f03a. Live row: road map from the 24 March development sweeps (s02), recorded before s03 and s04; V3 without headings; past-only tracker. Within 1 point of the same rows on the s03 map. Calibration is still estimated from the scored recordings, and s02's own 24 frames see their own map
- **Verdict:** **Kept as the live per-frame row.** The road map comes from 24 sweeps recorded in March, before s03 and s04. No difference from the s03 map is shown (3D +0.06, BEV +0.41, CD-AP +0.45), so a map from another day is good enough here. Limits: the calibration is still estimated from the scored recordings, and s02's own 24 frames see their own map.
- **Commands:**

```
run python3 $X/roadmap.py $CFG --share s02 --out $O/road_s02.pkl
run python3 $X/propose.py $CFG --yolo $Y --size $O/size_virtuallidar.json --roadmap $O/road_s03b.pkl --calib $R/godeye/exp/calib_A.json --fuse --roadmap $O/road_s02.pkl --out $O/f03ab.props
run python3 $X/assemble.py $O/f03ab.props --base $BASE  --out $O/f03ab_live_frame.pkl && score f03ab_live_frame $O/f03ab_live_frame.pkl
run python3 $X/assemble.py $O/f03ab.props --base $BASE --track --lag 0 --sure --out $O/f03ab_live_causal.pkl && score f03ab_live_causal $O/f03ab_live_causal.pkl
```

### `f03ab_live_causal`

- **Started** 2026-12-22 15:46:38 (board clock); code `73d81e84d793`; output `ca8f5543bfb2`
- **Expected, written before the score:** vs f02c and f03a. Live row: road map from the 24 March development sweeps (s02), recorded before s03 and s04; V3 without headings; past-only tracker. Within 1 point of the same rows on the s03 map. Calibration is still estimated from the scored recordings, and s02's own 24 frames see their own map
- **Verdict:** **Kept as the live tracked row.** Against the live per-frame row: CD-AP +4.61 [+1.98, +7.65] holds; 3D +0.17 and BEV -1.90 are not shown.
- **Commands:**

```
run python3 $X/roadmap.py $CFG --share s02 --out $O/road_s02.pkl
run python3 $X/propose.py $CFG --yolo $Y --size $O/size_virtuallidar.json --roadmap $O/road_s03b.pkl --calib $R/godeye/exp/calib_A.json --fuse --roadmap $O/road_s02.pkl --out $O/f03ab.props
run python3 $X/assemble.py $O/f03ab.props --base $BASE  --out $O/f03ab_live_frame.pkl && score f03ab_live_frame $O/f03ab_live_frame.pkl
run python3 $X/assemble.py $O/f03ab.props --base $BASE --track --lag 0 --sure --out $O/f03ab_live_causal.pkl && score f03ab_live_causal $O/f03ab_live_causal.pkl
```

### `f03a_causal_sure`

- **Started** 2026-12-22 15:50:00 (board clock); code `73d81e84d793`; output `1fedf1cc72bb`
- **Expected, written before the score:** vs f02d_v3_causal and f02c. Past only. A new track's velocity is mostly noise, so motion headings wait until the speed beats 3 sigma: 3D and BEV recover to at least f02c. Second row also keeps each frame's own position: shows whether smoothing or heading did the harm
- **Verdict:** **Kept as the causal tracker.** A motion heading counts only when the speed beats 3 sigma of the filter's own uncertainty. Against `f02d`: strict 3D +1.89 [+0.80, +3.94] and BEV +6.05 [+2.15, +11.23] at 5 s, above zero at 10 s too, so false headings of new tracks were the cause. Against per-frame `f02c`: CD-AP +4.85 [+2.14, +7.83] holds; 3D +0.04 and BEV +0.96 are not shown.
- **Commands:**

```
run python3 $X/test_exp.py
run python3 $X/assemble.py $O/f02c.props --base $BASE --track --lag 0 --sure --out $O/f03a_causal_sure.pkl && score f03a_causal_sure $O/f03a_causal_sure.pkl
run python3 $X/assemble.py $O/f02c.props --base $BASE --track --lag 0 --sure --own-xy --out $O/f03a_causal_sure_ownxy.pkl && score f03a_causal_sure_ownxy $O/f03a_causal_sure_ownxy.pkl
```

### `f03a_causal_sure_ownxy`

- **Started** 2026-12-22 15:50:00 (board clock); code `73d81e84d793`; output `72617324c044`
- **Expected, written before the score:** vs f02d_v3_causal and f02c. Past only. A new track's velocity is mostly noise, so motion headings wait until the speed beats 3 sigma: 3D and BEV recover to at least f02c. Second row also keeps each frame's own position: shows whether smoothing or heading did the harm
- **Verdict:** Not kept. Keeping each frame's own position costs CD-AP 0.64 [-1.30, -0.15], so the filter's smoothing was not what hurt.
- **Commands:**

```
run python3 $X/test_exp.py
run python3 $X/assemble.py $O/f02c.props --base $BASE --track --lag 0 --sure --out $O/f03a_causal_sure.pkl && score f03a_causal_sure $O/f03a_causal_sure.pkl
run python3 $X/assemble.py $O/f02c.props --base $BASE --track --lag 0 --sure --own-xy --out $O/f03a_causal_sure_ownxy.pkl && score f03a_causal_sure_ownxy $O/f03a_causal_sure_ownxy.pkl
```

### `f04_lidarfirst_T`

- **Started** 2026-12-22 16:06:56 (board clock); code `73d81e84d793`; output `055f5cab0608`
- **Expected, written before the score:** All on the V3 fit. OFFLINE. vs f02bz. Moving LiDAR clusters without a camera box: recall +3 to +8 at 1 FP, more distinct night cars
- **Verdict:** **BEV gain kept; goes into the combination.** OFFLINE. Against `f02bz`: BEV +6.50 [+2.73, +9.74] holds at 5 and 10 s; strict 3D +2.18 [+0.18, +5.88] fails at 10 s, so 21.62 is not a shown 3D gain; CD-AP is not shown. The checker traced the gain to the background mask: the LiDAR-only boxes add nothing in 3D. They are separate switches from `k01` on.
- **Commands:**

```
run python3 $X/propose.py $CFG --yolo $Y --size $O/size_virtuallidar.json --roadmap $O/road_s03b.pkl --calib $R/godeye/exp/calib_A.json --fuse --heads $O/heads.pkl --bg $O/bg.pkl --seeds --out $O/f04_lidarfirstp.props
run python3 $X/assemble.py $O/f04_lidarfirstp.props --base $BASE --track  --out $O/f04_lidarfirst_T.pkl && score f04_lidarfirst_T $O/f04_lidarfirst_T.pkl
```

### `f06_nocrop`

- **Started** 2026-12-22 16:11:30 (board clock); code `73d81e84d793`; output `13d3891fb028`
- **Expected, written before the score:** All on the V3 fit. OFFLINE. vs f02b and f02bz. Without the 8% crop, which deletes the car's near side: distance error falls, 3D +1
- **Verdict:** Not kept. No difference shown per frame, although the distance error falls from 0.18 to 0.12 m.
- **Commands:**

```
run python3 $X/propose.py $CFG --yolo $Y --size $O/size_virtuallidar.json --roadmap $O/road_s03b.pkl --calib $R/godeye/exp/calib_A.json --fuse --heads $O/heads.pkl --shrink 0 --out $O/f06_nocropp.props
run python3 $X/assemble.py $O/f06_nocropp.props --base $BASE  --out $O/f06_nocrop.pkl && score f06_nocrop $O/f06_nocrop.pkl
run python3 $X/assemble.py $O/f06_nocropp.props --base $BASE --track  --out $O/f06_nocrop_T.pkl && score f06_nocrop_T $O/f06_nocrop_T.pkl
```

### `f06_nocrop_T`

- **Started** 2026-12-22 16:11:30 (board clock); code `73d81e84d793`; output `f1944bf2a16f`
- **Expected, written before the score:** All on the V3 fit. OFFLINE. vs f02b and f02bz. Without the 8% crop, which deletes the car's near side: distance error falls, 3D +1
- **Verdict:** **Dropped.** OFFLINE. With tracking BEV falls by 2.91 [-5.72, -0.73], shown at 10 s too.
- **Commands:**

```
run python3 $X/propose.py $CFG --yolo $Y --size $O/size_virtuallidar.json --roadmap $O/road_s03b.pkl --calib $R/godeye/exp/calib_A.json --fuse --heads $O/heads.pkl --shrink 0 --out $O/f06_nocropp.props
run python3 $X/assemble.py $O/f06_nocropp.props --base $BASE  --out $O/f06_nocrop.pkl && score f06_nocrop $O/f06_nocrop.pkl
run python3 $X/assemble.py $O/f06_nocropp.props --base $BASE --track  --out $O/f06_nocrop_T.pkl && score f06_nocrop_T $O/f06_nocrop_T.pkl
```

### `f07_retry`

- **Started** 2026-12-22 16:14:34 (board clock); code `73d81e84d793`; output `56b27f67a52b`
- **Expected, written before the score:** All on the V3 fit. OFFLINE. vs f02b and f02bz. Combination 1, part A1: rejected fits retried with relaxed gates; CD +1
- **Verdict:** **Dropped.** Combination 1, part A1: retrying rejected fits lowers strict 3D by 1.14 [-2.36, -0.59] and CD-AP by 1.22 [-2.05, -0.45], both shown at 10 s.
- **Commands:**

```
run python3 $X/propose.py $CFG --yolo $Y --size $O/size_virtuallidar.json --roadmap $O/road_s03b.pkl --calib $R/godeye/exp/calib_A.json --fuse --heads $O/heads.pkl --retry inset,ground,four,all --out $O/f07_retryp.props
run python3 $X/assemble.py $O/f07_retryp.props --base $BASE  --out $O/f07_retry.pkl && score f07_retry $O/f07_retry.pkl
run python3 $X/assemble.py $O/f07_retryp.props --base $BASE --track  --out $O/f07_retry_T.pkl && score f07_retry_T $O/f07_retry_T.pkl
```

### `f07_retry_T`

- **Started** 2026-12-22 16:14:34 (board clock); code `73d81e84d793`; output `a8fb4d966b5d`
- **Expected, written before the score:** All on the V3 fit. OFFLINE. vs f02b and f02bz. Combination 1, part A1: rejected fits retried with relaxed gates; CD +1
- **Verdict:** **Dropped.** OFFLINE. CD-AP -3.02 [-5.01, -1.20]; 3D and BEV not shown.
- **Commands:**

```
run python3 $X/propose.py $CFG --yolo $Y --size $O/size_virtuallidar.json --roadmap $O/road_s03b.pkl --calib $R/godeye/exp/calib_A.json --fuse --heads $O/heads.pkl --retry inset,ground,four,all --out $O/f07_retryp.props
run python3 $X/assemble.py $O/f07_retryp.props --base $BASE  --out $O/f07_retry.pkl && score f07_retry $O/f07_retry.pkl
run python3 $X/assemble.py $O/f07_retryp.props --base $BASE --track  --out $O/f07_retry_T.pkl && score f07_retry_T $O/f07_retry_T.pkl
```

### `f08_georank`

- **Started** 2026-12-22 16:17:39 (board clock); code `73d81e84d793`; output `f2dfcc92df5f`
- **Expected, written before the score:** All on the V3 fit. OFFLINE. vs f02b and f07. Combination 1: geometry ranking alone, then with the retries. Ranking only; recall unchanged
- **Verdict:** **Kept; goes into the combination.** Combination 1, part A2: the same boxes as `f02b` in a new order. Strict 3D +3.71 [+1.66, +5.55], BEV +3.62 [+1.12, +5.74], CD-AP +2.22 [+0.57, +3.62], all above zero at 10 s. This is re-ranking, not better boxes or more cars. The formula was written by hand; `source_rank.py` tests it on source data.
- **Commands:**

```
run python3 $X/assemble.py $O/f02b.props --base $BASE --georank --out $O/f08_georank.pkl && score f08_georank $O/f08_georank.pkl
run python3 $X/assemble.py $O/f07_retryp.props --base $BASE --georank --out $O/f08_combo1.pkl && score f08_combo1 $O/f08_combo1.pkl
```

### `f08_combo1`

- **Started** 2026-12-22 16:17:39 (board clock); code `73d81e84d793`; output `bfa48cd7aa29`
- **Expected, written before the score:** All on the V3 fit. OFFLINE. vs f02b and f07. Combination 1: geometry ranking alone, then with the retries. Ranking only; recall unchanged
- **Verdict:** **Combination 1 is not kept.** Against its best part, `f08_georank`, nothing is shown: 3D -0.20, BEV -0.01, CD-AP +0.24. Ranking alone does the work.
- **Commands:**

```
run python3 $X/assemble.py $O/f02b.props --base $BASE --georank --out $O/f08_georank.pkl && score f08_georank $O/f08_georank.pkl
run python3 $X/assemble.py $O/f07_retryp.props --base $BASE --georank --out $O/f08_combo1.pkl && score f08_combo1 $O/f08_combo1.pkl
```

### `f09_heights`

- **Started** 2026-12-22 16:19:25 (board clock); code `73d81e84d793`; output `5e034429431f`
- **Expected, written before the score:** All on the V3 fit. OFFLINE. vs f02b and f02bz. Per-vehicle height from its own track: 3D +1 to +2; few tracks have enough returns
- **Verdict:** **Dropped.** One height per track lowers strict 3D by 0.68 [-1.95, -0.12], shown at 10 s.
- **Commands:**

```
run python3 $X/links.py $O/c03aah.props --clip $O/clip_virtuallidar.json --out $O/f09.links
run python3 $X/propose.py $CFG --yolo $Y --size $O/size_virtuallidar.json --roadmap $O/road_s03b.pkl --calib $R/godeye/exp/calib_A.json --fuse --heads $O/heads.pkl --heights $O/f09.links --out $O/f09.props
run python3 $X/assemble.py $O/f09.props --base $BASE  --out $O/f09_heights.pkl && score f09_heights $O/f09_heights.pkl
run python3 $X/assemble.py $O/f09.props --base $BASE --track  --out $O/f09_heights_T.pkl && score f09_heights_T $O/f09_heights_T.pkl
```

### `f09_heights_T`

- **Started** 2026-12-22 16:19:25 (board clock); code `73d81e84d793`; output `2f50c3a52dda`
- **Expected, written before the score:** All on the V3 fit. OFFLINE. vs f02b and f02bz. Per-vehicle height from its own track: 3D +1 to +2; few tracks have enough returns
- **Verdict:** **Dropped.** OFFLINE. Nothing shown; the point score is 1.48 lower in strict 3D.
- **Commands:**

```
run python3 $X/links.py $O/c03aah.props --clip $O/clip_virtuallidar.json --out $O/f09.links
run python3 $X/propose.py $CFG --yolo $Y --size $O/size_virtuallidar.json --roadmap $O/road_s03b.pkl --calib $R/godeye/exp/calib_A.json --fuse --heads $O/heads.pkl --heights $O/f09.links --out $O/f09.props
run python3 $X/assemble.py $O/f09.props --base $BASE  --out $O/f09_heights.pkl && score f09_heights $O/f09_heights.pkl
run python3 $X/assemble.py $O/f09.props --base $BASE --track  --out $O/f09_heights_T.pkl && score f09_heights_T $O/f09_heights_T.pkl
```

### `f10b_heavy`

- **Started** 2026-12-22 16:22:48 (board clock); code `73d81e84d793`; output `5732db1157d2`
- **Expected, written before the score:** All on the V3 fit. OFFLINE. vs f02b and f02bz. Trucks and buses with source sizes, now placed by the better fit: merged 3D and BEV +2
- **Verdict:** **Dropped.** Trucks and buses on V3 lower strict 3D by 2.07 [-3.25, -0.69] and BEV by 1.50 [-3.83, -0.14]; CD-AP +0.61 is under one point.
- **Commands:**

```
run python3 $X/propose.py $CFG --yolo $Y --size $O/size_virtuallidar.json --roadmap $O/road_s03b.pkl --calib $R/godeye/exp/calib_A.json --fuse --heads $O/heads.pkl --heavy $O/types_virtuallidar.json --out $O/f10b_heavyp.props
run python3 $X/assemble.py $O/f10b_heavyp.props --base $BASE  --out $O/f10b_heavy.pkl && score f10b_heavy $O/f10b_heavy.pkl
run python3 $X/assemble.py $O/f10b_heavyp.props --base $BASE --track  --out $O/f10b_heavy_T.pkl && score f10b_heavy_T $O/f10b_heavy_T.pkl
```

### `f10b_heavy_T`

- **Started** 2026-12-22 16:22:48 (board clock); code `73d81e84d793`; output `6b87a8b78cdc`
- **Expected, written before the score:** All on the V3 fit. OFFLINE. vs f02b and f02bz. Trucks and buses with source sizes, now placed by the better fit: merged 3D and BEV +2
- **Verdict:** **Dropped.** OFFLINE. Nothing shown; 3D and BEV point scores are lower.
- **Commands:**

```
run python3 $X/propose.py $CFG --yolo $Y --size $O/size_virtuallidar.json --roadmap $O/road_s03b.pkl --calib $R/godeye/exp/calib_A.json --fuse --heads $O/heads.pkl --heavy $O/types_virtuallidar.json --out $O/f10b_heavyp.props
run python3 $X/assemble.py $O/f10b_heavyp.props --base $BASE  --out $O/f10b_heavy.pkl && score f10b_heavy $O/f10b_heavy.pkl
run python3 $X/assemble.py $O/f10b_heavyp.props --base $BASE --track  --out $O/f10b_heavy_T.pkl && score f10b_heavy_T $O/f10b_heavy_T.pkl
```

### `f10c_oldmap`

- **Started** 2026-12-22 16:26:18 (board clock); code `73d81e84d793`; output `da8724ce75b5`
- **Expected, written before the score:** All on the V3 fit. OFFLINE. vs f02b and f02bz. The road map before growing: some grown cells put boxes too high. If this scores higher, the grown cells are at fault
- **Verdict:** No difference shown between the road map before and after growing, so the grown cells neither help nor hurt under V3.
- **Commands:**

```
run python3 $X/propose.py $CFG --yolo $Y --size $O/size_virtuallidar.json --roadmap $O/road_s03b.pkl --calib $R/godeye/exp/calib_A.json --fuse --heads $O/heads.pkl --roadmap $O/road_s03.pkl --out $O/f10c_oldmapp.props
run python3 $X/assemble.py $O/f10c_oldmapp.props --base $BASE  --out $O/f10c_oldmap.pkl && score f10c_oldmap $O/f10c_oldmap.pkl
run python3 $X/assemble.py $O/f10c_oldmapp.props --base $BASE --track  --out $O/f10c_oldmap_T.pkl && score f10c_oldmap_T $O/f10c_oldmap_T.pkl
```

### `f10c_oldmap_T`

- **Started** 2026-12-22 16:26:18 (board clock); code `73d81e84d793`; output `84184a12d430`
- **Expected, written before the score:** All on the V3 fit. OFFLINE. vs f02b and f02bz. The road map before growing: some grown cells put boxes too high. If this scores higher, the grown cells are at fault
- **Verdict:** OFFLINE. No difference shown.
- **Commands:**

```
run python3 $X/propose.py $CFG --yolo $Y --size $O/size_virtuallidar.json --roadmap $O/road_s03b.pkl --calib $R/godeye/exp/calib_A.json --fuse --heads $O/heads.pkl --roadmap $O/road_s03.pkl --out $O/f10c_oldmapp.props
run python3 $X/assemble.py $O/f10c_oldmapp.props --base $BASE  --out $O/f10c_oldmap.pkl && score f10c_oldmap $O/f10c_oldmap.pkl
run python3 $X/assemble.py $O/f10c_oldmapp.props --base $BASE --track  --out $O/f10c_oldmap_T.pkl && score f10c_oldmap_T $O/f10c_oldmap_T.pkl
```

### `f10_pool`

- **Started** 2026-12-22 16:29:22 (board clock); code `73d81e84d793`; output `e6e0eb92dd76`
- **Expected, written before the score:** All on the V3 fit. OFFLINE. vs f02b and f02bz. Combination 3: three aligned sweeps per car, alone and with tracking
- **Verdict:** **Kept; goes into the combination.** Combination 3, part A9: three aligned sweeps per car. OFFLINE. Per frame, BEV +4.99 [+1.51, +7.56] and CD-AP +2.15 [+0.48, +4.32] hold; strict 3D +1.44 fails at 10 s.
- **Commands:**

```
run python3 $X/propose.py $CFG --yolo $Y --size $O/size_virtuallidar.json --roadmap $O/road_s03b.pkl --calib $R/godeye/exp/calib_A.json --fuse --heads $O/heads.pkl --links $O/f09.links --out $O/f10.props
run python3 $X/assemble.py $O/f10.props --base $BASE  --out $O/f10_pool.pkl && score f10_pool $O/f10_pool.pkl
run python3 $X/assemble.py $O/f10.props --base $BASE --track  --out $O/f10_pool_T.pkl && score f10_pool_T $O/f10_pool_T.pkl
```

### `f10_pool_T`

- **Started** 2026-12-22 16:29:22 (board clock); code `73d81e84d793`; output `67b86e609126`
- **Expected, written before the score:** All on the V3 fit. OFFLINE. vs f02b and f02bz. Combination 3: three aligned sweeps per car, alone and with tracking
- **Verdict:** OFFLINE. With tracking nothing is shown over `f02bz`: 3D +1.32 [-1.42, +4.89], BEV +6.17 [-0.16, +11.85], CD-AP +0.26. Strict 3D of 20.76 is a point score, not a shown gain.
- **Commands:**

```
run python3 $X/propose.py $CFG --yolo $Y --size $O/size_virtuallidar.json --roadmap $O/road_s03b.pkl --calib $R/godeye/exp/calib_A.json --fuse --heads $O/heads.pkl --links $O/f09.links --out $O/f10.props
run python3 $X/assemble.py $O/f10.props --base $BASE  --out $O/f10_pool.pkl && score f10_pool $O/f10_pool.pkl
run python3 $X/assemble.py $O/f10.props --base $BASE --track  --out $O/f10_pool_T.pkl && score f10_pool_T $O/f10_pool_T.pkl
```

### `c05_det_calA`

- **Started** 2026-12-22 16:54:45 (board clock); code `ebf22a3d5f6b`; output `7406f7c20d9d`
- **Expected, written before the score:** Unchanged V2XFusion on all recordings with the arm A calibration: the fair baseline for every teacher gain. Car above 1.83 / 3.69 / 6.45 if calibration was part of its failure
- **Verdict:** **Accepted: the unchanged detector is worse with the corrected calibration.** Strict 3D 0.19, BEV 0.94, CD-AP 3.96: -1.64 [-2.86, -0.48], -2.75 [-4.78, -0.98], -2.48 [-4.08, -0.95] against the shipped one, all shown at 10 s. Pedestrian falls from 43.11 to 30.61 and Cyclist from 43.13 to 18.90. Night CD-AP stays 0.00. Checked: the shipped values passed through the same override return the stored boxes exactly (60 frames, 462 boxes); each matrix is applied once by the function that `propose.py` uses; and the lift geometry is recomputed for every frame. So the wrong calibration does not explain the detector's failure on the target, and the teacher takes no credit from a fix that the detector would have shared. Why it gets worse is not known; the change is 0.6 degrees and about 8 px by day.
- **Commands:**

```
run python3 $X/zoom_infer.py $CFG $R/godeye/ptq_dair_calibrated.pth --tiles none --calib $R/godeye/exp/calib_A.json --out $O/base_calA.pkl && score c05_det_calA $O/base_calA.pkl --classes 3
```

### `f12_m1280`

- **Started** ? (board clock); code `?`; output `1bfab4ae358e`
- **Expected, written before the score:** not recorded
- **Verdict:** Not kept. YOLO at twice the input size: nothing shown at 10 s, and CD-AP leans lower (-1.72 [-3.19, -0.17] at 5 s).
- **Commands:**

```
run python3 $X/propose.py $CFG --yolo $O/yolo_m1280.json --size $O/size_virtuallidar.json --roadmap $O/road_s03b.pkl --calib $R/godeye/exp/calib_A.json  --out $O/f12_m1280q.props
run python3 $X/headings.py $O/f12_m1280q.props --out $O/f12_m1280.heads
run python3 $X/propose.py $CFG --yolo $O/yolo_m1280.json --size $O/size_virtuallidar.json --roadmap $O/road_s03b.pkl --calib $R/godeye/exp/calib_A.json --fuse --heads $O/f12_m1280.heads  --out $O/f12_m1280p.props
run python3 $X/assemble.py $O/f12_m1280p.props --base $BASE  --out $O/f12_m1280.pkl && score f12_m1280 $O/f12_m1280.pkl
run python3 $X/assemble.py $O/f12_m1280p.props --base $BASE --track  --out $O/f12_m1280_T.pkl && score f12_m1280_T $O/f12_m1280_T.pkl
```

### `f12_m1280_T`

- **Started** ? (board clock); code `?`; output `04a142827aa9`
- **Expected, written before the score:** not recorded
- **Verdict:** **Not built on.** OFFLINE. Strict 3D reads 23.44, but +3.99 [+0.21, +7.85] over `f02bz` fails at 10 s, CD-AP falls by 3.48 [-5.17, -1.93], and recall at one false positive per frame falls from 65.3 to 56.3. Waiting for the checker.
- **Commands:**

```
run python3 $X/propose.py $CFG --yolo $O/yolo_m1280.json --size $O/size_virtuallidar.json --roadmap $O/road_s03b.pkl --calib $R/godeye/exp/calib_A.json  --out $O/f12_m1280q.props
run python3 $X/headings.py $O/f12_m1280q.props --out $O/f12_m1280.heads
run python3 $X/propose.py $CFG --yolo $O/yolo_m1280.json --size $O/size_virtuallidar.json --roadmap $O/road_s03b.pkl --calib $R/godeye/exp/calib_A.json --fuse --heads $O/f12_m1280.heads  --out $O/f12_m1280p.props
run python3 $X/assemble.py $O/f12_m1280p.props --base $BASE  --out $O/f12_m1280.pkl && score f12_m1280 $O/f12_m1280.pkl
run python3 $X/assemble.py $O/f12_m1280p.props --base $BASE --track  --out $O/f12_m1280_T.pkl && score f12_m1280_T $O/f12_m1280_T.pkl
```

### `f13_x1280`

- **Started** ? (board clock); code `?`; output `93c06e317bd2`
- **Expected, written before the score:** not recorded
- **Verdict:** Not kept. YOLO11x at 1280 per frame: BEV, CD-AP and recall point scores are below `f02b`. No interval computed.
- **Commands:**

```
run python3 $X/propose.py $CFG --yolo $O/yolo_x1280.json --size $O/size_virtuallidar.json --roadmap $O/road_s03b.pkl --calib $R/godeye/exp/calib_A.json  --out $O/f13_x1280q.props
run python3 $X/headings.py $O/f13_x1280q.props --out $O/f13_x1280.heads
run python3 $X/propose.py $CFG --yolo $O/yolo_x1280.json --size $O/size_virtuallidar.json --roadmap $O/road_s03b.pkl --calib $R/godeye/exp/calib_A.json --fuse --heads $O/f13_x1280.heads  --out $O/f13_x1280p.props
run python3 $X/assemble.py $O/f13_x1280p.props --base $BASE  --out $O/f13_x1280.pkl && score f13_x1280 $O/f13_x1280.pkl
run python3 $X/assemble.py $O/f13_x1280p.props --base $BASE --track  --out $O/f13_x1280_T.pkl && score f13_x1280_T $O/f13_x1280_T.pkl
```

### `f13_x1280_T`

- **Started** ? (board clock); code `?`; output `b3341f1fa058`
- **Expected, written before the score:** not recorded
- **Verdict:** **Not built on.** OFFLINE. Strict 3D reads 23.90, but CD-AP is 32.52 against 40.77 for `f02bz` and recall at one false positive per frame is 55.5 against 65.3. Same pattern as `f12_m1280_T`. No interval computed.
- **Commands:**

```
run python3 $X/propose.py $CFG --yolo $O/yolo_x1280.json --size $O/size_virtuallidar.json --roadmap $O/road_s03b.pkl --calib $R/godeye/exp/calib_A.json  --out $O/f13_x1280q.props
run python3 $X/headings.py $O/f13_x1280q.props --out $O/f13_x1280.heads
run python3 $X/propose.py $CFG --yolo $O/yolo_x1280.json --size $O/size_virtuallidar.json --roadmap $O/road_s03b.pkl --calib $R/godeye/exp/calib_A.json --fuse --heads $O/f13_x1280.heads  --out $O/f13_x1280p.props
run python3 $X/assemble.py $O/f13_x1280p.props --base $BASE  --out $O/f13_x1280.pkl && score f13_x1280 $O/f13_x1280.pkl
run python3 $X/assemble.py $O/f13_x1280p.props --base $BASE --track  --out $O/f13_x1280_T.pkl && score f13_x1280_T $O/f13_x1280_T.pkl
```

### `k01_combo`

- **Started** 2026-12-22 17:25:44 (board clock); code `ec0432447f06`; output `9d2b5eeb5756`
- **Expected, written before the score:** OFFLINE. V3, background mask, LiDAR-only boxes, three-sweep pooling, geometry ranking and tracking, no setting changed; plus rows with one piece removed. Above the best part (f04: 21.62 / 38.07 / 40.98): 3D 24 to 27, BEV 40 or more, CD about 43. Without LiDAR-only boxes: about the same
- **Verdict:** For the record. OFFLINE. The same with LiDAR-only boxes: no difference shown from `k01_no_seeds` (3D -0.21, BEV +0.14, CD-AP -0.26).
- **Commands:**

```
run python3 $X/propose.py $CFG --yolo $Y --size $O/size_virtuallidar.json --roadmap $O/road_s03b.pkl --calib $R/godeye/exp/calib_A.json --fuse --heads $O/heads.pkl --links $O/f09.links --bg $O/bg.pkl --seeds --out $O/k01.props
run python3 $X/assemble.py $O/k01.props --base $BASE --track --georank --out $O/k01_combo.pkl && score k01_combo $O/k01_combo.pkl
run python3 $X/assemble.py $O/k01.props --base $BASE --track --georank --no-seeds --out $O/k01_no_seeds.pkl && score k01_no_seeds $O/k01_no_seeds.pkl
run python3 $X/assemble.py $O/k01.props --base $BASE --track --out $O/k01_no_rank.pkl && score k01_no_rank $O/k01_no_rank.pkl
run python3 $X/assemble.py $O/k01.props --base $BASE --georank --out $O/k01_no_track.pkl && score k01_no_track $O/k01_no_track.pkl
```

### `k01_no_seeds`

- **Started** 2026-12-22 17:25:44 (board clock); code `ec0432447f06`; output `17ab044071ff`
- **Expected, written before the score:** OFFLINE. V3, background mask, LiDAR-only boxes, three-sweep pooling, geometry ranking and tracking, no setting changed; plus rows with one piece removed. Above the best part (f04: 21.62 / 38.07 / 40.98): 3D 24 to 27, BEV 40 or more, CD about 43. Without LiDAR-only boxes: about the same
- **Verdict:** **Final offline version, by the lead's decision; a very close call.** OFFLINE. V3 fit, background mask, three-sweep pooling, geometry ranking and tracking. Against candidate 1 (`f02bz`), strict 3D is 3.82 points higher; the gain is above zero at 2 and 5 s blocks with two independent methods ([+1.3, +6.4] and [+0.46, +7.16] here), and at 10 s with one of the two (this worker: [-0.5, +7.3]; the checker: [+0.8, +7.0]). BEV is 6.59 higher, described the same way (10 s: [-0.4, +12.0] here, [+0.001, +11.9] from the checker). CD-AP +1.73 is not shown. By this worker's interval, point 2 of the rule fails and candidate 1 would have stayed. The rule had not said which implementation decides. The lead then ruled for the checker's, because its script was written and hashed at 17:27:33, before any k row was scored; that ruling was made after both results were known. Never describe this as clearly proven.
- **Commands:**

```
run python3 $X/propose.py $CFG --yolo $Y --size $O/size_virtuallidar.json --roadmap $O/road_s03b.pkl --calib $R/godeye/exp/calib_A.json --fuse --heads $O/heads.pkl --links $O/f09.links --bg $O/bg.pkl --seeds --out $O/k01.props
run python3 $X/assemble.py $O/k01.props --base $BASE --track --georank --out $O/k01_combo.pkl && score k01_combo $O/k01_combo.pkl
run python3 $X/assemble.py $O/k01.props --base $BASE --track --georank --no-seeds --out $O/k01_no_seeds.pkl && score k01_no_seeds $O/k01_no_seeds.pkl
run python3 $X/assemble.py $O/k01.props --base $BASE --track --out $O/k01_no_rank.pkl && score k01_no_rank $O/k01_no_rank.pkl
run python3 $X/assemble.py $O/k01.props --base $BASE --georank --out $O/k01_no_track.pkl && score k01_no_track $O/k01_no_track.pkl
```

### `k01_no_rank`

- **Started** 2026-12-22 17:25:44 (board clock); code `ec0432447f06`; output `7641b4c104ee`
- **Expected, written before the score:** OFFLINE. V3, background mask, LiDAR-only boxes, three-sweep pooling, geometry ranking and tracking, no setting changed; plus rows with one piece removed. Above the best part (f04: 21.62 / 38.07 / 40.98): 3D 24 to 27, BEV 40 or more, CD about 43. Without LiDAR-only boxes: about the same
- **Verdict:** For the record. OFFLINE. `k01_combo` without geometry ranking.
- **Commands:**

```
run python3 $X/propose.py $CFG --yolo $Y --size $O/size_virtuallidar.json --roadmap $O/road_s03b.pkl --calib $R/godeye/exp/calib_A.json --fuse --heads $O/heads.pkl --links $O/f09.links --bg $O/bg.pkl --seeds --out $O/k01.props
run python3 $X/assemble.py $O/k01.props --base $BASE --track --georank --out $O/k01_combo.pkl && score k01_combo $O/k01_combo.pkl
run python3 $X/assemble.py $O/k01.props --base $BASE --track --georank --no-seeds --out $O/k01_no_seeds.pkl && score k01_no_seeds $O/k01_no_seeds.pkl
run python3 $X/assemble.py $O/k01.props --base $BASE --track --out $O/k01_no_rank.pkl && score k01_no_rank $O/k01_no_rank.pkl
run python3 $X/assemble.py $O/k01.props --base $BASE --georank --out $O/k01_no_track.pkl && score k01_no_track $O/k01_no_track.pkl
```

### `k01_no_track`

- **Started** 2026-12-22 17:25:44 (board clock); code `ec0432447f06`; output `8e0fb74836cb`
- **Expected, written before the score:** OFFLINE. V3, background mask, LiDAR-only boxes, three-sweep pooling, geometry ranking and tracking, no setting changed; plus rows with one piece removed. Above the best part (f04: 21.62 / 38.07 / 40.98): 3D 24 to 27, BEV 40 or more, CD about 43. Without LiDAR-only boxes: about the same
- **Verdict:** For the record. `k01_combo` without tracking; its fit still uses offline headings and links.
- **Commands:**

```
run python3 $X/propose.py $CFG --yolo $Y --size $O/size_virtuallidar.json --roadmap $O/road_s03b.pkl --calib $R/godeye/exp/calib_A.json --fuse --heads $O/heads.pkl --links $O/f09.links --bg $O/bg.pkl --seeds --out $O/k01.props
run python3 $X/assemble.py $O/k01.props --base $BASE --track --georank --out $O/k01_combo.pkl && score k01_combo $O/k01_combo.pkl
run python3 $X/assemble.py $O/k01.props --base $BASE --track --georank --no-seeds --out $O/k01_no_seeds.pkl && score k01_no_seeds $O/k01_no_seeds.pkl
run python3 $X/assemble.py $O/k01.props --base $BASE --track --out $O/k01_no_rank.pkl && score k01_no_rank $O/k01_no_rank.pkl
run python3 $X/assemble.py $O/k01.props --base $BASE --georank --out $O/k01_no_track.pkl && score k01_no_track $O/k01_no_track.pkl
```

### `k011_no_rank`

- **Started** 2026-12-22 17:32:49 (board clock); code `5ef7cd20759a`; output `1cfb08f474d3`
- **Expected, written before the score:** The rule's one-out rows for ranking and tracking, all without LiDAR-only boxes
- **Verdict:** One-out: no ranking. Not shown better or worse than `k01_no_seeds` (3D -3.32 [-5.47, +0.03]). The ranking stays.
- **Commands:**

```
run python3 $X/assemble.py $O/k01.props --base $BASE --track --no-seeds --out $O/k011_no_rank.pkl && score k011_no_rank $O/k011_no_rank.pkl
run python3 $X/assemble.py $O/k01.props --base $BASE --georank --no-seeds --out $O/k011_no_track.pkl && score k011_no_track $O/k011_no_track.pkl
```

### `k011_no_track`

- **Started** 2026-12-22 17:32:49 (board clock); code `5ef7cd20759a`; output `8fddf85a06a2`
- **Expected, written before the score:** The rule's one-out rows for ranking and tracking, all without LiDAR-only boxes
- **Verdict:** One-out: no tracking. CD-AP -2.64 [-4.79, -0.69] is shown worse. Tracking stays.
- **Commands:**

```
run python3 $X/assemble.py $O/k01.props --base $BASE --track --no-seeds --out $O/k011_no_rank.pkl && score k011_no_rank $O/k011_no_rank.pkl
run python3 $X/assemble.py $O/k01.props --base $BASE --georank --no-seeds --out $O/k011_no_track.pkl && score k011_no_track $O/k011_no_track.pkl
```

### `k02_no_mask`

- **Started** 2026-12-22 17:34:13 (board clock); code `5ef7cd20759a`; output `dae9abc26574`
- **Expected, written before the score:** One-out: no background mask, so no LiDAR-only boxes either. Compare with k01_no_seeds. Lower if the mask earns its place
- **Verdict:** One-out: no background mask. Nothing shown (3D -2.95 [-5.79, +0.85]). The mask stays, because the rule asks for a piece to be shown harmful.
- **Commands:**

```
run python3 $X/assemble.py $O/f10.props --base $BASE --track --georank --out $O/k02_no_mask.pkl && score k02_no_mask $O/k02_no_mask.pkl
```

### `k03_no_pool`

- **Started** 2026-12-22 17:34:57 (board clock); code `5ef7cd20759a`; output `74c6929d7fc5`
- **Expected, written before the score:** One-out: no three-sweep pooling, no LiDAR-only boxes. Lower than k01_no_seeds if pooling earns its place
- **Verdict:** One-out: no sweep pooling. CD-AP -3.38 [-5.16, -1.89] is shown worse. Pooling stays.
- **Commands:**

```
run python3 $X/assemble.py $O/f04_lidarfirstp.props --base $BASE --track --georank --no-seeds --out $O/k03_no_pool.pkl && score k03_no_pool $O/k03_no_pool.pkl
```

### `k042_source_rank`

- **Started** 2026-12-22 17:37:54 (board clock); code `5ef7cd20759a`; output `96d8a3101569`
- **Expected, written before the score:** Rule point 6. k01_no_seeds with the ranking fitted on source labels. About level with the hand formula
- **Verdict:** **Not preferred under point 6: shown worse than `k01_no_seeds`** (3D -6.84 [-9.01, -3.73], BEV -8.88 [-12.47, -5.66], at 2, 5 and 10 s). The ranking was fitted on 4,494 source boxes, where it orders held-back boxes slightly better than the hand formula (average precision +0.61 [+0.14, +1.10]); it does not transfer. About a third of the BEV loss comes from boxes pushed under the 0.45 cut (without the cut 33.86 against 39.92). The same source test supports the hand formula itself: +3.13 [+2.30, +4.12] over plain confidence. The formula was proposed by an agent as an engineering default and has not been changed.
- **Commands:**

```
run python3 $X/assemble.py $O/k01.props --base $BASE --track --no-seeds --rank $O/rank_source.json --out $O/k042_source_rank.pkl && score k042_source_rank $O/k042_source_rank.pkl
```

### `k04_no_v3`

- **Started** 2026-12-22 17:38:39 (board clock); code `5ef7cd20759a`; output `c1d852725833`
- **Expected, written before the score:** One-out: the old box fit, no LiDAR-only boxes. Clearly lower
- **Verdict:** One-out: the old box fit. Strict 3D -7.06 [-11.44, -2.07] and BEV -8.92 [-14.85, -3.72] are shown worse. V3 is the piece that matters most.
- **Commands:**

```
run python3 $X/propose.py $CFG --yolo $Y --size $O/size_virtuallidar.json --roadmap $O/road_s03b.pkl --calib $R/godeye/exp/calib_A.json --links $O/f09.links --bg $O/bg.pkl --seeds --out $O/k04.props
run python3 $X/assemble.py $O/k04.props --base $BASE --track --georank --no-seeds --out $O/k04_no_v3.pkl && score k04_no_v3 $O/k04_no_v3.pkl
```

### `k05_live`

- **Started** 2026-12-22 17:43:30 (board clock); code `5ef7cd20759a`; output `597259eb79aa`
- **Expected, written before the score:** LIVE except the calibration: past sweeps only, road and background maps from March. All pieces, then one removed. Above f03ab_live_causal (11.39 / 26.76 / 39.64): 3D +4 to +7, BEV +5
- **Verdict:** For the record. LIVE, with LiDAR-only boxes: 18.31 against 18.28 without them.
- **Commands:**

```
run python3 $X/propose.py $CFG --yolo $Y --size $O/size_virtuallidar.json --roadmap $O/road_s03b.pkl --calib $R/godeye/exp/calib_A.json --fuse --roadmap $O/road_s02.pkl --bg $O/bg_s02.pkl --seeds --links $O/live.links  --out $O/k05.props
run python3 $X/assemble.py $O/k05.props --base $BASE --track --lag 0 --sure --georank --out $O/k05_live.pkl && score k05_live $O/k05_live.pkl
run python3 $X/assemble.py $O/k05.props --base $BASE --track --lag 0 --sure --georank --no-seeds --out $O/k05_live_no_seeds.pkl && score k05_live_no_seeds $O/k05_live_no_seeds.pkl
run python3 $X/assemble.py $O/k05.props --base $BASE --track --lag 0 --sure  --out $O/k05_live_no_rank.pkl && score k05_live_no_rank $O/k05_live_no_rank.pkl
run python3 $X/assemble.py $O/k05.props --base $BASE --georank --out $O/k05_live_no_track.pkl && score k05_live_no_track $O/k05_live_no_track.pkl
```

### `k05_live_no_seeds`

- **Started** 2026-12-22 17:43:30 (board clock); code `5ef7cd20759a`; output `4c910f635a7b`
- **Expected, written before the score:** LIVE except the calibration: past sweeps only, road and background maps from March. All pieces, then one removed. Above f03ab_live_causal (11.39 / 26.76 / 39.64): 3D +4 to +7, BEV +5
- **Verdict:** **Final live version by the rule.** The checker's one-vehicle test passed: with any single vehicle left out, strict 3D stays at 13.01 or more. Uses past sweeps only: V3 fit without offline headings, a road map and background mask from the March development sweeps (s02), three past sweeps pooled per car, geometry ranking, causal tracker. Against `f03ab_live_frame`: strict 3D +7.06 [+3.41, +11.07], BEV +10.79 [+5.47, +14.99], CD-AP +6.85 [+3.71, +10.10], all above zero at 2, 5 and 10 s. Against v5: +16.33 [+10.00, +23.67], +21.58 [+14.07, +28.87], +14.66 [+10.21, +19.32]. No difference from the offline `k01_no_seeds` is shown at all three block lengths, though its strict 3D is 4.99 lower and shown lower at 2 and 5 s. Limits: "live" means no future frame of the recording is used; it does not run in real time as written (roughly 0.6 s a frame taken one at a time, without the detector, against a sensor period of about 0.1 s; an indication from job `k11`, not a benchmark). The camera calibration is estimated from the scored recordings, and s02's own 24 frames see maps that include themselves. It finds 42 of 62 day cars and 4 of 10 night cars, so again the gain is placement and ranking.
- **Commands:**

```
run python3 $X/propose.py $CFG --yolo $Y --size $O/size_virtuallidar.json --roadmap $O/road_s03b.pkl --calib $R/godeye/exp/calib_A.json --fuse --roadmap $O/road_s02.pkl --bg $O/bg_s02.pkl --seeds --links $O/live.links  --out $O/k05.props
run python3 $X/assemble.py $O/k05.props --base $BASE --track --lag 0 --sure --georank --out $O/k05_live.pkl && score k05_live $O/k05_live.pkl
run python3 $X/assemble.py $O/k05.props --base $BASE --track --lag 0 --sure --georank --no-seeds --out $O/k05_live_no_seeds.pkl && score k05_live_no_seeds $O/k05_live_no_seeds.pkl
run python3 $X/assemble.py $O/k05.props --base $BASE --track --lag 0 --sure  --out $O/k05_live_no_rank.pkl && score k05_live_no_rank $O/k05_live_no_rank.pkl
run python3 $X/assemble.py $O/k05.props --base $BASE --georank --out $O/k05_live_no_track.pkl && score k05_live_no_track $O/k05_live_no_track.pkl
```

### `k05_live_no_rank`

- **Started** 2026-12-22 17:43:30 (board clock); code `5ef7cd20759a`; output `720fdeadde5f`
- **Expected, written before the score:** LIVE except the calibration: past sweeps only, road and background maps from March. All pieces, then one removed. Above f03ab_live_causal (11.39 / 26.76 / 39.64): 3D +4 to +7, BEV +5
- **Verdict:** For the record. LIVE, with LiDAR-only boxes, no ranking.
- **Commands:**

```
run python3 $X/propose.py $CFG --yolo $Y --size $O/size_virtuallidar.json --roadmap $O/road_s03b.pkl --calib $R/godeye/exp/calib_A.json --fuse --roadmap $O/road_s02.pkl --bg $O/bg_s02.pkl --seeds --links $O/live.links  --out $O/k05.props
run python3 $X/assemble.py $O/k05.props --base $BASE --track --lag 0 --sure --georank --out $O/k05_live.pkl && score k05_live $O/k05_live.pkl
run python3 $X/assemble.py $O/k05.props --base $BASE --track --lag 0 --sure --georank --no-seeds --out $O/k05_live_no_seeds.pkl && score k05_live_no_seeds $O/k05_live_no_seeds.pkl
run python3 $X/assemble.py $O/k05.props --base $BASE --track --lag 0 --sure  --out $O/k05_live_no_rank.pkl && score k05_live_no_rank $O/k05_live_no_rank.pkl
run python3 $X/assemble.py $O/k05.props --base $BASE --georank --out $O/k05_live_no_track.pkl && score k05_live_no_track $O/k05_live_no_track.pkl
```

### `k05_live_no_track`

- **Started** 2026-12-22 17:43:30 (board clock); code `5ef7cd20759a`; output `40777c9cb12e`
- **Expected, written before the score:** LIVE except the calibration: past sweeps only, road and background maps from March. All pieces, then one removed. Above f03ab_live_causal (11.39 / 26.76 / 39.64): 3D +4 to +7, BEV +5
- **Verdict:** For the record. LIVE, with LiDAR-only boxes, no tracking.
- **Commands:**

```
run python3 $X/propose.py $CFG --yolo $Y --size $O/size_virtuallidar.json --roadmap $O/road_s03b.pkl --calib $R/godeye/exp/calib_A.json --fuse --roadmap $O/road_s02.pkl --bg $O/bg_s02.pkl --seeds --links $O/live.links  --out $O/k05.props
run python3 $X/assemble.py $O/k05.props --base $BASE --track --lag 0 --sure --georank --out $O/k05_live.pkl && score k05_live $O/k05_live.pkl
run python3 $X/assemble.py $O/k05.props --base $BASE --track --lag 0 --sure --georank --no-seeds --out $O/k05_live_no_seeds.pkl && score k05_live_no_seeds $O/k05_live_no_seeds.pkl
run python3 $X/assemble.py $O/k05.props --base $BASE --track --lag 0 --sure  --out $O/k05_live_no_rank.pkl && score k05_live_no_rank $O/k05_live_no_rank.pkl
run python3 $X/assemble.py $O/k05.props --base $BASE --georank --out $O/k05_live_no_track.pkl && score k05_live_no_track $O/k05_live_no_track.pkl
```

### `k06_live_no_mask`

- **Started** 2026-12-22 17:50:20 (board clock); code `5ef7cd20759a`; output `ccd8b5ccf053`
- **Expected, written before the score:** LIVE one-out: no background mask and no LiDAR-only boxes. Compare with k05_live_no_seeds
- **Verdict:** LIVE one-out: no background mask. Nothing shown (3D +0.22, BEV -0.08, CD-AP -0.06), so the mask does nothing measurable here; the rule removes a piece only when it is shown harmful.
- **Commands:**

```
run python3 $X/propose.py $CFG --yolo $Y --size $O/size_virtuallidar.json --roadmap $O/road_s03b.pkl --calib $R/godeye/exp/calib_A.json --fuse --roadmap $O/road_s02.pkl --links $O/live.links  --out $O/k06.props
run python3 $X/assemble.py $O/k06.props --base $BASE --track --lag 0 --sure --georank --out $O/k06_live_no_mask.pkl && score k06_live_no_mask $O/k06_live_no_mask.pkl
```

### `k07_live_no_pool`

- **Started** 2026-12-22 17:52:47 (board clock); code `5ef7cd20759a`; output `b2b8dc20a397`
- **Expected, written before the score:** LIVE one-out: no pooling of past sweeps, no LiDAR-only boxes
- **Verdict:** LIVE one-out: no sweep pooling. Strict 3D -5.58 [-9.37, -2.40] and BEV -9.16 [-15.74, -4.17] are shown worse. Pooling is the largest single gain in the live version.
- **Commands:**

```
run python3 $X/propose.py $CFG --yolo $Y --size $O/size_virtuallidar.json --roadmap $O/road_s03b.pkl --calib $R/godeye/exp/calib_A.json --fuse --roadmap $O/road_s02.pkl --bg $O/bg_s02.pkl --seeds  --out $O/k07.props
run python3 $X/assemble.py $O/k07.props --base $BASE --track --lag 0 --sure --georank --no-seeds --out $O/k07_live_no_pool.pkl && score k07_live_no_pool $O/k07_live_no_pool.pkl
```

### `k051_live_no_rank`

- **Started** 2026-12-22 17:57:14 (board clock); code `5ef7cd20759a`; output `cedf26236750`
- **Expected, written before the score:** The live one-out rows without LiDAR-only boxes
- **Verdict:** LIVE one-out: no ranking. Nothing shown (3D -0.91, BEV -1.55, CD-AP -1.60).
- **Commands:**

```
run python3 $X/assemble.py $O/k05.props --base $BASE --track --lag 0 --sure --no-seeds --out $O/k051_live_no_rank.pkl && score k051_live_no_rank $O/k051_live_no_rank.pkl
run python3 $X/assemble.py $O/k05.props --base $BASE --georank --no-seeds --out $O/k051_live_no_track.pkl && score k051_live_no_track $O/k051_live_no_track.pkl
```

### `k051_live_no_track`

- **Started** 2026-12-22 17:57:14 (board clock); code `5ef7cd20759a`; output `131f0ce9d96e`
- **Expected, written before the score:** The live one-out rows without LiDAR-only boxes
- **Verdict:** LIVE one-out: no tracking. Strict 3D -4.00 [-7.84, -1.46], BEV -6.08 [-8.68, -1.89] and CD-AP -2.06 [-3.87, -0.38] are shown worse.
- **Commands:**

```
run python3 $X/assemble.py $O/k05.props --base $BASE --track --lag 0 --sure --no-seeds --out $O/k051_live_no_rank.pkl && score k051_live_no_rank $O/k051_live_no_rank.pkl
run python3 $X/assemble.py $O/k05.props --base $BASE --georank --no-seeds --out $O/k051_live_no_track.pkl && score k051_live_no_track $O/k051_live_no_track.pkl
```

### `k052_live_source_rank`

- **Started** 2026-12-22 17:58:38 (board clock); code `5ef7cd20759a`; output `2b771f74b846`
- **Expected, written before the score:** Rule point 6 for the live version
- **Verdict:** **Not preferred under point 6:** the source-fitted ranking is shown worse in CD-AP (-2.38 [-3.67, -1.01]); 3D and BEV are not shown at 10 s.
- **Commands:**

```
run python3 $X/assemble.py $O/k05.props --base $BASE --track --lag 0 --sure --no-seeds --rank $O/rank_source.json --out $O/k052_live_source_rank.pkl && score k052_live_source_rank $O/k052_live_source_rank.pkl
```

### `n01_live_s03maps`

- **Started** 2026-12-22 18:20:12 (board clock); code `7e0b7b55ace2`; output `39fb24f49f30`
- **Expected, written before the score:** Criterion in the log: on s04, none of 3D, BEV and CD shown worse than k05_live_no_seeds. Expected about level, since the two maps agree to about 1 cm
- **Verdict:** **The s03 maps work for the held-out live row, by the criterion fixed before the run.** `k05_live_no_seeds` with road and background maps from s03 instead of s02. On s04 alone nothing is shown worse at 2, 5 and 10 s: strict 3D 44.72 to 44.41 (5 s [-3.17, +1.90]), BEV 47.46 to 47.16 ([-3.15, +0.00]), CD-AP 24.93 to 24.54 ([-1.18, +0.29]). The BEV upper bounds sit exactly at zero, and s04 rests on four cars, so this shows no clear harm, not equality. **Its 20.18 strict 3D over all frames is not a result to quote, and does not reach the target of 20:** on s03 it uses a map of the same recording, so it is not live there, and the difference from 18.28 is not shown.
- **Commands:**

```
$D "export FINAL_DEV=1 MAPS=s03 YOLO_CACHE=$O/pkg_live.pkl.work/yolo.json CFG=$CFG PRED=$BASE OUT=$O/n01_live_s03maps.pkl; bash $R/godeye/exp/live/final.sh" && score n01_live_s03maps $O/n01_live_s03maps.pkl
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

## Input files of the final packages

The same name is the same file in every package. `final/` has all but `bg_s03_any.pkl`; `cand1/` has the calibration, the size and `road_s03b.pkl`; `live/` has all seven.

| file | sha256 | made by |
|---|---|---|
| `bg_s02_any.pkl` | `07a8356b222cbffa20c052dd63f06b321f42242bbc2274db6a451358c349e703` | `background.py --share s02` (job `f110_smoke`), the s02 entry stored under the key `any` |
| `bg_s03_any.pkl` | `d9bec0560140fff847fc2e57991f659c1e5c0badf6a934b42c9e1de916b5b43e` | the s03 entry of `bg.pkl` (`background.py` with its defaults, job `b01`: every fourth s03 sweep, 0.25 m voxels, occupied in at least half of them; 19,573 voxels), stored under the key `any` |
| `calib_A.json` | `a71d7456306c2831f26980dfd9142286698da7e955d962833f3eef76366c8f68` | camera calibration arm A, see `exp/calibration/README.md` |
| `clip_virtuallidar.json` | `65333ed9f40cb585936f2f61c9a3e38c646030bf88d7b0b48d25c27f8a54d424` | `source_sizes.py`: 1st to 99th percentile of the same cars |
| `road_s02.pkl` | `38e77a529ed109b4aac61651d703c917ecb730a00ff6b7a4551fabf32dc619d7` | `roadmap.py --share s02` (job `f03ab`): 24 March development sweeps |
| `road_s03b.pkl` | `c0f8e956ee1e21707f48f4787f8b93f915eb2c8700fd78bda6df42d6dbe34c66` | `roadmap.py --share s03` (job `c03aah`): every fourth s03 sweep |
| `size_virtuallidar.json` | `1d57a6dca300a6102ec56bb3cf550282625e4c3525375aa4e87c5e8c80cd8f51` | `source_sizes.py`: median DAIR LiDAR-frame training car |

`bg.pkl`, the source of `bg_s03_any.pkl`: `35fd5e0ef439594f41c19444c6996b68fc58e2d0b1673f2309c06740419eaf03`.

## Head-only training pilot: what ran

Jobs `l_h0` to `l_h8`, 22 Dec 2026 from 18:26:59 (board clock). A first try at 17:13 stopped at its gate on a precision mismatch, before any training. Scripts frozen in `~/godeye/out/exp/headtrain/code/`:

- `train_head.py` `49e4a37d40128f755911290015b7e9cbbf595b01079d4bcbb78c722768fa75b4`: commit `0032d13` of branch head-training, unchanged.
- `cache_features.py` `c127406c914fd74dcdf3105ff2b87aa66ec18ac4957e2a10bf2205fc33b30634`: the same commit plus one changed line (`exp/headtrain_patch/`), which compares the cached features in the head's own precision.

Commit `47284f5` fixes the same mismatch more generally; it did not run. Limits known beforehand: the teacher is run `c01`, not a later one, and the features use the shipped camera calibration.

**Result: the pilot did not produce a usable detector.** Scored frames 1339-2159 only (821 frames, 1,672 cars); trained on 564-1183; one seed. The gate passed (3.78 GiB, 27 minutes projected), each training took about a minute for 620 steps, and every frozen tensor stayed identical. The unchanged head equals the stored detector outputs on all 821 frames.

| head | 3D@.5 | BEV@.5 | CD-AP | recall, 1 FP/frame | car boxes |
|---|---|---|---|---|---|
| unchanged | 0.00 | 0.16 | 0.96 | 12.1 | 400 |
| trained on its own confident cars | 0.05 | 0.18 | 2.10 | 17.3 | 1,057 |
| trained on the teacher's cars (`c01`) | 0.10 | 1.22 | 3.21 | 19.4 | **68,142** |
| the teacher itself (`c01`) | 4.02 | 14.91 | 17.32 | 41.7 | 1,540 |

Teacher-trained against unchanged: CD-AP +2.25 [+0.55, +3.84] and BEV +1.07 [+0.02, +6.23] at 5 s blocks, above zero at 2 and 10 s too; strict 3D is not shown. Teacher-trained against self-trained: CD-AP +1.11 [+0.38, +1.75]; BEV and 3D not shown. The teacher itself is 14.11 [+9.24, +21.60] CD-AP points above the head trained on it. **These gains must not be read as success:** the teacher-trained head emits about 83 car boxes a frame, 52,765 of them above 0.45, so it has lost its selectivity. A likely cause, not tested, is the loss: cells without a teacher box count as unknown, not as background, and are held only weakly to the old score. The safety probe looked at the first 50 steps only and saw nothing. The box counts are totals before the range filter.

## Rehearsal of the held-out test, 22 Dec 2026, 18:53 to 19:14 (board clock)

A technical rehearsal on development frames 1327-1866 (540 frames, 1,470 cars, 31 distinct cars). Held-out script at commit `4c8574a`, packages at `01fdf11`. It ended with REHEARSAL_DONE at the first attempt, in 20 min 34 s. Lowest available memory was 3.4 GiB, no step ran out of memory. Files: `exp/rehearsal/`.

| system | 3D@.5 | BEV@.5 | CD-AP |
|---|---|---|---|
| detector, shipped calibration | 0.00 | 0.16 | 1.24 |
| detector, corrected calibration | 0.00 | 0.07 | 1.27 |
| v5 | 4.26 | 16.69 | 21.70 |
| candidate 1 | 24.17 | 29.57 | 29.82 |
| final (offline) | 26.35 | 31.05 | 31.55 |
| live | 30.65 | 37.20 | 37.58 |

**These are not results to quote.** The frames are part of the development set on which every choice was made; the strict 3D values above 20 describe this easier third of it, not the whole set (19.44, 23.26 and 18.28 there). The final version is not shown to beat candidate 1 here (strict 3D +2.18 [-3.60, +8.94], method C, 5 s). The live row's lead over the final one is not shown in strict 3D or BEV. The choice of the final version was fixed before and does not change.


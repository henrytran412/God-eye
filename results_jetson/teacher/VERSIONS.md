# Every version tried, and every place where target labels guided a choice

As of 1 January 2027. All scores are from development frames 540-2159 of TUMTraf, one intersection. Nothing here is a new score.

- **86 versions until 23 December, and versions 1 to 12 since then.** Three of these twelve passed all their marks: version 5, called T4b (offline), version 11 (offline, T4b with two repairs) and version 12 (live).
- **No version reads a target label when it makes boxes.** The first eight had car sizes set near the target's (row 7), which is a leak. And labels guided which parts stayed, which ideas came next and how we score. Section 3 lists 46 such places.
- **So every number on these frames is a development result.** Written marks and single runs limit the damage, they do not remove it. Only data that guided nothing can test the method: frames 0-539 (with the limits in section 4) and the second intersection.
- **All twelve are used.** Until the freeze on 17 January nobody scores another version. Version 11 goes into it as the offline version, version 12 as the live one.
- **Version 11 passed in the checked scorer, which decides. In the common evaluator it would miss two marks,** both about strict 3D in short day recordings. Both final tests use the common evaluator (section 2).

## 1. The 86 versions until 23 December

Counted as the checker did in [Method and results](../../notes/METHOD_AND_IMPROVEMENT.md): 14 in October, 5 in the position study, 66 on 22 December and one more after the final rule. On 22 December an expectation was written before each score, but no pass mark. In October nothing was written down before.

"Live" uses past frames only, "offline" may use later ones. Single scores are in [RESULTS.txt](RESULTS.txt) (October) and [EXPERIMENTS.md](EXPERIMENTS.md) (22 December).

| Group | Versions | What was asked | Outcome | Count |
|---|---|---|---|---:|
| **October** (commits `f600160`, `6c76e9a`) | | | | **14** |
| First fit, four ways to join it with the detector | `yolo_teacher`, `yolo_refine`, `yolo_union`, `yolo_both` | Do 2D boxes plus LiDAR points find the missed cars? | Yes. Used further with the teacher's boxes alone | 4 |
| Box moved until it matches the 2D box | `yolo2_teacher`, `yolo2_refine`, `yolo2_union`, `yolo2_both` | Does the picture correct the place? | Kept | 4 |
| Road directions, car height | `yolo3_src_roads`, `yolo3_tgtH_roads`, `yolo3_tgtH_noroad` | Do fixed road directions or a measured height help? | Road directions dropped. Height from source labels | 3 |
| Source sizes, trucks | `yolo4_src`, `yolo4_src_truck` | All sizes from source labels; add YOLO's trucks? | Trucks dropped | 2 |
| Road-plane boxes for cars with few points | `yolo5_mono` | Can the other 2D boxes be used? | Kept: this is v5 | 1 |
| **Position study** (22 December, 3,402 cars already found) | V1 to V5 | Which fit places a known car best? | V3 chosen. V4 and V5 were level with it | **5** |
| **22 December** (#7) | | | | **67** |
| Car size | `c01_size_lidarlbl` | DAIR's LiDAR labels instead of its camera labels? | Kept | 1 |
| Road map | `c02b_roadmap`, `c02bc_roadshared`, `c03aah_roadgrow`, `f10c_oldmap`, `f10c_oldmap_T` | One map for a recording, or one dry map for all? Holes filled? | Shared dry map kept, filled map kept without a gain | 5 |
| Visible sides, 2D edges | `c03a_map_faces`, `c03ab_cal_faces`, `c07_edges` | Trust the sides that the LiDAR sees? Shift the 2D edges? | Dropped | 3 |
| Camera calibration | `c03aa_cal_map`, `c03aad_calA`, `c03aae_calB` | Does a calibration repaired without labels help? | Kept (A). B only reported | 3 |
| Tracking on the old fit | `c03aai_track`, `f01_parked_T`, `f02a_still_T`, `f03b_causal`, `f03b_delay05` | Do tracks help? Heading of standing cars from piled-up points? | Tracking kept. Standing cars dropped: one car made the gain | 5 |
| New box fit (V3) | `f02b_v3`, `f02b_v3_track`, `f02bz_v3_track`, `f02c_v3_nohead`, `f02c_v3_nohead_track`, `f09_heights`, `f09_heights_T` | LiDAR sides set the distance, the picture the rest? One height per track? | Fit kept, the largest single step. Height per track dropped | 7 |
| Live tracking | `f02d_v3_causal`, `f02d_v3_delay05`, `f03ab_live_frame`, `f03ab_live_causal`, `f03a_causal_sure`, `f03a_causal_sure_ownxy` | What is left with past frames only? | One live tracker kept (`f03a_causal_sure`) | 6 |
| Trucks and buses | `f03_heavy`, `f03_heavy_T`, `f10b_heavy`, `f10b_heavy_T` | Add them with source sizes? | Dropped | 4 |
| Still background | `f04_lidarfirst_T` | Points outside the still background first, plus LiDAR-only boxes? | Background kept, LiDAR-only boxes left out | 1 |
| Crop, second try | `f06_nocrop`, `f06_nocrop_T`, `f07_retry`, `f07_retry_T` | Keep the edge of the 2D box? Try rejected fits again? | Dropped | 4 |
| Order of the boxes | `f08_georank`, `f08_combo1` | Score from overlap and points? | Kept, without the second try | 2 |
| Three sweeps together | `f10_pool`, `f10_pool_T` | Do more points per car help? | Kept | 2 |
| Larger 2D detector | `f12_m1280`, `f12_m1280_T`, `f13_x1280`, `f13_x1280_T` | Larger pictures, larger YOLO? | Not built on: strict 3D higher, but fewer cars found | 4 |
| Offline combination, and one part left out | `k01_combo`, `k01_no_seeds`, `k01_no_rank`, `k01_no_track`, `k011_no_rank`, `k011_no_track`, `k02_no_mask`, `k03_no_pool`, `k042_source_rank`, `k04_no_v3` | Do the kept parts add up? | **`k01_no_seeds` is December's offline version** | 10 |
| Live combination, and one part left out | `k05_live`, `k05_live_no_seeds`, `k05_live_no_rank`, `k05_live_no_track`, `k06_live_no_mask`, `k07_live_no_pool`, `k051_live_no_rank`, `k051_live_no_track`, `k052_live_source_rank`, `n01_live_s03maps` | The same with past frames only | **`k05_live_no_seeds` is December's live version** | 10 |

**Scored, but not among the 86:**

- **The detector itself:** unchanged (`baseline`, `a0_baseline`, `r0_baseline`) and with the repaired calibration (`c05_det_calA`, worse).
- **Repeats of v5** (`a1_v5_stored`, `a2_v5_refit`, `r1_v5`) and its two halves (`c00_v5_lidar_only`, `c00_v5_mono_only`).
- **Four oracles in October** that took the 2D boxes from labels (`oracle_m90`, `oracle_0`, `oracleB_fix`, `oracleB_fit2d`).
- **16 settings of the September repairs** of the detector, seven of them on 400 frames only ([Attribution](../repair/ATTRIBUTION.md)). None worked.
- **Two heads of the detector trained on the Jetson** (#8). Not usable.

## 2. Versions 1 to 12 since 31 December

Checked scoring (`evaluate_checked`): cars only, cars labelled only for the north LiDAR excused. Cells: strict 3D / BEV / centre distance. "Shown" means that the 95% interval stays above zero with blocks of 2, 5 and 10 s. "Night found" is the share of night cars found with one limit for day and night. The marks of versions 5 and 6 still let the night choose its own limit: there both rise from 35 to 69.

Reference for versions 1 to 3 is `k01_no_seeds`: 27.45 / 49.36 / 48.67, night cars found 35.0.

| | What was asked | Mark, fixed before the score | Score | Night found | Outcome | |
|---|---|---|---|---:|---|---|
| **1** `t1_both` | Both LiDARs instead of the south one | Strict 3D shown, also without any one vehicle. BEV and centre distance not shown worse | 35.55 / 60.57 / 49.78 | 35.0 | **Missed.** Strict 3D shown with 2 s blocks only. BEV is shown. Used as the base anyway | #14 |
| **2** `t1_north` | The north LiDAR alone | The same | 28.65 / 47.87 / 47.37 | – | **Missed** | #14 |
| **3** `t4_combo` | Average our positions with a PointPillars trained on DAIR | Strict 3D shown, also without any one vehicle | 18.87 / 68.31 / 58.19 | – | **Failed,** strict 3D shown worse | #15 |
| **4** the vote | PointPillars only changes the order of our boxes | First a check on DAIR: order at least 0.03 AUC better | *35.20 / 68.45 / 53.76* | – | **Failed its check** (+0.003). Never scored officially. The numbers are from a diagnosis with labels before the rule, and count as a used version | #17, #20 |
| **5** `t4b` | PointPillars finds cars, our own fit places them. Against version 1 | Strict 3D not shown worse and at most 0.5 lower. Centre distance and night cars found both shown better, in both scorings | **35.70 / 62.86 / 55.76** | **65.8** | **Passed.** Strict 3D does not rise | #18 |
| **6** `t2_south2` | The second camera. Against version 1 | Night cars found +5 with a limit of the night's own, two vehicles never found before, strict 3D and BEV at most 0.5 lower | 35.35 / 60.29 / 58.75 | 39.6 | **Failed.** The night mark is met by its own rule (35.3 to 69.1). With one limit it would be missed: +4.7, or +3.0 with no car excused. All marks are met if cars with a north label only are excused. If not, BEV falls by 1.36 | #19 |
| **7** `v7a` | T4b with points outside the picture. Against T4b | BEV and centre distance shown, strict 3D at most 0.5 lower, night not lower, both scorings | 34.96 / 62.82 / 58.58 | 72.2 | **Missed:** BEV flat, strict 3D -0.74 | #27 |
| **8** `v8_cut` | T4b with the second camera's cars that hold 5 points. Against T4b | Night cars found +3, also without the biggest car. Strict 3D and BEV at most 0.5 lower, both scorings | 35.54 / 62.45 / 60.15 | 67.9 | **Missed:** night +2.1 and +0.6 | #27 |
| **9** `v9_beams` | T4b in a new order, from beams that pass through a box | Proven: strict 3D shown in both scorings. Adopted: higher in both, shown with 2 s blocks | 32.96 / 62.83 / 56.64 | 66.3 | **Failed,** strict 3D shown worse with 2 and 5 s, although the check on DAIR passed | #26 |
| **10** `live_both` | The live version with both LiDARs and T4b's cars. Against `k05_live_no_seeds` (21.87 / 47.75 / 45.94, night 33.8) | BEV and centre distance shown, strict 3D at most 0.5 lower, night +10 and higher without the biggest car, both scorings | 22.93 / 55.39 / 53.07 | 57.3 | **Failed, by one mark:** BEV is not shown if cars with a north label only are not excused | #31 |
| **11** `v11` | T4b with a repaired road map and with the driving directions of earlier cars for cars that wait. Each recording is made alone. Against T4b made the same way (34.67 / 62.92 / 55.77, night 65.8) | Long recordings: strict 3D, BEV and centre distance not shown worse and at most 0.5 lower, night found at most 1 point lower, also without the biggest car. Windows of 27 s: by day strict 3D higher on average and in 5 of 8, centre distance at most 0.5 lower. At night strict 3D at most 1 lower. Both north rules | **35.61 / 62.86 / 56.77** | **69.3** | **Passed.** Day windows, strict 3D: 24.87 to 25.63, higher in 6 of 8. **In the common evaluator these two marks would be missed:** 22.30 to 20.86, higher in 2 of 8. The offline version for the freeze | #49, judged by #47 |
| **12** `live_closer` | The live version repaired with past data, to agree with T4b's boxes. Against version 10 | Strict 3D +2 and shown with 2 s blocks, BEV and centre distance not shown worse, night found at most 1 point lower, both scorings. No box may use a later frame | **28.43 / 57.63 / 53.90** | **62.0** | **Passed.** Strict 3D +5.5, shown at all three. The live version for the freeze | #36 |

**Three of these verdicts depend on the scorer (versions 6, 7 and 11), and one gets weaker (version 12).** The checked scorer drops every box with a confidence of 0.45 or less, the common evaluator keeps them. All verdicts above stay, because the checked scorer was the written rule. From the [comparison table](comparison-table.md), north-only cars excused / not excused, bold = shown:

| Change in the common evaluator | Strict 3D | BEV | Centre distance | Night found | Its marks there |
|---|---|---|---|---|---|
| Version 6 against version 1 | **+2.3** / **+1.8** | **+8.6** / **+7.3** | **+8.9** / **+6.4** | +4.7 / +3.0 | The one it missed, BEV, would be met. Its night mark used the night's own limit and is met. With one limit, as shown here, +5 is missed |
| Version 7 against T4b | +1.3 / +1.2 | **+2.8** / **+2.7** | **+2.8** / **+2.7** | **+6.3** / +5.6 | All would be met, as far as computed (centre distance without any one car was not) |
| Version 8 against T4b | +1.0 / +0.6 | **+4.2** / **+3.1** | **+4.4** / +2.4 | +2.1 / +0.6 | Still missed, at night |
| Version 9 against T4b | -1.3 / **-2.1** | +1.1 / +0.2 | +0.8 / -0.3 | +0.5 / +1.7 | Still failed |
| Version 12 against version 10 | +2.5 / +2.4 | +1.1 / +1.2 | +0.8 / +1.2 | +4.8 / +3.9 | All met, but only just: strict 3D is above zero with 2 s blocks (+0.3 and +0.2), not with 5 or 10 s |
| Version 11 against T4b, each recording alone | -0.2 / -0.2 | +0.6 / +0.4 | **+1.0** / **+0.8** | **+3.5** / +3.6 | **Two would be missed.** In the day windows strict 3D falls by 1.4 (1.3 with no car excused) and is higher in only 2 of 8. Most of it comes from one window (from 1000: 35.8 to 26.4) |

**We did not switch.** Versions 6 and 7 would pass more marks in the common evaluator, but the checked scorer was named as the one that decides on 31 December at 18:10, before these numbers were seen. So T4b stayed the offline candidate until version 11 passed. Choosing another scorer now would be one more choice guided by labels.

**With version 11 the same rule works in our favour, and we say so.** It passes in the scorer that decides and would fail in the other one. Going back to T4b because of that, or changing the scorer, would again be a choice by labels. So the one-time tests may show less strict 3D than T4b would have.

**Ideas that ended before any score:** cars proposed by the LiDAR (T3, failed its check on inserted cars, #16), keeping a found car until the beams say it left (failed at night, #22), cars at the picture's edge (T6, not built, #26), a second new order of the boxes (failed on DAIR, #26), the detector's headings for the live version (too few cars for the check, #31), D-FINE as image detector (failed on DAIR, #29).

**Scored without a number, because they are not versions of our method:** the unchanged detector with the north and with both LiDARs (#14), PointPillars alone with the south, the north and both LiDARs (#15), CPD with its published settings and both or one LiDAR (#30), CPD with settings chosen on DAIR (#32), the control of T1 with the south LiDAR, which gave December's boxes exactly (#14), T4b with each recording made alone, as the reference for version 11 (#49), and the unchanged detector with the brightness of the LiDAR points matched to DAIR's (#50).

## 3. Every place where target labels guided a choice

**Direct:** something was kept, dropped or chosen with its score, or another measurement with labels, in hand. **Idea:** labels showed a loss, and the next idea came from it. **Scoring:** the way we measure was changed after looking at labels or scores.

### September and October

| | What was seen | What was decided because of it | Kind |
|---:|---|---|---|
| 1 | With all 2,160 frames, 0-539 included: perfect headings bring almost nothing, missed cars cost most | Stop repairing headings, look for the missed cars | Idea |
| 2 | Scores of the nine September repairs | All dropped. A separate label-free method instead of a repaired detector | Direct |
| 3 | 2D boxes from labels, box turned by 0 or 90 degrees: BEV 6.43 against 0.004 | The meaning of the heading angle. Source labels say the same | Direct |
| 4 | Our fitted centres were 1.7 m off the labelled ones; the repair was tried on 2D boxes from labels first | Box moved to match the 2D box. Kept after its score (centre distance 14.7 to 24.1) | Idea, direct |
| 5 | Scores of four ways to join our boxes with the detector's | Our boxes alone | Direct |
| 6 | Road directions lower BEV from 18.6 to 14.2 | Dropped | Direct |
| 7 | The first car sizes were set near the medians of the target labels: **a leak** | Found and replaced by source sizes from the third round on. All eight versions of rounds 1 and 2 carry it | Direct |
| 8 | Widths measured by the LiDAR, compared with target labels | Not used, source width instead | Direct |
| 9 | Scores of v4 and v5 | v5 became the headline | Direct |

### 22 December

| | What was seen | What was decided because of it | Kind |
|---:|---|---|---|
| 10 | Target cars are nearer to DAIR's LiDAR labels (1.87 m wide) than to its camera labels (1.70 m) | Size from the LiDAR labels. The values are source values, the choice between the two was informed | Direct |
| 11 | Labelled boxes did not fall on the 2D boxes of the picture | Look for an error in the camera calibration. The repair itself uses no label | Idea |
| 12 | An error budget showed a few boxes far too low | Holes in the road map filled | Idea |
| 13 | Scores of five fits on cars that were already found | V3 chosen, then used everywhere | Direct |
| 14 | Scores of every part, one after the other | Kept: shared road map, tracking, V3, still background, three sweeps, new order. Dropped: the parts marked so in section 1 | Direct |
| 15 | Live tracking fell in strict 3D because new tracks got false headings | A heading counts only if the speed is beyond 3 sigma | Idea, direct |
| 16 | **The order formula fitted on source data scored 6.8 lower in strict 3D than the one written by hand** | The hand-written one stayed. The rule had preferred the source one unless it was shown worse | Direct |
| 17 | Strict 3D rose with the larger 2D detectors, but cars found fell by 9 points | Not used | Direct |
| 18 | LiDAR-only boxes added nothing | Left out of the combination, decided before the combination was scored | Direct |
| 19 | Scores of the combination | `k01_no_seeds` and `k05_live_no_seeds` chosen by a rule written before. Which of two interval programs decides was settled only after the first scores, and the offline choice was very close | Direct |

### 23 to 31 December: what came next

| | What was seen | What was decided because of it | Kind |
|---:|---|---|---|
| 20 | Labelled night cars: 679 of 1,009 have no 2D box, 571 of these are inside the second camera's picture, 549 have 5 points or more | The order of the work: second LiDAR, second camera, LiDAR proposals, LiDAR detector, and so on | Idea |
| 21 | T1 missed its strict 3D mark, but scored higher in all three measures | Both LiDARs are in every version from 4 on all the same | Direct |
| 22 | T4's score: PointPillars finds the right cars and places them badly | T4b: let it find and let our fit place | Idea |
| 23 | Its score orders our day boxes better than ours (AUC 0.72 against 0.58) | The vote. Measured with labels first, then dropped by its DAIR check, against its good target score | Idea |
| 24 | Night cars found by PointPillars on 70 sweeps: 59% with cut points, 69% with all | Version 7 | Idea |
| 25 | T2's score: most of its added boxes are weak | Version 8 takes only those with 5 points or more | Idea |
| 26 | Road height, a fit for two LiDARs, the time between the LiDARs, car size from points: nothing to gain, measured with labels | None of the four was built | Direct |
| 27 | Of 277 night views that are still missed, 180 belong to cars found earlier or later | Keep a found car until the beams say it left. Dropped by its own check, without labels | Idea |
| 28 | An error budget of T4b: the order of the boxes costs most in strict 3D (16.8) | Two new orders tried, one scored as version 9 | Idea |
| 29 | Perfect boxes at the picture's edge would bring 2.2 | T6 not built | Direct |
| 30 | Scores of versions 7, 8 and 9 | **T4b is the offline candidate.** Work on the order of the boxes ended at this junction | Direct |
| 31 | The same parts had scored well offline on the same frames | The parts of version 10 | Direct |
| 32 | Version 10 is 12.8 behind T4b in strict 3D | Version 12 was built to close this gap. Its repairs were chosen against T4b's boxes, not against labels | Idea |
| 33 | Version 12's score | It is the live version for the freeze | Direct |
| 34 | T4b's limit for one false alarm per frame is 0.37 | The check of the newer image detector, a part of version 11, counts new boxes above 0.35 | Direct |
| 35 | Two fast builds of YOLO against the present one: the smaller one moves BEV by 1.7 | The larger one runs on the Jetson. The marks for the engines, fixed before their scores, and the outcome are in T8_SPEED.md (#46): LiDAR detector in FP16, image detector in FP32. No score of this page uses it | Direct |
| 36 | CPD with its published settings finds 13% of the cars | A second run with settings chosen on DAIR, so that the comparison is fair. This helps the other method, not ours | Idea |

### The scoring

| | What was seen | What was decided because of it | Kind |
|---:|---|---|---|
| 37 | Trucks and buses counted as cars; more cars have a label only for the north LiDAR (853 sightings by the first count, 1,357 by the present one) | Cars only, and those cars excused. Decided on 23 December, before any version used the north LiDAR. December's offline version rose from 23.3 to 27.5 without any change, so the goals were raised by 4. **The excuse helps versions with the north LiDAR more** (2.1 against 1.0 in strict 3D), so both ways are always shown | Scoring |
| 38 | After the scores of T1, T2 and T4b: seven cars change their label ID, and the night's own limit counts every weak box | One car is one car (night: nine, not ten), and one limit for day and night. This cut T2's night gain from 34 to 5 points and T4b's from 34 to 31. Later marks use it | Scoring |
| 39 | T4b's BEV gain is clearer in the common evaluator than in the checked scorer | The checked scorer decides until the freeze, the common evaluator serves the tables over two intersections. Both are always shown | Scoring |
| 40 | The second camera and the uncut points (versions 6 and 7) fail in the checked scorer and look good in the common evaluator | The verdicts stay, and the scorer that decides was not switched | Scoring |
| 41 | The same scores | **An extra question for unseen data comes from them:** T4b plus the second camera in the one-time test on frames 0-539. The idea comes from scores on development labels. Only the answer will be new, and the question is written down before those labels are opened. Uncut points were planned as a second question at the second intersection and dropped by a check without labels: they add only 0.8% cars there, and 5% was the mark (#37) | Idea |
| 42 | 687 of 690 of our day boxes without any label near stand on real cars | A tool to list such cars by hand (#23). No score uses the list, because it comes from our own boxes | Scoring |

### 1 January: short recordings

| | What was seen | What was decided because of it | Kind |
|---:|---|---|---|
| 43 | T4b made from 27 s alone, scored with labels on 11 development windows: by day it loses 7 points in strict 3D and 7 in centre distance, at night nothing (#34) | The chances in the protocol of the one-time test were estimated with such windows (#35). Centre distance against PointPillars alone moved from claim 3 to claim 5 | Idea |
| 44 | The same loss, and a test with labels that the scores cause most of it | **A rule for cars that wait while a short recording cuts their visit** (#38). The rule itself was chosen without labels, by agreement with T4b from the long recordings. It failed its written gate, so it is not in T4b. It may become a row without a claim in both final tests. The work on headings in short recordings comes from the same loss. It is now a part of version 11 (#45) | Idea |
| 45 | T4b against version 1 in the 11 windows, at night: -3.5 in the checked scorer and +12.7 in the common evaluator, because few cars decide there | One mark of version 11 was made easier on 1 January at 05:52, before its score: a fall at night counts only if it does not hang on one car. It made no difference, the old mark would have been met too (+0.51) | Scoring |
| 46 | Version 11's score | It replaces T4b as the offline version for the freeze | Direct |

**One more look with labels, which chose nothing.** On 1 January the chances in the protocol of the one-time test were estimated again, now from version 11's own windows (#51). For that, two reference rows were scored on the 11 development windows for the first time: PointPillars with the repaired road map, and version 11 before the detector's cars are added. Neither is a version to choose from. The order of the claims stayed the same.

**Numbers whose origin nobody wrote down:** YOLO's limit of 0.30, the weight of 0.6 for road-plane boxes, and the limits for car size (length 3.6-5.6 m, width 1.6-2.2 m, height 1.35-2.4 m). The size limits stand next to the leak of row 7 in the code, so they may come from target labels. In v5 they touched at most 2.1% of the boxes. They are still in the code of our present versions.

## 4. What speaks for the results, and what does not

- **I found no sweep of a constant against target labels** after the September repairs. What labels chose are whole parts: kept or dropped. The records before the first commit of October are missing, so this cannot be proven for v1 to v3.
- **Since 31 December each version has its marks in writing before its score, and one scored run.** Eight of eleven official runs missed or failed, and all are reported.
- **A check on source data is no proof.** It stopped the vote and let version 9 through, which then failed.
- **86 versions on the same 79 cars are many.** Our intervals cover the traffic in these recordings. They do not cover this search.
- **Frames 0-539 are not untouched.** No version of ours was ever fitted or scored there. But their labels are part of the September analysis of all 2,160 frames, of the first size medians and of the check of the heading angle, and the unchanged detector was scored on them ([protocol](HELDOUT_PROTOCOL.md)).
- **Two scores were seen by accident.** First, on 1 January at 04:15 another agent (Scarlet) saw a partial score of the run with brightness times 2.5 on 540 development frames by accident, before the prediction, and told nobody the values. That run is the unchanged detector, not a version of ours, and nothing was decided from it. The marks for brightness at RESOLVE had been pushed at 04:02 (#37).
- **Second, a score of version 11 was seen once more.** On 1 January at about 08:53, after version 11 had been judged (08:42), Scarlet saw its scores again on 540 development frames, because its stored boxes stood in a test bench as a stand-in. Nothing was chosen or changed because of it. The bench now refuses real box files (confirmed on 1,050 of them at 10:05).
- **Second intersection (RESOLVE):** labels were opened for one recording, which will never be scored (#25). The others are closed.

## Not checked

- Made from our notes, reports, commits and the lead's log. A choice that nobody wrote down is not here.
- The count of 86 was taken over. I sorted the names into groups, and the groups add up to it. Scores were copied, not computed again.
- How much of our gain comes from choosing on the same frames is unknown. Only the one-time test and the second intersection can show it.

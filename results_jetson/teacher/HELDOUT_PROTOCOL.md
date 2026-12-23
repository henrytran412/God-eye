# Held-out test of the label-free teacher: protocol

Commit this, with the blanks filled, **before** the run. Frames **0-539** of the converted
TUMTraf set (sequences s01 and s02) are scored **once**, by `code/edge/jetson_patches/heldout_eval.sh`.
It is a test at the same site, in which some systems adapt to the unlabeled test recording, on frames
whose labels have been seen in aggregate.

## Systems

Three are compared (`baseline`, `v5`, `final`). `live` is descriptive or carries its own claim, as
chosen below. The others are **descriptive only**: no claim rests on them.

| name | what it is | camera calibration | road height | uses later frames |
|---|---|---|---|---|
| `baseline` | V2XFusion INT8, unchanged: the stored `tumtraf_int8_outputs.pkl` | shipped | - | no |
| `baseline_cal` | *descriptive:* the same model and weights, only the camera calibration corrected | corrected | - | no |
| `live` | the live version (run `k05_live_no_seeds`): a frame's boxes use that frame and earlier frames of its recording, never later ones. Its road and background maps were made beforehand from s03, recorded later than these frames, so they show a prepared map, not one from the past. Run time is not measured and real-time operation is not claimed | corrected (offline) | one map from s03 | no (calibration and maps prepared beforehand) |
| `cand1` | *descriptive:* the earlier final candidate (V3 fit + tracking, run `f02bz`), so that the choice between it and `final` can be seen | corrected | one map from s03 | **yes (offline)** |
| `v5` | teacher frozen at commit `f600160` (`teacher_runs_v5.sh` arguments, `--start 540` changed to `--start 0`) | shipped, because it is frozen | each sweep's own | no |
| `final` | one configuration chosen on development frames 540-2159, frozen as a folder | corrected | one map from s03 | **yes (offline)** |

- **`final` is offline:** its tracks and headings use later frames, so it is not what a live roadside
  unit could produce. `final - v5` compares two whole systems (calibration, road map, size prior,
  box fit, tracking), not one change.
- **`final` adapts to the recording it is scored on:** its background map comes from every fourth
  LiDAR sweep of that recording (every sweep if it has fewer than 100), later ones included, and its
  pooled sweeps are aligned from the recording's own tracks. No label is used.
- **Headings are shared between recordings of the same site** (`final`, `cand1`): a box's likely
  heading may come from tracks in the other recording of the run.
- **Non-car boxes:** `v5`, `cand1`, `final` and `live` keep the detector's stored non-car
  predictions. Some of those classes (van, truck, bus) count as KITTI Car in the IoU metrics.
- **How `final` was chosen:** by a rule written before the last development runs were scored. Its gain
  over `cand1` (3.8 points of strict 3D AP) was above zero with 2 and 5 s blocks; with 10 s blocks two
  bootstrap implementations disagreed. `cand1` is included so that the choice can be judged.
- **Road map:** every fourth LiDAR sweep of recording **s03** (4 May 2022, frames 564-1596),
  unlabeled, used for every recording.
- **Corrected calibration:** estimated without labels from **development recordings**. Intrinsics and
  pose for s02 and s03 were fitted to road paint seen in s03; s04 instead applies an image
  registration to s03 on the shipped day values. s01 has none until step 0.
  **The calibration is offline for every corrected system** (`baseline_cal`, `cand1`, `final`,
  `live`): it is fitted on whole development recordings and, for s01 and s02, checked in step 0
  against images from the whole test recording. All of them use one identical `calib_A.json`.
- **Size prior:** `final`, `cand1` and `live` use the median of DAIR-V2X-I's LiDAR-frame training labels (4.26 x 1.87 x
  1.55 m), `v5` that of its camera labels (4.25 x 1.70 x 1.40 m). Both are source labels, but
  that set was picked knowing the target medians were closer to it.
- No system reads a target label while it produces boxes. `final`'s choices, like `v5`'s, were made
  by comparing against development labels. `v5` uses a `yolo11m.pt` cache made during the run;
  `final`, `cand1` and `live` each make their own from the same weights (640 px, stored from
  confidence 0.05, used from 0.3).

## Metrics

- **Primary:** Car centre-distance AP, mean over 0.5 / 1 / 2 / 4 m, exactly as `cd_ap.py` computes
  it, with **no added score cut** (as in the development figures).
- **Secondary:** Car moderate BEV AP@0.5, 3D AP@0.5, BEV AP@0.25, 3D AP@0.25. The IoU evaluator
  discards boxes scoring 0.45 or lower; that cut (`KITTI_SCORE_THR=0.45`) is **the same for every
  system** and is not changed.
  The IoU evaluator also counts van, truck and bus predictions as Car (`result2kitti.py`), while the
  primary metric uses only the car class, so the two are not directly comparable.
- **Sensitivity:** centre-distance AP again with boxes scoring 0.45 or lower removed, every
  system. It never replaces the primary figure.

## Comparisons, and what counts as success

Intervals are 95% percentile bootstrap intervals of paired differences, from `bootstrap_ci.py`,
resampling blocks of time within each sequence at block lengths of **2, 5 and 10 s**. The three
lengths are a sensitivity rule on one set of frames, not three independent tests.

**The success rule uses method C** (`--circular`): a block may start at any moment of its recording
and wraps round, the last one is cut so that a draw covers the recording's duration, so every frame
has the same expected weight; 10,000 draws for each of the seeds 11, 22 and 33, pooled. The
fixed-grid blocks (method B, 2000 draws, seed 0) are also printed for centre distance and **do not
decide**.

1. **The gain holds:** `v5 - baseline` in the primary metric.
2. **The final configuration improves on v5:** `final - v5`, claimed only if 1 succeeds.
3. **The live version improves on v5**, only if `LIVE_ROLE` is `claim`: `live - v5`, claimed only if
   1 succeeds. Comparisons 2 and 3 are judged separately; with two of them the chance that one
   succeeds by luck is higher than with one, and no correction is applied. It is not a claim of
   real-time operation.

A comparison **succeeds** only if the lower end of its interval is above 0 at all three block
lengths. Point difference 0 or below: **failed**. Above 0 but an interval reaches 0:
**not shown**, and reported in those words. No ratio (such as 4.2x) is a success criterion.
On 540 frames a gain of a few points over v5 may well come out "not shown".

**If `STRICT_3D` is `success-rule`** (chosen below), comparisons 2 and 3 succeed only if they pass the
same test on both centre-distance AP **and strict 3D AP@0.5** (merged KITTI Car, moderate, R40, cut
0.45; `--iou`, method C). If only one of the two passes, that is what is reported and the comparison
does not succeed. Comparison 1 is judged on centre distance alone: `v5` did not raise strict 3D on
development (1.95 against 1.83). The same choice adds the question the project asks:

4. **The final version improves on the unchanged detector:** `final - baseline`, and `live - baseline`
   if `LIVE_ROLE` is `claim`. Same test on both metrics, claimed only if 1 succeeds. With `reported`
   this comparison is description only.

## Choices for the user, before approval

The script refuses a blank. The rehearsal may use `descriptive` and `reported`: no computation on
the board depends on them.

    LIVE_ROLE      = ________   (`descriptive`, or `claim`: comparison 3 applies)
    STRICT_3D      = ________   (`reported`: 3D intervals are descriptive; `success-rule`: they decide too)

## Reported whatever the outcome

All five metrics and the four distance thresholds for every system; `final - baseline`,
`baseline_cal - baseline`, `final - baseline_cal`, `final - cand1`, `live - v5` and `final - live`
(description, no claim, unless a comparison above applies to them); the
intervals at 2, 5 and 10 s; per-sequence values **and differences**; the sensitivity rows; GT,
prediction and **distinct-car** counts; every hash, the run logs of every attempt, and any crash or
restart. As a descriptive extra with no claim: **one-to-one recall within 2 m at 1 false positive
per frame** (equal scores stand or fall together). Paired 3D and BEV AP@0.5 intervals (method C) are
reported for every pair, whatever `STRICT_3D` says. The intervals are computed on the PC from the
saved outputs (for 3D and BEV, with the board's `label_2` and `calib` of these frames, copied after
scoring), and their GT counts and point estimates must equal the board's `cd_ap.py` and evaluator
output to within 0.05: a box that lies exactly on a distance limit can fall on either side of it by
rounding (0.02 in the rehearsal). Any difference is reported and explained.

**Strict 3D AP with each single vehicle left out** is printed beside the table for every system. In
the rehearsal one car (`s04:8f26`) supplied 252 of 990 strict 3D matches, and the order of `live` and
`final` changed without it. This is description: it does not change a verdict.

## After the run

- **No re-tuning.** No system, cut, metric or criterion changes, and
  nothing is rescored with a variant. A later improvement needs a recording not yet opened.
- The script writes `out/heldout/SCORING_STARTED` just before the first step that uses a label.
  **Before it**, a failed run is restarted and gets a new `attempt_N` folder; earlier folders and
  their logs are kept, and the reason is recorded. **After it**, a full run is refused: only a
  scoring step that did not finish is repeated (`--rescore <system>.<iou|cd>`), on the same saved
  predictions, keeping its partial log. `HELDOUT_DONE` is written only when every scoring step finished.
- The fits' config points to a copy of the info file with the annotations removed; scoring reads the
  full slice.
- Before the marker, every prediction file must hold exactly the 540 frame tokens, in order
  and without repeats, with finite boxes of shape (n, 9) and finite scores.

## Step 0, before approval: calibration check of s01 and s02

**Needs the user's approval, which has not been given.** Images only: camera images of s01 (frames
0-281) and s02 (282-539). No label file, point cloud, detector or score is used, and `cache.py` is
not used, because it also reads labels. Method: step 1 of `exp/calibration/METHOD.md`, per
recording: average about 120 evenly spaced frames, match patches against the s03 average, fit one
homography H. **Rule, fixed now:**

- A registration counts only with at least 100 inlier patches and a median residual of at most
  0.5 px. If it fails for either recording, the test is not run and the user decides what next.
- If H moves no point of the 1920x1200 image by more than 2 px, the recording uses the day values
  (`K_day`, `l2c_day`). Otherwise it uses H K_day [R|t], split into intrinsics and pose as in
  `final_cal.py`.
- The only change allowed is the s01 and s02 entries of `calib_A.json`, made alike in every copy
  (`final/`, `cand1/`, `live/`); `cal/` is passed `final`'s file. The script refuses if any copy
  differs. Patch count, residual, largest shift and the values used are written into this section,
  without any score.

Order: step 0, new hashes, rehearsal, approval.

## Rehearsal (required before the real run)

`bash heldout_eval.sh --rehearsal` runs the same script, the same frozen inputs and every
system on **development frames 1327-1866** (270 of s03, 270 of s04), with its own output folder
(`out/rehearsal`), config names and approval file (`REHEARSAL_APPROVED`). It opens and hashes full
files that include frames 0-539 (the stored detector pickle, the info file and the frame index), but
no result, image, cloud or label of those frames is used. Its numbers are not results. To rehearse again after scoring started, delete
`out/rehearsal`.

## Known limits

- Same intersection, mast, camera and LiDAR as development: new traffic, not a new site.
- About 57 seconds of one dusk, about 15 distinct cars per sequence. The effective sample is tens
  of cars, and only two sequences, so whole-sequence resampling is not informative here.
- Intervals describe sampling within these two sequences. With about 3 blocks of 10 s per
  sequence they are rough, and parked cars persist across blocks.
- In the rehearsal, also 540 frames, a strict 3D gain had to be about 10 points to be shown safely at
  10 s, and 4 to 9 points between similar versions. A gain like that of `final` over `cand1` will most
  likely come out "not shown".
- Not pristine: labels on these frames fed the size medians and the 2,160-frame attribution, the
  yaw check read the first 600 frames, and the baseline's IoU AP on all 2,160 frames (which
  includes these) is published.
- **No teacher has been fitted or scored on these frames. The unchanged detector has** (22 Dec, on
  the PC, as a setup check: centre-distance AP overall and for s01 and s02, and its share of cars
  with no prediction within 2 m). The values were not shared. The detector is fixed, so this cannot
  affect which configuration is chosen, but the frames are not completely unseen.
- Frames 540-563 (development) are the same sequence, s02, right after the split, sharing cars.
- s01 and s02 are from 7 March, the road map and calibration from 4 May. That the sensors had not
  moved is checked only by step 0 (camera); the LiDAR's pose is not checked.
- The mmdet3d evaluator and container image are not hashed (the image ID is logged).

## Frozen inputs

On the board, under `/home/sjsujetson/godeye/heldout/`: this file, `heldout_eval.sh`,
`bootstrap_ci.py`, `bootstrap_iou.py` (branch `jetson-experiments`, commit `d4072a1`), `v5/`,
`final/`, `cal/`, `cand1/` and `live/` (no other `.py` file directly in that folder). Copy code with `git show <commit>:<path>` so it keeps LF line
endings (a Windows checkout adds CRLF, which breaks the shell script and changes hashes). Run
`bash heldout_eval.sh --hashes` there to get the values (it runs nothing). The test starts only when
every blank is filled and matches, and `HELDOUT_APPROVED` beside this file holds the sha256 of the
filled file (`sha256sum HELDOUT_PROTOCOL.md > HELDOUT_APPROVED`), so any later edit needs a new
approval.

`final/` holds `final.sh` and every file it needs beyond the hashed ones, with its inputs in
`final/inputs/` (`calib_A.json` needs an entry for every recording scored). It is run inside the
container with `CFG`, `PRED` (all 2,160 frames), `START`, `YOLO` and `OUT` set; it takes its frames
and recordings from `CFG` and `frame_index.json`, keeps intermediate files beside `$OUT` (never
inside `final/`), and writes to `$OUT`, with `mmcv.dump`, one prediction entry per frame of `CFG`.
The real run, and only it, also sets `FINAL_HELDOUT=approved`.

For every fit the script clears `MODE`, `MAPS`, `RANK`, `WEIGHTS`, `YOLO_CACHE` and `FINAL_DEV` in the
container command, so the frozen folders' own defaults apply, and also sets `MODE=offline` for `final`
and `cand1`, and `MODE=live MAPS=s03` for `live`. (`final/` and `live/` ignore such settings from
outside unless `FINAL_DEV=1`; their defaults are the same values.) `cand1/` and `live/` follow the same contract as
`final/`. To run without `cand1` or `live`, remove its table row and its line below before approval
(for `live`, also the `LIVE_ROLE` line).

`cal/run.sh` gets `CFG`, `PRED`, `CALIB` (`final`'s `calib_A.json`), `MODEL`
(`ptq_dair_calibrated.pth`) and `OUT`, with `final/` on `PYTHONPATH`, and writes the same kind of
file: V2XFusion with the corrected calibration and nothing else changed (without the correction it
must reproduce the stored baseline). To run without the fourth row, remove its table row and the
`CAL` and `CAL_MODEL` lines below before approval.

For reference, `f600160`'s `label_free_teacher.py` with LF line endings is
`b59d7a00067fbc077cd7822dc72c4d21eda44a39705a82a41d21fcafd539e79b`.

    FINAL_COMMIT   = ________   (full 40-character git commit the final folder came from)
    RUN_SCRIPT     = ________
    BOOTSTRAP      = ________
    BOOTSTRAP_IOU  = ________
    V5_CODE        = ________
    V5_SIZE        = ________
    FINAL          = ________
    INT8_PRED      = ________
    YOLO_WEIGHTS   = ________
    DOCK           = ________
    CACHE_YOLO     = ________
    CD_AP          = ________
    EVAL_SUBSET    = ________
    EVAL_CONFIG    = ________
    INFOS          = ________
    FRAME_INDEX    = ________
    CAL            = ________
    CAL_MODEL      = ________
    CAND1          = ________
    LIVE           = ________

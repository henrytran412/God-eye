# Held-out test of the label-free teacher: protocol

Commit this, with the blanks filled, **before** the run. Frames **0-539** of the converted
TUMTraf set (sequences s01 and s02) are scored **once**, by `code/edge/jetson_patches/heldout_eval.sh`.

## Systems (exactly three)

| name | what it is |
|---|---|
| `baseline` | V2XFusion INT8, unchanged: the stored `tumtraf_int8_outputs.pkl` |
| `v5` | teacher frozen at commit `f600160`: its `label_free_teacher.py`, size file and `teacher_runs_v5.sh` arguments, with only `--start 540` changed to `--start 0` |
| `final` | one configuration chosen on development frames 540-2159, frozen as a folder (below) |

No system reads a target label while it produces boxes. Both teachers use the same YOLO cache
(`yolo11m.pt`, made during the run) unless `final` builds its own, with weights from its folder or
the hashed `yolo11m.pt`. If `final` uses later frames of a recording (tracking, pooled maps), it is
reported as **offline**, beside an online `v5`.

## Metrics

- **Primary:** Car centre-distance AP, mean over 0.5 / 1 / 2 / 4 m, exactly as `cd_ap.py` computes
  it, with **no added score cut** (as in the development figures).
- **Secondary:** Car moderate BEV AP@0.5, 3D AP@0.5, BEV AP@0.25, 3D AP@0.25. The IoU evaluator
  discards boxes scoring 0.45 or lower; that cut (`KITTI_SCORE_THR=0.45`) is **the same for all
  three systems** and is not changed.
  The IoU evaluator also counts van, truck and bus predictions as Car (`result2kitti.py`), while the
  primary metric uses only the car class, so the two are not directly comparable.
- **Sensitivity:** centre-distance AP again with boxes scoring 0.45 or lower removed, all three
  systems. It never replaces the primary figure.

## Comparisons, and what counts as success

Intervals are 95% paired bootstrap intervals from `bootstrap_ci.py` (2000 draws, seed 0), resampling
blocks of time within each sequence, at block lengths of **2, 5 and 10 s**. The three lengths are a
sensitivity rule on one set of frames, not three independent tests.

1. **The gain holds:** `v5 - baseline` in the primary metric.
2. **The final configuration improves on v5:** `final - v5`, claimed only if 1 succeeds.

A comparison **succeeds** only if the lower end of its interval is above 0 at all three block
lengths. Point difference 0 or below: **failed**. Above 0 but an interval reaches 0:
**not shown**, and reported in those words. No ratio (such as 4.2x) is a success criterion.
On 540 frames a gain of a few points over v5 may well come out "not shown".

## Reported whatever the outcome

All five metrics and the four distance thresholds for all three systems; `final - baseline`; the
intervals at 2, 5 and 10 s; per-sequence values **and differences**; the sensitivity rows; GT,
prediction and **distinct-car** counts; every hash, the run logs of every attempt, and any crash or
restart. As a descriptive extra with no claim: **one-to-one recall within 2 m at 1 false positive
per frame** (equal scores stand or fall together). The intervals are computed
on the PC from the saved outputs, and their GT counts and point estimates must equal the board's
`cd_ap.py` output (to two decimals). A mismatch is reported and explained.

## After the run

- **No re-tuning.** None of the three systems, the cut, the metrics or the criteria changes, and
  nothing is rescored with a variant. A later improvement needs a recording not yet opened.
- The script writes `out/heldout/SCORING_STARTED` just before the first step that uses a label.
  **Before it**, a failed run is restarted and gets a new `attempt_N` folder; earlier folders and
  their logs are kept, and the reason is recorded. **After it**, a full run is refused: only a
  scoring step that did not finish is repeated (`--rescore <system>.<iou|cd>`), on the same saved
  predictions, keeping its partial log. `HELDOUT_DONE` is written only when all six steps finished.
- Before the marker, all three prediction files must hold exactly the 540 frame tokens, in order
  and without repeats, with finite boxes of shape (n, 9) and finite scores.

## Rehearsal (required before the real run)

`bash heldout_eval.sh --rehearsal` runs the same script, the same frozen inputs and all three
systems on **development frames 1327-1866** (270 of s03, 270 of s04), with its own output folder
(`out/rehearsal`), config names and approval file (`REHEARSAL_APPROVED`). It reads nothing of
frames 0-539. Its numbers are not results. To rehearse again after scoring started, delete
`out/rehearsal`.

## Known limits

- Same intersection, mast, camera and LiDAR as development: new traffic, not a new site.
- About 57 seconds of one dusk, about 15 distinct cars per sequence. The effective sample is tens
  of cars, and only two sequences, so whole-sequence resampling is not informative here.
- Intervals describe sampling within these two sequences. With about 3 blocks of 10 s per
  sequence they are rough, and parked cars persist across blocks.
- Not pristine: labels on these frames fed the size medians and the 2,160-frame attribution, the
  yaw check read the first 600 frames, and the baseline's IoU AP on all 2,160 frames (which
  includes these) is published.
- **No teacher has been fitted or scored on these frames. The unchanged detector has** (22 Dec, on
  the PC, as a setup check: centre-distance AP overall and for s01 and s02, and its share of cars
  with no prediction within 2 m). The values were not shared. The detector is fixed, so this cannot
  affect which configuration is chosen, but the frames are not completely unseen.
- Frames 540-563 (development) are the same sequence, s02, right after the split, sharing cars.
- The mmdet3d evaluator and container image are not hashed (the image ID is logged).

## Frozen inputs

On the board, under `/home/sjsujetson/godeye/heldout/`: this file, `heldout_eval.sh`,
`bootstrap_ci.py`, `v5/` and `final/`. Copy code with `git show <commit>:<path>` so it keeps LF line
endings (a Windows checkout adds CRLF, which breaks the shell script and changes hashes). Run
`bash heldout_eval.sh --hashes` there to get the values (it runs nothing). The test starts only when
every blank is filled and matches, and `HELDOUT_APPROVED` beside this file holds the sha256 of the
filled file (`sha256sum HELDOUT_PROTOCOL.md > HELDOUT_APPROVED`), so any later edit needs a new
approval.

`final/` holds `final.sh` and every file it needs beyond the hashed ones. It is run inside the
container with `CFG`, `PRED` (all 2,160 frames), `START` (the first frame of `CFG`: 0 here, 1327 in
rehearsal, 540 on all development frames), `YOLO` and `OUT` set. It takes its frames and sequence
boundaries from `CFG`, assumes no split, keeps intermediate files beside `$OUT` (never inside
`final/`), and writes to `$OUT`, with `mmcv.dump`, one prediction entry per frame of `CFG`, e.g.:

    python3 "$(dirname "$0")/label_free_teacher.py" "$CFG" "$PRED" --start "$START" --yolo "$YOLO" <args> --out "$OUT"

For reference, `f600160`'s `label_free_teacher.py` with LF line endings is
`b59d7a00067fbc077cd7822dc72c4d21eda44a39705a82a41d21fcafd539e79b`.

    FINAL_COMMIT   = ________   (full 40-character git commit the final folder came from)
    RUN_SCRIPT     = ________
    BOOTSTRAP      = ________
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

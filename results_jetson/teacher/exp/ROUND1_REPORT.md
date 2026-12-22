Step A passed and the first round is far enough to review: on development frames 540-2159 the best row (f02bz, offline) scores strict 3D@0.5 19.44, BEV@0.5 31.57 and CD-AP 40.77, against 1.95 / 17.87 / 27.21 for v5 and 1.83 / 3.69 / 6.45 for the unchanged detector. So the BEV and CD-AP targets are met on development frames and the 3D target of 20 is narrowly missed; every run, interval and verdict is in results_jetson/teacher/EXPERIMENTS.md. The board has about 35 jobs queued and needs no laptop: combinations 1 to 3 on the V3 fit, causal tracking, the corrected detector baseline, the gated head pilot and the camera-scale test have NOT been scored yet.

Kept, 95% paired intervals at 5 s blocks:
- c01, source LiDAR-frame size: 3D +2.65 [+1.42, +3.70] over v5. Label-informed choice of label set.
- c02bc, shared dry-day road map: CD-AP +2.86 [+1.53, +4.27].
- c03aa, night calibration: 3D +2.19 [+0.42, +3.30].
- c03aad, day calibration: CD-AP +2.15 [+0.90, +4.09]; it is not a 3D gain.
- c03aai, tracking, offline: 3D +5.32 [+1.73, +8.97], CD-AP +8.18 [+5.85, +10.32].
- f02b, V3 fit with offline headings: 3D +10.24 [+7.04, +13.69], BEV +7.73 [+5.40, +12.10].
- f02bz, V3 plus tracking: 3D +8.71 [+3.83, +12.28] over c03aai, +17.49 [+10.53, +24.25] over v5.
c03aah (road-map holes filled) is score-neutral and kept as a label-free correction.
Dropped or not shown: visible-side fit (c03a, c03ab), trucks and buses on the old fit (f03), parked-car headings (f02a, one vehicle), 2D edge offsets on the old base (c07).

Read these with care:
- Everything is a development result, compared with target labels on the same frames. The V3 fit was also developed on them.
- The best rows are offline. The causal rows (f02d, f03b) are queued, so no figure here applies to a live roadside unit yet.
- f02bz finds 42 of 62 day cars and 4 of 10 night cars, the same as v5. The gain is placement and ranking, not new cars. Night rests mostly on one parked car.
- The one-vehicle check has not been run on f02bz.
- Combination 1 and its parts were to be scored before this report. They are not; I report now because the laptop battery is at 9%.

Camera scale: still untested. The script passed its no-change check and small smoke runs; z1 to z3 are last in the queue because they take about two hours.

Next: bottom height. The budget on f02bz gives 27.84 on 3D if only bottom height were right, and most of the day tail is one parked car whose label floats 0.63 m above the mapped road, so part of that is not honestly reachable. After that comes position across the ray (22.78).

TEACHER.md and ATTRIBUTION.md need changes that I did not make: the shipped camera calibration is wrong for the recordings used here, which affects every camera-dependent target number, including the detector's 0.00 at night; KITTI Car on these frames is 30% trucks and buses; and the camera-scale row should stay "untested".

Parts done by others: bootstrap_iou.py by my subagent (I checked it against the evaluator on four runs); the calibration values and V3 by the position worker; the head scripts by another worker, with two files patched by me. V3 is frozen at ~/godeye/exp/candidates/v3_20261222 with hashes in the worktree. Resume from code/edge/jetson_patches/exp/HANDOFF.md, also on the board at ~/godeye/exp/HANDOFF.md. Nothing was committed, no image, cloud or label of frames 0-539 was opened and nothing was run or scored on them (the stored detector output file holds all 2,160 frames; only the development part was used), and proposal/private was not opened.

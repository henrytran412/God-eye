# Handoff: training-free experiments on the Jetson

Updated 22 Dec 2026, 19:25. **Finished for today; nothing is running.** See "State at the end of 22 Dec" first. Results: `results_jetson/teacher/EXPERIMENTS.md` (built from the board's
ledger by `experiments_md.py`; verdicts are typed into `results_jetson/teacher/exp/notes.json`).

## State at the end of 22 Dec

- **Final offline version:** `k01_no_seeds` (`final/`). **Live version:** `k05_live_no_seeds` (`live/`). **Earlier candidate:** `f02bz` (`cand1/`).
- The rehearsal of the held-out test passed on frames 1327-1866. The real test has NOT run; it needs the user's approval and a calibration check
  of s01 and s02 first (`exp/calibration/METHOD.md`, step 1), which opens held-out images.
- On the board: queue stopped and empty. `~/godeye/heldout/` is the rehearsed package, `~/godeye/out/rehearsal/attempt_1/` its outputs.
- Not done: camera scale (still untested), a better head-training loss, run time on a live stream.
- The sections below describe the middle of the day and are kept as a record.

## Running without us

`~/godeye/exp/queue.sh` works through `~/godeye/exp/jobs/*.job` in name order, detached. A failed job is
logged and skipped. It survives a lost connection or a dead laptop, not a reboot of the board.

- Progress: `~/godeye/out/exp/STATUS`. Scores: `~/godeye/out/exp/scores.jsonl`. Logs: `~/godeye/out/exp/logs/`.
  Boxes: `<run>.pkl`. The code each job ran with: `~/godeye/out/exp/code/<job>/`.
- Restart after a reboot: `setsid nohup ~/godeye/exp/queue.sh >/dev/null 2>&1 </dev/null &`
- Stop after the current job: `touch ~/godeye/exp/STOP`. Never `pkill -f`.
- Connect over IPv6 (memory note `jetson-ssh-over-ipv6`). `held/` and `dropped/` hold jobs that must not run.

## Where things stand (development frames 540-2159, merged Car class)

| run | 3D@.5 | BEV@.5 | CD-AP | |
|---|---|---|---|---|
| unchanged detector | 1.83 | 3.69 | 6.45 | shipped calibration |
| v5 | 1.95 | 17.87 | 27.21 | reference |
| `c01` | 4.59 | 18.40 | 27.21 | + source size from LiDAR-frame labels |
| `c02bc` | 5.10 | 19.46 | 30.06 | + road map from the dry day |
| `c03aa` | **7.29** | **21.67** | 31.22 | + night camera calibration; night rests on 4 of 10 cars |
| `c03aad` | 5.49 | 19.67 | **33.37** | + day calibration (arm A). Base: a centre-distance and recall gain, not a 3D gain |
| `c03aah` | 5.42 | 19.30 | 33.30 | + road map holes filled: score-neutral, kept as a label-free correction |

| `f02b` | **15.66** | **27.03** | 34.31 | V3 fit on `c03aah`; headings OFFLINE. New base, holds against `c03aah` |
| `f02bz` | **19.44** | **31.57** | 40.77 | V3 + tracking, OFFLINE. Best row; one-vehicle check still to do |
| `c03aai` | 10.74 | 23.61 | **41.48** | old fit + tracking, OFFLINE. 3D and CD-AP gains hold; the BEV gain over `c03aah` is not shown |

Dropped: `c03a`, `c03ab` (forcing visible sides through the points). Main target: strict 3D@0.5 of 20.
Budget on arm A: heading is the largest term for BEV, bottom height for 3D; all fields perfect gives 49.6.

## The queue, in order

Rows ending in `_T` or `_track` are OFFLINE: `c03aai`'s tracker. All use
arm A and the grown road map unless noted; each job gives a plain row and a `_T` row where that makes sense.

- `c03aah` road map grown past its holes; `c03aai` tracking: **the reference for later `_T` rows.**
- `f02b` the position study's fit V3 (`fusefit.py`, `headings.py`). Its plain row is scored: **15.66 / 27.03 / 34.31** (3D / BEV / CD-AP), and
  3D +10.24 [+7.04, +13.69] over `c03aah` holds. Its own `_track` row used a slightly different tracker (a guard for parked cars), so prefer:
- `f02bz` V3 with exactly `c03aai`'s tracker, and a budget on it: **the row to beat for the 3D target of 20**.
- `f02c` V3 without the offline headings. `f02d` V3 with the causal tracker and with 0.5 s of delay.
- `f03b` tracking for a live system: past only, and with 0.5 s of delay. `f03c` budget on tracked boxes.
- `f02` error budget on the untracked old fit.

Everything from `f04` on uses the V3 fit; compare plain rows with `f02b`, `_T` rows with `f02bz`.

- `f04` LiDAR-first proposals. `f06` no 8% crop. `f07`, `f08` combination 1. `f09` per-vehicle height. `f10` combination 3
  (three sweeps). `f10b` trucks and buses. `f10c` the road map before growing. `f11`-`f13` YOLO at 1280, with headings
  recomputed for those boxes. `f14` fusion with V2XFusion.
- `g01` everything; `g02`, `g03`, `g05`, `g06`, `g07` leave one out; `g09` the original evaluator confirms.
- `g10` unchanged detector with arm A calibration (about 16 min).
- `h0`-`h8` head-only training pilot (`~/godeye/headtrain`, patched files in `headtrain_patch/`). Nothing trains unless gate `h0`
  passes. Teacher is `b6.props` (run `c01`). Trained on 564-1183, scored on 1339-2159 only; results in
  `~/godeye/out/exp/headtrain/scores.jsonl`. Its features use the shipped calibration, a known limit. Its scorer was checked on `c01`.
- `z1`-`z3` camera scale and its sham (about 2 h).

**Final candidate 1 = `f02bz` (19.44 / 31.57 / 40.77, OFFLINE):** `~/godeye/exp/candidates/final_candidate_1/`, read-only, rebuilt with
`run_dev.sh OUTDIR`; hashes in `results_jetson/teacher/exp/candidates/final_candidate_1.sha256`. Its last step was rebuilt with zero
difference; job `f03d` checks the full chain. It runs on development frames only and is not ready for the held-out test.

**Frozen earlier, V3 per frame:** `~/godeye/exp/candidates/v3_20261222/` (code, inputs, outputs, commands; read-only), hashes in
`results_jetson/teacher/exp/candidates/v3_20261222.sha256`. It still assumes frames 540-2159.

## Known limits and open leads

- One parked car near (42, 7) m supplies about 400 day labels whose bottom floats 0.63 m above the mapped road. The LiDAR gives no clear reason
  to raise it, so nothing was changed. It is most of the bottom-height tail in the day budget.
- The checker found that some grown road cells put boxes up to 0.41 m too high: test the map with and without `grow` under V3.
- About one tracked day box in ten is still turned by nearly 90 degrees (length and width swapped). See whether V3's headings remove them.
- A gain counts only if its interval is above zero, it survives removing any single vehicle, and several vehicles improve.
- The parked-car step (`f02a`, `parked.py`) is out: its gain was one vehicle and its night loss another.

## Next

**Open task from the lead (15:44), in this order:**

1. Live version. `f02d_v3_causal` is worse than per-frame `f02c` on 3D and BEV (9.30 / 23.16 against 11.15 / 28.25). `f03a` tests the suspected
   cause: false headings of new tracks (`--sure`), then also each frame's own position (`--own-xy`). `f03ab` is the live row:
   its road map comes from the March sweeps (s02), recorded before s03 and s04. Its calibration is still estimated from the scored recordings,
   so say that beside it.
2. LiDAR-first proposals on V3: `f04` already uses the V3 fit. Read it with `distinct_cars.py`, not by score alone.
3. Parameterised candidate 1: `code/edge/jetson_patches/final/` (board: `~/godeye/exp/final1/`), entry `final.sh` in the protocol's format. Frame
   range, recordings and times come from the frame tokens (`frames.py`); 0-539 are refused unless `FINAL_HELDOUT=approved`. Written, NOT yet
   proven: job `f03e` must show zero difference from `f02bz` first. Then rehearse on 1327-1866 with a config for that range. s01 has no
   checked calibration, so a range with s01 stops with an error until METHOD.md step 1 is done. Inputs are copied on the board only.
   Do not run the held-out test.

0. **First: bottom height.** On `f02bz`, bottom height alone right gives 3D 27.84. Do not tune anything to pass 20: state a cause first.
   Read `f10c` (road map before growing) and `f09` (height per track), then the causal rows `f02d` and `f03b`.

1. For each run: paired 95% intervals against its comparison (`bootstrap_ci.py` for CD-AP, `bootstrap_iou.py` for
   3D and BEV; blocks of 2, 5, 10 s). Keep only what is above zero and does not clearly hurt day or night.
   Then `distinct_cars.py`, because one parked car can carry a night score.
2. From `g01` and the leave-one-out rows, build the smallest set in which every piece earns its place.
3. `g10` becomes a second baseline beside the unchanged detector, so the teacher gets no credit for a calibration fix.
4. Freeze a `final/` folder as `HELDOUT_PROTOCOL.md` describes. `propose.py`, `assemble.py`, `parked.py` and `dev.py`
   assume frames 540-2159 (`dev.SEQ`, `assemble.SEQ`, the `[540:]` slices); these must become parameters. The road map and
   calibration for the held-out frames must come from development sweeps and `exp/calibration/METHOD.md`.

Frames 0-539 stay locked. `dev.py` refuses any other split.

# What each part adds: prepared, not scored

31 December 2026. The paper's second table takes one part at a time out of our best version (T4b). The runs wait until the freeze on 17 January. **They choose nothing:** whatever they show, the frozen version stays as it is.

## The rows

| Row | What is taken out | How | Prediction file |
|---|---|---|---|
| Nothing left out | | T4b as it is | `t4b` |
| Without the second LiDAR | the north LiDAR, for our boxes, the background and the detector | new run | `l_north` |
| Without the LiDAR detector's cars | the cars that PointPillars adds | exists already: it is `t1_both` | `t1_both` |
| Without tracking | every link over time: smoothing, heading from motion, filled gaps, pooled sweeps, shared size and confidence | new run | `l_track` |
| Without the calibration repair | the corrected camera calibration. The shipped one is used. | new run | `l_calib` |
| Without the road map | the pooled map. The road comes from each single sweep, and the detector sees the cloud at its shipped height. | new run | `l_road` |

Each row is compared with "nothing left out", with both scorers, with and without the north rule, for all, day and night, with intervals.

## Decided now, before any score

- **All parts stay in the final version,** also one that turns out to add nothing. The table reports it.
- **A part can matter less than its row shows,** because other parts take over some of its work. So the rows do not add up to the whole.
- **Still used "without tracking":** the background and the road map. Both are made from many sweeps, but they link no cars.
- **Small numbers stay uncertain.** With this data a change in strict 3D must be about 3.5 to 7 points to be shown.

## How to run it

On the Jetson, in the container. `leave_out.sh` holds the whole recipe. It runs T4b's own programs and changes one switch.

```bash
PART=north OUT=.../parts/l_north.pkl ... bash code/edge/jetson_patches/lidar_det/leave_out.sh     # also track, calib, road
```

Then copy the four files into `$CHECKED_DATA/pkl` and run:

```bash
cd code/edge && python -m tables --parts --out <folder> --keep <folder outside Git>
```

`PART=nothing` is the control. It must give exactly T4b, and the script stops if it does not.

Each part is one job of about 13 to 20 minutes on the Jetson. If another version than T4b is frozen, `leave_out.sh` and `WHOLE` and `PARTS` in `tables/__main__.py` must follow it first, and the control must be run again.

## Tested (1 January), without any score

- **The control is exact.** With nothing left out, the recipe gives T4b again: the same 18,027 boxes in all 1,620 frames, in every field.
- **Every part runs.** Each ran on the first 60 development frames (none from the night), and the log shows that it takes out what it should:

| First 60 frames | 2D boxes fitted to LiDAR points, of 611 | Detector cars | Filled gaps | Cars in the end | What the log shows |
|---|---:|---:|---:|---:|---|
| Nothing left out | 454 | 478 | 19 | 745 | |
| Without the second LiDAR | 312 | 385 | 8 | 734 | about 30% fewer places seen by the LiDARs |
| Without tracking | 366 | 465 | 0 | 721 | no gap filled, no links made |
| Without the calibration repair | 437 | 478 | 23 | 748 | no corrected calibration loaded |
| Without the road map | 442 | 522 | 36 | 776 | the detector ran again, without the map |

- These counts say nothing about right or wrong. On 60 frames even the row with nothing left out is not T4b, because its tracks end early.
- **The table command** ran with already scored versions in place of the missing ones. It prints the table, and it stops with the names of missing files.

## Not checked

- The four parts on all frames. That is the real run, after the freeze.
- The second intersection. The same recipe needs its own maps and calibration there.
- The unchanged detector's pedestrians and other classes stay in every row as they are. Only cars are scored.

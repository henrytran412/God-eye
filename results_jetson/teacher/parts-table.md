# What each part adds: prepared, not scored

1 January 2027, now for version 11. The paper's second table takes one part at a time out of our offline version for the freeze. The runs wait until the freeze on 17 January. **They choose nothing:** whatever they show, the frozen version stays as it is.

## The rows

| Row | What is taken out | How | Prediction file |
|---|---|---|---|
| Nothing left out | | version 11 as it is | `v11` |
| Without the second LiDAR | the north LiDAR, for our boxes, the background and the detector | new run, its files are empty | `l_north` |
| Without the LiDAR detector's cars | the cars that PointPillars adds | version 11 stores this step, nothing runs | `l_pillars` |
| Without tracking | every link over time: smoothing, heading from motion, filled gaps, pooled sweeps, shared size and confidence | new run | `l_track` |
| Without the calibration repair | the corrected camera calibration. The shipped one is used. | new run | `l_calib` |
| Without the road map | the pooled map. The road comes from each single sweep, and the detector sees the cloud at its shipped height. | new run | `l_road` |
| **Without the repair of the road map** | the repair only. The old map is used. | new run | `l_map` |
| **Without the driving directions** | the map of earlier cars' directions, for cars that wait | new run | `l_directions` |

The last two rows are new in version 11. Each row is compared with "nothing left out", with both scorers, with and without the north rule, for all, day and night, with intervals.

## Decided now, before any score

- **All parts stay in the final version,** also one that turns out to add nothing. The table reports it.
- **A part can matter less than its row shows,** because other parts take over some of its work. So the rows do not add up to the whole.
- **Still used "without tracking":** the background, the road map and the driving directions' file. The first two link no cars. The directions then do nothing, because no car is known to wait.
- **"Without the repair of the road map" keeps the directions as they are,** although they were made with the repaired map.
- **Small numbers stay uncertain.** With this data a change in strict 3D must be about 3.5 to 7 points to be shown. Both repairs of version 11 together were not shown in strict 3D or BEV, so their single rows will hardly be.

**Known before:** the row without the LiDAR detector's cars was scored on the 11 short windows on 1 January, for the chances of the one-time test (#51). On the full recordings it was not.

## How to run it

On the Jetson, in the container. `leave_out.py` changes one thing in a copy of version 11's programs (#49), `leave_out.sh` runs that copy with version 11's own launcher, each recording alone.

```bash
PART=north X=<jetson_patches of #49> RUN=<its runs> OLD=<detector run with the old map> OUT=.../north bash code/edge/jetson_patches/lidar_det/leave_out.sh
# PART: nothing, north, pillars, track, calib, road, map, directions
```

Then copy each `OUT/all.pkl` into `$CHECKED_DATA/pkl` under the name in the table and run:

```bash
cd code/edge && python -m tables --parts --out <folder> --keep <folder outside Git>
```

`PART=nothing` is the control. It must give exactly version 11, and the script stops if it does not. Each part is one job of about 10 to 20 minutes.

## Tested (1 January), without any score

- **The control is exact.** With nothing left out, the recipe gives version 11 again, bit for bit: 24, 1,033 and 563 frames with 482, 13,225 and 4,150 boxes of all classes.
- **Every part runs.** Each ran on 60 day frames (1000-1059), made alone, and each changes all 60 frames:

| 60 day frames | 2D boxes fitted to LiDAR points, of 379 | Detector cars | Of these, fitted | Cars in the end | Above 0.45 |
|---|---:|---:|---:|---:|---:|
| Nothing left out | 286 | 479 | 303 | 400 | 56 |
| Without the second LiDAR | 234 | 404 | 254 | 413 | 54 |
| Without tracking | 248 | 446 | 295 | 449 | 229 |
| Without the calibration repair | 303 | 479 | 304 | 471 | 118 |
| Without the road map | 237 | 548 | 284 | 444 | 114 |
| Without the repair of the road map | 257 | 484 | 300 | 435 | 56 |
| Without the driving directions | 286 | 479 | 303 | 398 | 56 |

- These counts say nothing about right or wrong. Six seconds are short for the tracker, which probably keeps the scores of short tracks low. Without tracking that is gone, and more boxes lie above 0.45.
- The row without the LiDAR detector's cars is only put together from version 11's stored steps: 1,620 frames.
- **The time:** the control took 11 minutes for all frames. Two rows run the LiDAR detector again and need longer, which was not measured on all frames.

## Not checked

- The rows on all frames. That is the real run, after the freeze.
- The second intersection. The same recipe needs its own maps and calibration there.
- The unchanged detector's pedestrians and other classes stay in every row as they are. Only cars are scored.

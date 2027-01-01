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

## Tested

- **Every row's change** was made on a copy of version 11's code and touches only the files it should.
- The control and a trial of every row on 60 frames are in the queue. Until then this recipe has not run. The recipe for T4b, which it replaces, had passed both.

## Not checked

- The rows on all frames. That is the real run, after the freeze.
- The second intersection. The same recipe needs its own maps and calibration there.
- The unchanged detector's pedestrians and other classes stay in every row as they are. Only cars are scored.

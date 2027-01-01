# RESOLVE, the second intersection: set-up without labels

31 December 2026. Our method was **not** run here and nothing was scored. Labels were opened for one recording only, `rosbag2_2025_10_17-09_29_02`, which will never be scored.

**The dataset passes the entry check. Three things must be known before it is used:**

1. **The shipped calibration is not good enough.** The masts bend in the sun, and the shipped values were adjusted by hand for almost every recording. They miss the road paint by 5 to 10 pixels. Ours misses it by about 1.
2. **There is very little night:** 11 recordings, 1.4 minutes in all. Only 4 of them last 10 s or more.
3. **Pickup trucks are labelled "truck", not "car".** In the one open recording, 7 of 12 vehicles are trucks.

## The entry check

| Question from the plan | Answer |
|---|---|
| May we use it for a paper? | **Yes, with limits.** The licence is CC BY-NC-ND 4.0: give credit, no commercial use, no sharing of changed versions. Ask the authors before printing pictures with boxes drawn on them |
| Is the calibration included, and do labels land on the cars? | **Yes.** Boxes sit on the vehicles in all four pictures. For our method the calibration must be repaired first |
| At least 10 s, with track IDs? | **Yes by day, hardly by night.** See the next table. Objects keep their ID through the open recording |
| Does it fit on the Jetson? | **Yes.** 121 GB. Everything here reads single files out of the zips |

| | Recordings | Minutes | 10 s or more | 15 s or more | 20 s or more | Longest |
|---|---:|---:|---:|---:|---:|---:|
| Day | 187 | 26.3 | 50 | 14 | 6 | 40.7 s |
| Dusk | 4 | 0.5 | 1 | 0 | 0 | 10.3 s |
| Night | 11 | 1.4 | 4 | 0 | 0 | 11.3 s |

Day, dusk and night come from the height of the sun (above 0, 0 to -6, below -6 degrees). The hourly weather record shows rain in 9 recordings: 2 by day, 3 at dusk, 4 at night. It does not prove that the road was wet.

**What the labels look like in the open recording**

- Box: x, y, z of the **middle** of the box, three turns (only the one about the vertical is used), then length, width, height.
- Heading is the direction of travel: -2 degrees at the median, 5-95% from -9 to +7.
- Objects: 5 cars (4.3-5.0 m long), 7 trucks (5.6-6.6 m, those we could see clearly are pickups), 1 golf cart, 1 pedestrian.
- **Vehicles further back in a queue have no label.** A correct box there would count as a false alarm.
- **The labels follow one LiDAR.** The sides of the boxes fit the shipped points of `ouster128` to 3 cm, but those of `ouster128b` only to 14 cm. Moving `ouster128b` into the shipped frame of `ouster128` brings that to 5 cm. This rests on 12 vehicles, nearly all near `ouster128`.

## 1. Clock gap between cameras and LiDARs

**Known to 4 ms at the median and 20 ms at worst, for all 202 recordings.** One value per day is not enough.

- The camera clock runs away from the LiDAR clock by 27 ms an hour, about 0.68 s a day. It was set once, near 21 November.
- The gap changes by more than 20 ms within a day on 21 of 42 days that have two or more recordings, and by up to 271 ms. **One value per day plus this drift does.**
- All four cameras share one clock to about 10 ms. Against camera 4, `ouster128` reads 21 ms late, probably because a LiDAR needs time for one turn.
- The gap in the names of the calibration files is off by 25 ms at the median, 83 ms at 90%, 365 ms at worst.

Method: moving vehicles in the LiDAR are compared with their boxes from our frozen image detector. A time error moves every vehicle along its own motion. A calibration error moves them all the same way. So the two can be told apart. Used: 3,050 vehicle views in 198 recordings.

How exact: two fits on separate halves of the vehicles, half their difference. A second look compares one recording's own vehicles with a fit made without it: 11 ms at the median, 42 ms at 90%. That includes the error of the single recording.

**One limit stays.** Cameras and LiDARs both run at 10 per second but not in step. The nearest picture is 16 to 21 ms from its scan at the median, and up to 50 ms. At 15 m/s that is up to 0.75 m. The converter writes this difference for every frame.

## 2. Camera calibration

**The masts bend with the sun.** The view shifts by up to 29 pixels and follows the hour, every day again. Camera 3, sideways: 0 in the morning, about -12 at noon, -20 in mid-afternoon, -11 at night. Nobody re-aimed a camera: each picture fits the reference with 0.2 to 0.5 pixels left.

So we use one correction per camera, plus each recording's own small turn, measured from its still picture.

Distance between LiDAR road paint and painted lines, in pixels. Marks: 2 by day, 3 at night.

| Camera | Shipped, day / night | Corrected, day / night | On picture parts the fit never saw, day / night | Single recordings, day: median (worst) | Single recordings, dusk and night: median (worst) |
|---|---|---|---|---|---|
| 1 | 5.2 / 5.7 | 1.2 / 0.9 | 1.7 / 1.4 | 1.3 (2.2) | 1.1 (1.8) |
| 2 | 5.1 / 10.2 | 1.1 / 1.2 | 2.9 / 2.3 | 1.8 (2.9) | 1.5 (2.4) |
| 3 | 8.1 / 8.0 | 0.9 / 0.7 | 3.3 / 3.2 | 1.1 (2.8) | 1.1 (1.9) |
| **4** | 8.7 / 8.7 | **0.8 / 1.1** | **0.6 / 0.9** | **1.0 (1.5)** | **1.0 (1.2)** |

- **Camera 4 passes everywhere.** At night all four pass in every single recording tested.
- Cameras 2 and 3 are less sure: where the fit has no paint to hold on to, they miss the mark slightly. Camera 2 by day rests on 4 picture tiles only.
- Single recordings tested: every eighth by day, and all at dusk and night, where enough paint was visible (10 to 23 per camera by day, 12 to 15 at night).
- Five pictures could not be registered. They take the turn of a neighbour recorded 1 to 15 minutes away.

## 3. LiDAR alignment

All files are already in one frame, that of `ouster128b`. The fused files are exact copies of their two parts.

**The two 128-beam LiDARs** do not agree as shipped. The matrix in `session_state.json` was changed by hand: 7 versions, up to 30 cm apart. The LiDAR itself stayed where it was.

| Distance from the middle | Sideways, shipped | Sideways, after our fit | Height, shipped | Height, after our fit |
|---|---:|---:|---:|---:|
| 0-15 m | 15 cm | 3 cm | 4.3 cm | 0.5 cm |
| 15-25 m | 15 cm | 1 cm | 3.2 cm | 0.8 cm |
| 25-35 m | 21 cm | 5 cm | 6.3 cm | 1.5 cm |
| 35-45 m | 32 cm | 0 cm | 13.3 cm | 3.5 cm |

Shipped values are for the reference recording. "After our fit" sideways means: how far a fit to this distance alone disagrees with the common one.

**The two 64-beam LiDARs are not solved.** They see too little of the same road. By way of the two 128s they are off by 22 cm at 10 m and 56 cm at 40 m, but their own paint disagrees with that by 18 to 23 cm. We do not need them.

The method we used for TUMTraf (`align_lidars.py`, flat surfaces) does not fix the sideways direction here: the LiDARs stand 44 m apart and see opposite sides of everything. Road paint does.

## 4. Automatic set-up

**No mast was moved in the 16 weeks.** After a small turn for the sun (0.15 degrees at the median), the road fits to 0.3 to 0.6 cm in all 202 recordings. So recordings of all days can be put together.

| Recordings put together | Waiting vehicles left in the empty road | Road height error, median / 95% | Driving area seen |
|---|---:|---:|---:|
| 1 | 5.7 | 0.4 / 2.9 cm | 16% |
| 3, different days | 1.1 | 0.2 / 1.8 cm | 33% |
| 5, different days | 0.1 | 0.2 / 1.5 cm | 44% |
| **8, different days** | **0** | 0.2 / 1.4 cm | 57% |
| 20, different days | 0 | 0.1 / 1.0 cm | 73% |
| 40, different days | 0 | 0.1 / 0.7 cm | 82% |
| 8, same day | 0.7 | 0.2 / 1.6 cm | 52% |

Means of 12 random draws, measured against the map from all other recordings.

- **Empty road: 8 recordings from different days.** Eight from one day still hold waiting vehicles in two of three draws.
- **Road height:** one recording is enough for the height itself, but it leaves 25% of the cells open. With 8 it is 8%.
- **Driving area:** 20 to 40 recordings.
- **Not beam by beam.** The beams are the same every day, but because the masts bend, a road beam's distance wanders by 47 cm at 30-40 m and 80 cm at 40-55 m. So every scan is first moved into one common frame, and the maps are made there.
- The offline version learns its background from the recording itself. **That would fail here:** in 7 s, every waiting car looks like part of the road. It must take the shared map, as the live version does.

The beams are coarser sideways than at TUMTraf: 0.70 degrees instead of 0.18. Up and down they are alike (0.34 and 0.35).

## 5. Converter

`convert.py` writes the layout of `tumtraf_to_dair.py`. It was tested on three recordings: the open one, one at night, and one from mid-afternoon, when the masts bend most. In all, 289 of 290 scans found a picture within 60 ms.

- Done on the laptop: our own `frames.py` reads the folder, every file is there, the road lies 1.2 cm from the map at the median, and moving vehicles fit by day and night to the eye.
- Done on the Jetson: conversion from the zips, the info file, and loading with the pipeline's own dataset class. What it loads is what was written (largest difference 0).
- Labels are written as empty lists.

**What our pipeline still assumed about TUMTraf.** All five points are settled, see [SITE.md](SITE.md):

1. `frames.py` has the path of TUMTraf's `frame_index.json` fixed inside.
2. `final.sh` expects a calibration for s03 and s04. Here it is already in every frame, so `--calib` must be left out.
3. `final.sh` takes its road map and background from TUMTraf. `prepare.py` writes both for this site.
4. Pictures are 1,080 lines high, not 1,200. `resolve.yaml` sets this.
5. LiDAR brightness has another scale here (median about 400, up to several thousand). This matters for the unchanged detector, which uses it. Not checked.

## 6. Proposal, for the lead to decide

**Camera 4 with both 128-beam LiDARs.**

| Camera | Distance to the LiDAR on its own side | Height above the road | Returns per vehicle at 50-110 px height (about 40-80 m): own side / across / both |
|---|---:|---:|---|
| 1 | 19.5 m | 6.7 m | 2 / 34 / 38 |
| 2 | 16.6 m | 7.2 m | 4 / 31 / 40 |
| 3 | 16.3 m | 7.3 m | 2 / 11 / 14 |
| 4 | 17.3 m | 6.0 m | 2 / 6 / 8 |

- TUMTraf's camera stands 14.2 m from its south LiDAR, so cameras 2, 3 and 4 all match that.
- The LiDAR on the camera's own side gives very few returns on distant vehicles. The one across the junction is nearer to them. **With one LiDAR only, the test would be much harder than at TUMTraf.**
- Camera 4 has the surest calibration and sees about twice as many vehicles as camera 2 in the same recordings. Its weak point: distant vehicles get few returns, 8 at the median.
- **Second choice: camera 2,** with many more returns (40), but a less sure calibration by day. Running both would show whether the result depends on the view.

**Recordings,** by time of day, length and weather only:

- **Day:** all of 10 s or more, without the open one and without the next one, `rosbag2_2025_10_17-09_29_32`, which starts 18 s later at the same red light and shows the same cars. That leaves 48 recordings, 12 minutes, on 26 days.
- **Dusk and night:** all 15, whatever their length (1.8 minutes). Show them apart from the day.
- Night is too short for a firm claim. The strong night result has to come from TUMTraf.

**To decide before any other label is opened:**

1. Do pickups count as cars? They are common here. Our size setting comes from Chinese cars.
2. How to treat vehicles without a label in long queues, for example a limit on distance.
3. For cameras 2 and 4, labels should be moved with the same repair as `ouster128`. Otherwise they start 15 to 30 cm off. The evidence is one recording.

## Not checked

- Anything about how well our method works here.
- Labels of the other 201 recordings. The label file is one single file: the script drops every other entry as soon as it has read its path, without counting or keeping it.
- Whether labels near `ouster128b` follow that LiDAR. Only two labelled vehicles stood there.
- Wet roads, and lens distortion (the files say zero).
- The 16-beam LiDARs.
- The rain record by a second source. It comes from a weather archive, not from the dataset.

## Order of the scripts

In `code/edge/resolve/`, all with the RESOLVE folder as first argument: `data.py`, `choose.py`, `still.py`, `moved.py`, `lidars.py`, `paint.py`, `cameras.py fit`, `cameras.py test`, `prepare.py calibration`, `tracks.py`, `boxes2d.py`, `clock.py pairs`, `clock.py fit`, `empty.py maps`, `empty.py pooling`, `prepare.py pipeline`, `bright.py`, `returns.py`, `convert.py`, and on the Jetson `directions.sh` for the map of driving directions ([SITE.md](SITE.md), section 6). For the open recording: `entry_labels.py`, `entry_check.py`. On the Jetson: `infos.py` and `resolve.yaml`.

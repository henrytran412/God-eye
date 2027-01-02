# Running our pipeline at RESOLVE

31 December 2026. Belongs to [PROTOCOL.md](PROTOCOL.md) and [SETUP.md](SETUP.md). No system was scored. Labels were used for one recording only, the open one, and only to judge the car size rule.

## 1. How it works

**Nothing in `final/` or `lidar_det/` was changed.** Everything for the new place is in `code/edge/resolve/`:

| File | What it does |
|---|---|
| `convert.py` | Writes a complete folder for one camera: pictures, the camera's own LiDAR, the other LiDAR as a "north" file (as at TUMTraf), calibration per frame, road map, empty road, `site.json` |
| `bright.py` | The factor for the LiDAR brightness (section 2) |
| `as_shipped.py` | PointPillars without our brightness factor, as a baseline |
| `run_site.py` | Starts one of our scripts at the new place. It replaces two values that are fixed inside them: the path of the frame index and the height of the picture |
| `added.py` | What one version finds and another does not, without labels |
| `directions.sh` | The map of driving directions, from recordings outside the test (section 6) |
| `ours.sh` | Our version, each recording alone, through the shared programs `final/alone.sh` and `final/final_both.sh` |
| `site.sh` | The systems we compare with: unchanged detector (four runs) and the LiDAR detector alone (two runs) |
| `same_inputs.sh`, `card.py` | A work folder belongs to one set of inputs, and every finished box file gets a card that says where it comes from |
| `one_run.py` | Everything after the boxes, for both cameras: checks, hash list, marker, labels, result (protocol, section 8) |
| `freeze.py` | Dry run of the freeze, changes nothing: every file with its SHA-256, the blanks of the protocol, and what is still missing |
| `check_directions.py` | Were the maps of driving directions made as planned? Recordings, hashes, drivers |
| `score.py` | The scoring rules. Without `one_run.py` it only reads the open recording |

The five points from [SETUP.md](SETUP.md#5-converter):

| TUMTraf was assumed in | Now |
|---|---|
| Path of `frame_index.json` | `run_site.py` hands over the folder's own |
| Calibration for s03 and s04 | Left out. Every frame carries its own |
| Road map and background | From the folder, made by `prepare.py` from unlabelled recordings |
| Picture height 1,200 | 1,080, in `resolve.yaml` and `run_site.py` |
| LiDAR brightness | See below |

**One program for both places.** The version to be frozen has its own program, `final/final_both.sh` (pull request #34), and it reads the same `site.json`. Until 1 January `site.sh` held a second copy of our chain. On the open recording the two were compared, box by box:

| | Boxes | Largest difference |
|---|---:|---:|
| Unchanged weights, own LiDAR | 1,008 | 0 |
| Our version with both LiDARs | 1,211 | 0 |
| T4b | 1,653 | 0.0002 |

The last digits differ because the LiDAR detector adds on the GPU in no fixed order. `final_both.sh` fixes the order. The second copy is gone now: **our boxes only come from `final_both.sh`,** and `site.sh` makes the comparisons only.

**Proof that TUMTraf stays the same:** `propose.py` and `refit.py` were started through `run_site.py` with TUMTraf's own index and picture size, on all 1,620 development frames. All 7,972 proposals and all 18,027 final boxes are **identical bit for bit** to the stored ones of `t1_both` and `t4b`. And since no file of `final/` or `lidar_det/` was touched, a normal run there cannot change.

## 2. LiDAR brightness

| | Median | 90% | Above 255 |
|---|---:|---:|---:|
| DAIR, where the detectors were trained | 20 | 98 | never |
| TUMTraf | 6-10 | 24-76 | 2-3% |
| RESOLVE, `ouster128b` in camera 4 | 169 | 428 | 30% |
| RESOLVE, `ouster128` in camera 4 | 374 | 3,975 | 66% |

**This is not only a matter for the unchanged detector.** Our own LiDAR detector cuts brightness at 255, as it learned at DAIR. Without a change, two thirds of the points of the second LiDAR would get the same value.

**RESOLVE probably ships the raw signal.** In 12 recordings all values are whole numbers, up to about 11,500, and 16 to 68% of a cloud lie above 255. The maker's calibrated brightness has 8 bits and [ends at 255](https://docs.ouster.com/sensor-docs/docs/sensor-data/lidar-data). So our factor may only repair a file format.

**The rule: one factor for the place** (`bright.py`). All brightness is multiplied by DAIR's median over the place's own median. Both are taken inside the picture, over both LiDARs together. No label is read. The factor is a step of the automatic set-up, for our method and for the detectors we compare with.

| Median brightness | Whole cloud | Inside the picture | Factor |
|---|---:|---:|---:|
| DAIR, 41 training sweeps | 12 | 20 | |
| RESOLVE, camera 4, middle sweep of 202 recordings | 380 | 332 | **0.060** |
| RESOLVE, camera 2, for comparison | 380 | 339 | 0.059 |
| TUMTraf, 81 development sweeps | 11-12 | 8 | 2.5 |

- **The rule was corrected after the dry run, on 1 January 2027.** At first I divided DAIR's median inside the picture by RESOLVE's median of the whole cloud. That gave 0.053 and mixed two things. It came to light when the same rule was to be used at TUMTraf. The dry run was made with 0.053. The correction is 14%, against a shift of about 17 times.
- **Our frozen method does not change at TUMTraf.** T4b used the brightness as shipped there, also for its LiDAR detector, and keeps it.
- An earlier test at TUMTraf found no fault with the brightness ([ATTRIBUTION.md](../repair/ATTRIBUTION.md)). It had medians of 13 and 11, and the whole clouds do agree.
- **Not one factor per recording.** Inside the picture, brightness falls from about 330 to between 29 and 45 in the recordings of 22 November. It is low in 8 of the 9 recordings for which the weather archive gives rain. A wet road swallows the light. A factor per recording would hide that.
- So 13 recordings probably show a wet road: two on 21 November, six on the 22nd, one on the 23rd, one on 7 January and three on 8 January.

### Does matching the brightness help the unchanged weights?

Sure cars per frame (confidence above 0.45), counted without labels:

| | LiDARs | As shipped | Matched |
|---|---|---:|---:|
| **TUMTraf**, 1,620 development frames | south, the camera's own | 0.61 | **0.57** |
| **RESOLVE**, open recording, up to 50 m | `ouster128b`, the camera's own | 1.83 | **5.53** |
| RESOLVE, the same | both | 0.19 | 5.08 |

- **At TUMTraf brightness is not the cause of the detector's trouble. At RESOLVE it is a large part of it.** The RESOLVE numbers come from one recording of 12 s, made with the first factor of 0.053.
- TUMTraf by day: 0.91 as shipped, 0.85 matched. At night: 0.05 and 0.04.
- Written down before the TUMTraf run: I expected 0.4 to 0.9, and a clear rise would have been 1.2. So nothing was scored there, and the baseline stays as it is.

## 3. Car size: the measuring rule fails, the fixed size stays

Our fixed size is 4.26 x 1.87 x 1.55 m, from DAIR. The idea was to measure the size from unlabelled driving cars. Rule and marks were written down before the first number.

| | Length | Width | Height | Cars |
|---|---:|---:|---:|---:|
| **TUMTraf day, measured** | 3.91 | 1.33 | 1.43 | 16 |
| TUMTraf day, labels | 4.17 | 1.94 | 1.68 | 56 |
| *Allowed difference* | *0.15* | *0.10* | *0.10* | |
| RESOLVE, measured, all | 4.35 | 1.85 | 1.62 | 619 |
| RESOLVE, odd days / even days | 4.33 / 4.38 | 1.86 / 1.85 | 1.62 / 1.62 | 291 / 328 |

- **TUMTraf: failed in all three dimensions.** Both LiDARs stand on the same side there, so nobody sees the far side of a car.
- **RESOLVE: half passed.** The two halves of the days agree within 5 cm. But in the open recording the three labelled cars that could be measured came out 0.57 m too short (median). Width was 0.07 m and height 0.03 m off at the median.
- **By the rule written beforehand, the fixed size stays at both places.** The labelled cars of the open recording are 4.3 to 5.0 m long, so our boxes will be somewhat short at RESOLVE. We say so and do not repair it.

## 4. Dry run on the open recording

On the Jetson, 1 January 2027: 119 scans, camera 4, both LiDARs, from the zip files to the last box file. **It ran through, in 480 s. No score was made.** The brightness factor was still 0.053, and the detector as it comes was run a little later. The pictures stay outside the repo because of the dataset's licence.

| Step | Time |
|---|---:|
| Start, conversion, info file | 19 s |
| Unchanged detector, three runs | 301 s |
| 2D boxes | 23 s |
| Our version with both LiDARs | 89 s |
| LiDAR detector | 27 s |
| T4b | 21 s |

### What broke, in order

| | What | Repair |
|---|---|---|
| 1 | The chain took the detector run with both LiDARs as the base for trucks and buses. T4b uses the camera's own LiDAR. Found by another agent | One more detector run |
| 2 | Two thirds of the second LiDAR's points would have been cut at brightness 255 | The factor of section 2 |
| 3 | The empty-road map was written with a newer NumPy. The board could not open it | The map is now stored as plain arrays, and the board writes its own file |
| 4 | The board still had an older `propose.py`, which cannot read the second LiDAR with brightness | The version of the pull request. One line differs |
| 5 | The loading check of `infos.py` compared with one LiDAR only | It compares with both. Largest difference: 0 |
| 6 | NumPy was loaded before the limit on threads was set. Five workers then used six threads each: slower, same boxes. Found by another agent | The limit is set at the start |
| 7 | **No file was made for "LiDAR detector alone", the second comparison of the protocol** | One more step at the end |

The LiDAR detector is not repeatable to the last digit on the board: two equal runs differ by up to 0.001 m. The shared program `final_both.sh` has a switch against this.

### What the boxes look like, without labels

**The unchanged detector is strong here, once its brightness is matched.** This matters for the main question. Cars only, a match is within 2 m, up to 50 m from the middle at RESOLVE (`added.py`):

| | Its sure cars per frame (above 0.45) | Ours has of them | Our cars per frame (above 0.3) | It has of them |
|---|---:|---:|---:|---:|
| TUMTraf, 1,620 frames | 0.61 | 92% | 5.08 | **20%** |
| RESOLVE, own LiDAR, with the factor | 5.53 | 96% | 6.60 | **78%** |
| RESOLVE, both LiDARs, with the factor | 5.08 | 95% | 6.60 | 74% |
| RESOLVE, both LiDARs, brightness as shipped | 0.19 | 91% | 6.60 | 5% |
| **RESOLVE, the detector as it comes:** own LiDAR, as shipped | 1.83 | 100% | 6.60 | 36% |

- So the gap between ours and the unchanged detector can be much smaller than at TUMTraf. This is one recording of 12 s with about ten vehicles, and it does not say whose boxes are more exact.
- **Matching the brightness makes most of the difference.** The sure cars rise from 1.83 to 5.53 a frame with the own LiDAR, and from 0.19 to 5.08 with both. The second LiDAR is the brighter one.

Seen in three pictures and not repaired, because nothing may be tuned on this place:

- **A false car in a hedge.** T4b adds it in 77 of 119 frames at the same spot, with a confidence of 0.41. It stands 50.5 m from the middle, just outside the main region. It counts in the scores without a limit. Another added box that hardly moves lies 6 m behind it.
- **Pickups get a box of car length,** so a part of them sticks out.
- In the second picture a waiting pickup gets a box turned by about 45 degrees. In the third, two pickups have no box of ours above 0.3, and the unchanged detector has both.

### The road map, checked

At TUMTraf another agent found that our road map lies 0.34 m too high in a ring around the mast: the lowest beam passes above the road there, so those cells only ever see cars. I ran the same check here, without labels, on one sweep of each of the 202 recordings, odd and even days apart.

| Driving area up to 50 m | Camera 4 | Camera 2 |
|---|---:|---:|
| Cells compared | 3,364 | 3,378 |
| 90% of them agree within | 2.6 cm | 2.7 cm |
| Off by more than 15 cm | 56 (1.7%) | 52 (1.5%) |
| Not comparable, no steady height | 329 | 327 |

- **There is no such ring here.** Cells without a steady height within 20 m of the LiDARs lie 10 to 18 cm below the road plane at the median, not at the height of cars.
- The wrong cells I looked at for camera 4 lie on the side with the bushes. 78 of the 329 cells without a steady height stand more than 0.3 m above the road plane. Nothing was changed.

**TUMTraf's repair rule was tried here and is not used.** Version 11 repairs its road map at TUMTraf with one rule ([ROAD_MAP.md](../teacher/ROAD_MAP.md)). The plan was to use it here too, if it passes the first three points of the same check. I fixed beforehand that all cells of the map count. It was made from one sweep of each of the 202 recordings and checked with another one:

| | Mark | Camera 4 | Camera 2 | Only the driving area up to 50 m, camera 4 / 2 |
|---|---|---:|---:|---:|
| 1. Cells off by more than 15 cm, before and after | at most 1% | 3.3 to **1.7%** | 3.2 to **1.6%** | 1.7 to 0.8% / 1.6 to 0.6% |
| 2. Right cells that move less than 3 cm | at least 98% | 99.9% | 99.9% | 99.9% / 99.9% |
| 2. The largest move of a right cell | at most 8 cm | **15.8 cm** | **16.1 cm** | 15.8 / 16.1 cm |
| 3. The same repair from other sweeps, off by more than 15 cm | at most 1% | 0.2% | 0.2% | 0.1% / 0.1% |

- **It fails points 1 and 2, so the map stays as it is.** The rule only lowers cells. Of the cells that stay wrong, nearly all are too low, mostly beside bushes.
- The price: it would have brought the cells that are too high from 101 to 3 (camera 4). By the numbers it does more good than harm, but the marks were fixed first.

## 5. Uncut points: why the second question was dropped

Version 7 is T4b with one change: its LiDAR detector also gets the points outside the picture. The lead asked whether this means anything here.

| | TUMTraf, 1,620 frames | RESOLVE, open recording |
|---|---:|---:|
| T4b's cars above 0.3 | 8,225 | 785 |
| Added by uncut points | 539 (**6.6%**) | 6 (**0.8%**) |
| Lost | 252 (3.1%) | 8 (1.0%) |
| Vehicle sightings cut by the picture's edge | 17.8% | 23.2% (camera 4, 48 day recordings) |

- **The mark was 5%, written before the boxes were made.** At TUMTraf 6.6% went with a BEV gain of 3.1 points in the common evaluator, each car capped at 10 s. RESOLVE needs about 2.2 points to show a gain (`power.py`), so about 5% added cars.
- **What speaks against dropping it:** the edge cuts more vehicles here than at TUMTraf, and this is one recording of 12 s. But the mark was set for this recording, so it holds.
- It would have cost about 1 hour on the board for each camera. The detector gets 72,500 points a frame instead of 14,100.

## 6. Driving directions: the one new step for version 11

Version 11 is T4b with two changes of the set-up: a repaired road map and a map of driving directions ([VERSION11.md](../teacher/VERSION11.md)).

**The map comes from recordings outside the test only.** Of the 202 recordings, 63 are in the test. Of the other 139, 12 start less than 5 minutes before or after one of them, so the same car could be in both. The remaining 127 (13.2 minutes) make the map, one for each camera.

- `directions.sh` runs our program on them in 13 pieces and stops before any final box is made. Then `final/places.py` takes the driving cars. Same code and constants as at TUMTraf.
- It writes down the hashes of the code and the set-up files first, and refuses to go on if one of them changes.
- Only the map is used. Nobody counts or looks at our boxes there.
- **The list of hashes was committed before the first piece was made:** [`DIRECTIONS.sha256`](DIRECTIONS.sha256), 1 January 2027, code of commit a2226ca. Every piece is refused if one of them has changed.

**The maps, made on 1 January 2027** ([`DIRECTION_MAPS.sha256`](DIRECTION_MAPS.sha256)), and checked with `check_directions.py`, without labels and without a look at the quality of our boxes:

| | Camera 4 | Camera 2 |
|---|---:|---:|
| Recordings used, of these in the test | 127, none | 127, none |
| Scans with a picture, of 7,984 | 7,884 | 7,913 |
| Drivers | 381 | 249 |
| Places | 11,343 | 6,753 |
| Recordings without a driver | 10 | 20 |
| Time on the board | 63 minutes | 58 minutes |

All 55 hashes of code and set-up were the published ones, at the first and at the last piece. TUMTraf's map has 91 drivers.

**Would it be good enough?** Checked without any box of ours, with the LiDAR tracks of moving cars from the clock step. Learned from one half of the days, asked about the cars of the other half, and the other way round. Only the 139 recordings. Cars count within 50 m and inside the picture:

| | Camera 4 | Camera 2 | TUMTraf |
|---|---:|---:|---:|
| Somebody else drove within 3 m | 99.7% | 99.8% | |
| Covered by 10 / 30 / 60 recordings | 95 / 99.9 / 100% | 87 / 97 / 99.6% | |
| **Cars that stop** (and are seen driving too): closer / further away | **94% / 6%** (31 cars) | **96% / 4%** (12 cars) | |
| Cars that drive: closer / further away | 82% / 16% (714) | 78% / 21% (500) | 88% / 7% (91) |

Closer and further away: the car's own fit is made 20 degrees wrong on purpose, and then the rule is asked.

- **Cars that drive through the middle do worse,** because many ways cross there and the nearest one may be wrong. The rule does not act on them. It is made for cars that wait, and those stand in the lanes.
- **A fit that is 30 degrees wrong or more mostly stays as it is.** That also holds for the waiting pickup of section 4 (45 degrees).
- It is not checked how often a car waits at a place where nobody of the 127 recordings drove. There the rule does nothing.

## Not checked

- Camera 2 through the whole chain.
- The full test set: about 8,300 scans for each camera. Estimated from the times above, with all four runs of the unchanged detector: **9 to 11 hours on the board and 16 GB for each camera.** Our version alone needs about 3.5 hours of that. Since 1 January each recording is made alone (protocol, section 10), so our version can stop and go on between any two recordings.
- Whether the factor for brightness makes the scores better. It brings many more sure cars, but only labels can say whether they are right. It is fixed beforehand.
- The chain with the corrected factor of 0.060. The conversion was checked with it: only the brightness changes.
- PointPillars with the brightness as shipped (`as_shipped.py`), on the board. On the laptop the points that reach it were checked. About 31 minutes for each camera.
- The dry run above was made with T4b. Version 11 has its own trial, see section 6.

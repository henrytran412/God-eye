# Running our pipeline at RESOLVE

31 December 2026. Belongs to [PROTOCOL.md](PROTOCOL.md) and [SETUP.md](SETUP.md). No system was scored. Labels were used for one recording only, the open one, and only to judge the car size rule.

## 1. How it works

**Nothing in `final/` or `lidar_det/` was changed.** Everything for the new place is in `code/edge/resolve/`:

| File | What it does |
|---|---|
| `convert.py` | Writes a complete folder for one camera: pictures, the camera's own LiDAR, the other LiDAR as a "north" file (as at TUMTraf), calibration per frame, road map, empty road, `site.json` |
| `bright.py` | The factor for the LiDAR brightness (section 2) |
| `run_site.py` | Starts one of our scripts at the new place. It replaces two values that are fixed inside them: the path of the frame index and the height of the picture |
| `added.py` | What one version finds and another does not, without labels |
| `site.sh` | The whole chain in order: unchanged detector (four runs), 2D boxes, our offline version with both LiDARs, LiDAR detector, T4b |

The five points from [SETUP.md](SETUP.md#5-converter):

| TUMTraf was assumed in | Now |
|---|---|
| Path of `frame_index.json` | `run_site.py` hands over the folder's own |
| Calibration for s03 and s04 | Left out. Every frame carries its own |
| Road map and background | From the folder, made by `prepare.py` from unlabelled recordings |
| Picture height 1,200 | 1,080, in `resolve.yaml` and `run_site.py` |
| LiDAR brightness | See below |

The version to be frozen will have one program for both places, `final/final_both.sh`, which another agent is writing. It reads the same `site.json`. Once it is merged, `site.sh` shrinks to the two extra detector runs and a call of it.

**Proof that TUMTraf stays the same:** `propose.py` and `refit.py` were started through `run_site.py` with TUMTraf's own index and picture size, on all 1,620 development frames. All 7,972 proposals and all 18,027 final boxes are **identical bit for bit** to the stored ones of `t1_both` and `t4b`. And since no file of `final/` or `lidar_det/` was touched, a normal run there cannot change.

## 2. LiDAR brightness

| | Median | 90% | Above 255 |
|---|---:|---:|---:|
| DAIR, where the detectors were trained | 20 | 98 | never |
| TUMTraf | 6-10 | 24-76 | 2-3% |
| RESOLVE, `ouster128b` in camera 4 | 169 | 428 | 30% |
| RESOLVE, `ouster128` in camera 4 | 374 | 3,975 | 66% |

**This is not only a matter for the unchanged detector.** Our own LiDAR detector cuts brightness at 255, as it learned at DAIR. Without a change, two thirds of the points of the second LiDAR would get the same value.

**The rule: one factor for the place** (`bright.py`). All brightness is multiplied by DAIR's median over the place's own median. Both are taken inside the picture, over both LiDARs together. No label is read. The factor is a step of the automatic set-up, for our method and for the detectors we compare with.

| Median brightness | Whole cloud | Inside the picture | Factor |
|---|---:|---:|---:|
| DAIR, 41 training sweeps | 12 | 20 | |
| RESOLVE, camera 4, middle sweep of 202 recordings | 380 | 332 | **0.060** |
| RESOLVE, camera 2, for comparison | 380 | 339 | 0.059 |
| TUMTraf, 81 development sweeps | 11-12 | 8 | 2.5 |

- **The rule was corrected after the dry run, on 1 January 2027.** At first I divided DAIR's median inside the picture by RESOLVE's median of the whole cloud. That gave 0.053 and mixed two things. It came to light when the same rule was to be used at TUMTraf. The dry run was made with 0.053. The correction is 14%, against a shift of about 17 times.
- **Our frozen method does not change at TUMTraf.** T4b used the brightness as shipped there, also for its LiDAR detector, and keeps it. How the unchanged weights do there with 2.5 is being tested.
- An earlier test at TUMTraf found no fault with the brightness ([ATTRIBUTION.md](../repair/ATTRIBUTION.md)). It had medians of 13 and 11, and the whole clouds do agree.
- **Not one factor per recording.** Inside the picture, brightness falls from about 330 to between 29 and 45 in the recordings of 22 November. It is low in 8 of the 9 recordings for which the weather archive gives rain. A wet road swallows the light. A factor per recording would hide that.
- So 13 recordings probably show a wet road: two on 21 November, six on the 22nd, one on the 23rd, one on 7 January and three on 8 January.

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

On the Jetson, 1 January 2027: 119 scans, camera 4, both LiDARs, from the zip files to the last box file. **It ran through, in 480 s. No score was made.** The brightness factor was still 0.053, and the detector as it comes was not yet among the runs. The pictures stay outside the repo because of the dataset's licence.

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

The LiDAR detector is not repeatable to the last digit on the board: two equal runs differ by up to 0.001 m. The shared program `final_both.sh` has a switch against this. The hashes of the protocol need it.

### What the boxes look like, without labels

**The unchanged detector is strong here, once its brightness is matched.** This matters for the main question. Cars only, a match is within 2 m, up to 50 m from the middle at RESOLVE (`added.py`):

| | Its sure cars per frame (above 0.45) | Ours has of them | Our cars per frame (above 0.3) | It has of them |
|---|---:|---:|---:|---:|
| TUMTraf, 1,620 frames | 0.61 | 92% | 5.08 | **20%** |
| RESOLVE, own LiDAR, with the factor | 5.53 | 96% | 6.60 | **78%** |
| RESOLVE, both LiDARs, with the factor | 5.08 | 95% | 6.60 | 74% |
| RESOLVE, both LiDARs, brightness as shipped | 0.19 | 91% | 6.60 | 5% |

- So the gap between ours and the unchanged detector can be much smaller than at TUMTraf. This is one recording of 12 s with about ten vehicles, and it does not say whose boxes are more exact.
- **Matching the brightness makes most of the difference.** With both LiDARs the sure cars rise from 0.19 to 5.08 a frame.

Seen in three pictures and not repaired, because nothing may be tuned on this place:

- **A false car in a hedge.** T4b adds it in 77 of 119 frames at the same spot, with a confidence of 0.41. It stands 50.5 m from the middle, just outside the main region. It counts in the scores without a limit. Another added box that hardly moves lies 6 m behind it.
- **Pickups get a box of car length,** so a part of them sticks out.
- In the second picture a waiting pickup gets a box turned by about 45 degrees. In the third, two pickups have no box of ours above 0.3, and the unchanged detector has both.

## Not checked

- Camera 2 through the whole chain.
- The full test set: about 8,300 scans for each camera. Estimated from the times above: **7 to 9 hours on the board and 16 GB for each camera.** Our version alone needs about 3.5 hours of that. It must be cut into jobs of about 400 scans, whole recordings each.
- Whether the factor for brightness helps or harms. That would need labels. It is fixed beforehand.
- Which version will be frozen. This chain is T4b.

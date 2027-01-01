# The live version with both LiDARs and the detector's cars (version 10)

31 December 2026. Frames 540-2159, one scored run.

**Failed, by one mark.** Against December's live version (`k05_live_no_seeds`), BEV rises by 7.64, and this holds at all three block lengths. But if cars labelled only for the north LiDAR are not excused, it rises by only 4.24, and that is not shown. The rule asked for both. All other marks pass: night cars found at one confidence limit go from 33.8 to 57.3, and centre distance from 45.9 to 53.1. Strict 3D hardly moves (21.87 to 22.93).

**It is live, except at four sweeps.** When the recording is cut after a frame, no box up to that frame changes. This was tested at 20 places before the score. Found after the score: sweeps 546, 562, 564 and 2135 have a successor stamped one nanosecond later, and the tracker treats both as the same moment. So these four frames also used the next sweep. None of the 20 cuts was there. Without this, the boxes of 69 frames change, and there is one box less (10,482 instead of 10,483). That was not scored again.

**It is far behind the offline version.** Strict 3D is 22.93 live and 35.70 offline (T4b). In December the gap was 5.6 points, now it is 12.8. Offline, the second LiDAR gave 8 points of strict 3D. Live, this whole version gains 1.

**These are development results.** The parts were chosen because they had scored well offline on the same frames earlier that day. The idea to help the heading came from an error budget made with development labels. No setting was chosen with labels.

## Scores

Cars only. Cars labelled only for the north LiDAR count neither for nor against. "Cars found" is the share of labelled cars found within 2 m, with one false alarm allowed per frame over all frames.

| | Strict 3D | BEV | Centre distance | Cars found | Night cars found | The same, without the biggest car |
|---|---:|---:|---:|---:|---:|---:|
| `k05_live_no_seeds` (live, south LiDAR), **the reference** | 21.87 | 47.75 | 45.94 | 61.9 | 33.8 | 48.9 |
| **Version 10** (live, both LiDARs, detector's cars) | **22.93** | **55.39** | **53.07** | **69.6** | **57.3** | **54.2** |
| T4b (offline, both LiDARs, detector's cars) | 35.70 | 62.86 | 55.76 | 74.6 | 65.8 | 62.8 |

Both night columns use one limit for day and night. If the night may choose its own limit, the three versions find 34.9, 64.4 and 69.0.

| | Strict 3D day | Strict 3D night | BEV day | BEV night | Centre distance day | Centre distance night |
|---|---:|---:|---:|---:|---:|---:|
| `k05_live_no_seeds` | 17.52 | 52.23 | 48.56 | 54.97 | 49.97 | 25.00 |
| **Version 10** | 21.44 | 51.69 | 54.95 | 62.35 | 53.84 | 54.16 |
| T4b (offline) | 33.66 | 54.51 | 63.39 | 66.44 | 56.76 | 58.17 |

Version 10 minus `k05_live_no_seeds`, with 95% intervals:

| | Change | 2 s blocks | 5 s blocks | 10 s blocks | Without any one car |
|---|---:|---|---|---|---|
| Strict 3D | +1.06 | -2.98 to +6.02 | -4.28 to +7.90 | -5.21 to +9.51 | -2.66 to +3.36 |
| BEV | +7.64 | +1.91 to +10.89 | +1.02 to +12.37 | +0.36 to +13.47 | +2.33 to +10.98 |
| Centre distance | +7.13 | +4.85 to +9.51 | +4.15 to +10.26 | +3.39 to +10.92 | +4.22 to +9.42 |
| Night cars found, one limit | +23.5 | +15.1 to +33.7 | +12.1 to +38.5 | +9.7 to +39.8 | +5.3 to +31.7 |

**The same without excused cars** (every box on a car labelled only for the north LiDAR is a false alarm):

| | Reference | Version 10 | Change | 2 s blocks | 5 s blocks | 10 s blocks | Without any one car |
|---|---:|---:|---:|---|---|---|---|
| Strict 3D | 21.68 | 22.04 | +0.36 | -3.58 to +5.15 | -4.80 to +6.94 | -5.73 to +8.35 | -3.29 to +2.69 |
| **BEV** | 45.45 | 49.70 | **+4.24** | **-1.25 to +7.64** | **-2.21 to +8.84** | **-2.57 to +9.59** | -1.34 to +7.28 |
| Centre distance | 41.87 | 46.85 | +4.98 | +2.57 to +7.56 | +1.80 to +8.36 | +1.07 to +9.07 | +2.23 to +6.99 |
| Night cars found, one limit | 33.3 | 55.4 | +22.1 | +10.0 to +32.0 | +4.2 to +36.7 | +2.9 to +38.0 | +5.0 to +29.8 |

## The marks

| Mark, set before the score, needed in both scorings | North-only cars excused | Not excused |
|---|---|---|
| BEV above zero at 2, 5 and 10 s | passed | **failed at all three** |
| Centre distance above zero at 2, 5 and 10 s | passed | passed |
| Strict 3D not shown worse, and not more than 0.5 lower | passed | passed |
| Night cars at one limit: at least +10 points | passed (+23.5) | passed (+22.1) |
| The same without the biggest night car: higher | passed (+5.3) | passed (+5.0) |

**Against the plan's live targets for strict 3D:** 22.93 is below all of them: 25 for 3 January, 27 for 10 January and 29 for 17 January. The targets went up by 4 on 31 December, because the corrected scoring gives the same December version 21.9 instead of 18.3. *(The first version of this note compared with the old targets, 21, 23 and 25.)*

**A likely reason for the failed mark, not tested:** with the north LiDAR we find more cars that only the north LiDAR has labelled. When they are not excused, each one is a false alarm. Dropping the excuse costs the reference 2.3 points of BEV and version 10 5.7.

## What is live, and what is prepared beforehand

A frame's boxes use that frame and earlier ones of the same recording.

1. **Our own boxes** are made as in December's live version, with the same settings and the same 2D boxes, but from the points of both LiDARs.
2. **The detector's cars** are added as in T4b (`refit.py --live --road`). The tracker looks back only. The heading is the last direction of travel. Without one it is the mean of the detector's headings so far. The confidence is the mean so far. No gap is filled.

Prepared beforehand:

- **Road and background maps, both from s02**, the earlier recording, with both LiDARs (24 sweeps, frames 540-563). For these 24 frames themselves the maps are not live. The road map has 2,601 cells of 1 m. It agrees with the map of s03 (median difference 3 mm over 1,969 shared cells).
- The detector ran again with the road plane of the s02 map, because T4's stored run used the plane of s03.
- The camera calibration, estimated on the development recordings, and the alignment of the two LiDARs, fitted on s03.
- YOLO and the table that turns the detector's DAIR score into a confidence.

**Waiting for the north LiDAR.** Each south sweep is paired with the north sweep nearest in time, and that one can be later. By day this happens in 69% of the frames, usually by 4 ms. At night it is 8%, usually by 76 ms. So a live system has to wait up to 90 ms.

## Checks without labels, before the score

The rule, the marks and the SHA-256 hashes of the code were written down first.

| Check | Result | Mark |
|---|---|---|
| **Live:** the recording cut after frame t, at 10 places by day and 10 at night. Largest change in any box up to t | **passed** at these 20 places: 0.0000038, same number of boxes. Four other sweeps are not live, see above | below 0.0001 |
| **New boxes:** gap between near side and points, day / night | **passed:** 0.14 / 0.14 m | 0.07 to 0.22 m |
| **New boxes** above 0.45 with at least 5 points, day / night | **passed:** 100% / 98% | at least 80% |
| **Heading:** do the detector's headings help our own boxes of waiting cars? | **failed:** only 3 usable cars | at least 5 cars, median at least 2 degrees lower |
| `refit.py` with both new options off gives T4b's stored file | **passed:** identical, 18,027 boxes | identical |

- **The cut test** removes the later frames from the dataset, the 2D boxes, the detector's boxes and the north points, then runs everything from our own boxes on. The places: after frames 29, 59, 99, 149, 199, 299, 399, 549, 749 and 999 of s03, and 29, 59, 99, 149, 199, 249, 299, 379, 459 and 539 of s04. The maps, the calibration and the alignment stay, because they are prepared beforehand.
- **The heading idea is not in version 10.** The test used cars that stand still and then drive off straight, so that their later direction shows how they stood. For the 3 cars found, the error fell from 9.9 to 9.2, 8.7 to 5.9 and 7.4 to 3.6 degrees. That points the right way, but 3 cars are too few by the rule. The version made with these headings was never scored.
- The second heading source, the direction in which earlier cars drove at the same place, was not tried.

## Where the live version loses its points

**Without labels.** For cars that both versions have above 0.45, live and offline boxes differ mostly in heading: 6.4 degrees by day (median, 25 degrees for the worst tenth) and 5.9 at night. Sizes are the same. The bottom differs by 1 cm, the position by 0.11 m across and 0.14 m along the ray by day.

**With labels, after the score (diagnosis only).** Strict 3D gained when one thing at a time is taken from the label:

| Taken from the label | `k05_live_no_seeds` | Version 10 | `t1_both` (offline, without the detector's cars) |
|---|---:|---:|---:|
| Height of the bottom | +16.0 | **+19.5** | +13.7 |
| Score order | +15.5 | +17.1 | +14.4 |
| Missed cars added | **+23.1** | +16.5 | **+17.3** |
| Centre across the ray | +9.2 | +11.5 | +5.8 |
| Size | +10.3 | +7.9 | +7.3 |
| Heading | +6.6 | +5.3 | +0.3 |
| Centre along the ray | +2.6 | +3.3 | -0.5 |
| False alarms removed | +0.5 | +0.9 | +1.9 |

- **Height, position across the ray and heading** each cost live 5 to 6 points more than offline. By day the median heading error is 6.5 degrees live and 3.1 offline, at night 6.2 and 0.2. One in ten day cars is off by more than 25 degrees (offline 8).
- **Many night cars are found with a confidence that is too low for the strict score.** 641 of 1,009 night cars have no box above 0.45, the evaluator's cut. For 324 of them there is a box below it (36 in the reference). So the new night cars lift centre distance and cars found, but hardly strict 3D.
- **Missed cars** are no longer the largest loss over all frames. At night they still are (+40.1).
- I did not test which live part causes which loss. The rule allowed one version only.

## Night cars one by one

Sightings found at one limit, of nine cars:

| Sightings | 311 | 267 | 97 | 84 | 72 | 58 | 41 | 41 | 38 |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| `k05_live_no_seeds` | 0 | 256 | 0 | 0 | 26 | 44 | 15 | 0 | 0 |
| Version 10 | 200 | 258 | 0 | 14 | 41 | 45 | 16 | 0 | 4 |

One car gives 200 of the 237 new sightings. Without it the gain is 5.3 points. Two cars are still never found.

## Not done or not checked

- No second version was scored, whatever came out.
- Speed was not measured here.
- The live proof covers `live.sh`. The detector and YOLO look at one frame at a time, so they were run once and only cut.
- Every car and every recording comes from one intersection. The night has nine cars.
- Frames 0-539 stayed closed.

## Run it

```bash
# once, from the earlier recording; LIDARS=both and NORTH=<north points> are set
python3 exp/roadmap.py $CFG --share s02 --out $MAPS/road.pkl
python3 final/background.py $CFG --share s02 --out $MAPS/bg.pkl
python3 lidar_det/detect.py pointpillars.pth --root <dataset> --frames 540 2160 --lidars both --north $NORTH4 --road $MAPS/road.pkl --out $DETS
# the live version
CFG=... PRED=... YOLO=... DETS=... MAPS=... NORTH=... NORTH4=... SOURCE=... FINAL=final OUT=live_both.pkl bash lidar_det/live.sh
```

Code in `code/edge/jetson_patches/lidar_det/`: `live.sh`, `live_heads.py` (the heading idea, off by default), `check_live.py` (the cut test and the heading test) and the options `--live` and `--road` of `refit.py`, both off by default. Without arguments, the three Python files run their self-tests. The first commit holds the code exactly as it was scored, with `HEADS=0` set from outside. The second commit only makes `HEADS=0` the default of `live.sh`.

# Version 11: the repaired road map and the driving directions

1 January 2027. Frames 540-2159. **Version 11 meets every mark in the checked scorer, which decides. So it is the offline version for the freeze.** It was scored once, at 08:36, by an independent program (#47).

**But the common evaluator does not agree in short recordings.** There strict 3D falls by 1.4 points by day, and two marks would be missed. Both final tests use that evaluator. The scorer was named before, so it is not switched, and T4b does not come back because of this: that would be a choice by labels.

## The result

T4b is made in the same way, each recording alone. North-only cars are excused.

| | Checked scorer, decides: T4b | Version 11 | Common evaluator: T4b | Version 11 |
|---|---:|---:|---:|---:|
| Long recordings, strict 3D | 34.67 | **35.61** | 30.10 | 29.86 |
| Long recordings, BEV | 62.92 | 62.86 | 52.75 | **53.31** |
| Long recordings, centre distance | 55.77 | **56.77** | 55.74 | **56.74** |
| Long recordings, night cars found at one limit | 65.8 | **69.3** | 65.8 | **69.3** |
| 8 day windows of 27 s, strict 3D | 24.87 | **25.63**, higher in 6 of 8 | 22.30 | **20.86, lower**, higher in 2 of 8 |
| 8 day windows, centre distance | 52.20 | **52.91** | 52.01 | **52.71** |
| 3 night windows, strict 3D | 40.03 | **40.54** | 36.65 | **37.30** |

- **Against the stored T4b** (35.70) strict 3D is the same.
- **All marks also hold without excusing any car** in the checked scorer. In the common evaluator the same two marks are missed.
- **The night gain is mostly one car.** Without the biggest car it is 62.8 to 63.0.
- All 12 versions are used. Nobody scores another one before the freeze.

**Why strict 3D falls in the short day windows** (Hulk looked at it after the verdict, with labels; it changed nothing):

- **Three quarters of the fall is one waiting car,** c68d. Without it the change is -0.4 instead of -1.4. Both marks would be missed without it too.
- In the window from 1000 the new version turns this car the right way: 0.9 instead of 9.1 degrees off. But its box then lies 0.32 m to the side, before 0.08 m. In both versions the box is also 0.3 m too low. So its overlap falls from 0.55 to 0.48, just below the limit of 0.5.
- The checked scorer measures the overlap in the camera's tilted coordinates. There the same box stays just above 0.5.
- From above nothing is lost: in that window BEV rises from 56.0 to 58.9.

## What is in it

| Part | What it does | Gate without labels |
|---|---|---|
| Repaired road map (`road_s03c.pkl`) | The old map was 0.34 m too high in a ring around the mast, so cars there float | passed (#42) |
| Driving directions (`places.py`) | A car that waits and is not seen driving takes the direction in which others drove there | passed (#45) |
| RF-DETR as image detector | **Not in it** | failed: 4 of 100 night boxes (#48) |
| Higher scores for waiting cars (`--steady`) | **Stays off,** its gate failed (#38) | failed |

**What I expected before the score:** both repairs were justified without labels, so the score is a guard against harm. I expected little in the long recordings, because by day only few drivers are left for the map there. The gain should show in short recordings, if anywhere. **That was half right:** it shows there in the checked scorer, and the common evaluator says the opposite for strict 3D.

## The marks

Fixed by the lead on 1 January, 05:20, before any score, and written here before the first box of version 11 was made:

1. **The reference is T4b, made in exactly the same way as version 11:** each recording alone. If that is not the stored T4b, it is scored too. It is a reference, not a version.
2. **Full development recordings,** both settings of the north rule. The checked scorer decides, the common evaluator is shown beside it. Strict 3D, BEV and centre distance are each not shown worse and at most 0.5 lower. Night cars found at one limit are at most 1 point lower, also without the biggest car.
3. **Short recordings,** because both final tests are short: the 11 windows of 27 s, both versions made from each window alone. By day the mean strict 3D is higher, and it is higher in at least 5 of the 8 day windows. Centre distance is at most 0.5 lower. At night strict 3D is at most 1 lower. The map leaves out everybody who is seen in the window.
4. **If 2 and 3 hold, version 11 is the offline version for the freeze.** Otherwise T4b stays, and no part goes in alone: no version is left to find out which one it was.

**One mark was changed on 1 January, 05:52, by the lead, before any score and before the boxes were made.** It is the last part of mark 3, the night windows. It now says no only if strict 3D falls by more than 1 *whichever single car is left out*. The reason: T4b against `t1_both`, a step that had passed, gives -3.5 there in the checked scorer and +12.7 in the common evaluator, because few cars decide at night. The change makes this mark easier to meet. All others stay as fixed at 05:20.

**Who judges:** Hulk's program `judge_v11.py` (#47), so that nobody grades their own work. It reads mark 3 like mark 2: the checked scorer decides, in both settings of the north rule.

## The recipe

`final/alone.sh` calls the one program (`final_both.sh`) for each recording or window alone. It has two switches, and without both it is T4b:

```bash
# inside the container on the Jetson
OUT=v11 ROAD=road_s03c.pkl PLACES=places_s03s04.pkl bash final/alone.sh 540 564 564 1597 1597 2160
```

- **`ROAD`** sets the road for every step, also the road plane of the LiDAR detector. Detector boxes from another road map are refused.
- **`PLACES`** is the map of driving directions, made from s03 and s04 with the repaired road map. The end of s02 stays out, because it shows cars of the locked frames. The same file will serve the locked frames.
- Steps that look at single frames and use neither switch (the unchanged detector, the 2D boxes) can be cut out of a stored run.

## The proofs

| Question | Result |
|---|---|
| Both switches off, one run over all 1,620 frames: is it T4b as the program makes it? | **Yes, bit for bit,** all 18,028 boxes |
| Two stored windows of T4b, made again with this recipe | bit for bit, 3,187 and 2,091 boxes |
| Version 11 from raw points, without any step cut out of a stored run (100 day frames) | bit for bit as the shortened way, 1,406 boxes |

- **The manifest** is [`version11_manifest.txt`](version11_manifest.txt): code, weights, maps, model, container, and the data of the three recordings. All runs used the same. Only the calibration differs between the long recordings and the windows: the windows use the one of the set-up check, for both versions.
- **The LiDAR detector** ran again on all frames with the road plane of the repaired map.
- **The map of directions** has 91 drivers, 86 from s03 and 5 from s04. Everyone seen in a run is left out. So 5 drivers remain for the long day recording, 86 for the night one, and 55 to 89 for the windows.

## What changes, counted without labels

**T4b with each recording alone is almost the stored T4b:** 10 day boxes turn by more than 5 degrees, 33 move by more than 10 cm, and nothing changes at night. In one run the recordings had lent each other driving directions. Since it is not equal, this T4b is scored too, as the reference.

**Version 11 against that T4b:**

| Cars | Long, day | Long, night | 8 day windows | 3 night windows |
|---|---:|---:|---:|---:|
| All, T4b / version 11 | 8,695 / 8,640 | 2,668 / 2,550 | 17,461 / 17,405 | 3,863 / 3,698 |
| Above the cut of 0.45, T4b / version 11 | 4,809 / 4,817 | 650 / 682 | 7,821 / 7,845 | 930 / 972 |
| **Pairs, one of them above the cut** | 4,794 | 675 | 7,784 | 956 |
| Bottom moves by more than 10 cm | 8.5% | 13.5% | 10.4% | 14.0% |
| Place moves by more than 10 cm | 8.2% | 13.5% | 14.5% | 14.9% |
| Turned by more than 5 degrees | 1.6% | 4.9% | 11.2% | 20.8% |
| Turned by more than 20 degrees | 0.1% | 2.1% | 0.8% | 0.8% |
| Score changes by more than 0.05 | 1.1% | 7.3% | 3.8% | 5.0% |
| Without a partner within 1 m, above the cut | 27 / 33 | 8 / 24 | 82 / 90 | 10 / 34 |

- **The road map works everywhere:** nearly every box whose height changes goes down (one of 406 by day goes up).
- **The directions work in short recordings,** as expected: 11% of the day boxes turn there, against 1.6% in the long one.
- **Many weak boxes lie elsewhere.** By day 801 cars of T4b have no partner within 1 m, at night 878. Nearly all are below the cut. The LiDAR detector places its weak boxes a little differently with the new road plane, and the tracker then links them differently. Above the cut, night gains 32 boxes.

## How it was scored

One call of `judge_v11.py` (#47, 7773fa7) answered every mark with yes or no. I made the boxes, Hulk wrote and ran the judge, and the lead computed the long recordings a second time in both scorers. The boxes cannot show whether the map left out the cars of a window. The code and its self-test do: `places.py` leaves out every driver who was seen in the frames of the run.

# Does LiDAR brightness alone break a ready-trained roadside detector?

**Status: rule and expectation, written on 1 January 2027 before anything was run.** Results go below the line at the end.

**Why.** At the second intersection (RESOLVE) the unchanged detector finds about three times as many sure cars once the brightness of the LiDAR points is brought to DAIR's level. At TUMTraf the same step changes nothing. Both are counts without labels. Here we change only the brightness, at the place where both detectors were trained. So we see what brightness alone can do, without any label of a target.

## What is run

- **Data:** 600 of DAIR-V2X-I's 5,042 training sweeps, evenly spaced, with DAIR's labels. No target sweep, no target label.
- **Detectors, unchanged:** V2XFusion (INT8, camera and LiDAR) and the published DAIR PointPillars (LiDAR only).
- **One change:** every brightness value is multiplied by a factor before the detector sees it. PointPillars then cuts at 255, as always.

| Factor | What has this level (median inside the picture, DAIR = 20) |
|---:|---|
| 0.4 | TUMTraf (8) |
| 1 | DAIR |
| 4 | between |
| 8.5 | RESOLVE, the LiDAR the unchanged detector uses (169) |
| 17 | RESOLVE, both LiDARs together (332) |

## How it is measured

- **The common evaluator:** strict 3D and centre distance, no confidence cut. Also shown: vehicles found with one false alarm per sweep, and sure boxes per sweep (above 0.45).
- **Vehicles:** DAIR's cars, vans, trucks and buses count as one class, for labels and boxes, up to 70 m.
- **Intervals:** 95%, 2,000 draws of blocks of 10 neighbouring sweeps, seed 11. Also the change for each mast alone.

## Words that are fixed now

- **Breaks:** the detector loses at least half of its score at factor 1, in strict 3D and in centre distance, and both intervals lie below zero.
- **Harmless:** both intervals lie within 5 points of zero.
- Anything else is **in between**, and is called that.

## What I expect

| | 0.4 | 4 | 8.5 | 17 |
|---|---|---|---|---|
| V2XFusion, centre distance | -1 to -4, harmless | -5 to -20 | about -35, breaks | -60 or more, breaks |
| PointPillars, centre distance | -1 to -4, harmless | -2 to -10 | -5 to -20 | -10 to -30, does not break |

PointPillars should suffer less, because the cut at 255 keeps its input in the range it knows.

## What follows from it, decided now

The prediction for both places is written and pushed right after this test, before any score with matched brightness is looked at:

- **V2XFusion breaks at 8.5:** at RESOLVE, matching the brightness is predicted to be shown better in both measures.
- **V2XFusion does not break at 8.5:** no gain is predicted there, and the count was misleading.
- **V2XFusion is harmless at 0.4:** at TUMTraf, matching is predicted to stay within 5 points of zero.
- **It is not harmless at 0.4:** the prediction for TUMTraf is a gain, of the size seen here.

## Limits, known before

- **Both detectors were trained on these sweeps.** Their scores are higher here than on new ones. Only the changes count.
- **A factor copies the level, not the shape.** RESOLVE's brightest tenth lies above 3,975 (one LiDAR), DAIR's times 17 above 1,666. And a raw signal fades with distance in its own way. So RESOLVE can be worse than factor 17 shows.
- **The prediction is not blind.** The counts at both places were known before this page was written.
- Only whether brightness can do it. Other causes stay open.

## Added after the rule was written

- On 1 January at 04:15 another agent (Scarlet) saw a partial score of the run with brightness times 2.5 on 540 development frames by accident, before the prediction, and told nobody the values. The author of this page does not know them and did not ask. The marks for RESOLVE (#37) were pushed at 04:02, before this.

---

# Results and prediction (1 January 2027, 08:33 PST)

Written before any score with matched brightness was looked at, at either place. All six jobs ran without an error, with the program pushed at 03:52.

## The prediction

| Place | Prediction, by the rule above | It was wrong if |
|---|---|---|
| **RESOLVE** | **No gain.** The brightness claim of #37 will not hold: matched minus as shipped, own LiDAR, is not shown in both measures | the gain is shown in both measures |
| **TUMTraf** | **No real change.** Matched (factor 2.5) minus as shipped stays within 5 points of zero, with its whole 95% interval, in strict 3D and in centre distance | any of the two intervals leaves ±5 points |

There is one prediction for each place, and no second one beside it.

## The numbers

600 sweeps, 9,170 vehicles, up to 70 m. Change against factor 1, with 95% interval.

| | Factor | Strict 3D | Change | Centre distance | Change | By the fixed words |
|---|---:|---:|---|---:|---|---|
| **V2XFusion** | 0.4 | 53.3 | -0.3 (-0.8 to +1.7) | 95.3 | +0.1 (-0.1 to +0.4) | harmless |
| | 1 | 53.6 | | 95.3 | | |
| | 4 | 47.1 | -6.5 (-8.0 to -4.1) | 93.6 | -1.7 (-2.5 to -1.3) | in between |
| | **8.5** | 31.8 | **-21.7** (-23.7 to -18.4) | 77.4 | **-17.9** (-21.2 to -14.8) | **in between** |
| | 17 | 14.5 | -39.0 (-42.0 to -36.0) | 51.6 | -43.6 (-48.1 to -39.9) | in between |
| **PointPillars** | 0.4 | 89.6 | -0.3 (-2.8 to -0.2) | 88.2 | -1.4 (-2.2 to -0.9) | harmless |
| | 1 | 89.9 | | 89.6 | | |
| | 4 | 84.8 | -5.1 (-7.7 to -2.6) | 83.9 | -5.7 (-8.0 to -4.2) | in between |
| | 8.5 | 69.5 | -20.4 (-25.2 to -17.8) | 67.5 | -22.2 (-26.0 to -19.1) | in between |
| | 17 | 38.8 | -51.1 (-53.7 to -48.5) | 32.4 | -57.2 (-59.9 to -55.0) | **breaks** |

| | Factor | 0.4 | 1 | 4 | 8.5 | 17 |
|---|---|---:|---:|---:|---:|---:|
| **V2XFusion** | Vehicles found, one false alarm a sweep | 99.8 | 99.8 | 98.6 | 85.7 | 63.1 |
| | Sure boxes a sweep | 11.28 | 11.27 | 10.70 | 8.15 | 5.33 |
| **PointPillars** | Vehicles found, one false alarm a sweep | 90.5 | 91.5 | 86.5 | 72.8 | 42.6 |
| | Sure boxes a sweep | 6.20 | 5.97 | 5.46 | 3.87 | 1.55 |

Centre distance, change for each mast alone:

| Mast | Sweeps | V2XFusion 4 | 8.5 | 17 | PointPillars 4 | 8.5 | 17 |
|---|---:|---:|---:|---:|---:|---:|---:|
| YiZhuang11North151 | 55 | -3 | -28 | -60 | -10 | -36 | -74 |
| YiZhuang11South153 | 58 | -7 | -54 | -77 | -31 | -63 | -75 |
| YiZhuangdatasetNorth151 | 306 | -2 | -16 | -45 | -3 | -19 | -56 |
| YiZhuangdatasetWest152 | 177 | -1 | -10 | -32 | -3 | -15 | -53 |

Four sweeps of a fifth mast are too few for a line.

## What it shows

- **Too much brightness alone does real harm,** and more of it does more. At RESOLVE's level V2XFusion loses about 20 points in both measures, at every mast. It does not break: it loses 41% of its strict 3D and 19% of its centre distance, and the fixed mark was half of both.
- **Too little brightness, as at TUMTraf, does none.** So brightness does not explain why the unchanged detector fails there.
- **It does not explain the threefold count at RESOLVE.** Going back from 8.5 to 1 gives 1.4 times as many sure boxes here (8.15 to 11.27). At RESOLVE the match gave 3.0 times as many (1.83 to 5.53). Something else must add to it, or the two places react differently.
- **Our own LiDAR detector needs the match at RESOLVE.** With both LiDARs together (factor 17) PointPillars breaks. This supports the brightness step of the set-up, without any label of RESOLVE.

## Where my expectation was wrong

- **V2XFusion** took all four factors better than I expected. At 8.5 I expected about -35 and a break; it was -17.9 and no break. At 17 I expected -60 or more; it was -43.6.
- **PointPillars** was as expected at 0.4 and 4, a little worse at 8.5 (-22.2, expected -5 to -20), and far worse at 17 (-57.2, expected -10 to -30).
- **I expected PointPillars to suffer less than V2XFusion. It does not.** The cut at 255 does not protect it. At factor 17 DAIR's median of 20 becomes 340, so more than half of the points get the same value. That is a likely reason, not a tested one.

## Weak points, seen after the numbers

- **The rule is coarse.** **The same test took 22 points in strict 3D and 18 in centre distance from the detector at RESOLVE's level.** That is a clear loss, and it speaks against our own prediction of "no gain". It asks whether the detector breaks. The claim of #37 asks less: whether matching helps clearly. A clear loss of 20 points that is not a break therefore leads to "no gain". I saw this only with the numbers in front of me, so the rule and the prediction stay. If the claim holds after all, the prediction was wrong, and we say so.
- **One sentence under "Limits" compared the wrong LiDAR.** The value 3,975 belongs to RESOLVE's second LiDAR. The brightest tenth of the camera's own LiDAR starts at 428, and DAIR's times 8.5 at 833. So for the own LiDAR the test is not too mild at the bright end.
- **V2XFusion's strict 3D is low even at factor 1** (53.6, against 95.3 in centre distance). I checked that the boxes are read correctly: centre, length and heading fit the labels (medians within 0.01 m and 0.3 degrees). The boxes are too narrow (median 0.25 m) and too low (0.32 m).
- **The two masts with the fewest sweeps lose most.** I did not look for the reason.
- Both detectors were trained on these sweeps, and a factor copies only the level of the brightness. A raw signal that fades with distance was not tested.

# The one score at TUMTraf (1 January 2027, 08:46 PST)

Scored once, after the prediction was pushed (08:33, commit `ed5f8b9`). The run was made earlier, on 1 January at 02:20 to 02:40, without labels. Unchanged detector, south LiDAR, 1,620 development frames, same program and settings as the unchanged run. Only the brightness is multiplied by 2.5. It is a baseline, not a version of our method.

**The prediction holds: no real change.** All intervals for strict 3D and centre distance stay within 5 points of zero, with both scorers, both north rules, and blocks of 2, 5 and 10 s.

| North-only cars excused, 10 s blocks | As shipped | Matched | Change |
|---|---:|---:|---|
| **Strict 3D,** checked scorer | 1.89 | 2.06 | +0.16 (-0.47 to +0.84) |
| Strict 3D, common evaluator | 1.32 | 1.37 | +0.05 (-0.65 to +0.28) |
| BEV, checked scorer | 4.35 | 4.38 | +0.03 (-1.40 to +0.55) |
| BEV, common evaluator | 4.69 | 4.59 | -0.10 (-1.28 to +0.11) |
| **Centre distance,** the same in both | 7.38 | 6.39 | **-0.99** (-1.56 to -0.25) |
| Cars found, one limit | 22.9 | 21.6 | **-1.29** (-1.95 to -0.60) |

With no car excused, centre distance falls from 6.45 to 5.56: -0.88 (-1.47 to -0.21). Bold change: shown with 2, 5 and 10 s.

- **It was an easy prediction.** The detector has only 1.9 points in strict 3D and 7.4 in centre distance here. It could not have lost 5 points in strict 3D at all. Only a clear gain could have broken the prediction, and there is none.
- **Matching makes it slightly worse, and that is shown.** It loses 1.0 point of 7.4 in centre distance. I did not expect a direction and did not look for the reason.
- **So brightness is not why the unchanged detector fails at TUMTraf.** The test on DAIR says the same from the other side.
- **At night** strict 3D and centre distance are zero in both runs.

## Not checked

- The score at RESOLVE. Its labels stay closed until the test of #37.
- A factor for each sweep, or a raw signal that fades with distance.
- Why two of DAIR's masts lose most, and why PointPillars loses more than V2XFusion.

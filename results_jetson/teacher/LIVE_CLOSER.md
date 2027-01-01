# Bringing the live version closer to the offline one, without labels

1 January 2027. Frames 540-2159. Everything up to the one scored run was done without labels.

**Live and offline see the same sensors, but live is much worse.** Version 10 (live) has 22.93 in strict 3D, T4b (offline) 35.70. So we used our own offline boxes as the teacher, measured how far live is from them, found the parts that cause it, and repaired those with past data only.

**Passed (version 12, one scored run).** Strict 3D rises from 22.93 to **28.43**, BEV from 55.4 to 57.6, and night cars found at one limit from 57.3 to 62.0. All marks hold in both scorings. This is the last live score before the freeze.

- **It is above the plan's live targets for 3 January (25) and 10 January (27)**, and 0.6 below the one for 17 January (29).
- **The gain is by day.** At night strict 3D stays where it was (51.7 to 51.0).
- **With the common evaluator the gain is smaller and less certain:** +2.5 in 3D, shown with blocks of 2 s only. The marks were set for the checked scorer.
- **Offline is still better:** T4b has 35.70.
- **These are development results.** The repairs were chosen without labels, but on the same frames that were scored.

## The scored run

Cars only. Cars labelled only for the north LiDAR count neither for nor against. Night cars found: one confidence limit for day and night.

| | Strict 3D | BEV | Centre distance | Cars found | Night cars found | The same, without the biggest car |
|---|---:|---:|---:|---:|---:|---:|
| `k05_live_no_seeds` (live, December) | 21.87 | 47.75 | 45.94 | 61.9 | 33.8 | 48.9 |
| Version 10 (live), **the reference** | 22.93 | 55.39 | 53.07 | 69.6 | 57.3 | 54.2 |
| **Version 12** (live, this note) | **28.43** | **57.63** | **53.90** | **71.0** | **62.0** | **56.9** |
| T4b (offline) | 35.70 | 62.86 | 55.76 | 74.6 | 65.8 | 62.8 |

| | Strict 3D day | Strict 3D night | BEV day | BEV night | Centre distance day | Centre distance night |
|---|---:|---:|---:|---:|---:|---:|
| Version 10 | 21.44 | 51.69 | 54.95 | 62.35 | 53.84 | 54.16 |
| **Version 12** | **26.70** | 50.99 | 57.12 | 61.91 | 54.41 | 54.98 |
| T4b (offline) | 33.66 | 54.51 | 63.39 | 66.44 | 56.76 | 58.17 |

Version 12 minus version 10, with 95% intervals:

| | Change | 2 s blocks | 5 s blocks | 10 s blocks | Without any one car | Mark |
|---|---:|---|---|---|---|---|
| Strict 3D | **+5.50** | +2.14 to +8.99 | +1.34 to +10.03 | +1.00 to +10.78 | +3.36 to +6.72 | at least +2, above zero at 2 s: **passed** |
| BEV | +2.23 | +1.01 to +5.82 | +0.63 to +6.37 | +0.58 to +6.55 | +1.15 to +4.08 | not shown worse: **passed** |
| Centre distance | +0.83 | -0.15 to +1.73 | -0.39 to +1.84 | -0.46 to +1.81 | +0.48 to +1.55 | not shown worse: **passed** |
| Night cars found, one limit | +4.8 | +1.1 to +8.8 | +0.2 to +9.5 | -0.1 to +8.9 | +2.7 to +6.5 | not more than 1 lower: **passed** |

**The same without excused cars** (every box on a car labelled only for the north LiDAR is a false alarm):

| | Version 10 | Version 12 | Change | 2 s blocks | 10 s blocks | Without any one car |
|---|---:|---:|---:|---|---|---|
| Strict 3D | 22.04 | 27.41 | **+5.37** | +2.23 to +8.78 | +1.22 to +10.60 | +3.17 to +6.59 |
| BEV | 49.70 | 52.03 | +2.33 | +0.90 to +5.95 | +0.74 to +6.57 | +1.48 to +4.20 |
| Centre distance | 46.85 | 48.02 | +1.17 | +0.21 to +1.99 | -0.09 to +2.17 | +0.84 to +1.99 |
| Night cars found, one limit | 55.4 | 59.3 | +3.9 | +0.8 to +12.4 | -0.1 to +19.2 | +1.4 to +5.3 |

**Against the other two versions** (north-only cars excused, 10 s blocks):

| | Against `k05_live_no_seeds` | Against T4b (offline) |
|---|---|---|
| Strict 3D | +6.56 (+0.91 to +14.24) | -7.26 (-11.04 to -1.70) |
| BEV | +9.87 (+3.89 to +16.65) | -5.23 (-8.77 to -1.33) |
| Centre distance | +7.96 (+4.11 to +11.65) | -1.86 (-4.31 to +0.46), not shown |

Against December's version all three gains also hold without excused cars. So version 12 passes the mark that version 10 missed (BEV +6.57, 10 s: +0.39 to +13.68).

**With the common evaluator** (`code/edge/evaluate`, AP at 50% overlap in 3D and from above, mean centre distance AP; north-only cars excused):

| | 3D | BEV | Centre distance |
|---|---:|---:|---:|
| `k05_live_no_seeds` | 16.90 | 37.20 | 45.89 |
| Version 10 | 17.94 | 45.52 | 53.04 |
| **Version 12** | **20.46** | **46.67** | **53.88** |
| T4b (offline) | 30.13 | 52.74 | 55.73 |

With this evaluator the gain in strict 3D is smaller and less certain: +2.52, above zero with blocks of 2 s (+0.26 to +5.14), but not shown with 5 s (-0.52 to +5.78) or 10 s (-0.95 to +6.18). Without excused cars it is the same picture (+2.40; 2 s: +0.20 to +4.89). BEV (+1.14) and centre distance (+0.84) are not shown at any block length; without excused cars centre distance (+1.17) is shown at 2 and 5 s. No mark was set for this evaluator. It counts every box without a confidence cut, the checked scorer only those above 0.45.

**The measure without labels was a better guide than we had expected.** From December's version to version 10 it had risen by 14.7 points, and strict 3D by only 1.1. So I had written down before the score that the mark of +2 might be missed. This time the measure rose by 12.3 and strict 3D by 5.5. It was wrong in one point: it promised a large gain at night from one car, and strict 3D at night did not rise.

## The measure without labels

T4b's cars with a confidence above 0.45 take the place of labels (5,459 boxes of 73 cars). The checked scoring then works unchanged (`own_labels.py`). T4b itself gets 100 in strict 3D and BEV, but 99.4 in centre distance: that scorer also counts boxes at 0.45 or below, and here T4b's own are false alarms. No label file is opened. What both versions get wrong stays invisible.

| Against T4b's boxes | Version 10 | Repaired |
|---|---:|---:|
| Strict 3D AP, all / day / night | 59.4 / 61.0 / 50.8 | **71.7 / 71.8 / 74.3** |
| BEV AP | 71.1 / 73.1 / 54.3 | 82.2 / 82.3 / 78.9 |
| Centre distance AP | 82.8 / 83.2 / 78.5 | 86.8 / 87.7 / 81.4 |
| Live boxes that overlap an offline box by half, from above / in 3D | 85% / 77% | 89% / 82% |
| Offline boxes that have a live box within 2 m, day / night | 85% / 54% | 87% / 82% |

Differences to the offline box of the same car, median and worst tenth:

| | Version 10, day | Repaired, day | Version 10, night | Repaired, night |
|---|---:|---:|---:|---:|
| Heading, degrees | 6.4 / 25.3 | **2.2 / 12.7** | 5.9 / 6.6 | **1.1 / 3.3** |
| Across the ray, m | 0.108 / 0.404 | 0.072 / 0.307 | 0.040 / 0.202 | 0.032 / 0.156 |
| Along the ray, m | 0.139 / 0.511 | 0.088 / 0.322 | 0.034 / 0.189 | 0.023 / 0.217 |
| Bottom, m | 0.011 / 0.133 | 0.012 / 0.133 | 0.011 / 0.133 | 0.014 / 0.330 |

The size is the same in all versions.

## Which part costs what

Version 10 with one part replaced by its offline form. Strict 3D AP against T4b:

| Part taken from offline | Day | Night |
|---|---:|---:|
| Nothing (version 10) | 61.0 | 50.8 |
| Heading prior in the box fit, from the whole recording | **+9.5** | +0.1 |
| Position after the tracker (looks ahead) | **+8.0** | -0.2 |
| Pooled sweeps (links from the whole track) | +6.8 | 0.0 |
| Background map of the recording itself | +4.1 | 0.0 |
| Road map from the day recording | +3.9 | +3.6 |
| Heading after the tracker | +2.9 | -0.2 |
| Confidence over the whole track | +0.8 | **+23.3** |
| Size over the whole track | 0.0 | +0.1 |
| Filled gaps | 0.0 | +0.3 |
| Road plane of the detector | -0.1 | +0.1 |
| The whole box pass together | +25.1 | +4.0 |
| The whole tracker together | +10.8 | +29.0 |

By day the boxes are the problem, mainly through the heading. At night it is the confidence.

## The repairs

All use past frames only and work one frame at a time (`live_closer.py`, built on `live_step.py`).

1. **Heading.** Version 10 took a car's direction from the tracker's speed. Noise of a waiting car often looked like driving: in 35% of the sightings of a car that "had driven before", this direction was off by more than 10 degrees. Now the direction comes from the last 3 m of the car's path. A car that has not driven yet takes the direction in which earlier cars drove at this place, the one nearest to the detector's heading. This also leads the box fit.
2. **Guard for standing cars.** When a car stands, its own last direction counts only if an earlier driver or the detector agrees within 15 degrees.
3. **Pooled sweeps.** The points of a car that does not surely drive are no longer shifted.
4. **Position.** The tracker assumes 0.4 to 0.6 m of noise, so that it does not lose cars. That made driving cars lag: 0.31 m from the offline place, while the raw fit was only 0.17 m away. The output now has its own filter with 0.4 times that noise.
5. **Confidence.** For the detector's cars, version 10 averaged over values that were averages already, so a weak start counted for a long time. Now it averages once.

Each repair left out of the final composition, with 95% intervals over blocks of 10 s:

| | Day | Night |
|---|---|---|
| All repairs, against version 10 | **+10.8** (+6.0 to +13.7) | **+23.5** (+8.6 to +31.2) |
| The same without the car that helps most | +6.5 | **+1.3** |
| Heading with its guard | +8.6 (+3.2 to +13.9) | +0.1 (-2.4 to +2.7) |
| Position | +3.6 (+0.6 to +6.4) | +0.1 (-2.2 to +0.6) |
| Pooled sweeps | +2.5 (-0.4 to +3.1) | -0.3 (-2.8 to +0.2) |
| Confidence | -0.9 (-1.6 to +1.4) | +23.6 (+9.2 to +31.6) |

**The night gain is one car.** It stands at one place about 49 m ahead for most of its 226 sightings. Its confidence moves from 0.44 to 0.47, over the evaluator's cut at 0.45.

## How the repairs were chosen, and where I changed the rule

The rule was written before the first result: a repair had to help by day and at night. I changed it twice, without having seen any label:

- **The first rule could not work.** Even the perfect, offline form of a part helps only the day or only the night (table above). New rule: more than 0.3 points better in one, not more than 0.3 worse in the other.
- **Averaging the confidence once breaks that rule by day** (-0.9 in the end, -0.1 alone). I kept it because it has no number to choose, and because a check without any cut favours it in both: live minus offline confidence of these cars goes from -0.050 to -0.011 by day and from -0.059 to -0.031 at night.
- **The guard does not pass it either** (day -0.4, night +0.2). I kept it for safety: one waiting car had moved the day score by 11 points when a small change froze its heading 59 degrees wrong. Over five neighbouring settings the day score is 68.4 to 73.0 with the guard and 61.3 to 72.2 without.
- **The path length:** the day prefers 4 m, the night 3 m. I took 3 m, the middle of the 2, 3 and 4 m tried.

## What did not help

| Tried | Result against T4b's boxes |
|---|---|
| Background map that grows with every fourth past sweep | Agrees with the offline one in 97% of the points after 20 s (at the start 92%), but the day falls by 3.6. A car that has waited for half of the time so far becomes background |
| Road map that grows, from the south LiDAR or from both | Day -0.3 or +1.2, night +0.6 or -16.4 |
| Trusting our own cars from the third sighting, not the fifth | By day it finds 89 instead of 87% of the offline boxes, but strict 3D falls by 0.3 |
| Confidence over the last 10, 20 or 40 sightings only | Worse, day and night |
| Curve correction of the path | Better on single headings, but it froze one waiting car's heading wrongly |
| Detector's heading alone | Not run in the full step. On the logged tracks it is good for cars that have not moved yet (median 1.3 degrees), not for turning ones |

**The offline road map is wrong in one corner.** Near x 10 to 17 and y -15 to -4, the raw returns of all three recordings put the road at about -2.3 m, but the map that T1, T4b and the December version use says -1.85 m. Under 268 of the 4,726 day cars the two maps differ by more than 0.3 m. So these offline boxes probably float by about half a metre. That is why live was not pulled towards this map. It may be worth a repair in the offline version.

## Is it live?

**Yes.** The recording was cut after frame t, and everything later was removed from the dataset, the 2D boxes, the detector's boxes and the north points. At 24 places no box up to t changed by more than 0.000004 (mark: 0.0001), and the number of boxes was the same. Ten places are by day and ten at night, as for version 10. The other four are the sweeps with a doubled time stamp (546, 562, 564 and 2135), where version 10 had used the next sweep. That no longer happens.

The board and the laptop give exactly the same 10,641 cars. A first look at the time on the board: 159 ms per frame (median; 275 ms for the slowest 5%), without the two detectors. Most of this step is still plain Python. *(Later the same night it is in C: 18 ms, and 74 ms for the whole chain with both detectors, for cars and without V2XFusion. See [T8_SPEED.md](T8_SPEED.md).)*

Prepared beforehand, as in version 10: road and background maps from s02, the camera calibration, the alignment of the LiDARs, YOLO, the detector and its DAIR table. The directions of earlier drivers start empty with s02, so s03 knows 24 sweeps and s04 knows s02 and s03. A real roadside unit would have weeks.

## Not done or not checked

- No other live version was scored. Which repair brings how much with labels is not known; the table of single repairs is against our own offline boxes only.
- The choice of parts rests on our own offline boxes at one intersection. Live can now also copy their mistakes.
- Day and night were not separate in time for the teacher: T4b's road map and calibration come from the same recordings.
- The time on the board is a first look only, see above. The fit with several headings has a compiled version that gives the same answer, but it is not used here.
- Pooled sweeps were the third largest part by day (+6.8). The repair recovers only some of it. I did not look further.

## Run it

```bash
# environment as for live.sh; FINAL holds live_step.py, boxfit.c and fusefit_fast.py too
OUT=live_closer.pkl bash lidar_det/live_closer.sh
SH=lidar_det/live_closer.sh PLACES=live_closer.pkl.places python3 lidar_det/check_live.py cut live_closer.pkl --work DIR --cuts s03:29,59 s04:29
```

Without arguments, `live_closer.py` runs its self-test. The measure: see the head of `own_labels.py`.

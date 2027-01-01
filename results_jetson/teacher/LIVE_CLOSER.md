# Bringing the live version closer to the offline one, without labels

1 January 2027. Frames 540-2159. Nothing here was scored with labels.

**Live and offline see the same sensors, but live is much worse.** Version 10 (live) has 22.93 in strict 3D, T4b (offline) 35.70. So we used our own offline boxes as the teacher, measured how far live is from them, found the parts that cause it, and repaired those with past data only.

**Result against our own offline boxes:** strict 3D AP rises from 59.4 to 71.7 (100 would be equal to offline). The day gain is solid. The night gain comes almost only from one car.

**This is not yet a better score.** The measure is a weak guide: from December's live version to version 10 it rose by 14.7 points (44.7 to 59.4), while strict 3D with labels rose by only 1.1. One scored run has to decide.

## The measure

T4b's cars with a confidence above 0.45 take the place of labels (5,459 boxes of 73 cars). The checked scoring then works unchanged (`own_labels.py`). T4b itself gets 100. No label file is opened. What both versions get wrong stays invisible.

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

The board and the laptop give exactly the same 10,641 cars. A first look at the time on the board: 159 ms per frame (median; 275 ms for the slowest 5%), without the two detectors. Most of this step is still plain Python.

Prepared beforehand, as in version 10: road and background maps from s02, the camera calibration, the alignment of the LiDARs, YOLO, the detector and its DAIR table. The directions of earlier drivers start empty with s02, so s03 knows 24 sweeps and s04 knows s02 and s03. A real roadside unit would have weeks.

## Not done or not checked

- **No score with labels.** The lead decides about it.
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

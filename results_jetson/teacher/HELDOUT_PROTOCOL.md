# The one-time test on frames 0-539

**Status: a proposal. Nothing of these frames has been opened for it. Nothing runs without the user's yes.** The programs named here are in pull requests 34 and 44, the system itself in 49.

## The test in two minutes

**Why.** We built a system that finds cars with a roadside camera and two laser scanners (LiDARs). It was never trained with labels from this junction. But we chose between its versions by looking at their scores on 1,620 labelled frames. Scores on those frames may therefore be too good. The dataset has 540 more frames that we locked away for one honest test.

**The main question.** Does our system beat the unchanged detector, the one that was trained in another city and simply moved here?

- It must be better in two ways: at finding the right place of a car (*centre distance*) and at drawing the right box around it (*strict 3D*).

**The second question.** Would a second camera on the same mast help?

- It is asked last, on the version before our final one (T4b), because the camera was added to that one. Its answer changes nothing about our system. A loss is reported just like a gain.

**What counts as a yes.** The gain must be larger than chance can explain: the 95% interval stays above zero, in every way of counting that is fixed below. It must also stay a gain when any single car is left out. Otherwise we write "not shown".

**How it is kept honest.**

1. The system is frozen on 17 January. A list of fingerprints (SHA-256) of every file proves that nothing changed.
2. The computer makes all boxes first. Only then does it open the labels.
3. It runs once. Afterwards nothing may be tuned and repeated. If the scoring crashes, it may be repaired by a [rule that is fixed now](#if-the-scoring-crashes).
4. Everything is published, whatever comes out.

**What to expect.** A clear yes to the main question. We cut our development recordings into pieces as short as the locked ones and made our boxes again from each piece alone. All 39 pairs of pieces gave a yes. The locked frames may be harder, because we chose the system on the development recordings. The later claims are less sure, and the second question has only a small chance of a yes.

**One warning.** We chose the final version with another scorer than the one this test uses. By this test's scorer its boxes are slightly worse in such short pieces than those of the version before: 20.9 against 22.3 points in strict 3D, by day. The main question does not hang on that: there our lead is about 18 points.

**Our numbers will be lower than in our earlier notes.** Our system judges a car by its whole visit. In half a minute it often sees only a part of that visit.

**What the test cannot say.** It is 54 seconds of one evening, with about 30 cars, at the same junction. It says nothing about the night, rain or other places. A second junction (RESOLVE) has its own test.

**What you decide:** [yes or no, and six blanks](#what-the-user-decides).

---

## The frames

| | Frames | Length | Day | Light |
|---|---:|---:|---|---|
| Recording s01 | 282 (0-281) | 28 s | 7 March | dusk |
| Recording s02, without its last 24 frames | 258 (282-539) | 26 s | 7 March | dusk |

Same junction, camera and LiDARs as in development. So this tests new traffic, not a new place. About 15 different cars drive through each recording, so the true sample is small. The second place is RESOLVE, with its own protocol.

## Versions in the table

| Name | What it is | LiDARs |
|---|---|---|
| `det_own` | V2XFusion, trained on DAIR, unchanged | south |
| `det_both` | The same with the points of both LiDARs | both |
| `pillars` | The published DAIR PointPillars, unchanged, alone. It gets our repaired road map | both |
| `k01_no_seeds` | Our version of December | south |
| `v11_both` | Version 11 before its LiDAR detector adds cars. The camera finds the cars | both |
| `det_bright` | The first row with the LiDAR brightness times 2.5. A row **without a claim** | south |
| **`v11`** | **The candidate, version 11:** the camera and the LiDAR detector find cars, our own fit places them. Road map repaired, and a waiting car takes the direction in which others drove at its place | both |
| `t4b` | The version before it, without the two repairs. A row **without a claim** | both |
| `t4b_cam` | T4b plus cars that only the mast's second camera sees, if they hold at least 5 LiDAR points. Exactly version 8 of 31 December | both |
| `t4b_wait` | T4b, but a car that waits while the recording begins or ends, and is seen without gaps, counts as seen twice. A row **without a claim** | both |
| `live` | Version 12: a frame's boxes use that frame and earlier ones only. A row **without a claim** | both |

- No version was trained on TUMTraf, and none reads a label while it makes boxes. But our versions were **chosen** with development labels (frames 540-2159).
- **Why version 11 is the candidate.** It was scored once, on 1 January, by an independent program, against marks fixed before the score. (One of them, for the night windows, was loosened before the score.) It met every mark in the checked scorer, which had been named to decide. **In the common evaluator, which this test uses, two marks would have been missed:** in day windows of 27 s strict 3D falls from 22.3 to 20.9 and is higher in only 2 of 8. Three quarters of that fall is one waiting car. We do not go back to T4b because of it, since that would be a choice by labels. Both repairs had passed gates without labels (pull requests 42, 45 and 49).
- **The row `t4b`** shows whether the two repairs help on new frames. It costs nothing, because the run makes it anyway.
- **Ours are offline versions.** They look at the whole recording, also at later frames. A roadside unit could not do that live.
- **The live version** (`live`, version 12 of pull request 36) gets a row if the user says yes. It has no claim. On s01 and s02 it uses maps from s03, recorded two months later. Its own s02 maps cannot be used, because s02 is part of the test. With the maps of s03 one night car falls below the cut (0.47 to 0.43), so its numbers hang on single cars. Directions of earlier drivers start empty with s01.
- **The row `det_bright`** is the unchanged detector with one LiDAR, its brightness multiplied by 2.5. That brings it to the level the detector was trained with. It has no claim either. One sentence below the claims says whether both measures stay within 5 points of `det_own`. Tom's prediction (branch `brightness-test`, commit ed5f8b9), word for word: "Prediction: no real change. Matched (factor 2.5) minus as shipped stays within 5 points of zero, with its whole 95% interval, in strict 3D and in centre distance. Reason: at DAIR the unchanged detector is not hurt by TUMTraf's brightness (factor 0.4: -0.3 and +0.1 points, both intervals within 2; results_jetson/brightness/DAIR_TEST.md). Date: 1 January 2027, 08:33 PST."
- **Which calibration each row uses.** Our versions (`k01_no_seeds`, `v11_both`, `v11`, `t4b`, `t4b_cam`, `t4b_wait`, `live`) use the camera calibration that the set-up check has checked in this run. The ready-trained detectors (`det_own`, `det_bright`, `det_both`, `pillars`) use the one shipped with the dataset, because "unchanged" means just that. The difference is expected to be 2 to 6 pixels.
- **Version 11 is made from each recording alone,** as it was when it was scored. Our other offline rows (`k01_no_seeds`, `t4b`, `t4b_cam`, `t4b_wait`) are made from both recordings in one run, and there the two help each other: a waiting car takes its heading also from cars that drive at the same place in the other recording. In the rehearsal 462 of 831 boxes of one recording got other hints than in a run alone. No label is used. So for these rows "each recording alone" in the table is scored alone, but its boxes were not made alone.
- **The row `t4b_wait`** is description only, like the live row. The rule was built for short recordings and failed its own written gate (pull request 38): only two cars could really test it. So it is not in the candidate, and the row stands on T4b. The same frozen program makes the row, and no result of it changes a claim. The user can strike it.
- **A row that the protocol asks for is really made.** The program reads the blanks below and refuses to start if it cannot carry one out.

## How it is scored

- **Main scoring:** the common evaluator (`code/edge/evaluate/`). Cars and vans only. Cars labelled only in the north LiDAR's files count neither for nor against. Two label IDs of one real car are joined.
- **Second scoring:** the same, but no car is excused.
- **Measures that decide:** centre distance (mean over 0.5, 1, 2 and 4 m), strict 3D and BEV (average precision, overlap of at least half).
- **Also in the table, without a claim:** share of cars found within 2 m, with one confidence limit for all frames, set at one false alarm per frame; the same with every car counted equally; cars never found; each recording alone; every gain without any one car; the checked scorer of our earlier notes.
- **Intervals:** 95%, 10,000 draws, seed 11, resampling time blocks of 2, 5 and 10 s within each recording, the same draws for every version.

- **Shown better:** the interval is above zero at 2, 5 and 10 s, and the gain stays above zero without any one car. Both must be true in both scorings.
- **Failed:** the gain is zero or less in one of the scorings.
- **Not shown:** everything between.
- **Shown worse:** the interval is below zero at 2, 5 and 10 s, in one of the scorings.

## The claims and their order

| | Claim | Must be shown better in | Chance* |
|---|---|---|---:|
| **1, main question** | The candidate beats the unchanged detector with its one LiDAR | strict 3D and centre distance | 100% / 100% |
| 2 | It also beats that detector when it gets both LiDARs | strict 3D and centre distance | 100% / 100% |
| 3 | It draws better boxes than the ready-trained LiDAR detector alone | strict 3D | 100% / 100% |
| 4 | Finding cars with the LiDAR detector helped, against `v11_both` | centre distance | 67% / 79% |
| 5 | It also places cars better than the ready-trained LiDAR detector alone | centre distance | 40% / 71% |
| 6 | The candidate beats our December version with one LiDAR | BEV | 33% / 50% |
| **7, second question** | The second camera helps: `t4b_cam` beats `t4b` | centre distance. Strict 3D must not be shown worse | 20% / 29% |

\* Chance that the chain gets this far and the claim holds: two day windows / a day and a night window. **These are upper limits**, see the next section.

**The chain.** The claims are tested in this order. The first one that does not hold ends it: later claims are still printed, but only as description. With a fixed order no correction for many tests is needed.

**Why this order.** The main question stands first, whatever its chance is. Then come the claims about the candidate itself, the more important and the more likely ones first. The comparison with the ready-trained LiDAR detector is split: its strict 3D is almost safe, its centre distance by day is a coin toss. The order was fixed for T4b. Estimated again for version 11, importance and chance give the same order. If both stood in claim 3, one coin toss would block everything behind it. The second question is last, because it is not about the candidate. So its weak chance cannot block the others. The price: it is only tested if all others hold.

**How the two questions are kept apart**

- The candidate stays version 11, whatever the second question shows. The question stays on T4b, because the camera on top of version 11 would be a new combination that was never tried. A yes would only be a reason to use the camera in later work, on other recordings.
- **If the set-up check of the second camera fails, its question is not asked.** The run goes on without that row, and the other claims are tested as planned.
- A loss with the second camera is reported in the same table, in the same words.

Why strict 3D does not have to get better in claim 7: on development windows the camera changed it by about 0 to 1 point, and that was hardly ever shown. A question that can hardly get a yes is no test.

Everything else in the table is description.

## How large a gain can 540 frames show?

Estimated from development recordings only (`windows.sh`, `alone.sh`, `power.py`), in the common evaluator, as the test will score it:

- 11 windows of 27 s were cut out of frames 564-2159, 8 by day and 3 at night.
- **All boxes were made again from each window alone,** as if nothing else had been recorded. Only the steps that look at one frame at a time were cut out of the long run.
- Two windows together play the part of s01 and s02. There are 39 such pairs: 15 by day, without common frames, and 24 with one day and one night window.
- All claims were judged on each pair as in the test, but with 200 draws.

Margin: how far the lowest interval end lies below the gain (median). A gain must be larger than that to be shown.

| | Claim | Measure | Gain by day, median (range) | Gain, day and night | Shown, day / day and night | Margin, day / day and night |
|---|---|---|---:|---:|---:|---:|
| 1 | `v11` - `det_own` | **Strict 3D** | +17.9 (+12.5 to +24.2) | +22.8 (+14.1 to +31.8) | 100% / 100% | 7.6 / 8.6 |
| 1 | `v11` - `det_own` | BEV, no claim | +36.9 (+27.0 to +42.8) | +43.3 (+29.2 to +55.7) | 100% / 100% | 9.6 / 12.3 |
| 1 | `v11` - `det_own` | **Centre distance** | +41.2 (+32.6 to +48.8) | +46.2 (+32.5 to +65.1) | 100% / 100% | 8.8 / 9.9 |
| 2 | `v11` - `det_both` | **Strict 3D** | +18.5 (+13.6 to +24.4) | +23.6 (+15.1 to +32.9) | 100% / 100% | 7.3 / 7.9 |
| 2 | `v11` - `det_both` | BEV, no claim | +34.2 (+24.8 to +39.7) | +41.4 (+28.2 to +55.7) | 100% / 100% | 9.3 / 11.9 |
| 2 | `v11` - `det_both` | **Centre distance** | +33.6 (+23.3 to +38.9) | +38.8 (+24.8 to +54.2) | 100% / 100% | 8.3 / 9.0 |
| 3 | `v11` - `pillars` | **Strict 3D** | +16.6 (+14.3 to +20.2) | +18.9 (+13.4 to +27.9) | 100% / 100% | 6.2 / 7.3 |
| 3 | `v11` - `pillars` | BEV, no claim | +17.1 (+12.1 to +23.9) | +19.5 (+10.7 to +29.2) | 93% / 92% | 7.4 / 8.4 |
| 4 | `v11` - `v11_both` | Strict 3D, no claim | -0.3 (-1.4 to +0.9) | +2.3 (+0.5 to +4.1) | 0% / 21% | 1.8 / 2.7 |
| 4 | `v11` - `v11_both` | BEV, no claim | +2.3 (+1.2 to +6.5) | +9.3 (+5.2 to +19.2) | 40% / 79% | 2.3 / 4.5 |
| 4 | `v11` - `v11_both` | **Centre distance** | +2.9 (+0.5 to +5.7) | +9.8 (+1.9 to +18.5) | 67% / 79% | 2.5 / 4.1 |
| 5 | `v11` - `pillars` | **Centre distance** | +9.0 (+4.3 to +12.6) | +14.7 (+7.7 to +24.0) | 47% / 79% | 5.9 / 6.2 |
| 6 | `v11` - `k01_no_seeds` | Strict 3D, no claim | +1.7 (-6.2 to +7.6) | +3.4 (-2.9 to +11.4) | 20% / 38% | 3.3 / 4.5 |
| 6 | `v11` - `k01_no_seeds` | **BEV** | +7.3 (-0.8 to +11.1) | +11.7 (-0.4 to +22.2) | 53% / 67% | 4.9 / 6.2 |
| 6 | `v11` - `k01_no_seeds` | Centre distance, no claim | +4.2 (-0.7 to +7.9) | +11.1 (+3.5 to +23.3) | 40% / 67% | 2.8 / 4.2 |
| 7 | `t4b_cam` - `t4b` | Strict 3D, must not be worse | -0.0 (-0.4 to +1.1) | +1.0 (-1.1 to +2.2) | 0% / 12%, worse 7% / 0% | 0.2 / 1.3 |
| 7 | `t4b_cam` - `t4b` | BEV, no claim | +3.9 (+1.0 to +5.3) | +3.9 (+0.5 to +6.9) | 67% / 62% | 1.3 / 2.0 |
| 7 | `t4b_cam` - `t4b` | **Centre distance** | +4.1 (+1.2 to +5.5) | +4.0 (+1.1 to +7.1) | 53% / 67% | 1.0 / 1.8 |

| | Claim | Holds by itself, day / day and night | The chain gets this far and it holds |
|---|---|---:|---:|
| 1 | `v11` better than `det_own` | 100% / 100% | 100% / 100% |
| 2 | `v11` better than `det_both` | 100% / 100% | 100% / 100% |
| 3 | `v11` better than `pillars` | 100% / 100% | 100% / 100% |
| 4 | `v11` better than `v11_both` | 67% / 79% | 67% / 79% |
| 5 | `v11` better than `pillars` | 47% / 79% | 40% / 71% |
| 6 | `v11` better than `k01_no_seeds` | 53% / 67% | 33% / 50% |
| 7 | `t4b_cam` better than `t4b` | 53% / 67% | 20% / 29% |

**Short recordings cost our versions a lot.** This was studied with T4b. The same frames, scored twice:

| T4b, main scoring, mean of the windows | Strict 3D | BEV | Centre distance | Cars found |
|---|---:|---:|---:|---:|
| By day, boxes made with the long recordings | 29.5 | 54.8 | 58.8 | 78.5 |
| By day, boxes made from the 27 s alone | 22.3 | 42.2 | 52.0 | 61.8 |
| At night, long recordings | 34.8 | 57.7 | 55.7 | 68.8 |
| At night, 27 s alone | 36.6 | 57.9 | 55.9 | 68.8 |

- **The cars are still found, but their scores fall.** With both kinds of boxes, T4b has a box near 87% of the views of standing cars and 78% of the others by day. But the median score of cars that hardly move falls from 0.56 to 0.32. Then false alarms rank above them.
- **Why:** our program gives a car one score, the average over its whole visit. In a long recording a car that waits far away at the red light gains from its drive past the mast. In 27 s only the waiting is seen.
- **Test:** the boxes of the short windows with the scores of the long recordings reach 58.4 in centre distance and 78.5 in cars found, so the scores explain that loss. Strict 3D reaches 26.0 and BEV 45.4, so there the boxes are worse too. The heading of a waiting car also comes from its whole visit. Sizes do not: they come from DAIR.
- **Version 11** from the 27 s alone reaches 20.9 / 43.3 / 52.7 by day and 37.3 / 59.0 / 58.6 at night (strict 3D, BEV, centre distance). Its driving directions repair much of the headings, not the scores.
- The detectors look at one frame at a time and lose nothing. So short recordings are harder for us than for them.

**The real chances are lower.** Version 11 was chosen on these recordings, so the windows are easier for it than the locked frames. The windows also overlap and share their cars. And dusk was never seen in development.

**The intervals are too narrow where few cars decide.** I tested this on the 15 pairs of day windows. A 95% interval should hold the mean gain of all pairs in about 95% of the cases:

| | Claim | Measure | Mean gain of the day pairs, main / second | Intervals that hold it, main, 2 / 5 / 10 s | Second |
|---|---|---|---:|---:|---:|
| 1 | `v11` - `det_own` | Strict 3D | +18.4 / +17.4 | 87% / 100% / 100% | 93% / 100% / 100% |
| 1 | `v11` - `det_own` | Centre distance | +40.4 / +34.6 | 80% / 93% / 93% | 87% / 100% / 100% |
| 2 | `v11` - `det_both` | Strict 3D | +18.8 / +17.8 | 93% / 100% / 100% | 100% / 100% / 100% |
| 2 | `v11` - `det_both` | Centre distance | +32.0 / +27.2 | 87% / 87% / 93% | 93% / 93% / 93% |
| 3 | `v11` - `pillars` | Strict 3D | +17.2 / +16.3 | 100% / 100% / 100% | 100% / 100% / 100% |
| 4 | `v11` - `v11_both` | Centre distance | +3.0 / +2.9 | 87% / 87% / 80% | 80% / 93% / 87% |
| 5 | `v11` - `pillars` | Centre distance | +9.6 / +6.2 | 100% / 100% / 100% | 100% / 100% / 100% |
| 6 | `v11` - `k01_no_seeds` | BEV | +6.4 / +5.6 | 87% / 93% / 87% | 80% / 87% / 87% |
| 7 | `t4b_cam` - `t4b` | Centre distance | +3.8 / +2.5 | 73% / 73% / 73% | 33% / 53% / 53% |
| 7 | `t4b_cam` - `t4b` | Strict 3D | +0.2 / +0.1 | 87% / 87% / 87% | 87% / 87% / 87% |

This check is a kind one, because every pair is part of the mean it is compared with. With half a minute per recording there are only about three blocks of 10 s, and a single car can carry the gain. That is why a gain must also survive without any one car. And it is why "shown" means here: shown for the traffic of these two recordings.

**A second estimate is no more hopeful for claim 7.** Another agent scaled the intervals of all 1,620 development frames to 540 frames. To be shown in half of the cases, the camera's gain in centre distance would have to be 3.3 points (main scoring) and 4.7 (second scoring). On the development frames it is 4.35 and 2.35. So claim 7 will probably not be shown, and a "not shown" will say little about the camera.

- **Claims 1 to 3 should be safe**, if the system works at dusk as it does by day.
- **Strict 3D against our December version is not a claim.** It was shown in 20% and 38% of the pairs.

## Set-up that the recordings need

All of it works without labels. Nobody looks at a picture, a box or a score. `setup_check.py` prints numbers and pass or fail.

| Step | Made from | For s01 and s02 |
|---|---|---|
| Calibration of the camera | Road paint in s03, seen by camera and LiDAR | Checked, and adapted if the camera was turned |
| Calibration of the second camera, for claim 7 only | The same | The same |
| Road map | South LiDAR in s03. For version 11 and `pillars` repaired around the mast, where it was 0.34 m too high (pull request 42) | Checked |
| Driving directions, for version 11 | Cars that drive in s03 and s04, in May. The end of s02 is left out, because it shows cars of the locked part | Ready beforehand, nothing to adapt |
| Alignment of the two LiDARs | Still surfaces in s03 | Checked |
| North LiDAR's points for each sweep | The sweep nearest in time | Made in the run, checked |
| Still background | The recording itself | Made in the run. As in development, a car that waits through more than half of a recording becomes background |

**The checks and their limits.** The limits come from the plan, the December protocol and the development recordings.

| Check | Passes if |
|---|---|
| Each camera: the recording's mean picture against that of s03 | at least 100 patches fit one homography, with at most 1 px left (median)* |
| Second camera: time between picture and sweep | 95% within 75 ms. A shift by one picture would be 100 ms. In development it was 33 |
| Has the south LiDAR moved since s03? Still points against still points | road and walls 20-40 m away agree within 10 cm (median) |
| Do the two LiDARs still fit together? | road and walls 20-40 m away agree within 10 cm (median) |
| Is the road where the map expects it? Its height above the map, minus the same in s03, on the same spots | at most 10 cm (median, 20-40 m away) |
| Time between the two LiDARs | no gap above 100 ms |

\* December's limit was 0.5 px. That was measured in whole pixels, which hides or adds up to 1 px by chance. Measured properly, the night recording, whose calibration we know to be good, has 0.65 to 0.83 px left. So the limit is now 1 px. It was changed before any picture of s01 or s02 was seen.

**Camera rule.** If the homography moves no point of the picture by more than 2 px, s03's calibration is used. Otherwise it is turned by the homography. Nothing else may be changed.

**What the checks gave on the development recordings.** All passed. s03 is the reference itself.

| | End of s02, day (24 frames) | Night, s04 (563 frames) | Limit |
|---|---:|---:|---:|
| First camera: patches / px left | 387 / 0.34 | 194 / 0.59 | 100 / 1 |
| First camera: largest move, calibration turned? | 6.0 px, yes | 74 px, yes | 2 px |
| Second camera: patches / px left | 361 / 0.29 | 184 / 0.46 | 100 / 1 |
| Second camera: largest move, calibration turned? | 2.2 px, yes | 69 px, yes | 2 px |
| South LiDAR against s03: road / walls | 1.2 / 1.6 cm | 5.4 / 1.0 cm | 10 cm |
| The two LiDARs: road / walls | 2.5 / 3.6 cm | 3.2 / 1.9 cm | 10 cm |
| Road height against s03 | -0.1 cm | 6.5 cm | 10 cm |

- The night values of both cameras agree with our earlier calibrations to 0.7 px or better.
- **The end of s02 shows that the first camera had moved a little** (2 to 4 px at most places). The earlier study had taken it as equal. So s01 and s02 will probably use a turned calibration. The 24 development frames of s02 used the calibration of s03.
- The road check was changed once. At first it compared with the map directly and failed at night with 11.6 cm. A wet road answers from few places, and the map is not equally good everywhere. Compared on the same spots it is 6.5 cm.

**If a check fails, the run stops before any box is made.** Only the second camera's check does not stop it, whatever is wrong there, also a missing picture: then claim 7 is not asked. The user then decides: repair the set-up by a rule that is written down first, test the other recording alone, or do not test. No label is opened for this.

## The run

One command on the Jetson: `bash one_time.sh`. It does this, in this order:

1. **It refuses to start** if this file has blanks or asks for something the program cannot do, if its SHA-256 is not the approved one, or if any code, weight or set-up file differs from `FROZEN.sha256`.
2. It converts the north LiDAR's points and runs the set-up check. It compares the detector's own code, its packages and the container with the frozen list (`around.txt`) and stops if one differs.
3. It makes the boxes of all versions, checks that each file has exactly these 540 frames, and writes down their SHA-256.
4. **It asks, without labels, whether each row looks like itself** (`limits.py`). If not, it stops, see below.
5. It waits until everything is on the disk, writes `SCORING_STARTED`, and waits for that too. **Only now are labels opened.** Until then the folders with labels are hidden from every program: an empty folder lies over each of them.
6. It scores everything and writes the table and the verdicts.

- **Before the marker,** a run that breaks down is repeated in a new folder. The old folder and the reason are kept.
- **After the marker,** no boxes are made again. Only scoring that did not finish may be repeated (`--score`), on the same hashed files.
- **A power cut** loses nothing that counts. Before the marker the run starts again. After it, `--score` goes on with the same boxes. A marker that is empty after a cut means that no label was opened.
- **No tuning afterwards.** No version, limit, measure or claim changes. A later improvement needs other recordings.
- Everything is reported, whatever comes out: the full table, both scorings, the intervals, the set-up numbers, all hashes, and every run that broke down.

### If a row does not look like itself

A row without boxes, or the boxes of another row, would pass all other checks and could win a claim for us. So the number of cars per frame must lie, in each recording, between a third of the smallest and three times the largest of 11 development windows. The share of frames without a car may be 30 points higher than there. Dusk lies between day and night, and even the unchanged detector, which finds ten times more by day than at night, has room.

**If a row falls outside, the run stops before the marker and no label is opened.** The user decides with the numbers:

- **The boxes are right after all:** who agreed, when and why is written into the run's folder (`LIMITS_OK`), and the run goes on with the same hashed boxes (`--go-on`).
- **Something is broken:** it is repaired, frozen and approved again, and a new run starts.

### If a label cannot be used

An object without a kind, without a box, with a missing number or with a side of length 0 is skipped. It is counted and listed at the top of the table, with its frame, so that nobody can overlook it. In the 1,596 files of s03 and s04 there is none, on either LiDAR's side.

### If the scoring crashes

The label readers and scorers of this test have never read the labels of these frames. One surprise in them could stop a program after the marker. **Then a repair is allowed, and only then, if all of this holds:**

1. The repair does nothing but let the program run through. No rule, limit, measure, claim or frame changes with it.
2. The boxes stay the same hashed files.
3. **Nothing of the table has been printed or written yet.** Once there is a table, nothing may be repaired.
4. **A second agent and the user agree to it,** before the repaired program runs. What was changed and who agreed is written into the run's folder (`REPAIR.md`).
5. Only the label readers and the scorers may be changed. The program checks this (`--score --repaired`), and it keeps the difference to the frozen list.
6. The crash, the change and the agreement are published with the result.

The checked scorer of our earlier notes only describes. If it stops, the table says "not available" there and stays as it is.

## The rehearsal

The whole run was rehearsed once, in the night of 31 December, with the development frames 1327-1866 in place of the locked ones: 27 s by day and 27 s at night.

- **One command, 34 minutes,** from raw points to the table. No step failed. Both set-up checks passed.
- Labels were opened only after all boxes had been made and hashed (25 minutes).
- **Its scores are not a result,** because our versions were chosen on these frames. The candidate was still T4b then. They are in `CANDIDATE.md` (pull request 34).
- **It changed this protocol in one place.** It showed that short recordings cost our versions points. So the chances above were estimated again, with boxes from short windows. Then claim 3 was split. In the first order the chain had stopped there, at the centre distance. In the order above it gets to claim 5.
- **Version 11 came into the program after that.** In a rehearsal on frames 1327-1866 its day boxes must equal the stored ones of the window from 1327, bit for bit. Its night boxes cannot equal those of the window from 1597: the set-up check measures the night camera on these 270 frames, and the stored window used all 563 (up to 3 pixels apart). With the stored calibration put in by hand they must be equal too.
- **The next two rehearsals run as the real test** (`--disguised`): recordings s03 and s04 under the names and frame numbers of s01 and s02, with this protocol's blanks filled in and every guard of the real test. The first rehearsal could not try those. The scores of `det_bright`, `t4b_wait` and `live` stay closed in them: these rows are made and checked, but their values are neither printed nor written. One comes after the repairs of 1 January, one after the freeze, with exactly the files in `FROZEN.sha256`. Only then is that value written below.

## Limits

- **Small:** 54 seconds of one evening and about 30 cars. With 10 s blocks there are only about three blocks per recording, so these intervals are rough.
- **No night, no rain, no full daylight.** Our strong night result cannot be confirmed here.
- **Not fully untouched.** In September and December the unchanged detector was scored on all 2,160 frames, a check of headings read the first 600, and typical label sizes were computed with them. None of our own versions was ever run or scored on these frames. On 31 December a comparison also loaded the unchanged detector's stored boxes for them, and a command listed the file names of s01. Neither printed a box, a score or a file name.
- Frames 540-563, used in development, are the end of s02. They share cars with the test.
- The calibration and the maps come from recordings made later (4 May). They show what a prepared installation can do.
- The labels of 0-539 were converted to another file format in September, together with all others. The run uses those files only after the marker.

## What the user decides

    FROZEN        = ________   (SHA-256 of FROZEN.sha256, filled in after the freeze on 17 January)
    LIVE_ROW      = ________   (yes or no: is the live version in the table? Without a claim)
    WAIT_ROW      = ________   (yes or no: is the row t4b_wait in the table? Without a claim)
    BRIGHT_ROW    = ________   (yes or no: is the row det_bright in the table? Without a claim)
    CLAIMS        = ________   (as above. Anything else is refused: a changed claim needs a changed program and a new freeze)
    DATE_OF_YES   = ________

Two questions with a recommendation:

1. **Run it before or after RESOLVE?** Recommended: on the same day, with the same frozen version, and report both whatever they show. Then neither result can change the other.
2. **Keep the three older rows of December** (`v5`, `cand1`, `baseline_cal`)? Recommended: no. They answer questions that the paper no longer asks, and each row is one more comparison.

The program reads these lines. It takes only `yes` or `no`, and `as above` for the claims.

To approve: fill the blanks, then `sha256sum PROTOCOL.md > APPROVED` beside the script. Any later edit needs a new approval.

## What changed since December

| | December | Now |
|---|---|---|
| Our version | One LiDAR, camera finds the cars | Version 11: both LiDARs, LiDAR detector finds cars too, road map repaired, driving directions for waiting cars |
| Compared with | Unchanged detector, v5, an earlier candidate | Unchanged detector with one and with both LiDARs, PointPillars alone, our two earlier steps |
| Scoring | Trucks and buses counted as cars; cars known only to the north LiDAR counted as false alarms | Cars only, both scorings, split IDs joined, common evaluator |
| Main measure | Centre distance | Named for each claim |
| Strict 3D | Left open | Must be shown for claims 1 to 3 |
| Claims | Three or four, no order between the last ones | One main question, a second question, a fixed order |
| Second camera | Not used | Its own question, at the end |
| Set-up check | Camera only | Both cameras, both LiDARs, road and time |
| Hashes | 20 values in the protocol | One list, one value |

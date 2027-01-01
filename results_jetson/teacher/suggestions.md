# What to test next, and what not to test

31 December 2026. Research task: read current papers, find where they fit our losses, and check on the laptop whether an idea can pay off at all.

**The most useful finding: let the LiDAR detector vote on the order of our boxes, without moving any box.** Bird's-eye AP goes from 60.6 to 68.5 and centre distance from 49.8 to 53.8, both above zero in every test. Together with the second LiDAR this is our most solid candidate.

**Four runs can be saved:** road height, a fit for two LiDARs, the time offset between them, and car size from points. All four were measured and bring nothing.

**Part of our loss is in the labels.** By day more than a third of the car labels that can be checked float above the road or sink into it by over 20 cm, and many real cars have no label at all.

> **Every number here is a diagnosis.** It was measured with labels of the development recordings (frames 540-2159). No setting was chosen with them, but the ideas were kept or dropped because of them, and each suggestion must say so. Frames 0-539 stayed closed. Nothing was trained.

Words used below: *strict 3D*, *BEV* and *centre distance* are the AP scores of the fixed scoring (cars only, 0 to 100). *t1_both* is the final version with both LiDARs. *k01* is the December version. Intervals are 95%, with time blocks of 2, 5 and 10 s.

## Suggestions, best first

| | Suggestion | Start | Most it can bring | Costs |
|---|---|---|---|---|
| **1** | LiDAR detector votes on the order | **now** (approved) | BEV +7.9, centre distance +4.0: measured | 1 version |
| **2** | Do not cut the LiDAR points to the picture before the detector | **now** (in the next combined version) | Night cars found by the detector 59% to 69%: measured on 70 sweeps | none of its own |
| **3** | Keep a found car until the beams say it has left | after the second camera and the detector proposals are scored | Night cars found +10 points: measured upper limit. My guess: about half | 1 version |
| **4** | List the unlabelled cars from the pictures | any time, by a person | Fair scores, no gain claimed | 1 to 1.5 hours of a person |

### 1. Let the LiDAR detector vote on the order

**Why.** By day our own score hardly tells good boxes from bad ones: 0.58, where 0.5 is chance and 1 is perfect. The detector's score on the same boxes reaches 0.72. Without the unlabelled cars it is 0.47 against 0.65. The first test of this detector (T4) mixed two things: its positions hurt, its confidence helps.

**Source.** Chen et al., *Multimodal Object Detection via Probabilistic Ensembling*, ECCV 2022, [arXiv 2104.02904](https://arxiv.org/abs/2104.02904), section 3 and Eq. 4. Two detectors with independent inputs that agree should raise the score. Averaging has to lower it. A missing detection should leave it alone. **Correction:** the rule we use, 1-(1-a)(1-b), is not that equation. Eq. 4 is p1·p2 / prior, normalised. Ours is the plain "noisy-or". It stays, because T4 fixed it before any score.

**What failed before and must not come back.** Averaging the detector's position into ours (T4: strict 3D -8.6). A ranking formula fitted on source data alone (December: strict 3D -6.8).

**Steps.** Base: t1_both.
1. Take the detector's cars from both LiDARs, as in T4: score turned into the share of right boxes on DAIR, boxes over 5.00 m left out, our tracker with its defaults.
2. Match them one to one with our cars within 2 m, strongest detector car first.
3. A matched box gets the score 1-(1-a)(1-b). Place, size, heading and height stay as they are.
4. Without a match nothing changes. Detector cars without a partner are not added.

**Constants.** All from T4, fixed before its score: the 2 m, the 5.00 m and the DAIR score table. None is new. **File:** `lidar_det/combine.py`, one switch that skips the lines that move a box and adds none.

**Measured** (this one rule, no other was tried):

| | t1_both | With the vote | Change | 2 s | 5 s | 10 s |
|---|---:|---:|---:|---|---|---|
| BEV | 60.57 | 68.45 | **+7.9** | +5.4 to +11.7 | +4.6 to +12.5 | +4.0 to +13.0 |
| Centre distance | 49.78 | 53.76 | **+4.0** | +2.1 to +5.8 | +1.9 to +6.6 | +1.6 to +6.8 |
| Strict 3D | 35.55 | 35.20 | -0.4 | -3.9 to +4.2 | -5.5 to +6.3 | -7.0 to +8.4 |
| Strict 3D, labels on the road* | 44.35 | 54.58 | +10.2 | +5.6 to +13.3 | +4.5 to +14.6 | +3.6 to +15.4 |

\* A second, descriptive table. See "Labels that do not stand on the road".

- Views found with every car counted equally: 50.6% to 54.6% (+1.3 to +7.4). 13 cars gain, none loses. This is what the plan's technique T7 was meant to reach.
- Without any one car the BEV gain stays between +7.0 and +11.3.
- Without the rule that excuses cars labelled only for the north LiDAR: BEV +10.8 and centre distance +6.9, above zero at all three block lengths.
- Without the unlabelled cars: BEV +5.0 and centre distance +2.2, above zero at all three.
- **Second LiDAR and vote together, against k01:** BEV +19.1, centre distance +5.1, above zero at all three. Strict 3D +7.8 (+2.5 to +11.3, +0.9 to +13.0, -0.8 to +14.5): not proven, because 10 s just touches zero.

**Check without target labels.** Boxes equal to t1_both in everything but the score. On DAIR validation frames the voted score must separate right from wrong boxes at least 0.03 better than ours, and votes taken from another frame must not help. The detector was trained on DAIR, so this can only rule the idea out.

**Pass mark for the one run.** BEV and centre distance above zero at 2, 5 and 10 s and without any one car, with and without the north-only rule. Strict 3D not shown worse. Views per car not lower. The report must say that the score was already known from this diagnosis.

**What could go wrong.** The detector is blind to 72% of the unlabelled real cars, so part of the gain is only that these rank lower. The vote finds no new car.

### 2. Do not cut the LiDAR points to the picture before the detector

**Why.** `detect.py` keeps only points that fall into the camera's picture. A car that waits half outside it loses its points. Of the 671 night sightings that t1_both misses, 456 are cars with less than 70% of their box in the picture. T3 had the same fault.

**Source.** The published model was trained on cut clouds. Its network (PointPillars, Lang et al., CVPR 2019) is convolutional, so points further to the side only add places where it can look. That is our reasoning, not a claim of that paper.

**Steps.** (1) Give the network every point in its own range. (2) Drop a box only if its outline does not touch the picture, with the shipped calibration. That is the converter's own rule for which labels count, so there is no new constant. **File:** `lidar_det/detect.py --uncut` (in this pull request; without the switch nothing changes).

| Raw boxes over 0.35, 52 day and 70 night sweeps | Found, day | Found, night | Boxes with no label near, day / night |
|---|---:|---:|---:|
| Cut, as now | 118 of 230 (51%) | 73 of 123 (59%) | 0.54 / 1.13 a sweep |
| **Not cut** | 126 of 230 (55%) | **85 of 123 (69%)** | 0.56 / 1.23 a sweep |

Of 233 boxes well inside the picture, 232 stay within 10 cm. The code also assumed DAIR's picture height (1080 rows instead of 1200). Correcting only that changes nothing.

**Check without target labels.** Uncut DAIR clouds must keep the car result within 2 points of 54.51. **Passed:** 53.72 (3D AP, moderate, 11-point, 2,016 validation frames). On TUMTraf with both LiDARs the detector then takes 111 ms per sweep (median) instead of 96 on the Jetson, first look, not the timing for the paper. **No score of its own:** it changes the input of the next combined version. **What could go wrong:** about four times as many points per sweep cost time and memory.

### 3. Keep a found car until the beams say it has left

**Update, same day: the check failed at night, so this is not used.** See [hold-cars.md](hold-cars.md).

**Why.** After our boxes and the detector, 277 of 1,009 night views are still missing. 180 of them belong to cars that were found earlier or later and then lost. T3 lost such cars because it groups the returns of single sweeps, and a car with 5 to 9 returns often forms no group.

**Sources.**
- Chang, Xiao and Coifman, *Using spatiotemporal stacks for precise vehicle tracking from roadside 3D LiDAR data*, Transportation Research Part C 154 (2023), [104280](https://doi.org/10.1016/j.trc.2023.104280). Sections 2.3 and 3.1: collect the returns of many sweeps first and separate cars afterwards, because far cars have too few returns in one sweep. Section 3.1.3: join pieces of a track within one lane. Section 3.2.3: a car below 1.2 m/s gets one fixed place, and gaps of up to 2 s are filled.
- Hu et al., *What You See is What You Get*, CVPR 2020, [arXiv 1912.04986](https://arxiv.org/abs/1912.04986), section 3.2: a beam also proves that the space in front of its return is empty.

**What is new here: the beams tell whether a car still stands there.** Share of beams that pass through the inner part of a car-sized box:

| | Car there, median | Empty, median | Separation (1 is perfect) |
|---|---:|---:|---:|
| Night, one sweep | 0% | 100% | 0.98 |
| Night, only cars with 1 to 9 returns in that box | | | 0.997 |
| Day, one sweep | 2% | 100% | 0.99 |

At empty places with at least one returning beam, the test wrongly says "car" in 0.8% of the night looks and 3.8% of the day looks. At night half of the empty places return nothing. **It cannot find cars on its own:** against T3's own false groups at night it separates only 0.76 (0.88 with 11 sweeps, for things that stand still). So use it to follow known cars, not to propose new ones.

**Steps.** Input: the tracks of the combined version, range images from `exp/t3/beams.py`, T3's paths of unlabelled traffic.
1. A car counts as found once its track has 5 detections (the tracker's `min_hits`).
2. Where it is not found, predict its place. Slower than 2 m/s (the tracker's limit for moving): its last smoothed place. Faster: constant speed along the nearest traffic path.
3. Count beams with `code/edge/beam_test.py`, both LiDARs together. Still there: at least one hit, and fewer passes than hits. Left: more passes than hits, and the track ends. No returning beam: unknown.
4. Unknown is bridged for at most 1 s (the tracker's `max_gap`).
5. Do this forwards and backwards in time. The live version only goes forwards.
6. The added box has the track's size and heading and the predicted place. Its score is the track's score times 0.7 (the existing `gap_weight`). No box is added within 2 m of another car.

**Constants.** The inner box (80% of length and width, 0.3 to 1.2 m above the road) and the limits before and behind it (0.6 and 0.3 m) are my first choice and were not varied. All others exist in our code.

**Check without target labels,** with T3's inserted DAIR cars. Delete the detections of 1 to 3 s at random: at least 80% of the deleted sweeps with a hit must come back within 1 m. The same tracks moved sideways by one lane (3.5 m) must be kept in at most 5% of the sweeps.

**Pass mark for the one run,** against the combined version: night cars found +5 points with at least two cars gaining, views per car not lower, strict 3D and BEV not more than 0.5 lower.

**The most it can bring:** 103 of 1,009 night views (+10 points) and 316 of 4,451 by day (+7). This is an upper limit, because I looked at the labelled place and not at a predicted one. Only 40% of the missing night views count in strict 3D at all.

**What could go wrong.** The next car stops at the same place at once. A black wet car sends nothing back. A wrong track lives longer.

### 4. List the unlabelled cars from the pictures

**Why.** 690 day boxes of t1_both have no label of any LiDAR within 3 m. 687 of them sit on real cars, mostly dark ones that return few laser points (33 groups, one picture looked at for each; the lead checked the same pictures). They count as false alarms for every version. But this list comes from our own boxes, so it would only forgive versions that find these cars. It must not go into a score.

**A fair way.**
1. Take one picture per second from the first camera: 104 by day, 57 at night, 3 of s02. Draw only the labels of both LiDARs, nothing from any version.
2. A person who does not know the scores clicks the lower middle of every car without a label. The second camera's picture helps at the left edge.
3. The click and the corrected calibration give a place on the road. Clicks on the same car are joined, and the sweeps between them are filled in.
4. After normal matching, a leftover box within 3 m of a listed car counts neither for nor against, for every version alike. Every score is given with and without the list.
5. A second person repeats a fifth of the pictures. If the two disagree on more than one car in ten, the list is not used.

**How much work.** I tried steps 1 and 2 on eight pictures. In the six day pictures I counted about 14 cars without a label, over two per picture. I expect 250 to 300 clicks, so 1 to 1.5 hours for the first person, a quarter of an hour for the second and about an hour of an agent for the tool. These times are estimates.

**Not fair:** a list from any of our versions, or from the same image detector that proposes our boxes.

## The four questions

### Night: why cars are missed

- **There are only 10 labelled night cars.** Every night number rests on them. Three of them wait at one spot, about 48 m ahead and 11 m to the left, and make up 408 of the 671 missed sightings.
- **They are cut off by the picture's left edge, not hidden by darkness.** A better detector on the same camera cannot find them.
- **What the second camera adds beyond the LiDAR:** it sees exactly this queue from the front, with headlights on, in the rain. It can tell cars that stand behind each other apart and gives their width. The LiDAR only gets a few returns there. For one of them (62154, never found by anything) the returns end 0.3 m above the bottom of its label, so no LiDAR method can box it.
- **For the second camera's test:** its shipped calibration is visibly off at night. By day the most-missed car (326b6) is a van. An image detector may call it a truck, so accepting only "car" could lose it.

### Order of the boxes

Twelve other label-free signals were compared on the single-sweep boxes by day: how well do they separate good footprints from bad ones? None beats our hand-made formula clearly (0.67 per box, 0.81 with every car equal). Track length comes closest (0.70 and 0.74). The uncertainty of our own fit, computed as in Wang et al., [arXiv 2003.03644](https://arxiv.org/abs/2003.03644), section III-B, reaches 0.69 and 0.81, too little to spend a run on. Agreement between a fit from the south LiDAR and one from the north is no better than chance (0.49 and 0.58). An independent detector was the only new information.

### Height of the box bottom

**Two thirds of this loss is in the labels.** Both rows use the same method as the error budget:

| t1_both, strict 3D | As it is | With the label's bottom | Loss | Loss without the car that changes it most |
|---|---:|---:|---:|---:|
| Shipped labels | 35.55 | 49.30 | **+13.7** | +7.2 (cec24) |
| Labels put on the measured road | 44.35 | 49.30 | **+4.9** | +3.7 (111c7) |

- By day our bottoms are 1.7 cm from the measured road (median), and 5% are off by more than 20 cm.
- Giving our boxes the exact road height around each car does not help against the shipped labels: 50.5% strict matches before, 49.5% after. **No run should be spent on road or bottom height.**
- The road map's stand-in cells (`Near.find` measures distance by the larger coordinate) change the height by more than 10 cm in 1.9% of the day boxes. Worth correcting, but not a gain.

### A fit for two LiDARs

**There is no second side to fit.** From our camera's side the two LiDARs face opposite ends of a scored car in 1% of the day views, and never opposite flanks. Three changes were tried on the stored fits of t1_both:

| Change | Result |
|---|---|
| Judge each LiDAR's points from its own place | Strict matches +2.0 points per view, -2.3 per car. Footprint unchanged |
| Move the north points by the car's own speed and the exact moment each LiDAR looked at it | No change by day: 3 of 598 driving fits shift by more than 0.2 m. None at night |
| Measure length and width from both clouds over the track | Worse than the fixed source size: length off by 0.52 m instead of 0.20 m |

Others simply merge the clouds: InfraDet3D at our own intersection ([arXiv 2305.00314](https://arxiv.org/abs/2305.00314), section VII-B) registers them and reports +1.32 mAP, and Dao et al. ([arXiv 2404.06256](https://arxiv.org/abs/2404.06256)) assume synchronised clouds. The second LiDAR's gain comes from more good boxes: 74% of the scored views have a good footprint, against 64% before.

## Labels that do not stand on the road

`code/edge/road_labels.py` fits a plane to the road returns of both LiDARs around every label and writes how far the label floats. It reads labels and raw returns only, never our boxes or our road map. `code/edge/compare_road.py` scores against labels moved down by that amount.

**Use it only as a second, descriptive table, for all versions alike.** It never decides a pass and is never the headline: our boxes stand on a road measured by the same LiDARs, so this table is friendlier to them than to a detector that guesses the height.

| Strict 3D | Shipped labels | Labels on the road |
|---|---:|---:|
| Original detector | 1.89 | 1.78 |
| October teacher (v5) | 2.43 | 8.38 |
| k01, December | 27.45 | 36.11 |
| t1_both | 35.55 | 44.35 |
| T4, positions averaged | 18.87 | 35.03 |
| t1_both with the vote (diagnosis) | 35.20 | 54.58 |

- A plane is found for 85% of the day car labels and 32% at night, because a wet road returns little. Labels without a plane stay as shipped.
- Of the day car labels with a plane, 36% are off by more than 0.2 m and 17% by more than 0.4 m. At night it is 3% and 0%.
- For cars that wait through hundreds of sweeps the float is steady to 1-9 cm. One floats by 0.58 m in 448 sweeps.
- The second LiDAR's gain is +8.2 in this table: above zero at 2 and 5 s, not at 10 s (-0.8).
- **The rule changed once.** The first version started from our own road map and used single sweeps. It gave 42.5 for t1_both and 51.3 with the vote. I changed it because a check of our method must not start from our own map. A version without the map but still with single sweeps covered only 67% of the day car labels and 23% at night, so the road points are now collected over the recording. That middle version was never scored, and the constants were not varied afterwards.

## How to spend the remaining versions

12 versions may be scored before 17 January. This is a proposal; the lead decides.

| Versions | Use |
|---|---|
| 1 to 3, used | Both LiDARs (two), T4 |
| 4 | The vote |
| 5 and 6 | Detector proposals placed by our fit (T4b), second camera (T2) |
| 7 | Combined version: only parts that passed on their own, with uncut points |
| 8 | Keep a found car (suggestion 3) |
| 9 | Cars cut off by the picture's edge (T6), if cars that are cut off still cost much |
| 10 to 12 | The combined version without one part each, for the table in the paper |

## Not checked

- Nothing here was run as an official score. The vote's numbers come from the laptop, with stored boxes.
- The vote with the uncut detector, and the vote together with the second camera.
- Suggestion 3 was measured at labelled places. A real prediction will miss some of them.
- All of this is one intersection and two recordings, 71 scored vehicles, 10 cars at night.
- One picture was looked at per group of unlabelled boxes, not every box.
- The ranking and tracking steps rebuilt on the laptop differ from the stored version in 3 of 1,620 frames. The box fits matched exactly in all 39 test frames.

# RESOLVE, the one test at a second intersection: protocol

Draft of 31 December 2026. It becomes final on 17 January 2027 with the freeze, once the blanks at the end are filled. The labels are opened after that, and only with the user's yes. Until then the user and Prof. Liu may change any decision here.

**The question.** Does our frozen method, with no label from the new place, beat a pretrained roadside detector at an intersection that none of our choices was made on?

## Read this first: what may go wrong

**1. The unchanged detector may be nearly as good as ours here.** At TUMTraf it finds few cars. At RESOLVE it finds many, once the brightness of the LiDAR points is brought to the level it was trained with. Counted on the one open recording, without labels: it has 78% of our cars, against 20% at TUMTraf ([SITE.md](SITE.md), section 4).

**2. Our method loses points in short recordings.** A car's score is the average over its visit. At TUMTraf, by day, recordings cut to 27 s cost T4b 7 points in centre distance (58.8 to 52.0) and 7 in strict 3D (29.5 to 22.3). RESOLVE's recordings last about 10 s. Made from 10 s alone, T4b's lead over the unchanged detector falls from 45 to 40 points in centre distance and from 27 to 21 in strict 3D (section 7).

**3. Only a large gain can be shown.** With 200 cars it takes about 9 points in both centre distance and strict 3D. The real gain may be smaller.

**So the honest answer may be: "not shown better at the second intersection".** That is a valid result. We would report it as it is.

**What does not change because of this:**

- The mark. Ours must beat the best run of the unchanged detector, brightness matched included. We do not make it easier.
- The method. Nothing in it is changed after this finding.
- Until the freeze, nobody counts our boxes against the unchanged detector's on any other RESOLVE recording, not even without labels. That would be a look at the answer.

## 1. What is tested

| | Main test | Second view |
|---|---|---|
| Camera | 4 | 2 |
| LiDARs | both with 128 beams | the same |
| Role | decides | always reported, decides nothing |

Camera 2 looks down another road, so it is a separate test of the same method.

**Recordings,** chosen by time of day, length and weather only:

- **Day, the main set:** every day recording of 10 s or more, except two. 48 recordings, 12 minutes, 26 days.
- **Dusk and night:** all 15, whatever their length, 1.8 minutes. Shown apart. **No claim about night.**
- **Left out:** `rosbag2_2025_10_17-09_29_02`, whose labels were opened for the entry check, and `rosbag2_2025_10_17-09_29_32`. It starts 18 s later at the same red light and shows the same cars.

## 2. The systems

All get the same converted frames: our calibration, our clock and the repaired second LiDAR. This can only help the detectors we compare with.

| Name | What it is |
|---|---|
| **Ours** | The version frozen on 17 January |
| **The detector as it comes** | V2XFusion, INT8, as trained on DAIR. The camera's own LiDAR, brightness as shipped. This is what "deployed unchanged" means, so it is always reported |
| **Unchanged weights, brightness matched** | The same weights, but the brightness is brought to DAIR's level. Two runs: own LiDAR, both LiDARs |
| **Both LiDARs, brightness as shipped** | The fourth run, for completeness |
| **LiDAR detector alone** | The published PointPillars, trained on DAIR, made as `t4_alone_both` on TUMTraf |
| **LiDAR detector alone, brightness as shipped** | The same without our brightness factor. A baseline without a claim |

"The unchanged detector" below means all four runs. **Ours must beat the best of the four, in each measure.**

**Brightness is a result of its own:** the detector with and without the match, at both intersections, by the same rule ([SITE.md](SITE.md), section 2).

## 3. What "frozen" means

The same code and the same constants as on TUMTraf: sizes, limits, weights, the confidence formula. All of it is fixed by the commit and the file hashes at the end.

Only the **automatic set-up** differs. It is learned from unlabelled recordings of the place by the scripts of [SETUP.md](SETUP.md): camera calibration, clock, LiDAR repair, road height, empty road, one factor for brightness and, since 1 January 2027, a map of driving directions. Except for the directions it uses all 202 recordings, also those of the test. That is allowed, because no label is read, and it must be said in the paper.

One difference in use: our offline version normally learns the empty road from the recording itself. In 10 s a waiting car looks like a part of the road, so here it takes the shared map of the place.

**Driving directions** (version 11). A car that waits and is not seen driving takes the direction in which others drove at its place. The map of these directions is learned **only from recordings outside the test** whose start is at least 5 minutes away from the start of every test recording. These are 127. So no box of ours on a test recording is needed for the set-up, and no car of the test can confirm itself. One map for each camera, made by `final/places.py` with the constants of TUMTraf. Where nobody drove within 3 m, or the drivers' direction is 30 degrees or more away from the car's own, the rule does nothing.

**The repair rule for the road map is not used here.** Version 11 repairs its road map at TUMTraf, where the map was wrong around the mast. RESOLVE's map has no such fault. The rule was tried on 1 January 2027 with the check of TUMTraf and failed it ([SITE.md](SITE.md), section 4). So the map stays as `prepare.py` makes it.

**Ten scans a second.** Nine of the 202 recordings have 20 scans a second, eight of them in the test, two of those by day. There every second scan is used, chosen by the clock (a scan less than 0.075 s after the last one is left out), for all systems and for the labels alike. Then every recording counts by its seconds, and our constants, made for 10 scans a second, hold. In all other recordings the smallest gap is 0.0997 s, so none of them loses a scan. Decided on 1 January 2027, 09:10.

| Recording | Light | Seconds | Scans before and after | In the test |
|---|---|---:|---:|---|
| 2025_11_21-14_52_35 | day | 10.8 | 218, 109 | yes |
| 2025_11_21-14_57_18 | day | 6.1 | 123, 62 | **no,** shorter than 10 s |
| 2025_11_22-17_37_06 | dusk | 6.2 | 125, 63 | yes |
| 2025_11_22-17_37_48 | dusk | 5.7 | 114, 57 | yes |
| 2025_11_22-18_02_56 | night | 3.9 | 79, 40 | yes |
| 2025_11_22-18_16_13 | night | 4.0 | 82, 41 | yes |
| 2025_11_22-18_35_59 | night | 11.3 | 227, 114 | yes |
| 2025_11_22-18_37_14 | night | 7.9 | 158, 79 | yes |
| 2025_11_23-12_08_05 | day | 28.9 | 578, 289 | yes |

One risk cannot be ruled out before the labels are open: if only the other half of these scans has labels, the recording has none for us and is left out. The result shows it ("with labels: 0").

**Brightness.** At RESOLVE the factor is a step of the set-up, for our method and for the detectors we compare with alike. At TUMTraf our method used the brightness as shipped, also for its LiDAR detector. The frozen method is not changed there. The rule was corrected once, after the dry run and before any label of the test was opened: from 0.053 to 0.060, because the first version mixed two kinds of median.

## 4. What counts

**The measure** is the common evaluator of pull request #24, through `code/edge/resolve/score.py`.

- **Main measures:** centre distance (mean over 0.5, 1, 2 and 4 m) and strict 3D (overlap of at least half).
- **Also shown:** BEV, both overlaps at a quarter, and the share of cars found with one false alarm per frame, per sighting and with every vehicle counted equally.
- No confidence is cut away.

| Rule | Main score | Also given |
|---|---|---|
| **Cars** | Labels "car" and "van" | Cars and pickups together |
| **Trucks** | A box on a vehicle labelled truck, bus, trailer or construction vehicle counts neither for nor against | The same, for trucks longer than a pickup |
| **Golf carts** | Neither for nor against, like trucks. How many there are is printed | |
| **Distance** | Up to 50 m from the middle of the junction, labels and boxes alike. A label beyond it counts neither for nor against | No limit |
| **Picture** | A label or box counts if it touches the camera's picture, by the shipped calibration | |
| **Frame** | Labels stay as they are. Our boxes are written back into the shipped frame of `ouster128` | The same in the frame of `ouster128b` |

**Every score is given for all eight combinations** of cars, limit and frame. One is the main score, the others show how much hangs on the rules. If the sign of a gain changes in any of them, that is said in the same sentence as the gain.

**What cannot be used** (decided on 1 January 2027, 09:10, before any label of the test was opened; the same rule as at TUMTraf):

- **A label object** without a kind, a box or a number, with a broken number, or with a side shorter than 1 cm is left out, counted, and printed at the head of the table with its recording and scan. A strange object never stops the scoring.
- **A scan that stands twice in the label file:** the objects of both entries are used together, an object that is the same in both only once. It is counted and printed. Nothing is replaced in silence.
- **A scan twice in our own data** stops the run before any label is opened.
- **A kind of label that no rule names** counts for nobody, as until now. Every such name is printed with its number.
- **A scan without a label entry** cannot be scored and is left out. For every recording the scans, the labelled scans and the labels are printed.

Two more, accepted on 1 January 2027, 09:40, before any label of the test was opened:

- **Two different vehicles with the same number in one scan** both count. The second one gets a number of its own. Without this the evaluator stops. Each case is counted and printed.
- **An entry without a list of labels** is treated like a missing entry. An empty list means that the scan was labelled and holds nothing. Both are counted and printed with recording and scan, so that nobody can mistake one for the other.

### Why these rules

- **Pickup: a "truck" up to 7.0 m long and 2.6 m high.** The longest common pickups are about 6.8 m: Ford Super Duty 676 cm ([Ford, 2023](https://media.ford.com/content/dam/fordmedia/North%20America/CA/2022/01/2023%20Super%20Duty%20Specs%20FINAL%20CDN.pdf)) and Chevrolet Silverado 3500 HD 266 inches ([Capital One](https://capitalone.com/cars/learn/finding-the-right-car/these-are-the-longest-fullsize-pickup-trucks-available-today/2831)). A box truck with a 16-foot body is listed at 25 feet (7.6 m) long and 10 feet 8 inches (3.25 m) high ([one seller](https://sites.google.com/view/isuzu-16-ft-box-truck)). Short box trucks can be under 7 m, and I found no reliable list of their lengths, so the height separates them. Both numbers come from public facts, not from labels.
- **Our box is too short for a pickup.** Its length is that of Chinese cars, 4.3 m, and the LiDAR detector may only add cars up to 5.0 m. So "cars and pickups" will look worse. We say so and do not repair it.
- **50 m.** In the open recording, 203 of 206 sightings of our image detector up to 55 m from the middle have a label (cameras 4 and 2, distance from the lower edge of the 2D box). Beyond 55 m, 118 of 155 have none. The paper reports one of its results for 0-50 m, and states no distance up to which vehicles were labelled.
- **Frame of `ouster128`.** In the open recording the sides of the labels fit its shipped points to 3 cm and those of `ouster128b` to 14 cm. Camera 4 and camera 2 look towards `ouster128`, so the vehicles they see stand near it. This rests on 12 vehicles of one recording.

## 5. What counts as shown

Time blocks of 2, 5 and 10 s do not fit recordings of 10 s. Instead:

1. **Whole recordings** are drawn with replacement, 10,000 times, for both systems at once.
2. **Whole days** in the same way. This is harder, because recordings of one day can share cars, light and mast bend.
3. The gain must also stay above zero **without any one recording**.

A gain is **shown** if the 95% interval is above zero in 1 and in 2, and point 3 holds.

## 6. Pass marks

Main score, day, camera 4.

| | Passes if |
|---|---|
| **1. The method carries over** | Ours minus the unchanged detector (the best of its four runs) is shown in **both** centre distance and strict 3D |
| **2. It is worth more than its helper** | Ours minus the LiDAR detector alone is shown in both. Only claimed if 1 passes |

- If only one of the two measures is shown, the mark is missed, and we write which one held.
- If 1 passes with camera 4 and not with camera 2, the paper says so next to the main result.
- If 1 fails, we do not claim that the method carries over. That ends the plan for ITSC, as agreed in the [plan](../../notes/PLAN_TO_FEB_2027.md).
- No absolute score is promised, and no ratio such as "ten times better" is a mark.

### A claim of its own: brightness

**Does matching the LiDAR brightness make the unchanged detector better here?** This is about the detector, not about our method. It is asked whatever marks 1 and 2 show, and it changes neither. The user and Prof. Liu may strike it.

- **Compared:** unchanged weights with matched brightness minus the detector as it comes, both with the camera's own LiDAR. Main score, day, camera 4.
- **It holds** if the gain is shown by section 5 in both centre distance and strict 3D. If only one is shown, it does not hold, and we say which.
- **Description only:** camera 2, the seven other ways of scoring, and the same pair with both LiDARs.
- **Known before:** the count on the open recording, 1.83 to 5.53 sure cars a frame. So this is not a blind question.
- **Prediction,** written after a test on DAIR and before any score here (branch `brightness-test`, commit ed5f8b9): No gain. In the DAIR test the unchanged detector loses 22 points in strict 3D and 18 in centre distance at RESOLVE's brightness (factor 8.5). By the rule fixed before the run that is not a break, so the claim is predicted not to hold. (results_jetson/brightness/DAIR_TEST.md) Date: 1 January 2027, 08:33 PST.

**There is no second question about our method.** Two were considered and dropped, both before any label of the test was opened:

- **Does camera 2 help camera 4?** (version 8, pull request #27). Dropped on 31 December 2026, because the two views share only 32% of the counted driving sightings.
- **Does T4b find more if its LiDAR detector also gets the points outside the picture?** (version 7, same pull request; the idea came from development labels at TUMTraf). Dropped on 1 January 2027. The mark was written before the boxes were made: at least 5% added cars, counted without labels on the open recording. It was 0.8%: 6 added and 8 lost, of 785 ([SITE.md](SITE.md), section 5).

## 7. How large a gain can this show?

**Large ones only.** With 200 cars, a gain over the unchanged detector must be about 9 points in centre distance and in strict 3D. Small changes of our method cannot be compared.

Counted from unlabelled tracks within 50 m (`vehicles.py`):

| | Recordings | Different vehicles | of these cars, roughly |
|---|---:|---:|---:|
| Camera 4, day | 48 | 419 | 200-300 |
| Camera 2, day | 48 | 323 | 150-250 |
| Camera 4, dusk and night | 15 | 96 | 50-75 |
| *TUMTraf development frames, labels* | *3* | | *79* |

The share of cars is uncertain. Our image detector calls 80% of them cars, but it takes many pickups for cars. In the open recording 5 of 12 are labelled "car".

True gain that would be shown in four of five tests, in points, estimated from our TUMTraf results (`power.py`). Short recordings cost our versions points, so T4b was made there from windows of 10 s alone (pull request #38). They cover 1,540 of the 1,620 frames, the rest comes from the long recordings:

| Ours minus | 50 cars | 100 cars | 200 cars | 300 cars | The gap at TUMTraf from 10 s windows, each car capped at 10 s |
|---|---:|---:|---:|---:|---:|
| Unchanged detector, centre distance | 16 | 11 | 9 | 8 | 40 |
| Unchanged detector, strict 3D | 16 | 12 | 9 | 7 | 21 |
| LiDAR detector alone, centre distance | 14 | 10 | 9 | 8 | 16 |
| LiDAR detector alone, strict 3D | 13 | 9 | 7 | 6 | 16 |

| The gap at TUMTraf shrinks with the length of the recording | Long | 27 s | 10 s |
|---|---:|---:|---:|
| Unchanged detector, centre distance / strict 3D | 45 / 27 | 42 / 24 | 40 / 21 |
| LiDAR detector alone, centre distance / strict 3D | 20 / 22 | 18 / 19 | 16 / 16 |

**Do not read the last column as a forecast.** The unchanged detector is much stronger at RESOLVE than at TUMTraf, and that can make the gap much smaller.

Read with care: cars of one recording share light and calibration, which this estimate cannot know. So the true numbers are larger, above all when days are drawn. The estimate also assumes that our cars behave as at TUMTraf.

## 8. Order of the one run

Both cameras, day, dusk and night are scored in **one** start, by `code/edge/resolve/one_run.py`.

1. 17 January: the version is frozen. Commit and hashes go into the blanks below.
2. The set-up is rebuilt from the raw files with the frozen scripts, the maps of driving directions last.
3. All systems run on all test recordings: one folder for each camera, ours with `ours.sh` (each recording alone, section 10), the others with `site.sh`. Each box file gets a card: system, camera, recordings, commit, and the hashes of the set-up, of every input and of the boxes.
4. `one_run.py check` tests everything that can go wrong without a label, and writes the hashes of all 14 box files into `PREDICTIONS.sha256`. **This list is committed before the label file is opened.** Its own hash goes into the blanks below.
5. The user says yes, in writing. The hash of this finished protocol goes into `APPROVED`.
6. `one_run.py score` is started. It tests everything once more, sets a marker that names the hash list, and waits until it is on the disk. Only then does it read the labels.
7. Everything it prints goes into the report, whatever it shows.

**What stops the run before a label is read:** a blank or a changed protocol; code, weights or set-up files that differ from the frozen list; a box file that is missing, broken, changed, the same as another one, from another camera, set-up or commit, or made with anything but the frozen code, road map, directions and weights of its camera; another code around ours than the listed one; other recordings than section 2 names; a scan twice; more than ten scans a second; a broken number in a box; a system without any car. If a system has no car at all in more than a third of the recordings, the user decides and writes it down.

**After the marker** no other boxes are accepted, and nothing of the result is shown before all of it is there.

- **A power cut:** the same command goes on. Every finished part is a file of its own, whole or not there.
- **A crash of the scoring:** it may be repaired so that it runs through, on the same hashed files. No rule, limit or measure may change with it. A second agent and the user must agree before it runs, the change is published, and the program allows changes to the scorer only. Everything is then worked out again from the same hashed boxes. Parts that were finished before are kept, and **every difference to them stands at the top of the result.** This is allowed because nothing of a finished part is printed before all of them are done; the log says so. Once the result is printed, nothing may be repaired any more. (Changed on 1 January 2027, 09:50, before any label of the test was opened. Before, one finished part was enough to forbid a repair, and then a crash while the table is written would have ended the one test without a result.)
- If the scoring itself turns out to be wrong, both results are reported.

A fault found **before** the marker may be repaired and is listed.

**What gets lost on the way.** A scan without a picture within 60 ms is not used: about 1% of the scans, no recording more than 5%. The result lists every recording with its scans, the used ones, the labelled ones and the labels.

## 9. Checked so far, on the open recording only

No system was scored. `score.py check` used made-up predictions.

- The labels themselves, carried into our frame and back, score 100 in every measure. Moved by 0.7 m they score 0 at 0.5 m and 99.5 at 1 m. A few cross the limit or the picture's edge.
- Boxes on trucks change nothing. With pickups counted, leaving them out costs as it should.
- The evaluator's own RESOLVE adapter, so far tested on made-up data, gives the same value as ours in all eight measures on the same noisy predictions. It was fed with the same arithmetic as the dataset's public converter.
- It has no picture rule, no truck rule and no limit, so the test uses `score.py`.
- Boxes that are perfect in one label frame still score 100 in the other. So the 15 to 30 cm matter for boxes near the limit of an overlap, not for good ones.

## 10. Blanks, filled at the freeze

- Commit: ____ Name of the frozen version: ____ (candidate since 1 January 2027: version 11)
- SHA-256 of `FROZEN.sha256`: ____ The list holds `code/edge/resolve/`, the evaluator (`evaluate/`, `evaluate_checked/`), `final/`, `lidar_det/`, `eval_repair.py`, the list of the code around ours (`around.txt`), the set-up files of the place (calibration, clock, catalogue, brightness, road map, empty road, directions), the weights, and the size of the label file.
- SHA-256 of `PREDICTIONS.sha256`, the hashes of all box files: ____ Committed as: ____
- Brightness: **one factor for the place, 0.060,** for our method and for the detectors we compare with. Decided on 1 January 2027.
- **Each recording is made alone.** Decided by the lead on 1 January 2027, 08:57, before any label of the test was opened. It replaces the plan of the same day, 04:10: all day recordings of a camera in one run, dusk and night in another. The reasons:
  - Version 11 was judged that way, and the locked recordings at TUMTraf are made that way. So both tests use the same method.
  - The big run was meant to give waiting cars the directions of cars in other recordings. The map of driving directions (section 3) does that now.
  - Section 5 draws whole recordings as if they were independent. Made alone, they are.
  - The price: the drivers of the other test recordings no longer help. Checked with one half of the days against the other, such a map knows 99.7% of the places where cars drive in camera 4's picture up to 50 m, and 99.8% in camera 2's ([SITE.md](SITE.md), section 6).
- **The map of driving directions is used.** Its code is committed and hashed before the map is made, and does not change afterwards.
- Car size: **fixed, 4.26 x 1.87 x 1.55 m.** Decided on 31 December 2026: the rule for measuring it at the place failed its check ([SITE.md](SITE.md), section 3).
- The user's yes, date: ____

## Not checked

- Whether labels near `ouster128b` follow that LiDAR. Camera 2 and camera 4 see few vehicles there.
- How long short box trucks really are, from a maker's list.
- Whether the same car comes back on another day.

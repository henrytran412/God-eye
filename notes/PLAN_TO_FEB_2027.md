# Plan: 23 December 2026 to 1 February 2027

**Goal.** By 1 February we have one frozen method that clearly beats the unchanged detector at two different intersections, and every number a six-page paper needs. The main paper deadline is 1 March 2027.

**Limits.** Until 1 February we use only the Jetson and train nothing. Training on a bigger GPU starts in February. The paper does not depend on it.

**First thing to try.** We use only half of the sensors on the mast. The second LiDAR and the second camera are already in our copy of the dataset, and they see many of the cars we miss.

**The weekly tasks and targets are in the [checklist](../CHECKLIST.md).** This page gives the reasons, the tests and the sources.

Three scores are used below, all from 0 to 100, higher is better:

- **Strict 3D:** the predicted box must overlap the real one by at least half (3D AP at IoU 0.5).
- **Centre distance:** only the position of the car counts.
- **Night cars found:** the share of labelled cars found within 2 m in the rainy-night recording, with one false alarm allowed per frame.

## Why these targets

They are goals, not forecasts. On 31 December the scoring was corrected, and all strict 3D goals in the checklist went up by 4. The numbers in this section use the old scoring. "Offline" may use later frames, "live-style" may not.

- **Why 30 for strict 3D offline is within reach:** with a looser overlap (0.25) today's offline boxes already score 45. Better fitting alone has room up to about there, and 30 needs a third of it.
- **Why night needs new sensors:** it has only moved from 31 to 35 since October, because our camera proposes just 330 of the 1,009 night cars.
- **How sure we are today:** the 23.3 comes from 86 vehicles at one intersection, and its likely range is 13 to 34. A gain counts only if it passes the [rules](#rules-that-keep-the-results-honest).

## Techniques to test, in order

Each one gets a cheap check first, then one scored run. If it misses its pass mark, we drop it and write that down. T3, T6 and T7 are described in full in [Next techniques](NEXT_TECHNIQUES.md).

| | Technique | Why it may help | Cheap check first | Pass mark |
|---|---|---|---|---|
| **T1** | **Use both LiDARs** | Points on a typical car rise from 17 to 40 by day and from 13 to 18 at night. By the shipped calibration our camera hangs 1.1 m from the north LiDAR, but we pair it with the south one, 14.2 m away. In our camera's view, a detector trained with labels scored 56.1 with the north LiDAR and 34.8 with the south one [1] | Still surfaces in both clouds agree within 10 cm, on frames not used for the alignment | Strict 3D gain shown, also without any single vehicle |
| **T2** | **Add the second camera** | At night, 571 of the 679 cars our camera never proposes are inside the second camera's picture (84%). By day it is 516 of 905 (57%). Inside the picture does not yet mean detected | Its projected LiDAR points land on the right objects | Night cars found +5 points, at least 2 vehicles never found before, strict 3D and BEV not down by more than 0.5 |
| **T3** | **Let the LiDAR propose cars** | Of the 679 missed night cars, 549 have at least 5 LiDAR points. The LiDAR learns the empty road beam by beam, and anything nearer is a candidate | Finds 80% of cars inserted into empty scenes, with at most 0.1 false groups per frame | Same as T2 |
| **T4** | **Add a ready-trained LiDAR detector** | DAIR-V2X publishes trained PointPillars and SECOND models [2]. They learned box shapes from the same source data as our detector, so no target label is used. The paper needs this comparison anyway | Reproduces its published DAIR score (car 54.0, moderate) on our board | Same as T1 |
| **T5** | **Newer image detector** | RF-DETR and D-FINE are free to use, and a different kind of model may see other cars. Brightening alone is unlikely to help: in a 2026 night test it made a ready-trained YOLO11 slightly worse, 31.6 → 30.9 and 29.1 [3] | Finds 5 points more cars on darkened DAIR images, at equal false alarms | Same as T2 |
| **T6** | **Cars cut off by the image edge** | 1,089 of 5,460 car sightings are found by the camera but touch the edge. The fit should not trust the cut side | Centre error down 10% on cropped DAIR cars | Centre error of cut cars down 10%, no AP loss above 0.5 |
| **T7** | **Rescue good boxes with a low score** | Counted per vehicle, we find 48% of the views. Simpler versions found 53% | On DAIR, 80% of the rescued boxes are right, with at least 30 cases | Views found per vehicle +2 points, no AP loss above 0.5 |
| **T8** | **Speed** | The image detector takes 148 of 404 s, and most of the rest is box fitting. Run the detector in TensorRT and compile the fit | Same boxes as before, up to rounding | 100 ms per frame on average with one camera and one LiDAR, strict 3D within 0.3 |

If a week ends early, the next tests are the camera zoom test for the original detector and tracking in both directions.

## Fix the scoring first

This comes before any new test, because it changes what counts as an error.

- **Real cars may count as false alarms.** Our ground truth comes from the south LiDAR's label files. Another 853 car sightings inside our camera's picture (722 by day, 131 at night) are labelled only for the north LiDAR. From now on they count neither for nor against. First look at a sample: some may be hidden from the camera, or be label pairs more than 2 m apart.
- **Cars only as the headline.** Today's strict 3D also counts trucks and buses as cars (2,445 of 8,030 labels). For cars only it reads 26.5 offline and 21.7 live-style.
- **No hidden cut.** The evaluator drops every box that scores 0.45 or less. Show the result without that cut as well.
- **Same rule for everyone.** All old versions are rescored, and the targets move by the same amount.

## New dataset

You asked for UCLA's V2X-Real. Keep it, but ask for RESOLVE at the same time. On paper RESOLVE fits better, mainly because its licence is clear and it has night and rain.

| | RESOLVE, Arizona State, 2026 [4] | V2X-Real, UCLA, 2024 [5] |
|---|---|---|
| May we use it? | Yes, for research (CC BY-NC-ND 4.0), after a form | No licence stated for the data: ask |
| Fixed sensors | 4 cameras, 6 LiDARs with 16, 64 and 128 beams | 2 units, each with 1 LiDAR (64 or 128 beams) and 2 cameras |
| Labels | 10 per second, with track IDs | With object IDs, rate not stated |
| Night and rain | Both, and strong backlight | "Diverse illumination", rain not stated |
| Watch out for | Very little night (1.4 minutes), short recordings, and a calibration that needs repair. The cameras see about 40 degrees, not the 114 in the paper | Users report missing files, camera–LiDAR mismatch, and overlap between training and test data |
| Order | **First choice** | Second, or both if the licence is cleared |

**Entry check**, on one scene that is never scored:

1. We are allowed to use the data for a paper.
2. The calibration is included, and labels drawn on the image land on the cars.
3. Recordings run for at least 10 seconds with track IDs.
4. The data fits on the Jetson's disk.

**What "frozen" means there.** Same code, same constants. Only the automatic set-up from unlabelled recordings may differ: road height, empty-road model and calibration check. One known risk is that cars in the US are larger than our size setting, which comes from Chinese data. Decide how to handle that before opening any label.

**If neither dataset passes by 10 January:** use TUMTraf-V2X [6]. Its development kit lists the same mast and sensor names, and a sample file is from July 2023, so the vehicles are new but the place is not. The paper must then say "new vehicles", not "new intersection".

## The finish line: a paper ready to publish

**The claim to prove.** At an intersection it has never seen, and without any labels from it, a frozen image model plus LiDAR finds and boxes cars far better than a pretrained roadside detector, on a small computer.

**What would be new**

- **Real data, camera and LiDAR together, no training.** The closest label-free method was tested at our intersection with LiDAR only. It needs training, and scored about 22 for all vehicles after its first round (4.3 before) [7]. Its frames, area and classes differ from ours, so we need a like-for-like comparison before claiming anything. A 2026 paper with a similar idea was tested only in simulation [8].
- **A fairer score for fixed sensors.** A few waiting cars can decide the usual score. In our rehearsal, one car gave 252 of 990 strict matches. We show a score per vehicle next to it. A quick search found no paper on this, but a careful search is still needed.
- **A label-free calibration check** that found errors in a public dataset.

**What it must contain** is listed in the [checklist](../CHECKLIST.md#the-paper-is-ready-when). One item there, a detector trained with labels as the ceiling, needs no training by us: TUM publishes a model trained on this dataset [9].

If the gain is not shown at both intersections, we do not send the paper to ITSC. The backup is a four-page workshop abstract about what we learned, or a paper about the scoring problem.

**Where to send it**

| Venue | Deadline | Length | Good to know |
|---|---|---|---|
| **[IEEE ITSC 2027](https://ieee-itsc.org/2027/contributions/information-for-authors/)**, Boston: main target | **1 March, 23:59 Pacific** | 6 pages, up to 8 for a fee | Published in IEEE Xplore, answer on 1 May. The TUMTraf Intersection dataset was published at ITSC too |
| [DriveX at ICRA 2027](https://drivex-workshop.github.io/icra2027/), Seoul | 12 March | 4–6 pages | Not in the proceedings, anonymous review |
| [DriveX at CVPR 2027](https://drivex-workshop.github.io/cvpr2027/), Seattle: backup | 16 April | Up to 4 pages | Not in the proceedings, also takes recently published work |

**You must write the text yourself.** ITSC says: "Manuscripts generated by LLMs (e.g., ChatGPT) are prohibited. Light editing for grammar or spelling using LLMs is allowed." Claude can prepare numbers, tables and figures, and check facts. IEEE's journal rules also ask authors to disclose AI-made text, figures and code [10], so agree the wording with Prof. Liu.

## From February: bigger GPU

Before 1 February we only prepare and ask for access. The full plan is in [Bigger GPU plan](BIGGER_GPU_PLAN.md). The order:

1. **Ceiling:** train only the last layers with target labels, to see what the detector could reach at best.
2. **Standard baseline:** ST3D self-training, the method reviewers will ask about.
3. **Teacher to student:** use our boxes as training labels, so that one fast network replaces the whole pipeline. The Jetson pilot failed with about 83 cars per frame, so first teach the network what is not a car.
4. **Synthetic training:** in a 2026 challenge, the winner of one track trained only on simulated scans, on a single 8 GB laptop GPU [11]. DriveX runs the same two tracks in 2027, one of them on V2X-Real. The test phase opens on 15 April and entries close on 15 May.

We ask for a larger machine only when a small run gives a reason. The result is a longer second paper, and it feeds the final report due on 30 May 2027.

## Rules that keep the results honest

- **A gain is "shown"** only if its 95% interval stays above zero with time blocks of 2, 5 and 10 s, and the gain stays positive without any single vehicle.
- **One run per idea.** The pass mark is written down before the run. At most 12 new versions are scored before the freeze.
- **Frames 0–539 stay closed** until the one-time test, for all four sensors.
- **Failed tests are reported.** A missed target is not tuned away.
- **No dataset files in this repository,** changed or not. The TUMTraf and RESOLVE licences do not allow sharing modified versions.
- **Speed is measured alone** on the board, with the power mode written next to it.

## Sources

The sensor numbers were measured on 23 December with [`second_sensors.py`](../code/edge/second_sensors.py), on the development recordings s03 (day) and s04 (night) only. It reads labels, so it is a diagnosis and not part of the method. Today's scores are from [Method and results](METHOD_AND_IMPROVEMENT.md) and the [experiment log](../results_jetson/teacher/EXPERIMENTS.md).

1. [InfraDet3D](https://arxiv.org/abs/2305.00314), Table I: mAP at IoU 0.1 over six classes, PointPillars trained with labels.
2. [DAIR-V2X trained models](https://github.com/AIR-THU/DAIR-V2X/tree/main/configs/sv3d-inf). The code is Apache-2.0. No licence is stated for the weights.
3. [DarkDriving](https://arxiv.org/abs/2603.18067), Table V: AP50 for cars with two enhancers that need no paired training images. One trained on that dataset's own day–night pairs did help (36.3). Detectors: [RF-DETR](https://github.com/roboflow/rf-detr), [D-FINE](https://github.com/Peterande/D-FINE).
4. [RESOLVE paper](https://arxiv.org/abs/2606.31895) and [repository](https://github.com/ASU-Suo-Lab/RESOLVE).
5. [V2X-Real paper](https://arxiv.org/abs/2403.16034), [data page](https://mobility-lab.seas.ucla.edu/v2x-real) and user reports [12](https://github.com/ucla-mobility/V2X-Real/issues/12), [14](https://github.com/ucla-mobility/V2X-Real/issues/14), [18](https://github.com/ucla-mobility/V2X-Real/issues/18).
6. [TUMTraf-V2X](https://arxiv.org/abs/2403.01316) and its [development kit](https://github.com/tum-traffic-dataset/tum-traffic-dataset-dev-kit), which lists the same sensor names.
7. [Label-Efficient 3D Object Detection for Road-Side Units](https://arxiv.org/abs/2404.06256): nuScenes-style mAP on the A9 intersection, all vehicles as one class.
8. [When the City Teaches the Car](https://arxiv.org/abs/2603.16742).
9. [CoopDet3D](https://github.com/tum-traffic-dataset/coopdet3d). Its training data may include our development frames, so it is only a reference.
10. [IEEE rules on AI-generated content](https://journals.ieeeauthorcenter.ieee.org/become-an-ieee-journal-author/publishing-ethics/guidelines-and-policies/submission-and-peer-review-policies/), written for journals.
11. [Fixing the Twin, Not the Detector](https://arxiv.org/abs/2611.26035), first place in the LUMPI track.

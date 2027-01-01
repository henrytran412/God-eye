# T2: adding the second camera (31 December 2026)

**Pass by the main scoring.** With the second camera on the mast (south2), the share of night cars found rises from 35.3 to 69.1. Strict 3D and BEV stay about the same.

**In a real system most of that gain is not there yet.** The 69.1 needs a confidence limit of 0.00 at night: every box counts. With one limit for day and night, night cars found only rise from 35.0 to 39.6. See [the next section](#with-one-limit-for-day-and-night).

**Not a pass by the second scoring.** There BEV falls by 1.36, and the mark allows 0.5. The night gain is the same in both scorings.

Three things to know before quoting this:

- The night has only **nine cars**. The labels show ten, but one car changes its label ID while it waits. That one car brings 285 of the 341 new sightings. Without it the gain is +8.0 points.
- The night calibration **missed one mark that was written beforehand**. The lead allowed its use before any score existed. The reason is [below](#calibration).
- The gain is in finding cars, **not in better boxes**: strict 3D did not improve.

Development recordings only (frames 540–2159). No training. No label was used to choose a setting. The idea itself came from labels: they had shown which cars we miss and where.

## With one limit for day and night

"Night cars found" allows one false alarm per frame. The usual score lets the night choose its own confidence limit for that. A real system has one limit for all hours. This was added after the score, at the lead's request. The verdict of the written rule does not change.

| Night cars found | Limit before / with south2 | t1_both | with south2 | Every car equal |
|---|---:|---:|---:|---:|
| The night's own limit | 0.08 / 0.00 | 35.3 | 69.1 | 29.2 → 52.5 |
| **One limit**, main scoring | 0.36 / 0.36 | 35.0 | **39.6** | 28.9 → 39.0 |
| **One limit**, second scoring | 0.41 / 0.45 | 35.0 | **38.0** | 28.9 → 34.4 |

Without the waiting car, one limit gives 50.6 → 55.3 in the main scoring.

By the lead's count, the LiDAR detector of T4b reaches 65.8 with one limit in the main scoring. In the second scoring it reaches 64, and both together 68.

**The reason:** only 45 of the 589 added night boxes score above 0.45. What this camera adds at one limit is mainly car 32d8: 33 of its 38 sweeps in the main scoring, 31 in the second. Neither t1_both nor T4b finds it at one limit. The next combined version takes this camera's boxes only if they hold at least five points.

**Why are the scores low? Mostly because of YOLO.** The score is YOLO's confidence, times a factor for the overlap with the 2D box, times a factor for the number of points, averaged over the track. Medians:

| Added night boxes | Boxes | YOLO | Overlap factor | Points factor | Score | Above 0.45 |
|---|---:|---:|---:|---:|---:|---:|
| Waiting car 7c97 | 303 | **0.47** | 0.82 | 0.88 | 0.34 | 14 |
| 32d8 | 33 | 0.70 | 0.86 | 0.99 | 0.59 | 31 |
| 2c9e | 18 | **0.36** | 0.76 | 1.00 | 0.27 | 0 |
| On no labelled car | 230 | 0.42 | 0.62 | 0.92 | 0.23 | 0 |

YOLO is only just sure of the waiting car. Any further factor then pushes it below 0.45. Setting the overlap factor or the points factor to 1 alone would lift only two more boxes over the cut. With YOLO's confidence alone, 322 of the 359 boxes on labelled cars would pass, but so would 96 of the 230 on no labelled car.

## Scores

Reference: `t1_both`, the final offline version with both LiDARs. Cars only. The score was run once, after the rule and the code hashes were written down.

| | t1_both | with south2 | Change | Pass mark | |
|---|---:|---:|---:|---|---|
| Night cars found* | 35.28 | **69.08** | **+33.80** | +5 | met |
| Vehicles never found before** | | **7** (2 at night) | | 2 | met |
| Strict 3D | 35.55 | 35.35 | -0.20 | not below -0.5 | met |
| BEV | 60.57 | 60.29 | -0.29 | not below -0.5 | met |
| Centre distance | 49.78 | 58.75 | +8.97 | | |
| Day cars found* | 74.63 | 77.85 | +3.21 | | |

\* Share of labelled cars found within 2 m, one to one, with one false alarm per frame.
\** Never found by t1_both at that working point, now found in at least 10 sweeps. Counted by label ID, as the rule was written, it is 8.

**Second scoring.** Some cars in our picture are labelled only in the north LiDAR's files. The main scoring ignores them. The second one counts a box on them as a false alarm.

| | t1_both | with south2 | Change | |
|---|---:|---:|---:|---|
| Night cars found | 35.28 | 69.08 | +33.80 | met |
| Vehicles never found before | | 5 (2 at night) | | met |
| Strict 3D | 33.47 | 32.98 | -0.48 | met, barely |
| BEV | 54.11 | 52.74 | **-1.36** | **missed** |
| Centre distance | 43.04 | 49.49 | +6.44 | |
| Day cars found | 73.24 | 61.15 | -12.09 | worse, not shown |

The drop by day comes from the day choosing its own limit. With one limit for day and night it is a rise, from 74.7 to 77.5.

**Which changes are shown?** "Shown" means the 95% interval stays above zero with blocks of 2, 5 and 10 s.

| Change | Main scoring, 10 s blocks | Second scoring, 10 s blocks | Shown in both? |
|---|---|---|---|
| Night cars found | +22.5 to +46.3 | +22.5 to +46.3 | **yes** |
| Centre distance | +6.2 to +11.9 | +3.4 to +9.8 | **yes** |
| Day cars found | +0.6 to +7.0 | -30.8 to +5.4 | no |
| Strict 3D | -0.4 to +1.3 | -1.0 to +0.9 | no |
| BEV | -0.9 to +2.0 | -2.7 to +1.3 | no |

**Against the older version with one LiDAR (`k01_no_seeds`), main scoring:** strict 3D 27.45 → 35.35, BEV 49.36 → 60.29, centre distance 48.67 → 58.75, night cars found 35.28 → 69.08. The gains in strict 3D and BEV come from the second LiDAR ([T1](T1_BOTH_LIDARS.md)), not from this camera.

## Which cars

Each recording's own limit. Labels that change their ID on the same car are joined with [`same_car.py`](../../code/edge/evaluate_checked/same_car.py). This happens once at night and six times by day.

| Night car | Sweeps found before | Now | Labelled sweeps |
|---|---:|---:|---:|
| 7c97, from frame 1787 on labelled eefc | 2 | 287 | 311 |
| 32d8 | 0 | 33 | 38 |
| 2c9e | 0 | 18 | 84 |
| fb99 | 0 | 3 | 41 |
| 6215 | 0 | 2 | 97 |
| 8f26, d9a2, 5166, 2bac | 354 | 354 | 438 |

- **Lost at night:** none.
- **New by day:** d861, 041f, 63d3, 2066 and fa14. In the second scoring only 041f, 2066 and fa14.
- **Lost by day:** none in the main scoring. In the second one, bcd3, ac0b, 1871, 9534 and f301 (also labelled 8cb4) drop to zero, and cec2 falls from 440 to 25 sweeps. c68d loses 6 and e4d8 loses 2. Their boxes did not change. The extra false alarms use up the allowed one per frame before these low-scored cars are reached.
- **Every car counted equally, share of views found:** night 29.2 → 52.5; day 55.6 → 66.9, or 53.5 → 50.8 in the second scoring.
- **Without the biggest night cars:** +8.0 without 7c97, +3.5 without 32d8 as well.

## Calibration

The shipped calibration of south2 is wrong, as it was for south1. No labels were used to correct it.

**What we did.** Average many pictures so that cars disappear. Lay the LiDAR's road paint on the picture's road paint, using the first half of the day recording. Test on the second half, on image blocks left out of the fit. For the night, map the averaged day picture to the averaged night picture.

**The first model failed.** It was the one used for south1: rotation plus separate fx and fy. Edges of poles and masts fitted worse than with the shipped calibration, by day and at night. A second rule was written *after* seeing that failure, but before running it: compare six models on left-out paint only, and prefer square pixels when two are within 0.1 px. The winner is rotation (4.7, -1.7, -6.9 mrad) plus one focal length of 1301 px (shipped: 1296 and 1338).

| Mark, written before any look | Shipped | New | |
|---|---:|---:|---|
| Day: left-out paint, at most 2 px | 7.36 | **0.90** | met |
| Day: edge score above shipped, first / second half | 0.74 / 1.00 | **0.84 / 1.05** | met |
| Night: day-to-night picture match, at most 1 px | | **0.25** (171 patches) | met |
| Night: edge score above shipped | 0.62 | **0.77** | met |
| Night: paint seen by the night's own LiDAR, at most 3 px | 14.5 (8 tiles) | **15.9** (7 tiles) | **missed** |

Only two poles could be measured one by one (both 1 px off by day), so the edge score decides, as written beforehand.

**Why we think the missed mark was wrong.** On the wet road the LiDAR hardly sees paint. When its brightness values are scrambled on purpose, the same check still "finds" as many tiles:

| Points laid on the night picture | Tiles | Median error |
|---|---:|---:|
| The night's own | 7 | 15.9 px |
| Scrambled, run 1 | 12 | 11.0 px |
| Scrambled, run 2 | 8 | 6.8 px |
| Scrambled, run 3 | 16 | 8.6 px |
| Scrambled, run 4 | 12 | 9.2 px |
| Scrambled, run 5 | 14 | 6.1 px |
| Scrambled, run 6 | 15 | 10.7 px |
| Scrambled, run 7 | 6 | 8.8 px |
| Scrambled, run 8 | 19 | 13.7 px |
| Dry-day paint not used in the fit | 56 | **0.9 px** |
| The same, moved by the measured day-to-night shift of the LiDAR (about 5 cm) | 60 | **2.1 px** |

So the check measures chance matches. Real paint supports the night calibration.

**Narrow and wide search.** The 0.90 px comes from a search of ±14 px. A coarser search of ±44 px gives 2.64 px, which would miss the mark. We use the narrow one because the road dashes repeat about every 26 px (16 to 38): ±44 px covers more than one dash, so it can lock onto the wrong one. The wide search only finds the starting point.

**What stays open.** Paint tests 20 to 35 m, but the waiting night cars stand at about 48 m. The edges suggest that about 2 px are left by day and 4 px at night, which is 15 cm at 48 m. By day the two cameras agree at that range (next section). At night no car could be compared.

## How the boxes are joined

Fixed before any number about the added boxes was seen:

1. The same frozen YOLO11m (640 px, 0.30) and the same box code run on south2, with the points of both LiDARs and south2's own projection.
2. A south2 car less than 2 m from one of ours is the same car. **Our box stays exactly as it is.**
3. A south2 car without a partner is added if its box touches the first camera's picture under the shipped calibration. The scorer keeps labels by that same rule.
4. An added box keeps the score that the same code gives it on south2. No factor, no cut.
5. **A car that crosses from one picture to the other** is tracked by each camera separately. Where we have a box it is used, elsewhere south2's box is used. The car is found in more sweeps, but its position, size and score can jump, and its identity is not passed on.

**Checked without labels, before the score:**

| | Day (1,057 frames) | Night (563 frames) |
|---|---:|---:|
| Our cars per frame, unchanged | 7.35 | 0.74 |
| Added per frame | 2.36 | 1.05 |
| Added in total / with a score above 0.45 | 2,492 / 395 | 589 / 45 |
| Added boxes with five or more points | 28% | 85% |
| Added boxes without any point | 64% | 11% |
| Added on top of one of our boxes (a tenth or more) | 369 | 0 |

| Same car in both cameras, by day | Pairs | Apart, median | Apart, 90% |
|---|---:|---:|---:|
| 20–40 m | 6 | 0.15 to 0.66 m (all six) | |
| 40–50 m | 432 | **0.08 m** | 0.14 m |
| 50–60 m | 484 | 0.50 m | 1.14 m |
| over 60 m | 202 | 0.66 m | 1.54 m |

At night there are only two pairs, 1.5 m apart. Both cameras use the same LiDAR points, so close agreement is partly expected.

**Timing.** The south2 picture and the LiDAR sweep are 18 ms apart at night (median; 33 ms at 95%). By day it is 26 ms, but **124 ms at 95%**. A car at 10 m/s moves 1.2 m in that time. This was not corrected.

## Diagnosis after the score (reads labels, changed nothing)

- **Night:** all 45 added boxes above 0.45 are on labelled cars. The added boxes on labelled night cars are 0.19 m off (median) and 0.06 m sideways, so the night calibration works at that range. Of the 589 added, 172 lie near a truck or bus.
- **Day:** of the 395 added boxes above 0.45, 140 are on labelled cars, 234 on cars labelled only for the north LiDAR, and 21 near nothing labelled. This is why the two scorings disagree.

## Not checked

- Frames 0–539. They stay closed.
- A live-style version. This one is offline and uses later frames.
- Speed. As a batch, the image detector took 147 s for 1,620 pictures and the boxes 981 s. That is not a latency measurement.
- Whether these cars are also found by T3 (LiDAR only) or T4b (LiDAR detector). Nothing was combined with them.
- Which labels the added boxes hit, and the factors behind their scores, were counted with one-off scripts that are not in this repository.

## Run it again

Code: [`second_camera/`](../../code/edge/jetson_patches/second_camera/)

1. `calibrate.py cache`, `static`, `fit`: the calibration and all its checks, on the PC (about three minutes).
2. `south2.py yolo_cache.py`: the 2D boxes, in the container.
3. `boxes.sh`: the final version's own steps on south2.
4. `join.py`, then `checks.py`: the joined boxes and the checks without labels.
5. [`compare_fixed.py`](../../code/edge/evaluate_checked/README.md) and `cars_found.py` in the same folder: the scores, and the cars gained and lost.

`calibrate.py test` and `join.py test` are self-checks on made-up data.

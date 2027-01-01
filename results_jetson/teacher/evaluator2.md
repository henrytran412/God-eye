# Common evaluator on the development recordings

The checked values reproduce. The new scores below use road-level boxes, no score cut, all Car and Van sightings and one confidence limit per run. At night that limit recovers 35.0% of sightings for t1_both and 65.8% for t4b with north-only labels ignored. The strict 3D difference is uncertain.

## What was decided before scoring

Use frames 540–2159 only. Check small cases and break each rule before running on development data. Require agreement within 0.10 point for checked 3D and BEV and 0.05 point for centre AP. Allow a minute per 1,620 frames before intervals. Report both north-list settings. Test the new dataset adapter on made-up records only.

## Replaying the checked rules

Each entry is 3D AP at 0.50 / BEV AP at 0.50 / mean centre AP. Old rules never use north. The replay calls the [checked scorer](../../code/edge/evaluate_checked/) directly. It retains camera tilt, KITTI difficulty, legacy assignment and a score cut above 0.45 for the two overlap measures. The new centre AP calculation also agrees on those matches.

| Run | Old | Fixed, north off | Fixed, north on |
|---|---|---|---|
| r0_baseline | 1.83 / 3.69 / 6.45 | 1.88 / 3.77 / 6.45 | 1.89 / 4.35 / 7.38 |
| k01_no_seeds | 23.26 / 38.16 / 42.50 | 26.48 / 45.50 / 42.50 | 27.45 / 49.36 / 48.67 |
| t1_both | 27.88 / 44.97 / 43.04 | 33.47 / 54.11 / 43.04 | 35.55 / 60.57 / 49.78 |
| t4b | 28.50 / 48.40 / 48.65 | 33.60 / 56.34 / 48.65 | 35.70 / 62.86 / 55.76 |

## Why the numbers change

For k01_no_seeds, 215 car predictions fall outside the checked rectangle. Restoring only that rectangle raises mean centre AP from 42.4524 to 42.5048 without the north list and from 48.6094 to 48.6714 with it. The unrestricted run misses the 0.05 tolerance. Use `--checked-range` for that comparison.

Two paths explain the earlier k01_no_seeds BEV discrepancy. Start with the north list off and confidence above 0.45. Each row changes one rule on its own path. A dash means that path has finished.

| From the first implementation | BEV | From the checked implementation | BEV |
|---|---:|---|---:|
| Reproduce first rules | 40.52495 | Reproduce checked rules | 45.5039 |
| Include vans | 36.4489 | Use the road plane | 43.5778 |
| Use counterclockwise headings | 36.3285 | Keep all prediction heights | 43.5778 |
| Assign by score | 36.3844 | Keep every label difficulty | 35.4889 |
| Break ties without knowing hits | 36.2206 | Assign by score | 35.4889 |
| Sample 40 recall points | 34.2745 | Sample 40 recall points | 34.0136 |
| — | — | Keep unrounded scores | 34.0136 |
| — | — | Resolve ties one detection at a time | 34.2745 |
| — | — | Keep full IoU precision | 34.2745 |

Removing the 0.45 cut then gives 36.7226. Enabling the north list gives 39.7429.

## Common rules

The [evaluator guide](../../code/edge/evaluate/) defines matching, tied scores, the 40 recall points, ignore regions and the output format. North on drops any leftover detection that meets the measure's threshold on a north-only vehicle in the selected classes. All scores below are percentages.

| Run | North | 3D .50 | BEV .50 | 3D .25 | BEV .25 | Centre | AP .5 m | 1 m | 2 m | 4 m |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| r0_baseline | off | 1.30 | 4.21 | 7.49 | 12.48 | 6.45 | 1.07 | 5.40 | 8.66 | 10.65 |
| r0_baseline | on | 1.32 | 4.69 | 8.74 | 14.47 | 7.38 | 1.12 | 6.18 | 10.00 | 12.22 |
| k01_no_seeds | off | 24.41 | 36.72 | 49.66 | 55.87 | 42.45 | 24.53 | 41.55 | 49.18 | 54.55 |
| k01_no_seeds | on | 25.32 | 39.74 | 53.13 | 61.16 | 48.61 | 27.24 | 47.65 | 56.73 | 62.82 |
| t1_both | off | 27.89 | 42.92 | 50.06 | 55.36 | 43.02 | 24.25 | 41.30 | 50.06 | 56.46 |
| t1_both | on | 29.66 | 47.52 | 53.89 | 61.72 | 49.75 | 27.75 | 47.94 | 58.09 | 65.21 |
| t4b | off | 28.31 | 48.00 | 56.33 | 61.08 | 48.62 | 27.94 | 47.21 | 56.79 | 62.55 |
| t4b | on | 30.13 | 52.74 | 60.25 | 67.71 | 55.73 | 31.60 | 54.19 | 65.32 | 71.82 |

### Recall and vehicles

The inclusive limit allows at most 1,620 false alarms (FP). Equal scores stay together, so a limit may leave budget unused. The Equal column averages the fraction of views found for each vehicle. Never counts vehicles with no hits. Night uses the same limit as the full set. Night local fits a separate limit to that recording.

| Run | North | Limit | FP | Recall | Equal | Never | Night | Night local |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| r0_baseline | off | 0.100702 | 718 | 22.92 | 18.29 | 32 | 5.15 | 5.15 |
| r0_baseline | on | 0.100702 | 529 | 22.92 | 18.29 | 32 | 5.15 | 5.15 |
| k01_no_seeds | off | 0.416823 | 1526 | 63.38 | 45.55 | 32 | 33.50 | 35.28 |
| k01_no_seeds | on | 0.366823 | 1598 | 65.28 | 50.51 | 27 | 34.99 | 35.28 |
| t1_both | off | 0.424955 | 1606 | 66.46 | 50.62 | 29 | 34.99 | 35.28 |
| t1_both | on | 0.367609 | 1430 | 67.22 | 53.35 | 26 | 34.99 | 35.28 |
| t4b | off | 0.428697 | 1613 | 73.45 | 53.70 | 27 | 64.02 | 68.98 |
| t4b | on | 0.376156 | 1619 | 74.57 | 57.14 | 22 | 65.81 | 68.98 |

The [ID rule](../../code/edge/evaluate_checked/same_car.py) joins seven pairs. All 5,585 Car and Van sightings cover 79 vehicles including nine at night. KITTI moderate has 3,780 sightings and 68 vehicles including eight at night. Using 68 for full-set recall would mix populations. Each omission removes every ID of that vehicle together and repeats matching in affected frames.

### Separate checks

The rectangle column changes only the prediction range. The Moderate 3D, Equal and Never columns ignore difficult labels with all other common rules unchanged. Merged includes the other wheeled classes, for 8,610 sightings of 102 vehicles. These 3D columns use IoU 0.50.

| Run | North | Centre in rectangle | Moderate 3D | Equal | Never | Merged 3D | Merged centre |
| --- | --- | --- | --- | --- | --- | --- | --- |
| r0_baseline | off | 6.45 | 1.88 | 22.45 | 28 | 0.72 | 7.07 |
| r0_baseline | on | 7.38 | 1.90 | 22.45 | 28 | 0.72 | 7.85 |
| k01_no_seeds | off | 42.50 | 29.61 | 51.55 | 26 | 11.41 | 29.80 |
| k01_no_seeds | on | 48.67 | 30.72 | 58.06 | 21 | 11.83 | 33.22 |
| t1_both | off | 43.04 | 34.17 | 58.44 | 22 | 13.19 | 30.38 |
| t1_both | on | 49.78 | 36.35 | 61.89 | 19 | 13.91 | 34.25 |
| t4b | off | 48.65 | 32.91 | 61.95 | 20 | 13.87 | 34.83 |
| t4b | on | 55.76 | 35.10 | 66.14 | 16 | 14.62 | 39.00 |

### Paired change from t1_both to t4b

These are percentage-point changes and 95% percentile intervals. Each block length uses 10,000 paired draws with seed 11, including all centre draws. Omit one gives the range of AP changes when each joined vehicle is left out in turn.

| North | Measure | Change | 2 s | 5 s | 10 s | Omit one |
| --- | --- | --- | --- | --- | --- | --- |
| off | 3d@0.5 | 0.42 | -0.51 to +2.07 | -0.63 to +2.36 | -0.72 to +2.67 | -0.17 to +1.33 |
| off | bev@0.5 | 5.08 | +3.36 to +7.00 | +3.20 to +7.22 | +2.90 to +7.58 | +3.21 to +6.32 |
| off | centre | 5.60 | +4.14 to +7.30 | +3.69 to +7.68 | +3.09 to +8.21 | +2.58 to +6.03 |
| off | recall | 6.98 | +3.37 to +8.72 | +1.86 to +9.34 | +1.36 to +9.91 | — |
| on | 3d@0.5 | 0.46 | -0.60 to +2.19 | -0.75 to +2.50 | -0.82 to +2.81 | -0.29 to +1.43 |
| on | bev@0.5 | 5.22 | +3.58 to +7.26 | +3.43 to +7.49 | +3.13 to +7.88 | +3.29 to +6.70 |
| on | centre | 5.99 | +4.41 to +7.72 | +3.99 to +8.16 | +3.31 to +8.68 | +2.57 to +6.48 |
| on | recall | 7.36 | +5.16 to +9.02 | +4.48 to +9.60 | +3.75 to +10.14 | — |

No interval endpoint was within 0.1 point of zero. The strict 3D intervals span zero, and leaving out one vehicle can reverse the change. Centre and BEV gains stay positive across all blocks and omissions.

## Checks and limits

- **Added in review.** A second evaluator, written separately and with another way to compute the overlap, gave the same values for all eight AP measures and for recall on 60 random scenes of 40 frames, with duplicates and ignored objects.
- **One more difference from the checked scoring.** There, a car box on a truck or bus counts neither for nor against in 3D and BEV. Here it can be a false alarm. On t1_both and t4b this changes no 3D or BEV value, centre AP by at most 0.05 and recall by at most 0.5.

- All 21 synthetic tests passed. Each of 32 deliberate faults failed its assigned test. Two exact-equality checks initially exposed floating-point overshoot at perfect AP. Normalising before averaging fixed it.
- Four timestamp repeats stopped the first bootstrap attempt. Equal-time frames now share a time block and retain separate detections. After correcting an import in the comparison script, all 10,000 vectors of frame counts matched `boot3.py` at each block length.
- Laptop wall times including startup, both north settings, all vehicle omissions and JSON output were 1.82, 3.06, 2.90 and 3.45 seconds in table order. Intervals ran separately.
- The [RESOLVE adapter](../../code/edge/evaluate/records.py) uses the [public converter's](https://github.com/ASU-Suo-Lab/RESOLVE/blob/main/tools/create_sunlakes_data_v3.py) output fields. It assumes its class aliases are unambiguous. Only made-up records and scenes were tested. No real RESOLVE labels, held-out predictions or training were used. I did not measure Jetson speed or check another bootstrap seed.

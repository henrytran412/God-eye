# T1: both LiDARs instead of one

**T1 misses its pass mark.** With both LiDARs, strict 3D for cars rises from 27.45 to 35.55 (+8.1). The gain stays positive without any single vehicle, but its 95% interval is above zero only with 2 s time blocks, not with 5 or 10 s.

**BEV does improve.** It rises from 49.36 to 60.57 (+11.2), above zero at all three block lengths. Without the north-only rule explained below, it is above zero at 2 and 5 s only. Centre distance does not change measurably. The north LiDAR alone shows no gain.

**The unchanged detector finds more cars with both LiDARs, but its boxes stay poor.** Centre distance goes from 7.38 to 15.73, strict 3D from 1.89 to 1.45 (not shown).

These are development results on frames 540-2159, scored once per version on 31 December 2026. Frames 0-539 were not used.

## What was fixed before the run

The pass mark was written into the job file, which started at 13:14. The first score was made at 13:29.

> PASS for both or north: strict 3D (cars only, fixed scoring) above south with the 95% interval above zero at 2, 5 and 10 s and without any single vehicle, and BEV and centre distance not shown worse.

Nothing else changed in the final offline version: same 2D detections, same road map, same settings. Only the background model was rebuilt from the same points that the version uses.

**Control.** The same code with the south LiDAR only gave the December boxes of `k01_no_seeds` exactly: 14,918 boxes, no difference in any field.

## Scores

Cars only, 0 to 100, higher is better. "Found" is the share of labelled cars found within 2 m with one false alarm allowed per frame.

| | Strict 3D | BEV | Centre distance | Found |
|---|---:|---:|---:|---:|
| South LiDAR, `k01_no_seeds` (reference) | 27.45 | 49.36 | 48.67 | 65.3 |
| North LiDAR, `t1_north` | 28.65 | 47.87 | 47.37 | 66.2 |
| **Both, `t1_both`** | **35.55** | **60.57** | **49.78** | **67.3** |

| | Strict 3D, day | Strict 3D, night | BEV, day | BEV, night | Found, day | Found, night |
|---|---:|---:|---:|---:|---:|---:|
| South | 22.84 | 54.60 | 47.47 | 57.38 | 71.7 | 35.3 |
| North | 25.68 | 55.84 | 46.88 | 59.86 | 72.7 | 35.3 |
| Both | 32.83 | 57.27 | 61.76 | 59.95 | 74.6 | 35.3 |

The second LiDAR finds no new night cars. That was expected: this version still takes every car from the camera.

The evaluator drops boxes that score 0.45 or less. Without that cut, strict 3D is 28.71 (south), 29.07 (north) and 35.15 (both).

### Both LiDARs against the south one

| | Change | 2 s blocks | 5 s blocks | 10 s blocks |
|---|---:|---|---|---|
| Strict 3D | +8.11 | **+1.65 to +12.22** | -0.48 to +14.66 | -2.15 to +16.85 |
| BEV | +11.21 | **+5.99 to +17.00** | **+4.03 to +19.90** | **+2.47 to +22.61** |
| Centre distance | +1.11 | -0.67 to +2.81 | -1.11 to +3.30 | -1.55 to +3.59 |
| *Without the north-only rule:* | | | | |
| Strict 3D | +6.99 | **+0.41 to +11.31** | -1.86 to +13.91 | -3.78 to +16.13 |
| BEV | +8.60 | **+2.87 to +14.99** | **+0.35 to +18.10** | -1.79 to +20.99 |
| Centre distance | +0.54 | -2.32 to +3.22 | -3.34 to +4.50 | -3.92 to +5.18 |

Bold: above zero. Without any one of the 68 vehicles, the strict 3D change stays between +2.39 and +9.28 (without the rule +1.05 and +8.63), and the BEV change between +8.8 and +13.4 (+5.5 and +11.1). For strict 3D the same day car matters most in both cases.

### North LiDAR alone against the south one

| | Change | 2 s blocks | 5 s blocks | 10 s blocks |
|---|---:|---|---|---|
| Strict 3D | +1.21 | -4.88 to +7.02 | -7.09 to +10.10 | -8.42 to +12.78 |
| BEV | -1.49 | -8.55 to +6.82 | -11.71 to +10.82 | -14.42 to +14.18 |
| Centre distance | -1.30 | -3.19 to +0.82 | -3.63 to +1.36 | -3.78 to +1.58 |
| *Without the north-only rule:* | | | | |
| Strict 3D | +0.17 | -5.81 to +5.77 | -8.02 to +8.78 | -9.48 to +11.34 |
| BEV | -2.77 | -9.19 to +4.79 | -11.93 to +8.34 | -14.30 to +11.62 |
| Centre distance | -1.96 | -4.57 to +0.68 | -5.42 to +1.73 | -5.87 to +2.58 |

Nothing is shown. Without any one vehicle, the strict 3D change goes from -2.71 to +2.66 (without the rule -3.89 to +1.85).

## The unchanged detector with both LiDARs

Was part of the original detector's failure our choice of LiDAR? Its weights and settings stay as they are; it only gets the points of both LiDARs. The control with the south LiDAR gave its stored boxes exactly (8,665 boxes).

| | Strict 3D | BEV | Centre distance | Found |
|---|---:|---:|---:|---:|
| South LiDAR | 1.89 | 4.35 | 7.38 | 22.9 |
| Both LiDARs | 1.45 | 6.46 | 15.73 | 35.4 |
| North LiDAR alone | 0.45 | 1.98 | 11.04 | 29.6 |

| Change with both LiDARs | | 2 s blocks | 5 s blocks | 10 s blocks |
|---|---:|---|---|---|
| Strict 3D | -0.44 | -1.02 to +0.28 | -1.50 to +0.35 | -1.85 to +0.42 |
| BEV | +2.11 | **+0.51 to +2.91** | **+0.30 to +3.33** | -0.01 to +3.99 |
| Centre distance | +8.35 | **+6.99 to +9.92** | **+6.45 to +10.44** | **+6.00 to +11.08** |

So the missing LiDAR explains part of the missed cars, but not the poor boxes. Without the north-only rule the picture is the same: strict 3D 1.88 to 1.41 (not shown), centre distance 6.45 to 13.79 (above zero at all three), BEV 3.77 to 5.62. That last change sits right on the line at 10 s: its lower end is +0.00 with 10,000 draws per seed and was -0.05 in a first run with 3,000. Please read it as not shown.

| Change with the north LiDAR alone | | 2 s blocks | 5 s blocks | 10 s blocks |
|---|---:|---|---|---|
| Strict 3D | -1.45 | **-2.90 to -0.69** | **-3.48 to -0.35** | **-4.13 to -0.13** |
| BEV | -2.37 | **-4.47 to -0.73** | **-5.15 to -0.27** | -6.19 to +0.67 |
| Centre distance | +3.67 | **+2.17 to +5.19** | **+1.77 to +5.57** | **+1.58 to +6.10** |

With the north LiDAR alone the detector finds more cars near the right place, but its boxes do not get better. The strict 3D loss depends on one car: without s03:4da7 it turns into +0.25. So the loss itself is not proven, but no LiDAR choice brings strict 3D back: it is 1.9 at best. Without the north-only rule the changes are -1.44, -2.04 and +3.11, with the same signs at every block length. The first run was killed at frame 641 of 1,620 (exit code 137). These numbers come from the complete second run.

## Alignment of the two LiDARs

`align_lidars.py` fits north to south from the still background, without labels. Half of the sampled sweeps fit the transform, the other half test it. The numbers are median gaps in cm along the surface normal. Matches up to 1.5 m count, so poor places show.

| Day recording (s03) | Shipped calibration | Fitted | Points |
|---|---:|---:|---:|
| Road, 0-20 m | 37.9 | 3.9 | 43 |
| Walls, 0-20 m | 35.9 | 12.4 | 40 |
| Road, 20-40 m | 49.4 | 2.5 | 2,375 |
| Walls, 20-40 m | 32.5 | 3.7 | 174 |
| Road, 40-60 m | 58.7 | 2.8 | 133 |

T1 uses the transform of s03 for all recordings. On s04, recorded on another day at night, it leaves these gaps:

| s03's transform on the night recording (s04) | Gap | Points |
|---|---:|---:|
| Walls, 0-20 m | 17.4 | 64 |
| Road, 20-40 m | 3.6 | 204 |
| Walls, 20-40 m | 1.7 | 59 |
| Walls, 40-60 m | 6.6 | 16 |

- **Met:** the plan asked for still surfaces to agree within 10 cm. That holds from 20 m on. It does not hold for the few wall points closer than 20 m.
- **Not verified:** sideways errors beyond 40 m. Only walls can show them, and there are too few.
- The transform fitted on s04 alone differs from the one of s03 by 0.29 degrees, or 11.2 cm at 40 m. It has fewer still points and is not used.

## Time between the two LiDARs

Each south sweep gets the north sweep nearest in time. The two do not turn together, and T1 does not correct for moving cars.

| Recording | Frames | Median | 95% | Largest | North sweeps used twice |
|---|---:|---:|---:|---:|---:|
| s02 (from frame 540) | 24 | 11.6 ms | 18.8 ms | 27.0 ms | 2 |
| s03, day | 1,033 | 3.7 ms | 11.9 ms | 96.5 ms | 5 |
| s04, night | 563 | 21.0 ms | 74.8 ms | 90.0 ms | 43 |

What this does to the cars, from the speed of the label centres (a diagnosis with development labels):

| | Car sightings | Slower than 0.5 m/s | Faster than 5 m/s | Shift, median | Shift, 95% | Shift over 0.2 m |
|---|---:|---:|---:|---:|---:|---:|
| Day | 4,451 | 52% | 35% | 0.00 m | 0.08 m | 0% |
| Night | 1,009 | 51% | 21% | 0.01 m | 0.26 m | 10% |

So the blur is real but small. It touches about one night sighting in ten. An earlier statement, "28 ms at 95%", mixed all recordings and hid the night.

## The fixed scoring

Two things changed on 31 December, for every version alike. The code is in [`code/edge/evaluate_checked/`](../../code/edge/evaluate_checked/README.md). With both switched off it returns the December numbers, for example 23.26 / 38.16 / 42.50 for `k01_no_seeds`.

1. **Cars only.** Trucks and buses no longer count as cars.
2. **The north-only rule.** Our labels come from the south LiDAR's files. Another 1,357 car sightings inside the camera's picture are labelled only for the north LiDAR. They now count neither for nor against. A north label is "north-only" if no south label is within 2.5 m of it, matched one to one.

### Review by a second agent, and the answers

A Codex agent that had not written the code reviewed it and called the 27.45 to 35.55 rise provisional.

| Finding | Answer |
|---|---|
| The north-only rule favours versions that use the north LiDAR | **True.** It adds 1.0 point of strict 3D to the south version and 2.1 to both LiDARs. That is why every comparison above is shown with and without the rule. The verdict on strict 3D is the same |
| A north-only label could take a box that belongs to a normal car, and the order of the labels could matter | Possible in a made-up case, but it does not happen here. In strict 3D and BEV no excused box overlaps a normal car by half; the largest overlap is 0.24. With the labels in reverse order, strict 3D and BEV of all three versions are the same to two decimals |
| Centre distance can excuse a false alarm close to a normal car | It happens for 9 of the 740 boxes excused in `t1_both`, 5 in `t1_north` and 4 in `k01_no_seeds`. Close means within 1.5 m. Counting them as false alarms changes centre distance by 0.023 at most |
| A car box on a truck is not punished | True, and the same for every version. The number of such boxes is not reported yet |
| "2-4 cm" says little, because the test left out poor matches | True. The table above now counts matches up to 1.5 m |
| "28 ms" hides the night | True. The gaps are now given per recording |
| "Without any single vehicle" covers strict 3D only | It was done for strict 3D and BEV (above), not for centre distance |

## What this means

- By the plan's rule T1 is not a proven strict 3D gain, so it must not be reported as one. Its size depends strongly on single cars: without one day car it is +2.4 instead of +8.1.
- The BEV gain says that the second LiDAR gives better footprints. It is shown with the north-only rule and at 2 and 5 s without it.
- The switch `LIDARS=both` stays off by default.

## Cars with two label IDs

Seven cars change their label ID while they are in view, six by day and one at night (found later on 31 December). `same_car.py` joins two IDs if the second starts within 1 s, has the same size to the millimetre and stands where the first car would be. `compare_fixed.py` now leaves out the whole car, so there are 68 scored vehicles instead of 71. The ranges above do not change: +2.39 to +9.28 with the north-only rule.

At night there are **nine cars, not ten**. One waiting car is 311 of the 1,009 night sightings, so "found at night" depends strongly on it.

## Not done or not checked

- No correction for the time between the two sweeps.
- The box overlaps, the label order and the car speeds above were computed once with small scripts that are not in this repository.
- No new threshold or setting was tried for two LiDARs.
- Sideways alignment beyond 40 m, see above.
- The reason why the change in strict 3D depends so much on single cars was not studied here.

## Run it again

```bash
python code/edge/align_lidars.py raw/dataset/TUMTraf north_to_south.json
python code/edge/north_points.py raw/dataset/TUMTraf north_to_south.json north/
# on the Jetson, in the container: LIDARS is south, north or both
FINAL_DEV=1 LIDARS=both NORTH=<north/> CFG=... PRED=... OUT=t1_both.pkl bash final.sh
python3 eval_repair.py <config> <weights> --lidars both --north <north/> --skip-eval --out det_both.pkl
# on the laptop, see code/edge/evaluate_checked/README.md
python compare_fixed.py t1_both k01_no_seeds
```

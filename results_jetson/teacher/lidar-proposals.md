# Cars proposed by the LiDAR (T3), and where the final version loses points

31 December 2026. Development recordings only: s03 (day) and s04 (rainy night). Frames 0-539 stayed closed. Nothing was trained.

**T3 fails its gate, so it was not scored.** The gate asks for at least 80% of inserted cars found, with at most 0.10 false groups per sweep, by day and by night.

| | Found, day | Found, night | False groups per sweep, day | False groups per sweep, night |
|---|---:|---:|---:|---:|
| Needed | 80% | 80% | 0.10 | 0.10 |
| **T3** | **79.7%** (fail) | **52.9%** (fail) | 0.045 | 0.067 |
| Old LiDAR seeds, same cars | 49.3% | 17.3% | 0.555 | 4.872 |

- The day misses the mark by 0.3 points: 3,097 of 3,888 car sweeps. The likely range is wide, 64% to 92%, because the test has only 30 cars. By night it is 37% to 67%, clearly too low.
- T3 is much better than the old LiDAR seeds: +30 points by day and +36 by night, with far fewer false groups. The plan asked for +10 over them.

## Part 1: what costs most now?

**Missed cars, mostly at night.** Each row takes one thing from the labels and scores again (strict 3D, cars only, fixed scoring). This is a diagnosis, not a method, and it set no constant of T3.

| Taken from the label | k01_no_seeds, all | Day | Night | Gain, all (95%, 10 s blocks) | t1_both, all | Gain, all |
|---|---:|---:|---:|---|---:|---:|
| Nothing | 27.45 | 22.84 | 54.60 | | 35.55 | |
| Centre along the ray | 32.04 | 27.77 | 54.66 | +4.6 (-0.5 to +9.1) | 35.04 | -0.5 |
| Centre across | 36.63 | 32.85 | 54.63 | +9.2 (+5.4 to +12.5) | 41.35 | +5.8 |
| Height of the bottom | 40.92 | 37.25 | 57.31 | +13.5 (+5.8 to +20.0) | 49.30 | +13.7 |
| Size | 33.39 | 30.07 | 54.57 | +5.9 (+2.6 to +9.5) | 42.87 | +7.3 |
| Heading | 29.57 | 25.17 | 54.62 | +2.1 (+0.1 to +5.2) | 35.85 | +0.3 |
| Score order | 41.97 | 41.83 | 54.86 | +14.5 (+9.3 to +20.1) | 49.98 | +14.4 |
| **Missed cars added** | **47.75** | 37.52 | **97.25** | **+20.3** (+15.2 to +24.7) | **52.86** | **+17.3** |
| False alarms removed | 28.78 | 24.47 | 54.70 | +1.3 (+0.4 to +2.3) | 37.46 | +1.9 |

- t1_both is the final version with both LiDARs.
- By day no single thing dominates. All five box fields together give +46.7 there.
- One night car carries the night score. Without it the night is 15.1 instead of 54.6.
- An added car gets the median score of the matched boxes. With the lowest score that still counts, the overall gain is +12.7, below score order and bottom height. The answer for the night does not change.
- Added cars are perfect boxes and the score order uses the true overlap. A real method cannot reach these numbers.

## Part 2: how T3 works

1. **Empty road, beam by beam.** Each LiDAR has 64 rings and 2,048 directions. A distance is background if the beam reads it in most 5-second blocks, not counting blocks in which something nearer was in the way.
2. **Compare with the other recording.** The mast did not move in the 19 days between them. A surface that is only here, with clear sight beyond it there, is an object. This keeps cars that wait for a long time.
3. **Groups.** Nearer returns, 0.25 to 3 m above the road, are grouped per LiDAR. Groups of the two LiDARs that touch are then joined.
4. **Checks.** A group must be near a path that unlabelled traffic drove, appear in 3 of 5 sweeps, and reach a minimum width over its track.

The idea of learning the background per beam comes from [this paper](https://arxiv.org/html/2608.14868) ([code, MIT](https://github.com/HighwayScene/roadside-lidar-background-subtraction)). The code here is our own and uses a simpler background rule. T3 uses the whole recording, so it is an offline method.

## How the gate was made

No target label was read by the gate.

- **Empty scenes.** The two whole recordings, with real road users taken out and the gaps filled from the same beam at another time. Rain, leaves and anything that could not be proven to be a road user stayed in.
- **Inserted cars.** 1,741 clearly seen cars from the DAIR training set, turned and placed on paths of real traffic. Half drive, half wait 10 to 50 s. Half stand across the picture's edge. Beams that pass through the car lose what lies behind it.
- **Sparse returns.** Each car is thinned to the number of returns that unlabelled traffic has at the same distance in the same recording.
- **Found** means: in a sweep with 5 or more visible returns, one confirmed group holds at least 3 of them, and most of the group belongs to the car.
- **Tuning and reading are apart.** Settings were chosen on half of the cars. The gate was read once on the other half, with new positions. A repeat with the tidied code gave identical numbers.

### Decided beforehand, and what changed later

The pass mark never changed. These parts of the test did, all before the gate was read:

1. After the first false groups were seen, on trees and verges, the driving-area check was added. Camera pictures at 12 places were looked at for this.
2. Thinning by real return counts replaced one drop rate. This made the test harder.
3. Vehicles that provably drove up and stopped were also taken out of the empty scenes. Two objects that could not be proven stayed in.
4. **Returns outside the picture are kept, and false groups count in the whole area.** The lead decided this after a diagnosis of missed night cars. **It was found through development labels.** With the picture only, the tuning cars gave 84% by day and 78.5% by night, but with other cars and an easier way of grouping, so the numbers cannot be compared directly.
5. Day and night got their own track limits, both set on inserted cars.

23 settings were tried on tuning cars: 16 with the picture only and 7 with the whole area. No whole-area setting passed at night, so the night result was expected.

## Why it fails

| Share of night car sweeps | In a group | Confirmed | After the track limits |
|---|---:|---:|---:|
| All | 78% | 71% | 53% |
| 5-9 returns (half of all) | 61% | 52% | 30% |
| 10-19 returns | 95% | 90% | 73% |
| 20 or more returns | 100% | 99% | 90% |

- **Too few returns.** The background step works. A car with 5 to 9 returns, spread over two LiDARs, often does not form a group.
- **Too much clutter at night.** Without track limits there are 6.7 false groups per sweep. The limits that remove them also remove a quarter of the cars that were already found.
- **Loose limits would not save it.** With no track limit at all, the night reaches only 71%.
- By day the loss is also in cars with 5 to 9 returns: 41% found, against 90% with 10 to 19 and 98% with 20 or more.
- Cars that wait through the whole recording are mostly lost: 31% found by day, 23% by night. They were not part of the pass mark.

## Read with care

- **Some night "false" groups may be real cars.** Two long-lasting objects stand on a lane 41 to 50 m ahead and 6 to 9 m left. The later label diagnosis places three waiting cars near there. They counted as false, which pushed the night limits up. This does not change the result, because the night fails without limits too.
- The return counts used for thinning include cyclists and broken pieces of cars. This makes the test harder than reality.
- Returns are thinned at random. A real sparse car may lose its returns in patches.
- The empty scenes hold no traffic. False groups between real cars were not measured.

## Not checked

- Any score on the real recordings. T3 has no effect on strict 3D, BEV or night recall on record.
- Fitting boxes to the groups, and joining them with the final version.
- Speed on the Jetson.
- The published method itself on our data.

## What follows

By the rule in the [plan](../../notes/PLAN_TO_FEB_2027.md), T3 is dropped as it stands. The settings should not be adjusted to win the missing 0.3 points by day. If it is tried again, it needs a new gate written first. The most useful change would be to collect the returns of things that stand still over many sweeps, because sparse waiting cars are where it loses most.

Code: `code/edge/jetson_patches/exp/t3/` and `code/edge/jetson_patches/exp/pc_tools/budget_fixed.py`.

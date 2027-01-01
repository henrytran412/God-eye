# Keep a found car until the beams say it has left

31 December 2026. Suggestion 3 of [What to test next](suggestions.md), prepared up to its check.

**The check failed at night, so the step is not used.** By day it passes all parts. At night it still sees a car in 24.5% of the sweeps after the car has left; at most 5% is allowed. No target label was read and no TUMTraf score was computed, not even as a diagnosis.

**Why:** fixed objects beside the lane, such as a mast, stop beams just like a car. By day the dry road behind them sends enough beams back to show that the place is empty. At night the wet road is silent, so nothing speaks against a car. The step does not know what always stands there.

## Results

The rule, all constants and the pass marks were written down before the program existed. The check was read once: 12 scenes, 120 inserted cars, 102 of them long enough for a deleted stretch.

| Check | Allowed | Offline, day | Offline, night | Live, day | Live, night |
|---|---|---:|---:|---:|---:|
| 1. Deleted sweeps with a hit that come back within 1 m | at least 80% | 89.6% | 81.0% | 81.6% | **71.0%** |
| 2. Track moved one lane aside is kept | at most 5% | 4.4% | 2.4% | 4.4% | 2.4% |
| 3a. Box in the 2 s after the car has left | at most 5% | 2.3% | **24.5%** | 2.3% | **24.5%** |
| 3b. Second box on the next car, which was found | 0 | 0 | 0 | 0 | 0 |
| Result | | pass | **fail** | pass | **fail** |

Day and night both had to pass, so the step fails offline and live.

Check 1 in parts (offline):

| | Day | Night |
|---|---:|---:|
| Standing cars, lost until they leave | 99.8% | 95.9% |
| Driving cars, lost for 1 to 3 s and found again | 75.3% | 60.6% |

3c, no pass mark: the next car stops at once, up to 1.5 m further forward or back, and is not found. The step keeps the first car's box in 65% (day) and 63% (night) of the sweeps, 0.5 to 0.6 m off in the median.

## Where the false "car" comes from

Looked at afterwards, in the empty scenes and the raw sweeps, without labels:

- Of 30 night places, 17 look occupied in more than 5% of the sweeps although nobody stands there. Six look occupied almost always. All six lie around one spot, 30 m ahead and 3 m to the left.
- Something fixed stands there in both recordings. Its returns reach 5.5 m above the road, so it is most likely a mast, and not a car. By day 48 beams stop and 56 pass, which means "empty". At night 65 stop and only 37 pass, which means "car".
- The next places, 55 m ahead and 20 m to the right, have about 3 stopped beams, none that pass and 115 silent ones. The returns lie 0.7 to 1.3 m above the road, also in both recordings.

**My earlier numbers were too kind.** In the diagnosis behind suggestion 3, empty places looked like a car in only 0.8% of the night looks. Those places were ones where a labelled car had stood, and looks without any returning beam were left out. This check uses many more places along the traffic paths.

## A flaw in my check

In T3's scenes every second car waits, and I also gave every second car a deleted end instead of a gap. Both alternate in the same order. So all standing cars lost their end and all driving cars got a gap. **Driving cars that are lost for good, and standing cars with a gap, were never tested.** Driving cars do worse, so check 1 would probably have been lower with both. I saw this only in the results. It does not change the outcome.

## What could follow

Not done, because a changed rule needs new pass marks and a new check first:

1. **Count a beam only if it ends nearer than it usually does.** T3's background model knows the usual distance of every beam (`exp/t3/groups.py: background`). A mast would then no longer count as a hit. This attacks the cause directly.
2. Give gaps and ends to standing and driving cars at random.
3. Use the step for standing cars only. Driving cars come back too seldom, above all live at night (37%).

My view: worth one more try only if the second camera and the detector proposals still lose many standing cars. Both look for the same cars.

## The step, as tested

1. Car boxes are linked by the final version's own tracker. A car is found once its track has 5 detections.
2. Where it is not found, look at its last smoothed place (slower than 2 m/s), or move on at constant speed along the path of unlabelled traffic (within 3.5 m and 45 degrees). Offline forwards and backwards, live forwards only.
3. Count beams of both LiDARs with `beam_test.py`. More stopped than passed: still there. More passed: it has left, stop. Otherwise unknown, for at most 1 s and without a box.
4. Stop where another car box lies within 2 m.
5. The added box gets the track's size, the last or the path's heading, and the track's score times 0.7. It must touch the picture.

Test detections are the inserted places with 0.16 m jitter along and 0.13 m across the car. That is how far our own single-sweep boxes scatter around their tracks.

## Not checked

- Anything on the real recordings. The step has no effect on any score on record.
- Inserted cars let no beam pass, real ones sometimes do. So check 1 is easier than reality.
- 60 cars per recording, 30 waiting places each, all at one intersection.

Code: `code/edge/jetson_patches/lidar_det/hold.py` and `hold_check.py`. The check needs the T3 code of branch `henrytran412/lidar-proposals` and its prepared scenes.

# What still costs strict 3D, and a score that says how well a box fits

31 December 2026. Development frames 540-2159. Nothing was trained.

**The new score failed on our junction (version 9), although it passed its check on DAIR clearly.** Strict 3D falls from 35.70 to 32.96, and this is shown with 2 and 5 s blocks. It is neither proven nor adopted. `fit_score.py` stays off.

**Cars cut off by the picture's edge (technique T6) were not built.** Perfect places for all of them would bring only 2.2 points.

**The idea came from development labels.** They showed that the order of the boxes costs most in strict 3D. So this was never a blind test.

## Version 9: the one scored run

Base: T4b. Only the scores of cars change, no box moves and none is added. Checked before the score: 1,620 of 1,620 sweeps have the same boxes.

| Version 9 minus T4b | T4b | Version 9 | Change | 2 s blocks | 5 s blocks | 10 s blocks |
|---|---:|---:|---:|---|---|---|
| **Strict 3D** | 35.70 | 32.96 | **-2.74** | **-4.45 to -0.63** | **-4.93 to -0.11** | -5.24 to +0.29 |
| BEV | 62.86 | 62.83 | -0.03 | -2.16 to +2.69 | -2.54 to +3.01 | -3.01 to +3.26 |
| Centre distance | 55.76 | 56.64 | +0.87 | -0.26 to +2.14 | -0.57 to +2.42 | -0.68 to +2.62 |
| *Without excused cars:* strict 3D | 33.60 | 29.39 | **-4.21** | **-5.87 to -2.03** | **-6.30 to -1.40** | **-6.45 to -0.87** |
| BEV | 56.34 | 54.99 | -1.36 | -3.00 to +1.32 | -3.22 to +1.69 | -3.32 to +1.91 |
| Centre distance | 48.65 | 48.41 | -0.24 | -1.21 to +0.82 | -1.54 to +1.07 | -1.65 to +1.28 |

| | T4b | Version 9 |
|---|---:|---:|
| Night cars found, one limit for day and night | 65.8 | 66.3 |
| Night alone: strict 3D / BEV / centre distance | 54.5 / 66.4 / 58.2 | 54.6 / 66.5 / 58.7 |
| Common evaluator without the 0.45 cut, with excused cars: strict 3D / BEV | 30.1 / 52.7 | 28.9 / 53.8 |
| Strict 3D with the labels on the measured road (descriptive) | 44.9 | 44.4 |

Without any one real car, the change in strict 3D lies between -3.64 and +1.07. At night almost nothing changes, as expected.

**Both marks were written before the score.** *Proven:* strict 3D above zero at 2, 5 and 10 s and without any one car, BEV and centre distance not shown worse, both scorings. *Adopted:* DAIR check passed, strict 3D higher in both scorings and above zero with 2 s blocks, nothing else shown worse, night cars found at most 1 point lower. Strict 3D misses both.

## The idea, and the check it passed

The final version scores a box confidence x sqrt(overlap with the 2D box) x points. Two label-free changes were tried:

- **A. Overlap without the hidden part.** Leave out what something nearer hides. Idea: the occlusion map in *Segment, Lift and Fit*, [arXiv 2407.11382](https://arxiv.org/abs/2407.11382).
- **B. Beams that pass.** A laser beam that crosses the box and returns from behind it speaks against the box. Multiply the score by the share of beams that do not pass. Idea: Hu et al., CVPR 2020, [arXiv 1912.04986](https://arxiv.org/abs/1912.04986), section 3.2.

Everything was built on 800 DAIR training frames. Then the code was frozen and 600 validation frames were read once. An AUC of 0.5 is chance and 1 a perfect order. The AUC is weighted so that 25% of the boxes are half-hidden, as on our own unlabelled day sweeps (DAIR has 11%).

| 600 DAIR validation frames, 4,420 boxes, 83% right | Present score | New | Change | Needed |
|---|---:|---:|---|---|
| A, weighted | 0.789 | 0.785 | -0.004 (-0.007 to -0.001) | +0.02: **fail** |
| **B, weighted** | 0.789 | **0.872** | **+0.084** (+0.071 to +0.097) | +0.02: **pass** |
| B, as it is | 0.761 | 0.842 | +0.081 | for information |

A was my first choice. On DAIR half-hidden boxes really are worse (59% right against 85%, training frames), so the low overlap is deserved there.

## Why DAIR and our junction disagree

Looked at after the score, with labels:

| Share of beams that do not pass | Right boxes | Wrong boxes |
|---|---:|---:|
| DAIR, single sweeps | 0.93 | 0.71 |
| Our junction by day, beside a counted car, labels on the road, mean over the track | 0.90 | 0.87 |

- **Wrong boxes here are a different kind.** On DAIR many beams pass through them. Here they stand on their car and miss the 0.5 overlap by a little, often in height or size. Beams hardly see that.
- **One waiting car decides most of it.** c68d has 398 day boxes, 84% of them right, and ranked near the top. A quarter of the beams pass it, so it falls. Without this car strict 3D would go from 29.19 to 30.26. Without any other of the five biggest cars it still falls.
- **It is not the evaluator's cut.** 15% of the day boxes drop below 0.45. But without the cut strict 3D still falls by 2.1, and by 1.9 with exactly the same boxes passing.
- **It is not only the labels.** Against the shipped labels the factor points the wrong way (AUC 0.39), because one car's label floats and its well-fitting boxes count as wrong. With the labels on the road it helps a little (0.61 to 0.67), but strict 3D does not rise there either.

**What we learn about the check itself.** The DAIR check has now let one idea through that fails here, and it stopped the vote. It measures single sweeps, and its wrong boxes differ from ours. A pass on DAIR is not enough to expect a gain.

## The diagnosis before it

**Strict 3D of T4b if one thing came from the label:**

| | All | Day | Night |
|---|---:|---:|---:|
| Now | 35.7 | 33.7 | 54.5 |
| Order of the boxes | +16.8 | +16.3 | +5.5 |
| Height of the bottom | +14.8 | +17.2 | +8.8 |
| Missed cars | +13.0 | +9.5 | +30.5 |
| Size | +7.4 | +9.2 | -0.1 |
| Across the ray | +6.2 | +7.6 | +0.8 |
| False alarms | +2.4 | +2.3 | +0.1 |

**Cars at the picture's edge.** By day 444 of the 1,790 sightings at the edge count in strict 3D. 91% of them are found and 98% of their boxes have a good footprint. Perfect place and heading for all cars at the edge: +2.2. Perfect size: +0.3. The limit for building T6 was about 3.

**Much of the rest is doubtful labels.** With provable label faults set aside, perfect places would bring +17.8, but +15.4 of that comes from cars whose label ends 0.4 m or more away from the laser returns. Where label and returns agree, it is +3.9.

**Five waiting cars hold 61% of the counted day sightings.** A new order needs about 7 points in strict 3D to be shown with 10 s blocks here (from the block draws of the vote, which re-ranked the same boxes).

## My recommendation

Stop working on the order of the boxes at this junction. Three ideas have failed (the vote, A and B), and the data could hardly prove a real gain. The second intersection, with other cars, is the place to ask again.

## Not checked

- Version 9 with the live option.
- The factor without averaging over the track, or only for boxes with many beams. Trying that now would be tuning on the score.
- B on the second intersection. The code runs there unchanged if the places of the LiDARs are given.
- The splits by car and by label are single numbers without intervals.

## Files

`code/edge/jetson_patches/lidar_det/`: `fit_score.py` (both scores, off by default, self-check), `fit_score_dump.py` and `fit_score_check.py` (the DAIR check; running it again gave the same output).

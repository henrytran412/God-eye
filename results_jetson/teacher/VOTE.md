# The vote: a LiDAR detector ranks our boxes

**The vote failed its check on source data, so it was not scored officially.** On DAIR-V2X-I it had to order our boxes better by at least 0.03 AUC. It changed the AUC by +0.003 (95% interval -0.009 to +0.014). The rule written before the check says: stop and report.

**The idea.** The published DAIR PointPillars from [T4](T4_LIDAR_DETECTOR.md) finds the right cars but places them badly. So it only votes on the *order* of our boxes. A box that it also sees gets a higher score. Nothing moves and nothing is added.

**A score on the target already existed.** Before this test, another agent had measured the same idea as a diagnosis, with development labels:

| Diagnosis, not an official result | `t1_both` | With the vote |
|---|---:|---:|
| BEV | 60.57 | 68.45 |
| Centre distance | 49.78 | 53.76 |
| Strict 3D | 35.55 | 35.20 |

These numbers must not be quoted as a result of the method. The source check does not support them, and they were known before the check was written. The planned run would have been version 4 of at most 12. It did not take place.

## The rule, written on 31 December 2026 at 14:52, before the check ran

- **Base:** `t1_both`. Detector boxes from both LiDARs exactly as in T4: DAIR score map, boxes over 5.00 m left out, the final version's tracker with its defaults.
- **Match:** one to one within 2 m, strongest detector car first. A detector car on one of our trucks or buses does not vote. The diagnosis did not have this last step.
- **Vote:** a matched box gets the score 1 - (1-a)(1-b), the plain noisy-or rule. Position, size, heading and height stay. Without a match nothing changes, and detector cars without a partner are not added.
- **Check on DAIR, both needed:** the AUC of the voted score is at least 0.03 above ours, and votes taken from another frame bring nothing (mean change below 0.005).
- **Pass mark for the official run, with and without the north-only rule:** BEV and centre distance above zero at 2, 5 and 10 s blocks and without any one car; strict 3D not shown worse; views found with every car equal not lower.

```
7731f94396ff636d936870fe1139e81220733035b47b82761f95ddd71e94f79c  lidar_det/combine.py
95379b7cd5fd5a02727e761e45bc13ee42fd1f4ddcd94a17cd6661a4190856e1  lidar_det/vote_check.py
720cadca2693d8d5cc85813b5f6ce7d49e2fd366fce3a3f9aeb8fbfb079713c6  evaluate_checked/per_vehicle.py
```

## The check

600 DAIR validation frames, 4,420 boxes fitted by our own method, clouds thinned to the density of the target. 83.2% of the boxes are right, which means 3D IoU 0.5 with a car, one to one. An AUC of 0.5 is chance and 1 is a perfect order.

| | AUC, our score | AUC, with the vote | Change | Votes from another frame |
|---|---:|---:|---|---:|
| **Right in 3D (decides)** | 0.761 | 0.764 | **+0.003** (-0.009 to +0.014) | -0.018 |
| Good footprint, BEV IoU 0.5 (for information) | 0.741 | 0.738 | -0.003 (-0.017 to +0.009) | -0.024 |

- The first mark is missed: +0.003 instead of +0.03, and even the top of the interval is below 0.03.
- The second mark is met: wrong votes do harm, so the votes do carry information about the frame.

**Is the check itself right?** It was run twice with the same result. The matching and the AUC were then written again separately, and gave the same scores and the same AUC.

## Why it fails on DAIR

This was looked at after the check and changes nothing in the verdict.

| Our boxes on DAIR | Boxes | The detector votes for |
|---|---:|---:|
| Right | 3,677 | 77% |
| Wrong, but a labelled car is within 2 m | 610 | 54% |
| Wrong, no labelled car within 2 m | 133 | 7% |

The vote says whether there is a car, not whether our box fits it well. On DAIR 82% of our wrong boxes stand next to a real car, so the vote raises many of them too.

- For the question "is there a labelled car within 2 m?" the vote does help: AUC 0.803 to 0.883.
- Among boxes next to a car, it makes the order slightly worse: 0.746 to 0.733.

So the vote could still help where many of our boxes stand on no car at all. This check cannot show that for the target, and we do not know it without target labels.

## What this means

- The vote stays out of the final version.
- Changing the mark now would mean fitting the check to a score that is already known. A fair second try needs data on which nobody has seen the result, for example the second intersection, with a rule written first.
- `combine.py --score-only` stays off by default. Without it, `combine.py` works as in T4.

## Not done or not checked

- No official run, and no predictions with the vote were written for TUMTraf. That the boxes stay identical was tested on 2,000 made-up frames only.
- The check has no tracking, because DAIR's validation frames are not one recording. In the full method both sides are tracked.
- The detector was trained on DAIR, and its score map was fitted on the same validation frames. Both make the check easier to pass, not harder.
- By the diagnosis, our score orders boxes better on DAIR than on the target by day (AUC 0.74 against 0.58 for a good footprint). So there is less to gain on DAIR. The mark of 0.03 did not allow for that.
- `per_vehicle.py` was written for the official run. It was tested on the T1 comparison only. It was changed after the rule was written, so its hash above is the old one: a car whose label ID changes now counts as one car. No result on this page uses it.

## Run it again

```bash
# on the Jetson, in the container, from exp/weights
PYTHONPATH=<exp> python3 vote_check.py <V2XFusion>/configs/.../resnet34/default.yaml \
    --dets dair_real.pkl --source source_score.json --weights yolo11m.pt
```

`dair_real.pkl` comes from `detect.py --split val` and `source_score.json` from `source_score.py`, both in [`lidar_det/`](../../code/edge/jetson_patches/lidar_det). The check takes about three minutes.

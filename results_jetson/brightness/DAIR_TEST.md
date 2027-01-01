# Does LiDAR brightness alone break a ready-trained roadside detector?

**Status: rule and expectation, written on 1 January 2027 before anything was run.** Results go below the line at the end.

**Why.** At the second intersection (RESOLVE) the unchanged detector finds about three times as many sure cars once the brightness of the LiDAR points is brought to DAIR's level. At TUMTraf the same step changes nothing. Both are counts without labels. Here we change only the brightness, at the place where both detectors were trained. So we see what brightness alone can do, without any label of a target.

## What is run

- **Data:** 600 of DAIR-V2X-I's 5,042 training sweeps, evenly spaced, with DAIR's labels. No target sweep, no target label.
- **Detectors, unchanged:** V2XFusion (INT8, camera and LiDAR) and the published DAIR PointPillars (LiDAR only).
- **One change:** every brightness value is multiplied by a factor before the detector sees it. PointPillars then cuts at 255, as always.

| Factor | What has this level (median inside the picture, DAIR = 20) |
|---:|---|
| 0.4 | TUMTraf (8) |
| 1 | DAIR |
| 4 | between |
| 8.5 | RESOLVE, the LiDAR the unchanged detector uses (169) |
| 17 | RESOLVE, both LiDARs together (332) |

## How it is measured

- **The common evaluator:** strict 3D and centre distance, no confidence cut. Also shown: vehicles found with one false alarm per sweep, and sure boxes per sweep (above 0.45).
- **Vehicles:** DAIR's cars, vans, trucks and buses count as one class, for labels and boxes, up to 70 m.
- **Intervals:** 95%, 2,000 draws of blocks of 10 neighbouring sweeps, seed 11. Also the change for each mast alone.

## Words that are fixed now

- **Breaks:** the detector loses at least half of its score at factor 1, in strict 3D and in centre distance, and both intervals lie below zero.
- **Harmless:** both intervals lie within 5 points of zero.
- Anything else is **in between**, and is called that.

## What I expect

| | 0.4 | 4 | 8.5 | 17 |
|---|---|---|---|---|
| V2XFusion, centre distance | -1 to -4, harmless | -5 to -20 | about -35, breaks | -60 or more, breaks |
| PointPillars, centre distance | -1 to -4, harmless | -2 to -10 | -5 to -20 | -10 to -30, does not break |

PointPillars should suffer less, because the cut at 255 keeps its input in the range it knows.

## What follows from it, decided now

The prediction for both places is written and pushed right after this test, before any score with matched brightness is looked at:

- **V2XFusion breaks at 8.5:** at RESOLVE, matching the brightness is predicted to be shown better in both measures.
- **V2XFusion does not break at 8.5:** no gain is predicted there, and the count was misleading.
- **V2XFusion is harmless at 0.4:** at TUMTraf, matching is predicted to stay within 5 points of zero.
- **It is not harmless at 0.4:** the prediction for TUMTraf is a gain, of the size seen here.

## Limits, known before

- **Both detectors were trained on these sweeps.** Their scores are higher here than on new ones. Only the changes count.
- **A factor copies the level, not the shape.** RESOLVE's brightest tenth lies above 3,975 (one LiDAR), DAIR's times 17 above 1,666. And a raw signal fades with distance in its own way. So RESOLVE can be worse than factor 17 shows.
- **The prediction is not blind.** The counts at both places were known before this page was written.
- Only whether brightness can do it. Other causes stay open.

## Added after the rule was written

- On 1 January at 04:15 another agent (Scarlet) saw a partial score of the run with brightness times 2.5 on 540 development frames by accident, before the prediction, and told nobody the values. The author of this page does not know them and did not ask. The marks for RESOLVE (#37) were pushed at 04:02, before this.

---

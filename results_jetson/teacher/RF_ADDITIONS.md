# What does RF-DETR add to T4b?

**Stop before scoring.** Only 4 new night boxes on one track met the
point and confidence requirements. The rule set before inference required
at least 100 on at least two tracks. Even counting every new night box
would give only 21. We did not read target labels, measure recall or use
a scored version for this experiment.

## What we fixed before looking

The [DAIR screen](https://github.com/henrytran412/God-eye/pull/29) found
more cars on artificially darkened images. The question here was whether
RF-DETR could supply enough additional candidates on a real night recording
to justify comparing it with [T4b](T4B.md).

We used the original RF-DETR Medium engine (FP32, optimisation level 0,
TF32 off) for this entire check. The default-engine timing runs were
separate. We matched RF and YOLO false-alarm counts on 600 DAIR training
images pooled with their 600 dark copies. We interpolated one table between
YOLO confidence steps of 0.05. At 816 false alarms, raw RF confidence
0.447291 mapped to YOLO 0.30. We froze the table before target inference.
The camera job verified both the table and engine hashes before use.

We used only the first camera on development frames 540–2159. The offline
T1 fit used both LiDARs and the same calibration correction, sweep pooling,
background, geometric ranking and tracking as for YOLO. It received 7,419
proposals at mapped confidence 0.30 or higher. After pooling, 5,302 had
LiDAR fits and 2,117 used the ground plane. Tracking filled 139 gaps.

We kept every T4b prediction. We added an RF car only if its centre was in
range, its box touched the first image under the shipped calibration and
its centre was at least 2 m in the ground plane from **every** T4b car,
truck and bus, regardless of confidence. We checked every saved T4b box,
score and class against the original. We counted returns from the two
current sweeps inside each added box, over 0.25 m above its bottom, with
a 0.10 m margin at the sides and top.

## Additions without labels

Scores below refer to the final 3D tracks. A box is one prediction in one
frame. Multiple boxes can belong to the same vehicle. Day covers the s02
tail and s03 (1,057 frames). Night covers s04 (563 frames).

| Period | New boxes | Score > 0.45 | ≥5 points | Both | ≥5 points and score > 0.35 | Eligible boxes | Eligible tracks |
|---|---:|---:|---:|---:|---:|---:|---:|
| Day | 570 | 21 | 42 | 10 | 20 | 20 | 11 |
| Night | 21 | 8 | 8 | 4 | 4 | **4** | **1** |

We used the original RF tracks before excluding overlaps with T4b. A track
was ineligible if it spanned the first and last frames of the available
recording and stayed within 2 m of its initial centre throughout. Such
tracks might be clutter. One day track met this rule, contributing two
additions in the short s02 tail. None did at night. Allowing one second of
slack at each end gave the same counts.

| Period | Tracks with additions | Original duration in seconds, median / p90 / max | Original boxes per track, median / max | Additions per track, median / max |
|---|---:|---:|---:|---:|
| Day | 101 | 0.81 / 8.60 / 41.00 | 5 / 347 | 2 / 167 |
| Night | 6 | 0.19 / 3.70 / 6.09 | 2.5 / 61 | 2.5 / 8 |

Duration runs from the first to the last observation, so one observation
has zero duration. The one qualifying night track moved 33.78 m from its
starting position at its farthest point. Of its 61 boxes, eight were new
and four qualified. The other five tracks contributed no qualifying boxes.
Without labels we cannot tell whether any addition is a missed car, a
duplicate more than 2 m away or a false alarm.

The [reproduction guide](../../code/edge/jetson_patches/new_detector/README.md)
gives the software versions and commands. Four synthetic checks passed.
An independent recount of the saved per-box records gave the same gate
decision. No detector was trained. Held-out frames 0–539 stayed closed.

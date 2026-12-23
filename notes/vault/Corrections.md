---
title: Corrections
tags:
  - method
  - corrections
---

# Corrections

Claims this project made and then withdrew. Kept because each one changed a conclusion,
and because a reader of the older documents will otherwise trust them.

> [!bug] "Orientation is what breaks"
> The [[Proposal]] title, synopsis and four sections rest on it. Substituting perfect
> heading recovers **+0.06 AP**. Overturned by [[Component Attribution]].
> `docs/index.html` still carries this headline publicly.

> [!bug] "Only ~48% of target cars have LiDAR points"
> The correct figure is **89.4%** (median 21 points). The probe that produced 48% was
> testing footprints rotated 90 degrees. This matters: it means the fitter discards cars
> it could fit, which is a cheap remaining gain.

> [!bug] "Target cars are 1.70 m tall"
> Inferred from a ratio mid-session. The labelled median depends on the frames:
> **1.50 m** on the 540 calibration frames, **1.70 m** on the 1,620 scored frames,
> against about 1.40 m on the source. The effect of that difference on the 0.786x
> under-prediction has not been re-assessed.

> [!bug] "The point cloud ground sits ~1 m below the labels"
> Read off a z-histogram. Measured directly, points and labels agree vertically:
> **+0.01 m** on target, -0.10 m on source. The converter is not at fault.

> [!bug] "The 0.13 vs 0.79 gap is a scoping difference"
> It is precision: 0.13 is FP16, 0.79 is INT8, on the same frames. See [[Metrics]].

> [!bug] An oracle that scored *below* real YOLO
> The "perfect 2D box" oracle initially drew GT boxes rotated 90 degrees, so it looked
> worse than the real detector. A gate comparing both yaw conventions caught it
> (BEV@0.5 6.43 against 0.004).

> [!bug] "The v4 and v5 teacher rows are airtight"
> No target label is read when they run, but variants were compared using target
> labels on the same 1,620 frames that carry the headline: 2D refinement and
> `teacher` mode were kept, and road snapping dropped, with those scores available.
> The size clip ranges are hardcoded with no recorded origin. Both rows are
> development results until a held-out test is run. See [[Label-Free Teacher]].

> [!bug] "The source gains as much as the target from a lower operating point"
> True for Pedestrian and Cyclist only. From 0.45 to 0.20, Car goes 1.83 -> 2.30 on
> the target but 69.70 -> 69.65 on the source, so "zero domain-specific improvement"
> was too strong. The +0.47 is small, plateaus (2.20 at 0.10 and 0.01) and has no
> confidence interval: not a working repair. See [[Operating point]].

> [!bug] "The camera calibration is sound"
> The audit saw 100% of GT centres in front of the camera and 84.2% on the image, which
> cannot show a pixel-level error. The calibration shipped with TUMTraf is wrong for the
> scored recordings (night magnified about 6%, day LiDAR 8-18 px low). Correcting it does
> not recover the detector, so it does not explain the missed cars. See [[Calibration audit]].

> [!bug] "22.9% of target objects get a prediction within 2.5 m"
> 22.9 is nearby predictions per 100 labelled objects; the share of objects with one is **21.2%**.

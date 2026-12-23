---
title: Calibration audit
tags:
  - experiment
verdict: withdrawn
car_3d_05: null
---

# Calibration audit

> [!question] Why it was tried
> The camera is essential, so broken projection geometry would poison the fused features everywhere.

**Result — withdrawn.** 100% of GT centres project in front of the camera in both domains, which cannot show a pixel-level error, so 'sound' is withdrawn. The calibration shipped with TUMTraf is wrong for the scored recordings: night images are magnified about 6% (edges 50-60 px off) and by day LiDAR projects 8-18 px too low, both estimated without labels; the dataset also ships two different intrinsics for the camera. Correcting it does not recover the detector: Car 3D@0.5 1.83 -> 0.19, BEV@0.5 3.69 -> 0.94, CD-AP 6.45 -> 3.96, night 0.00 in 3D. Why it is worse by day is open. KITTI Car (3D, BEV) includes trucks and buses, about 30% of its labels; CD-AP counts cars only. The audit did reveal a **1.69x focal-length gap** (1293 vs 2183).

Part of [[Repair Attempts]]. Diagnosis in [[Component Attribution]].

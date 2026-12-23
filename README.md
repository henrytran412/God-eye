# God-eye

**A roadside 3D detector misses most cars at a new intersection.**

Undergraduate research, SJSU College of Engineering — Davidson Student Scholars,
AY2026–27. Faculty mentor: Prof. Kaikai Liu.

**📄 [Read the findings →](https://henrytran412.github.io/God-eye/)**

---

## The short version

A roadside 3D detector trained in Beijing misses most cars when evaluated unchanged at a
German intersection. On the 1,620 scored TUMTraf frames, **73.7% of labelled cars had no
prediction of any class within 2 m**, even when counting all INT8 predictions down to a
score of 0.10. Matched Car boxes carry moderate errors in heading, box height, width and
elevation at the same time. Together these errors push boxes below Car's strict IoU 0.5
threshold and bring the score close to zero.
[Car matching check](results_jetson/teacher/TEACHER.md#1-the-30-is-not-a-metric-artefact),
[component attribution](results_jetson/repair/ATTRIBUTION.md)

Why the detector misses cars remains open. The intensity test did not explain it. An earlier
audit reported the camera calibration as sound, but it could not see a pixel-level error: the
calibration shipped with TUMTraf is wrong for the recordings scored here. At night the images
are magnified by about 6% against the same calibration file, and by day LiDAR projects about 8
to 18 px too low ([method](https://github.com/henrytran412/God-eye/tree/245c440/results_jetson/teacher/exp/calibration)).
Correcting it does not recover the detector. On the 1,620-frame INT8 split, Car 3D AP at IoU
0.5 goes from 1.83 to 0.19, BEV AP from 3.69 to 0.94 and centre-distance AP from 6.45 to 3.96,
and night stays at 0.00 in 3D. Why it is worse by day is open.

The effect of the target's 1.69× wider lens remains untested. Thinning the source
LiDAR cost 5.12 points of moderate INT8 Car 3D AP at IoU 0.5, compared with the 67.87-point gap
between the 2,016-frame source validation set and the 1,620-frame target split.
[Attribution controls](results_jetson/repair/ATTRIBUTION.md)

| Car 3D AP at IoU 0.5, moderate | Precision | Frames | AP |
|---|---|---|---|
| DAIR-V2X-I validation | INT8 | 2,016 | **69.70** |
| TUMTraf, full set | FP16 | 2,160 | **0.13** |
| TUMTraf, full set | INT8 | 2,160 | **0.79** |
| TUMTraf, repair and teacher split | INT8 | 1,620 | **1.83** |

Among matched vehicles in the FP16 diagnostic, the share with heading error within ±5° fell
from **88% to 28%**, while the median signed error stayed at −0.2°. An earlier version of
this page named orientation as the cause. The ground-truth substitution test overturned it.
Perfect heading alone recovered just **0.06 points of moderate Car 3D AP at IoU 0.5** with
INT8 on all 2,160 target frames. [Heading measurement](results_jetson/tumtraf/CROSS_DATASET.md)

## Status

| | |
|---|---|
| Baseline reproduces published Car and Pedestrian results | ✅ within **0.04 points of 3D AP** of NVIDIA's table on the 2,016-frame DAIR-V2X-I validation set (INT8, Car IoU 0.5, Pedestrian IoU 0.25) |
| Edge latency measured | ✅ CUDA-BEVFusion, FP16 168.95 ms / INT8 118.88 ms |
| In-domain compression cost | ✅ **0.037 points of moderate Car 3D AP at IoU 0.5**, FP16 to INT8 on 2,016 DAIR-V2X-I validation frames |
| Cross-dataset evaluation | ✅ TUMTraf Intersection, 2,160 frames, FP16 and INT8 |
| Failure diagnosed | ✅ Missed cars account for most of the loss. Several box errors compound at strict IoU |
| Compression amplifies domain shift? | Open. Per-class effects differ in sign |

## What the measurements say

**1. The pipeline reproduces the published baseline.** V2XFusion INT8-PTQ on the 2,016-frame
DAIR-V2X-I validation split gives Car 3D AP of 82.08/69.70/69.75 at IoU 0.5, against
NVIDIA's 82.06/69.70/69.75 (easy, moderate and hard).

**2. Compression costs little in-domain.** On the same 2,016 validation frames, FP16 to
INT8 costs 0.037 points of moderate 3D AP for Car at IoU 0.5, and 0.518 for Pedestrian and
0.263 for Cyclist at IoU 0.25.

**3. Edge hardware cannot run it at full precision.** On an Orin Nano at 15 W, CUDA-BEVFusion
is 168.95 ms at FP16 and 118.88 ms at INT8 — **both miss the 100 ms / 10 Hz line**. The
stages with little speedup total **33.98 ms**, equivalent to 29% of the reported INT8 latency.

**4. The repair tests put recall first.** Even with perfect heading, size and centre for
every matched Car box, moderate Car 3D AP at IoU 0.5 reached only **14.10** with INT8 on
all 2,160 target frames. Across nine interventions, the only gain in moderate Car 3D AP at
IoU 0.5 on the 1,620-frame INT8 target split was **+0.47**, from lowering the evaluator's
score threshold from 0.45 to 0.20. On the 2,016-frame INT8 source validation set, Car fell
slightly while Pedestrian and Cyclist had larger gains than on the target. Target INT8
recalibration separately raised moderate Pedestrian 3D AP at IoU 0.25 from 43.11 to 47.34
on the same target split. [Repair results](results_jetson/repair/RESULTS.tsv)

**5. The compression question remains open.** The FP16-to-INT8 differences vary in sign
across classes. More calibration runs are needed to estimate their variability.
[`results_jetson/tumtraf/CROSS_DATASET.md`](results_jetson/tumtraf/CROSS_DATASET.md)

The label-free teacher runs beside unchanged INT8 V2XFusion and supplies the Car boxes for
scoring. On the 1,620-frame TUMTraf split used during development, preliminary Car
centre-distance AP went from **6.45 to 27.21**, and strict Car 3D AP at IoU 0.5 (moderate)
went from **1.83 to 1.95**. The two count different objects: 3D and BEV "Car" on these frames
includes trucks and buses (2,445 of 8,030 labels, about 30%), while centre-distance AP counts
cars only. A held-out test is still needed. [Teacher results](results_jetson/teacher/TEACHER.md)

Next, test whether fine-tuning the detection head with pseudo-labels improves recall and
strict box quality. A separate test will check whether the FP16 heading-error clusters near
+15° to +30° and −30° to −60° align with the source intersection's lane bearings.

## Repository map

```
docs/                     The published site (GitHub Pages serves this folder)
  index.html              Cross-dataset findings
  repairs.html            Nine label-free repair attempts and what each showed

results_jetson/           All measurements, raw AP tables and logs
  trackA/                 CUDA-BEVFusion edge latency + detection output
  trackB/                 V2XFusion in-domain baseline and compression cost
  tumtraf/                Cross-dataset result and the unscoped comparison
  repair/                 Per-component ceilings and the repair investigation
  15W/                    Occupancy-model sweep, 3 models x 3 precisions
  sparsity/               2:4 structured sparsity measurements

code/
  edge/                   Jetson benchmarking, export and evaluation
    jetson_patches/       Everything needed to reproduce the runs (see below)
  make_proposal_pdf.py    proposal/PROPOSAL_v3.md -> submission PDF
  fill_dss_template.py    Pours the proposal into the DSS Word template

proposal/                 DSS proposal: current source and its built PDF
  archive/                Earlier drafts, v0 to v2, kept for the record
  private/                Gitignored: anything carrying the cover page

notes/
  JETSON_SETUP.md         Board bring-up, and the JetPack 7 blockers with fixes
  REFERENCES_VERIFIED.md  Which citations survived adversarial verification
  PERCEPTION_PIVOT.md     Why the project moved from security to perception
  WORKFLOW.md             Research workflow notes

archive/ghostguard/       The abandoned earlier project (see below)
```

## Reproducing this

`code/edge/jetson_patches/` holds the pieces that do not exist anywhere else:

| file | what it solves |
|---|---|
| `tumtraf_to_dair.py` | Converts TUMTraf OpenLABEL into DAIR-V2X-I layout so the *verified* `dair2kitti.py` and `gen_info_dair.py` run unchanged. Camera choice, transform direction and ground alignment each verified by measurement, not assumption. The camera calibration values come from the dataset, and are wrong for the recordings scored here. |
| `rotate_iou_cpu.py` + `test_rotate_iou.py` | CPU rotated-box IoU, because **numba's CUDA backend segfaults on this board** (a trivial kernel exits 139). Unit-tested, including the 90°-rotation case where a sign error hides. |
| `eval_crossdataset.py` | Runs a source-domain model on a target domain **without recalibrating** — deliberately, since source-domain calibration is the effect under test. |
| `loc_error.py`, `yaw_check.py` | Measure box errors on matched predictions, including the spread in heading. |
| `gt_substitution.py`, `match_stats.py`, `eval_repair.py`, `repair_queue.sh` | Measure component ceilings and recall, then run the nine training-free interventions. |

`notes/JETSON_SETUP.md` documents the eight blockers between a 2022 MMLab stack and JetPack 7,
including two defects in the shared lab container itself: `import scipy.sparse` fails out of
the box, and its PyTorch is built without `torch.distributed`.

## ⚠ `archive/ghostguard/` is abandoned

Everything under that folder — its code, its `results/`, and `REVIEW.md`, `ADVISOR_BRIEF.md`
and `SECURITY_TRACK_ASSESSMENT.md` — belongs to an **earlier project** on cooperative-perception security. Every figure there came from a
hand-parameterised synthetic simulator with no trained detector — design checks, never
benchmark performance. The direction was dropped because V2X message attacks on deployed
vehicles have no documented real-world instance. Kept because the audit that killed it was
useful.

## References

- **DG-BEV** — cross-dataset BEV collapse, 7% of oracle on nuScenes→Waymo. CVPR 2023, arXiv:2303.01686
- **BEVHeight** — roadside 3D detection via height, the DAIR-V2X-I baseline. CVPR 2023
- **CUDA-BEVFusion / CUDA-V2XFusion** — [NVIDIA-AI-IOT/Lidar_AI_Solution](https://github.com/NVIDIA-AI-IOT/Lidar_AI_Solution)
- **TUMTraf Intersection (R2)** — German roadside dataset, [innovation-mobility.com](https://innovation-mobility.com/en/project-providentia/a9-dataset/)
- **DAIR-V2X** — infrastructure-side cooperative perception benchmark. CVPR 2022
- **Shortcut learning in deep neural networks** — Geirhos et al., *Nature Machine Intelligence* 2020

## License

MIT — see `LICENSE`.

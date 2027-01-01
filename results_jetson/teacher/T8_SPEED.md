# T8: speed of the live version

Two steps so far. The second one (1 January 2027) comes first, the first one (31 December 2026) is below.

# Second step: the whole chain in 64 ms per frame

**The live version with one camera and one LiDAR now takes 64 ms per frame on average on the Jetson, from picture and points in memory to tracked 3D cars.** The goal was 100 ms. 95% of the frames take less than 98 ms, and 3.1% take more than 100 ms. This is December's live version, `k05_live_no_seeds`.

**The scores stay within the allowed 0.3 points, but the boxes are not all the same.** The box step gives the same boxes as before. The image detector in TensorRT does not: 0.3% of its 2D boxes move by more than 1 pixel or 0.01 in confidence. If no box may change at all, the detector stays in PyTorch and the chain takes 83 ms.

**With both LiDARs it is 74 ms, and with the LiDAR detector as well 178 ms.** The last one is most of version 10, but not all of it: its refit step is missing here.

All numbers are for frames 540 to 2159, the development frames. Frames 0 to 539 were not opened.

## Time per frame

One frame at a time, alone on the board, all 1,620 frames. Power mode 15 W, CPU limit 1.51 GHz.

| Milliseconds | Median | Mean | 95% | Longest | Mean by day | Mean at night | Frames over 100 ms |
|---|---:|---:|---:|---:|---:|---:|---:|
| **One camera, south LiDAR (`k05_live_no_seeds`)** | | | | | | | |
| Image detector, TensorRT FP32 | 42.0 | 43.5 | 49.9 | 59.0 | 44.7 | 41.2 | |
| Box step | 20.2 | 20.6 | 46.9 | 70.4 | 29.0 | 4.8 | |
| **Both together** | **62.0** | **64.1** | **97.2** | **121.5** | **73.7** | **46.0** | **3.1%** |
| The same, image detector in PyTorch | 83.0 | 83.2 | 112.4 | 136.8 | 92.2 | 66.4 | 17.3% |
| The same, image detector in FP16 (not chosen) | 53.8 | 53.4 | 86.4 | 106.0 | 64.5 | 32.4 | 0.3% |
| **Both LiDARs in the box step** | | | | | | | |
| Image detector, FP32 | 42.3 | 44.8 | 55.1 | 59.5 | 46.7 | 41.3 | |
| Box step | 23.3 | 28.6 | 75.2 | 453.5 | 39.6 | 8.1 | |
| **Both together** | **65.9** | **73.5** | **129.3** | **501.5** | **86.3** | **49.4** | **17.8%** |
| **Both LiDARs and the LiDAR detector (version 10 without its refit step)** | | | | | | | |
| Image detector, FP32 | 45.0 | 44.7 | 45.9 | 53.9 | 45.2 | 43.9 | |
| Box step | 30.7 | 35.4 | 87.5 | 471.3 | 48.9 | 9.9 | |
| LiDAR detector, PyTorch | 100.3 | 97.6 | 106.8 | 176.6 | 103.0 | 87.5 | |
| **All three, one after the other** | **178.4** | **177.7** | **240.3** | **627.0** | **197.1** | **141.3** | **100%** |

| | Memory of the process | Lowest free memory of the board | Power of the board, mean | Peak |
|---|---:|---:|---:|---:|
| South LiDAR, FP32 | 1,484 MB | 4,826 MB | 7.9 W | 8.7 W |
| South LiDAR, PyTorch | 1,752 MB | 4,296 MB | 8.8 W | 9.7 W |
| Both LiDARs, FP32 | 1,527 MB | 4,522 MB | 7.7 W | 8.6 W |
| Both LiDARs and the LiDAR detector | 2,704 MB | 3,952 MB | 8.1 W | 8.8 W |

Power was read twice a second over the whole job, reading the files included.

**What these times leave out:**

- **Reading files.** One picture takes 23.5 ms to read and unpack (41 pictures). A live camera would deliver it in another way.
- **The way from the sensors to the board**, and waiting for the second LiDAR. Version 10 pairs each south sweep with the nearest north sweep, which can come up to 90 ms later ([LIVE_BOTH.md, pull request #31](https://github.com/henrytran412/God-eye/pull/31)).
- **Moving the north points into the south LiDAR's coordinates.** The files already hold them that way.
- **V2XFusion.** The cars of `k05_live_no_seeds` do not need it. Version 10 takes its trucks and buses from it.
- **The refit step of version 10.** It is the next step of this task.

**Correction to the first step:** the 91 ms given below for the image detector included reading the picture from the disk. The detector itself takes 63 ms in PyTorch. So with the faster box step alone, the chain would already be below 100 ms on average. TensorRT saves another 19 ms, and brings the 95% from 112 to 97 ms.

**Control.** The board lost power by accident between the runs. The FP32 run with the south LiDAR was therefore repeated afterwards. Allowed, and written down before: 5% for each mean and 10% for the 95%. Found: -0.3% for the mean of the whole chain, +0.2% for the 95%, and the same boxes. This is the only run that was repeated.

## What changed

1. **One pass instead of two.** The live version ran the whole box step twice, once to link cars over time and once for the final boxes. The second run alone took 108 ms after the first step. [`live_step.py`](../../code/edge/jetson_patches/final/live_step.py) does both in one pass and keeps what the second look needs. The inner loops are in C ([`boxfit.c`](../../code/edge/jetson_patches/final/boxfit.c)).
2. **The image detector as a TensorRT engine** ([`yolo_trt.py`](../../code/edge/jetson_patches/final/yolo_trt.py)), made from the same weights. The engine ends before the boxes are decoded, and the rest runs in full precision.

## Are the 3D boxes of the box step the same?

Yes. Fixed beforehand: at most 0.001 in any column (metres, radians, confidence). Compared on the Jetson at all three stages: first pass, second pass and final boxes. Both sides used the 2D boxes of PyTorch.

| | Frames | Final boxes | Largest difference | Over 0.001 |
|---|---:|---:|---:|---:|
| South LiDAR | 1,620 | 7,972 | 0.00000016 | 0 |
| Both LiDARs | 1,620 | 7,972 | 0.00000020 | 0 |

**One thing had to be taken out of the old scripts first.** Four sweeps (546, 562, 564 and 2135) have a successor stamped at almost the same moment, and the old tracker already used it. A live system cannot do that. The comparison is with the old scripts without this look ahead. In the stored run of `k05_live_no_seeds` it touches 76 boxes in 28 frames, by 0.45 m at most. It changes no score by more than 0.01.

## Does the TensorRT engine find the same cars?

**The mark was: every 2D box above 0.30 within 1 pixel and 0.01. Both builds fail it.** Compared with the stored PyTorch run on all 1,620 pictures, vehicles only:

| | FP32 | FP16 |
|---|---:|---:|
| Boxes in both | 9,340 | 9,334 |
| Edge moves: median / 99% / largest, in pixels | 0.01 / 0.26 / 12.9 | 0.08 / 1.61 / 10.9 |
| Confidence moves: median / 99% / largest | 0.0002 / 0.0025 / 0.067 | 0.0011 / 0.0067 / 0.083 |
| **Over 1 pixel or 0.01** | **30 (0.3%)** | **209 (2.2%)** |
| of these by day (s03) / at night (s04) | 29 / 0 | 191 / 12 |
| **Only on one side of 0.30** | **13** | **28** |
| of these by day / at night | 13 / 0 | 23 / 5 |
| Time of the network alone on the GPU | 31.0 ms | 16.4 ms |
| Time to build the engine | 4 min | 10 min |

- **At night FP32 has no difference over the limit.** The one of its 30 that is missing above, and 6 of the 209 with FP16, are in s02.
- **The export is right.** With all rounding shortcuts of the GPU switched off on both sides, engine and PyTorch agree on all 9,350 boxes within 0.001 pixels. That build needs 78 ms per picture in the chain, more than PyTorch.
- **Most large moves are ties.** Two candidate boxes for one car have almost the same confidence, and rounding decides which one stays. For 30 of 33 such cases with FP32, and 197 of 203 with FP16, the old box was still among the candidates with the same confidence.
- **PyTorch itself is not exact either.** With and without its usual GPU rounding, 10 boxes are over the limit and 8 change sides.
- `python3 yolo_trt.py ENGINE CONFIG yolo.json` prints every single difference.

## Which build?

The lead set the rule before any engine was scored. FP16 is taken if the live version stays within 0.3 points of the same version with PyTorch in strict 3D, BEV and centre distance, in both scorings, and within 1 point for night cars found at one limit. If not, FP32 by the same rule. If not, PyTorch stays. "Within" counts in both directions.

**FP32 is taken.** It passes on both versions, FP16 fails on both.

| Points of AP | Scoring | PyTorch | FP32 | FP16 |
|---|---|---:|---:|---:|
| **`k05_live_no_seeds`** | | | | |
| Strict 3D | north-only cars excused | 21.88 | +0.21 | **+0.71** |
| | not excused | 21.68 | +0.20 | **+0.71** |
| BEV | excused | 47.75 | +0.09 | **+1.69** |
| | not excused | 45.45 | +0.06 | **+0.88** |
| Centre distance | excused | 45.94 | -0.06 | **+0.56** |
| | not excused | 41.87 | -0.09 | +0.04 |
| Night cars found | excused | 33.8 | 0.0 | 0.0 |
| | not excused | 33.3 | 0.0 | -0.1 |
| **Version 10** | | | | |
| Strict 3D | excused | 22.93 | -0.10 | **+0.45** |
| | not excused | 22.04 | -0.11 | **+0.57** |
| BEV | excused | 55.39 | -0.06 | **-1.29** |
| | not excused | 49.70 | -0.05 | -0.28 |
| Centre distance | excused | 53.07 | -0.10 | +0.02 |
| | not excused | 46.85 | -0.09 | **+0.42** |
| Night cars found | excused | 57.3 | 0.0 | 0.0 |
| | not excused | 55.4 | 0.0 | +0.1 |

Bold: outside the rule.

**FP16 is not better.** Its changes go both ways: BEV rises by 1.7 on one version and falls by 1.3 on the other. On `k05_live_no_seeds` the 95% intervals of strict 3D and BEV include zero, and without one single car the gain in strict 3D is gone. Only the gain in centre distance is above zero, for blocks of 2 and 5 seconds, not for 10. No number of this table is a result about accuracy.

**What FP32 does to the final 3D boxes of `k05_live_no_seeds`:** 89% move by less than 1 cm, 3.3% by more than 10 cm, 0.75% by more than 50 cm. 16 of 7,972 boxes disappear and 15 appear. PyTorch without its GPU rounding moves 1.1% by more than 10 cm.

**Until the freeze, all scores of the project keep the PyTorch boxes.** The engine is for the speed table and for real use.

These comparisons used development labels, on both versions. They choose between two builds of one network, not between methods, and use none of the twelve planned runs.

## What failed on the way

- The first FP16 engine decoded the boxes inside and was up to 3 pixels off. Half precision knows positions above 512 only to 0.5. Hence the cut before the decoding.
- Four timing runs with both LiDARs stopped after 15 seconds, because I gave the box step the north files with intensity. They were run again with the right files. The equality test had used the right ones.
- Two programs that start at the same moment could not both build the C file. Found by another agent and repaired after the timing. It does not concern a single program.

## Not checked

- No live sensors. Everything comes from recorded files that were already in memory.
- No other power mode, and no run longer than seven minutes, so nothing about heat over hours. The hottest point was 52 °C.
- The first call of everything is slow. Five warm-up calls before the first frame are not counted.
- An engine built a second time was not compared with the first one.
- **The longest frames** (up to 0.5 s with both LiDARs, 0.6 s with the detector) are not explained yet. Most slow frames are close cars with many points by day. This is part of the next step.
- `final.sh` still runs the old scripts.

## To repeat it

```
python3 live_step.py test                                        # made-up fits, clusters and tracks against the old code
python3 live_step.py CONFIG RUN.pkl                              # every frame against a stored run
python3 yolo_trt.py export yolo11m.pt yolo11m_raw.onnx           # on a computer with internet
trtexec --onnx=yolo11m_raw.onnx --saveEngine=yolo11m_fp32.engine # on the board
python3 live_time.py CONFIG yolo11m_fp32.engine                  # the times; --lidars both, --detector WEIGHTS
python3 live_time_pytorch.py CONFIG yolo11m.pt                   # the same with PyTorch
```

# First step: faster box fitting

**The step that fits the boxes now takes 108 ms per frame instead of 257, and gives the same boxes.** Both are means for one process on the Jetson. T8's goal, 100 ms per frame for the whole live version, is not reached: the image detector alone takes about 91 ms. *(Corrected on 1 January: 63 ms. The 91 included reading the picture from the disk. The goal is reached in the second step, above.)*

These times are a first look. The job ran alone in the queue, but someone logged in a few times while it ran. Old and new were timed on the same frames, one after the other, on 31 December 2026. No scores were made.

## Where the time went

Old code, live settings, 148 development frames, one process, with the profiler on (313 ms per frame in total):

| Part | ms per frame |
|---|---:|
| **Road map built from each sweep, then thrown away** | **117** |
| Fitting boxes to LiDAR points (`fusefit.fit`) | 71 |
| Ground-plane boxes, for cars with too few points (`mono_box`) | 44 |
| Finding the cluster of points (`fit_box`) | 33 |
| Adding points from the two previous sweeps (`pooled`) | 31 |

The first line is wasted work: `propose.py` builds a road map from the current sweep and then replaces it with the stored one.

## What changed

Two new files in [`code/edge/jetson_patches/final/`](../../code/edge/jetson_patches/final). The originals are untouched.

- `propose_fast.py` takes the same arguments as `propose.py`. It skips the unused road map, keeps the last four sweeps in memory, and projects boxes with fewer operations.
- `fusefit_fast.py` uses the same grid and the same costs, but does not project candidates that can no longer win. A fit takes 7.5 ms instead of 19.2 on the Jetson.

Both use plain NumPy.

## Proof that the boxes are the same

The limits were 1 mm and 0.01 degrees. The number of boxes per frame is also the same.

| Test, on the Jetson | Cases | Largest difference in position, size and heading |
|---|---:|---|
| Made-up fits, 164 with under 5 points, some with no valid answer | 600 | below 0.000001 mm and degrees |
| Recorded fits, live settings, 5 to 1,466 points | 742 | same |
| Recorded fits, offline settings, 5 to 2,954 points | 254 | same |
| Whole frames, live settings: 1,148 boxes, 406 of them ground-plane boxes | 232 frames | same; other columns 0.000004 |
| Whole frames, offline settings: 407 boxes, 153 ground-plane | 81 frames | same; other columns 0.000003 |

| One process, ms per frame | Median | Mean | 95th percentile |
|---|---:|---:|---:|
| Live settings, old | 270 | 257 | 495 |
| Live settings, **new** | **104** | **108** | 245 |
| Offline settings, old | 280 | 282 | 596 |
| Offline settings, **new** | **102** | **109** | 263 |

To repeat it, run `python3 propose_fast.py --compare 7 <arguments of propose.py>`. It stops with an error if any box differs. `python3 fusefit_fast.py` runs the 600 made-up fits on any computer.

## What is still in the way of 100 ms

*(1 January: points 1 and 2 are done, see the second step. Point 3 is next.)*

1. **The step runs twice** in the live version, once to link cars over time and once for the final boxes. Only the second run was timed. Doing both in one run saves the most, but needs its own proof of equal boxes.
2. **The image detector, about 91 ms:** move it to TensorRT, as planned.
3. **Busy frames:** the slowest 5% still take 245 ms or more. A live system could fit the cars of one frame in parallel.

## Not done or not checked

- `final.sh` still calls the old `propose.py`.
- No full run with five workers, no end-to-end time, no memory or power.
- The boxes were compared on every 7th frame (live) or every 20th (offline), not on all 1,620.
- Only the south LiDAR was used. With both LiDARs there are more points, and neither the speed nor the equal boxes were tested.

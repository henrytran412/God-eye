# T8: speed of the live version

Three steps so far, the newest first. The third and the second are from 1 January 2027, the first is from 31 December 2026. **Each step times another live version,** so the numbers do not belong in one line.

# Third step: version 12 in 74 ms per frame

**Version 12, the live version for the freeze, now takes 74 ms per frame on average on the Jetson: for cars, without V2XFusion.** That is one camera, both LiDARs and both detectors, from picture and points in memory to tracked 3D cars. 95% of the frames take less than 83 ms, and 2 of 1,620 take more than 100 ms, the first two after the start. The goal was 100 ms on average. The first complete measurement the same night gave 128 ms.

**Its own step gives exactly the scored boxes.** With the same input, all 17,308 boxes of version 12 are those of the scored run, with a difference of 0. This step takes 18 ms instead of 159 (median).

**The two detectors run in TensorRT, and their boxes are not all the same.** With them, and without any box of V2XFusion, every average precision of version 12 stays within the allowed 0.3 points, in both scorings. The largest change is -0.25. The night cars found change by 0.6 points at most, where 1 is allowed.

**In a live system the boxes come later than 74 ms.** The wait for the second LiDAR comes on top, up to 90 ms. Details below.

All numbers are for frames 540 to 2159, the development frames. Frames 0 to 539 were not opened.

## Time per frame

One frame at a time, alone on the board, all 1,620 frames, power mode 15 W, CPU limit 1.51 GHz. Image detector in FP32, LiDAR detector in FP16.

| Milliseconds | Median | Mean | 95% | Longest | Mean by day | Mean at night | Frames over 100 ms |
|---|---:|---:|---:|---:|---:|---:|---:|
| **Without V2XFusion, two things at a time (the fast build)** | **73.9** | **73.9** | **82.4** | **107.3** | **76.7** | **68.6** | **0.1%** |
| *Image detector* | 40.1 | 40.1 | 41.0 | 51.0 | 40.3 | 39.8 | |
| *LiDAR detector, beside the first half of the box step* | 20.0 | 19.4 | 20.6 | 34.8 | 20.2 | 17.9 | |
| *Box step, with its wait for the LiDAR detector* | 33.5 | 33.6 | 41.8 | 57.2 | 36.2 | 28.7 | |
| The same, with V2XFusion's trucks and buses from a file | 73.8 | 73.8 | 82.3 | 109.6 | 76.6 | 68.4 | 0.1% |
| One thing after the other | 78.9 | 78.9 | 93.2 | 129.3 | 83.6 | 70.0 | 1.4% |
| *Image detector* | 40.0 | 40.1 | 41.0 | 52.9 | 40.3 | 39.7 | |
| *LiDAR detector* | 20.0 | 19.4 | 20.5 | 33.8 | 20.3 | 17.9 | |
| *Box step* | 18.7 | 19.3 | 32.3 | 51.9 | 23.0 | 12.3 | |
| Both detectors from the start | 73.3 | 73.6 | 88.1 | 128.3 | 78.4 | 64.5 | 0.4% |
| First measurement: step in C, both engines, but without changes 3 and 4 and the C part of 2 below | 130.7 | 127.7 | 160.5 | 231.1 | 140.9 | 103.1 | 85.1% |

The last four runs also had V2XFusion's boxes from a file. The three plans give the same boxes in every frame. I recommend the first plan: its mean is as good as that of "both from the start", and its slow frames are shorter.

| | Memory of the process | Lowest free memory of the board | Power of the board, mean | Peak |
|---|---:|---:|---:|---:|
| Two things at a time, without V2XFusion | 1,640 MB | 4,308 MB | 8.6 W | 9.2 W |
| One after the other | 1,664 MB | 4,437 MB | 8.6 W | 9.2 W |

**Against the steps before,** which are other versions:

| Version, image detector in FP32 | Mean | 95% |
|---|---:|---:|
| December's `k05_live_no_seeds`, one LiDAR (second step) | 64.1 | 97.2 |
| Version 10 without its refit step, LiDAR detector in PyTorch (second step) | 177.7 | 240.3 |
| **Version 12, for cars** | **73.9** | **82.4** |

**The delay that a user of a live system would feel:** 74 ms of computing, plus the wait for the north LiDAR. Version 12 pairs each south sweep with the nearest north sweep, and that one can come later. By day this happens in 69% of the frames, usually by 4 ms. At night it is 8% of the frames, usually by 76 ms, and at most about 90 ms ([LIVE_BOTH.md](LIVE_BOTH.md)). Taking the last north sweep instead would need no wait. What that would cost in accuracy is not known. It needs a new score, and we did not make one for it.

**What these times leave out:**

- **Reading files.** One picture takes 23.5 ms to read and unpack. A live camera would deliver it in another way.
- **The way from the sensors to the board.**
- **Moving the north points into the south LiDAR's coordinates.** The files already hold them that way.
- **Trucks and buses.** The scored version 12 takes them from V2XFusion, which needs about 119 ms per frame by itself. It uses them only to keep cars away from them. The fast build does without them and reports cars only.

## What changed

1. **Version 12's own step is in C, all cars of a frame in one call** ([`boxfit.c`](../../code/edge/jetson_patches/final/boxfit.c), [`live_step.py`](../../code/edge/jetson_patches/final/live_step.py), [`live_closer.py`](../../code/edge/jetson_patches/lidar_det/live_closer.py)). Most of the time was Python, not the fit: dozens of small steps for each car. One call per frame also lets four cores share the cars.
2. **The LiDAR detector runs in TensorRT, and the work around its network is in C** ([`pillars.c`](../../code/edge/jetson_patches/lidar_det/pillars.c), [`pointpillars_trt.py`](../../code/edge/jetson_patches/lidar_det/pointpillars_trt.py)). With the engine alone this detector still took 63 ms, and its network only 16 of them. Now it takes 20.
3. **The image detector** shrinks the picture on several cores and chooses its boxes on the CPU: 45 to 41 ms.
4. **The clock stays up while the program computes.** While it waits for the GPU, the processor falls from 1.51 to 0.73 GHz, and the next box step takes 49 instead of 28 ms (300 busy day frames). Linux lets a program ask for the full clock for its own threads (`uclamp`). That needs no administrator rights and locks nothing.
5. **No garbage collection in the middle.** Python looked through all its memory now and then, for up to 417 ms. What stays in memory for good is now left out.

| Step of version 12, without the detectors, on the board | Before | Now |
|---|---:|---:|
| All frames, median / 95% | 159 / 275 | 18 / 34 |

**The slow frames are explained.** In the second step single frames took up to half a second. That was the garbage collection. With December's version and both LiDARs, the longest frame went from 502 to 129 ms, and the 95% from 129 to 108 ms. A faster search for clusters is also in that run. The slowest frames that remain (90 to 93 ms, apart from the start) are day frames with 12 to 16 cars.

## Are the boxes of the step the same?

Yes, with the same input. Fixed beforehand: at most 0.001 in any column.

| Check | Frames | Boxes | Largest difference |
|---|---:|---:|---:|
| On the board, final code, against the scored run, all classes | 1,620 | 17,308 | 0 |
| On the laptop, every change again | 1,620 | 10,641 cars | 0 |
| Independent check by another agent, before the last change to the tracker: first pass, second pass, refit, final cars | 1,620 | 7,972 / 7,972 / 6,530 / 10,641 | 0 |
| **Awkward frames made on purpose,** against the scored version's own code: no point, one point, no car, 1, 6 and 100 cars, every point three times, 20,000 points on one car, boxes outside the picture, equal boxes | 180 | 2,096 cars | 0 |
| **No later frame is used:** six recordings cut short, two of them at a doubled time stamp | 1,627 | 19,049 | 0.000004 |

## Which engines?

Set before the scores: FP16 if every average precision of the live version (strict 3D, BEV, centre distance) stays within 0.3 points of the same version with PyTorch, in both directions and in both scorings, and night cars found at one limit within 1 point. If not, FP32 by the same rule. If not, PyTorch.

**The LiDAR detector runs in FP16, the image detector in FP32.** The LiDAR detector was decided on version 10, then both together were checked on version 12.

| Change in points | Scoring | Strict 3D | BEV | Centre distance | Night cars found |
|---|---|---:|---:|---:|---:|
| Version 10, LiDAR detector FP16 | north-only cars excused | +0.04 | +0.07 | 0.00 | -0.2 |
| | not excused | +0.04 | +0.09 | 0.00 | -0.2 |
| Version 10, LiDAR detector FP32 | excused | +0.03 | +0.01 | +0.06 | 0.0 |
| | not excused | +0.03 | +0.01 | +0.05 | 0.0 |
| **Version 12, image FP32, LiDAR FP16, without V2XFusion (the fast build)** | excused | **+0.05** | **+0.06** | **-0.24** | **+0.2** |
| | not excused | **+0.12** | **+0.08** | **-0.25** | **+0.6** |

The last two rows use the boxes that the finished chain produced on the board. They were scored once, by a rule written before.

**The engines on version 12 were scored twice before that,** each time with V2XFusion's boxes. The first score used the engines' stored boxes (largest change of an average precision -0.24, night cars found +0.6, passed). The second used the boxes of the first timed runs. It passed too, but those boxes had the fault described below, so it does not count. No other build was tried on version 12.

**No number here is a result about accuracy.** All scores of the project keep the PyTorch boxes until the freeze. Version 12's scores are in [LIVE_CLOSER.md](LIVE_CLOSER.md).

**What the fast build does to version 12's cars:** of 10,641, 85% move by less than 1 cm, 5.6% by more than 10 cm, and 2% by more than 50 cm. 68 disappear and 110 appear. Leaving out V2XFusion alone makes none disappear and 20 appear.

## The LiDAR detector against PyTorch

**The mark was 1 cm, 0.1 degrees and 0.01 in confidence. Both builds fail it.** All classes, boxes above 0.1:

| Against the stored PyTorch run | Boxes in both | Over the limits | Only on one side | of these cars | Network alone |
|---|---:|---:|---:|---:|---:|
| FP32 | 17,032 | 602 (3.5%) | 50 | 35 | 29.4 ms |
| FP16 | 16,968 | 5,394 (32%) | 165 | 115 | 15.7 ms |
| PyTorch without its usual GPU rounding | 17,050 | 97 (0.6%) | 9 | 6 | |

The export is right: with all rounding shortcuts off on both sides, the 17,053 boxes agree within 0.04 mm and 0.01 degrees.

**The published detector does not repeat itself on the GPU.** The GPU adds the points of a pillar in a changing order, and the network turns a change in the last digit into another box now and then:

| FP16 engine | Boxes over the limits | Only on one side |
|---|---:|---:|
| Old code, run twice | 174 of 17,040 | 8 |
| C version against the stored run | 170 | 13 |
| C version, run twice | 0 | 0 |

**A small systematic rest stays.** In version 12's final cars, the old code run twice differs in 3 cars that are only on one side. The C version differs from the stored run in 14. The score of the fast build includes this.

## A mistake in the first timed runs

**In 4 of 1,620 frames (1887, 1888, 1889 and 1892) the first timed runs gave wrong cars.** My quicker choice of the 2D boxes hands only the candidates above the limit to ultralytics' function. If exactly six are left, that function takes the input for the output of another kind of network, and the picture's cars are lost.

- **Why the tests missed it:** they compared all 1,620 pictures with a limit of 0.05. There the case never came up. The chain uses 0.3.
- **How it was found:** before scoring the build without V2XFusion, stored inputs had to give the cars of the timed run exactly. They did not. My first explanation was rounding on another processor. The same test on the board showed that this was wrong.
- **What it touched:** the cars in those 4 frames, and one score that was then thrown away. Version 12's own scores, its own step and the second step of this note are not affected.
- **Now:** the chain's 2D boxes are compared directly with the engine's stored file. 7,971 cars, the same number in all 1,620 pictures, largest difference 0.0001 pixels. A test covers 0 to 40 candidates and very many.

**Looking for more cases of this kind found two others.** Neither had changed a box in the recordings. A point on the very last number below the border of the LiDAR detector's grid was written outside the memory. And with several cars in exactly one place, the last digit decided which of them continued a track. The tracker now uses its original formulas again, which costs about half a millisecond.

All times above are from runs with the repaired code.

## What did not work

- **Threads in Python:** four threads for the cars of a frame saved only 4%, because Python lets one thread compute at a time.
- **Less `exp` and `log` in the fit:** five variants, all as fast as before. Measuring each part on the board then showed where the time was.
- **My first self-tests missed two other mistakes.** One was a stored size that was overwritten later. Another agent found it, and no result had used it. The other was too little memory for a list, found by an older self-test.

## Not checked

- No live sensors, no other power mode, no run longer than five minutes. The hottest point was 52 °C.
- Each plan was timed twice, before and after the repairs. The means differ by less than 1%.
- **The memory of driving directions grows** with every frame. Over 1,620 frames that costs nothing. A system that runs for days needs a limit.
- The full clock was not compared in the whole chain with and without, only in the box step.
- The engines were built once. Another build could round in another way.
- What the last north sweep instead of the nearest one would cost.
- `final.sh` and `live_closer.sh` still take the detectors' boxes from files. Only `live_time.py` runs everything together.

## To repeat it

```
python3 live_time.py CONFIG yolo11m_fp32.engine --lidars both --detector pointpillars.pth --engine2 grid_fp16.engine \
    --twelve source_score.json --plan box --clock                        # the fast build; --plan one, all; --others V2XFUSION.pkl
python3 pointpillars_trt.py export pointpillars.pth grid.onnx            # on a computer with onnx
trtexec --onnx=grid.onnx --fp16 --saveEngine=grid_fp16.engine            # on the board, 3 minutes
python3 yolo_trt.py test                                                 # the choice of the 2D boxes
python3 pointpillars_trt.py test pointpillars.pth                        # pillars.c against PyTorch
python3 live_step.py test                                                # boxfit.c against the originals
python3 live_closer.py                                                   # version 12's own parts
```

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
- **The refit step of version 10.** *(Not measured any more: version 12 has taken the place of version 10, see the third step.)*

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
| Confidence moves: median / 99% / largest | 0.0002 / 0.0025 / 0.066 | 0.0011 / 0.0067 / 0.083 |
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
- **The longest frames** (up to 0.5 s with both LiDARs, 0.6 s with the detector) are not explained in this step. Most slow frames are close cars with many points by day. *(The half-second frames were Python's garbage collection, see the third step.)*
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

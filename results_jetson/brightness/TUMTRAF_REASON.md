# Why does the unchanged detector fail at TUMTraf? A test on DAIR

**Status: the rule is fixed as written, 1 January 2027, 08:51 PST, before the first job.** The lead approved the run. Results go below the line at the end. Cost: about 31 minutes on the Jetson, in jobs of at most 20 minutes. Source data only, no version of our method.

**The question.** Brightness is not the reason there. September's repairs at TUMTraf did not find it either. This test goes the other way: it gives DAIR's own sweeps the properties of TUMTraf, one by one and then together, and watches the detector fall. It needs source labels only.

## The runs

The same 600 DAIR training sweeps, labels and measures as in [DAIR_TEST.md](DAIR_TEST.md). V2XFusion unchanged, INT8.

| | Change to DAIR | Where the number comes from | Time |
|---|---|---|---:|
| 1 | Points thinned at random to 25% | 9,508 against 37,930 points in range | 9.5 min |
| 2 | Brightness times 0.4 | median inside the picture, 8 against 20 | done in DAIR_TEST |
| 3 | Picture shrunk by 1.69, with the camera matrix changed to match, mean colour around it | focal length 2,183 against 1,293 pixels | 9.5 min |
| 4 | Control for 3: shrunk and enlarged again, camera matrix unchanged | the same loss of detail, no other scale | 9.5 min |
| 5 | 1, 2 and 3 together | | 9.5 min |
| 6 | PointPillars with 1 and 2 together | does the LiDAR part alone explain it? | 3 min |

Times were estimated from RESOLVE (0.84 s per sweep). In the brightness test one run of V2XFusion took 7.1 minutes, so the four runs need about 28.

## How it is read, fixed now

**Share explained** = (score at factor 1 - score with all three) / (score at factor 1 - score at TUMTraf), in centre distance. TUMTraf has 7.4 there.

- **Above half:** the input explains most of the failure, and runs 1 to 3 say which part.
- **Below a quarter:** the place itself is the reason, meaning the view from the mast, the background and the cars. Then we write that no property of the input we tested explains it.
- **Between:** both, and we say so.

**What I expect:** thinning -5 (as in September), brightness -1 to -4, camera scale -10 to -30, together -20 to -40. So probably "between".

## What it cannot show

- **The steeper view.** TUMTraf's camera looks about 16 degrees further down. DAIR's pictures cannot be turned into that view.
- Night and rain, the slope of the road, other cars and another background.
- Random thinning is not the beam pattern of the other LiDAR.
- TUMTraf's score counts cars only, DAIR's here all vehicles. So the share is a rough number.

## The check before the runs

A wrong camera matrix would look like a discovery. So the shrunk picture is tested first, on the very tensors that the detector gets, and the three picture runs refuse to start without it.

- **How:** 12 of the 600 sweeps, spread evenly. Each label's 3D box is projected twice: into the plain picture with the plain matrix, and into the shrunk picture with the new matrix. Both cut-outs are brought to 16 x 16 pixels and compared (correlation).
- **It passes if** at least 30 vehicles are compared, the median likeness is above 0.9 and the worst tenth above 0.7. The same cut-out with the *old* matrix must be below 0.5, so that the test can fail. The control (shrunk and enlarged again) must be above 0.9 with the old matrix.
- I also look at the drawn boxes in four of the sweeps.

## Details fixed now

- **Thinning:** each point stays with a chance of 25%, the same choice every time, by the sweep's number.
- **The shrunk picture** keeps the optical centre in its place. Around it the detector sees its own zero, a grey.
- **Code:** [`reason_dair.py`](../../code/edge/jetson_patches/lidar_det/reason_dair.py), which uses the runs and the measures of `bright_dair.py`.

---

# Results (1 January 2027, 13:33 PST)

**By the fixed words: the place itself.** All three properties together cost 9.8 points of centre distance. That is **11%** of the way down to TUMTraf's 7.4 (95%: 11 to 13%), and below a quarter was the mark. So no property of the input that we tested explains why the unchanged detector fails there.

| 600 DAIR training sweeps | Strict 3D | Change | Centre distance | Change | Sure boxes a sweep |
|---|---:|---|---:|---|---:|
| V2XFusion, DAIR as it is | 53.6 | | 95.3 | | 11.27 |
| Points thinned to 25% | 54.9 | +1.3 (+0.3 to +4.0) | 94.1 | -1.2 (-1.8 to -0.5) | 10.20 |
| Brightness times 0.4 | 53.3 | -0.3 (-0.8 to +1.7) | 95.3 | +0.1 (-0.1 to +0.4) | 11.28 |
| **Camera scale** | 36.8 | **-16.8** (-19.2 to -14.3) | 90.7 | **-4.6** (-5.1 to -3.4) | 9.88 |
| Control: shrunk and enlarged again | 53.7 | +0.1 (-0.3 to +2.0) | 95.3 | +0.1 (-0.2 to +0.4) | 11.27 |
| **All three together** | 32.9 | **-20.7** (-23.5 to -17.4) | 85.5 | **-9.8** (-11.3 to -9.2) | 8.13 |
| PointPillars, DAIR as it is | 89.9 | | 89.6 | | 5.97 |
| PointPillars, fewer and darker points | 83.2 | -6.7 (-9.2 to -4.5) | 76.7 | -12.9 (-14.5 to -11.4) | 5.98 |

- **The camera scale hurts most,** and above all the exact box: strict 3D falls by 17 points, centre distance by 5. The control shows that it is the scale and not the lost detail.
- **Together they cost more than one by one** (9.8 against 5.7 in centre distance), but far less than the failure at TUMTraf.
- **The LiDAR part alone** (PointPillars) suffers more from fewer and darker points than V2XFusion does.

## The check of the shrunk picture

It passed before the runs, on the detector's own tensors: 196 vehicles in 12 sweeps, median likeness 1.00, worst tenth 0.99. With the old matrix 0.00. Control 1.00. In all four drawn sweeps the boxes lie on the same cars.

## Where my expectation was wrong

Every loss is smaller than I expected: thinning -1 (expected -5), camera scale -5 (-10 to -30), together -10 (-20 to -40). I expected "between", and it is "below a quarter".

## How far this goes

- **Is the 11% too low? I thought so, and the validation sweeps say no** (last section). The detector was trained on these sweeps and knows these places. In September thinning cost 5.1 points of car AP on DAIR's validation sweeps ([ATTRIBUTION.md](../repair/ATTRIBUTION.md)), here almost nothing.
- **Another measure gives another share.** In strict 3D it would be 0.40. I computed that afterwards. The rule names centre distance, so the verdict stays.
- **"The place itself" is what is left over,** not something we measured. It holds the steeper view, the background, the cars, the slope, night and rain, and the other LiDAR's beam pattern. This test cannot tell them apart.
- So the paper can say: *fewer points, darker points and the camera scale do not explain the failure in our test.* It cannot say what does.

## Not checked

- The same runs on DAIR's validation sweeps: done afterwards, see the last section.
- Each pair of two properties.

# The same runs on DAIR's validation sweeps

**Added on 1 January 2027, 13:35 PST, before the first of these jobs.** The rule "training sweeps only" was there so that nothing is chosen on validation data. Here nothing is chosen: the same runs, the same reading rule and the same words, only to see how much the training sweeps hide. 600 validation sweeps, evenly spaced. Both shares are reported side by side, and the one from the training sweeps stays the first. The check of the shrunk picture is made again on these sweeps.

---

## Both shares (read on 1 January 2027, 14:28 PST)

| 600 sweeps each | Training | Validation |
|---|---|---|
| **Share explained, centre distance** | **11%** (11 to 13%) | **11%** (9 to 12%) |
| **By the fixed words** | below a quarter: the place itself | below a quarter: the place itself |

| Validation sweeps | Strict 3D | Change | Centre distance | Change | Sure boxes a sweep |
|---|---:|---|---:|---|---:|
| V2XFusion, DAIR as it is | 55.3 | | 95.1 | | 10.79 |
| Points thinned to 25% | 57.3 | +2.0 (-0.4 to +4.5) | 93.6 | -1.5 (-2.2 to -0.7) | 9.93 |
| Brightness times 0.4 | 55.4 | +0.1 (-0.5 to +2.2) | 95.0 | -0.1 (-0.3 to +0.7) | 10.78 |
| **Camera scale** | 39.0 | **-16.2** (-18.8 to -14.6) | 90.5 | **-4.6** (-5.5 to -3.5) | 9.44 |
| Control: shrunk and enlarged again | 55.9 | +0.6 (+0.2 to +2.7) | 95.1 | -0.0 (-0.6 to +0.5) | 10.81 |
| **All three together** | 33.1 | **-22.1** (-25.0 to -18.9) | 85.6 | **-9.5** (-10.7 to -8.1) | 7.96 |
| PointPillars, DAIR as it is | 89.9 | | 90.9 | | 5.93 |
| PointPillars, fewer and darker points | 83.2 | -6.7 (-9.4 to -6.3) | 76.3 | -14.6 (-16.6 to -13.0) | 5.90 |

- **I was wrong: the training sweeps hide nothing.** I had written that 11% is probably too low because the detector was trained on these sweeps. On sweeps it was not trained on, every loss is the same within its interval.
- **So September's 5.1 points for thinning have another reason than the sweeps.** That was car AP in the KITTI scoring. I did not look further.
- **What stays open:** the validation sweeps come from the same masts as the training sweeps. Neither test shows how the detector would react at a place it has never seen.
- The check of the shrunk picture passed here too: 159 vehicles, likeness 1.00, old matrix 0.00.

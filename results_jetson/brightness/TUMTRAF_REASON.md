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

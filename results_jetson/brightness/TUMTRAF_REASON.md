# Why does the unchanged detector fail at TUMTraf? A test on DAIR, prepared, not run

1 January 2027. **Cost: about 41 minutes on the Jetson, in three jobs of at most 20 minutes.** The lead decides when the queue is empty.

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

Times: 0.84 s per sweep for V2XFusion and 0.23 s for PointPillars, measured at RESOLVE, plus one minute to start.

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

## What is missing before it can run

About 40 lines: the shrunk picture with its camera matrix. `exp/zoom_infer.py` has both parts for the opposite direction (enlarging TUMTraf's picture). That program was written in December and never ran on all frames, so the camera scale is still untested. Thinning is in `eval_repair.py`.

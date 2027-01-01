# T8, first step: faster box fitting

**The step that fits the boxes now takes 108 ms per frame instead of 257, and gives the same boxes.** Both are means for one process on the Jetson. T8's goal, 100 ms per frame for the whole live version, is not reached: the image detector alone takes about 91 ms.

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

1. **The step runs twice** in the live version, once to link cars over time and once for the final boxes. Only the second run was timed. Doing both in one run saves the most, but needs its own proof of equal boxes.
2. **The image detector, about 91 ms:** move it to TensorRT, as planned.
3. **Busy frames:** the slowest 5% still take 245 ms or more. A live system could fit the cars of one frame in parallel.

## Not done or not checked

- `final.sh` still calls the old `propose.py`.
- No full run with five workers, no end-to-end time, no memory or power.
- The boxes were compared on every 7th frame (live) or every 20th (offline), not on all 1,620.
- Only the south LiDAR was used. With both LiDARs there are more points, and neither the speed nor the equal boxes were tested.

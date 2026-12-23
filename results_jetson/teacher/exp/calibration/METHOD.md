# Label-free camera calibration check, TUMTraf south1 camera and south LiDAR

Uses images, point clouds and the shipped calibration. No labels, no detector.

**1. Has the camera changed between recordings?** (`avgimg.py`, `reg2.py`)
Average about 120 frames of each recording, so cars disappear and night noise drops. Match 91 px patches of the reference image (s03) in the other image on a 30 px grid, keep patches with a sharp correlation peak (above 0.55), and fit one homography H with MAGSAC. The same camera position gives an exact homography, so the residual is the test: 0.25 px over 179 patches for s04, 0.04 px over 372 for the s02 tail. If H is not the identity, the shipped calibration cannot be right for both recordings. Projection for the other recording: H K [R|t].

**2. Is the reference calibration itself right?** (`edgepts.py`, `avg2.py`, `tiles.py`, `iter2.py`, `fin2.py`)
Pool every third sweep. Per ring and half azimuth step take the median return, so moving cars drop out. Paint is bright in the LiDAR and in the image: divide intensity by its running median along the ring, project, and find for each image tile the shift that best correlates it with painted pixels. Keep clear peaks. Fit a small rotation and separate fx, fy corrections to the tile shifts (robust least squares), then measure again from the corrected start with a 14 px window.

**3. Checks before trusting it.** Fit on the first half of the recording and test on the second. Leave out image blocks in turn. Compare the depth-edge score, which the fit does not use. Look at the overlay. Compare models (rotation; plus fx, fy; plus translation) on the left-out blocks.

**For s01 and s02, once the held-out test is allowed:** run step 1 only, against s03. If H is within 1-2 px of the identity everywhere, use `K_day`, `l2c_day`. Otherwise use H K_day [R|t]. Decide this before any detector is scored. The s02 tail suggests s02 matches s03; s01 is unknown. `cache.py` refuses frames below 540 and must be changed deliberately.

**Known limits.** Paint cannot separate focal length from a camera height error of about 0.2 m; both give the same correction to within about 1.5 px where cars were parked. The two big mast sides gave an unreliable sideways reading and were left out. Night LiDAR on a wet road has too little paint for a direct check, so the night result rests on H plus the day fit.

Run order: cache, avgimg, avg2, reg2, edgepts, tiles, iter2, fin2 (all in one folder; `core.py` holds the paths). `fin2.py` also prints label comparisons, for diagnosis only.

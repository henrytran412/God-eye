# Corrected camera calibration, estimated without labels

TUMTraf ships one camera calibration for every recording. Checks on the development recordings show
that it fits none of them well. The corrected values are passed to `propose.py --calib` and
`zoom_infer.py --calib`. **Only the method's inputs change:** the evaluator, the labels and the
in-image filter keep the shipped files.

| file | s02 and s03 (day) | s04 (rainy night) |
|---|---|---|
| `calib_s04.json` | shipped | image registration to s03, on the shipped day values |
| `calib_A.json` | refitted (`cal_v2.npz`, `K_day`, `l2c_day`) | as in `calib_s04.json` |
| `calib_B.json` | refitted | registration combined with the day refit (`K_night`, `l2c_night`) |

**Night.** The s04 images are magnified by about 6% against s03. The averaged images register with
one homography over 179 patches at a median residual of 0.25 px (`avgimg.py`, `reg2.py`,
`reg_s03s04.npz`). `c3.py` splits it into new intrinsics and a rotation of 0.23 degrees
(`night_cal.npz`). This assumes that the camera turned and zoomed without moving.

**Day.** LiDAR returns project about 8 to 18 px too low. A small rotation and separate fx and fy
corrections were fitted to road paint that both sensors see; the paint error falls from 7.3 to
0.8 px on image areas left out of the fit. Full method, checks and limits: `METHOD.md`.

**Who did what.** Another agent estimated the values on the PC; the scripts are copied as they ran,
and some also print label comparisons, for diagnosis only. This worker checked both corrections by
eye on frames 1100, 1800 and 1950 before using them, and wrote the JSON files from the `.npz` files.

**Open.** Arm A was named the main arm before it was scored; B is reported beside it. s01 and the
rest of s02 are held out and have not been checked: `METHOD.md` says what to do before any score.

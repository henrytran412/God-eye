# RF-DETR additions to T4b

This check uses only the first camera and both LiDARs on development frames
540 through 2159. It never runs the target evaluator. Keep all inputs and
outputs outside Git. The outputs include predictions.

- Use the [T5 source run](https://github.com/henrytran412/God-eye/tree/d9620c0/code/edge/t5)
  for `score.py`, `detect.py`, the original RF engine and the 600 DAIR
  training records. The timing rebuilds have no role in this check.
- Use [T1 final](../final) with its offline inputs, the north sweeps in
  south coordinates, and the [T4b](../lidar_det/refit.py) development output.
- Use `join.py` and `checks.py` from the
  [second camera experiment](https://github.com/henrytran412/God-eye/tree/7f7ed0813d61c61dafda95b63fdcd9b5d3a199bb/code/edge/jetson_patches/second_camera)
  for the field of view and point tests. No second camera images are needed.

## Source calibration

Set `RF`, `T5`, `FINAL`, `T4B` and `T2` to the corresponding code
directories. Set `SOURCE` to the T5 output directory with `sample.json`,
`train/` and the original `rf.engine`. Generate the map on the laptop
before looking at any target images. Copy it to the Jetson with the RF scripts.

```sh
PYTHONPATH="$T5" python -B "$RF/calibrate.py" "$SOURCE" "$RF/mapping.json"
```

The calibration counts false alarms separately in each picture using the
T5 matching rule, then pools both exposures. For each YOLO threshold from
0.05 to 0.95 in steps of 0.05, put the RF threshold halfway between the
last included and first excluded false alarm. Skip zero counts and keep
one anchor per distinct count, giving 0.30 priority. Interpolate linearly
between anchors and the endpoints (0, 0) and (1, 1).

## Jetson

Run these three blocks in separate queued jobs in order inside the existing
container. Use absolute paths. Set `CFG` to the development config
`tumtraf_recal.yaml`, `BASE` to T4b's prediction pickle, `NORTH` to
the XYZ north sweep directory and `OUTDIR` to an empty output directory.
Set `OMP_NUM_THREADS=1` for every job.

```sh
echo "d22a3b39aa63eb6914731f20ffd5b7587da41629427ff3bd4b88cb328f86661b  $RF/mapping.json" | sha256sum -c - || exit 1
echo "7e6db03c2a80624fb599abc5da646c0fe2f873318139edcd5f3e31667e7d93ed  $SOURCE/rf.engine" | sha256sum -c - || exit 1
PYTHONPATH="$FINAL:$T5:$PYTHONPATH" timeout 1120 python3 -Bu "$RF/camera.py" "$CFG" "$SOURCE" "$RF/mapping.json" "$OUTDIR/rf.json"
```

The engine hash identifies the exact original build on this board. A new
build needs its own source check. Verify that the cache exists before calling
`final.sh`, which would otherwise compute YOLO detections.

```sh
test -s "$OUTDIR/rf.json" || exit 1
export FINAL_DEV=1 YOLO_CACHE="$OUTDIR/rf.json" LIDARS=both NORTH CFG
PRED="$BASE" OUT="$OUTDIR/fitted.pkl" timeout 1120 bash "$FINAL/final.sh"
```

```sh
export LIDARS=both NORTH OPENBLAS_NUM_THREADS=1
PYTHONPATH="$FINAL:$T4B:$T2:$PYTHONPATH" timeout 1120 python3 -Bu "$RF/count.py" "$CFG" "$BASE" "$OUTDIR"
```

`fitted.pkl` is only the intermediate RF run. The script starts from
T4b and saves the combined output as `joined.pkl`. It reloads the file
and checks that T4b's coordinates, scores and classes are unchanged.
`counts.json` contains the decision, counts, original track summaries
and support for each addition. Length summaries are minimum, median,
90th percentile and maximum. For synthetic tests run
`python -B test_count.py` with NumPy, SciPy and PyTorch.

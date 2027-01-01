# Common evaluator

Use Python 3.10+ and NumPy. Run from `code/edge`. Keep the output JSON outside Git. It includes track identifiers.

```sh
python -m unittest evaluate.test_evaluate
python -m evaluate.mutations
python -m evaluate k01_no_seeds --checker "$CHECKED_DATA" --north "$NORTH_ONLY" --out "$OUT/score.json"
python -m evaluate t4b --checker "$CHECKED_DATA" --north "$NORTH_ONLY" --reference t1_both --seed 11 --draws 10000 --out "$OUT/diff.json"
python -m evaluate.verify
python -m evaluate.checked r0_baseline k01_no_seeds t1_both
```

The [checked input guide](../evaluate_checked/README.md) describes the development files. For TUMTraf use the named prediction pickles. The loader keeps tensor storage opaque until it has selected and verified frames 540 through 2159. It expects the ten class indices in `records.CLASSES`. A detection has bottom z and width before length in those pickles. Check that mapping before using another model.

The common command writes both `without_north` and `with_north`. Supplying an empty list of extra objects gives identical results. For the **checked replay** only, `evaluate.checked` calls the original scorer in its own process. Its old row always skips north. For the fixed row, set `NORTH_ONLY` to the real file and repeat with a JSON file containing `{}`. This preserves the historical KITTI assignment, camera geometry, moderate difficulty, score rounding and score > 0.45. It also preserves the centre scorer's prediction rectangle and input tie order. This replay is a compatibility check. `evaluate.verify` uses the new code and the real north list.

## Other datasets

Pass a JSON array of frames as the input and omit `--checker` and `--north`. Example with an empty frame and an optional ignore region follows.

```json
[
  {"seq":"day","frame":"a","t":1.0,
   "objs":[["track1","van",10,3,1,4,2,2,0]],
   "ignore":[["region1","car",20,5,1,4,2,2,0]],
   "north":[],
   "dets":[[0.8,"car",10,3,1,4,2,2,0]]},
  {"seq":"day","frame":"b","t":1.1,"objs":[],"dets":[]}
]
```

Use unique recording and frame pairs, seconds, and stable string object IDs within each recording. The first field is a track ID for labels and a confidence for predictions. After the class come the geometric centre x, y, z in metres, length, width, height and counterclockwise yaw about z in radians. Length lies along x at zero yaw. Set the origin before using a radius. All boxes must already share one level road coordinate system. The code does no calibration.

For RESOLVE use the in-memory output records of the [public converter](https://github.com/ASU-Suo-Lab/RESOLVE/blob/main/tools/create_sunlakes_data_v3.py) after its rotation and point mask. Example using an array of those records and a dictionary of detector rows follows.

```python
from evaluate.records import resolve
from evaluate.metrics import report

frames = resolve(infos, predictions_by_scene_and_token)
result = report(frames)
```

Keys are pairs of strings `(scene_id, token)`. Include an empty prediction list for a frame with no detections. The adapter keeps `tracking_id`, uses the first seven `gt_boxes` fields, drops velocities and carries the point count. It reverses the converter's van and golf cart aliases (`barrier` and `traffic_cone`). This assumes those aliases are unambiguous. The upstream script omits frames with no retained labels. Supply missing empty frames from a complete frame manifest before computing a per-frame budget. Only synthetic records have been tested.

## Scoring rules

- Cars include vans and the TUMTraf emergency category. Other classes are outside the comparison. A car prediction on a truck can count as a false alarm. `--merged` includes trucks, trailers, buses, construction vehicles, golf carts, bicycles and motorcycles. `--radius R` includes centres at most R metres from the origin for predictions, labels and ignore regions.
- There is no default confidence or range cut. For TUMTraf, `--checked-range` restricts predictions to x from 0 to 102.4 and y from −51.2 to 51.2, inclusive. It applies to every measure in this run. `--moderate` turns labels outside KITTI moderate into ignore regions. Both are separate diagnostics.
- Sort by descending confidence. Break equal scores by recording, time, frame string and then box coordinates. Break equal label fits by raw ID. Each prediction takes the best free normal label within threshold. Any leftover prediction meeting the same threshold on any ignore region disappears from the calculation. Multiple predictions can be ignored by one region.
- Distances use strict < at 0.5, 1, 2 and 4 m in the road plane. Interpolate precision at recall 0.11 through 1.00, zero beyond achieved recall. Subtract 0.1, clip at zero, divide by 0.9 and average. Centre AP averages the four results. For upright 3D and BEV use IoU ≥ 0.5 and ≥ 0.25. Average the precision envelope at recalls 1/40 through 40/40. Empty denominators return zero. Scores are percentages.
- Use the lowest observed inclusive confidence yielding at most one 2 m false alarm per frame across the set. A null limit accepts nothing. Ties are indivisible. Each recording reports that same limit and a secondary limit fitted to the recording alone.
- Join split IDs using [same_car.py](../evaluate_checked/same_car.py) before filtering. Each vehicle gets one vote in the equal average. Leaving it out turns every one of its views into an ignore region and reassigns competing boxes. AP for every omission is in `overall.per_vehicle`.
- Paired results are input minus reference. Each draw resamples the same frames for both and recomputes AP and the global recall limit. Circular blocks span 2, 5 or 10 seconds within a recording. The last block fills the remaining duration. Use `--period` for the final frame duration (default 0.1 s). Equal timestamps share a block. `--scenes` instead samples whole recordings with replacement. The 95% percentile intervals include the seed and draw count. `near_zero` marks either endpoint within 0.1 point of zero. Repeat with another seed to check sampling variability.

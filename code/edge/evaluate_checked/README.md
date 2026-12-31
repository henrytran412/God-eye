# The checked scoring

These scripts give the scores of every version from 31 December 2026 on. They were written apart from the evaluator that runs on the Jetson, and with both fixes switched off they return its December numbers. They need Python 3 and NumPy. `align_lidars.py`, which makes one input, also needs SciPy.

```bash
export CHECKED_DATA=<folder with the inputs below>
export NORTH_ONLY=$CHECKED_DATA/north_only.json
python score_fixed.py t1_both k01_no_seeds       # scores of any number of versions
python compare_fixed.py t1_both k01_no_seeds     # is the first better than the second?
```

`compare_fixed.py` takes the number of bootstrap draws as an optional third argument. The default is 10,000 for each of three seeds. It uses 12 processes and takes about half a minute.

## What is fixed

- **Cars only.** Trucks and buses are taken out of the labels and the predictions. A car box on a truck counts neither for nor against, in every version alike.
- **Cars labelled only for the north LiDAR count neither for nor against.** Our labels come from the south LiDAR's files. Another 1,357 car sightings inside the camera's picture are labelled only in the north LiDAR's files.
- To score without the second rule, point `NORTH_ONLY` to a file that holds `{}`.

## Inputs

None of them is in this repository, because the licence of the dataset does not allow sharing changed versions. Only frames 540-2159 are used.

| Input in `$CHECKED_DATA` | What it is | Made by |
|---|---|---|
| `obj_s02.json`, `obj_s03.json`, `obj_s04.json` | South LiDAR labels inside the camera's picture, times and calibration | `make_objects.py`, once per recording |
| `ev/label_2/000540.txt` to `002159.txt` | The same labels in KITTI format, as the Jetson's evaluator reads them | `jetson_patches/tumtraf_to_dair.py`, then `dair2kitti.py` of the V2XFusion code, called as in `jetson_patches/trackB_tumtraf.sh` |
| `north_only.json` | Vehicles labelled only for the north LiDAR | `make_north_only.py`, with the transforms from `align_lidars.py` |
| `pkl/NAME.pkl` | Predictions of one version, one entry per frame | `jetson_patches/final/final.sh` or `jetson_patches/eval_repair.py --out` |

```bash
python ../align_lidars.py raw/dataset/TUMTraf north_to_south.json
for q in s02 s03 s04; do python make_objects.py raw/dataset/TUMTraf $q $CHECKED_DATA/obj_$q.json; done
python make_north_only.py raw/dataset/TUMTraf north_to_south.json $CHECKED_DATA/north_only.json
```

## Files

- `ev.py`: strict 3D, BEV and centre distance, written again from their definitions. It stops if the two label inputs disagree.
- `loadpkl.py`: reads the prediction files without PyTorch and refuses any other content.
- `score_fixed.py`: the two fixes. It stops if its label boxes differ from the evaluator's.
- `same_car.py`: joins the label IDs of a car whose ID changes, so that leaving out one vehicle means one real car.
- `boot3.py`: random time blocks of 2, 5 or 10 s, drawn within each recording.
- `compare_fixed.py`: the change, its 95% interval at three block lengths, and the strict 3D change without any one vehicle.
- `cars_found.py`: which cars one version finds and the other does not, with the interval for the share found.

## Limits

- Leaving out each vehicle is done for strict 3D only.
- Centre distance uses every tenth draw, because it is slower. Its intervals are a little less exact.
- An interval that ends within a few hundredths of zero can change sides with the number of draws.

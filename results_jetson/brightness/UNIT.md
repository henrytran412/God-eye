# What is the brightness value in the LiDAR files?

1 January 2027. Looked at without labels: 12 recordings of RESOLVE (middle sweep of each), 12 development sweeps of TUMTraf by day.

**For you, in two sentences:** RESOLVE stores the raw light signal of its Ouster LiDARs, not the calibrated brightness. TUMTraf does the same, but there the values happen to lie near those the detector was trained on, while at RESOLVE they are about 17 times too high.

| | Whole numbers | Largest | Above 255 | Median at 5-10 m / 40-80 m |
|---|---:|---:|---:|---:|
| RESOLVE `ouster128b` | 100% | 11,453 | 56% | 1,278 / 139 |
| RESOLVE `ouster128` | 100% | 11,461 | 61% | 171 / 621 |
| RESOLVE `ouster64b`, `ouster64` | 100% | 11,450, 11,471 | 62%, 65% | 2,991 / 151, 266 / 693 |
| RESOLVE `rslidar16b`, `rslidar16` (another maker) | 100% | 255 | 0% | 19 / 19, 17 / 18 |
| TUMTraf south | 100% | 3,913 | 1.6% | 66 / 9 |
| TUMTraf north | 100% | 3,679 | 1.1% | 26 / 9 |

**Why it is the raw signal**

- **The range.** The maker's calibrated brightness ("reflectivity") has [8 bits](https://docs.ouster.com/sensor-docs/docs/sensor-data/lidar-data), so it ends at 255. The raw signal has 16.
- **The maker's driver** writes in its [point format](https://github.com/ouster-lidar/ouster-ros/blob/master/include/ouster_ros/os_point.h): `float intensity; // equivalent to signal`, and next to it a separate `reflectivity`.
- **TUMTraf's files have exactly these fields,** `intensity` and `reflectivity` side by side. RESOLVE's files only hold x, y, z and one value, so the calibrated one is not there.

**What it means**

- Our factor for RESOLVE brings a raw signal to the level of the training data. It repairs a unit. It is not a new method, and the paper should say so first.
- The same unit gives a level of 8 at one place and 332 at the other. So "same maker, same field" is no protection: the level has to be checked at every place.
- One factor cannot copy the shape. A raw signal also changes with distance, and differently for the two big LiDARs of RESOLVE.

**Not checked:** why `ouster128` gets brighter with distance. Close by it mostly sees the road at a flat angle, which is only a guess. The authors of RESOLVE can confirm the field, and may have the calibrated one. Whether to ask them is your choice.

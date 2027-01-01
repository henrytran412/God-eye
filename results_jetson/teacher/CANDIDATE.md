# One program for the candidate, and the rehearsal of the one-time test

31 December 2026 and 1 January 2027. Frames 540-2159 only. No new version was scored, and no setting of the method changed.

**T4b now comes out of one program.** `final_both.sh` takes a folder with pictures and the points of both LiDARs, and writes the boxes. Before, it took several jobs and stored files in between.

**It gives T4b again.** Everything up to the LiDAR detector is identical in every bit. T4b's own new boxes differ in the last digits, because the graphics chip adds numbers in no fixed order. All scores stay the same to two decimals.

**The rehearsal worked, and it found something important.** One command went from raw points to the table in 34 minutes. But our versions score lower when a recording lasts only half a minute, as the locked ones do. By day T4b loses 7 points in centre distance and 7 in strict 3D. At night it loses nothing.

## The program

```bash
# inside the container on the Jetson
SITE=final/tumtraf.json OUT=t4b.pkl bash final/final_both.sh
```

- **The site file** says where the pictures and points are and what belongs to the place: road map, calibration, picture size, background. TUMTraf has one here. At the second intersection (RESOLVE) the converter writes one. Both places use the same program and the same constants. The worker on RESOLVE and I agreed on this; `run_site.py` is theirs.
- **It makes everything itself:** the unchanged detector's boxes, the 2D boxes, the still background and our boxes.
- **What goes in besides the recording:** the code, three weight files, the size range of DAIR's cars, DAIR's table from score to confidence, the road map and the calibration.
- **Every run writes `MANIFEST.txt`** with the SHA-256 of all of it, also of the model code, the container and the recording. With `MANIFEST=<file>` the program stops if anything but the recording differs. The manifest of the proof is [`candidate_manifest.txt`](candidate_manifest.txt).
- **It refuses** frames 0-539, a work folder that already exists, and a work folder made with other code or inputs.
- No label file is opened.

## Proof

Same frames as before (540-2159), everything made again from pictures and points:

| | Boxes | Against the stored file |
|---|---:|---|
| Unchanged detector, south LiDAR | 8,665 | identical |
| 2D boxes, still background, headings, links between frames | | identical files |
| Our version with both LiDARs (`t1_both`) | 14,846 | identical |
| LiDAR detector (PointPillars) | 17,293 | last digits differ |
| **T4b** | 18,028 | 18,027 before. One weak box is new (score 0.14). Of the others 15,433 are identical, 2,577 differ by less than 1 cm or only in the score, and 4 boxes of one weak track (score 0.23) moved by 5 to 17 cm |

**Why the last digits differ.** The LiDAR detector adds up each cell's points on the GPU, in no fixed order. On 120 frames, two identical runs gave other last digits in 116. With a fixed order all 120 were equal in every bit. So T4b's stored file cannot be made again bit for bit, by anyone. The program now uses the fixed order.

**The last step gives the same boxes twice.** T4b's fit, run two times on the same input, gave the same 18,028 boxes and scores in every bit. Still, the two files have different SHA-256 values, because loading and saving the boxes changes how they are packed: the same boxes, loaded twice and saved twice, already give two values. So compare boxes with `same.py`, not files. In the one-time test this does no harm: the boxes are made once, and their files are not written again.

**What it does to the scores: nothing.**

| | Strict 3D | BEV | Centre distance | Cars found |
|---|---:|---:|---:|---:|
| Checked scorer, T4b as stored | 35.70 | 62.86 | 55.76 | 74.59 |
| Checked scorer, T4b from the program | 35.70 | 62.86 | 55.76 | 74.59 |

The common evaluator gives the same picture: no measure changes by more than 0.0001, with and without the north-only rule. The SHA-256 of the stored T4b file (`595e0784...`) can therefore not be the mark for a right run. The mark is: same boxes but for such last digits, and the same scores.

## Time and memory

All 1,620 frames on the Jetson, one job at a time. This is the offline version. It is not a speed measurement for a live system.

| Step | Time | Memory taken at most |
|---|---:|---:|
| Set-up, with the fingerprints of all files | 11 s | |
| Unchanged detector (gives our trucks, buses and people) | 1,026 s | 1.9 GB |
| 2D boxes (YOLO) | 151 s | 1.0 GB |
| Our boxes with both LiDARs | 311 s | 0.8 GB |
| LiDAR detector | 203 s | 1.2 GB |
| T4b's fit | 113 s | 0.6 GB |
| **Together** | **1,815 s, 30 minutes** | **1.9 GB** |

Memory is the drop of the free memory of the whole board, looked at once a second. The board has 7.3 GB, and about 5.5 GB were free before. Without the unchanged detector the program takes 13 minutes.

One mistake was found on the way: the launcher loaded NumPy before the scripts could limit it to one thread, so five processes fought over six cores. The fit took 410 s instead of 113 s.

## The one-time test and its rehearsal

`one_time/one_time.sh` runs the whole test with one command, from raw points to the table. `--rehearsal` does the same with development frames 1327-1866 in place of the locked ones. The rules are in [`HELDOUT_PROTOCOL.md`](HELDOUT_PROTOCOL.md), in a pull request of its own.

**It ran through on the first try:** 2,017 s, of which 1,514 s for all boxes and 494 s for the table. Both set-up checks passed. Labels were opened only after every box had been made and hashed.

These scores are **not a result**, because T4b was chosen on these frames. Main scoring, 1,470 views of 27 cars:

| Frames 1327-1866 | Strict 3D | BEV | Centre distance | Cars found |
|---|---:|---:|---:|---:|
| Unchanged detector, south LiDAR | 0.00 | 0.00 | 1.34 | 12.86 |
| Unchanged detector, both LiDARs | 0.00 | 0.48 | 8.24 | 27.14 |
| PointPillars alone, both LiDARs | 8.37 | 19.21 | 33.84 | 49.59 |
| Ours with one LiDAR (`k01_no_seeds`) | 23.96 | 30.71 | 37.65 | 58.44 |
| Ours with both LiDARs (`t1_both`) | 21.32 | 26.96 | 35.37 | 60.75 |
| **T4b** | 24.69 | 34.12 | 44.41 | 72.59 |
| T4b and the second camera | 24.58 | 35.02 | 45.49 | 72.59 |

- T4b beat the unchanged detector with one and with both LiDARs, in both measures. Those claims held.
- **The chain then stopped at PointPillars alone.** Strict 3D was shown, centre distance was not: +10.6 in the main scoring, but +5.4 in the second scoring, with an interval from -0.35.
- So I split that claim, as the lead had asked for weak ones. Strict 3D stays third, centre distance comes fifth. In the new order the chain would stop at claim 5. `table.py` was changed after the rehearsal for this. I ran it again on the laptop, on the rehearsal's boxes. The second scoring is the same in every digit. In the main scoring no value for all frames moved by more than 0.015 points and no interval end by more than 0.024. The reason is the next point.
- **A flaw came to light: which file wins depended on the disk.** In the night recording some files of the north LiDAR have names only 1 ns apart, but different content. A decimal number cannot hold that difference, so the order of the disk decided. Laptop and Jetson then took different label files for 14 car views. The LiDAR points were the same on both, by luck. Three scripts now sort by file name. The list for the development frames did not change by a byte, and both machines now agree. `second_sensors.py`, an older study script that is not part of this chain, still sorts by time.

## Short recordings cost our versions points

T4b is an offline version: it looks at the whole recording. I made our four versions again from 11 development windows of 27 s, each alone (`windows.sh`), and scored the same frames twice. Mean of the windows, main scoring:

| | Strict 3D | BEV | Centre distance | Cars found |
|---|---:|---:|---:|---:|
| T4b by day, long recordings | 29.5 | 54.8 | 58.8 | 78.5 |
| T4b by day, 27 s alone | 22.3 | 42.2 | 52.0 | 61.8 |
| T4b at night, long recordings | 34.8 | 57.7 | 55.7 | 68.8 |
| T4b at night, 27 s alone | 36.6 | 57.9 | 55.9 | 68.8 |
| `k01_no_seeds` by day, long recordings | 22.6 | 41.1 | 56.0 | 73.5 |
| `k01_no_seeds` by day, 27 s alone | 19.5 | 37.3 | 47.5 | 53.9 |

- **It is uneven.** The worst day window lost 16 points in strict 3D, 31 in BEV, 13 in centre distance and 40 in cars found. Two of the eight lost 3 points or less everywhere.
- **The cars are still found.** T4b has a box near the same share of the cars as before. It is their scores that fall.
- **Why:** each car gets one score, the average over its whole visit. In a long recording, a car that waits far away at the red light gains from its drive past the mast. In 27 s only the waiting is seen. The median score of cars that hardly move falls from 0.56 to 0.32, and then false alarms rank above them.
- **Test of this:** I gave the boxes from the short windows the scores from the long recordings. Centre distance came back to 58.4 and cars found to 78.5. Strict 3D came back only to 26.0 and BEV to 45.4. So there the boxes are worse too: the heading of waiting cars also comes from the whole visit (see `SHORT_VISITS.md`; sizes do not differ).
- My first guess was wrong. I had thought that waiting cars disappear into the still background.

**What this means**

- T4b's scores in our notes (35.70 strict 3D, 55.76 centre distance) hold for recordings of one to two minutes. They must not be expected in the one-time test. At RESOLVE a recording lasts only 10 s, so I expect a larger loss there, but I did not test that. Whoever quotes the scores should name the length.
- I changed nothing. Another rule for the score would be a change of the candidate. If anybody wants one, it has to be decided and tested on development frames before the freeze on 17 January.
- The chances in the protocol were estimated again with these windows. The old estimate used boxes from long recordings and was too kind: it gave 100% to the claim that failed in the rehearsal.

## What was found while building it

- **The second camera's script opened label files** to read the names of its pictures. In the test this would have opened locked labels too early. A recording's k-th picture belongs to its k-th sweep: that gives the same picture on all 1,620 development frames, so no label file is needed.
- **`add_camera.py` would have crashed** in the test, because it divided by the number of night frames, and the locked recordings have none.
- **The camera moved a little between March and May.** At the end of s02 the picture is shifted by 2 to 4 px against s03. The earlier study had taken them as equal. The set-up check now corrects this.
- **The limit for the camera check was raised from 0.5 to 1 px**, because December's value came from a measurement in whole pixels. Measured properly, the night recording, whose calibration is known to be good, has 0.6 to 0.8 px left.
- **Close to the mast our road map is off.** Nearer than 20 m it lies 36 cm above the measured points, on 28 spots. I did not look into it. Only 201 of the 5,585 labelled car views (4%) are that near.
- **The check of the road height was wrong at first.** It failed on the night recording: the road seemed to lie 11.6 cm above our map, and the limit is 10. But a wet road answers from few places, and the map is not equally good everywhere. On the same spots the difference between night and day is 6.5 cm, which fits the points themselves (5.4 cm). The check now compares the same spots. The limit was not changed.
- **Intervals from half a minute of traffic are too narrow where few cars decide.** So every claim of the test must also hold without any one car. The protocol has the numbers.

## Both scorers take a frame range

`CHECKED_FRAMES="first end"` chooses the frames, `evaluate_checked/span.py` reads it, and frames below 540 are refused without the approval. Without it nothing changes: the scores of `t4b` and `k01_no_seeds`, the block weights of the intervals, the label files and the list of north-only cars came out the same as before, the files byte for byte.

## Not done or not checked

- The live version has its own program for now. It should read the same site file later.
- The program was not run at RESOLVE by me.
- The rehearsal ran once. `table.py`, `north_points.py` and `make_north_only.py` changed a little afterwards and were tested one by one, not in a new run. The protocol asks for one more rehearsal after the freeze.
- The rehearsal cannot test what is special about the locked recordings: dusk, and a recording with the code s01.
- Once, a command of mine listed the file names of recording s01. No file was opened and no name was printed. The script now refuses before it looks.
- One comparison of mine loaded the stored predictions of the unchanged detector for all 2,160 frames and compared the wrong entries. It printed frame names only, no boxes or scores.

## Files

| | |
|---|---|
| `final/final_both.sh`, `final/site_setup.py`, `final/run_site.py`, `final/tumtraf.json` | The program and TUMTraf's site file |
| `one_time/one_time.sh` | The one-time test and its rehearsal |
| `one_time/setup_check.py` | Is the set-up still right for a recording? Without labels |
| `one_time/v11.sh` | Version 11, each recording alone, and the two rows from its run. Needs `v11_maps/` beside it: `road.pkl` (`road_s03c.pkl`) and `places.pkl` (made with `--only s03 s04`), not in git |
| `one_time/camera2.sh` | The second question: cars from the second camera |
| `one_time/table.py` | The table with the verdicts |
| `one_time/windows.sh`, `one_time/power.py` | Our versions from short windows alone; the chance of each claim |
| `evaluate_checked/span.py` | The frames that are scored |

`site_setup.py`, `table.py`, `setup_check.py` and `span.py` run their self-test when called without arguments.

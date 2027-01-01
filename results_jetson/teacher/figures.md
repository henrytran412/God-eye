# Three figures for the paper

1 January 2027. Development frames 540-2159. No new version was scored; the live version's stored file (version 10) went through the table's scorers for the first time.

One command draws all three from the same predictions, scorer and kept jobs as the [comparison table](comparison-table.md): `python -m tables.figures` in `code/edge`, see [its guide](../../code/edge/tables/README.md). After the freeze only the two names of the final versions change. All values: common evaluator, cars labelled only for the north LiDAR excused, 95% intervals with 10 s blocks.

"Ours, offline" is T4b and "Ours, live" is version 10, which failed one of its marks.

## Steps

![Three panels with the average precision of four versions, from the unchanged detector to our best one](figures/steps.png)

*Keywords for the caption:* unchanged detector, then each step added to the row above; filled = gain over the row above shown with blocks of 2, 5 and 10 s; open = not shown; all frames.

- The first step brings most. In strict 3D the two later steps are not shown, in BEV both are, in centre distance only the last one.
- Overlapping intervals do not mean "no gain", because two versions see the same traffic. The filled marker tells it, from the paired comparison.

## Cars found against false alarms

![Share of cars found against false alarms per frame, by day and at night, for four methods](figures/found.png)

*Keywords:* within 2 m, one to one; every possible confidence limit; marker = one limit for day and night together, one false alarm per frame over all frames, the value in the table; vertical line = 95% interval; logarithmic axis. A curve ends where a method has no more boxes.

| At the marker: cars found (false alarms per frame) | Day | Night |
|---|---:|---:|
| Unchanged | 26.9% (0.42) | 5.2% (0.15) |
| CPD, adapted on DAIR | 25.7% (0.75) | 17.4% (1.05) |
| Ours, live | 73.1% (1.48) | 57.3% (0.12) |
| Ours, offline | 77.5% (1.31) | 65.8% (0.41) |

- **By day our offline version is not better everywhere.** With 0.1 false alarms per frame it finds 23% and the live one 31%. With 0.5 they are level. Some of its most confident boxes stand on no labelled car. I did not look into the reason.
- Over all frames, the unchanged detector and CPD make fewer than one false alarm per frame. So their marker is the end of their curve.

## The nine cars at night

![For three versions, the share of each night car's sightings that was found; the width of a car is its number of sightings](figures/night-cars.png)

*Keywords:* each block = one real car, as wide as its sightings; filled = share found at the same limit as above, not the order in time; right = all sightings. Numbers: [night-cars.csv](figures/night-cars.csv).

- **Two cars make up 578 of the 1,009 sightings (57%),** and 488 of the 664 that our offline version finds.
- From both LiDARs to the offline version 311 sightings are gained, 226 of them from car 1.
- Cars 3 and 8 are never found by any of the three.

I drew this as blocks instead of nine groups of bars. The width shows at once how few cars carry the night, which bars of equal width would hide.

## Checked

- The command stops if a curve's marker, the sum of the nine cars or the number of cars never found differs from the table's value, or if any text is smaller than 7 pt.
- I looked at every figure in colour and in grey. Each method has the same colour, line and marker in all three. The colours of the curves pass a test for colour-blind readers.
- With another file as the final version, a fifth step appears and the rest follows.
- No picture and no point cloud of the dataset is in them.

## Not checked

- The strict checked scorer is not drawn. Its values are in the table.
- At another width or font size the labels have to be looked at again.
- The paper's template may ask for another font. It is one line in `figures.py`.

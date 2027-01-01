# One command, one table

```bash
cd code/edge
export CHECKED_DATA=<folder described in evaluate_checked/README.md> NORTH_ONLY=$CHECKED_DATA/north_only.json
python -m tables --out <folder> --keep <folder outside Git>
python -m tables --out <folder> --keep <folder> --final NAME --live NAME     # with the final versions
python -m tables.scores                                                      # self-check, needs no data
```

It needs Python 3.10 or newer and NumPy. It writes `comparison.md`, `values.csv`, `changes.csv` and `differences.csv`, which hold numbers only. A missing prediction file stops it with the file's name.

- **Both scorers.** The checked scorer (`evaluate_checked`) and the common evaluator (`evaluate`), each with and without the rule that excuses cars labelled only for the north LiDAR.
- **Intervals.** 10,000 random choices of time blocks for each block length (2, 5 and 10 s). Every version gets the same choices, so any two versions can be compared.
- **"Cars found, one limit"** uses one score limit for day and night, with one false alarm per frame over all frames. `found_own_limit` in the CSV gives each recording its own limit.
- **Time.** 23 minutes with 4 processes for 12 versions on a busy laptop. Finished versions are kept in `--keep` and used again as long as the predictions, the labels and the scoring code are the same. A new version then takes a few minutes. `--draws 100` gives a quick look.
- **Check against our notes.** `quoted.csv` holds numbers copied from the notes in `results_jetson/teacher`. `differences.csv` lists every one that is not the same after rounding.

To add a row, add a line to `STEPS`, `FAILED` or `PUBLISHED` in `__main__.py`.

## Three figures

```bash
python -m tables.figures --out <folder> --keep <the same folder as for the table>
python -m tables.figures --out <folder> --keep <folder> --final NAME --live NAME     # with the final versions
```

It needs Matplotlib too. It writes `steps`, `found` and `night-cars` as PDF and PNG, 3.5 inches wide, and `night-cars.csv`. The values come from the table's kept jobs, and it stops if a curve does not pass through the table's value. All three use the common evaluator with the north-only cars excused. What they show: [figures.md](../../../results_jetson/teacher/figures.md).

# Version 11: the repaired road map and the driving directions, prepared but not scored

1 January 2027. Frames 540-2159. **Nothing here was scored.** The lead's word starts the one score.

## What is in it

| Part | What it does | Gate without labels |
|---|---|---|
| Repaired road map (`road_s03c.pkl`) | The old map was 0.34 m too high in a ring around the mast, so cars there float | passed (#42) |
| Driving directions (`places.py`) | A car that waits and is not seen driving takes the direction in which others drove there | passed (#45) |
| RF-DETR as image detector | Only if it passes its own gate by 3 January, evening | open |
| Higher scores for waiting cars (`--steady`) | **Stays off,** its gate failed (#38) | failed |

**What to expect:** both repairs were justified without labels. So the score is a guard against harm. I expect little in the long recordings: by day only few drivers are left for the map there. The gain should show in short recordings, if anywhere.

## The marks

Fixed by the lead on 1 January, 05:20, before any score, and written here before the first box of version 11 was made:

1. **The reference is T4b, made in exactly the same way as version 11:** each recording alone. If that is not the stored T4b, it is scored too. It is a reference, not a version.
2. **Full development recordings,** both settings of the north rule. The checked scorer decides, the common evaluator is shown beside it. Strict 3D, BEV and centre distance are each not shown worse and at most 0.5 lower. Night cars found at one limit are at most 1 point lower, also without the biggest car.
3. **Short recordings,** because both final tests are short: the 11 windows of 27 s, both versions made from each window alone. By day the mean strict 3D is higher, and it is higher in at least 5 of the 8 day windows. Centre distance is at most 0.5 lower. At night strict 3D is at most 1 lower. The map leaves out everybody who is seen in the window.
4. **If 2 and 3 hold, version 11 is the offline version for the freeze.** Otherwise T4b stays, and no part goes in alone: no version is left to find out which one it was.

**Open before the score:** mark 3 does not say which scorer decides, and in how many settings. That has to be fixed first, because the two scorers often disagree on single windows.

## The recipe

`final/alone.sh` calls the one program (`final_both.sh`) for each recording or window alone. It has two switches, and without both it is T4b:

```bash
# inside the container on the Jetson
OUT=v11 ROAD=road_s03c.pkl PLACES=places_s03s04.pkl bash final/alone.sh 540 564 564 1597 1597 2160
```

- **`ROAD`** sets the road for every step, also the road plane of the LiDAR detector. Detector boxes from another road map are refused.
- **`PLACES`** is the map of driving directions, made from s03 and s04 with the repaired road map. The end of s02 stays out, because it shows cars of the locked frames. The same file will serve the locked frames.
- Steps that look at single frames and use neither switch (the unchanged detector, the 2D boxes) can be cut out of a stored run.

RESULTS

## How it will be scored

| Mark | Program in `evaluate_checked/` |
|---|---|
| 2, scores and intervals | `score_fixed.py`, `compare_fixed.py NEW REF`, each with the list of north-only cars and with an empty one |
| 2, night cars at one limit, and without each car | `one_limit.py NEW REF` |
| 2, beside it | `python -m evaluate`, both settings |
| 3 | `windows.py NEW REF`, all four settings in one call |

`windows.py` is new. I tested it on two versions that were scored before (T4b and December's version). It gives the same numbers as my earlier windows.

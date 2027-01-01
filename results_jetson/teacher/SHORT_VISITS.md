# A fairer score for cars that wait in short recordings

1 January 2027. No label was used and no version was scored. Frames 564-2159 only.

**In short:** T4b loses points in short recordings because cars that wait at the red light get too low a score. One simple rule repairs most of that. In the check, T4b from 27 s and from 10 s agreed clearly better with T4b from the long recordings. **But the gate is not passed as I had written it:** one of its four conditions fails. Two cars cause this, and the long recordings cannot judge them. The lead has to decide.

## What goes wrong

T4b gives a car one score for its whole visit, the mean of all its views. I compared the scores from short windows with those from the long recordings, car by car, on the first half of the windows:

- **A visit that lies fully inside the window keeps its score** (0.003 off on average, by day).
- **A moving car whose visit is cut** keeps it nearly too (less than 0.04 off on average).
- **A car that waits while the window begins or ends** gets 0.12 too little. In the long recording it gains from its drive past the mast. In the window only the waiting is seen.
- **But not every waiting car.** If it is seen without a gap, the long score is much higher, for example 0.77 instead of 0.40. If it comes and goes, the long score is just as low.

## The rule

Only for one of our cars that waits while the recording begins or ends:

    score = 1 - (1 - score)^(1 + e)      e = seconds of sight / 10 - number of gaps, kept between 0 and 1

- **The reason:** all its views repeat one look from one spot. Steady sight is then evidence of its own. After 10 s it counts as a second, independent look. Our chain already joins two detectors by this formula.
- **Every gap takes 10 s away.** A box that comes and goes is at the limit of what the sensors see, and more waiting does not change that.
- **One number, 10 s.** In the first half, everything from 7 to 20 s gave the same result.
- No box moves. Whole visits, moving cars and the detector's cars keep their scores.

**Rejected on the first half:** filling up a cut visit with typical views, the mean of the best views, correcting each view for its distance, a fixed bonus. The first three made the order worse than today's mean. A version without the gaps raised wrong cars.

## The check

The gate was written and pushed before the second half was opened: [`SHORT_GATE.md`](SHORT_GATE.md), commit c3d6ed1. Cars that are in both halves are left out.

- **Order:** rank correlation with the scores from the long recordings.
- **Best half:** share of the long version's better half that is also in the short version's best.

| Second half | Order, today | New | Best half, today | New |
|---|---:|---:|---:|---:|
| Day, 27 s (3 windows) | 0.692 | **0.788** | 0.713 | **0.756** |
| Day, 10 s (9 windows) | 0.651 | **0.787** | 0.720 | **0.746** |
| Night, 27 s (1 window) | 0.463 | 0.463 | 0.736 | 0.736 |
| Night, 10 s (3 windows, the rule acts in 1) | 0.669 | 0.669 | 0.926 | 0.926 |

| Condition | Asked | Found | |
|---|---|---|---|
| 1. By day, at 27 s and at 10 s | order +0.02, best half not under -0.02 | +0.096 and +0.136; +0.043 and +0.026 | holds |
| 2. Car by car | two thirds of the raised cars come closer, median distance halved | **2 of 4 cars; 0.135 to 0.09** | **fails** |
| 3. At night | not worse by more than 0.005 | no change | holds |
| 4. Long recordings | same boxes, order 0.98, best half 0.95 | same boxes; 0.998 and 1.000; 0.990 and 1.000 | holds |

If every window counts for itself instead of every car, 7 of 12 come closer and the median distance falls from 0.21 to 0.08.

**The four cars of condition 2**

| Car | Waits | Window | Today | New | Long recording |
|---|---|---|---:|---:|---:|
| 240 | 22 s, 41 m away | 27 s from 1097 | 0.42 | 0.65 | 0.71 |
| | | 10 s from 1147 | 0.72 | 0.85 | 0.71 |
| | | 10 s from 1297 | 0.38 | 0.61 | 0.71 |
| 242 | at least 10 s, 37 m away* | 27 s from 1097 | 0.58 | 0.79 | 0.77 |
| | | 10 s, four windows | 0.44 to 0.53 | 0.59 to 0.76 | 0.74 to 0.77 |
| 257 | until the recording ends, 78 m away | both windows | 0.45 | 0.58 | 0.45 |
| 270 | until the recording ends, 43 m away | both windows | 0.59 | 0.66 | 0.58 |

\* Cars that stop one after the other at the same place count as one here.

**Cars 257 and 270 cannot be judged.** They still wait at frame 1596, where the long recording itself ends. So it sees no more of them than the window does, and its score is as incomplete. I should have left such cars out when I wrote the gate. I did not, so the gate stays failed as written. Without them the day's order rises from 0.682 to 0.787 at 27 s and from 0.641 to 0.784 at 10 s. I worked that out only afterwards.

**How strong is this?** Weak by number, and I wrote that down before. Only two cars of the second half can really test the rule by day. Both come much closer. One window of car 240 overshoots (0.72 to 0.85).

In the first half, where the rule was chosen, with all cars:

| First half | Order, today | New | Best half, today | New |
|---|---:|---:|---:|---:|
| Day, 27 s | 0.888 | 0.952 | 0.826 | 0.979 |
| Day, 10 s | 0.812 | 0.925 | 0.753 | 0.954 |
| Night, 27 s | 0.956 | 0.956 | 0.988 | 0.988 |
| Night, 10 s | 0.780 | 0.830 | 0.947 | 0.947 |

Without the cars of both halves there is no gain left at 27 s (0.963 before and after). At 10 s the order still rises (0.895 to 0.930), but the best half falls a little (0.942 to 0.928).

## Sizes and headings

Diagnosis only, on the first half. I built no rule.

- **Sizes never differ.** They come from DAIR, not from the visit. I had written the opposite in `CANDIDATE.md`; it is corrected there.
- **Headings differ, for the same waiting cars.** By day 66% of their boxes at 27 s and 70% at 10 s are turned by more than 5 degrees, 16% by more than 20. About a quarter of them stand more than 0.2 m elsewhere. For moving cars and whole visits it is 2 to 4%.
- **Why:** the long version takes the heading from the drive before or after. The window has only the fit to the points.
- **An idea, not tested:** cars mostly stand in the direction in which others drive there. Our chain already uses this inside one recording. A short recording sees few others, so a map of driving directions from earlier recordings could help, like the road map.

## How it was done

- `laptop_window.py` runs T4b's own scripts on the laptop for any window. **Proof:** window 891-1160 is equal to the Jetson's in all 3,187 boxes, bit for bit.
- `replay.py` scores the stored visits by another rule. Today's rule gives the chain's boxes back to 4e-8. The new rule gives the same scores as the chain's own code.
- `agree.py` has the two measures, `gate.py` the gate. `replay.py` and `agree.py` run a self-test when called without arguments.
- The long recordings made on the laptop have 8,363 cars by day, the stored T4b 8,361. Their order agrees to 1.0000.
- **To switch the rule on:** write `--georank --steady 10` into `final/RANK`. Without it nothing changes.

## Not checked

- **No label was used, so I do not know whether the real scores rise.** Agreement with the long version is not the same as being right.
- False alarms that stand still and are seen without a gap are raised as well. In the second half, boxes that only the window has were raised twice at 27 s, one box each.
- RESOLVE was not tried. There every recording lasts 10 s, so most visits are cut.
- For 27 s by night there was nothing to test: no waiting car was raised there in either half.
- **At night something else is open.** In the second half the agreement is low with both rules (0.46). The window from 1890 adds 143 weak boxes, mostly with scores of 0.2 to 0.4, that the long version does not have, among 576 in all. I did not find out why.
- For the older 27 s windows I knew the loss with labels from the last task, also in the second half. I did not use it.

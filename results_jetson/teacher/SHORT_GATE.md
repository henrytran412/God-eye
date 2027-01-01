# The gate for version 11, written before the check was opened

1 January 2027. No label is used. Teacher: T4b from the long recordings, on the same frames.

## The rule

T4b gives a car one score, the mean of its views. This stays. One case is new:

- **Who:** one of our cars that waits (`geom.is_still`) while the recording begins or ends, so that the recording cuts its visit.
- **What:** score = 1 - (1 - score)^(1 + e), with e = seconds of sight / 10 - number of gaps, kept between 0 and 1.
- **Why:** if only the waiting is seen, all views repeat one look from one spot. Steady sight is then evidence of its own. After 10 s it counts as a second, independent look, by the formula that our chain already uses for two detectors. A box that comes and goes is at the limit of what can be seen. So every gap takes 10 s away.
- **One number: 10 s.** In the first half all values from 7 to 20 s gave the same result.

Whole visits, moving cars and the detector's cars keep their scores. No box moves.

## The windows

| | First half, for choosing | Second half, for the check |
|---|---|---|
| Day, 27 s | from 564, 673, 782 | from 1097, 1212, 1327 |
| Day, 10 s | from 564, 664, 764, 864, 964 | from 1097 to 1497, every 50 frames |
| Night, 27 s | from 1597 | from 1890 |
| Night, 10 s | from 1597, 1682, 1767 | from 1890, 1975, 2060 |

Cars that the long recordings show in both halves are left out of the check (7 by day, 5 at night).

## Two measures

- **Order:** rank correlation of the two scores over all car boxes. A box that only one version has counts as score 0 in the other.
- **Best half:** the teacher's better half of boxes. How many of them are in the short version's best, for the same number?

They are taken over the windows in which the rule changes a score. In all others nothing can change.

## The gate

All four must hold in the second half:

1. **By day at 27 s and at 10 s:** the order rises by at least 0.02, in each. The best half does not fall by more than 0.02.
2. **Car by car:** of the cars with at least 10 boxes whose score rises by at least 0.05, at least two thirds come closer to their long score. Their median distance to it is at least halved.
3. **At night at 27 s and at 10 s:** order and best half do not fall by more than 0.005.
4. **In the long recordings:** the same boxes at the same places, order at least 0.98, best half at least 0.95.

If the rule changes nothing at 27 s, the gate is not passed: then the second half has shown nothing.

## What I know before I open it

- **The check is weak by day.** I counted the waiting cars in the long recordings, without applying the rule. Only three cars wait in the second half and are not in the first: one for 22 s, one for 10 s, and one far away, which is often lost. At 27 s the check hangs on about one car.
- In the first half the order rises from 0.888 to 0.952 at 27 s and from 0.812 to 0.925 at 10 s, if all cars count. Without the cars of both halves it is 0.963 and 0.963 at 27 s, and 0.895 and 0.930 at 10 s. So the gain comes from few cars, here too: eleven cars wait, and seven of them are seen without a gap in at least one window.
- **I am not fully blind.** For the last task I scored older windows of 27 s with labels, also in the second half. I knew that recordings from 1109 and 1218 lose points and that 1327 hardly does. I did not use that here.
- Three earlier forms failed in the first half: filling up a cut visit with typical views, the mean of the best views, and correcting for the distance. Each made the order worse than today's mean. A first form of this rule without the gaps raised wrong cars too.

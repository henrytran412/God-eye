# The gate for driving directions, written before any heading of a waiting car was compared

1 January 2027. No label is used. The lead set the conditions and agreed to the design beforehand.

## The problem

In a short recording, a car that waits and is never seen driving has no direction of travel. Its heading comes from the few points on it. In the first half of the windows, by day, about two thirds of these boxes were turned by more than 5 degrees against the long recording.

## The rule

**A map of driving directions**, made beforehand from earlier recordings, without labels, as part of the set-up like the road map (`final/places.py`). A car that waits takes the direction in which others drove at its place.

- **For whom:** only for a visit that is not seen driving (no 3 m of way within 2.2 s) and has at least 3 LiDAR fits.
- **Which direction:** of the drivers who passed within 3 m, those nearest to the car's own fitted heading, and all others within 15 degrees of them. Their mean counts.
- **Hands off:** nobody passed near, or the drivers' direction is 30 degrees or more away from the fit. Then nothing changes.
- The direction leads the box fit and is the heading in the end. It is used for our own cars and for the detector's cars.
- **No car can confirm itself:** every driver who is seen in the frames of the run is left out of the map.

Off by default. With no map, or an empty one, a test window came out equal in every bit.

## The constants, and what driving cars say about them

Driving cars show their true direction by their path. I hid it and asked the map: 54 cars in pieces of 10 views, none of the judged cars among them. Error by car:

| By day, 51 cars | Median | Over 5 deg | Over 15 deg |
|---|---:|---:|---:|
| Our fit alone | 6.5 | 71% | 10% |
| **With the map** | **2.6** | **18%** | 6% |

This table is without the 30 degree limit. With it the median of all 54 cars is 2.8.

| Constant | Value | From | What the driving cars say |
|---|---|---|---|
| How near a driver passed | 3 m | Hulk's live version and `headings.py` | 1.5 to 5 m: median 2.2 to 2.6, so about the same |
| Drivers who go the same way | 15 degrees | Hulk | 8 and 25: median 2.8 and 3.0, so about the same |
| Driving means | 3 m within 2.2 s | Hulk | Not tested: it defines their truth |
| Hands off from | 30 degrees | Mine, from the driving cars | 30 spoils 1 of 54 cars, 45 or no limit spoils 2, 20 spoils none; the medians are 2.9, 2.8, 2.6 and 2.6 for 20, 30, 45 and none |
| A driver counts in the map | from 10 driving views | Mine, not varied | |

With the detector's heading in place of our fit the map does equally well (2.6). So I took the simpler one.

**One consequence:** a box that is turned by 45 degrees stays as it is, because of the 30 degree limit. The lead has seen one such box at the second intersection.

## The check

- **No split.** Nothing was chosen on a waiting car, so all of them can be judged.
- **Windows:** the 28 windows of 27 s and 10 s from [`SHORT_GATE.md`](SHORT_GATE.md).
- **The map:** from the long recordings (95 drivers: 6 in the end of s02, 84 in s03, 5 in s04), without everyone seen in the window.
- **Truth:** the direction in which the long recording sees the car drive, at the moment nearest to the box. Shown beside it: the heading of the long recording's own box.
- **Judged cars:** they wait in a window and are not seen driving there, they have at least 10 boxes, and the long recording sees them drive. Each car counts once, with the median over all its boxes.

| | Cars (visits of the long recordings) | Places |
|---|---|---:|
| Day, 11 | 57, 58, 64, 87, 174, 188, 214, 220, 238, 240, 242 | 7 (cars within 3 m of each other are one place) |
| Night, 5 | 5, and found by the detector only: 10160, 10173, 10241, 10298 | 4 |

Car 10162 (day, found by the detector only) fits as well. I forgot it when the list was agreed. It is shown and not counted.

**Drivers in the map at these cars:** 2 to 10 by day. At night 11 or 12 for cars 5 and 10241, 4 for car 10173, and **none for 10160 and 10298**. There the rule must do nothing.

## The gate

Day decides. All must hold:

1. At least **8 of the 11** day cars come closer to the truth.
2. Their median error is at least **halved**.
3. **At most one** day car that was right (within 5 degrees) is turned wrong by more than 10 degrees.
4. At night the median error is not higher.

One look. If it fails, the rule is out. Also reported, without a mark: the centres, how many cars get no direction, and what changes in the long recordings, where it should be nearly nothing.

## What I know before the look

- From the last task I know how many boxes of waiting cars are turned in the first half, as shares only. I know neither the cause nor any result with a map.
- Hulk's constants were set against T4b's headings on the same frames.
- The cars stand in few places, mostly in two queues. They are not 11 independent cases.

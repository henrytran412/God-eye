# Better headings for waiting cars in short recordings: a map of driving directions

1 January 2027. No label was used and no version was scored. Frames 540-2159 only.

**In short:** in a short recording, a car that only waits gets a poor heading, because nothing shows where it drives. Now it takes the direction in which other cars drove at its place. **The gate is passed:** 9 of 11 day cars come closer to their true direction, and the median error falls from 11.6 to 2.8 degrees. No car that was right is spoiled. The rule is off by default. Whether it goes into version 11 is the lead's decision.

## The rule

The rule, its constants and how driving cars back them are in the gate, [`HEADING_GATE.md`](HEADING_GATE.md). It was pushed before any heading of a waiting car was compared (commit 2f535c7). In short:

- **The map** holds the driving directions of cars in earlier recordings, without labels. It is made once, like the road map.
- **Used only** for a car that is not seen driving and has at least 3 LiDAR fits.
- **Hands off** if nobody passed within 3 m, or if the drivers' direction is 30 degrees or more away from the car's own fit.
- **No car confirms itself:** whoever is seen in the frames of the run is left out of the map.

The idea and three of five constants come from Hulk's live version (#36).

## The gate

| | Asked | Found | |
|---|---|---|---|
| Day cars that come closer | at least 8 of 11 | **9 of 11** | holds |
| Their median error | at least halved | **11.6 to 2.8 degrees** | holds |
| Right within 5 degrees, now wrong by more than 10 | at most 1 | **0** | holds |
| Night, median error | not higher | 26.8 to 13.8 degrees | holds |

Every car counts once. Truth is the direction in which the long recording sees the car drive, at the moment nearest to the box.

| | Car | Place, m | Boxes | Drivers in the map | Error today | New |
|---|---:|---|---:|---:|---:|---:|
| Day | 57 | 57, 13 | 103 | 5 to 9 | 23.1 | 23.1 |
| Day | 58 | 24, -29 | 100 | 9 | 11.6 | **0.6** |
| Day | 64 | 21, -29 | 74 | 8 | 2.5 | **1.0** |
| Day | 87 | 43, 7 | 23 | 3 | 8.6 | **2.8** |
| Day | 174 | 50, 7 | 524 | 5 to 6 | 13.7 | **13.4** |
| Day | 188 | 28, -28 | 158 | 4 to 6 | 19.3 | **1.0** |
| Day | 214 | 28, -28 | 29 | 2 to 3 | 0.3 | 6.9 |
| Day | 220 | 32, -29 | 1,347 | 3 to 7 | 31.8 | **3.3** |
| Day | 238 | 24, -27 | 399 | 8 to 9 | 17.9 | **7.0** |
| Day | 240 | 22, -34 | 502 | 7 to 10 | 8.1 | **2.3** |
| Day | 242 | 25, -34 | 357 | 4 to 6 | 6.9 | **1.8** |
| Night | 5 | 21, -27 | 200 | 11 | 6.1 | **0.1** |
| Night | 10160 | 55, -20 | 80 | none | 31.6 | 31.6 |
| Night | 10173 | 49, 11 | 257 | 4 | 26.8 | **13.8** |
| Night | 10241 | 52, 9 | 4 | 12 | 30.6 | 45.7 |
| Night | 10298 | 54, -20 | 62 | none | 12.6 | 12.6 |
| *Not counted* | 10162 | 56, 9 | 45 | 4 | 1.3 | 10.5 |

- **Two of the 16 get no direction,** 10160 and 10298 at night. There the rule does nothing, as it should.
- **Car 174 comes closer by 0.3 degrees only.** Without it the count is 8 of 11, which still passes.
- **Car 10162** was forgotten when the list was agreed, so it does not count. It gets worse. With it, it would be 9 of 12 and one spoiled car, which would still pass.
- **Against the long recording's own boxes** the picture is the same: 10 of 11 day cars come closer, car 214 too.
- **The centres** come closer for 6 of 11 day cars, by 3 to 12 cm. One is 1 cm worse, four stay.
- 35 of 3,616 day boxes have no box within 1 m any more.
- **The cars are not 11 independent cases.** They stand in 7 places, mostly in two queues.

**Why cars 57 and 174 get nothing out of it:** they stand 50 to 60 m away and have almost no LiDAR fits, so the rule does not act, or hardly ever. The map would know better: all drivers there go the same way, within about 15 degrees. So where all drivers agree, the car's own fit may not be needed. I saw this after the look, so I did not change the rule.

## The long recordings

Each long recording was made again, with the map from the other ones.

| | By day (1,033 frames) | At night (563 frames) |
|---|---:|---:|
| Drivers in the map | 11 | 90 |
| Boxes, before and after | 8,363 and 8,345 | 2,668 and 2,619 |
| Turned by more than 5 degrees: cars seen driving | 0.1% | 16.8% |
| Turned by more than 5 degrees: cars never seen driving | 16.2%, 12 cars | 12.0% |
| Order of the scores | 0.997 | 0.922 |

- **By day nearly nothing changes** for cars that are seen driving. The others are waiting cars, which the rule is made for.
- **At night it is mainly one car.** Number 10173 has 229 of the 254 turned boxes of "driving" cars. It waits most of the time, and its error falls from 25 to 13 degrees.
- **The night changes more than I expected.** 180 of its 2,668 boxes have no partner within 1 m. They are weak far boxes of the LiDAR detector, whose fit follows the heading.

## What to know before it is used

- **One run over all development frames shows nothing.** All drivers are then seen in the run and left out of the map. Each recording has to be run alone, and by day only 11 drivers remain. So the gain shows in short windows, not in the long recordings. This matters for the marks of version 11.
- **For the locked frames** the map is built with `--only s03 s04`. The end of s02 (frames 540-563) must stay out, because it shows cars that are also in the locked part. The check here did use its 6 drivers.
- **At RESOLVE** the map can come from all unlabelled recordings there. The run's own frames are left out by their numbers.
- **The map** is made from `boxes.props` of a finished run, so it has to be made again with the repaired road map (#42).

## The 143 weak boxes at night

I had asked why T4b adds 143 weak boxes in the window from 1890. **It does not add more, it places them differently.** Of all cars, 385 boxes of the window have no partner within 1 m, and 379 of the long version. Two thirds of them lie only 1 to 2 m apart.

- **Not the background:** with the long recording's background in its place, 2% of the fitted boxes move. With the other tracks, 26% do.
- **It is the tracker.** The input is the same. But every night window that starts in the middle of the recording links 6 to 12% of the weak far boxes differently. One that starts with the recording: 0%. There are rows of cars 50 to 65 m away, close together and often lost, so the links depend on where the tracker starts.

## Also found

**NumPy 2.4.0 on the laptop loses 2.8 kB with every `np.diag` call.** Our tracker calls it very often. The gate script grew to 7.9 GB. With NumPy 2.5.5 it needs 0.3 GB and gives the same result. The Jetson has another version (1.26), which I did not test for this.

## How to run it

- `final/places.py` makes the map, and runs its self-test without arguments.
- The site file gets a key `places`. Without it nothing changes: a test window came out equal in every bit.
- **Proof on the Jetson:** the real program with the map, on day frames 1197-1296, gives all 1,378 boxes of the laptop's window, equal in every bit. The map made there has the same 95 drivers.
- `short_visits/heading_gate.py` is the gate. `PLACES=places.pkl laptop_window.py` makes the windows.

## Not checked

- **No label was used.** I do not know whether strict 3D rises.
- RESOLVE was not tried. The lead has seen a waiting car there that is turned by about 45 degrees. The 30 degree limit would leave it as it is.
- The constants for "driving" (3 m within 2.2 s) were taken from Hulk without a test of my own, because they also define the truth here.

# The offline road map was too high around the mast

1 January 2027. Frames 540-2159. No labels were used, and nothing was scored.

**The road map of our offline versions (`road_s03b.pkl`) is about 0.34 m too high in a ring around the mast, 5 to 20 m from it.** The December version, T1 and T4b all use it, so the boxes of cars there float. The repair changes 171 of 1,634 cells, those where steady returns prove the map wrong and a few blind cells between them. Everything else stays bit for bit the same. It passes a gate that was written before building.

**It is the fifth rule I tried.** The first four rebuilt the whole map and missed the gate.

## What was wrong

Near the mast the lowest beam of the LiDAR passes above the road. Cells there only ever see cars, and their "lowest returns" rise towards the mast, from -1.8 m up to +1.5 m. `roadmap.py` then makes two mistakes:

1. Its plane test fits the real road and these false cells together, and writes the height of the tilted plane into the good cells beside them.
2. Its growing step had left such cells out, but takes them back one after the other, because each step is small.

Running `roadmap.py` again on the same sweeps gives the stored map exactly (1,634 cells, difference 0), so this is the cause and not a guess.

**An example:** at x 17, y -8 the map says -1.85 m. More than 3,000 returns of the day recording lie at -2.30 m, and the other two recordings agree.

## The check

`road_steady.py` compares a map with the lowest height that a cell sees steadily: a return within the same 10 cm in at least half of the sweeps. Cars come and go, the road stays. The reference cells are those in which 258 sweeps of s03 that the map does not use and the 24 sweeps of s02, two months earlier, agree within 5 cm (853 cells).

| | Stored map |
|---|---:|
| Reference cells compared | 764 |
| Off by more than 15 cm | **108 (14.1%)**, 103 of them too high |
| The ring (x 5 to 20, y -22 to 7) | 71 cells in one piece, +0.34 m |
| Other places | small ones of 1 to 7 cells, hardly any car on them |

One place looks wrong but is not: near (31, -29) a car stood for most of the day recording, so its returns are steady too.

## The repair

`road_repair.py`, one rule for the whole map, proposed by the lead after the first four had failed:

- **Corrected:** a cell whose steady height is more than 15 cm below the stored one takes the steady height (117 cells). Only below, because a return can lie on a car, but never under the road.
- **Blind cells in the ring:** a cell that sees nothing steady, with at least 3 corrected cells within 3 m, takes the plane through the measured cells within 3 m, if there are at least 8 (54 cells).
- **All others** keep their value. No cell is added or removed.

| Gate | Mark | Result |
|---|---|---|
| 1. Reference cells off by more than 15 cm | at most 1% | **0.8%** (6 of 764; was 108) |
| 2. Cells that were right move less than 3 cm | at least 98%, none over 8 cm | 100%, largest 1.8 cm. Nearly so by construction |
| 3. The same repair from the unused sweeps | 90% within 3 cm, at most 1% off by more than 15 cm | 0.0 cm, 0.4%. Among the changed cells alone: 2.1 cm, 4.0% |
| 4. Under the car that stood for most of s03 | less than 5 cm | 0 cm |
| 5. T4b cars whose own cell has a height | at least 3,525 | 3,525 |
| 6. Heights borrowed from the nearest cell | not worse than stored | median error 0.128 to 0.096 m, off by more than 15 cm 43% to 36% |

**The gate was changed twice, both times by the lead and before the result of the rule it judged:** point 6 was added after the third rule, first as "as good as a measured height". After the fourth rule it became "not worse than stored", because this data cannot measure the road there.

## The rules that failed

| Rule | Point 1 (at most 1%) | Point 2 (at least 98%) | Why it failed |
|---|---:|---:|---|
| 1. The plane leans on the lower surface | 4.1% | 88.2% | Pulls kerbs and islands down |
| 2. Cells seen in fewer than 5% of the sweeps do not vote | 1.7% | 96.3% | Narrow miss. Also moved 190 far day boxes by 0.25 m without any proof |
| 3. The same, but they may join later | 3.6% | 96.5% | False cells get in again |
| 4. Steady heights count more than the plane, north LiDAR where the south is blind, far cells filled | 1.3% | 94.6% | Narrow miss, and the filled heights are not good enough |

## Known error that stays: far from the map

768 of T4b's 5,459 cars stand 2 m or more from any cell of the map, 547 of them 5 m or more. They take the height of the nearest cell, although the road slopes. Between 5 and 10 m this is about 0.2 m too low.

- A plane through the 60 nearest cells has no bias, but 90% of its heights are only within 0.20 m at 5 to 10 m, and 0.5 m beyond 10 m.
- The smooth surface that `roadmap.py` fits is worse than the nearest cell.
- The roofs of passing cars do not help. With the few points a car has out there, the roof comes out 3 to 9 cm too low, and one in ten is off by more than 0.6 m.

## What changes in T4b

T4b was made again on the laptop with the repaired map. The same run with the stored map gives T4b exactly (11,360 boxes, difference 0), so every change below comes from the map. Boxes above 0.45:

| | Day | Night |
|---|---:|---:|
| Boxes compared | 4,733 | 670 |
| Bottom moves by more than 3 cm | 445 (9.4%) | 176 (26.3%) |
| Bottom moves by more than 10 cm | 395 (8.3%), one of them up | 91 (13.6%), none up |
| Bottom moves by more than 30 cm | 284 (6.0%) | 22 (3.3%) |
| Place moves by more than 10 cm | 354 | 15 |
| Heading moves by more than 5 degrees | 44 | 0 |
| New above the cut, gone below it | 20, 7 | 31, 0 |

Where the bottom moves by more than 10 cm:

| | Boxes | Median |
|---|---:|---:|
| Day, near the mast (x under 25) | 323 | -0.5 m |
| Day, x 50 to 60, height borrowed from a corrected cell | 56 | -0.26 m |
| Day, elsewhere | 16 | -0.2 m |
| Night, x 40 to 50, own height | 59 | -0.23 m |
| Night, near the mast | 28 | -0.44 m |
| Night, x 50 to 60, borrowed | 4 | -0.29 m |

- **Near the mast the returns prove the new height.** The boxes stood half a metre above the road.
- **The 59 night boxes fit an open point of the T4b note:** there the dry recording said that boxes at this spot are 0.27 m too high.
- **The 60 borrowed ones are not proven.** Their nearest cell was wrong and is right now, but the road between that cell and the car was not measured.

## Not done or not checked

- **No score.** Whether strict 3D gets better is open. It belongs to the scored run of version 11.
- The live versions do not use this map. They have one from s02 with both LiDARs. I checked it with the same sweeps: it is right in the ring. 6% of its cells are off by more than 15 cm, nearly all of them lower than the returns, as under objects and kerbs.
- T4b was remade with the stored boxes of the LiDAR detector. They were made with the road plane of the old map, and the detector did not run again.
- The steady height needs many sweeps: 871 of the 1,634 cells have one. The others are neither proven right nor wrong.
- At night (s04) the steady road heights lie about 7 to 12 cm higher than in the dry recordings, and far fewer cells have one. I did not look for the cause.

## Run it

```bash
cd code/edge/jetson_patches/exp
python road_steady.py road_s03b.pkl 'unused_sweeps/*.npy' --also 's02_sweeps/*.npy'      # the check
python road_repair.py road_s03b.pkl 'map_sweeps/*.npy' --out road_s03c.pkl               # the repair
```

Sweeps are south LiDAR points as `.npy`, (n, 3) in the map's frame. Without arguments both run their self-tests.

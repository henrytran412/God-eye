# Why does the detector fail at two places?

1 January 2027. Numbers and keywords for the paper. Unchanged detector (V2XFusion, INT8, trained on DAIR), camera's own LiDAR.

**First: only TUMTraf has a score.** At RESOLVE no label of the test is open. That the detector fails there is **not shown**. We have a count of its sure cars on one recording.

| | TUMTraf | RESOLVE | Source |
|---|---|---|---|
| **Strict 3D / centre distance** | 1.3 / 7.4 (common evaluator). DAIR: 53.6 / 95.3 (training), 55.3 / 95.1 (validation) | open | [table](../teacher/comparison-table.md), [DAIR_TEST](DAIR_TEST.md) |
| **Share of our cars it has, without labels** | 20% | 36% as shipped, 78% with brightness matched | SITE.md, section 4 (#37) |

## One line per cause

"Costs" = change on 600 DAIR sweeps that get this property, strict 3D / centre distance, in points. Training sweeps first, validation sweeps second.

| Cause | TUMTraf against DAIR | Costs | How sure | RESOLVE against DAIR | Costs | How sure | Source |
|---|---|---|---|---|---|---|---|
| **Brightness of the points** (median in the picture, DAIR 20) | 8, factor 0.4 | -0.3 / +0.1; validation: +0.1 / -0.1 | **Measured on both sets.** Matched at TUMTraf itself: +0.05 / -0.99 | 169, factor 8.5 | **-21.7 / -17.9** | **Measured on DAIR only.** At RESOLVE a count: sure cars 1.83 to 5.53 a frame when matched. Score open, our prediction is "no gain" | [DAIR_TEST](DAIR_TEST.md), SITE.md (#37) |
| **Number of points** (in the detector's range, DAIR 37,930) | 9,508, 25% | +1.3 / -1.2; validation: +2.0 / -1.5 | **Measured on both sets.** September, KITTI scoring: -5.1 car AP | 14,900, 39% | not tested. Less than at 25% is likely | **Inferred** | [TUMTRAF_REASON](TUMTRAF_REASON.md), [ATTRIBUTION](../repair/ATTRIBUTION.md); RESOLVE counted for this page |
| **Camera scale** (focal length, DAIR 2,183 pixels) | 1,293, cars look 0.59 times as large | **-16.8 / -4.6**; validation: **-16.2 / -4.6** | **Measured on both sets,** with a control (at most +0.6) | 2,624, cars look 1.20 times as large | not tested | **Unknown.** The other direction | [TUMTRAF_REASON](TUMTRAF_REASON.md); RESOLVE from its calibration |
| **All three together** | as above | **-20.7 / -9.8 = 11% of the way down;** validation: **-22.1 / -9.5 = 11%** | **Measured on both sets.** Rule fixed before. Same masts in both sets | as above | not tested | **Unknown** | [TUMTRAF_REASON](TUMTRAF_REASON.md) |
| **What is left: the place** (view, background, cars, road, night and rain, beam pattern) | about 89% | | **Left over, not measured.** The parts cannot be told apart | | | **Unknown** | [TUMTRAF_REASON](TUMTRAF_REASON.md) |

## Intervals (95%, blocks of 10 sweeps)

| | Strict 3D, training | Centre distance, training | Strict 3D, validation | Centre distance, validation |
|---|---|---|---|---|
| Brightness 0.4 (TUMTraf) | -0.8 to +1.7 | -0.1 to +0.4 | -0.5 to +2.2 | -0.3 to +0.7 |
| Brightness 8.5 (RESOLVE) | -23.7 to -18.4 | -21.2 to -14.8 | not run | not run |
| Points, 25% | +0.3 to +4.0 | -1.8 to -0.5 | -0.4 to +4.5 | -2.2 to -0.7 |
| Camera scale | -19.2 to -14.3 | -5.1 to -3.4 | -18.8 to -14.6 | -5.5 to -3.5 |
| All three | -23.5 to -17.4 | -11.3 to -9.2, share 11 to 13% | -25.0 to -18.9 | -10.7 to -8.1, share 9 to 12% |

Matched at TUMTraf itself (factor 2.5, common evaluator, 10 s blocks): strict 3D -0.65 to +0.28, centre distance -1.56 to -0.25.

## Keywords

- **The two places differ in the cause.** TUMTraf: not the input we tested. RESOLVE: brightness alone costs about 20 points on DAIR.
- **Brightness at RESOLVE is a unit, not a discovery:** very probably the raw signal instead of the calibrated value ([UNIT](UNIT.md)).
- **Same maker, same field, other level:** check the level at every place.
- **Camera scale:** costs the exact box more than the place of the car.
- **11% in centre distance on both sets,** the measure fixed before. In strict 3D 40% and 41%, computed afterwards.

## Do not write

- That the detector "fails" at RESOLVE, before the test of #37.
- That brightness explains the threefold count there. On DAIR, going back from 8.5 to 1 gives 1.4 times as many sure boxes, not 3.0.
- That "the place" was measured. It is what the tested causes leave over.

**Open:** RESOLVE's score (#37), and how the detector reacts at a place it has never seen: DAIR's validation sweeps come from the same masts as the training sweeps.

**Counted for this page, without labels:** RESOLVE's points, mean of 12 of the 119 sweeps of the open recording (14,842 to 14,935).

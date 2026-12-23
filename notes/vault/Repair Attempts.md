---
title: Repair Attempts
tags:
  - experiment
  - negative-result
---

# Repair Attempts

Nine training-free interventions, in the order they ran. Each was chosen by what the
previous one ruled out, so the sequence is the argument.

| Attempt | Car 3D@0.5 | Verdict |
|---|---|---|
| Baseline | 1.83 | reference |
| [[INT8 recalibration]] | 0.15 | worse |
| [[Head threshold]] | 1.83 | no effect |
| [[Operating point]] | 2.30 | marginal |
| [[Intensity neutralised]] | 0.23 | much worse |
| [[Camera blanked]] | 0.00 | collapse |
| [[Density control]] | — | exonerated |
| [[Calibration audit]] | — | withdrawn |
| [[Ground-plane sweep]] | 2.08 | no peak |
| [[Ground-plane, confirmed]] | 1.32 | did not replicate |

> [!failure] No working repair for Car
> The only gain on the full split — lowering the evaluator's operating point, +0.47 —
> is small, plateaus and has no confidence interval. The **source's** Pedestrian and
> Cyclist gain at least as much from it; its Car does not.

A calibration correction tried after the nine does not recover the detector either: see
[[Calibration audit]].

## Why none of them worked

[[Component Attribution]] predicts it. The failure is conjunctive: four axes degrade at
once, and no intervention that leaves the weights untouched moves more than one. Nothing
in the input space crosses a threshold that needs three fixed simultaneously.

## A methodological scar worth keeping

A seven-point sweep on a 400-frame slice produced a clean, interpretable maximum at
z = -0.5 that **was not real** — it reversed sign on the full split. Section C.4 of the
[[Proposal]] already warns about selecting on noisy evidence; this is that trap, met on
our own data.

What did eventually work came from changing the source of the boxes, not post-processing
them: [[Label-Free Teacher]].

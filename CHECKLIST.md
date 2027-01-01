# Checklist and targets

**23 December 2026 to 1 February 2027.** Jetson only, no training. The reasons, tests and sources are in the [detailed plan](notes/PLAN_TO_FEB_2027.md). Last updated on 31 December, with that day's results in [this note](notes/UPDATE_2026-12-31.md).

**Goal by 1 February:** one frozen method that clearly beats the unchanged detector at two different intersections, with every number ready for a six-page paper. The paper is due on **1 March 2027**.

## Targets

| By the end of | Strict 3D, offline | Strict 3D, live-style | Night cars found | Also reached |
|---|---:|---:|---:|---|
| 23 December | 27.5 | 21.9 | 35 | About 250 ms per frame, as a batch job |
| **31 December, reached** | **35.7** | **22.9**, below the goal | **66** offline, **57** live | New dataset passed its entry check |
| 3 January | 30 | 25 | 35 | The two LiDARs agree within 10 cm |
| 10 January | 32 | 27 | 45 | New dataset passed its entry check |
| **17 January, freeze** | **34** | **29** | **50** | Views found per vehicle: 48 → 55 |
| 24 January | frozen | frozen | frozen | Second intersection: better than the unchanged detector in strict 3D and centre distance. Live-style at 100 ms per frame |
| 31 January | frozen | frozen | frozen | One-time test done and reported, whatever it shows |

These are goals, not promises. All scores are out of 100, higher is better.

**The strict 3D goals went up by 4 on 31 December, because the scoring was corrected.** The December versions did not change, but they now score 27.5 instead of 23.3 (offline) and 21.9 instead of 18.3 (live-style). Without this step the goals would have become easier for free.

**The numbers reached are not proven yet.** They come from the recordings we develop on. The strict 3D gain over the December version is shown with 2-second blocks only, and the night has nine cars, one of which makes up 31% of the sightings.

- **Strict 3D:** the predicted box must overlap the real one by at least half.
- **Night cars found:** the share of cars found within 2 m in the rainy-night recording, with one false alarm allowed per frame. From 31 December on, one confidence limit is used for day and night together.
- **Offline** may use later frames, **live-style** may not.

## Weekly tasks

**You** marks what only you can do. The rest is for Claude and the worker agents. T1 to T8 are the [eight techniques in the plan](notes/PLAN_TO_FEB_2027.md#techniques-to-test-in-order), each with its pass mark.

### 23–27 December: get ready

- [x] **You:** merge this checklist.
- [ ] **You:** merge pull request #5 once Prof. Liu has seen it.
- [x] **You:** fill in the [RESOLVE request form](https://github.com/ASU-Suo-Lab/RESOLVE).
- [ ] **You:** e-mail the [V2X-Real team at UCLA](https://mobility-lab.seas.ucla.edu/v2x-real). May we use the data for a paper, and where is the calibration of the roadside cameras? *Optional now that we have RESOLVE.*
- [ ] **You:** ask Prof. Liu three things. Is ITSC 2027 the right target? May the supervised ceiling, planned for January and February in the proposal, move to February or March? Can we get a GPU from February: which card, how many hours, and may our datasets be stored there?
- [x] Fix the [scoring](notes/PLAN_TO_FEB_2027.md#fix-the-scoring-first), then rescore the old versions with it. *#14*
- [x] Find out which single error costs the most in both final versions. *Missed cars, in both, above all at night. With both LiDARs, the height of the box bottom costs most by day. The live-style version also loses through the heading of waiting cars.*
- [x] Copy the second LiDAR and camera of the development recordings to the Jetson.

### 28 December – 3 January: second LiDAR

It is already in our dataset. With both LiDARs, points on a typical car go from 17 to 40 by day and from 13 to 18 at night.

- [x] Align the two LiDARs, using only the still background. *The road agrees within 4 cm. Walls closer than 20 m are 12 cm off, above our 10 cm goal.*
- [x] Test both LiDARs together, and the north one alone (T1). *Strict 3D 27.5 → 35.6, but shown with 2-second blocks only, so the pass mark is missed. #14*
- [x] Give the unchanged detector the north LiDAR too. If it recovers, part of its failure was our choice of sensor. *It does not recover: strict 3D 1.9 with the south LiDAR, 0.5 with the north one, 1.5 with both.*

### 4–10 January: night

Of the night cars our camera never proposes, 84% are inside the second camera's picture.

- [x] Check the second camera's calibration. *0.9 px by day. One night mark was missed, the reason is in #19.*
- [x] Test the second camera (T2). *Passes with the main scoring, misses the BEV mark with the second one. #19*
- [x] Test cars proposed by the LiDAR (T3). *Failed its check and dropped: it found 79.7% of the inserted cars by day and 52.9% at night, and needed 80%. #16*
- [x] Download RESOLVE: 121 GB, on the laptop and the Jetson.
- [x] Open one scene of the new dataset and run the [entry check](notes/PLAN_TO_FEB_2027.md#new-dataset). *Passed, after a repair of the calibration. 50 day recordings last 10 s or more, but all night recordings together are only 1.4 minutes. #25*
- [ ] **You and Prof. Liu:** read the RESOLVE protocol before its labels are opened. Above all: do pickups count as cars?

### 11–17 January: better boxes, then freeze

- [x] Add a ready-trained LiDAR detector (T4). *Averaging its boxes with ours failed (#15). Letting it find cars that our own fit then places passed: night cars found 35 → 66 (#18). Letting it vote on our boxes failed its check (#20).*
- [x] Combine the parts that passed, offline. *Two additions to T4b missed their marks (#27), so T4b is the offline candidate for the freeze.*
- [x] Build the live-style version with both LiDARs and the detector's cars. *Night cars found 34 → 57, but one mark is missed and strict 3D stays at 22.9. #31*
- [ ] Bring the live-style version closer to the offline one, without labels.
- [ ] Try a newer image detector (T5). *RF-DETR finds 5 points more cars in darkened source pictures (#29). Whether it helps here is open.*
- [x] Handle cars cut off by the image edge (T6). *Dropped before building: with both LiDARs it could bring at most 2.2 points. #26*
- [ ] Rescue good boxes with a low score (T7). *A related idea, a better order of the boxes, failed three times (#20, #26). Ask again at the second intersection.*
- [ ] By Sunday 17 January: choose the final version by a rule written down before the last scores, and freeze it.

### 18–24 January: second intersection and speed

- [ ] Run the frozen version at the new intersection. Nothing changes after its labels are opened.
- [ ] Run the comparison methods at both intersections.
- [ ] Reach 100 ms per frame on the Jetson (T8).

### 25–31 January: the one-time test

Classes start on Wednesday 27 January.

- [ ] Extend the [test protocol](results_jetson/teacher/HELDOUT_PROTOCOL.md) if the final version uses the second LiDAR or camera. Today it covers one of each.
- [ ] **You:** approve the test and fill in its open choices.
- [ ] Rehearse, then run the test on frames 0–539 once.
- [ ] A second agent recomputes every number, and one command rebuilds all tables and figures.
- [ ] **You, Monday 1 February:** decide with Prof. Liu whether the paper goes to ITSC.

## The paper is ready when

- [ ] It covers two real intersections, and the method was frozen before the second one was scored.
- [ ] It includes one test on frames never used before (0–539).
- [ ] At both intersections the gain over the unchanged detector is [shown](notes/PLAN_TO_FEB_2027.md#rules-that-keep-the-results-honest) in strict 3D and in centre distance.
- [ ] The comparisons are fair: the unchanged detector with either LiDAR, a ready-trained LiDAR detector, a published label-free method, and a detector trained with labels as the ceiling.
- [ ] One table shows what each part adds, at both intersections.
- [ ] Scores per frame and per vehicle stand side by side.
- [ ] Time, memory and power on the Jetson are reported.
- [ ] Every version tried is listed (86 by 23 December, the later ones are in the [note of 31 December](notes/UPDATE_2026-12-31.md)), and every place where target labels guided a choice.
- [ ] Someone else can rebuild all tables from the public code.

## February: write the paper

**You** write the text. ITSC prohibits papers generated by AI and allows only light help with grammar and spelling. Claude can prepare numbers, tables and figures, and check facts.

- [ ] 1–7 February: outline, tables and figures.
- [ ] 8–14 February: full first draft.
- [ ] 15–21 February: Prof. Liu's comments. Also tell the TUMTraf authors about the calibration errors.
- [ ] 22–28 February: final checks. Submit before the last day, which is **1 March, 23:59 Pacific**.

## From February: bigger GPU

Before 1 February we only prepare and ask for access. The paper does not depend on training: a training result goes in only if it is finished and checked by 14 February. The preparation is outlined in pull request #11.

- [ ] Train the last layers with target labels, to see what the detector could reach at best.
- [ ] Run ST3D self-training, the standard label-free comparison.
- [ ] Train one fast network on our boxes, to replace the whole pipeline.
- [ ] Train on simulated scans. The DriveX challenge opens its test phase on 15 April and closes on 15 May.
- [ ] Final report by 30 May 2027.

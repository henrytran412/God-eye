# Which roadside detection experiment should come next?

> **Status on 1 January 2027, added by the lead.** The first four experiments below have been run since this was written. The order and ratings are kept as they were before the results.
>
> | Experiment | Result |
> | --- | --- |
> | 1. Second camera (T2) | More night cars, but with very low confidence. Misses one mark in the second scoring ([#19](https://github.com/henrytran412/God-eye/pull/19)) |
> | 2. Beam-wise LiDAR proposals (T3) | Failed its insertion check ([#16](https://github.com/henrytran412/God-eye/pull/16)) |
> | 3. LiDAR detector finds, our fit places (T4b) | **Passed**, now the offline candidate ([#18](https://github.com/henrytran412/God-eye/pull/18)) |
> | 4. Better order of the boxes | Two attempts failed ([#20](https://github.com/henrytran412/God-eye/pull/20), [#26](https://github.com/henrytran412/God-eye/pull/26)) |

**My first choice is the second camera (T2, 10/10).** Run the same image detector on each view. Keep the cars already found and add distinct candidates from the other view. The important result is how many previously missed vehicles we find at night while allowing one false alarm per frame.

The original camera missed 679 sightings of just nine cars. Five cars account for all 571 misses whose centres project into the other image. The remaining four never project there in this audit. A stronger detector on the first image still cannot see beyond its edge. Use LiDAR to look for vehicles outside both views, and check whether it recovers different cars. A projection tells us where to look. It says nothing about occlusion or whether a detector succeeds.

**Judge recovery and box placement separately.** Most remaining night misses in the two-LiDAR audit fall outside the strict 3D evaluation. Expect the value of a wider view to show up first in night recall and centre-distance scores. Keep strict 3D and bird’s-eye view (BEV) as safeguards. When a LiDAR detector finds a car but places its box poorly, try using its location to start the existing point fit.

**Grokking is background reading until February 2027.** The [pilot](METHOD_AND_IMPROVEMENT.md#7-head-training-pilot) produced about 83 Car boxes per frame versus 0.5 from the unchanged head. First teach the student to reject reliable background. If longer training later appears to help, [two synthetic checks](#two-thresholds-that-can-imitate-a-jump) show why to inspect scores and positions before claiming a learning breakthrough.

This 31 December 2026 review covers **80 papers**, including **29 dated 2026** and **20 on grokking and its explanations**. The ratings express my judgment about what to borrow for this project.

[Experiments](#experiments-in-priority-order) · [Grokking test](#when-would-longer-training-be-worth-it) · [Paper ratings](#how-to-read-the-ratings) · [Roadside studies](#roadside-sensors-night-coverage-and-transferable-data) · [Discovery and transfer](#discovery-box-fitting-and-transfer) · [Scoring and training](#confidence-learning-from-imperfect-labels-and-evaluation) · [Grokking papers](#grokking-and-competing-explanations-for-delayed-improvement)

This expands the [earlier ten-paper review](https://github.com/henrytran412/God-eye/pull/12) with a wider comparison and an experimental decision for each paper. Start with [RCooper](https://arxiv.org/abs/2403.10145) for the sensor comparison, [Dao et al.](https://arxiv.org/abs/2404.06256) for the closest learning baseline and [Two Speeds of Learning](https://arxiv.org/abs/2605.27078) for interpreting late gains.

## Experiments in priority order

| Order | Test | My rating | First decision |
| --- | --- | ---: | --- |
| 1 | Second camera alone, then new proposals only (T2) | 10/10 | Does it recover distinct cars that the first view misses? |
| 2 | Beam-wise LiDAR proposals (T3), then measure overlap with T2 | 9/10 | Can it produce credible groups at night without a camera? |
| 3 | Use a frozen LiDAR detector to propose locations and refit new boxes (T4b) | 9/10 | Can the fitter preserve the new cars and improve placement? |
| 4 | Reorder an identical set of passing boxes | 9/10 | Does independent evidence rank accurate boxes earlier? |
| 5 | Replace only the predicted bottom elevation | 9/10 | Do local surface estimates help several vehicles? |
| 6 | Reliable background for the frozen-feature head | 8/10 | Can it retain recall without flooding the scene with cars? |
| 7 | Matched self-training with two label providers | 7/10 | Does the external teacher help beyond the same detector teaching itself? |
| 8 | Diagnose delayed generalization from the training logs | 6/10 | Does an early fit precede a reproducible late improvement? |
| 9 | Change the optimizer to accelerate grokking | 3/10 | Is there a reproducible delay to accelerate? |

The order prioritizes missed vehicles under a strict 3D constraint. The first three tests are already assigned. Keep the original detector union (T4) as a recorded comparison. Its development result motivated T4b, so disclose that influence when reporting it. If limited to stored boxes, start with ordering. For daytime localization, start with elevation. The experimental ratings also account for dependencies and compute.

### Why the two proposal channels need a joint audit

The project lead checked the same 679 night rows of `car_diagnostics.csv` with `seq=s04` and `car30_match3=false`. All joined. The table counts missed **sightings** in that original single-camera audit. The second-view test projects the labeled box centre. The point test counts raw returns inside the labeled box. Both are retrospective development diagnostics. [Sensor plan](PLAN_TO_FEB_2027.md) · [Camera audit](NEXT_TECHNIQUES.md) · [Join logic](../code/edge/second_sensors.py#L126)

| Centre in second image | At least five returns | Fewer than five | Total |
| --- | ---: | ---: | ---: |
| Yes | 495 | 76 | 571 |
| No | 54 | 54 | 108 |
| Total | 549 | 130 | 679 |

Five vehicles contribute 311, 97, 84, 41 and 38 misses in the second view. The first is one waiting car whose label ID changes once (166 + 145). The four outside it contribute 61, 29, 10 and 8. Look first at the 76 sightings with image coverage but little point support and the 54 with the reverse pattern. The 495 with both cues are where duplicate suppression can hide a useful gain. For the 54 with neither cue, report what happened even if neither method helps. Never use these label-derived groups to gate predictions.

**A separate audit after adding both LiDARs** found 671 remaining misses. In 456 of them less than 70% of the projected box lies inside the first camera’s picture. Three cars waiting at one spot account for much of that pattern. A clipped car can still be detected. A car entirely out of frame cannot. Only 232 of the 671 misses count under strict 3D eligibility. This explains why a large coverage gain could barely move that score. The two audits use different conditions. Subtracting their totals cannot identify recovered vehicles.

### How to spend the scoring budget

The [plan](PLAN_TO_FEB_2027.md) allows at most 12 newly scored versions before the 17 January 2027 freeze. T1 used two. Count each other scored version, including T4 and any scored T4b, in the shared ledger before reserving a slot. The following design costs up to three new versions **in total**, including the planned T2 and T3 runs. Do not repeat an already scored version.

| Row | Inputs added to the same reference | Target-label use |
| --- | --- | --- |
| A | None | Reuse the existing reference and protocol. |
| B | Second camera proposals | Score the frozen T2 version once after projection checks. |
| C | Beam-wise proposals | Score the frozen T3 version once if its insertion test passes. |
| D | Both proposal channels | Check duplicates, support and timing without labels. Score once only if a combination slot is reserved before viewing its results. |

Use the same LiDAR streams, frames, scorer and baseline in all four rows. If B and C use different inputs, retain their declared comparisons separately. No interaction estimate is justified. Keep camera-alone runs, alternative gates, matched-box refits and ranking variants unscored unless separately allocated. A cheap check may use synthetic truth or source labels.

With B and C only, report B−A and C−A and list the identities each recovered. If D is also scored, report D−C, D−B and the interaction D−B−C+A on recall at the same false-alarm budget with paired intervals. AP also reflects ranking and suppression. A union of recovered IDs cannot predict D’s measured performance.

### 1. Second camera and beam-wise proposals

1. **Check timing per recording.** Verify `s110_camera_basler_south1_8mm` and `s110_camera_basler_south2_8mm` against calibration and cache manifests. Check static edges outside the calibration sample. The project’s pooled LiDAR gap of 28 ms at the 95th percentile hides 12 ms by day and 75 ms at night. For the second camera against the south LiDAR the corresponding gap is 33 ms in each recording. At 15 m/s, 75 ms means 1.125 m of travel and 33 ms means 0.495 m. Those are sensitivity examples. The lead’s separate per-sighting speed estimate gives a night median shift of 0.01 m and 95th percentile of 0.26 m between LiDARs. Log actual gaps, reused sweeps and displacement by speed.
2. **Save independent evidence.** Run the same frozen image model, resolution and acceptance rule per view. Save frame token, timestamp, camera ID, detection ID, rectangle, score, calibration version and contributing point IDs. Fit in a common LiDAR frame using each view’s own projection. Compare the second camera alone before combining views.
3. **Separate recovery from refinement.** Associate projected candidates one-to-one in common coordinates. Freeze the gate on source sequences or synthetic perturbations. Resolve ties deterministically and preserve original boxes and scores on matches. Append only unmatched candidates under a fixed score policy. Keep entrants visible to just one camera. Check refitting matched boxes offline without target labels. This isolates recovery from geometry.
4. **Test T3 at the point level first.** Model each sensor’s beam ranges before merging clouds. Preserve invalid returns as unknown. Keep a slow or frozen reference for queues and require spatial support for transient points. Record counts at return, group, track, fitted box and passing score. If returns survive but groups disappear, test a short motion-aligned window with all other settings fixed. Include stopped inserts, occlusions and rain-like clutter. The project’s preliminary test requires at least 80% of eligible inserts found and at most 0.1 false groups per frame. [T3 specification](NEXT_TECHNIQUES.md)
5. **Measure separately.** At the existing budget of one false positive per frame, report recall within 2 m, distinct newly found and lost IDs, and recall averaged equally over vehicles. Keep the planned T2/T3 pass marks of at least five percentage points of night recall, at least two new vehicles and at most 0.5 AP point loss in either strict 3D or BEV. If the denominator is exactly 1,009, five points requires at least 51 net additional matches because 0.05 × 1,009 = 50.45. Recompute after any eligibility change. [Decision rules](PLAN_TO_FEB_2027.md)

#### T4b can separate detection from placement

A frozen source detector can supply a search location even when its box is inaccurate. The working hypothesis is a systematic range error. Check coordinate conventions, time, yaw, bottom elevation and dimensions first. Keep the detector’s training domains, class mapping, usable range and sensor count in the record.

1. Freeze the proposal IDs and the one-to-one association to the reference. Preserve matched reference boxes and scores. Only unmatched proposals can add cars.
2. On source and synthetic examples compare the raw box and a local fit with the same score, input points and candidate ID. Perturb range and bottom height separately. Measure signed near-face residual to visible returns, ground clearance and the fraction of fits that fail. A face that agrees with a few returns can still put the centre in the wrong place. Include parked pairs and partially visible vehicles.
3. Fix the fallback for inadequate support before scoring. Report retained, refitted and dropped counts. If the raw union used a different association policy or sensor set, its AP difference from T4b mixes several changes. Attribute only what was held fixed in the paired source check. Count the final hybrid as its own version.

[LiDAR R-CNN](https://arxiv.org/abs/2103.15297) motivates retaining the proposal boundaries. [LCF3D](https://arxiv.org/abs/2601.09812) illustrates why the treatment of unmatched candidates matters.

### 2. Rank boxes without changing the detections

Cache post-tracking boxes, class, frame, identity, original score, point support and the exact membership of the set passing 0.45. For each box, predict its location from other observations of the track, excluding its own measurement. Use only past measurements for the causal row. A state already smoothed with the query box leaks its measurement. Recompute the prediction from retained measurements and disclose if associations still use the query.

Use the median centre residual in metres after compensating motion as a consistency signal. For boxes with valid support, average the percentile rank of original confidence and the reversed percentile rank of residual. This equal weighting is a proposed first rule. Fit the reference distributions on a separate permitted source or earlier unlabeled calibration segment. Missing support keeps its original position in the ordering. Report the fraction of eligible boxes by range and track duration.

For a **pure ordering test**, sort the supported records by the new rule, break ties by the original index, and reassign their original sorted score values. Work within the passing set of a single evaluation recording. Preserve the multiset, class IDs, box tensors and every rejected score. Recheck the evaluator’s score rounding and tied groups. Compare the identical original order and a reversed-signal control. This retrospective permutation uses the full recording. For a deployable replay use a frozen mapping estimated earlier and report any threshold crossings separately.

- A monotone global score map preserves order apart from ties. It can change the cut result through admission. Report both cut and uncensored AP.
- Require byte-equivalent coordinates and identical passing IDs. At fixed geometry, a change in the number of admitted boxes invalidates the ordering contrast. A change in ranked recall at a false-positive budget remains possible.
- Check within-track versus between-track effects. The offline tracker shares confidence. Giving each observation a different confidence changes tie structure. Add a per-track variant preserving ties and a deterministic tie-only control. Record the number of beneficial and harmful true/false swaps after scoring.
- Precision, calibration curves and overlap require reference labels for evaluation. Agreement without labels is a proxy. Two views can share a ground-plane error, and two augmentations can reproduce the same mistake.

[Tracker](../code/edge/jetson_patches/exp/assemble.py#L108) · [Controlled augmentation study](https://arxiv.org/abs/2612.19701) · [Consensus score](https://arxiv.org/abs/2509.12871)

### 3. Road height without changing the search

Use one fixed output file. Fit a robust plane to observed road cells around each footprint, excluding the footprint and other occupied regions. Read height at its centre. Compare with the existing road estimate using spatially withheld road patches, signed vertical error, upper-tail absolute error and the fraction requiring fallback. Test separately on grades, near kerbs and across holes.

A reproducible boundary case matters here. The current nearest-cell search takes the largest coordinate difference. With metre cells, offset (15,15) passes the limit of 15 even though its Euclidean distance is √450 ≈ 21.21 m. It outranks (16,0). Synthetic replay confirmed this behavior. First compare the current rule with a metric-radius search on the same map, keeping the median neighbourhood identical. Then test observed neighbours first, invoking fallback only when needed. These are two changes. An empty or poorly conditioned neighbourhood should keep the original prediction and set a failure flag. [Lookup](../code/edge/jetson_patches/exp/propose.py#L130) · [Median](../code/edge/jetson_patches/label_free_teacher.py#L73)

Replace only bottom z in the stored LiDAR box. Hold centre x,y, dimensions, yaw, score, class and associations fixed. Assert equality of untouched fields. World-horizontal footprints should agree. In the tilted camera evaluator even BEV may change when z changes. Record official and level-frame diagnostics separately. Report signed errors by recording and vehicle. A later end-to-end rerun may also change foreground removal, the cluster and the fitted pose. [Scoring transform](../code/edge/jetson_patches/exp/score.py#L66)

### 4. A matched student experiment

The current hard loss rewards marked centres. Elsewhere the soft term averages a weak penalty toward frozen model logits. Sparse positives and many unknown cells make the relative gradient scales worth measuring. The pilot’s excess detections are evidence of lost selectivity. The loss mechanism remains a hypothesis. [Implementation](../code/edge/jetson_patches/headtrain/train_head.py#L150) · [Pilot](../results_jetson/teacher/EXPERIMENTS.md)

1. Reproduce the unchanged head from cached features. Log positive, background and box gradients separately, peaks before suppression, score quantiles, decoded boxes per frame, and source validation performance.
2. Add a three-way mask. Trusted teacher centres are positive. Explicitly observed free space traversed by valid rays at relevant vehicle heights, outside dilated candidate and track regions, can support negatives. Occluded, unobserved and contradictory cells remain unknown. A road hit alone cannot exclude a vehicle above it. Validate the negative mask against source vehicles, including stopped and sparsely seen examples. Check zero gradients for ignored regression fields.
3. Hold the teacher fixed. Compare the pilot objective, adding reliable negatives alone, then adding source replay. Normalize each loss by its own active count. Use a source-defined operating envelope for the alarm on peak counts. Stop a diverging arm and log the failed run.
4. With the selected objective frozen, compare self-labels and external labels on the same initialization, feature cache, frame schedule, update count and source replay. Show native coverage first and a matched-count comparison second. Keep a faithful ST3D comparison separate. A supervised development head can diagnose feature capacity outside the label-free comparison.

[Training plan](BIGGER_GPU_PLAN.md) · [SS3D++](https://arxiv.org/abs/2403.02818) · [Reliable Student](https://arxiv.org/abs/2404.17910)

## When would longer training be worth it?

Grokking describes generalization that emerges well after a model has already fit its training examples. The interesting question here is whether a student first memorizes the teacher’s recurring boxes and later recovers cars on independent trajectories. The strongest competing explanations are repeating the same vehicles, correcting a score offset, changing numerical precision, and changing the learning rate. I found no direct demonstration in the papers below that a frozen-feature roadside detector improves strict 3D through grokking.

### Separate the score from the box before spending more compute

The existing pilot freezes the heatmap stem, learns a **single convolutional Car output row** on its cached features and updates four box regression branches. The Car score at a fixed location is therefore a linear readout plus a bias before the sigmoid. A late confidence change in this arm cannot demonstrate that the frozen camera or LiDAR encoder learned a new representation. Regression features can change. [Trainable parameters and forward pass](../code/edge/jetson_patches/headtrain/train_head.py#L127)

Use early and late checkpoints to make a four-way replay on the same cached features. First lock the candidate grid cells and the association order from the early output. Decode the same cells at both checkpoints. Keep possible velocity, heading and size changes on the box side of the comparison.

| Replay | Car logits | Regression outputs | Question |
| --- | --- | --- | --- |
| EE | Early | Early | Can we reproduce the early reference? |
| LE | Late | Early | Did confidence alone improve the order or move scores across the cut? |
| EL | Early | Late | Did localization alone improve overlap? |
| LL | Late | Late | Does combining the changes help on these same candidates? |

Then rerun the normal decoder from each complete checkpoint with peak selection and suppression enabled. New peaks are a separate source of recall. Compare raw score histograms and uncensored AP, and inspect the distribution of matched IoUs around 0.5. A smooth drift of many boxes through one threshold can look like an abrupt jump in AP. Repeat at additional diagnostic IoUs and report continuous position and height error on a fixed matched subset. Retain the original primary endpoint.

This replay needs two saved checkpoints and zero extra optimizer steps. The current runner saves the head after the final update. For an immediate before-and-after diagnosis, use the unchanged head and the saved trained head. To measure a delay, save intermediate checkpoints in the next planned run. The live Car weights are separate parameters during training, so explicitly include that row and bias in each intermediate snapshot and verify its forward output on reload. [Training loop](../code/edge/jetson_patches/headtrain/train_head.py#L185) · [Final save](../code/edge/jetson_patches/headtrain/train_head.py#L336)

### Two thresholds that can imitate a jump

I ran the repository’s [NumPy evaluator](../code/edge/jetson_patches/bootstrap_iou.py#L173) on 100 synthetic frames. Each contains one valid Car and one candidate. There was no training. The examples deliberately synchronize all the crossings to expose the effect. Real boxes will usually cross at different times.

| Only change | BEV AP with cut | Strict 3D AP with cut | Strict 3D AP without cut |
| --- | ---: | ---: | ---: |
| Perfect boxes, score 0.44 → 0.46 | 0 → 100 | 0 → 100 | 100 → 100 |
| Score 0.80, vertical error 0.51 → 0.49 m | 100 → 100 | 0 → 100 | 0 → 100 |

The first jump disappears when all candidates enter. In the second, equal 1.5 m tall boxes with identical footprints have 3D IoU (1.5 − d)/(1.5 + d) at vertical separation d. That is 0.4925 then 0.5075. A two-centimetre improvement passes the strict overlap test. Removing the confidence cut alone cannot rule this out. These are synthetic checks of the scoring logic, with no estimate of roadside effect size.

<details>
<summary>Reproduce the four rows with NumPy from code/edge/jetson_patches</summary>

Apply the confidence cut explicitly before matching. The camera box uses bottom y as its vertical coordinate. Output order is BEV and 3D with the cut, followed by BEV and 3D without it.

```python
import numpy as np
import bootstrap_iou as ev

gt = np.array([[0., 1.5, 20., 4., 1.5, 2., 0.]])
flags = np.array([False])
n = np.ones(100, dtype=int)
for score, shift in [(0.44, 0.), (0.46, 0.), (0.8, 0.51), (0.8, 0.49)]:
    box = gt.copy()
    box[0, 1] += shift
    results = []
    for cut in [0.45, 0.0]:
        k = int(score > cut)
        det = (box[:k], np.array([score])[:k], flags[:k])
        rows = ev.prepare([(gt, flags)] * len(n), [det] * len(n))
        results.extend(ev.ap(rows[m], n, n) for m in ["BEV", "3D"])
    print(score, shift, results)
```

</details>

### What can change in a frozen classifier?

For a fixed feature patch x, the Car logit is w·x + b. Log the bias, weight norm and angle to the early weight vector. Mark undefined angles when either norm is zero. Run these controls on the same unsuppressed cells with the early boxes fixed.

| Control | Replay | Interpretation |
| --- | --- | --- |
| Bias only | Early weights with late bias | A common shift can alter admission. |
| Scale and bias | Multiply early weights by the late-to-early norm ratio and use late bias | With positive norms this preserves exact logit order. Check rounding, clipping and ties. |
| Direction only | Rescale late weights to the early norm and keep the early bias | A changed order can come from reweighting existing features. |
| Full readout | Late weights and bias | Compare against all three controls and the ordinary decoded output. |

For the learning study, add one cheap comparator. On the same cached positive and reliable negative patches, fit a logistic readout with fixed nonnegative sample weights and an L2 penalty. Exclude unknowns. Choose the penalty on source data. This convex objective tests whether a simple separator can achieve similar discrimination. It changes the loss and drops the soft teacher term, so it cannot isolate the effect of the optimizer. Compare on the identical support, grouped by vehicle and recording. Log the ordinary pilot’s positive and soft-loss gradients with respect to the bias separately. At initialization the soft target equals the frozen prediction, so its derivative is zero wherever the logits agree. Unclamped positive focal terms can immediately push the bias up. Check whether that imbalance persists before assigning the pilot failure to it.

[Linear delayed generalization](https://arxiv.org/pdf/2602.08302) makes a late gain plausible even if every feature is fixed. [Lazy-to-rich dynamics](https://arxiv.org/abs/2310.06110) would require a trainable feature path. For the current heatmap stem, a changing feature statistic on identical inputs is grounds to inspect cache identity, preprocessing and evaluation mode.

### A falsifiable pilot

| Step | Proposed rule | Evidence against a delayed-learning interpretation |
| --- | --- | --- |
| Eligibility | Use a selective student that passes source checks. Log the ordinary training run first. | Exploding peak count, no early fit, or performance already good at the first checkpoint. |
| Partition | Separate fitting and evaluation by recording or contiguous blocks, guard temporal windows and remove crossing track identities. Rebuild fitted maps, tracks and pseudo-labels within their allowed windows. | Gains require neighbouring frames, recurring vehicle identities or a map built with disallowed future data. |
| Training fit | Before scoring, define a source-derived threshold for positive-centre recall at fixed false-alarm budget and a plateau tolerance for regression loss. Require both across consecutive checkpoints. | Only the total loss falls. The student never localizes its own training positives reliably. |
| Schedule | Let B be the ordinary source-selected budget. Save checkpoints at B/8, B/4, B/2, B, 2B and 4B. Use three paired seeds initially. Log learning rate, weight decay, trainable layers, data order and precision. | A schedule restart, extra examples, optimizer change or one exceptional seed explains the step. |
| Control | Compare B and 4B on the same uninterrupted trajectory. If testing decay timing later, match cumulative shrinkage and gradient updates against constant decay. | The apparent benefit disappears against an equal-budget reference. |
| Readout | Log source validation, pseudo-label agreement, score saturation, gradient norms, effective rank of a trainable regression layer, and a fixed source probe. Verify frozen features by hash. | A global logit shift moves detections through 0.45 while uncensored ranking and matched geometry stay flat. |
| Outcome | Freeze the checkpoint list before target scoring. Compare early fit, B and 4B using development strict AP, centre-distance AP, coverage and false alarms. Show every seed, including failures. | The gain is confined to the teacher’s own labels, one parked car, or one threshold. |

For a cheap numerical check, record the share of positive sigmoid values that hit the implementation’s clamp and inspect whether those entries still carry a useful gradient. Keep all losses and reductions in the same precision across arms. A change in confidence caused by saturation deserves its own explanation.

For the rank diagnostic, centre activations on a fixed probe set, take squared singular values and normalize them to probabilities p. Report exp(−Σ p log p), omitting zero masses. Also report activation scale, sample count and the number of independent tracks. Mark an all-zero matrix as collapsed. Effective rank is a description of the representation. A change alone cannot identify the cause of an AP change.

The predeclared primary contrast is 4B versus B. Treat the remaining times as descriptive. I would advance to an optimizer comparison only if early fit occurs by B, the later improvement survives uncensored scoring and the vehicle sensitivity check, and the direction repeats across the paired pilots. Three seeds make this an initial screen. Repeated target inspection turns the exercise into development. Report the source-selected model separately from a retrospective best checkpoint. A smooth gain warrants the description **longer training helped**. Claim an abrupt transition only with denser checkpoints around a prespecified window in an independent repetition.

If a delayed transition survives, test **one** intervention. A phased decay schedule is easier to interpret than simultaneous changes in filtering, optimizer and pseudo-label quality. For AdamW with decoupled decay, compare the product of (1 − learning rate × decay) over updates in each parameter group. Match that product where feasible to separate timing from total shrinkage. Keep the same batch sequence and replay schedule. Compare final AP and time to a source-defined threshold, including failures to reach it. A gradient filter comes later because it adds state and can amplify systematic teacher errors.

[Original phenomenon](https://arxiv.org/abs/2201.02177) · [Representation and readout](https://arxiv.org/abs/2605.27078) · [Multi-seed study](https://arxiv.org/abs/2607.05104) · [Phased decay](https://arxiv.org/abs/2612.41913)

## What would make the evidence convincing?

- Use the same eligible labels, north-only ignore policy, class definitions, score precision and range for every development row. State whether the row covers cars only or merged vehicles. Repeat the original evaluator separately where historical comparability requires it. Keep the existing one-time protocol and original frames 0–539 isolated from all development decisions. [Scoring plan](PLAN_TO_FEB_2027.md) · [One-time protocol](../results_jetson/teacher/HELDOUT_PROTOCOL.md)
- Audit ignored north-only observations with synthetic cases containing a valid car beside an ignored one, a shared candidate and duplicate detections. Reverse label order, check assignment and log which false positives are excused. Keep the declared evaluator primary. For already scored outputs report the no-excusal sensitivity separately and flag any change in ordering.
- Record the shipped and calibration-corrected unchanged detector, the frozen teacher, and the intervention on identical inputs. List target-label substitutions separately as diagnostic ceilings conditional on matching, range, class, order and inserted scores. A matched oracle can overlook exactly the cars a proposal method might recover.
- For each eligible ground-truth vehicle, divide its matched observations by its eligible observations, then average those fractions equally. Also report the number never found, first-hit delay, longest miss streak and the distribution of track lengths. Count never-found vehicles explicitly when summarizing delay. Report physical time separately from algorithmic lookahead. A track-level AP method matches entire trajectories, and HOTA also evaluates association. Neither quantity equals this coverage statistic. Treat it as a complementary diagnostic. [HOTA](https://arxiv.org/abs/2009.07736) · [Delay](https://arxiv.org/abs/1908.06368)
- Keep the predeclared one-false-positive-per-frame reporting convention. Sweep complete tied groups. A threshold chosen from scored labels for that curve is descriptive. A deployed threshold must be fixed upstream. Use one-to-one matching and record which identities are gained and lost.
- Report paired changes with 95% intervals at 2, 5 and 10 seconds, sampling blocks within recordings and recomputing AP. Repeat with each vehicle omitted under the project’s established rule. A positive point estimate at only one block scale remains uncertain. Show the single largest vehicle effect and the number of improving vehicles. Day and rainy night each have one recording, so a weather effect cannot be isolated. [Project rules](PLAN_TO_FEB_2027.md)
- At a second permitted intersection, freeze the algorithm and adaptation inputs before opening its evaluation labels. Distinguish earlier unlabeled calibration, whole-recording offline processing, and strict past-only processing. Time the full successful pipeline alone on the Orin, including both image passes, associations and fitting. Report preprocessing time separately and include latency tails.

### The closest comparison needs its own metric

Dao et al. use two synchronized OS1-64 sensors at 10 Hz in Garching, Germany. Their A9 split contains 1,920 training samples and 240 validation samples. They merge wheeled vehicles within 50 m and report nuScenes-style mAP and NDS. Standard nuScenes detection AP averages centre-distance thresholds of 0.5, 1, 2 and 4 m. The discovery recall check at IoU 0.3 serves a different purpose. The Sydney OS1 and Dome demonstration is qualitative. Their first label-free round, subsequent labeled fine-tuning and supervised reference belong on separate rows. [Dao et al., Section IV](https://arxiv.org/pdf/2404.06256) · [nuScenes evaluation](https://github.com/nutonomy/nuscenes-devkit/blob/master/python-sdk/nuscenes/eval/detection/README.md)

The common intersection makes this a strong comparison candidate. Exact frame membership, coordinates, class mapping, training exposure and implementation of the metric must agree before claiming a numerical win. If their split overlaps the reserved study, use a reimplementation on the permitted development split and label it as such. State whether it includes only discovery or also detector training. Avoid comparing the published 21.89 directly with strict Car AP at 0.5 IoU.

## How to read the ratings

The search cutoff was 31 December 2026. I searched arXiv, conference proceedings and publisher pages for roadside multi-view detection, fixed-sensor background subtraction, cross-sensor adaptation, geometry and confidence, sparse supervision, sequence metrics and delayed generalization. I followed method references from the project’s earlier notes and checked original papers, tables or author summaries for the specific claims below. This is a targeted review. Author-abstract entries are marked where they carry the main evidence. Recent arXiv reports may change. Years generally follow the linked release, with journal versions identified where relevant.

Each row rates the **part worth borrowing**, using four digits in the order **fit / evidence / feasibility / isolation**. For example, 4/2/2/1 sums to 9. A high score can mean a useful control or a cheap test even if the paper’s entire model is impractical.

| Component | Scoring guide |
| --- | --- |
| Fit, 0–4 | 4 directly addresses a measured bottleneck or its decisive comparison. 3 is a close transfer or evaluation control. 2 is indirect. 1 is exploratory. 0 has no current role. |
| Evidence, 0–3 | 3 directly relevant real data or an established evaluation or training reference. 2 adjacent real benchmarks, controlled simulations or narrower evidence. 1 mainly a mechanism or indirect analogy. 0 speculative. |
| Feasibility, 0–2 | 2 a small adaptation, cache replay or local check. 1 needs training, new access or substantial integration. 0 presently disproportionate. |
| Isolation, 0–1 | 1 a single clear control is possible. 0 several changes or strong assumptions are hard to disentangle. |

Scores of 9–10 merit an immediate test or control, 7–8 a planned comparison, 5–6 a conditional experiment and 0–4 background reading. One-point differences are weak preferences. These ratings assess project usefulness, independently of publication prestige or reported AP. Comparisons between papers require a common metric and data split.

## Roadside sensors, night coverage and transferable data

### InfraDet3D · 2023

**9/10** (4/2/2/1). On the A9 mast, combine two LiDARs early, bring in monocular detections and use a map to constrain orientation. The authors report a gain over cameras alone. The package changes several inputs at once. [Paper](https://arxiv.org/abs/2305.00314)

Start with one extra camera on the same cloud. Its incremental yield is the quantity the complete system cannot isolate. Author abstract.

### RCooper · 2024

**10/10** (4/3/2/1). No fusion, early fusion and late fusion give 29.2, 54.7 and 29.9 AP at 3D IoU 0.5 on corridors. At intersections the order changes to 44.1, 33.9 and 47.6. Geometry and coverage matter. Tables 3–4. [Paper](https://arxiv.org/abs/2403.10145)

Keep each sensor’s predictions available separately. Compare a union after independent fits with point pooling. These numbers come from trained systems.

### TUMTraf V2X Cooperative Perception Dataset · 2024

**7/10** (2/2/2/1). Five roadside and four onboard sensors yield 2,000 labeled point clouds, 5,000 images and track identities. CoopDet3D studies fusion across infrastructure and vehicles. Dataset and experiments. [Paper](https://arxiv.org/abs/2403.01316)

Use sensor timestamps, visibility and track IDs in the audit. A vehicle-assisted result has different inputs from TUMTraf Intersection.

### RISE · 2026

**9/10** (4/2/2/1). Uses calibration and mask agreement to reconcile camera identities. On 20 reviewed clips from six intersections it reports 66.9 MOTA in its multi-view scope. Abstract and tracking evaluation. [Paper](https://arxiv.org/abs/2608.16480)

Borrow the projection agreement check before adding a mask model. Keep single-view entrants eligible. Overlap-only tracking can hide the extra view’s main benefit.

### Camera and LiDAR BEV Fusion on TUMTraf V2X · 2026

**9/10** (3/3/2/1). The DriveX authors report that 44 of 50 public challenge test frames also occur in their training or validation release. Oversampling overlaps changes the result. Abstract and overlap analysis. [Paper](https://arxiv.org/abs/2606.12981)

Audit token and content duplicates before scoring. This observation concerns that challenge split. It supplies no evidence of overlap in our split.

### Beam-Wise Statistical Background Subtraction · 2026

**10/10** (4/3/2/1). A per-beam range mixture followed by spatial filtering gives 99.47% precision and 99.39% recall on HighwayScene Ouster foreground points. The benchmark optimizes parameters against labels. Table I. [Paper](https://arxiv.org/abs/2608.14868)

Use a fixed earlier background and measure survival from returns to groups to tracks. A stationary queue can become background. Foreground F1 cannot establish box AP.

### RESOLVE · 2026

**8/10** (3/3/1/1). Six LiDARs at two corners, three resolutions, over 20,000 synchronized frames and roughly 220,000 boxes support matched resolution studies. Sections 1 and dataset design. [Paper](https://arxiv.org/abs/2606.31895)

Use a permitted, locked second-site evaluation. Compare one corner, two corners and density-matched thinning. This requires access, harmonized classes and a fixed visibility rule.

### HeightFusion++ · 2026

**6/10** (3/2/1/0). Seven stations on a 600 m corridor combine cameras, LiDAR and radar in challenging conditions. The sensor ablations show that the best modality mix depends on the class. Data description and technical validation. [Paper](https://www.nature.com/articles/s41597-026-08810-y)

Copy the weather-by-class reporting design. Radar and supervised road-specific training make the complete pipeline a poor first deployment match.

### DarkDriving · 2026

**8/10** (3/2/2/1). Pose matching aligns 9,538 day and night image pairs in a test field. The benchmark separates appearance enhancement from the downstream detector. Dataset and detection experiments. [Paper](https://arxiv.org/abs/2603.18067)

Keep raw imagery as a control. Compare fixed camera outputs on paired source examples using detection recall, then check added roadside tracks. Moving-camera 2D evidence only.

### Adverse Weather Benchmark · 2024

**6/10** (2/1/2/1). Adds weather attributes to existing datasets. A Waymo object-recognition comparison reports IoU 0.609 without precipitation and 0.3167 in rain, with unequal subsets. Section IV. [Paper](https://www.ci.ovgu.de/is_media/Research/Publications/IEEECAI2024_WeikertSteupMostaghim.pdf)

Stratify by range and support before blaming weather. A sunny recording and a wet night confound light, traffic and weather.

### REHEARSE-3D · 2026 journal version

**6/10** (2/2/1/1). Controlled sprinkler runs at 10, 25 and 50 mm/h, with day and night measurements, allow comparisons of emulated and simulated rain. Data collection and de-raining benchmark. [Paper](https://www.mdpi.com/1424-8220/26/2/728)

Test loss of valid returns separately from spurious near returns. An artificial drop model cannot validate real wet-night recovery.

### UrbanTwin · 2025

**6/10** (2/2/1/1). Models three roadside deployments, including TUMTraf-I, with 10,000 annotated frames per replica. Emulated beams, lane geometry and trajectories support synthetic training. Dataset construction. [Paper](https://arxiv.org/abs/2509.06781)

Compare sensor-matched synthesis against generic source replay. Site geometry is additional information. A replica of the evaluation junction cannot establish cross-site transfer.

### Fixing the Twin · 2026

**7/10** (3/2/1/1). Chen and Kuo change sampling density, geometry and object priors. Their synthetic-trained challenge entries report 3D mAP at IoU 0.5 of 0.2047 on LUMPI and 0.5013 on V2X-Real. Leaderboard table. [Paper](https://arxiv.org/abs/2611.26035)

Borrow range-conditioned thinning for the insertion test. The competition also scores realism. Its combined scores and 8 GB training setup answer different questions from detector AP and Orin latency.

### UrbanTwin V2X-Real winner · 2026

**9/10** (4/2/2/1). Kumar and Soni correct an approximately 6.5° real-versus-synthetic tilt. Leveling moves development mAP from 15.8 to 37.2 on an early split. Their full ensemble reports 0.6001 3D mAP at IoU 0.5, R40, over vehicles, pedestrians and trucks. Results and ablations. [Paper](https://arxiv.org/abs/2611.20431)

Check global tilt on static surfaces first. Only a demonstrated tilt justifies leveling. Local bottom error on a graded road calls for a different test. Multiple inference heights add cost.

### Vehicle-to-Roadside LiDAR Synthesis · 2026

**6/10** (2/2/1/1). Completes vehicles and renders roadside views from vehicle data. In the V2X-Seq yizhuang06 study, real vehicle training gives 8.9% 3D AP at 0.7 and rendered roadside training 42.2%. Table I. [Paper](https://arxiv.org/abs/2605.05897)

Use a matched-data viewpoint control if source replay stalls. Synthesizing six views changes data volume too. Isolate the effect of the coordinate transform.

## Discovery, box fitting and transfer

### Label-Efficient 3D Object Detection for Road-Side Units · 2024

**9/10** (4/3/1/1). Dao et al. combine synchronized scans, scene flow, multi-scale clusters and tracklet alignment, then train VoxelNeXt. On German A9, the first self-training round moves mAP from 4.3 to 21.89 before labeled fine-tuning. Sections IV-A/B/D. [Paper](https://arxiv.org/abs/2404.06256)

Closest real-site training comparison. Isolate independent proposals, track refinement and learning. The unified wheeled-vehicle class and distance metric prevent direct comparison with our strict Car AP.

### LISO · 2024

**8/10** (3/2/2/1). Scene flow seeds clusters. Track optimization and repeated training propagate supervision. On Argoverse 2, LISO-CP reports BEV AP 0.335 and 3D AP 0.188 at IoU 0.5. Table 1. [Paper](https://www.ecva.net/papers/eccv_2024/papers_ECCV/papers/11661.pdf)

Test robust track support before training. A motion-only gate misses vehicles first seen stopped. Ego-motion compensation has little role on the mast.

### MODEST · 2022

**8/10** (3/2/2/1). Uses low point persistence across repeated drives to discover plausible mobile objects, then iteratively trains a detector. Seed generation and self-training sections. [Paper](https://arxiv.org/abs/2203.15882)

Build an earlier occupancy reference and compare parked, arriving and departing vehicles. A fixed sensor revisits exactly the same blind spots.

### HyperMODEST · 2023

**7/10** (3/2/1/1). Filters intermediate pseudo-labels for augmentation. The authors report a 1.7% BEV AP improvement over MODEST on nuScenes at IoU 0.5 over 0–80 m using a fifth of the training time. Abstract. [Paper](https://arxiv.org/abs/2304.14446)

Filter the augmentation pool separately from the supervision set. Excluding every hard example may erase the night signal.

### SOAP · 2024

**8/10** (3/2/2/1). Aggregates scenes over full sequences and learns from stationary objects with consistency checks. Authors report closing at least 30.3% of the overall domain gap relative to few-frame detectors on nuScenes and Waymo. Main transfer table. [Paper](https://arxiv.org/abs/2401.04230)

Keep an independent stopped-car path. Compare equal-duration prefixes with full aggregation. A fixed viewpoint can densify a face but cannot reveal an occluded side.

### ViLGOD · 2024

**7/10** (3/2/1/1). Combines spatiotemporal LiDAR discovery with visual-language classification. Waymo L2 vehicle 3D AP at IoU 0.4 is 0.448 for direct proposals and 0.624 with CenterPoint self-training. Table 2. [Paper](https://arxiv.org/abs/2408.03790)

Use visual evidence to classify ambiguous LiDAR tracks after discovery. Preserve the LiDAR candidate when night images are inconclusive.

### Commonsense Prototype for Outdoor Unsupervised 3D Detection · 2024

**8/10** (3/2/2/1). Class prototypes correct sparse pseudo-box geometry. Waymo-trained CPD reports KITTI validation moderate Car 3D AP R40 of 81.01 at IoU 0.5 and 55.07 at 0.7. Table 4. [Paper](https://arxiv.org/abs/2404.16493)

Test a source-derived size prior with position frozen, then separately refit. Camera and LiDAR conventions can dominate the result.

### When the City Teaches the Car · 2026

**8/10** (3/2/2/1). CIVET uses simulated infrastructure to teach an ego detector. With 12 RSUs and clean communication, tracking changes PointPillars Car BEV AP at 0.5 from 74.3 to 79.3. Table 1. [Paper](https://arxiv.org/abs/2603.16742)

Measure tracking’s effect on pseudo-labels and the trained student separately. The reported endpoint is a CARLA ego model.

### UniLiPs · 2026

**7/10** (3/2/1/1). Iterates between a temporal 3D map and image semantics. Geometric inconsistencies help isolate movers and the map improves depth supervision. Figure 1 and method. [Paper](https://arxiv.org/abs/2601.05105)

Use map disagreement as a diagnostic when a second camera sees a candidate. A depth improvement provides indirect evidence for detection.

### GroundGrid · 2024

**9/10** (4/2/2/1). Estimates terrain on a two-dimensional elevation grid and evaluates both ground segmentation and terrain accuracy. Reports 94.78% average ground IoU on SemanticKITTI. Evaluation. [Paper](https://arxiv.org/abs/2405.15664)

Validate elevation on withheld road returns before changing box bottoms. A correct ground class can still give biased height under a parked vehicle.

### Patchwork++ · 2022

**9/10** (4/2/2/1). Adaptive region-wise ground likelihood, temporal recovery and reflection handling address under-segmentation and spurious returns. Method and ground benchmarks. [Paper](https://arxiv.org/abs/2207.11919)

Compare a robust local plane with the existing surface at fixed x,y. Regions designed around a roof sensor need different geometry on a mast.

### DiffuBox · 2024

**7/10** (3/2/1/1). Refines coarse boxes by conditioning diffusion on the local cloud in normalized coordinates. The KITTI-to-Lyft and Ithaca365 studies examine Car overlap at 0.7. Tables 1–2. [Paper](https://arxiv.org/abs/2405.16034)

Use as a later learned geometry control with identical proposals. It cannot retrieve a candidate that was never generated. Time the sampling passes separately.

### MS3D++ · 2023

**7/10** (3/2/1/1). Fuses multiple source detectors and sweep counts using density-based box fusion and temporal refinement. Evaluates transfer among driving datasets. Pipeline and transfer experiments. [Paper](https://arxiv.org/abs/2308.05988)

Start with two independent candidate lists and record unique hits before fusion. Models using the same points share errors and inference cost.

### MUSDA · 2026

**4/10** (2/1/1/0). Aligns camera and LiDAR features at multiple spatial levels and weights multiple source heads using a prototype graph. Evaluated across Waymo, nuScenes and Lyft. Method. [Paper](https://arxiv.org/abs/2605.10026)

A later comparison when multiple labeled sources are available. A single DAIR checkpoint cannot reproduce the multi-source intervention.

### Domain Adaptation for Different Sensor Configurations · 2025

**7/10** (3/2/1/1). Joint training plus selective fine-tuning changes RoboBus nuScenes-style mAP from 62.0 to 65.6 while Car falls from 82.9 to 75.5. Table 3b. [Paper](https://arxiv.org/abs/2509.04711)

Track Car and source retention independently. A mean improvement can mask regression in the only class central to this study.

### Frustum PointNets · 2017 preprint

**8/10** (4/2/1/1). Image detections define 3D search regions. A point segmentation network isolates the object before an additional network estimates the box. The paper tests both indoor scenes and KITTI. [Paper](https://arxiv.org/abs/1711.08488)

For each view count accepted rectangles, supported frusta, usable foreground clusters and valid fits. This locates losses after image detection. An object outside every image still needs independent discovery.

### Multi-Sensor 3D Object Box Refinement · 2019

**8/10** (3/2/2/1). Li, Liu and Shen predict an initial monocular box and represent measurements relative to the object. Stereo or LiDAR alignment can then refine position. KITTI supplies their evaluation. [Paper](https://arxiv.org/abs/1909.04942)

Retain original box IDs while measuring signed point-to-face residuals before and after fitting. Their learned local coordinates contain information that a nearest-face heuristic lacks.

### CLOCs · 2020

**9/10** (4/2/2/1). The fusion network learns how the geometry and semantics of 2D and 3D candidates agree before non-maximum suppression. Its KITTI comparison uses both BEV and 3D outcomes. Author abstract. [Paper](https://arxiv.org/abs/2009.00784)

Cache pre-suppression candidates to count matches that later disappear. Project a 3D box only into eligible views. This diagnostic requires no learned fusion weights. A post-suppression cache cannot reconstruct discarded candidates.

### LiDAR R-CNN · 2021

**9/10** (4/2/2/1). A second stage processes points around an existing proposal. The authors show that cropped points alone can hide proposal size and test boundary encodings on Waymo and KITTI. [Paper](https://arxiv.org/abs/2103.15297)

Perturb the box length while holding the crop fixed. Check whether face residuals change sensibly even with one observed side. This tests a failure mode of T4b without retraining its detector.

### ByteTrack · 2021 preprint

**8/10** (3/2/2/1). After matching strong detections, ByteTrack uses weaker ones to continue remaining tracks. The video tracking experiments measure identity preservation under missed detections. [Paper](https://arxiv.org/abs/2110.06864)

Allow a weak candidate to maintain a track in a source replay. Count new false continuations and time to first hit separately. A continuation rule alone cannot discover a car that never starts a track.

### LCF3D · 2026

**9/10** (4/2/2/1). This cascade filters unmatched LiDAR detections using image support and starts new frusta from unmatched image detections. Reported benefits vary across KITTI and nuScenes classes. Author abstract. [Paper](https://arxiv.org/abs/2601.09812)

Separate unobservable regions from true cross-sensor disagreement. Count the LiDAR-only boxes a hard image veto would erase. Roadside cameras leave precisely such gaps, and a gain for cyclists may not transfer to cars.

### Co-Fusion4D · 2026

**7/10** (3/2/1/1). The current frame anchors the BEV representation. Filtered, aligned historical information supplements it to limit drift in the nuScenes experiments. [Paper](https://arxiv.org/abs/2605.20301)

On synthetic moving vehicles keep current returns fixed, then add prior sweeps with and without motion compensation. Compare ghost clusters and failed fits. Mast sensors remove ego motion but retain object motion and timing offsets.

### Ensemble Detectors with Domain-Adaptive Post-Processing · 2026

**7/10** (3/2/1/1). The UrbanTwin LUMPI entry combines PointPillars and SECOND predictions. It uses real training-set statistics for object dimensions and fits calibration and filtering on that split. [Paper](https://arxiv.org/abs/2612.10497)

Record where every size prior and threshold came from. Test a source-only calibration on unmatched proposals. Importing target annotation statistics would change the supervision claim.

## Confidence, learning from imperfect labels and evaluation

### Looking Again at Monocular 3D Detection · 2026

**9/10** (4/2/2/1). A dynamic fusion procedure gains 1.05 Car AP points on external nuScenes while overall mAP falls by 0.41. The Car gain disappears with fixed anchors. Abstract and external control. [Paper](https://arxiv.org/abs/2612.19701)

Strongest design lesson for ranking. Freeze associations, membership and coordinates, then permute only scores. Dynamic association is a separate treatment.

### Cumulative Consensus Score · 2025

**8/10** (3/2/2/1). Back-projects detections from augmented images to measure spatial consistency. Reports over 90% congruence with several quality metrics in controlled Open Images and KITTI comparisons. Abstract and evaluation. [Paper](https://arxiv.org/abs/2509.12871)

Test whether original and transformed predictions agree. This measures stability. A stable false positive can still be wrong, and detector-level congruence gives no per-box probability.

### CIA-SSD · 2020 preprint

**8/10** (3/2/2/1). Learns overlap quality alongside classification to rectify confidence before suppression. The supervised KITTI Car detector reports 80.28% moderate 3D AP. Abstract and confidence rectification. [Paper](https://arxiv.org/abs/2012.03015)

Use a source-only quality model or a geometric residual as a proxy. Hold suppression fixed during the ordering test. Its learned weights depend on labeled boxes.

### 3DIoUMatch · 2020 preprint

**7/10** (3/2/1/1). A teacher predicts localization quality to filter pseudo-labels and guide duplicate removal. On 10% labeled ScanNet, the authors report an 8.5-point improvement in mAP at IoU 0.5 over prior work. Abstract. [Paper](https://arxiv.org/abs/2012.04355)

Compare class confidence alone with class plus overlap quality at equal pseudo-label count. Indoor semi-supervised evidence has limited direct transfer.

### Uncertainty-aware Mean Teacher · 2021

**7/10** (3/2/1/1). An uncertainty-weighted teacher limits reinforcement of high-confidence errors under cross-dataset and weather shift on KITTI. Uncertain pseudo-labels contribute less to the loss. Author abstract. [Paper](https://arxiv.org/abs/2109.14651)

First test score dispersion from independent predictions. Deployment-time dispersion is a proxy for their training procedure and requires separate validation.

### Attentive Prototypes · 2024

**7/10** (3/2/1/1). For nuScenes to KITTI, the prototype ablation reports moderate Car AP 47.55 with a mean, 50.09 with a transformer and 52.12 with entropy weighting added. Prototype ablation. [Paper](https://openaccess.thecvf.com/content/WACV2024/papers/Hegde_Attentive_Prototypes_for_Source-Free_Unsupervised_Domain_Adaptive_3D_Object_Detection_WACV_2024_paper.pdf)

Check whether distance from source features predicts poor localization within a range band. A prototype can suppress rare but valid night appearances.

### Learning Adaptive Pseudo-Label Selection · 2025

**7/10** (3/2/1/1). Learns to fuse scores and condition thresholds on context such as distance and class. The reliability targets use box alignment with ground truth in KITTI and Waymo experiments. Method. [Paper](https://arxiv.org/abs/2509.23880)

Borrow the range-stratified audit. Fit any selector on source data only and report shifts in proposal count. The original supervision differs.

### The Box Size Confidence Bias Harms Your Object Detector · 2021

**7/10** (2/2/2/1). Demonstrates that pooled detector confidence can hide biases conditional on predicted box size. The study examines the effect of these biases on ranking and calibration. [Paper](https://arxiv.org/abs/2112.01901)

Inspect the score distributions of clipped, distant and fully visible boxes before pooling. Image size is also a range proxy. Evaluate precision with labels only after freezing.

### ST3D · 2021

**8/10** (3/3/1/1). Uses source object scaling, a memory of accepted, ignored and rejected pseudo-labels, and progressively harder augmentation to adapt a LiDAR detector. Sections 3–4. [Paper](https://arxiv.org/abs/2103.05346)

Use as the published training baseline. Also run the same V2XFusion head with its own versus external targets. This separates a teacher gain from a backbone change.

### SS3D++ · 2024

**8/10** (4/2/1/1). Alternates detector training with mining missing instances and reliable background in sparsely annotated scenes. The authors report competitive KITTI results with roughly fivefold lower annotation cost. Abstract and method. [Paper](https://arxiv.org/abs/2403.02818)

The most useful training idea for the failed head. Learn negatives only where there is actual evidence of empty space. Their sparse ground-truth seeds make direct transfer uncertain.

### Reliable Student · 2024

**8/10** (4/2/1/1). On KITTI, noisy IoU assignments hurt different classes differently. A class-aware assignment and teacher-derived weights for uncertain and background proposals improve the semi-supervised student. Sections 1 and 3. [Paper](https://arxiv.org/abs/2404.17910)

Test negative supervision and reliability weighting in separate steps. The strongest cited pedestrian result says little about roadside Car AP.

### SP3D · 2025

**7/10** (3/2/1/1). Uses cross-modal semantic information under sparse supervision. In Waymo Table 3 at 1% annotation cost and IoU 0.7, adding SP3D to CoIn raises vehicle L2 mAP from 34.2 to 40.4. [Paper](https://arxiv.org/abs/2503.06467)

Keep a label-budget comparison separate. Prefer a camera cue for class identity and LiDAR evidence for geometry only when each exists.

### Object Detection as a Positive-Unlabeled Problem · 2020

**6/10** (3/1/1/1). Replaces ordinary negative classification risk when unlabeled image regions can contain objects. Evaluates on partially labeled 2D data, including PASCAL VOC. [Paper](https://arxiv.org/abs/2002.04672)

Use positive, reliable-negative and unknown masks. Treat the class prior as uncertain under a change of scene and traffic density. A full PU objective needs additional assumptions.

### A Delay Metric for Video Object Detection · 2019

**8/10** (3/2/2/1). Average Delay measures how long an object waits to be detected. VIDT experiments show that good AP can coexist with late detection. Sections 3–4. [Paper](https://arxiv.org/abs/1908.06368)

Log first eligible frame to first matched output and the never-found fraction. Separate sensor delay, tracker lookahead and wall-clock processing.

### HOTA · 2020 preprint

**8/10** (3/2/2/1). Combines detection and association accuracy through a geometric mean across localization thresholds. The paper analyzes why Track-mAP, MOTA and IDF1 reward different behavior. Sections 3 and 5. [Paper](https://arxiv.org/abs/2009.07736)

Use HOTA when both methods emit identities. For a plain detector, report identity-balanced coverage using label IDs during scoring only.

### So you think you can track? · 2023

**7/10** (2/2/2/1). Overlapping highway cameras over 4.2 miles show severe fragmentation. The authors report best HOTA of 9.5% and 47.9 predicted IDs per true object in their benchmark summary. [Paper](https://arxiv.org/abs/2309.07268)

Measure fragmentation and reacquisition separately. Counting predicted IDs as recovered cars would reward fragmentation. Long highway sequences differ from a junction. Author abstract.

### nuScenes · 2019 preprint

**9/10** (3/3/2/1). Defines a detection evaluation based on ground-plane centre distance and separate matched-error terms. The benchmark averages AP over 0.5, 1, 2 and 4 m thresholds. Detection evaluation. [Paper](https://arxiv.org/abs/1903.11027)

Report centre-distance AP alongside overlap AP. Keep the class map, range, matching rule and recall interpolation explicit when comparing a paper using this metric.

### Towards Stable 3D Object Detection · 2024

**9/10** (4/2/2/1). The Stability Index compares the consistency of confidence, localization, extent and heading over time. The authors benchmark detectors on Waymo and study a training objective for consistency. [Paper](https://arxiv.org/abs/2407.04305)

Report within-vehicle fluctuations in addition to each vehicle’s fraction of sightings found. A consistently misplaced box can be stable. Show signed error and missed intervals alongside variability.

### Score Refinement for Confidence-Based 3D Multi-Object Tracking · 2021

**8/10** (3/2/2/1). Benbarka et al. adjust track scores as matches arrive or disappear and use the score in track termination. Their tracking comparisons include AMOTA and MOTA. [Paper](https://arxiv.org/abs/2107.04327)

First replay the score update with track membership and lifetime locked. Only then allow termination to change. Persistent false tracks can also accumulate support.

### Focal Loss for Dense Object Detection · 2017

**9/10** (4/3/1/1). Lin et al. reduce the contribution of easy examples to dense detection training. RetinaNet tests the idea where many labeled background anchors would otherwise dominate the loss. [Paper](https://arxiv.org/abs/1708.02002)

The pilot applies hard focal supervision only at positive centres. Measure background gradients separately. Adding negatives requires trustworthy labels for free space, since a missing teacher box can hide a real vehicle.

### Calibrating Deep Neural Networks Using Focal Loss · 2020

**7/10** (2/2/2/1). Mukhoti et al. investigate classification calibration with focal loss and temperature scaling on vision and language tasks. They also discuss limits under distribution shift. [Paper](https://arxiv.org/abs/2002.09437)

On source validation define success as a unique matched Car at the declared overlap. Plot empirical precision and counts by confidence band. Classification confidence alone does not establish box quality on the new intersection.

### The Implicit Bias of Gradient Descent on Separable Data · 2017 preprint

**7/10** (2/2/2/1). For an unregularized linear logistic model on separable examples the direction approaches a maximum-margin solution slowly. The decision boundary can keep changing after training errors disappear. [Paper](https://arxiv.org/abs/1710.10345)

Log weight direction and the distribution of signed margins on fixed source patches. AdamW, soft supervision, focal loss and ambiguous negatives violate the simple setting. Use this as a competing explanation for continued movement.

## Grokking and competing explanations for delayed improvement

### Grokking · 2022

**5/10** (1/1/2/1). Power et al. show a long gap between fitting training examples and solving unseen examples. On modular division with half the examples, training approaches perfection before 1,000 steps while validation takes nearly a million. Figure 1. [Paper](https://arxiv.org/abs/2201.02177)

Plot both curves against updates and unique vehicles. That training horizon is specific to symbolic prediction and gives no roadside compute prescription.

### Omnigrok · 2022

**6/10** (2/1/2/1). Liu et al. elicit delayed generalization on MNIST, IMDb and QM9. Initial scale, sample count and regularization alter whether and when it appears. Figure 3 and Section 4. [Paper](https://arxiv.org/abs/2210.01117)

Record initial and per-layer norms. Artificially enlarging a pretrained detector can manufacture a delay while harming the practical starting point.

### Progress Measures for Grokking via Mechanistic Interpretability · 2023

**7/10** (2/2/2/1). Nanda et al. isolate components of a transformer solving modular addition. Removing or retaining selected frequencies reveals changes in the learned computation ahead of the visible accuracy jump. [Paper](https://arxiv.org/abs/2301.05217)

Borrow the intervention logic. Hold candidate cells fixed, swap readout and regression outputs and measure continuous error. There is no reason to assume a Fourier algorithm for vehicle detection.

### Grokking as the Transition from Lazy to Rich Training Dynamics · 2023

**6/10** (2/1/2/1). Kumar et al. study a two-layer network on polynomial regression. Its early fit largely uses initial features. Later feature learning can improve generalization even without explicit regularization. [Paper](https://arxiv.org/abs/2310.06110)

Check feature changes only in branches allowed to learn. A regression branch might change its internal representation. The frozen heatmap stem cannot explain an emerging Car score by that mechanism.

### On the Dynamics of Delayed Generalization in Linear Models · 2026

**8/10** (3/2/2/1). Vedantam et al. study separable data with exponential-tail losses. They connect a period dominated by support vectors to slow boundary movement and test bias predictions on MNIST. [Paper](https://arxiv.org/pdf/2602.08302)

This is the closest theoretical control for the single Car row. Compare intercept, scale and direction replays. Noisy teacher targets and the actual optimizer prevent a direct prediction of the delay.

### To Grok Grokking · 2026

**6/10** (2/2/1/1). Xu, Vardi and Safran bound delayed generalization in overparameterized ridge regression. Hyperparameters can extend or remove a period of poor generalization after an early fit. [Paper](https://arxiv.org/abs/2601.19791)

A frozen feature map leaves room for time-dependent generalization. A ridge probe on source patches can test that possibility cheaply. Squared error and the detector’s training objective have different dynamics.

### Statistical Vignettes on the Grokking Phenomenon · 2026

**6/10** (2/1/2/1). Gning and Dohmatob distinguish fitting nuisance features, learning useful features and attaining test accuracy in a tractable model. Similar plateaus can arise under different signal strengths and sample counts. [Paper](https://arxiv.org/abs/2610.18811)

Hold the number of updates fixed and vary repeated versus distinct source trajectories. Keep trajectory length and class balance visible. More repeated frames can make a curve look well supported.

### ILDR · 2026

**5/10** (1/1/2/1). Golwala uses separation between class centres relative to within-class scatter in penultimate features as an early indicator in structured tasks. The paper compares signals across seeds. [Paper](https://arxiv.org/abs/2604.20923)

On a fixed panel this statistic should stay constant in the frozen stem. A changing value there would expose a changing probe set or feature pipeline. Do not import its trigger threshold into a sparse heatmap.

### The Norm-Separation Delay Law of Grokking · 2026

**5/10** (1/1/2/1). The authors relate delay to a ratio of parameter norms and an effective contraction rate under structural assumptions. Their analysis depends on the regime and the separation of solutions. [Paper](https://arxiv.org/abs/2603.13331)

Record norms by parameter group before scaling compute. A ratio that requires the eventual solution cannot prospectively tell us when to stop. Compare any forecast to a fixed-budget rule on independent runs.

### Grokfast · 2024

**4/10** (1/1/1/1). Amplifies slow components of gradient history. The reported 50.49× acceleration comes from a selected moving-average and weight-decay configuration on a modular task. Section 4.1. [Paper](https://arxiv.org/abs/2405.20233)

A speedup in time to an accuracy threshold differs from higher final AP and from device speed. Persistent pseudo-label mistakes can also produce slow gradients. Defer until a delay reproduces.

### Grokking at the Edge of Numerical Stability · 2025

**6/10** (2/1/2/1). Prieto et al. trace stalled generalization in their tasks to logit growth and finite-precision softmax collapse. They study alternative normalization and gradient projection. [Paper](https://arxiv.org/abs/2501.04697)

Log saturation, gradient norms and precision. The current Car loss uses a clamped sigmoid and binary cross-entropy. Its numerical failure mode needs a separate test.

### Grokking Explained · 2025

**7/10** (3/1/2/1). The authors compare rare subclasses with subclasses removed entirely and study induced distribution shift on MNIST. Weak coverage can produce late gains where absent examples prevent them. Abstract and subclass experiments. [Paper](https://arxiv.org/abs/2502.01774)

Measure how many independent night vehicles contribute positives. A hundred frames of one car cannot supply a missing viewpoint. This is a coverage hypothesis for detection.

### Grokking vs. Learning · 2025

**4/10** (1/1/1/1). On Ising phase classification and modular addition, gradual and delayed runs can learn similar features with different compressibility. The authors identify a particularly compressible gradual regime. [Paper](https://arxiv.org/abs/2502.01739)

Compare the strongest ordinary checkpoint at equal expense. A distinctive learning curve alone gives no reason to choose a larger model or longer run.

### A Systematic Empirical Study of Grokking · 2026

**5/10** (1/1/2/1). On addition modulo 97, matched optimization substantially reduces the apparent Transformer–MLP timing difference. The reported delay ratio is 1.11×. Abstract and controlled comparisons. [Paper](https://arxiv.org/abs/2603.25009)

Match learning rates, schedules and update counts before interpreting a backbone difference. This is one algorithmic task.

### Two Speeds of Learning · 2026

**7/10** (3/1/2/1). Separates feature quality from readout alignment using probes. An MNIST example shows how degraded representations and a misaligned readout can resemble sudden learning. Sections 3–4. [Paper](https://arxiv.org/abs/2605.27078)

Probe a fixed source validation set before and after head training. With a frozen encoder, feature drift there signals a caching or evaluation problem. The head itself may still learn features.

### Grokking Is Conditional and Fragile · 2026

**6/10** (2/1/2/1). An approximately 12k-parameter arithmetic study finds individual seed outcomes flip under CPU thread changes in 49 of 300 paired trials at the stated threshold. The aggregate rate remains statistically similar. Abstract. [Paper](https://arxiv.org/abs/2607.05104)

Save paired seeds and software details. Three seeds provide a feasibility screen with weak power to estimate incidence. Publish every trajectory.

### How to Tame Grokking · 2026

**5/10** (2/1/1/1). Effective dimensionality falls before delayed accuracy changes on the authors’ modular and permutation tasks. A spectral regularizer changes the timing. Method and experiments. [Paper](https://arxiv.org/abs/2607.11666)

Monitor the effective rank of trainable hidden activations on fixed inputs. Reduced rank could also mean loss of diversity. Require an external metric before interpreting it.

### A Spectral Theory of Grokking · 2026

**2/10** (1/1/0/0). For homogeneous networks under squared loss, the theory links residuals to evolving kernel directions. Decay that is too strong can prevent fitting. Experiments use modular addition. [Paper](https://arxiv.org/abs/2609.26679)

A mechanism to contrast with readout misalignment. The actual focal, binary and box losses violate those assumptions. A full kernel calculation is low priority.

### Misalignment of Low-Loss Regions Causes Grokking · 2026

**6/10** (2/1/2/1). Changing the modular-data split while keeping the task, size, optimizer and architecture fixed can suppress late validation improvement. The authors repeat their counterexample over ten seeds. Figure 4. [Paper](https://arxiv.org/abs/2610.00620)

Predeclare splits by time and identity. If a delayed gain appears only under a random frame split, temporal dependence is an alternative explanation.

### Phased Norm-Gated Weight Decay · 2026

**4/10** (1/1/1/1). The 25 December preprint raises decay after a training gate and shrinks excess weight norms. It reports 30 of 30 threshold crossings across modular multiplication, MNIST, QM9 and sparse parity. Abstract and Section 6. [Paper](https://arxiv.org/abs/2612.41913)

A candidate ablation only after a reproducible baseline. A falling pseudo-label loss can trigger a gate even while the student is learning false boxes. Use a source-defined trigger.

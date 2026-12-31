# Finding cars at a new intersection with frozen models

**Question.** Can the same camera and LiDAR system recover cars missed at night at a second intersection, with no local training or manual threshold changes?

Start by counting where the experimental LiDAR branch loses cars. If useful clusters exist but disappear during tracking, test the acceptance rule first. If objects disappear earlier, test background subtraction per laser beam. Both experiments can find cars with no camera box. Refining a box alone helps only after a car enters the pipeline.

This is a research plan. The numbers below come from existing development runs. The proposed experiments have no scores yet.

## What stays fixed

[Power et al.](https://arxiv.org/abs/2201.02177) studied delayed generalization during training on algorithmic tasks. [Nanda et al.](https://arxiv.org/abs/2301.05217) traced changes in the weights during modular addition. Neither study establishes that longer inference on a frozen detector produces the same effect. The useful experimental lesson is to measure intermediate progress when the final score barely changes.

At deployment, freeze weights, normalization statistics, thresholds, size priors and the procedure for selecting observations. Estimate sensor alignment, road height and background from a disjoint, earlier, unlabelled setup segment with a fixed duration and sampling rule chosen before transfer. Report that setup cost. Optimize only current scene quantities such as car positions and headings. Reset tracks at recording boundaries. Compare against the supplied calibration as a control. Call this **frozen inference with site setup**. A separate run using only supplied sensor metadata would test immediate deployment.

## What the existing results tell us

On the [development split](METHOD_AND_IMPROVEMENT.md), camera proposals covered 330 of 1,009 rainy-night car sightings. Of 679 misses, 549 had at least five raw laser returns. Multiple sightings can belong to one vehicle. Five raw returns may span several objects or disappear during filtering. The records do not establish how many of these misses can be recovered.

| Historical run, frames 540–2159 | Strict 3D AP | BEV AP | Centre-distance AP |
|---|---:|---:|---:|
| Unchanged INT8 detector | 1.83 | 3.69 | 6.45 |
| Past-only tracking and pooling, no seeds | 18.28 | 39.45 | 41.87 |
| Same mode with experimental LiDAR seeds | 18.31 | 39.49 | 42.03 |
| Offline, no seeds | 23.26 | 38.16 | 42.50 |
| Offline with experimental LiDAR seeds | 23.05 | 38.30 | 42.24 |

The [run ledger](../results_jetson/teacher/EXPERIMENTS.md) shows little aggregate separation between the seed pairs. The first two metrics historically merge trucks and buses with cars and use a 0.45 score cut. Centre distance counts cars only. Past-only describes the tracker and pooling. Calibration used the scored recordings. Selection used target labels across 86 variants. These are estimates from one intersection.

### Where a vehicle can disappear

- [propose.py, seeds](../code/edge/jetson_patches/final/propose.py#L198) limits points to the camera field of view, removes background and regions near existing boxes, filters by height, clusters points and requires at least ten points per cluster and a 2 m minimum observed length. A car seen end-on may show only one narrow face.
- [assemble.py, delayed](../code/edge/jetson_patches/final/assemble.py#L60) gives a majority-seed track 0.05 confidence until it has ten observations and three qualifying speed estimates above 2 m/s. Offline tracking uses ten observations and peak speed above 3 m/s. The default promoted score is 0.5. A stopped car can remain below the historical cutoff despite repeated observations. This is a testable failure mode. The selected [final runs](../code/edge/jetson_patches/final/final.sh) omit seeds.
- [geom.py](../code/edge/jetson_patches/final/geom.py#L77) already assigns detections and smooths motion. Assembly shares median size across observations. [fusefit.py](../code/edge/jetson_patches/final/fusefit.py#L71) already scores visible faces, projected edges and heading. Measure any extra constraint against this combination.

## Candidate methods and evidence

Priorities reflect which errors a method can address. Each row proposes a local experiment. Published numbers from different sensors, splits or metrics cannot forecast the gain here.

| Priority and method | Evidence and scope | Change to test | Main risk and check |
|---|---|---|---|
| 1. Confirm stopped cars with persistent surfaces | [HighwayScene](https://arxiv.org/abs/2608.14868) studies foreground extraction on fixed sensors. [Dao et al.](https://arxiv.org/abs/2404.06256) also report confusion with roadside structures in a pipeline that includes training. | In assembly, let a coherent cluster that appeared in previously clear space earn confirmation while stationary. Keep the movement rule as a control. | A bus shelter can look like a car. Count new false tracks on empty roads and misses on vehicles already stopped during setup. |
| 2. Background by laser beam | [Released implementations](https://github.com/HighwayScene/roadside-lidar-background-subtraction) model range histories and filter spatially. Foreground points still need classification. | Replace the voxel foreground signal in the seed branch only. Look for nearer surfaces across adjacent beams, then associate clusters across time. | Rain and moving vegetation produce short returns. Check wet and dry data separately. Verify the scan pattern first. |
| 3. Second viewing angle | [InfraDet3D](https://arxiv.org/abs/2305.00314) evaluates roadside sensors with geometric and trained detectors. Its scores use different criteria. | Compare south alone, north alone and registered LiDAR pairs. Test the second camera separately. Give the baseline the corresponding single-sensor choices. | Time offsets can create two cars from one. Check moving edges as well as stationary alignment. Keep the scored road area fixed. |
| 4. Free-space consistency | [Yoon et al.](https://arxiv.org/abs/1809.06972) use free-space queries for moving-object detection. Scoring roadside boxes this way is our proposed adaptation. | In the fitter, softly penalize a box when reliable first-return rays repeatedly pass through its solid interior to a farther surface. | Windows, missing returns and occlusion. Ignore glass-height rays, absent returns and space behind the first hit. Compare with identical proposals. |
| 5. Joint pose and shape refinement | [SOTracker](https://arxiv.org/abs/2103.06028) optimizes a track given an initial state. [Auto4D](https://arxiv.org/abs/2101.06586) uses learned refinement with shared size. | Refit one size and a sequence of poses to raw surfaces and image edges together. Use robust residuals and actual timestamps. Start offline on reliable links. | A wrong link corrupts several boxes. Split uncertain associations and examine turning and stopped cars separately. |
| 6. Resolve conflicting tracks | [Milan et al.](https://www.cv-foundation.org/openaccess/content_cvpr_2013/papers/Milan_Detection-_and_Trajectory-Level_2013_CVPR_paper.pdf) model exclusion in multi-object tracking. Roadside 3D gains remain untested. | Penalize two tracks claiming the same laser returns over several frames. Preserve adjacent tracks with independent surface support. | Overlapping rectangular boxes can represent two real cars. Audit queues, crossings and identity switches before suppressing any track. |

## First experiment and decision rule

1. **Repair scoring first.** Follow the [scoring plan](PLAN_TO_FEB_2027.md#fix-the-scoring-first). Audit north-only annotations, fix the common field of view and ignored regions, score cars separately, and rescore all controls with and without the historical cut. Record setup duration and calibration provenance for each recording.
2. **Trace losses on development data.** Replay the existing seed branch and save candidate IDs through foreground filtering, clustering, size gates, fitting, track confirmation and final ranking. Use labels only in the diagnostic scorer. Count the first failed stage per missed sighting, unique vehicles and false tracks. For early stages count surviving points inside the annotated box, then use one-to-one centre matches within 2 m for fitted boxes. Break down by day/night, motion and raw returns (0–4, 5–9, 10+). Report ambiguous associations separately.
3. **Choose one intervention.** If valid fitted boxes disappear mainly at confirmation, compare the same tracks under the two confirmation rules. Require a previously observed clear surface, repeated nearer returns and a plausible vehicle footprint. If foreground extraction dominates, test beam subtraction first. The [converter](../code/edge/jetson_patches/tumtraf_to_dair.py#L76) retains only XYZ and intensity. Check original beam IDs or validate an angular lookup using raw sensor coordinates. If the ten-point gate dominates, test motion-aligned accumulation before that gate on provisional clusters. Keep the old fitter and ranker fixed for that comparison.
4. **Screen before scoring.** On source or unlabelled setup data, insert vehicle-sized surfaces with occluded background points removed. Include stops, turns and adjacent vehicles. For the beam test use the [existing screen](NEXT_TECHNIQUES.md) of at least 80% recovery with five or more visible returns, ten percentage points over voxel seeds and at most 0.10 false clusters per empty control frame. Test past-only output by truncating sequences and comparing the shared prefix with setup frozen.
5. **Decide on common data.** Compare against both the selected seed-free version and the old seed branch. At one false positive per frame require at least five percentage points more rainy-night recall within 2 m over the selected version, two previously missed vehicles and at most 0.5 AP loss in either overlap metric. Report a full recall versus false-positive curve and a separate fixed operating threshold chosen before transfer. For box-only changes require at least one strict 3D AP point gained with at most two percentage points of recall lost. These are proposed gates, subject to the existing experiment budget.
6. **Verify transfer.** Freeze the chosen recipe and all constants before scoring another intersection. Keep frames 0–539 reserved under the [test protocol](../results_jetson/teacher/HELDOUT_PROTOCOL.md). Extend it before using more sensors. A different recording at the same mast tests new traffic only. Report per-vehicle coverage alongside frame AP, results after removing each vehicle, and paired 95% time-block intervals at 2, 5 and 10 seconds. Require positive gains in strict 3D and centre-distance AP at both sites under the [project rules](PLAN_TO_FEB_2027.md#rules-that-keep-the-results-honest). Report inconclusive results and all failed variants.

A larger GPU can evaluate candidate poses in parallel or replay long recordings. For a fair speed comparison, hold candidate count and stopping rules fixed, verify matching outputs, then measure batch-one latency, peak memory and power on the Jetson. Report setup and offline work separately. A 100 ms frame budget remains a target.

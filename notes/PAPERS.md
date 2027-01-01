# Papers for the roadside label-free adaptation study

## Short answer

Current work uses the fixed sensor as a source of free supervision. Static structures recur, cars stay visible across many frames, and a second roadside view adds points. The common recipe is: make conservative geometric or motion proposals, aggregate them over time, refine size and pose with a track, then train a detector or student. Camera–LiDAR fusion helps class identity and visibility, but calibration, ground height, object size, and pseudo-label confidence remain the fragile parts.

The closest real-roadside method is Dao et al. (IV 2024). Before any labelled fine-tuning, its first self-training round raises A9 mAP from 4.3 to 21.89; it uses multi-RSU/multi-frame LiDAR, scene flow, multi-scale clustering, tracklet aggregation, ICP refinement, and VoxelNext. The closest conceptual method is Xu et al. (ECCV 2026): fixed RSUs learn from persistence and tracking, then teach an ego detector. Its main results are CARLA simulation, not a real unseen intersection. UrbanTwin challenge solutions show that synthetic-only roadside training can work on one 8 GB GPU when the twin is corrected for point density, coordinate frame, object size, and ground height.

The five actions below follow the current error budget, in order.

1. **Find cars without the camera — Jetson now.** Use beam-wise background subtraction with spatial support, then LISO-style temporal aggregation for candidate tracks. Small test: run proposals on a short night block and measure car-proposal recall before any box fitting.
2. **Use track persistence to rank boxes — Jetson now.** Copy LISO’s strict track filter (at least four time steps and median confidence at least 0.3) and Dao’s multi-sweep tracklet agreement; use beam-wise foreground support as an independent feature. Smallest test: re-rank existing boxes only, with no threshold retuning, and report precision at an equal proposal count on a frozen development block.
3. **Calibrate confidence without target labels — Jetson now.** Use Hegde et al.’s Monte-Carlo-dropout uncertainty or attentive-prototype distance as a ranking signal, not as new geometry. Both need a network’s inner features or repeated runs with dropout, so they fit a learned detector (technique T4 or the February student), not our geometric boxes directly. Small test: compare score, predictive variance, track length, and prototype distance on unlabeled development frames; freeze one ranker before scoring.
4. **Fix bottom height and ground level — Jetson now.** Apply a per-frame ground plane or local ground percentile before box fitting. Kumar and Soni’s gain came partly from correcting a sensor tilted about 6.5° relative to level synthetic training data, so their more-than-doubling is not an expected gain for our different geometry problem. Small test: perturb only bottom-z/ground plane on held-out development frames and measure centre-distance and strict 3D.
5. **Train a student only after the no-training proposal test — bigger GPU from February.** Reproduce a matched LiDAR self-training baseline, then replace its pseudo-label provider with the independent camera–LiDAR teacher. Keep source replay, pseudo-label count, and target split fixed.

These recommendations are our judgement. The numbers below are paper claims.

## Search keywords

| Topic | Search strings |
|---|---|
| Label-free roadside LiDAR | `"road-side units" "unsupervised object discovery" 3D detection`; `static roadside LiDAR temporal persistence pseudo labels`; `infrastructure label-free 3D perception` |
| Unsupervised LiDAR detection | `lidar-only self-supervised 3D object detection trajectory regularized`; `outdoor unsupervised 3D object detection pseudo-label tracking`; `SOAP stationary object aggregation pseudo-labelling` |
| Cross-site adaptation | `unsupervised domain adaptation roadside 3D object detection LiDAR`; `3D detection domain adaptation different sensor configurations`; `source-free domain adaptive LiDAR 3D detection` |
| Camera–LiDAR auto-labelling | `camera LiDAR pseudo-label 3D detection tracking`; `offline auto-labelling camera LiDAR 3D boxes`; `uncertainty-aware bounding boxes unsupervised 3D detection` |
| Night and rain | `static roadside LiDAR background subtraction night`; `beam-wise statistical background subtraction roadside LiDAR`; `adverse weather LiDAR 3D object detection benchmark` |
| Ground and box height | `roadside LiDAR ground plane box bottom height`; `fixed sensor ground leveling 3D detection`; `roadside LiDAR height-aware fusion` |
| Multi-roadside sensing | `roadside multi-LiDAR cooperative perception dataset`; `infrastructure-to-infrastructure 3D detection tracking`; `roadside multi-modal fusion camera LiDAR radar` |
| Synthetic twins | `UrbanTwin synthetic roadside LiDAR datasets`; `digital twin roadside LiDAR sim2real 3D detection`; `UrbanTwin Sim2Real LiDAR Challenge` |
| Fixed-sensor scoring | `fixed camera long-term vehicle tracking benchmark`; `average precision per track video object detection`; `trajectory-level evaluation repeated frames detection AP` |

## Paper notes

### 1. Dao et al., “Label-Efficient 3D Object Detection For Road-Side Units” — IV 2024

[arXiv](https://arxiv.org/abs/2404.06256) · [full HTML](https://arxiv.org/html/2404.06256v1) · [code](https://gitlab.inria.fr/mdao/label-efficient-rsu) · PDF: `2024_Dao_LabelEfficientRSU.pdf`.

Problem: label cost at fixed RSUs. Method: aggregate synchronized point clouds from multiple RSUs and three time steps; estimate scene flow; cluster at multiple scales; refine tracklet dimensions by aggregating points and refine pose with ICP. VoxelNext is trained from discovered boxes, then iteratively self-trained. Evaluation follows the nuScenes wheeled-vehicle protocol, merges wheeled classes, uses a 50 m radius, and reports mAP and NDS; discovery recall is matched at IoU 0.3. On V2X-Sim validation, discovery is 35.82 mAP / 35.12 NDS / 70.71 recall and refinement is 37.19 / 51.88 / 53.70. The closest rival result is A9: the first label-free self-training round raises mAP from **4.3 to 21.89** (409.1% relative increase); the paper does not report an IoU threshold for that nuScenes mAP, so do not restate it as IoU@0.5. V2X-Sim rises 37.19 → 75.84 in the first round. At iteration 3, V2X-Sim is 78.41 mAP / 69.67 NDS. A9 is a quantitative real dataset at the same Garching, Germany intersection as TUMTraf Intersection: two RSUs at 7 m height, each with an Ouster OS1-64, with 1,920 training and 240 validation samples. The paper’s separate Sydney recording uses an OS1-64 and Ouster Dome and is qualitative only. With 100 labelled clouds for fine-tuning, mixed self-training reaches A9 67.10 mAP / 67.81 NDS versus 69.64 / 71.40 fully supervised; the 100 labels are 5% of A9 training. Code is public; licence is not stated in the paper. Use: copy multi-sweep aggregation, tracklet dimensions, ICP refinement, and separate discovery/self-training/fine-tuning rows. Difference: learned training and a labelled fine-tuning arm remain; it is not a frozen target-label-free deployment. Full HTML read.

### 2. Baur et al., “LISO: Lidar-only Self-Supervised 3D Object Detection” — ECCV 2024

[ECVA PDF](https://www.ecva.net/papers/eccv_2024/papers_ECCV/papers/11661.pdf) · [code](https://github.com/baurst/liso) · PDF: `2024_Baur_LISO.pdf`.

Problem: train without cameras, labels, calibration, or high-precision GPS. Method: self-supervised LiDAR scene flow, KISS-ICP ego motion, 6D DBSCAN, forward/reverse tracking, strict track filtering, jerk-minimizing smoothing, then trajectory-regularized self-training. The initial tracker keeps tracks at least four time steps with median confidence at least 0.3; box dimensions use the 90th percentile of a track. On AV2, LISO-CP gives 0.335 BEV AP@0.5 and 0.188 3D AP@0.5 for movable objects; LISO-TF gives 0.294 and 0.176. On Waymo Open Dataset, LISO-CP gives 0.380 BEV AP@0.5 and 0.308 3D AP@0.5 for movable objects in the 100 m × 40 m area; LISO-TF gives 0.327 and 0.208. On KITTI, LISO-CP gives 0.330 BEV AP@0.5 and 0.159 3D AP@0.5 for movable objects in the 100 m × 100 m area. On nuScenes, LISO-CP gives 0.109 mAP and AOE 1.062 under the nuScenes protocol. Code is public; licence is not stated in the paper. Use: the strict track filter, confidence as a ranking feature, and the separation of moving-object discovery from movable-object detection. Difference: vehicle-mounted sequences and learned training; it is a bigger-GPU comparison, not a frozen roadside pipeline. Full PDF read.

### 3. Baumann et al., “Beam-Wise Statistical Background Subtraction for Static Roadside LiDAR” — 2026

[arXiv HTML](https://arxiv.org/html/2608.14868v1) · [arXiv](https://arxiv.org/abs/2608.14868) · PDF: `2026_BeamWiseBackgroundSubtraction.pdf`.

Problem: find foreground from static LiDAR without semantic labels, including when the camera is dark or absent. Method: model range per beam with density-aware CFTA, quantile Gaussian, or beam-wise GMM, then apply range-adaptive radius or angular support. HighwayScene uses 4,000 train, 1,000 validation, and 997 test frames; models train on 600 unlabeled frames and evaluate point-wise dynamic foreground at 100 m. With spatial filtering, beam-wise GMM reaches Ouster precision 99.47%, recall 99.39%, F1 99.43%; Blickfeld 98.71/95.25/96.95; AEVA 98.56/96.64/97.59. On the AEVA example, the per-point radius filter raises F1 from 86.26 to 97.59 at 5.95 ms/frame on an AMD 9950X. Four CoopScenes scenes also have F1 above 90% for at least one proposed method. This is point-wise foreground, not 3D-box AP. Code/data are stated to be public. Use: top Jetson-now proposal test for night cars, with an earlier recording as the background-training horizon. Difference: no class or box output. Full HTML read.

### 4. Ding et al., “RESOLVE: A Multi-Resolution and Multi-Modal Dataset for Roadside Cooperative Perception” — 2026

[arXiv HTML](https://arxiv.org/html/2606.31895v1) · [code](https://github.com/ASU-Suo-Lab/RESOLVE) · PDF: `2026_RESOLVE.pdf`.

Problem: isolate LiDAR sparsity from site and weather. Method/dataset: six LiDARs at three resolutions, synchronized cameras, four intersection directions, over 20,000 synchronized image frames, 26,000 point-cloud frames, 220,000 boxes, and 10 classes. Detection uses the nuScenes protocol: centre-distance matching and mAP/NDS, not a single IoU threshold. PointPillars LiDAR mAP is 75.1/79.7/80.6 at low/mid/high resolution; SECOND is 68.2/76.6/78.0. TransFusion-L is 82.5/86.6/89.1; BEVFusion camera–LiDAR is 86.3/92.6/93.1. The tracking protocol reports AMOTA and AMOTP. Code is public; the dataset is CC BY-NC-ND 4.0 after registration, and the code is MIT (GitHub README). Use: a real second-site benchmark and controlled sensor-density ablation. Difference: supervised benchmark, not label-free repair. Full HTML read.

### 5. Shahbaz et al., “UrbanTwin: High-Fidelity Synthetic Replicas of Roadside Lidar Datasets” — 2025

[arXiv HTML](https://arxiv.org/html/2509.06781v1) · [dataset](https://dataverse.harvard.edu/dataverse/ucf-ut) · PDF: `2025_UrbanTwin.pdf`.

Problem: real roadside labels are expensive and site-specific. Method: digital twins of LUMPI, V2X-Real-IC, and TUMTraf-I with lane geometry, static structure, sensor parameters, traffic behavior, boxes, tracking IDs, and segmentation. Each twin has 10,000 frames and six classes. For V2X-Real, SECOND trained on 8,000 synthetic frames reaches **63.18 AP at 3D IoU 0.5 for Car** on the real test set. LUMPI uses 6,496 real training / 1,624 real test frames and an equal 80/20 synthetic split, but Fig. 9 reports the comparison graphically rather than a text table. Licence is CC BY-NC-ND 4.0 on the arXiv HTML. Use: synthetic source for a bigger-GPU experiment, not a no-training fix. Full HTML read.

### 6. Chen and Kuo, “Fixing the Twin, Not the Detector: Sim-to-Real Roadside LiDAR Detection from Digital-Twin Data” — IEEE BigData Cup 2026

[arXiv full PDF](https://arxiv.org/pdf/2611.26035) · [code](https://github.com/dipper13579/urbantwin-sim2real-lidar).

Problem: synthetic roadside scans differ in point density, sensor frame, object size, box convention, and missing classes. Method: train CenterPoint only on synthetic data, correct the twin with unlabeled real statistics, add missing pedestrians/riders/clutter, rebuild objects at real size/density, and use fixed-sensor post-processing. The LUMPI track score is 0.5541 combined and V2X-Real is 0.8102; training uses a single 8 GB laptop GPU. LUMPI realism rises 0.589→0.947, versus 0.949 real-versus-real. The challenge scores 3D mAP at IoU 0.5 with R40 over 50 real test frames, plus realism; LUMPI has seven classes and V2X-Real maps vehicle/pedestrian/truck groups. The paper reports LUMPI real-size fine-tuning raising Car AP 0.557/0.562/0.570→0.623/0.629/0.636 on in-window validation frames; V2X-Real TTA raises validation mAP 0.434→0.461. Use: exact ground, density, box-size, static-map, and clutter tests. Difference: synthetic training is allowed and validation uses real frames; not a frozen V2XFusion repair. Full PDF read. The arXiv copy carries IEEE personal-use restrictions; do not redistribute the PDF beyond the raw-paper folder.

### 7. Kumar and Soni, “Winning Solution to UrbanTwin Sim2Real LiDAR Challenge 2026 (V2X-Real Track)” — 2026

[arXiv HTML](https://arxiv.org/html/2611.20431v2) · [PDF](https://arxiv.org/pdf/2611.20431) · [code](https://github.com/Arnavvvkumar/IEEE-BigData-2026-Cup---V2X-Track).

Problem: synthetic-only detector transfer to a fixed real roadside sensor. Method: calibrate CARLA to unlabeled real range/no-return statistics; train SECOND, VoxelNeXt, and PV-RCNN on synthetic scans; level every real scan; run six ground heights from −3.15 to −2.775 m; fuse boxes by BEV clustering and score-weighted means; then apply class-specific size/heading/point filters. V2X-Real has 50 real test scans and 1,547 boxes: 470 vehicles, 953 pedestrians, 124 trucks. Detection is mAP at 3D IoU 0.5 with R40, with IoU 0.7 also reported; final score is 0.6 normalized mAP + 0.4 realism. Final results: combined 0.8947, 3D mAP@0.5 0.6001, vehicle AP 75.59, pedestrian AP 44.95, truck AP 59.50, 3D mAP@0.7 0.2646, BEV mAP@0.5 0.6430, realism 0.9507. On 150-frame validation, per-scan leveling changes mAP 15.8→37.2 and multi-height/model fusion 49.3→56.3; vehicle heading averaging changes AP 75.4→80.0. Training is synthetic-only; real unlabeled scans calibrate the twin and real labelled development scans choose post-processing. Use: strongest ground-height and multi-height test. Difference: synthetic training, multiple detector passes, and a challenge protocol; not an inference-only teacher. Full PDF/HTML read.

### 8. Xu et al., “When the City Teaches the Car: Label-Free 3D Perception from Infrastructure” — ECCV 2026

[arXiv HTML](https://arxiv.org/html/2603.16742v2).

Problem: infrastructure should supervise a standalone ego detector without manual labels. Method: each static RSU uses MODEST persistence and DBSCAN, tracks objects and fixes sizes, trains a local CenterPoint, broadcasts boxes, and trains an ego detector. CIVET is CARLA: 12 RSUs per town, four RGB/depth cameras and a 128-beam LiDAR per RSU, 7k RSU frames per RSU, 5k ego-training frames, 3k ego-test frames, and 608k frames over four towns. Main CenterPoint results are Car/Pedestrian/Cyclist BEV AP 82.3/79.3/68.5, average 76.7, with supervised ego upper bound 94.4/91.8/96.6, average 94.3. Broadcast car precision/recall is 97.3/89.5 without noise and 91.0/83.6 with simulated communication noise. Rural→urban adaptation changes Car AP 59.2→81.9 and average 64.3→79.3. Evaluation uses BEV IoU 0.5 for cars and 0.3 for pedestrians/cyclists. Code/licence are not stated on the HTML. Use: direct persistence/tracking/fusion ablation. Difference: simulation-only and trained local RSU teachers; not a real fixed-site camera–LiDAR deployment. Full HTML read.

### 9. Hegde et al., “Uncertainty-aware Mean Teacher for Source-free Unsupervised Domain Adaptive 3D Object Detection” — 2021

[arXiv](https://arxiv.org/abs/2109.14651) · [full PDF](https://arxiv.org/pdf/2109.14651).

Problem: source detectors can assign high confidence to wrong target-domain boxes. Method: source-free iterative pseudo-label generation followed by a mean-teacher model; estimate predictive uncertainty with Monte-Carlo dropout and down-weight uncertain pseudo-label losses. It uses SECOND on Waymo→KITTI, Waymo→KITTI-rain, and Waymo→nuScenes, with KITTI AP at IoU 0.7 and nuScenes mAP/BEV-3D protocol. Waymo→nuScenes improves from source-only 25.39/15.25 BEV/3D mAP to 35.10/21.05; the uncertainty-aware teacher ablation on Waymo→KITTI reaches 75.35/64.56/61.02 easy/moderate/hard versus 75.28/58.11/56.55 without uncertainty weighting. Use: predictive variance as a label-free rank penalty and consistency check. Difference: it adapts weights with training; our smallest test should score existing boxes first without retraining. Full text read.

### 10. Hegde and Patel, “Attentive Prototypes for Source-Free Unsupervised Domain Adaptive 3D Object Detection” — WACV 2024

[CVF full PDF](https://openaccess.thecvf.com/content/WACV2024/papers/Hegde_Attentive_Prototypes_for_Source-Free_Unsupervised_Domain_Adaptive_3D_Object_Detection_WACV_2024_paper.pdf) · [CVF page](https://openaccess.thecvf.com/content/WACV2024/html/Hegde_Attentive_Prototypes_for_Source-Free_Unsupervised_Domain_Adaptive_3D_Object_Detection_WACV_2024_paper.html).

Problem: high confidence does not guarantee a correct pseudo-label after a sensor or site shift. Method: compute class prototypes with a transformer over ROI features, weight regions by prediction entropy, and down-weight boxes distant from the attentive prototype during source-free self-training. The next five numbers come from the WACV version and were not re-checked by a second reader. On Waymo→KITTI, SECOND-iou AttProto reports Car/Pedestrian/Cyclist AP@R40 66.86/55.38/48.46 at KITTI IoU 0.7; on nuScenes→KITTI, the moderate Car AP is 56.51 for SECOND-iou and 60.22 for PointRCNN. Its prototype ablation on nuScenes→KITTI Car moderate AP is 47.55 for mean features, 50.09 transformer, and 52.12 transformer plus entropy weighting. Use: prototype distance and entropy as a re-ranking feature for existing boxes, with no target labels. Difference: it retrains a detector and uses vehicle-mounted source/target datasets; test only the score ordering first. Full PDF read.

## Five targeted tests and their smallest versions

1. **Night proposals:** Baumann et al., beam-wise GMM plus range-adaptive radius. Needs fixed beam indexing and an earlier unlabeled background window. Test point-foreground recall/precision and the number of car clusters; only then fit boxes.
2. **Camera-failure recovery:** LISO’s motion/track proposals adapted to a static sensor, with Dao et al.’s multi-sweep tracklet aggregation. Needs synchronized consecutive LiDAR and a static map; no camera labels. Test whether a candidate appears in at least three sweeps and has coherent centre motion.
3. **Confidence ranking:** Hegde et al.’s uncertainty-aware mean teacher and Attentive Prototypes. Copy predictive variance as a penalty and entropy-weighted prototype distance as a second score; needs only unlabeled target frames, although the papers ultimately retrain. Smallest test: compute both scores for existing boxes, compare precision at a fixed proposal count on a frozen development block, and freeze the better ranker before scoring.
4. **Bottom height:** Kumar/Soni’s per-scan plane fit and multi-height inference, whose gain addressed a sensor tilted about 6.5° against level synthetic training data. Needs only current-scan ground points; no labels. Test one fixed ground fit versus six ground-height passes and compare centre-distance/strict 3D on a predeclared development block; do not generalize their doubling to our geometry.
5. **Box geometry:** the UrbanTwin challenge’s local-ground percentile / point-height fit, paired with Chen and Kuo’s real-density and object-size correction. Needs source size statistics or unlabeled point distributions; do not tune against held-out labels. Test bottom-z and size-only corrections on already matched boxes before allowing new proposals.

## Fixed-sensor scoring

What exists in the searched literature: long-duration fixed-camera tracking uses HOTA, recall, and identity statistics; roadside cooperative datasets such as RESOLVE use AMOTA/AMOTP; and nuScenes-style tracking averages MOTA/MOTP over operating points. These establish track-level evaluation, even though those searched references are not retained as paper notes here.

What I did not find: a roadside 3D detection benchmark that replaces frame AP with equal-weight physical-vehicle AP, or that reports frame AP, per-vehicle view coverage, ever-found rate, and track-level 3D box quality together. The safe novelty statement is: “we add a per-vehicle repeated-view audit beside standard frame AP,” not “we are the first to notice repeated views.”

## Fair comparison with the two closest papers

For Dao et al., match class mapping, 50 m range, coordinate convention, time context, and mAP/NDS definitions. Report discovery, first self-training round, later self-training, and labelled fine-tuning separately. A9 is the quantitative Garching, Germany dataset at the same intersection as TUMTraf Intersection: two 7 m RSUs, each with an Ouster OS1-64, 1,920 training and 240 validation samples. Its 4.3→21.89 first-round result is learned self-training, not a frozen detector, but it is directly relevant quantitative evidence; the Sydney OS1-64/Ouster Dome recording is separate and qualitative.

For Xu et al., do not compare headline AP directly: CIVET is CARLA, uses 12 RSUs/town and a moving ego vehicle, and evaluates cars at BEV IoU 0.5. A fair comparison must freeze the source detector, use only target-unlabelled fitting data, prevent target labels from choosing calibration/thresholds/size priors, and report proposal recall, box quality, frame AP, per-vehicle coverage, and track metrics.

## Licence and download notes

The TUMTraf-V2X **paper section 3.5** says the dataset itself is CC BY-NC-ND 4.0, while the **dataset website** says the same dataset is CC BY-NC-SA 4.0. These notices disagree about the same dataset; ask the authors which licence governs. The UrbanTwin arXiv paper states CC BY-NC-ND 4.0. The UrbanTwin challenge papers are arXiv copies of IEEE BigData Cup papers; keep them in the raw folder and do not redistribute them.

The RESOLVE GitHub README states the registered dataset licence is CC BY-NC-ND 4.0 and the code licence is MIT. The raw-paper directory contains downloaded PDFs beyond this retained set, but papers not included above were dropped rather than kept with unresolved main numbers. No paywalled source, restricted frame, RESOLVE label, proposal/private file, training run, or code experiment was used.

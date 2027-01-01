# T5 image detectors on DAIR-V2X-I

**RF-DETR Medium passed alone and with YOLO.** At equal false alarms it found 692 darkened views YOLO missed and lost 265, a net gain of 427 views. The union gained 420. Both held up by day. Neither D-FINE option passed. At fixed train cuts the RF-DETR gains were under 5 points but used fewer false alarms. For an offline follow-up I would choose RF-DETR alone. It found 7 more darkened views than the union and uses a single detector. It does not establish a gain on real night images.

## Decision rule

Before running detections I fixed the images, darkening, scoring and pass mark. A model or union had to gain at least 5 recall points on darkened images, have a paired 95% interval above zero there, and lose at most 1 point by day. Four separate comparisons were planned. The intervals are marginal. This is a screening test.

I sampled 600 training and 600 validation images without replacement from the official splits. I used the train split to choose confidence cuts and union settings, froze them, then processed the validation split once. All five methods use the same images and labels. The dark copy reduces linear light eightfold with gamma 2.2, then adds seeded Gaussian brightness noise with standard deviation 5 on an 8-bit scale. It tests exposure loss and noise. It does not simulate headlights, rain, blur or true night scenes.

I counted Car and Van labels at least 25 pixels tall in the camera annotations. In descending confidence each prediction takes the best unmatched label at IoU ≥ 0.50. Remaining boxes on shorter cars at the same overlap are ignored. A union drops a prediction if a higher-ranked box from the other detector overlaps it at IoU ≥ 0.60.

## Validation at equal false alarms

The 600 validation frames contained 8,143 eligible car views. YOLO at 0.30 made 407 false alarms by day (0.678 per image) and 469 on darkened images (0.782). Every model in the same condition uses exactly that count.

I used each ranked list up to the same number of false alarms as YOLO11m at 0.30 in that condition. This measures recall at a common cost. The validation ranking does not select a new deployment cut. Intervals use 10,000 paired resamples of 600 frames, seed 20261231. Every draw recomputes YOLO's budget. Frame sampling treats frames as independent.

| Image | Model | Found | Recall % | Change | 95% interval | New | Lost |
|---|---|---:|---:|---:|---|---:|---:|
| day | YOLO | 5445 | 66.87 | — | — | — | — |
| day | RF-DETR | 5470 | 67.17 | +0.31 | -1.24 to +1.71 | 413 | 388 |
| day | D-FINE | 5067 | 62.23 | -4.64 | -5.93 to -2.99 | 276 | 654 |
| day | YOLO + RF-DETR | 5497 | 67.51 | +0.64 | -0.91 to +1.66 | 364 | 312 |
| day | YOLO + D-FINE | 5360 | 65.82 | -1.04 | -1.94 to 0.00 | 157 | 242 |
| dark | YOLO | 5208 | 63.96 | — | — | — | — |
| dark | RF-DETR | 5635 | 69.20 | +5.24 | +3.73 to +6.44 | 692 | 265 |
| dark | D-FINE | 5320 | 65.33 | +1.38 | -0.16 to +3.07 | 557 | 445 |
| dark | YOLO + RF-DETR | 5628 | 69.11 | +5.16 | +3.67 to +6.38 | 688 | 268 |
| dark | YOLO + D-FINE | 5327 | 65.42 | +1.46 | 0.00 to +3.12 | 535 | 416 |

## Which car views changed

Counts are newly found views relative to YOLO on the same image. Height groups are 25–49, 50–99 and at least 100 px. Range groups are under 40, 40 to under 80 and at least 80 m in the label's x-y plane. Hidden counts a nonzero occlusion flag. Edge counts a nonzero truncation flag or a box within 1 px of the image boundary. These last two groups may overlap.

| Image | Model | Height groups | Range groups | Hidden | Edge |
|---|---|---|---|---:|---:|
| day | RF-DETR | 155 / 191 / 67 | 49 / 151 / 213 | 26 | 274 |
| day | D-FINE | 119 / 103 / 54 | 34 / 99 / 143 | 16 | 152 |
| day | YOLO + RF-DETR | 134 / 164 / 66 | 49 / 135 / 180 | 25 | 235 |
| day | YOLO + D-FINE | 45 / 60 / 52 | 33 / 67 / 57 | 14 | 78 |
| dark | RF-DETR | 234 / 283 / 175 | 160 / 212 / 320 | 41 | 455 |
| dark | D-FINE | 208 / 219 / 130 | 111 / 179 / 267 | 30 | 339 |
| dark | YOLO + RF-DETR | 233 / 280 / 175 | 160 / 210 / 318 | 41 | 452 |
| dark | YOLO + D-FINE | 198 / 211 / 126 | 107 / 174 / 254 | 26 | 321 |

## What the train cuts delivered

The 600 calibration frames gave YOLO budgets of 397 day and 419 dark false alarms. I tried shifts from −2 to +2 in 0.5 steps on the second model's log odds before union suppression. I chose the most training hits within budget, breaking ties toward zero. The table gives the resulting fixed cuts and their validation counts. Fixed cuts can overspend or underspend the reference budget.

| Image | Model | Shift | Cut | Found | FP | Recall % | Change |
|---|---|---:|---:|---:|---:|---:|---:|
| day | RF-DETR | — | 0.47038 | 5446 | 399 | 66.88 | +0.01 |
| day | D-FINE | — | 0.64745 | 5207 | 473 | 63.94 | -2.92 |
| day | YOLO + RF-DETR | 0 | 0.48148 | 5509 | 418 | 67.65 | +0.79 |
| day | YOLO + D-FINE | -1.5 | 0.35313 | 5454 | 453 | 66.98 | +0.11 |
| dark | RF-DETR | — | 0.41851 | 5590 | 438 | 68.65 | +4.69 |
| dark | D-FINE | — | 0.61825 | 5341 | 478 | 65.59 | +1.63 |
| dark | YOLO + RF-DETR | 1.5 | 0.76381 | 5587 | 440 | 68.61 | +4.65 |
| dark | YOLO + D-FINE | 0 | 0.62300 | 5349 | 481 | 65.69 | +1.73 |

## Isolated Jetson time

| Model | Mean ms | Median ms | 95th percentile ms |
|---|---:|---:|---:|
| YOLO11m | 113.31 | 108.83 | 134.37 |
| RF-DETR Medium | 468.90 | 469.43 | 471.60 |
| D-FINE Medium | 179.40 | 179.40 | 179.76 |

The 468.9 ms RF-DETR and 113.3 ms YOLO measurements used builder optimisation level 0 with TF32 disabled. They compare those builds only. On the same board a different 416×640 YOLO build at default optimisation took 31.0 ms in FP32 with TF32 enabled and 16.4 ms in FP16 for GPU execution alone. Those figures exclude preprocessing and decoding.

On an Orin Nano, each FP32 TensorRT 10.7 engine ran alone, batch one, TF32 off, builder optimisation level 0. After 10 warmups I timed 100 synchronised calls per model over 25 decoded training frames repeated four times. This includes resizing, normalisation, transfer, inference, decoding and return to CPU. It excludes JPEG I/O, darkening, union suppression and 3D fitting. No combined latency was measured.

### RF-DETR with the default TensorRT builder

Both engines fit on the 15 W Orin Nano. The same 576 × 576 ONNX export was built once per mode. The original comparison used level 0, disabled TF32 and capped workspace at 512 MiB. The new builds leave all three settings at their defaults, so the timing difference cannot be assigned to any one setting. FP16 allows TensorRT to select mixed precision.

| Build | GPU alone, mean ms | Whole image step, mean ms | Image median ms | Image p95 ms |
|---|---:|---:|---:|---:|
| Original FP32, TF32 off | — | 468.90 | 469.43 | 471.60 |
| Default FP32, TF32 allowed | 63.05 | 97.79 | 98.17 | 98.68 |
| Default with FP16 | 25.01 | 55.10 | 55.29 | 55.82 |

The last three columns use the isolated 100-call protocol above. GPU alone is the separate `trtexec` measure over 200 iterations. After a power interruption between experiments, a repeat of the one-LiDAR FP32 control on 1,620 frames produced identical boxes. Mean time was 63.9 versus 64.1 ms, p95 was 97.4 versus 97.2 ms. The image, box and overall means met their 5% limits and p95 met its 10% limit.

#### How many detections changed?

We compared each rebuild with the original RF engine on 600 DAIR training frames and the same 600 dark copies. We applied each raw confidence cut to both runs. Within each picture, we paired boxes one to one in ascending order of the largest absolute difference among the four edges, stopping above 20 pixels. The edge column counts pairs with a difference over 1 pixel. The score column counts differences over 0.01. Either counts a pair only once. The two unpaired columns include threshold crossings.

| Cut | Exposure | Build | Original | Paired | Edge | Score | Either | Original only | Rebuild only |
|---|---|---|---:|---:|---:|---:|---:|---:|---:|
| T5 train | Day | FP32 | 5674 | 5669 | 6 | 22 | 26 | 5 | 1 |
| T5 train | Day | FP16 | 5674 | 5659 | 25 | 60 | 75 | 15 | 16 |
| T5 train | Dark | FP32 | 5793 | 5789 | 8 | 17 | 21 | 4 | 7 |
| T5 train | Dark | FP16 | 5793 | 5774 | 30 | 76 | 92 | 19 | 14 |
| 0.30 | Day | FP32 | 7930 | 7921 | 29 | 59 | 79 | 9 | 12 |
| 0.30 | Day | FP16 | 7930 | 7882 | 127 | 187 | 263 | 48 | 34 |
| 0.30 | Dark | FP32 | 7203 | 7193 | 22 | 38 | 47 | 10 | 14 |
| 0.30 | Dark | FP16 | 7203 | 7169 | 93 | 148 | 204 | 34 | 26 |
| 0.05 | Day | FP32 | 34795 | 34187 | 4426 | 1007 | 4718 | 608 | 585 |
| 0.05 | Day | FP16 | 34795 | 33438 | 11373 | 3044 | 12100 | 1357 | 1355 |
| 0.05 | Dark | FP32 | 27589 | 27063 | 3436 | 862 | 3674 | 526 | 511 |
| 0.05 | Dark | FP16 | 27589 | 26450 | 8312 | 2463 | 8983 | 1139 | 1140 |

At the frozen T5 training cuts (day 0.47038, dark 0.41851), 47 of 11,458 pairs changed in FP32 (0.41%) and 167 of 11,433 in FP16 (1.46%). Both builds change many more low-confidence boxes. Neither was used to repeat validation, recalibrate the detector or run the target experiment. These counts cannot establish an accuracy change.

## Reproduction and limits

See the [commands and input layout](../../code/edge/t5/README.md). RF-DETR Medium has 33.69M parameters and D-FINE Medium has 19.56M. RF-DETR Medium is the larger model here. The fixed inputs were 576 square for RF-DETR, 640 square for D-FINE and 384 by 640 after aspect-preserving YOLO resizing and padding.

- [YOLO11m COCO](https://huggingface.co/Ultralytics/YOLO11/resolve/8b8ac7d1fae7468f85dbf89670dd66f41f485aab/yolo11m.pt). [Ultralytics code and models](https://www.ultralytics.com/license) use AGPL-3.0 or an enterprise license. The downloaded .pt serves only as a checksum. Use the project's prior raw ONNX export of those weights with 384 by 640 shapes.
- [RF-DETR Medium COCO](https://huggingface.co/Roboflow/rf-detr-medium/resolve/1b5b672408f86dd38e05dd3cf3f2e0834e545a59/model.safetensors). [Code and weights](https://github.com/roboflow/rf-detr) and [model card](https://huggingface.co/Roboflow/rf-detr-medium) state Apache-2.0.
- [D-FINE Medium COCO release](https://github.com/Peterande/storage/releases/download/dfinev1.0/dfine_m_coco.pth) and [safetensors conversion](https://huggingface.co/ustc-community/dfine-medium-coco/resolve/4ab9f5e466432f4fcf9a9a023da6aa5ecc9c9829/model.safetensors). [Upstream](https://github.com/Peterande/D-FINE) and [model card](https://huggingface.co/ustc-community/dfine-medium-coco) state Apache-2.0. COCO only. The converted tensors all match upstream by value after splitting attention projections. Only the original .pth is loaded with torch.load and weights_only=True.
- Both alternatives use [Transformers](https://github.com/huggingface/transformers/blob/main/LICENSE) under Apache-2.0. Local safetensors only. No remote model code.

The first D-FINE output-order comparison failed because two queries swapped. Checking boxes and logits after a one-to-one permutation passed. The original RF-DETR export hit an unsupported antialiased resize. I precomputed its position tensor at 576 px. Two unnormalised noise inputs failed the strict all-query comparison. Both tests using the model's documented normalisation passed. Repeated exports produced identical hashes. On one actual training frame each alternative's TensorRT car queries at confidence ≥ 0.05 were within 0.000005 of both PyTorch and CPU ONNX in normalised coordinates and probability. YOLO raw outputs agreed with CPU ONNX within 0.00018. I did not load the pickled YOLO module for a PyTorch comparison.

All five synthetic scoring tests passed. No training, target scoring or real night test was done. The three example pairs, per-image outputs and model files stay outside Git.

### SHA-256

```
5963abb85d91a3734015180b0b8445075531364fc3c3f896d180c71d9f4798bf df.onnx
0f37334e49d96be879d9d92ccf7d2863a0a653b07dd69120c990baaae5a7fb51 rf.onnx
b1a14fda35177f5b8712fb6413aef284ef8704184c109f0382ad9f9d8d9cc5d0 yolo.onnx
faf8936e0ae48c355a65d66d9272b331d21d09ea52d09d46e8e71c05523e660f yolo11m_raw.onnx
d5ffc1a674953a08e11a8d21e022781b1b23a19b730afc309290bd9fb5305b95 yolo11m.pt
b44a7586bf490858c7b8bce9e44bd025cb88724df9a07a8deb3ae1c12e608195 dfine_m_coco.pth
e52098adc46969794fbdd16e0548a62b81ba0c0f4b14392676edba50be9a69f6 rf-detr-medium\model.safetensors
5a53154fb87af91ad1ca3081599f21423a5681c46b613e15f2ff556837b02634 dfine-medium-coco\model.safetensors
868aa595c1ec2cb8f5b45a1e2ddca3bd8f16b2580188afc80a71413eb84b0c39 RULE.md
82041a050fdef0c78f84725d08f56c38e686916edc617e865b5deb8261f47d41 sample.json
45936174e2e93bec0bde12f22e61e9957040a2e4ff3ac323de8c664cea840c9f settings.json
f74e5f88319c0381366758dac98c74cdeb628831695fd07b1667702c1bb04534 result.json
```

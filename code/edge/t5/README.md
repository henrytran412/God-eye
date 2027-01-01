# T5 source check

This is an image-only test on DAIR-V2X-I. It uses the existing Jetson queue and the existing YOLO11m raw-head ONNX export. Keep every input and generated file outside Git.

## Laptop

Install PyTorch 2.8.0 (CPU), torchvision 0.23.0, Transformers 5.27.1, safetensors 0.8.0, NumPy 2.2.6, ONNX 1.17.0 and ONNX Runtime 1.32.0 in an isolated Python 3.12 environment. Set OMP_NUM_THREADS to 1. In a separate results directory, put each local safetensors file and its config.json in the folder named in the [results note](../../../results_jetson/teacher/T5_IMAGE_DETECTOR.md). Use the revisions linked there. Put dfine_m_coco.pth and yolo11m_raw.onnx alongside the two folders. Set T5 to the absolute path to this code.

```sh
python "$T5/test_score.py"
python "$T5/export.py" compare
python "$T5/export.py" both
python "$T5/resize_yolo.py" yolo11m_raw.onnx yolo.onnx
```

Only the original D-FINE release uses torch.load, with weights_only=True. The other two export inputs are safetensors. The YOLO script accepts the existing raw ONNX graph ending at the 64 box and 80 class channels before decode. It changes the 416-pixel input height to 384 for a 16:9 picture and updates the attention grid and output sizes accordingly. The YOLO .pt file is only for checksum comparison.

## Jetson

Use the queue for each job. Copy source.py, detect.py, run.py and the three ONNX files to ~/godeye/exp/t5. Create ~/godeye/out/exp/t5. Inside the existing container, work from the first directory. Use one thread for OpenMP and set YOLO_CONFIG_DIR to a writable folder in the output directory. The commands below describe job contents in order. Build each engine separately. X and O are the absolute paths to the input and output directories.

```sh
python3 -B source.py
timeout 810 /opt/tensorrt/bin/trtexec --onnx="$X/$name.onnx" --saveEngine="$O/$name.engine" --builderOptimizationLevel=0 --memPoolSize=workspace:512 --noTF32 --skipInference
python3 -B run.py smoke
```

Use yolo, df and rf for name. Copy sample.json and the three check archives back to the laptop results directory. Run `python "$T5/check_engine.py" .` there. Check the sample hash and compare training outputs with ONNX before using them. The three example JPEGs are training pairs and must stay private.

Use `python3 -B run.py train START STOP` to process ranges of the 600 training images. Each job stops starting new frames after 750 seconds. The output is one complete JSON file per frame. Resume at the first missing index. Copy the train directory back and run `python "$T5/score.py" . train` on the laptop. Freeze the resulting settings.json. Only then run the same sequence for val. Keep the validation image pass and scoring pass single-use. For the last job use the queue's zzz prefix and `python3 -B run.py time`.

## Interpretation

The equal-budget comparison reads a point on a ranked recall curve. The confidence cut that achieves exactly the same budget can change across samples. It is never used as a deployment setting. The secondary counts at the frozen train cut show how far false alarms drift. A threshold cannot always reproduce a prefix when scores tie. Ranking uses frame ID and box geometry to break ties without looking at hits.

No detector is trained. The synthetic low-exposure pictures isolate one perturbation. Passing this screen would justify considering a separate experiment on real dark scenes.

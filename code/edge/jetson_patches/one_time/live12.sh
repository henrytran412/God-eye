#!/bin/bash
# The live row, without a claim: version 12 (lidar_det/live_closer.py) on the run's own files. A frame's boxes use that frame and earlier ones.
#   BOXES=t4b.pkl FINAL=<final/ with the calibration of this run> OUT=live.pkl bash live12.sh        runs inside the container, needs PILLARS
# BOXES.work is the work folder of final_both.sh: the unchanged detector's trucks and buses and the 2D boxes come from there. The LiDAR
# detector runs again, because its road plane must be that of live_maps/. Those two maps are made from s03 (May), never from s01 or s02:
# version 12 was scored with maps of s02's last 24 frames, and those come after the locked ones. No directions are known at the start.
set -euo pipefail
HERE=$(cd "$(dirname "$0")" && pwd); L=$(dirname "$HERE")/lidar_det; M=$HERE/live_maps; B=$BOXES.work; W=$OUT.work; mkdir "$W"
get(){ python3 -c "import json; v = json.load(open('$B/site.json'))['$1']; print(*v if isinstance(v, list) else [v])"; }
export PYTHONDONTWRITEBYTECODE=1 OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1 CUBLAS_WORKSPACE_CONFIG=:4096:8 NORTH=$(get north)
python3 -W ignore "$B/code/detect.py" --fixed-order "$PILLARS" --root "$(get root)" --frames $(get frames) --lidars both --north "$NORTH" --road "$M/road.pkl" --out "$W/dets.pkl"
CFG=$B/configs/V2X-I/det/centerhead/lssfpn/camera+pointpillar/resnet34/site.yaml PRED=$B/det_own.pkl YOLO=$B/yolo.json DETS=$W/dets.pkl MAPS=$M SOURCE=$L/source_score.json OUT=$W/live.pkl bash "$L/live_closer.sh"
mv "$W/live.pkl" "$OUT"

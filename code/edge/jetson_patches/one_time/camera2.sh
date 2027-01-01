#!/bin/bash
# The second question's version: the candidate plus the second camera's cars, by T2's and version 8's own steps. Runs inside the container.
#   BOXES=t4b.pkl CALIB2=calib2.json OUT=t4b_cam.pkl bash camera2.sh        BOXES.work is the work folder of final_both.sh
# 2D boxes on the second camera's pictures; the final version's boxes from them, with the same points, road and background; cars that our
# version with both LiDARs does not have (join.py); of these the ones with 5 or more returns and no car of the candidate within 2 m.
set -euo pipefail
J=$(cd "$(dirname "$0")/.." && pwd); B=$BOXES.work; W=$OUT.work; mkdir "$W"; C=$B/configs/V2X-I/det/centerhead/lssfpn/camera+pointpillar/resnet34/site.yaml
get(){ python3 -c "import json; print(json.load(open('$B/site.json'))['$1'])"; }
export F=$B/code PYTHONDONTWRITEBYTECODE=1 LIDARS=both NORTH=$(get north); export PYTHONPATH=$F:${PYTHONPATH:-}; X=$J/second_camera
python3 -W ignore "$X/south2.py" yolo_cache.py "$C" --weights "$F/weights/$(basename "$YOLO")" --imgsz 640 --out "$W/yolo.json"
CALIB=$CALIB2 YOLO=$W/yolo.json BG=$B/bg.pkl CFG=$C PRED=$B/det_own.pkl OUT=$W/south2.pkl bash "$X/boxes.sh"
python3 -W ignore "$X/join.py" "$B/both.pkl" "$W/south2.pkl" --calib "$(get root)/calib" --out "$W/joined.pkl" --boxes "$W/south2_boxes.json"
python3 -W ignore "$J/lidar_det/add_camera.py" "$BOXES" --camera "$W/joined.pkl" --ours "$B/both.pkl" --root "$(get root)" --north "$NORTH" --out "$OUT"

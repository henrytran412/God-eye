#!/bin/bash
# Our versions made from short development windows alone, for power.py: the locked recordings last half a minute, and an offline version learns its
# background, tracks and headings from the recording. Runs inside the container. What looks at single frames only (the unchanged detector, the 2D
# boxes, PointPillars) is cut out of a full run of final_both.sh instead of being made again.
#   FULL=<work folder of a full run on 540-2159> CAL=calib.json CAL2=calib2.json OUT=<folder> bash windows.sh 564 673 ...      first frames, 270 each
set -euo pipefail
HERE=$(cd "$(dirname "$0")" && pwd); F=$(dirname "$HERE")/final; export YOLO=${YOLO:-/home/sjsujetson/godeye/weights/yolo11m.pt} PYTHONDONTWRITEBYTECODE=1 OMP_NUM_THREADS=1
for a in "$@"; do
  B=$((a + 270)); O=$OUT/$a; W=$O/t4b.pkl.work; mkdir -p "$W"; cp "$CAL" "$O/calib.json"
  python3 -W ignore - "$FULL" "$W" "$a" "$B" "$F" "$O" <<'P'
import json, pickle, sys
import mmcv
full, w, a, b, f, o = sys.argv[1:]; a, b = int(a), int(b); i, n = a - 540, b - a; assert a >= 540
s = json.load(open(f"{full}/site.json")); s.update(frames=[a, b], calib=f"{o}/calib.json"); json.dump(s, open(f"{o}/site.json", "w"))
mmcv.dump(mmcv.load(f"{full}/det_own.pkl")[i:i + n], f"{w}/det_own.pkl")
y = json.load(open(f"{full}/yolo.json")); json.dump({**{str(k): y[str(i + k)] for k in range(n)}, "tokens": y["tokens"][i:i + n]}, open(f"{w}/yolo.json", "w"))
d = pickle.load(open(f"{full}/lidar.pkl", "rb")); pickle.dump(dict(args=d["args"], boxes={k: v for k, v in d["boxes"].items() if a <= int(k) < b}, ms=[]), open(f"{w}/lidar.pkl", "wb"))
P
  SITE=$O/site.json OUT=$O/t4b.pkl RESUME=1 bash "$F/final_both.sh"; cp "$W/both.pkl" "$O/t1_both.pkl"
  cp -r "$F" "$O/k01"; cp "$CAL" "$O/k01/inputs/calib_A.json"; C=$W/configs/V2X-I/det/centerhead/lssfpn/camera+pointpillar/resnet34/site.yaml
  FINAL_DEV=1 YOLO_CACHE=$W/yolo.json CFG=$C PRED=$W/det_own.pkl OUT=$O/k01_no_seeds.pkl bash "$O/k01/final.sh"
  BOXES=$O/t4b.pkl CALIB2=$CAL2 OUT=$O/t4b_cam.pkl bash "$HERE/camera2.sh"; echo "== window $a done $(date +%T)"
done

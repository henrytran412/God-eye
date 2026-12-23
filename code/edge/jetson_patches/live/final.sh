#!/bin/bash
# The final LIVE version (run k05_live_no_seeds), for any consecutive frame range. Runs in the container.
#   [MAPS=s03|s02] CFG=... PRED=... OUT=... bash final.sh
# Live here means: a frame's boxes use that frame and earlier ones of its recording, never later ones.
# Not live: the camera calibration was estimated beforehand from the development recordings.
# The road and background maps are prepared beforehand from ONE other recording:
#   s03 (default, for the held-out frames): another day, but recorded LATER than s01 and s02;
#   s02 (development runs of k05): March, recorded before s03 and s04.
# Run time is not guaranteed: nothing here has been shown to run in real time.
# START and YOLO are accepted but not needed (see final/final.sh). Frames 0-539 are refused unless
# FINAL_HELDOUT=approved; a recording without a checked calibration stops the run.
set -eu
# fixed in the held-out test and its rehearsal: settings from outside count only with FINAL_DEV=1
[ "${FINAL_DEV:-}" = 1 ] || unset MAPS WEIGHTS YOLO_CACHE
F=$(cd "$(dirname "$0")" && pwd); W=$OUT.work; mkdir -p "$W"; I=$F/inputs
export PYTHONPATH=$F:${PYTHONPATH:-} PYTHONDONTWRITEBYTECODE=1
Y=${YOLO_CACHE:-$W/yolo.json}; WEIGHTS=${WEIGHTS:-/home/sjsujetson/godeye/weights/yolo11m.pt}
[ -e "$Y" ] || python3 "$F/yolo_cache.py" "$CFG" --weights "$WEIGHTS" --imgsz 640 --out "$Y"
case ${MAPS:-s03} in
s03) ROAD=$I/road_s03b.pkl; BACK=$I/bg_s03_any.pkl ;;
s02) ROAD=$I/road_s02.pkl; BACK=$I/bg_s02_any.pkl ;;
*) echo "MAPS must be s03 or s02"; exit 1 ;;
esac
P(){ python3 "$F/propose.py" "$CFG" --yolo "$Y" --size "$I/size_virtuallidar.json" --calib "$I/calib_A.json" --roadmap "$ROAD" --fuse "$@"; }
P --out "$W/base.props"
python3 "$F/links.py" "$W/base.props" --causal --clip "$I/clip_virtuallidar.json" --out "$W/links.pkl"
P --links "$W/links.pkl" --bg "$BACK" --out "$W/boxes.props"
python3 "$F/assemble.py" "$W/boxes.props" --base "$PRED" --track --lag 0 --sure $(cat "$F/RANK") --out "$OUT"

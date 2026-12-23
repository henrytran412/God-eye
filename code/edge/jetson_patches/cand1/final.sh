#!/bin/bash
# Final candidate 1 (run f02bz_v3_track) for any consecutive frame range. Runs inside the container.
# Set: CFG (dataset config), PRED (stored detector outputs), OUT (predictions to write).
# START and YOLO are accepted but not needed: frames come from CFG, and the 2D boxes are made here,
# because a cache without frame tokens cannot be verified. YOLO_CACHE may name one that has them.
# OFFLINE: tracks and headings use later frames; the road map is pooled over development recording s03.
# Frames 0-539 are refused unless FINAL_HELDOUT=approved. Every recording in CFG needs a checked
# calibration in inputs/calib_A.json; s01 has none yet, so a range with s01 stops with an error.
set -eu
F=$(cd "$(dirname "$0")" && pwd); W=$OUT.work; mkdir -p "$W"
export PYTHONPATH=$F:${PYTHONPATH:-} PYTHONDONTWRITEBYTECODE=1
Y=${YOLO_CACHE:-$W/yolo.json}; WEIGHTS=${WEIGHTS:-/home/sjsujetson/godeye/weights/yolo11m.pt}
[ -e "$Y" ] || python3 "$F/yolo_cache.py" "$CFG" --weights "$WEIGHTS" --imgsz 640 --out "$Y"
P(){ python3 "$F/propose.py" "$CFG" --yolo "$Y" --size "$F/inputs/size_virtuallidar.json" --roadmap "$F/inputs/road_s03b.pkl" --calib "$F/inputs/calib_A.json" "$@"; }
P --out "$W/base.props"
python3 "$F/headings.py" "$W/base.props" --out "$W/heads.pkl"
P --fuse --heads "$W/heads.pkl" --out "$W/v3.props"
python3 "$F/assemble.py" "$W/v3.props" --base "$PRED" --track --out "$OUT"

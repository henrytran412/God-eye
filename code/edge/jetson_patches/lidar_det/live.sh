#!/bin/bash
# The live version with both LiDARs and the LiDAR detector's cars. Runs inside the container.
#   CFG=... PRED=... YOLO=... DETS=... MAPS=... NORTH=... NORTH4=... SOURCE=... FINAL=... OUT=... bash live.sh
# A frame's boxes use that frame and earlier ones of its recording. Prepared beforehand: the camera calibration, the alignment of the two
# LiDARs, and road and background maps from an earlier recording with both LiDARs (MAPS/road.pkl, MAPS/bg.pkl).
# CFG dataset config; PRED the unchanged detector's outputs (only its non-car boxes are used); YOLO 2D boxes; DETS detect.py's boxes, made
# with the same road map; NORTH, NORTH4 north points without and with intensity; FINAL the folder final/.
# HEADS=1 adds the detector's headings to our own boxes: that failed its check and is not in version 10. RUN runs the Python files (check_live.py cuts the input with it).
set -eu
X=$(cd "$(dirname "$0")" && pwd); W=$OUT.work; I=$FINAL/inputs; RUN=${RUN:-python3 -W ignore}; mkdir -p "$W"
export PYTHONPATH=$FINAL:$X:${PYTHONPATH:-} PYTHONDONTWRITEBYTECODE=1 LIDARS=both NORTH
P(){ $RUN "$FINAL/propose.py" "$CFG" --yolo "$YOLO" --size "$I/size_virtuallidar.json" --calib "$I/calib_A.json" --roadmap "$MAPS/road.pkl" --fuse "$@"; }
P --out "$W/base.props"
$RUN "$FINAL/links.py" "$W/base.props" --causal --clip "$I/clip_virtuallidar.json" --out "$W/links.pkl"
H=()
if [ "${HEADS:-0}" = 1 ]; then
  $RUN "$X/live_heads.py" "$W/base.props" --dets "$DETS" --source "$SOURCE" --final "$FINAL" --out "$W/heads.pkl"; H=(--heads "$W/heads.pkl")
fi
P --links "$W/links.pkl" --bg "$MAPS/bg.pkl" "${H[@]}" --out "$W/boxes.props"
$RUN "$FINAL/assemble.py" "$W/boxes.props" --base "$PRED" --track --lag 0 --sure --georank --out "$W/ours.pkl"
$RUN "$X/refit.py" "$DETS" --live --road "$MAPS/road.pkl" --base "$W/ours.pkl" --bg "$MAPS/bg.pkl" --source "$SOURCE" --final "$FINAL" --north "$NORTH4" --out "$OUT"

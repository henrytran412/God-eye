#!/bin/bash
# Version 12: live_closer.py with the environment of live.sh (CFG PRED YOLO DETS MAPS NORTH SOURCE FINAL OUT). Runs inside the container.
# PLACES: directions learned in earlier recordings (OUT.places of an earlier run). Without it every run starts with its first recording.
set -eu
X=$(cd "$(dirname "$0")" && pwd); export PYTHONPATH=$FINAL:$X:${PYTHONPATH:-} PYTHONDONTWRITEBYTECODE=1 LIDARS=both NORTH ROAD=$MAPS/road.pkl BACK=$MAPS/bg.pkl
${RUN:-python3 -W ignore} "$X/live_closer.py" "$CFG" --yolo "$YOLO" --dets "$DETS" --pred "$PRED" --source "$SOURCE" ${PLACES:+--places "$PLACES"} --out "$OUT"

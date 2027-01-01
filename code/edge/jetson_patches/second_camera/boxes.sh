#!/bin/bash
# The final offline version's own steps (final/final.sh) on the second camera. Runs inside the container.
#   F=<final folder> CALIB=calib_south2.json YOLO=yolo_south2.json BG=<background of the same LiDARs> CFG=... PRED=... OUT=south2.pkl LIDARS=both NORTH=... bash boxes.sh
# The background is made from points only, so the one of the first camera's run is reused.
set -eu
X=$(cd "$(dirname "$0")" && pwd); W=$OUT.work; mkdir -p "$W"; I=$F/inputs
export PYTHONPATH=$F:${PYTHONPATH:-} PYTHONDONTWRITEBYTECODE=1
P(){ python3 "$X/south2.py" propose.py "$CFG" --yolo "$YOLO" --size "$I/size_virtuallidar.json" --calib "$CALIB" --roadmap "$I/road_s03b.pkl" "$@"; }
P --out "$W/base.props"
python3 "$F/headings.py" "$W/base.props" --out "$W/heads.pkl"
python3 "$F/links.py" "$W/base.props" --clip "$I/clip_virtuallidar.json" --out "$W/links.pkl"
P --fuse --heads "$W/heads.pkl" --links "$W/links.pkl" --bg "$BG" --out "$W/boxes.props"
python3 "$F/assemble.py" "$W/boxes.props" --base "$PRED" --track $(cat "$F/RANK") --out "$OUT"

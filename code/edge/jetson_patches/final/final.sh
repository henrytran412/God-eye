#!/bin/bash
# The final versions, for any consecutive frame range. Runs inside the container.
#   CFG=... PRED=... OUT=... bash final.sh      (offline; MODE=live is ignored unless FINAL_DEV=1)
# offline is run k01_no_seeds, live is run k05_live_no_seeds.
# CFG dataset config; PRED stored detector outputs; OUT predictions to write. START and YOLO are
# accepted but not needed: frames come from CFG, and the 2D boxes are made here, because a cache
# without frame tokens cannot be verified (with FINAL_DEV=1, YOLO_CACHE may name one that has them).
# offline: tracks, headings, pooled sweeps' alignment and background use the whole recording.
# live:    past sweeps only; road and background maps come from March development sweeps (s02).
# Both use one road map from development sweeps and the calibration in inputs/calib_A.json.
# Frames 0-539 are refused unless FINAL_HELDOUT=approved. A recording without a checked
# calibration (s01) stops the run.
set -eu
# fixed in the held-out test and its rehearsal: settings from outside count only with FINAL_DEV=1
[ "${FINAL_DEV:-}" = 1 ] || unset MODE RANK WEIGHTS YOLO_CACHE
F=$(cd "$(dirname "$0")" && pwd); W=$OUT.work; mkdir -p "$W"; I=$F/inputs
export PYTHONPATH=$F:${PYTHONPATH:-} PYTHONDONTWRITEBYTECODE=1
Y=${YOLO_CACHE:-$W/yolo.json}; WEIGHTS=${WEIGHTS:-/home/sjsujetson/godeye/weights/yolo11m.pt}
[ -e "$Y" ] || python3 "$F/yolo_cache.py" "$CFG" --weights "$WEIGHTS" --imgsz 640 --out "$Y"
P(){ python3 "$F/propose.py" "$CFG" --yolo "$Y" --size "$I/size_virtuallidar.json" --calib "$I/calib_A.json" "$@"; }
RANK=${RANK:-$(cat "$F/RANK")}                  # --georank, or --rank with the source-fitted file
RANK=${RANK//@/$I}
case ${MODE:-offline} in
offline)
  P --roadmap "$I/road_s03b.pkl" --out "$W/base.props"
  python3 "$F/headings.py" "$W/base.props" --out "$W/heads.pkl"
  python3 "$F/links.py" "$W/base.props" --clip "$I/clip_virtuallidar.json" --out "$W/links.pkl"
  python3 "$F/background.py" "$CFG" --out "$W/bg.pkl"
  P --roadmap "$I/road_s03b.pkl" --fuse --heads "$W/heads.pkl" --links "$W/links.pkl" --bg "$W/bg.pkl" --out "$W/boxes.props"
  python3 "$F/assemble.py" "$W/boxes.props" --base "$PRED" --track $RANK --out "$OUT" ;;
live)
  P --roadmap "$I/road_s02.pkl" --fuse --out "$W/base.props"
  python3 "$F/links.py" "$W/base.props" --causal --clip "$I/clip_virtuallidar.json" --out "$W/links.pkl"
  P --roadmap "$I/road_s02.pkl" --fuse --links "$W/links.pkl" --bg "$I/bg_s02_any.pkl" --out "$W/boxes.props"
  python3 "$F/assemble.py" "$W/boxes.props" --base "$PRED" --track --lag 0 --sure $RANK --out "$OUT" ;;
*) echo "MODE must be offline or live"; exit 1 ;;
esac

#!/bin/bash
# T4b with one part left out, for the paper's second table. Boxes only, no score. Runs inside the container.
#   PART=nothing|north|track|calib|road O=<runs> F=<final folder> T4=<folder of detect.py> N=<north points> N4=<the same with intensity> \
#   CFG=<dataset config> PRED=<stored detector outputs> YOLO=<2D boxes> ROOT=<dataset> OUT=<file> [LIMIT=frames] bash leave_out.sh
# The steps are those of final.sh (offline), detect.py and refit.py. A test at the end of "nothing" compares with T4b.
set -eu
X=$(cd "$(dirname "$0")" && pwd); I=$F/inputs; W=$OUT.work; mkdir -p "$W"
export PYTHONPATH=$F:$X:$T4:${PYTHONPATH:-} PYTHONDONTWRITEBYTECODE=1 LIDARS=both NORTH=$N
CAL="--calib $I/calib_A.json"; MAP="--roadmap $I/road_s03b.pkl"; TRACK=--track; DETS=$O/t4/both.pkl; RANK=$(cat "$F/RANK"); RANK=${RANK//@/$I}
case $PART in
nothing) ;;
north) LIDARS=south; DETS=$O/t4/south.pkl ;;
track) TRACK= ;;
calib) CAL= ;;
road)  MAP=; DETS=$W/dets.pkl
  (cd "$T4" && python3 -W ignore detect.py pointpillars.pth --root "$ROOT" --frames 540 2160 --lidars both --north "$N4" --out "$DETS") ;;
*) echo "unknown PART $PART"; exit 1 ;;
esac
P(){ python3 -W ignore "$F/propose.py" "$CFG" --yolo "$YOLO" --size "$I/size_virtuallidar.json" $CAL $MAP --limit "${LIMIT:-0}" "$@"; }
LINKED=
if [ -n "$TRACK" ]; then
  P --out "$W/base.props"
  python3 -W ignore "$F/headings.py" "$W/base.props" --out "$W/heads.pkl"
  python3 -W ignore "$F/links.py" "$W/base.props" --clip "$I/clip_virtuallidar.json" --out "$W/links.pkl"
  LINKED="--heads $W/heads.pkl --links $W/links.pkl"
fi
python3 -W ignore "$F/background.py" "$CFG" --out "$W/bg.pkl"
P --fuse $LINKED --bg "$W/bg.pkl" --out "$W/boxes.props"
python3 -W ignore "$F/assemble.py" "$W/boxes.props" --base "$PRED" $TRACK $RANK --out "$W/ours.pkl"
python3 -W ignore "$X/leave_out.py" "$PART" "$DETS" --base "$W/ours.pkl" --bg "$W/bg.pkl" --source "$O/t4/source_score.json" --final "$F" --north "$N4" --out "$OUT"
if [ "$PART" = nothing ] && [ -z "${LIMIT:-}" ]; then python3 "$F/same.py" "$OUT" "$O/t4b/t4b.pkl" --n 1620; fi

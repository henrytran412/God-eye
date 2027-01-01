#!/bin/bash
# The frozen offline chain on a folder written by convert.py: final.sh (offline, both LiDARs) and then T4b. Inside the container, in ~/bevfusion.
#   C=converted folder  F=final/  L=lidar_det/ (with pointpillars.pth and source_score.json)  E=eval_repair.py  W=work folder  bash site.sh
# The steps, options and constants are those of final.sh and of job t4b_b_refit. What differs is the set-up of the place:
#   road map and background come from the folder (a 10 s recording cannot tell a waiting car from the road, so background.py is not run),
#   the calibration is already in every frame (no --calib), and run_site.py hands over the frame index and the picture size.
set -eu
H=$(cd "$(dirname "$0")" && pwd); CFG=configs/V2X-I/det/centerhead/lssfpn/camera+pointpillar/resnet34/resolve.yaml; mkdir -p "$W/final/inputs"
WEIGHTS=${WEIGHTS:-/home/sjsujetson/godeye/weights/yolo11m.pt}; PTQ=${PTQ:-/home/sjsujetson/godeye/ptq_dair_calibrated.pth}
cp "$F"/*.py "$F/RANK" "$W/final/"; cp "$F/inputs/size_virtuallidar.json" "$F/inputs/clip_virtuallidar.json" "$W/final/inputs/"; cp "$C/road.pkl" "$W/final/inputs/road_s03b.pkl"      # refit.py and detect.py look for the road under this name
F=$W/final; I=$F/inputs; X="--index $C/frame_index.json"; RANK=$(cat "$F/RANK"); RANK=${RANK//@/$I}
export PYTHONPATH=$F:$L:${PYTHONPATH:-} PYTHONDONTWRITEBYTECODE=1 LIDARS=both NORTH=$C/north
export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1                            # run_site.py loads NumPy before the scripts can set this
step(){ echo "== $1 $(date +%T)"; }
site(){ python3 -W ignore "$H/run_site.py" "$C/site.json" "$@"; }
P(){ site "$F/propose.py" "$CFG" --yolo "$W/yolo.json" --size "$I/size_virtuallidar.json" --roadmap "$I/road_s03b.pkl" "$@"; }
read -r FROM TO UNDO < <(python3 -c "import json; s = json.load(open('$C/site.json')); print(*s['frames'], 1 / s['brightness_factor'])")
[ -e "$C/resolve_infos.pkl" ] || { step infos; python3 -W ignore "$H/infos.py" "$C" "$CFG" "$F"; }
step "unchanged weights, brightness matched, the camera's own LiDAR"; [ -e "$W/detector_own.pkl" ] || python3 "$E" "$CFG" "$PTQ" --skip-eval --out "$W/detector_own.pkl"          # as for t4b.pkl: our trucks and buses come from this run
step "the detector as it comes: own LiDAR, brightness as shipped"; [ -e "$W/as_it_comes.pkl" ] || python3 "$E" "$CFG" "$PTQ" --intensity-scale "$UNDO" --skip-eval --out "$W/as_it_comes.pkl"
step "unchanged weights, brightness matched, both LiDARs"; [ -e "$W/detector.pkl" ] || python3 "$E" "$CFG" "$PTQ" --lidars both --north "$NORTH" --skip-eval --out "$W/detector.pkl"
step "both LiDARs, brightness as shipped"; [ -e "$W/detector_raw.pkl" ] || python3 "$E" "$CFG" "$PTQ" --lidars both --north "$NORTH" --intensity-scale "$UNDO" --skip-eval --out "$W/detector_raw.pkl"
step "2D boxes"; [ -e "$W/yolo.json" ] || python3 -W ignore "$F/yolo_cache.py" "$CFG" --weights "$WEIGHTS" --imgsz 640 --out "$W/yolo.json"
if [ ! -e "$W/ours.pkl" ]; then
step "final version"
P --out "$W/base.props"
python3 "$F/headings.py" "$W/base.props" $X --out "$W/heads.pkl"
python3 "$F/links.py" "$W/base.props" $X --clip "$I/clip_virtuallidar.json" --out "$W/links.pkl"
P --fuse --heads "$W/heads.pkl" --links "$W/links.pkl" --bg "$C/bg.pkl" --out "$W/boxes.props"
python3 "$F/assemble.py" "$W/boxes.props" --base "$W/detector_own.pkl" --track $RANK $X --out "$W/both.pkl"
step "LiDAR detector"; python3 -W ignore "$L/detect.py" "$L/pointpillars.pth" --root "$C" --frames "$FROM" "$TO" --lidars both --north "$NORTH" --road "$I/road_s03b.pkl" --out "$W/lidar.pkl"
step "T4b"; site "$L/refit.py" "$W/lidar.pkl" --base "$W/both.pkl" --bg "$C/bg.pkl" --source "$L/source_score.json" --final "$F" --north "$NORTH" --out "$W/ours.pkl"
fi
[ -e "$W/lidar_alone.pkl" ] || python3 -W ignore "$L/combine.py" "$W/lidar.pkl" --base "$W/both.pkl" --final "$F" --alone --out "$W/lidar_alone.pkl"          # the second comparison of PROTOCOL.md, as t4_alone_both
if [ ! -e "$W/lidar_alone_raw.pkl" ]; then step "LiDAR detector alone, brightness as shipped"          # a baseline without a claim
python3 -W ignore "$H/as_shipped.py" "$UNDO" "$L/detect.py" "$L/pointpillars.pth" --root "$C" --frames "$FROM" "$TO" --lidars both --north "$NORTH" --road "$I/road_s03b.pkl" --out "$W/lidar_raw.pkl"
python3 -W ignore "$L/combine.py" "$W/lidar_raw.pkl" --base "$W/both.pkl" --final "$F" --alone --out "$W/lidar_alone_raw.pkl"; fi
# The dropped second question of PROTOCOL.md, off by default: UNCUT=folder of a detect.py that knows --uncut (pull request #17), with its pointpillars.py
if [ -n "${UNCUT:-}" ]; then step "T4b, LiDAR detector on uncut points"
python3 -W ignore "$UNCUT/detect.py" "$L/pointpillars.pth" --root "$C" --frames "$FROM" "$TO" --lidars both --north "$NORTH" --road "$I/road_s03b.pkl" --uncut --out "$W/lidar_uncut.pkl"
site "$L/refit.py" "$W/lidar_uncut.pkl" --base "$W/both.pkl" --bg "$C/bg.pkl" --source "$L/source_score.json" --final "$F" --north "$NORTH" --out "$W/ours_uncut.pkl"; fi
step done; (cd "$W" && sha256sum as_it_comes.pkl detector_own.pkl detector.pkl detector_raw.pkl lidar_alone.pkl lidar_alone_raw.pkl both.pkl ours*.pkl)

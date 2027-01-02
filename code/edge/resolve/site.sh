#!/bin/bash
# The systems we compare with, on a folder written by convert.py. Ours comes from ours.sh. Inside the container, in ~/bevfusion.
#   C=converted folder  F=final/  L=lidar_det/ (with pointpillars.pth and source_score.json)  E=eval_repair.py  W=work folder  bash site.sh
# Needs PTQ, YOLO, PILLARS and IMAGE (docker image inspect) for the list of the code around ours, which goes onto the cards.
# All of them look at single frames, so it does not matter which recordings are in the folder.
set -eu
H=$(cd "$(dirname "$0")" && pwd); CFG=configs/V2X-I/det/centerhead/lssfpn/camera+pointpillar/resnet34/resolve_run.yaml; PTQ=${PTQ:-/home/sjsujetson/godeye/ptq_dair_calibrated.pth}; . "$H/same_inputs.sh"; unchanged "$C"
same_inputs "$W" "$C"/{site.json,frame_index.json,road.pkl} "$H"/{resolve.yaml,infos.py,as_shipped.py,site.sh,same_inputs.sh} "$E" "$F"/*.py "$L"/*.py "$PTQ" "$L/pointpillars.pth"
[ "$(grep -c /resolve-work/converted "$H/resolve.yaml")" = 2 ] || { echo "resolve.yaml has changed"; exit 1; }
sed "s#/home/sjsujetson/data/resolve-work/converted#$C#; s#ann_file: .*#ann_file: $W/resolve_infos.pkl#" "$H/resolve.yaml" > "$CFG"; [ "$(grep -c "ann_file: $W/" "$CFG")" = 1 ]          # the folder of this run, never the one of another camera
export PYTHONPATH=$F:$L:${PYTHONPATH:-} PYTHONDONTWRITEBYTECODE=1 LIDARS=both NORTH=$C/north OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1 CUBLAS_WORKSPACE_CONFIG=:4096:8
read -r FROM TO UNDO < <(python3 -c "import json; s = json.load(open('$C/site.json')); print(*s['frames'], 1 / s['brightness_factor'])")
make(){ local f=$W/$1.pkl t=$W/part.$1.pkl n=$2; shift 2; [ -e "$f" ] || { echo "== $n $(date +%T)"; python3 -W ignore "$@" --out "$t"; mv "$t" "$f"; }; }          # mmcv.dump wants the ending .pkl
# the code around ours as it is now, looked at again at every start: one frame is enough for that
: "${IMAGE:?}"; python3 -c "import json; s = json.load(open('$C/site.json')); s.update(root='$C', frames=[$FROM, $FROM + 1]); json.dump(s, open('$W/one.json', 'w'))"
rm -rf "${W:?}/around"; python3 -W ignore "$F/site_setup.py" "$W/one.json" "$W/around"; grep '  around/' "$W/around/MANIFEST.txt" > "$W/around.now"; rm -r "${W:?}/around"; [ -e "$W/around.txt" ] || cp "$W/around.now" "$W/around.txt"
diff "$W/around.txt" "$W/around.now" || { echo "refused: the code around ours changed since the first start"; exit 1; }
D=(--root "$C" --frames "$FROM" "$TO" --lidars both --north "$NORTH" --road "$C/road.pkl" --fixed-order)
python3 -W ignore "$H/infos.py" "$C" "$CFG" "$F" "$W/resolve_infos.pkl"          # made anew at every start: it holds the calibration that the detector uses
make detector_own "unchanged weights, brightness matched, the camera's own LiDAR" "$E" "$CFG" "$PTQ" --skip-eval
make as_it_comes "the detector as it comes: own LiDAR, brightness as shipped" "$E" "$CFG" "$PTQ" --intensity-scale "$UNDO" --skip-eval
make detector "unchanged weights, brightness matched, both LiDARs" "$E" "$CFG" "$PTQ" --lidars both --north "$NORTH" --skip-eval
make detector_raw "both LiDARs, brightness as shipped" "$E" "$CFG" "$PTQ" --lidars both --north "$NORTH" --intensity-scale "$UNDO" --skip-eval
make lidar "LiDAR detector" "$L/detect.py" "$L/pointpillars.pth" "${D[@]}"
make lidar_alone "LiDAR detector alone, the second comparison of PROTOCOL.md" "$L/combine.py" "$W/lidar.pkl" --base "$W/detector_own.pkl" --final "$F" --alone
make lidar_raw "LiDAR detector, brightness as shipped: a baseline without a claim" "$H/as_shipped.py" "$UNDO" "$L/detect.py" "$L/pointpillars.pth" "${D[@]}"
make lidar_alone_raw "the same, alone" "$L/combine.py" "$W/lidar_raw.pkl" --base "$W/detector_own.pkl" --final "$F" --alone
N=(); for n in as_it_comes detector_own detector detector_raw lidar_alone lidar_alone_raw; do N+=("$n=$W/$n.pkl"); done; python3 "$H/card.py" "$C" "$W" "${N[@]}"
echo "== done $(date +%T)"; (cd "$W" && sha256sum as_it_comes.pkl detector_own.pkl detector.pkl detector_raw.pkl lidar_alone.pkl lidar_alone_raw.pkl)

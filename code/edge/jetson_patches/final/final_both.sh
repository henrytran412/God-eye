#!/bin/bash
# The offline candidate (T4b) as one program: pictures and raw points of two LiDARs in, boxes out. Runs inside the container.
#   SITE=site.json OUT=boxes.pkl bash final_both.sh
# SITE names the converted folder and the set-up of the place, see site_setup.py (TUMTraf: tumtraf.json here; RESOLVE: resolve/convert.py
# writes one). No label is opened and no stored result of ours is read: the unchanged detector, the 2D boxes and the background are made here.
# Everything else that goes in (code, three weight files, size and clip of DAIR's cars, DAIR's score table, road map, calibration) is listed
# with its SHA-256 in OUT.work/MANIFEST.txt. MANIFEST=file stops the run if anything but the data differs from that list.
# The steps and options are those of final.sh (offline, LIDARS=both) followed by lidar_det/detect.py and refit.py.
# Frames 0-539 of TUMTraf are refused unless FINAL_HELDOUT=approved.
#   UNTIL=det_own.pkl stops after that step; RESUME=1 goes on in the same work folder, if code and inputs are still the same.
set -euo pipefail
unset MODE RANK WEIGHTS YOLO_CACHE FINAL_DEV
G=/home/sjsujetson/godeye; export PTQ=${PTQ:-$G/ptq_dair_calibrated.pth} YOLO=${YOLO:-$G/weights/yolo11m.pt} PILLARS=${PILLARS:-$G/exp/t4/pointpillars.pth}
HERE=$(cd "$(dirname "$0")" && pwd); OUT=$(realpath -m "$OUT"); W=$OUT.work; export PYTHONDONTWRITEBYTECODE=1
[ ! -e "$OUT" ] || { echo "refused: $OUT exists"; exit 1; }
[ ! -e "$W" ] || [ "${RESUME:-}" = 1 ] || { echo "refused: $W exists"; exit 1; }
mkdir -p "$W"; echo "step seconds lowest_free_memory_MB" >> "$W/COST.txt"
free(){ awk '/MemAvailable/{print int($2/1024)}' /proc/meminfo; }
echo "before 0 $(free)" >> "$W/COST.txt"; (while sleep 1; do free >> "$W/mem"; done) & trap "kill $! 2>/dev/null || true" EXIT
cost(){ echo "$1 $(( $(date +%s) - T0 )) $(sort -n "$W/mem" | head -1)" | tee -a "$W/COST.txt"; }
T0=$(date +%s); free > "$W/mem"; python3 -W ignore "$HERE/site_setup.py" "$SITE" "$W"; cost set-up
if [ -n "${MANIFEST:-}" ]; then diff <(grep -v "  data/" "$MANIFEST") <(grep -v "  data/" "$W/MANIFEST.txt") || { echo "refused: not the code and inputs of $MANIFEST"; exit 1; }; fi
F=$W/code; I=$F/inputs; C=$W/configs/V2X-I/det/centerhead/lssfpn/camera+pointpillar/resnet34/site.yaml; cd "$W"
get(){ python3 -c "import json; v = json.load(open('site.json'))['$1']; print(*v if isinstance(v, list) else [v or ''])"; }
X="--index $(get index)"; RANK=$(cat "$F/RANK"); RANK=${RANK//@/$I}; BG=$I/background.pkl; [ "$(get background)" != own ] || BG=$W/bg.pkl
export PYTHONPATH=$F:${PYTHONPATH:-} LIDARS=both NORTH=$(get north)
# make FILE command: OUTPUT in the command becomes a temporary name, so that a file with its own name is a finished one
make(){ local f=$1; shift; if [ -e "$f" ]; then echo "== $f is there"; else
    echo "== $f"; T0=$(date +%s); free > mem; python3 -W ignore "${@//OUTPUT/$W/part.$f}"; mv "part.$f" "$f"; cost "$f"; fi
  [ "${UNTIL:-}" != "$f" ] || exit 0; }
site(){ local f=$1 s=$2; shift 2; make "$f" "$F/run_site.py" site.json "$F/$s" "$@"; }
P=(propose.py "$C" --yolo yolo.json --size "$I/size_virtuallidar.json" --roadmap "$I/road_s03b.pkl"); [ -z "$(get calib)" ] || P+=(--calib "$I/calib.json")
PL=(); [ -z "$(get places)" ] || PL=(--places "$I/places.pkl")
make det_own.pkl "$F/eval_repair.py" "$C" "$F/weights/$(basename "$PTQ")" --skip-eval --out OUTPUT        # our trucks, buses and people: the camera's own LiDAR only
site yolo.json yolo_cache.py "$C" --weights "$F/weights/$(basename "$YOLO")" --imgsz 640 --out OUTPUT
export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1        # the scripts ask for this themselves, but run_site.py loads NumPy first
site base.props "${P[@]}" --out OUTPUT
make heads.pkl "$F/headings.py" base.props $X "${PL[@]}" --out OUTPUT
make links.pkl "$F/links.py" base.props $X --clip "$I/clip_virtuallidar.json" --out OUTPUT
[ "$BG" != "$W/bg.pkl" ] || site bg.pkl background.py "$C" --out OUTPUT
site boxes.props "${P[@]}" --fuse --heads heads.pkl --links links.pkl --bg "$BG" --out OUTPUT
make both.pkl "$F/assemble.py" boxes.props --base det_own.pkl --track $RANK $X "${PL[@]}" --out OUTPUT
export CUBLAS_WORKSPACE_CONFIG=:4096:8                       # without --fixed-order the last digits differ from run to run
make lidar.pkl "$F/detect.py" --fixed-order "$F/weights/$(basename "$PILLARS")" --root "$(get root)" --frames $(get frames) --lidars both --north "$NORTH" --road "$I/road_s03b.pkl" --out OUTPUT
site ours.pkl refit.py lidar.pkl --base both.pkl --bg "$BG" --source "$I/source_score.json" --final "$F" --north "$NORTH" "${PL[@]}" --out OUTPUT
cp ours.pkl "$OUT.part"; mv "$OUT.part" "$OUT"; sha256sum "$OUT" both.pkl det_own.pkl lidar.pkl

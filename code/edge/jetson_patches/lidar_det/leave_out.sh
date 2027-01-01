#!/bin/bash
# Version 11 with one part left out, for the paper's second table. Boxes only, no score. Runs inside the container.
#   PART=nothing|north|track|calib|road|map|directions X=<jetson_patches of version 11> RUN=<its folder of runs> OLD=<file> OUT=<folder> [SEED=...] bash leave_out.sh [pairs]
#   PART=pillars RUN=... OUT=... bash leave_out.sh      without the LiDAR detector's cars: version 11 stores that step, nothing runs
# RUN has version 11 itself (v11_alone), the driving directions (places_s03s04.pkl) and the LiDAR detector's boxes with the repaired map
# (lidar_c.pkl). OLD: the same with the old map, for PART=map. SEED and the pairs as in alone.sh, default: the three development recordings.
# Result: OUT/all.pkl
set -euo pipefail
H=$(cd "$(dirname "$0")" && pwd); mkdir -p "$OUT"; OUT=$(realpath "$OUT"); [ $# -gt 0 ] || set -- 540 564 564 1597 1597 2160
if [ "$PART" = pillars ]; then
  python3 -W ignore -c "import sys, mmcv; r = [x for p in sys.argv[2:] for x in mmcv.load(p)]; mmcv.dump(r, sys.argv[1]); print('joined', len(r), 'frames')" "$OUT/all.pkl" "$RUN"/v11_alone/{540_564,564_1597,1597_2160}.pkl.work/both.pkl
  exit
fi
C=$OUT/code; [ ! -e "$C" ] || { echo "refused: $C exists"; exit 1; }; mkdir "$C"; cp -r "$X/final" "$X/lidar_det" "$X/eval_repair.py" "$C/"
python3 "$H/leave_out.py" "$PART" "$C"
export ROAD=$C/final/inputs/road_s03c.pkl PLACES=$RUN/places_s03s04.pkl LIDAR=$RUN/lidar_c.pkl SEED=${SEED:-}
case $PART in
map) unset ROAD; LIDAR=$OLD ;;
directions) unset PLACES ;;
north|road) unset LIDAR ;;                                   # the LiDAR detector runs again
esac
OUT=$OUT bash "$C/final/alone.sh" "$@"
if [ "$PART" = nothing ]; then
  while [ $# -gt 0 ]; do                                     # must be version 11, if the stored run has the same pair
    if [ -e "$RUN/v11_alone/$1_$2.pkl" ]; then python3 "$C/final/same.py" "$OUT/$1_$2.pkl" "$RUN/v11_alone/$1_$2.pkl" --n $(($2 - $1)); else echo "no stored run of $1-$2"; fi
    shift 2
  done
fi

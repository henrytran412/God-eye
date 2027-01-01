#!/bin/bash
# The candidate, version 11: each recording made alone by final/alone.sh, as it was judged. And two rows that come from its run.
#   BOXES=t4b.pkl SITE=site.json OUT=v11.pkl bash v11.sh 0 282 282 540        (first frame, one past the last) of each recording. Runs inside the container
# BOXES.work is the work folder of final_both.sh on all these frames: the unchanged detector's boxes and the 2D boxes come from there, because
# both look at single frames. The repaired road map and the driving directions lie in v11_maps/. Both are made from s03 and s04, never from s01 or s02.
# Beside OUT: v11_both.pkl, before the LiDAR detector's cars come in, and pillars.pkl, that detector alone with the same road map.
set -euo pipefail
HERE=$(cd "$(dirname "$0")" && pwd); J=$(dirname "$HERE"); W=$OUT.work; [ ! -e "$W" ] || { echo "refused: $W exists"; exit 1; }; N=()
OUT=$W ROAD=$HERE/v11_maps/road.pkl PLACES=$HERE/v11_maps/places.pkl SEED=$BOXES.work bash "$J/final/alone.sh" "$@"
while [ $# -gt 0 ]; do B=$W/$1_$2.pkl.work; N+=("$B"); shift 2; (cd "$B/code" && python3 -W ignore "$J/lidar_det/combine.py" "$B/lidar.pkl" --alone --base "$B/both.pkl" --final "$B/code" --out "$B/pillars.pkl"); done
python3 -W ignore - "$(dirname "$OUT")" "${N[@]}" <<'P'
import sys
import mmcv
out, *n = sys.argv[1:]
for name, new in (("both", "v11_both"), ("pillars", "pillars")): mmcv.dump([r for b in n for r in mmcv.load(f"{b}/{name}.pkl")], f"{out}/{new}.pkl")
P
mv "$W/all.pkl" "$OUT"

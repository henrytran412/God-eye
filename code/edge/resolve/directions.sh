#!/bin/bash
# A step of the set-up: the map of driving directions for one camera, learned from recordings outside the test only (choose.py, "directions").
#   DATA=<RESOLVE folder> RESOLVE_WORK=<its work folder> CAM=4 OUT=folder bash directions.sh 0        one piece of ten recordings, about 15 minutes
#   CAM=4 OUT=folder bash directions.sh map 13                                                        all 13 pieces together: OUT/cam4.pkl
# Runs inside the container, needs PTQ, YOLO and PILLARS. final_both.sh stops after boxes.props, and final/places.py takes the driving cars from it.
# The unchanged detector is not run: an empty file stands in its place, and nothing reads it before that point. Only boxes.props, the frame index
# and the map are kept. OUT/CODE.sha256 is written by the first piece; every later call is refused if the code is another one.
set -euo pipefail
H=$(cd "$(dirname "$0")" && pwd); J=$(dirname "$H")/jetson_patches; export PYTHONDONTWRITEBYTECODE=1; mkdir -p "$OUT"; OUT=$(realpath "$OUT"); P=$OUT/cam${CAM}_$1
code(){ (cd "$(dirname "$H")" && find resolve jetson_patches/final jetson_patches/lidar_det -type f \( -name '*.py' -o -name '*.sh' -o -name '*.json' -o -name RANK \) | LC_ALL=C sort | xargs sha256sum; cd "$RESOLVE_WORK" && sha256sum calibration.json clock.json catalogue.json brightness.json "pipeline_cam$CAM/road.pkl" "pipeline_cam$CAM/bg.npz"; sha256sum "$YOLO" | cut -d' ' -f1); }
code > "$OUT/now.$CAM"; [ -e "$OUT/CODE_cam$CAM.sha256" ] || cp "$OUT/now.$CAM" "$OUT/CODE_cam$CAM.sha256"; diff "$OUT/CODE_cam$CAM.sha256" "$OUT/now.$CAM" || { echo "refused: the code or the set-up changed since the first piece"; exit 1; }
if [ "$1" = map ]; then
  python3 - "$OUT/cam$CAM" "$2" <<'P'
import pickle, sys
p, n = sys.argv[1], int(sys.argv[2]); D = [d for i in range(n) for d in pickle.load(open(f"{p}_{i}.places", "rb"))]; assert min(d[0] for d in D) >= 100000, "frame numbers of a test run"
pickle.dump(D, open(f"{p}.pkl", "wb")); print(f"{p}.pkl: {n} pieces, {len(D)} driving cars, {sum(len(d[2]) for d in D)} places")
P
  sha256sum "$OUT/cam$CAM.pkl"; exit 0
fi
[ ! -e "$P.places" ] || { echo "$P.places is there"; exit 0; }; [ ! -e "$P" ] || rm -r "${P:?}"
W=$P/run.pkl.work; mkdir -p "$W"; cd "$H"; python3 convert.py "$DATA" "$P/data" "$CAM" "directions:$1"; : > "$W/det_own.pkl"
SITE=$P/data/site.json OUT=$P/run.pkl RESUME=1 UNTIL=boxes.props bash "$J/final/final_both.sh"
cd "$J/final"; python3 -W ignore places.py "$W/boxes.props" --index "$P/data/frame_index.json" --out "$P.part"
mv "$W/boxes.props" "$P.props"; mv "$P/data/frame_index.json" "$P.index.json"; cp "$W/COST.txt" "$P.cost"; rm -r "${P:?}"; mv "$P.part" "$P.places"

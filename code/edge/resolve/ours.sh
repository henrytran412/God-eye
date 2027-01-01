#!/bin/bash
# The frozen version on a folder written by convert.py: each recording alone, by final/alone.sh (PROTOCOL.md, section 10). Inside the container.
#   C=converted folder PLACES=cam4.pkl OUT=folder bash ours.sh        needs PTQ, YOLO, PILLARS and IMAGE (docker image inspect)
# A recording that is finished is not made again, so the job can be stopped and started. At the end OUT/ours.pkl holds all of them in order.
set -euo pipefail
unset ROAD CALIB SEED LIDAR MANIFEST UNTIL RESUME SITE LIDARS NORTH FINAL_HELDOUT          # switches of alone.sh and final_both.sh: here the folder decides, not the environment
: "${PLACES:?the map of driving directions is a part of the version}" "${IMAGE:?the container image, for the list of the code around ours}"
H=$(cd "$(dirname "$0")" && pwd); J=$(dirname "$H")/jetson_patches; mkdir -p "$OUT"; OUT=$(realpath "$OUT"); N=(); . "$H/same_inputs.sh"; unchanged "$C"
same_inputs "$OUT" "$C"/{site.json,frame_index.json,road.pkl,bg.pkl} "$J"/final/{*.py,*.sh,RANK,inputs/*} "$J"/lidar_det/*.{py,json} "$J/eval_repair.py" "$PTQ" "$YOLO" "$PILLARS" "$PLACES" "$H"/{ours,same_inputs}.sh
while read -r a b; do
  f=$OUT/${a}_$b.pkl; N+=("$f"); [ ! -e "$f" ] || continue; [ ! -e "$f.work" ] || rm -r "${f:?}.work"
  SITE=$C/site.json OUT=$OUT bash "$J/final/alone.sh" "$a" "$b"
done < <(python3 -c "
import itertools, json
for _, g in itertools.groupby(filter(None, json.load(open('$C/frame_index.json'))), lambda r: r['source'].split('/')[0]): g = list(g); print(int(g[0]['frame']), int(g[-1]['frame']) + 1)")
python3 -W ignore - "$C" "$OUT/ours.pkl" "${N[@]}" <<'P'
import json, sys
import mmcv
c, out, *n = sys.argv[1:]; R = [r for f in n for r in mmcv.load(f)]; want = [x["image_path"] for x in json.load(open(f"{c}/frame_index.json")) if x]; assert [r["metas"]["token"].split("/")[-1] for r in R] == [x.split("/")[-1] for x in want], "a frame is missing"
mmcv.dump(R, out); print(f"{out}: {len(n)} recordings, {len(R)} frames")
P
sha256sum "$OUT/ours.pkl"
python3 "$H/card.py" "$C" "$OUT" ours="$OUT/ours.pkl"

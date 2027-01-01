#!/bin/bash
# The frozen version on a folder written by convert.py: each recording alone, by final/alone.sh (PROTOCOL.md, section 10). Inside the container.
#   C=converted folder PLACES=cam4.pkl OUT=folder bash ours.sh        needs PTQ, YOLO and PILLARS
# A recording that is finished is not made again, so the job can be stopped and started. At the end OUT/ours.pkl holds all of them in order.
set -euo pipefail
F=$(cd "$(dirname "$0")/../jetson_patches/final" && pwd); mkdir -p "$OUT"; OUT=$(realpath "$OUT"); N=()
while read -r a b; do
  f=$OUT/${a}_$b.pkl; N+=("$f"); [ ! -e "$f" ] || continue; [ ! -e "$f.work" ] || rm -r "${f:?}.work"
  SITE=$C/site.json OUT=$OUT bash "$F/alone.sh" "$a" "$b"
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

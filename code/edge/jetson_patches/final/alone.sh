#!/bin/bash
# The offline candidate with each recording, or each window of one, made alone: as in the final tests, nothing is learned from any other frame.
# The switches of version 11 are ROAD and PLACES. Without both this is T4b. Runs inside the container.
#   OUT=folder [ROAD=road.pkl] [PLACES=places.pkl] [CALIB=calib.json] [SEED=work folder] [LIDAR=lidar.pkl] bash alone.sh 564 1597 1597 2160 ...
# One call of final_both.sh for each pair (first frame, one past the last): OUT/<first>_<end>.pkl and its work folder.
#   ROAD    road map; the LiDAR detector's road plane comes from it too. Default: the one in tumtraf.json
#   PLACES  driving directions from earlier recordings (places.py). Whoever is seen in the run is left out of them
#   SEED    a full run on frames 540-2159, to cut the unchanged detector's boxes and the 2D boxes out of it: both look at single frames and
#           use neither road nor directions. LIDAR: the same for the LiDAR detector, made with the same ROAD. Without them everything is made
# Pairs that follow each other are also joined: OUT/all.pkl, one list of frames for the scorers.
set -euo pipefail
F=$(cd "$(dirname "$0")" && pwd); export PYTHONDONTWRITEBYTECODE=1 OMP_NUM_THREADS=1; mkdir -p "$OUT"; OUT=$(realpath "$OUT")
PAIRS="$*"
while [ $# -gt 0 ]; do
  a=$1; b=$2; shift 2; N=$OUT/${a}_$b; W=$N.pkl.work; [ ! -e "$W" ] || { echo "refused: $W exists"; exit 1; }; mkdir "$W"
  python3 -W ignore - "$F" "$N" "$W" "$a" "$b" "${ROAD:-}" "${PLACES:-}" "${CALIB:-}" "${SEED:-}" "${LIDAR:-}" <<'P'
import json, os, pickle, sys
import mmcv
f, n, w, a, b, road, places, calib, seed, lidar = sys.argv[1:]; a, b = int(a), int(b); i, j = a - 540, b - 540; assert 540 <= a < b <= 2160, "development frames only"
s = json.load(open(f"{f}/tumtraf.json")); s = {k: os.path.normpath(os.path.join(f, v)) if isinstance(v, str) and k not in ("place", "background") else v for k, v in s.items()}; s["frames"] = [a, b]
s.update({k: os.path.abspath(v) for k, v in (("road", road), ("places", places), ("calib", calib)) if v}); json.dump(s, open(f"{n}.json", "w"), indent=1)
if seed:
    d, y = mmcv.load(f"{seed}/det_own.pkl"), json.load(open(f"{seed}/yolo.json")); assert len(d) == len(y["tokens"]) == 1620; mmcv.dump(d[i:j], f"{w}/det_own.pkl")
    json.dump({**{str(k): y[str(i + k)] for k in range(b - a)}, "tokens": y["tokens"][i:j]}, open(f"{w}/yolo.json", "w"))
if lidar:
    d = pickle.load(open(lidar, "rb")); assert len(d["boxes"]) == 1620, "not a full run"
    assert open(d["args"]["road"], "rb").read() == open(s["road"], "rb").read(), "these LiDAR detector boxes were made with another road map"; pickle.dump(dict(args=d["args"], boxes={k: v for k, v in d["boxes"].items() if a <= int(k) < b}, ms=[]), open(f"{w}/lidar.pkl", "wb"))
P
  SITE=$N.json OUT=$N.pkl RESUME=1 bash "$F/final_both.sh"; echo "== $a-$((b - 1)) done $(date +%T)"
done
[ -n "${UNTIL:-}" ] || python3 -W ignore - "$OUT" $PAIRS <<'P'
import sys
import mmcv
out, *n = sys.argv[1:]; n = list(map(int, n)); p = list(zip(n[::2], n[1::2]))
if all(x[1] == y[0] for x, y in zip(p, p[1:])): r = [x for a, b in p for x in mmcv.load(f"{out}/{a}_{b}.pkl")]; mmcv.dump(r, f"{out}/all.pkl"); print("joined", len(r), "frames")
P

#!/bin/bash
# Held-out test: frames 0-539, three systems, scored once. Rules: HELDOUT_PROTOCOL.md.
#   bash heldout_eval.sh --hashes   print the values for the protocol's blanks; runs nothing
#   bash heldout_eval.sh            run the test
set -u -o pipefail
R=/home/sjsujetson; G=$R/godeye; H=$G/heldout; OUT=$G/out/heldout; D=$G/dock.sh
BF=$R/bevfusion
CDIR=configs/V2X-I/det/centerhead/lssfpn/camera+pointpillar/resnet34
SRC_CFG=$CDIR/tumtraf_recal.yaml; CFG=$CDIR/tumtraf_heldout.yaml
PRED=$G/out/tumtraf/tumtraf_int8_outputs.pkl
PROTOCOL=$H/HELDOUT_PROTOCOL.md
export KITTI_SCORE_THR=0.45                 # the evaluator's cut, fixed for every system

INPUTS="RUN_SCRIPT:$0
BOOTSTRAP:$H/bootstrap_ci.py
V5_CODE:$H/v5/label_free_teacher.py
V5_SIZE:$H/v5/size_srcLWH.json
FINAL:$H/final
INT8_PRED:$PRED
YOLO_WEIGHTS:$G/weights/yolo11m.pt
DOCK:$D
CACHE_YOLO:$G/cache_yolo.py
CD_AP:$G/cd_ap.py
EVAL_SUBSET:$G/eval_subset.py
EVAL_CONFIG:$BF/$SRC_CFG
HELDOUT_INFOS:$R/data/tumtraf-dair/tumtraf_infos_calib.pkl"

die(){ echo "REFUSED: $*" >&2; exit 1; }
# a file's sha256, or for a folder the sha256 of its sorted file list with hashes
hash_of(){
  if [ -d "$1" ]; then
    (cd "$1" && find . -type f ! -path '*/__pycache__/*' -print0 | LC_ALL=C sort -z |
       xargs -0 sha256sum | sha256sum | cut -d' ' -f1)
  elif [ -f "$1" ]; then sha256sum "$1" | cut -d' ' -f1
  else echo MISSING; fi
}

if [ "${1:-}" = "--hashes" ]; then
  while IFS=: read -r name path; do printf '    %-14s = %s\n' "$name" "$(hash_of "$path")"; done <<< "$INPUTS"
  exit 0
fi
[ $# -eq 0 ] || die "unknown argument: $*"

# ---- refusals. Nothing is created until all of them pass.
[ ! -e "$OUT" ] || die "already run: $OUT exists"
[ -f "$PROTOCOL" ] || die "no protocol at $PROTOCOL"
[ -f "$H/HELDOUT_APPROVED" ] || die "no $H/HELDOUT_APPROVED"
! grep -q '____' "$PROTOCOL" || die "the protocol still has blanks"
while IFS=: read -r name path; do
  want=$(tr -d '\r' < "$PROTOCOL" | sed -n "s/^ *$name *= *\([0-9a-f]\{64\}\)\( .*\)\?$/\1/p")
  [ ${#want} -eq 64 ] || die "$name: need exactly one sha256 in the protocol"
  got=$(hash_of "$path")
  [ "$got" = "$want" ] || die "$name: $path is $got, protocol says $want"
done <<< "$INPUTS"
[ -f "$H/final/final.sh" ] || die "no $H/final/final.sh"
! grep -qE -- '--(oracle2d|eval)([^[:alnum:]_-]|$)' "$H/final/final.sh" ||
  die "final.sh passes --oracle2d (target labels) or --eval (scores during the fit)"
[ ! -e "$BF/$CFG" ] || die "$BF/$CFG already exists"
[ -x "$D" ] || die "no $D"
# the 540 info entries must be the first 540 frames the detector pickle was made from
$D "cd $R/data/tumtraf-dair && python3 -c 'import pickle; f=lambda n:[i[\"lidar_infos\"][\"LIDAR_TOP\"][\"filename\"] for i in pickle.load(open(n,\"rb\"))]; c=f(\"tumtraf_infos_calib.pkl\"); assert len(c)==540 and c==f(\"tumtraf_infos_val.pkl\")[:540]'" \
  || die "tumtraf_infos_calib.pkl is not frames 0-539"

# ---- from here on the test counts as started. mkdir without -p is the once-only lock.
mkdir "$OUT" || die "cannot create $OUT"
log(){ echo "$(date -u +%FT%TZ)|$*" | tee -a "$OUT/RUN.status"; }
step(){ local name=$1; shift; log "$name|START"; "$@" > "$OUT/$name.log" 2>&1
        local rc=$?; log "$name|rc=$rc"; return $rc; }
stop(){ log "STOPPED before any score|$*"; exit 1; }
cp "$PROTOCOL" "$OUT/protocol_as_run.md"
log "protocol|$(hash_of "$PROTOCOL")"
log "image|$(docker image inspect --format '{{.Id}}' cmpelkk/jetson-llm:latest 2>/dev/null)"

# same config as development, pointed at the 540 frames, writing inside OUT
sed -e 's#tumtraf_infos_evalsplit\.pkl#tumtraf_infos_calib.pkl#g' \
    -e "s#^result_root: .*#result_root: $OUT/results#" "$BF/$SRC_CFG" > "$BF/$CFG"
grep -q "^result_root: $OUT/results" "$BF/$CFG" && ! grep -q evalsplit.pkl "$BF/$CFG" \
  || stop "held-out config was not rewritten"

# ---- boxes first, for both teachers. No label is read here.
Y=$OUT/yolo_heldout540.json
step yolo $D "cd $G/weights && python3 $G/cache_yolo.py $BF/$CFG --weights yolo11m.pt --out $Y" \
  || stop yolo
step v5.fit $D "python3 $H/v5/label_free_teacher.py $CFG $PRED --start 0 --yolo $Y --mode teacher --yaw-offset-deg 0 --fit2d --size $H/v5/size_srcLWH.json --mono --out $OUT/v5.pkl" \
  || stop v5.fit
step final.fit $D "env CFG=$CFG PRED=$PRED START=0 YOLO=$Y OUT=$OUT/final.pkl bash $H/final/final.sh" \
  || stop final.fit
for f in "$Y" "$OUT/v5.pkl" "$OUT/final.pkl"; do
  [ -s "$f" ] || stop "missing $f"
  log "output|$(basename "$f")|$(hash_of "$f")"
done

# ---- score, once
bad=0
score(){ local name=$1 pkl=$2 range=$3
  step "$name.iou" env KITTI_CAR_LOOSE=1 "$D" "python3 $G/eval_subset.py $CFG $pkl $range" || bad=1
  step "$name.cd" "$D" "python3 $G/cd_ap.py $CFG $pkl --start 0 --label $name" || bad=1
}
score baseline "$PRED" "--start 0 --end 540"
score v5 "$OUT/v5.pkl" "--start 0"
score final "$OUT/final.pkl" "--start 0"
log "HELDOUT_DONE|failed_steps=$bad"
grep -h -A1 'frames, ' "$OUT"/*.cd.log
cat <<EOF
Intervals, on the PC, after copying v5.pkl, final.pkl and the detector pickle there:
  python bootstrap_ci.py --labels <raw TUMTraf> --start 0 --end 540 --held-out --block 2,5,10 \\
      baseline=tumtraf_int8_outputs.pkl v5=v5.pkl final=final.pkl
  and again with --min-score 0.45
EOF
exit $bad

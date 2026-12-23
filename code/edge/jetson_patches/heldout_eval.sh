#!/bin/bash
# Held-out test (frames 0-539, scored once) and its rehearsal. Rules: HELDOUT_PROTOCOL.md.
#   bash heldout_eval.sh --hashes                 print the values for the protocol's blanks; runs nothing
#   bash heldout_eval.sh [--rehearsal]            run; --rehearsal uses development frames 1327-1866
#   bash heldout_eval.sh [--rehearsal] --rescore v5.iou     repeat one scoring step that did not finish
set -u -o pipefail
R=/home/sjsujetson; G=$R/godeye; H=$G/heldout; D=$G/dock.sh; BF=$R/bevfusion
CDIR=configs/V2X-I/det/centerhead/lssfpn/camera+pointpillar/resnet34
SRC_CFG=$CDIR/tumtraf_recal.yaml
ALL_INFOS=$R/data/tumtraf-dair/tumtraf_infos_val.pkl
PRED=$G/out/tumtraf/tumtraf_int8_outputs.pkl
CAL_MODEL=$G/ptq_dair_calibrated.pth
PROTOCOL=$H/HELDOUT_PROTOCOL.md
# set inside the container command for every scoring step: a host export need not reach Docker
EVAL_ENV="env KITTI_SCORE_THR=0.45 KITTI_CAR_LOOSE=1"
# every fit starts without these, so the frozen packages' defaults apply; MODE is then set explicitly.
# FINAL_DEV=1 would let a package take outside settings, so it is cleared as well
CLEAN="env -u MODE -u MAPS -u RANK -u WEIGHTS -u YOLO_CACHE -u FINAL_HELDOUT -u FINAL_DEV"

die(){ echo "REFUSED: $*" >&2; exit 1; }
# a file's sha256, or for a folder the sha256 of its sorted file list with hashes
hash_of(){
  if [ -d "$1" ]; then
    (cd "$1" && find . -type f ! -path '*/__pycache__/*' -print0 | LC_ALL=C sort -z |
       xargs -0 sha256sum | sha256sum | cut -d' ' -f1)
  elif [ -f "$1" ]; then sha256sum "$1" | cut -d' ' -f1
  else echo MISSING; fi
}

MODE=heldout; START=0; APPROVAL=$H/HELDOUT_APPROVED; FLAG=""
if [ "${1:-}" = "--rehearsal" ]; then
  MODE=rehearsal; START=1327; APPROVAL=$H/REHEARSAL_APPROVED; FLAG=" --rehearsal"; shift
fi
END=$((START + 540)); BASE=$G/out/$MODE; MARK=$BASE/SCORING_STARTED
# final.sh and cal/run.sh refuse frames below 540 without this; only the real run sets it
HELD=""; [ $MODE != heldout ] || HELD="FINAL_HELDOUT=approved"

INPUTS="RUN_SCRIPT:$0
BOOTSTRAP:$H/bootstrap_ci.py
BOOTSTRAP_IOU:$H/bootstrap_iou.py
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
INFOS:$ALL_INFOS
FRAME_INDEX:$R/data/tumtraf-dair/frame_index.json"

# the fourth, descriptive row (detector with corrected calibration) runs exactly when the protocol has a CAL line
CAL=""; STEPS="baseline.iou baseline.cd v5.iou v5.cd final.iou final.cd"
if grep -qs '^ *CAL *=' "$PROTOCOL"; then
  CAL=baseline_cal; STEPS="baseline.iou baseline.cd $CAL.iou $CAL.cd v5.iou v5.cd final.iou final.cd"
  INPUTS="$INPUTS
CAL:$H/cal
CAL_MODEL:$CAL_MODEL"
fi
# a further descriptive row, candidate 1, runs exactly when the protocol has a CAND1 line
C1=""
if grep -qs '^ *CAND1 *=' "$PROTOCOL"; then
  C1=cand1; STEPS="$STEPS $C1.iou $C1.cd"
  INPUTS="$INPUTS
CAND1:$H/cand1"
fi
# the live version (no later frame is used for a frame's boxes) runs exactly when the protocol has a LIVE line
LV=""
if grep -qs '^ *LIVE *=' "$PROTOCOL"; then
  LV=live; STEPS="$STEPS $LV.iou $LV.cd"
  INPUTS="$INPUTS
LIVE:$H/live"
fi

RESCORE=""
case "${1:-} $#" in
  " 0") ;;
  "--hashes 1")
    while IFS=: read -r name path; do printf '    %-14s = %s\n' "$name" "$(hash_of "$path")"; done <<< "$INPUTS"
    exit 0 ;;
  "--rescore 2")
    RESCORE=$2; [[ " $STEPS " == *" $RESCORE "* ]] || die "no such step: $RESCORE (one of $STEPS)" ;;
  *) die "unknown arguments: $*" ;;
esac

# ---- refusals. Nothing is created until all of them pass.
if [ -z "$RESCORE" ]; then [ ! -e "$MARK" ] || die "scoring already started ($MARK): only --rescore is allowed"
else [ -f "$MARK" ] || die "--rescore needs a run that reached scoring"; fi
[ -f "$PROTOCOL" ] || die "no protocol at $PROTOCOL"
[ -f "$APPROVAL" ] || die "no $APPROVAL"
! grep -q '____' "$PROTOCOL" || die "the protocol still has blanks"
[ "$(tr -d '\r' < "$APPROVAL" | awk 'NR==1{print $1}')" = "$(hash_of "$PROTOCOL")" ] ||
  die "$APPROVAL must hold the sha256 of the filled protocol"
value(){ tr -d '\r' < "$PROTOCOL" | sed -n "s/^ *$1 *= *\([0-9a-f]\{$2\}\)\( .*\)\{0,1\}$/\1/p"; }
[ -z "$LV" ] || tr -d '\r' < "$PROTOCOL" | grep -qE '^ *LIVE_ROLE *= *(descriptive|claim)( |$)' ||
  die "LIVE_ROLE must be descriptive or claim"
tr -d '\r' < "$PROTOCOL" | grep -qE '^ *STRICT_3D *= *(reported|success-rule)( |$)' ||
  die "STRICT_3D must be reported or success-rule"
[[ $(value FINAL_COMMIT 40) =~ ^[0-9a-f]{40}$ ]] || die "FINAL_COMMIT: need one 40-character hash in the protocol"
while IFS=: read -r name path; do
  want=$(value "$name" 64)
  [ ${#want} -eq 64 ] || die "$name: need exactly one sha256 in the protocol"
  got=$(hash_of "$path")
  [ "$got" = "$want" ] || die "$name: $path is $got, protocol says $want"
done <<< "$INPUTS"
[ -f "$H/final/final.sh" ] || die "no $H/final/final.sh"
[ -z "$CAL" ] || [ -f "$H/cal/run.sh" ] || die "no $H/cal/run.sh"
[ -z "$C1" ] || [ -f "$H/cand1/final.sh" ] || die "no $H/cand1/final.sh"
[ -z "$LV" ] || [ -f "$H/live/final.sh" ] || die "no $H/live/final.sh"
# one camera calibration for every corrected system: each copy identical to final/'s, which cal/ is passed
CALIB=$H/final/inputs/calib_A.json
for d in final ${C1:+cand1} ${LV:+live}; do [ -f "$H/$d/inputs/calib_A.json" ] || die "no $H/$d/inputs/calib_A.json"; done
while IFS= read -r f; do cmp -s "$CALIB" "$f" || die "$f differs from $CALIB"; done < <(find "$H" -name calib_A.json)
for f in "$H"/*.py; do   # final/ looks for its modules here first
  case ${f##*/} in bootstrap_ci.py|bootstrap_iou.py) ;; *) die "$f: only the two bootstrap files may sit beside this script" ;; esac
done
! grep -qE -- '--(oracle2d|eval)([^[:alnum:]_-]|$)' "$H/final/final.sh" ${C1:+"$H/cand1/final.sh"} ${LV:+"$H/live/final.sh"} ||
  die "final.sh passes --oracle2d (target labels) or --eval (scores during the fit)"
[ -x "$D" ] || die "no $D"

log(){ echo "$(date -u +%FT%TZ)|$*" | tee -a "$A/RUN.status"; }
stop(){ log "STOPPED before scoring|$*"; echo "nothing was scored; running again makes a new attempt"; exit 1; }
# step NAME LOGFILE PATTERN command...: OK only if it exits 0 and, given a PATTERN, its log holds it
step(){ local name=$1 out=$2 pat=$3 rc; shift 3; log "$name|START|${out##*/}"
  "$@" > "$out" 2>&1; rc=$?
  if [ $rc -eq 0 ] && { [ -z "$pat" ] || grep -q -- "$pat" "$out"; }; then log "$name|OK"; return 0; fi
  log "$name|FAILED|rc=$rc"; return 1; }
config(){ echo "$CDIR/tumtraf_${MODE}_${A##*/}_$1.yaml"; }      # one per attempt and job, never reused
score(){   # NAME.KIND LOGFILE
  local name=${1%.*} pkl=$A/${1%.*}.pkl slice="--start 0" start=0
  [ "$name" != baseline ] || { pkl=$PRED; slice="--start $START --end $END"; start=$START; }
  if [ "${1#*.}" = iou ]; then
    step "$1" "$2" 'Car AP@0.50, 0.25, 0.25' "$D" "$EVAL_ENV python3 $G/eval_subset.py $(config "$name") $pkl $slice"
  else
    step "$1" "$2" 'mean CD-AP' "$D" "$EVAL_ENV python3 $G/cd_ap.py $(config "$name") $pkl --start $start --label $name"
  fi; }
finish(){
  local s bad=""
  for s in $STEPS; do grep -q "|$s|OK$" "$A/RUN.status" || bad="$bad $s"; done
  if [ -n "$bad" ]; then
    log "INCOMPLETE|not finished:$bad"
    for s in $bad; do echo "repeat with: bash heldout_eval.sh$FLAG --rescore $s"; done
    exit 1
  fi
  log "${MODE^^}_DONE"
  grep -h -A1 'frames, ' "$A"/*.cd*.log
  local held="" cal=""; [ $MODE != heldout ] || held=" --held-out"
  [ -z "$CAL" ] || cal=" $CAL=$CAL.pkl"
  [ -z "$C1" ] || cal="$cal $C1=$C1.pkl"
  [ -z "$LV" ] || cal="$cal $LV=$LV.pkl"
  cat <<EOF
Intervals, on the PC. Copy there: the pickles of $A, the detector pickle, and a folder DATA holding
label_2 (tumtraf-dair-kitti/training/label_2) and calib (tumtraf-dair/calib) of frames $START-$((END-1)).
  python bootstrap_ci.py --labels <raw TUMTraf> --start $START --end $END$held --block 2,5,10 --circular --iou DATA \\
      baseline=tumtraf_int8_outputs.pkl$cal v5=v5.pkl final=final.pkl
  and, without --circular and --iou, again with --min-score 0.45
EOF
  exit 0; }

# ---- repeat one unfinished scoring step, on the same saved predictions and configs
if [ -n "$RESCORE" ]; then
  A=$(cat "$MARK"); name=${RESCORE%.*}
  cmp -s "$PROTOCOL" "$A/protocol_as_run.md" || die "the protocol is not the one that run used"
  ! grep -q "|$RESCORE|OK$" "$A/RUN.status" || die "$RESCORE already finished; it is not repeated"
  [ "$name" = baseline ] ||
    [ "$(hash_of "$A/$name.pkl")" = "$(sed -n "s/.*|output|$name.pkl|//p" "$A/RUN.status")" ] ||
    die "$name.pkl changed since the run"
  k=1; while [ -e "$A/$RESCORE.retry$k.log" ]; do k=$((k+1)); done
  [ "${RESCORE#*.}" != iou ] || [ ! -e "$A/eval_$name" ] || mv "$A/eval_$name" "$A/eval_$name.failed$k"
  score "$RESCORE" "$A/$RESCORE.retry$k.log"
  finish
fi

# ---- a new attempt folder; earlier attempts that never reached scoring are kept
mkdir -p "$BASE" || die "cannot create $BASE"
N=1   # a number is free only if neither its folder nor its configs exist (folders may have been deleted)
until A=$BASE/attempt_$N; [ ! -e "$BF/$(config fit)" ] && mkdir "$A" 2>/dev/null; do
  N=$((N+1)); [ $N -le 50 ] || die "no free attempt folder"; done
cp "$PROTOCOL" "$A/protocol_as_run.md" || stop "cannot copy the protocol"
log "$MODE|frames $START-$((END-1))|protocol $(hash_of "$PROTOCOL")"
log "image|$(docker image inspect --format '{{.Id}}' cmpelkk/jetson-llm:latest 2>/dev/null)"

# same configs as development, pointed at this run's frames, each with its own evaluator folder.
# Scoring reads the full info slice; the config of the fits points to a copy without annotations.
INFOS=$A/infos.pkl; FIT_INFOS=$A/infos_fit.pkl
for name in fit baseline v5 final $CAL $C1 $LV; do
  cfg=$BF/$(config $name); src=$INFOS; [ $name != fit ] || src=$FIT_INFOS
  [ ! -e "$cfg" ] || stop "$cfg already exists"
  sed -e "s#\${dataset_root + \"/tumtraf_infos_[a-z]*[.]pkl\"}#$src#g" \
      -e "s#^result_root: .*#result_root: $A/eval_$name#" "$BF/$SRC_CFG" > "$cfg"
  grep -q "^result_root: $A/eval_$name" "$cfg" && grep -q "ann_file: $src" "$cfg" &&
    ! grep -v '^ *#' "$cfg" | grep -q tumtraf_infos_ || stop "config $name was not rewritten"
done
step infos "$A/infos.log" "" "$D" "python3 $H/bootstrap_ci.py --slice-infos $ALL_INFOS $INFOS $FIT_INFOS --start $START --end $END" ||
  stop "the info file does not give these frames"

# ---- boxes first, for both teachers. No label is scored here.
Y=$A/yolo.json; FIT=$(config fit)
step yolo "$A/yolo.log" "" "$D" "cd $G/weights && python3 $G/cache_yolo.py $BF/$FIT --weights yolo11m.pt --out $Y" ||
  stop yolo
step v5.fit "$A/v5.fit.log" "" "$D" "$CLEAN python3 $H/v5/label_free_teacher.py $FIT $PRED --start $START --yolo $Y --mode teacher --yaw-offset-deg 0 --fit2d --size $H/v5/size_srcLWH.json --mono --out $A/v5.pkl" ||
  stop v5.fit
step final.fit "$A/final.fit.log" "" "$D" "$CLEAN $HELD MODE=offline CFG=$FIT PRED=$PRED START=$START YOLO=$Y OUT=$A/final.pkl bash $H/final/final.sh" ||
  stop final.fit
[ -z "$CAL" ] ||
  step $CAL.fit "$A/$CAL.fit.log" "" "$D" "$CLEAN $HELD PYTHONPATH=$H/final:\$PYTHONPATH CFG=$FIT PRED=$PRED CALIB=$CALIB MODEL=$CAL_MODEL OUT=$A/$CAL.pkl bash $H/cal/run.sh" ||
  stop $CAL.fit
[ -z "$C1" ] ||
  step $C1.fit "$A/$C1.fit.log" "" "$D" "$CLEAN $HELD MODE=offline CFG=$FIT PRED=$PRED START=$START YOLO=$Y OUT=$A/$C1.pkl bash $H/cand1/final.sh" ||
  stop $C1.fit
[ -z "$LV" ] ||
  step $LV.fit "$A/$LV.fit.log" "" "$D" "$CLEAN $HELD MODE=live MAPS=s03 CFG=$FIT PRED=$PRED START=$START YOLO=$Y OUT=$A/$LV.pkl bash $H/live/final.sh" ||
  stop $LV.fit
step check "$A/check.log" "final: 540 frames" "$D" "python3 $H/bootstrap_ci.py --check-predictions $INFOS baseline=$PRED@$START ${CAL:+$CAL=$A/$CAL.pkl} v5=$A/v5.pkl final=$A/final.pkl ${C1:+$C1=$A/$C1.pkl} ${LV:+$LV=$A/$LV.pkl}" ||
  stop "predictions do not match the frames (see check.log)"
for f in yolo.json v5.pkl final.pkl ${CAL:+$CAL.pkl} ${C1:+$C1.pkl} ${LV:+$LV.pkl}; do log "output|$f|$(hash_of "$A/$f")"; done

# ---- score, once. The marker is written before the first step that uses a label.
( set -o noclobber; echo "$A" > "$MARK" ) 2>/dev/null || stop "another run reached scoring first"
log "SCORING_STARTED"
for s in $STEPS; do score "$s" "$A/$s.log"; done
finish

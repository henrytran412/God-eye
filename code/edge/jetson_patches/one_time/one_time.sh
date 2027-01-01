#!/bin/bash
# The one-time test (frames 0-539) and its rehearsal (development frames 1327-1866 stand in), from raw points to the table. On the Jetson.
#   bash one_time.sh --frozen                 the list for FROZEN.sha256: code, set-up files, weights, container. Runs nothing
#   bash one_time.sh --rehearsal              everything, in out/one_time/rehearsal/attempt_N; RUN.status there has a line before and after each step
#   bash one_time.sh                          the test. Needs PROTOCOL.md without blanks and its SHA-256 in APPROVED, both beside this file
#   bash one_time.sh [--rehearsal] --score    only the scoring again, on the same predictions, if it did not finish
# Order: refusals; north LiDAR's points; set-up check without labels (a failure stops the run, one of the second camera only drops that row);
# boxes of all rows; their check and hashes;
# then the marker SCORING_STARTED; only then are labels opened. After the marker no boxes are ever made again.
set -euo pipefail
R=/home/sjsujetson; G=$R/godeye; D=$G/dock.sh; HERE=$(cd "$(dirname "$0")" && pwd); J=$(dirname "$HERE"); E=$(dirname "$J"); F=$J/final
RAW=$R/data/tumtraf; ROOT=$R/data/tumtraf-dair; LABELS=$R/data/tumtraf-dair-kitti/training/label_2
PTQ=$G/ptq_dair_calibrated.pth; YOLO=$G/weights/yolo11m.pt; PILLARS=$G/exp/t4/pointpillars.pth
IMAGE=$(docker image inspect --format '{{.Id}}' cmpelkk/jetson-llm:latest)
die(){ echo "REFUSED: $*" >&2; exit 1; }
frozen(){ (cd "$E" && find . -type f ! -path '*/__pycache__/*' ! -name FROZEN.sha256 ! -name PROTOCOL.md ! -name APPROVED -print0 | LC_ALL=C sort -z | xargs -0 sha256sum); sha256sum "$D" "$PTQ" "$YOLO" "$PILLARS" "$ROOT/frame_index.json"; echo "${IMAGE#sha256:}  container image"; }
MODE=test; FROM=0; HELD="FINAL_HELDOUT=approved"; RECORDINGS="s01 s02"; SCORE=""
for a in "$@"; do case $a in
  --frozen) frozen; exit 0 ;;
  --rehearsal) MODE=rehearsal; FROM=${REHEARSE_FROM:-1327}; HELD=""; RECORDINGS="s03 s04" ;;
  --score) SCORE=1 ;;
  *) die "unknown argument $a" ;; esac; done
TO=$((FROM + 540)); [ $MODE = test ] || [ "$FROM" -ge 540 ] || die "a rehearsal must not touch frames 0-539"; BASE=$G/out/one_time/$MODE; MARK=$BASE/SCORING_STARTED
if [ $MODE = test ]; then
  [ -f "$HERE/PROTOCOL.md" ] && [ -f "$HERE/APPROVED" ] || die "no PROTOCOL.md or no APPROVED beside this script"
  ! grep -q '____' "$HERE/PROTOCOL.md" || die "the protocol still has blanks"
  [ "$(cut -c1-64 "$HERE/APPROVED")" = "$(sha256sum "$HERE/PROTOCOL.md" | cut -c1-64)" ] || die "APPROVED does not hold this protocol's SHA-256"
  grep -q "^ *FROZEN *= *$(sha256sum "$HERE/FROZEN.sha256" | cut -c1-64)" "$HERE/PROTOCOL.md" || die "the protocol names another FROZEN.sha256"
fi
diff "$HERE/FROZEN.sha256" <(frozen) || die "something differs from FROZEN.sha256, see above"
in_box(){ "$D" "export PYTHONDONTWRITEBYTECODE=1 OMP_NUM_THREADS=1 $HELD CHECKED_DATA=$A/data CHECKED_FRAMES='$FROM $TO' NORTH_ONLY=$A/data/north_only.json IMAGE=$IMAGE PTQ=$PTQ YOLO=$YOLO PILLARS=$PILLARS; $*"; }
log(){ echo "$(date '+%F %T')|$*" | tee -a "$A/RUN.status"; }
step(){ local n=$1 t=$(date +%s); shift; log "$n|START"; if in_box "$@" > "$A/$n.log" 2>&1; then log "$n|OK|$(( $(date +%s) - t )) s"; else tail -5 "$A/$n.log"; log "$n|FAILED, see $n.log"; exit 1; fi; }
score(){   # labels are opened here and nowhere else
  (cd "$A/data/pkl" && sha256sum -c --quiet ../../predictions.sha256) || die "the predictions are not the ones that were hashed"
  mkdir -p "$A/data/ev/label_2"; for i in $(seq -f %06g "$FROM" $((TO - 1))); do cp "$LABELS/$i.txt" "$A/data/ev/label_2/"; done
  for q in $RECORDINGS; do step "labels_$q" "cd $E/evaluate_checked && python3 make_objects.py $RAW $q $A/data/obj_$q.json"; done
  step labels_north "cd $E/evaluate_checked && python3 make_north_only.py $RAW $HERE/north_to_south.json $A/data/north_only.json"
  step table "WORKERS=5 python3 $HERE/table.py $A"
  log "DONE"; sed -n '/^Frames /,$p' "$A/table.log"; exit 0; }
if [ -n "$SCORE" ]; then
  [ -f "$MARK" ] || die "no run has reached the scoring"; A=$(cat "$MARK"); ! grep -q '|DONE$' "$A/RUN.status" || die "already scored"; log "scoring again"; score
fi
[ ! -e "$MARK" ] || die "scoring started before ($MARK); only --score is allowed"
mkdir -p "$BASE"; n=1; until mkdir "$BASE/attempt_$n" 2>/dev/null; do n=$((n + 1)); done; A=$BASE/attempt_$n; mkdir -p "$A/data/pkl"; T0=$(date +%s)
cp "$HERE/FROZEN.sha256" "$A/"; [ $MODE != test ] || cp "$HERE/PROTOCOL.md" "$A/"
log "$MODE, frames $FROM to $((TO - 1)), FROZEN $(sha256sum "$HERE/FROZEN.sha256" | cut -c1-64)"
step north "python3 $E/north_points.py $RAW $HERE/north_to_south.json $A/north '$FROM $TO'"
cat > "$A/site.json" <<S
{"place": "TUMTraf Intersection, $MODE", "root": "$ROOT", "north": "north", "road": "$F/inputs/road_s03b.pkl", "calib": "calib.json", "background": "own", "frames": [$FROM, $TO], "picture": [1920, 1200]}
S
step setup_check "python3 -W ignore $HERE/setup_check.py check $A/site.json --reference $HERE/reference_s03.npz --day $F/inputs/calib_A.json --day2 $HERE/calib_south2.json --gaps $A/north/gaps.json --out $A"
W=$A/t4b.pkl.work; C=$W/configs/V2X-I/det/centerhead/lssfpn/camera+pointpillar/resnet34/site.yaml
step t4b "SITE=$A/site.json OUT=$A/t4b.pkl bash $F/final_both.sh"
step det_both "python3 $J/eval_repair.py $C $PTQ --lidars both --north $A/north --skip-eval --out $A/det_both.pkl"
step pillars "cd $W/code && python3 -W ignore $J/lidar_det/combine.py $W/lidar.pkl --alone --base $W/both.pkl --final $W/code --out $A/pillars.pkl"
mkdir "$A/k01_code"; cp -r "$F/." "$A/k01_code/"; cp "$A/calib.json" "$A/k01_code/inputs/calib_A.json"          # the same calibration for every version of ours
step k01_no_seeds "CFG=$C PRED=$W/det_own.pkl OUT=$A/k01_no_seeds.pkl bash $A/k01_code/final.sh"
if [ -f "$A/calib2.json" ]; then step t4b_cam "BOXES=$A/t4b.pkl CALIB2=$A/calib2.json OUT=$A/t4b_cam.pkl bash $HERE/camera2.sh"; cp "$A/t4b_cam.pkl" "$A/data/pkl/"
else log "t4b_cam|LEFT OUT: the second camera's set-up check failed, its question is not asked"; fi
# rows without a claim: made in a rehearsal, and in the test if the protocol says yes
if [ $MODE = rehearsal ] || grep -qi '^ *BRIGHT_ROW *= *yes' "$HERE/PROTOCOL.md"; then step det_bright "python3 $J/eval_repair.py $C $PTQ --intensity-scale 2.5 --skip-eval --out $A/det_bright.pkl"; cp "$A/det_bright.pkl" "$A/data/pkl/"
else log "det_bright|LEFT OUT: the protocol does not ask for it"; fi
if [ $MODE = rehearsal ] || grep -qi '^ *WAIT_ROW *= *yes' "$HERE/PROTOCOL.md"; then step t4b_wait "BOXES=$A/t4b.pkl OUT=$A/t4b_wait.pkl bash $HERE/waiting.sh"; cp "$A/t4b_wait.pkl" "$A/data/pkl/"
else log "t4b_wait|LEFT OUT: the protocol does not ask for it"; fi
cp "$W/det_own.pkl" "$A/data/pkl/"; cp "$W/both.pkl" "$A/data/pkl/t1_both.pkl"; cp "$A"/{t4b,det_both,pillars,k01_no_seeds}.pkl "$A/data/pkl/"
step check "python3 $J/bootstrap_ci.py --check-predictions $W/infos.pkl $(cd "$A/data/pkl" && for f in *.pkl; do echo -n "${f%.pkl}=$A/data/pkl/$f "; done)"
(cd "$A/data/pkl" && sha256sum *.pkl) | tee "$A/predictions.sha256"
( set -o noclobber; echo "$A" > "$MARK" ) || die "another run reached the scoring first"
log "SCORING_STARTED after $(( $(date +%s) - T0 )) s"; score

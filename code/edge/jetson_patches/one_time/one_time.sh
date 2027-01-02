#!/bin/bash
# The one-time test (frames 0-539) and its rehearsals, from raw points to the table. On the Jetson.
#   bash one_time.sh --frozen                 the list for FROZEN.sha256: code, set-up files, weights, container. Runs nothing
#   bash one_time.sh --rehearsal              everything, on development frames 1327-1866, in out/one_time/rehearsal/attempt_N
#   bash one_time.sh --disguised FOLDER       the test itself, line by line, on development recordings under the names s01 and s02 (disguise.py)
#   bash one_time.sh                          the test. Needs PROTOCOL.md without blanks and its SHA-256 in APPROVED, both beside this file
# Each of the last three can be followed by
#   --score              only the scoring again, on the same hashed boxes, if it did not finish
#   --score --repaired   the same after the scoring crashed and was repaired: REPAIR.md in the attempt's folder says what and who agreed
#   --go-on              after a stop at the limits: LIMITS_OK in the attempt's folder says who agreed and why
# RUN.status in the attempt's folder has a line before and after each step.
# Order: refusals; north LiDAR's points; set-up check without labels (a failure stops the run, one of the second camera only drops that row);
# is the code around ours the frozen one; boxes of all rows; their check and hashes; do they look like boxes of their row (limits.py);
# everything to the disk; the marker SCORING_STARTED; that to the disk too; only then are labels opened. Until then box.sh hides them from
# every program. After the marker no boxes are ever made again.
set -euo pipefail
R=/home/sjsujetson; G=$R/godeye; HERE=$(cd "$(dirname "$0")" && pwd); J=$(dirname "$HERE"); E=$(dirname "$J"); F=$J/final
RAW=$R/data/tumtraf; ROOT=$R/data/tumtraf-dair; LABELS=$R/data/tumtraf-dair-kitti/training/label_2          # as the container sees them
PTQ=$G/ptq_dair_calibrated.pth; YOLO=$G/weights/yolo11m.pt; PILLARS=$G/exp/t4/pointpillars.pth
IMAGE=$(docker image inspect --format '{{.Id}}' cmpelkk/jetson-llm:latest)
die(){ echo "REFUSED: $*" >&2; exit 1; }
frozen(){ (cd "$E" && find . -type f ! -path '*/__pycache__/*' ! -name FROZEN.sha256 ! -name PROTOCOL.md ! -name APPROVED -print0 | LC_ALL=C sort -z | xargs -0 sha256sum); sha256sum "$PTQ" "$YOLO" "$PILLARS" "$ROOT/frame_index.json"; echo "${IMAGE#sha256:}  container image"; }
MODE=test; FROM=0; HELD="FINAL_HELDOUT=approved"; RECORDINGS="s01 s02"; SPLIT=282; TEXT=$HERE; DATA=""; SCORE=""; REPAIRED=""; GOON=""
while [ $# -gt 0 ]; do case $1 in
  --frozen) frozen; exit 0 ;;
  --rehearsal) MODE=rehearsal; FROM=${REHEARSE_FROM:-1327}; HELD=""; RECORDINGS="s03 s04"; SPLIT=1597 ;;
  --disguised) [ -e "${2:-}/tumtraf-dair/DISGUISED" ] || die "--disguised needs a folder made by disguise.py"; MODE=disguised; DATA=$(cd "$2" && pwd); TEXT=$DATA; shift ;;
  --score) SCORE=1 ;;
  --repaired) REPAIRED=1 ;;
  --go-on) GOON=1 ;;
  *) die "unknown argument $1" ;; esac; shift; done
TO=$((FROM + 540)); [ $MODE != rehearsal ] || [ "$FROM" -ge 540 ] || die "a rehearsal must not touch frames 0-539"; [ "$FROM" -lt $SPLIT ] && [ $SPLIT -lt $TO ] || die "the frames must hold parts of two recordings"; BASE=$G/out/one_time/$MODE; MARK=$BASE/SCORING_STARTED

# --- what the protocol says. A value that this script cannot carry out is refused, never passed over.
answer(){ sed -nE "s/^ *$1 *= *([^(]*[^( ]) *(\(.*)?\$/\1/p" "$TEXT/PROTOCOL.md" | tr '[:upper:]' '[:lower:]' | head -1; }
LIVE=yes; WAIT=yes; BRIGHT=yes
SCORED=" det_own det_both pillars k01_no_seeds v11_both v11 t4b t4b_cam "          # rows whose development score is known and recorded in VERSIONS.md. In a rehearsal every other row stays closed, also a new one that nobody thought of
if [ $MODE != rehearsal ]; then
  [ -f "$TEXT/PROTOCOL.md" ] && [ -f "$TEXT/APPROVED" ] || die "no PROTOCOL.md or no APPROVED in $TEXT"
  ! grep -q '____' "$TEXT/PROTOCOL.md" || die "the protocol still has blanks"
  [ "$(cut -c1-64 "$TEXT/APPROVED")" = "$(sha256sum "$TEXT/PROTOCOL.md" | cut -c1-64)" ] || die "APPROVED does not hold this protocol's SHA-256"
  [ "$(answer FROZEN)" = "$(sha256sum "$HERE/FROZEN.sha256" | cut -c1-64)" ] || die "the protocol names another FROZEN.sha256"
  LIVE=$(answer LIVE_ROW); WAIT=$(answer WAIT_ROW); BRIGHT=$(answer BRIGHT_ROW)
  for k in LIVE WAIT BRIGHT; do case ${!k} in yes|no) ;; *) die "the protocol says ${k}_ROW = '${!k}'. Only yes or no can be carried out" ;; esac; done
  [ "$(answer CLAIMS)" = "as above" ] || die "the protocol says CLAIMS = '$(answer CLAIMS)'. Only 'as above' can be carried out: the claims are fixed in table.py"
  [[ "$(answer DATE_OF_YES)" == *[0-9]* ]] || die "the protocol has no DATE_OF_YES"
fi
[ $LIVE = no ] || { [ -f "$HERE/live_maps/road.pkl" ] && [ -f "$HERE/live_maps/bg.pkl" ]; } || die "the live row needs live_maps/road.pkl and bg.pkl beside this script"
[ -f "$HERE/v11_maps/road.pkl" ] && [ -f "$HERE/v11_maps/places.pkl" ] || die "version 11 needs v11_maps/road.pkl and places.pkl beside this script"

# --- tools
if [ $MODE = disguised ]; then GUARD="[ -e $ROOT/DISGUISED ]"; else GUARD="[ ! -e $ROOT/DISGUISED ]"; fi          # the container must see the data that belongs to this mode
HIDE=1
in_box(){ HIDE=$HIDE DATA=$DATA bash "$HERE/box.sh" "$GUARD && export PYTHONDONTWRITEBYTECODE=1 OMP_NUM_THREADS=1 $HELD CHECKED_DATA=$A/data CHECKED_FRAMES='$FROM $TO' NORTH_ONLY=$A/data/north_only.json IMAGE=$IMAGE PTQ=$PTQ YOLO=$YOLO PILLARS=$PILLARS && $*"; }
log(){ echo "$(date '+%F %T')|$*" | tee -a "$A/RUN.status"; }
try(){ local n=$1 t=$(date +%s); shift; log "$n|START"; if in_box "$@" > "$A/$n.log" 2>&1; then log "$n|OK|$(( $(date +%s) - t )) s"; else tail -5 "$A/$n.log"; log "$n|FAILED, see $n.log"; return 1; fi; }
step(){ try "$@" || exit 1; }
hashed(){ (cd "$A/data/pkl" && sha256sum -c --quiet ../../predictions.sha256) || die "the predictions are not the ones that were hashed"; }
score(){   # labels are opened here and nowhere else
  hashed; HIDE=""; local CLOSED="" n; [ $MODE = test ] || for n in "$A"/data/pkl/*.pkl; do n=$(basename "$n" .pkl); [[ $SCORED == *" $n "* ]] || CLOSED+=" $n"; done
  try labels_old "mkdir -p $A/data/ev/label_2 && cd $LABELS && cp \$(seq -f %06g.txt $FROM $((TO - 1))) $A/data/ev/label_2/" || log "labels_old|only the checked scorer needs them, and it only describes: going on"
  for q in $RECORDINGS; do step "labels_$q" "cd $E/evaluate_checked && python3 make_objects.py $RAW $q $A/data/obj_$q.json"; done
  step labels_north "cd $E/evaluate_checked && python3 make_north_only.py $RAW $HERE/north_to_south.json $A/data/north_only.json"
  step table "CLOSED_ROWS='$CLOSED' WORKERS=5 python3 $HERE/table.py $A"
  sync; log "DONE"; sync; sed -n '/^Frames /,$p' "$A/table.log"; exit 0; }
begin(){   # from finished boxes to the scoring. Each sync waits until all files are on the disk, so a power cut can lose neither boxes nor marker
  hashed; sync
  ( set -o noclobber; echo "$A" > "$MARK" ) || die "another run reached the scoring first"
  sync; log "SCORING_STARTED after $(( $(date +%s) - T0 )) s"; score; }
T0=$(date +%s)

# --- an earlier run
EMPTY=""; [ ! -e "$MARK" ] || [ -s "$MARK" ] || EMPTY=1          # a power cut between the two syncs: labels are only opened after the second
if [ -n "$SCORE" ]; then
  [ -s "$MARK" ] || die "no run has reached the scoring"; A=$(cat "$MARK"); ! { grep -q '|DONE$' "$A/RUN.status" && [ -s "$A/TABLE.md" ]; } || die "already scored"
  if [ -n "$REPAIRED" ]; then
    [ -s "$A/REPAIR.md" ] || die "no $A/REPAIR.md: what was changed, and which second agent and user agreed"
    [ ! -e "$A/TABLE.md" ] || die "there is a table already, so nothing may be repaired any more"
    diff "$HERE/FROZEN.sha256" <(frozen) > "$A/repair.diff" || true; C=$(sed -nE 's/^[<>] [0-9a-f]{64} [ *]//p' "$A/repair.diff" | sort -u)
    B=$(echo "$C" | grep -vE '^\./(evaluate|evaluate_checked)/[a-z0-9_]+\.py$|^\./jetson_patches/one_time/table\.py$' || true); [ -z "$B" ] || die "after the marker only label readers and scorers may be repaired, not: $B"
    log "REPAIRED, see REPAIR.md and repair.diff: $(echo $C)"; score
  fi
fi
[ -z "$REPAIRED" ] || die "--repaired belongs to --score"
diff "$HERE/FROZEN.sha256" <(frozen) || die "something differs from FROZEN.sha256, see above"
if [ -n "$SCORE" ]; then log "scoring again"; score; fi
if [ -n "$GOON" ]; then
  [ ! -s "$MARK" ] || die "scoring started before ($MARK)"; A=$(ls -d "$BASE"/attempt_* 2>/dev/null | sort -V | tail -1); [ -n "$A" ] && grep -q '|limits|OUTSIDE' "$A/RUN.status" || die "the last run did not stop at the limits"
  [ -s "$A/LIMITS_OK" ] || die "no $A/LIMITS_OK: who agreed, when and why"; [ -z "$EMPTY" ] || rm "$MARK"
  log "going on outside the limits: $(head -1 "$A/LIMITS_OK")"; begin
fi
[ ! -s "$MARK" ] || die "scoring started before ($MARK); only --score is allowed"

# --- a new run
mkdir -p "$BASE"; n=1; until mkdir "$BASE/attempt_$n" 2>/dev/null; do n=$((n + 1)); done; A=$BASE/attempt_$n; mkdir -p "$A/data/pkl"
cp "$HERE/FROZEN.sha256" "$A/"; [ $MODE = rehearsal ] || cp "$TEXT/PROTOCOL.md" "$A/"
log "$MODE, frames $FROM to $((TO - 1)), FROZEN $(sha256sum "$HERE/FROZEN.sha256" | cut -c1-64), rows without a claim: live $LIVE, wait $WAIT, bright $BRIGHT"
[ -z "$EMPTY" ] || { rm "$MARK"; log "an empty marker was removed: the power went before it was on the disk, and labels are only opened after that"; }
step north "python3 $E/north_points.py $RAW $HERE/north_to_south.json $A/north '$FROM $TO'"
cat > "$A/site.json" <<S
{"place": "TUMTraf Intersection, $MODE", "root": "$ROOT", "north": "north", "road": "$F/inputs/road_s03b.pkl", "calib": "calib.json", "background": "own", "frames": [$FROM, $TO], "picture": [1920, 1200]}
S
step setup_check "python3 -W ignore $HERE/setup_check.py check $A/site.json --reference $HERE/reference_s03.npz --day $F/inputs/calib_A.json --day2 $HERE/calib_south2.json --gaps $A/north/gaps.json --out $A"
step around "python3 -W ignore $F/site_setup.py $A/site.json $A/around && grep '  around/' $A/around/MANIFEST.txt > $A/around.txt && rm -r $A/around"
diff "$HERE/around.txt" "$A/around.txt" || { log "around|FAILED: the code around ours is not the frozen one"; die "the detector's own code, its packages or the container differ from around.txt, see above"; }
W=$A/t4b.pkl.work; C=$W/configs/V2X-I/det/centerhead/lssfpn/camera+pointpillar/resnet34/site.yaml
step t4b "SITE=$A/site.json OUT=$A/t4b.pkl bash $F/final_both.sh"
step v11 "BOXES=$A/t4b.pkl SITE=$A/site.json OUT=$A/v11.pkl bash $HERE/v11.sh $FROM $SPLIT $SPLIT $TO"          # and v11_both, pillars
step det_both "python3 $J/eval_repair.py $C $PTQ --lidars both --north $A/north --skip-eval --out $A/det_both.pkl"
mkdir "$A/k01_code"; cp -r "$F/." "$A/k01_code/"; cp "$A/calib.json" "$A/k01_code/inputs/calib_A.json"          # the same calibration for every version of ours
step k01_no_seeds "CFG=$C PRED=$W/det_own.pkl OUT=$A/k01_no_seeds.pkl bash $A/k01_code/final.sh"
ROWS="v11 v11_both pillars t4b det_both k01_no_seeds"
if [ -f "$A/calib2.json" ]; then step t4b_cam "BOXES=$A/t4b.pkl CALIB2=$A/calib2.json OUT=$A/t4b_cam.pkl bash $HERE/camera2.sh"; ROWS+=" t4b_cam"
else log "t4b_cam|LEFT OUT: the second camera's set-up check failed, its question is not asked"; fi
# rows without a claim
if [ $BRIGHT = yes ]; then step det_bright "python3 $J/eval_repair.py $C $PTQ --intensity-scale 2.5 --skip-eval --out $A/det_bright.pkl"; ROWS+=" det_bright"; else log "det_bright|LEFT OUT: the protocol says no"; fi
if [ $WAIT = yes ]; then step t4b_wait "BOXES=$A/t4b.pkl OUT=$A/t4b_wait.pkl bash $HERE/waiting.sh"; ROWS+=" t4b_wait"; else log "t4b_wait|LEFT OUT: the protocol says no"; fi
if [ $LIVE = yes ]; then step live "BOXES=$A/t4b.pkl FINAL=$A/k01_code OUT=$A/live.pkl bash $HERE/live12.sh"; ROWS+=" live"; else log "live|LEFT OUT: the protocol says no"; fi
cp "$W/det_own.pkl" "$A/data/pkl/"; for r in $ROWS; do cp "$A/$r.pkl" "$A/data/pkl/"; done
step check "python3 $J/bootstrap_ci.py --check-predictions $W/infos.pkl $(cd "$A/data/pkl" && for f in *.pkl; do echo -n "${f%.pkl}=$A/data/pkl/$f "; done)"
(cd "$A/data/pkl" && sha256sum *.pkl) | tee "$A/predictions.sha256"
if ! try limits "python3 $HERE/limits.py check $A/data/pkl $HERE/limits.json '$FROM $TO'"; then
  log "limits|OUTSIDE: stopped before the marker, no label was opened"; sync; grep -E "OUTSIDE|same boxes|no limits|side of length" "$A/limits.log" || true
  echo "The user decides. If the boxes are right after all: write who agreed, when and why into $A/LIMITS_OK, then run this script again with --go-on. If not: repair, freeze and approve again."; exit 3
fi
begin

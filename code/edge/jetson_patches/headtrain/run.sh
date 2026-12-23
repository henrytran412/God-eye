#!/bin/bash
# Queue the head-only pilot for exp/queue.sh: a gate, two caches, two trainings, four scores.
#   bash run.sh        on the board; it freezes its inputs, writes job files and runs nothing
# The training and scored frames are fixed in train_head.py (TRAIN, SCORE_S03, SCORE_S04) only.
# Teacher: b6.props = run c01_size_lidarlbl. Nothing in it is offline; its size prior and recipe
# are label-informed, so every score here is a development number (train_head.py header).
set -eu
R=/home/sjsujetson; G=$R/godeye; X=$G/exp; O=$G/out/exp
H=$(cd "$(dirname "$0")" && pwd)
W=$O/headtrain                                   # one run per folder; it is never reused
TEACHER=${TEACHER:-$O/b6.props}; SIZE=${SIZE:-$O/size_virtuallidar.json}; DIRECT=${DIRECT:-$O/b6.pkl}
CKPT=$G/ptq_dair_calibrated.pth
SOURCE=$R/bevfusion/fp16_ref.pth
BASE=$G/out/tumtraf/tumtraf_int8_outputs.pkl
CFG=configs/V2X-I/det/centerhead/lssfpn/camera+pointpillar/resnet34/tumtraf_recal.yaml
DEPS="$X/dev.py $X/score.py $G/cd_ap.py $G/label_free_teacher.py"
for f in $TEACHER $SIZE $DIRECT $CKPT $BASE $DEPS $G/dock.sh; do [ -f "$f" ] || { echo "missing $f"; exit 1; }; done

mkdir $W $W/code
cp $H/*.py $DEPS $W/code/                        # frozen copies: the originals keep changing
cp $TEACHER $W/teacher.props; cp $SIZE $W/size.json; cp $DIRECT $W/teacher_direct.pkl
(cd $W && sha256sum code/* teacher.props size.json teacher_direct.pkl > inputs.sha256)

job(){  # name, expectation, command lines
  n=$1; e=$2; shift 2
  { echo "#EXPECT $e"
    echo "W=$W; D=$G/dock.sh"
    [ $n = h0_gate ] || echo 'test -e $W/gate.ok || { echo "skipped: the gate has not passed"; exit 0; }'
    echo 'run(){ echo "CMD $*"; $D "export PYTHONPATH=$W/code:\$PYTHONPATH; $*"; }'
    printf '%s\n' "$@"
  } > $X/jobs/.$n
  mv $X/jobs/.$n $X/jobs/$n.job                  # the runner never sees a half-written job
}
C=$W/code
cache(){ echo "run python3 $C/cache_features.py $CFG $CKPT --set $1 --out $W/$2"; }
train(){ echo "run python3 $C/train_head.py train --arm $1 --cache $W/$2 --teacher $W/teacher.props --size $W/size.json --out $W/$3"; }
score(){ echo "run python3 $C/score_subset.py $CFG $1 --name $2 --work $W/work --ledger $W/scores.jsonl"; }
predict(){ echo "run python3 $C/train_head.py predict --cache $W/cache_score --base $BASE --out $W/pred_$1.pkl $2"; }

job h0_gate "no score: 20 training frames cached and 10 throwaway steps; cache gives the model's boxes, peak <= 6.1 GiB, <= 45 min projected" \
  "nvpmodel -q 2>/dev/null || true" \
  "$(cache train smoke_cache) --limit 20 --source $SOURCE && $(train teacher smoke_cache smoke) --smoke && touch $W/gate.ok"
job h1_cache_train "no score: 620 training frames cached" "$(cache train cache_train)"
job h2_cache_score "no score: 821 scored frames cached" "$(cache score cache_score)"
job h3_train_self "no score: 620 steps on the head's own confident cars" "$(train self cache_train ckpt)"
job h4_train_teacher "no score: 620 steps on the teacher's cars" "$(train teacher cache_train ckpt)"
job h5_unchanged "reference: unchanged head on the scored frames" \
  "$(predict unchanged '') && $(score $W/pred_unchanged.pkl unchanged)"
job h6_self "vs unchanged: ordinary pseudo-labels, little change in Car AP" \
  "$(predict self "--state $W/ckpt/self_head.pt") && $(score $W/pred_self.pkl self)"
job h7_teacher "vs self: Car AP up if the teacher adds something the head can learn" \
  "$(predict teacher "--state $W/ckpt/teacher_head.pt") && $(score $W/pred_teacher.pkl teacher)"
job h8_teacher_direct "the frozen teacher itself on the same frames" "$(score $W/teacher_direct.pkl teacher_direct)"
echo "queued h0-h8 in $X/jobs; outputs in $W"

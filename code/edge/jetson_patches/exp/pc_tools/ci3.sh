#!/bin/bash
# ci3.sh REF NEW : paired 95% intervals (blocks 2, 5, 10 s) for CD-AP, 3D@0.5 and BEV@0.5
S=${GODEYE_SCRATCH:?set GODEYE_SCRATCH to a scratch folder holding these helpers}
J=$(git -C "$(dirname "$0")" rev-parse --show-toplevel)/code/edge/jetson_patches
L=${GODEYE_RAW:?set GODEYE_RAW to the raw TUMTraf folder}
for r in $1 $2; do [ -s $S/pkl/$r.pkl ] || bash $S/js.sh "cat ~/godeye/out/exp/$r.pkl" > $S/pkl/$r.pkl; done
(cd $J && python bootstrap_iou.py --data "$(cygpath -w $S/iou/in)" --names "$L" "ref=$(cygpath -w $S/pkl/$1.pkl)" "new=$(cygpath -w $S/pkl/$2.pkl)" > $S/iou_$1_$2.txt 2>&1) &
for b in 2 5 10; do (cd $J && python bootstrap_ci.py --labels "$L" --start 540 --end 2160 --block $b "ref=$(cygpath -w $S/pkl/$1.pkl)" "new=$(cygpath -w $S/pkl/$2.pkl)" > $S/ci_$1_$2_$b.txt 2>&1) & done; wait
echo "== $2 - $1"; for b in 2 5 10; do echo "  CD ${b}s $(grep 'diff' $S/ci_$1_$2_$b.txt | sed 's/.*diff//')"; done; [ -n "$RAW" ] && cat $S/iou_$1_$2.txt || grep -iE "3D|BEV" $S/iou_$1_$2.txt | grep -E "\[" 

#!/bin/bash
# A row without a claim: the candidate, but a car that waits while the recording begins or ends counts as seen twice (assemble.steady, 10 s).
#   BOXES=t4b.pkl OUT=t4b_wait.pkl bash waiting.sh        BOXES.work is the work folder of final_both.sh. Runs inside the container
# Only the scores of our cars change, so the last two steps of final_both.sh are run again on its own files.
set -euo pipefail
B=$BOXES.work; W=$OUT.work; F=$B/code; I=$F/inputs; mkdir "$W"; cd "$B"
get(){ python3 -c "import json; print(json.load(open('$B/site.json')).get('$1') or '')"; }
export PYTHONPATH=$F:${PYTHONPATH:-} PYTHONDONTWRITEBYTECODE=1 OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1
RANK=$(cat "$F/RANK"); RANK=${RANK//@/$I}; PL=(); [ -z "$(get places)" ] || PL=(--places "$I/places.pkl"); BG=$I/background.pkl; [ "$(get background)" != own ] || BG=$B/bg.pkl
python3 -W ignore "$F/assemble.py" boxes.props --base det_own.pkl --track $RANK --steady 10 --index "$(get index)" "${PL[@]}" --out "$W/both.pkl"
python3 -W ignore "$F/run_site.py" site.json "$F/refit.py" lidar.pkl --base "$W/both.pkl" --bg "$BG" --source "$I/source_score.json" --final "$F" --north "$(get north)" "${PL[@]}" --out "$OUT"

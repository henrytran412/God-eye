#!/bin/bash
# sync.sh: copy the ledger, status, job scripts and key measurements from the board; rebuild EXPERIMENTS.md
S="$(cygpath -u "$TEMP")/claude/s/821224040880/scratchpad"; E=/c/Users/baotr/orca/workspaces/GhostGuard/jetson-experiments/results_jetson/teacher
mkdir -p $E/exp/jobs $E/exp/measurements
bash $S/js.sh 'cd ~/godeye/out/exp; mkdir -p /tmp/sy/m /tmp/sy/jobs; cp scores.jsonl STATUS /tmp/sy/; cp ~/godeye/exp/done/*.job ~/godeye/exp/jobs/*.job /tmp/sy/jobs/; cp budget_*.json edges_*.json size_*.json clip_*.json types_*.json /tmp/sy/m/ 2>/dev/null; for f in logs/*.log; do grep -hE "^(BUDGET|POSE|ROADMAP|ROAD|SIZES|PROBE|heights|SAME|wrote|car-only|[0-9]+ matched|  median|  looking|s0[234] )" $f > /tmp/sy/m/$(basename $f .log).txt; done; find /tmp/sy/m -empty -delete; tar cf - -C /tmp/sy .' | tar xf - -C $S/syncin
cp $S/syncin/scores.jsonl $S/syncin/STATUS $E/exp/; cp $S/syncin/jobs/*.job $E/exp/jobs/; cp $S/syncin/m/* $E/exp/measurements/
cd /c/Users/baotr/orca/workspaces/GhostGuard/jetson-experiments/code/edge/jetson_patches/exp && PYTHONIOENCODING=utf8 python experiments_md.py $E/exp > $E/EXPERIMENTS.md && echo "$(grep -c '^### `' $E/EXPERIMENTS.md) runs logged, $(grep -c 'NOT YET JUDGED' $E/EXPERIMENTS.md) unjudged"

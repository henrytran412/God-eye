#!/bin/bash
# st.sh: runner status, key log lines and a compact score table
timeout 55 bash "$TEMP/claude/s/821224040880/scratchpad/js.sh" 'cd ~/godeye/out/exp; tail -${N:-4} STATUS | cut -c1-230; ls ~/godeye/exp/jobs | tr "\n" " "; free -m | awk "/Mem/{print \"avail\",\$7}"; echo; grep -hE "SAME|wrote|Error|^ok|static|ROAD|SIZES|matched|median|looking|Killed" logs/[b-z]*.log | cut -c1-260 | tail -${L:-25}; cat scores.jsonl' 2>/dev/null > /tmp/st.txt
grep -v '^{' /tmp/st.txt
grep "^{" /tmp/st.txt > "$TEMP/claude/s/821224040880/scratchpad/scores.jsonl"; python "$TEMP/claude/s/821224040880/scratchpad/table.py" "$TEMP/claude/s/821224040880/scratchpad/scores.jsonl"

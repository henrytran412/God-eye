#!/bin/bash
S="$TEMP/claude/s/821224040880/scratchpad"
cd /c/Users/baotr/orca/workspaces/GhostGuard/jetson-experiments/code/edge/jetson_patches/exp || exit 1
T=$(mktemp -d); cp ../bootstrap_ci.py ../bootstrap_iou.py $T/; for f in *.py *.sh; do tr -d '\r' < $f > $T/$f; done
sed -i "s/\r$//" $T/bootstrap_*.py; want=$(cd $T && sha256sum *.py *.sh | tr -d '*' | awk '{print $1,$2}' | sort)
got=$(tar cf - -C $T . | bash $S/js.sh 'cd ~/godeye/exp && tar xmf - && chmod +x *.sh && sha256sum *.py *.sh' | tr -d '\r' | awk '{print $1,$2}' | sort)
m=$(comm -23 <(echo "$want") <(echo "$got")); [ -z "$m" ] && echo "pushed+verified $(echo "$want" | wc -l) files" || { echo "MISMATCH: $m"; exit 1; }

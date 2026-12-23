#!/bin/bash
# Works through jobs/*.job in name order, one at a time, detached from any SSH session.
# A job file is a bash script. Its "#EXPECT" line is copied to STATUS before it starts, so
# the expected effect is on record before the score exists. Finished jobs move to done/.
# Start:  setsid nohup ~/godeye/exp/queue.sh >/dev/null 2>&1 </dev/null &
# Stop after the current job:  touch ~/godeye/exp/STOP
X=/home/sjsujetson/godeye/exp; O=/home/sjsujetson/godeye/out/exp; S=$O/STATUS
mkdir -p $X/jobs $X/done $O/logs $O/code
exec 9>$X/.lock; flock -n 9 || exit 0
say(){ echo "$(date '+%F %T')|$*" >> $S; }
say "RUNNER|START|pid $$"
while [ ! -e $X/STOP ]; do
  j=$(ls $X/jobs/*.job 2>/dev/null | head -1)
  if [ -z "$j" ]; then sleep 3; continue; fi
  n=$(basename "$j" .job)
  mem=$(awk '/MemAvailable/{print int($2/1024)}' /proc/meminfo)
  temp=$(cat /sys/class/thermal/thermal_zone*/temp 2>/dev/null | sort -n | tail -1)
  while [ "${temp:-0}" -gt 88000 ]; do say "$n|COOLING|$temp"; sleep 30
    temp=$(cat /sys/class/thermal/thermal_zone*/temp 2>/dev/null | sort -n | tail -1); done
  # run from a copy, so a later push cannot change a job half way and every score keeps its code
  export SNAP=$O/code/$n; mkdir -p $SNAP; cp $X/*.py $X/../label_free_teacher.py $X/../cd_ap.py $SNAP/; cp "$j" $SNAP/job.sh
  say "$n|START|mem ${mem}M temp $((temp/1000))C|code $(cat $SNAP/*.py | sha256sum | cut -c1-12)|$(grep -m1 '^#EXPECT' $j)"
  t0=$(date +%s); bash "$j" > $O/logs/$n.log 2>&1; rc=$?
  mv "$j" $X/done/
  say "$n|END rc=$rc|$(( $(date +%s)-t0 ))s"
done
say "RUNNER|STOPPED"; rm -f $X/STOP

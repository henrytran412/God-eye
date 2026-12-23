Helpers used from the PC on 22 Dec 2026, saved so that work can resume. They
need two environment variables: `GODEYE_SCRATCH`, a scratch folder holding a copy of these helpers, and
`GODEYE_RAW`, the raw TUMTraf folder. Read before use. `js.sh` runs a command on the board over IPv6,
`push.sh` copies `exp/` and checks hashes, `many.py JOBS.py` queues jobs (`b18.py` and `b19.py` are the last
batches), `sync.sh` pulls results and rebuilds EXPERIMENTS.md, `ci3.sh REF NEW` gives paired intervals.

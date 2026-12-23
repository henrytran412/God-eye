env='export CFG=$CFG PRED=$BASE'
job("f03e_final1_dev","no score. The parameterised candidate 1 on development frames gives f02bz's boxes: exactly with v5's cached 2D boxes, and again with 2D boxes made afresh; and it refuses held-out frames",
  '$D "export CFG=$CFG PRED=$BASE OUT=$O/final1_cached.pkl YOLO_CACHE=$Y; bash $R/godeye/exp/final1/final.sh" && run python3 $X/same.py $O/final1_cached.pkl $O/f02bz_v3_track.pkl --n 1620',
  '$D "export CFG=$CFG PRED=$BASE OUT=$O/final1_fresh.pkl; bash $R/godeye/exp/final1/final.sh" && run python3 $X/same.py $O/final1_fresh.pkl $O/f02bz_v3_track.pkl --n 1620',
  '$D "cd $R/godeye/exp/final1 && python3 frames.py"')

job("f03d_fc1_rebuild","no score. Final candidate 1, rebuilt from the cached 2D boxes with only its frozen files, gives f02bz's boxes exactly",
  "F=$R/godeye/exp/candidates/final_candidate_1; bash $F/run_dev.sh $O/fc1_full && run python3 $X/same.py $O/fc1_full/final.pkl $O/f02bz_v3_track.pkl --n 1620")

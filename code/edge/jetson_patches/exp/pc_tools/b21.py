job("f03ab_live","vs f02c and f03a. Live row: road map from the 24 March development sweeps (s02), recorded before s03 and s04; V3 without headings; past-only tracker. Within 1 point of the same rows on the s03 map. Calibration is still estimated from the scored recordings, and s02's own 24 frames see their own map",
  "run python3 $X/roadmap.py $CFG --share s02 --out $O/road_s02.pkl",
  prop("f03ab","--fuse --roadmap $O/road_s02.pkl"), asm("f03ab_live_frame","f03ab"), asm("f03ab_live_causal","f03ab","--track --lag 0 --sure"))

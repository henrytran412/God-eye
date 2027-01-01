#!/bin/bash
# The container for the one-time test: as dock.sh, but it can hide labels and show other data.
#   [HIDE=1] [DATA=folder] bash box.sh "command"
# HIDE=1: an empty folder lies over every folder that holds labels, and an empty file over every info file with boxes in it. So nothing
#   that runs before the marker can read a label, whatever its code does.
# DATA: a folder with tumtraf/, tumtraf-dair/ and tumtraf-dair-kitti/ that takes the place of the real ones (see disguise.sh).
set -euo pipefail
R=/home/sjsujetson; D=$R/data; SRC=${DATA:-$D}; V=()
if [ -n "${DATA:-}" ]; then for d in tumtraf tumtraf-dair tumtraf-dair-kitti; do [ -d "$DATA/$d" ] || { echo "box.sh: no $DATA/$d" >&2; exit 1; }; V+=(-v "$DATA/$d:$D/$d"); done; fi
if [ "${HIDE:-}" = 1 ]; then
  hide(){ V+=(--mount "type=tmpfs,destination=$D${1#"$SRC"}"); }
  for q in "$SRC"/tumtraf/*/*/; do [ -d "${q}labels_point_clouds" ] || { echo "box.sh: $q has no labels_point_clouds to hide" >&2; exit 1; }; hide "${q}labels_point_clouds"; done
  [ -d "$SRC/tumtraf-dair-kitti/training/label_2" ] || { echo "box.sh: no label_2 to hide" >&2; exit 1; }
  for d in "$SRC"/tumtraf-dair-kitti/training/label_2 "$SRC"/tumtraf-dair/label "$SRC"/tumtraf/*/*/labels_images "$SRC"/tumtraf-dair-smoke; do [ ! -d "$d" ] || hide "$d"; done
  for f in "$SRC"/tumtraf-dair/*infos*.pkl "$SRC"/tumtraf-dair/data_info.json; do [ ! -f "$f" ] || V+=(-v "/dev/null:$D${f#"$SRC"}:ro"); done
fi
exec docker run --rm --runtime nvidia --ipc=host --ulimit memlock=-1 --ulimit stack=67108864 \
  -v $R:$R "${V[@]}" -w $R/bevfusion \
  -e PYTHONPATH=$R/deps/site:$R/bevfusion:$R/bevfusion/scripts -e LD_LIBRARY_PATH=$R/godeye/lib \
  cmpelkk/jetson-llm:latest bash -lc "$*"

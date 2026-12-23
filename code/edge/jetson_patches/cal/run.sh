#!/bin/bash
set -eu
PYTHONDONTWRITEBYTECODE=1 python3 "$(dirname "$0")/zoom_infer.py" "$CFG" "$MODEL" --tiles none --calib "$CALIB" --out "$OUT"

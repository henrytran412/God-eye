"""Copies the labels of the ONE entry-check recording out of the label file. That recording is never scored.
Every other entry is dropped as soon as its path is read: nothing about it is kept, counted or printed.

  python entry_labels.py <RESOLVE folder>     -> work/entry_labels.json
"""
import json
import pathlib
import sys

ENTRY = "rosbag2_2025_10_17-09_29_02"

if __name__ == "__main__":
    root = pathlib.Path(sys.argv[1]); text = (root / "HSQJN_3.json").read_text(encoding="utf-8"); dec = json.JSONDecoder(); i = text.index("[") + 1; keep = []
    while True:
        while text[i] in " \r\n\t,": i += 1
        if text[i] == "]": break
        f, i = dec.raw_decode(text, i)
        if f"/{ENTRY}/" in f["info"]: keep.append(f)
    (root / "work" / "entry_labels.json").write_text(json.dumps(keep)); print(ENTRY, len(keep), "entries kept")

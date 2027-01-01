"""Copies the labels of the ONE entry-check recording out of the label file. That recording is never scored.
Every other entry is dropped as soon as its path is read: nothing about it is kept, counted or printed.

  python entry_labels.py <RESOLVE folder>     -> work/entry_labels.json
"""
import json
import os
import pathlib
import sys

ENTRY = "rosbag2_2025_10_17-09_29_02"


def entries(root, names=(ENTRY,), nameless=None):
    """Label entries of the named recordings. Anything but the open recording needs the freeze and the user's yes, which only
    the one scored run has: RESOLVE_LABELS=approved, set by one_run.py after its marker (PROTOCOL.md). nameless: a list that gets
    one item for every entry that does not say which scan it belongs to."""
    if set(names) != {ENTRY} and os.environ.get("RESOLVE_LABELS") != "approved":
        raise SystemExit("refused: the labels of RESOLVE are closed, except for " + ENTRY)
    text = (pathlib.Path(root) / "HSQJN_3.json").read_text(encoding="utf-8"); dec = json.JSONDecoder(); i = text.index("[") + 1; keep = []
    while True:
        while text[i] in " \r\n\t,": i += 1
        if text[i] == "]": return keep
        f, i = dec.raw_decode(text, i)
        info = f.get("info") if isinstance(f, dict) else None
        if not isinstance(info, str): nameless is not None and nameless.append(1)
        elif any(f"/{n}/" in info for n in names): keep.append(f)


if __name__ == "__main__":
    root = pathlib.Path(sys.argv[1]); keep = entries(root); (root / "work" / "entry_labels.json").write_text(json.dumps(keep)); print(ENTRY, len(keep), "entries kept")

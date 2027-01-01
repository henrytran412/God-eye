"""Runs a script of final/ or lidar_det/ on a folder written by convert.py, without changing the script.

Two things are fixed inside those scripts for TUMTraf: the path of frame_index.json (frames.py) and the height of the picture
(refit.touches). Both are default arguments, so they are replaced from outside, before main() runs. Everything else is an option
the scripts already have. Paths in the site file are relative to its own folder. Without this launcher nothing changes for TUMTraf.

  python3 run_site.py <site.json> <script.py> [the script's own arguments]
"""
import importlib
import json
import pathlib
import sys


def at_site(site, script):
    """The script as a module, with the place's index and picture size in place of TUMTraf's."""
    import frames
    index = frames.INDEX = site["index"]
    for f in (frames.recordings, frames.times): assert f.__defaults__ and len(f.__defaults__) == 1, "frames.py has changed"; f.__defaults__ = (index,)
    m = importlib.import_module(pathlib.Path(script).stem)
    if hasattr(m, "touches"): assert m.touches.__defaults__ == (1920, 1200), "refit.py has changed"; m.touches.__defaults__ = tuple(site["picture"])
    return m


if __name__ == "__main__":
    path = pathlib.Path(sys.argv[1]).resolve(); site = json.load(open(path)); site["index"] = str(path.parent / site.get("index", "frame_index.json")); script = sys.argv[2]; sys.argv = sys.argv[2:]
    sys.path.insert(0, str(pathlib.Path(script).resolve().parent)); raise SystemExit(at_site(site, script).main())

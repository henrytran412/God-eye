"""Puts a card beside each finished box file, FILE.json: which system, which camera, which recordings, from which set-up, code and commit, and
the SHA-256 of every input and of the boxes. one_run.py refuses a box file without a fitting card. Called at the end of ours.sh and site.sh.

  python card.py <converted folder> <work folder with INPUTS.sha256> system=file.pkl ...        code/edge/COMMIT names the commit of the code
"""
import hashlib
import json
import pathlib
import sys

sha = lambda p: hashlib.sha256(pathlib.Path(p).read_bytes()).hexdigest()


def card(data, work, system, boxes, commit):
    data = pathlib.Path(data); S = json.load(open(data / "site.json")); index = [x for x in json.load(open(data / "frame_index.json")) if x]
    return dict(system=system, camera=S["camera"], recordings=list(dict.fromkeys(x["recording"] for x in index)), frames=len(index), setup=S["setup"], index=sha(data / "frame_index.json"), inputs=[[l[:64], l[66:]] for l in (pathlib.Path(work) / "INPUTS.sha256").read_text().splitlines()], commit=commit, boxes=sha(boxes))


if __name__ == "__main__":
    data, work, *files = sys.argv[1:]; commit = (pathlib.Path(__file__).resolve().parents[1] / "COMMIT").read_text().strip()
    for f in files: n, p = f.split("=", 1); pathlib.Path(p + ".json").write_text(json.dumps(card(data, work, n, p, commit), indent=1)); print("card:", n, p)

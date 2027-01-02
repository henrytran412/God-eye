"""Puts a card beside each finished box file, FILE.json: which system, which camera, which recordings, from which set-up, code and commit, and
the SHA-256 of every input and of the boxes. one_run.py refuses a box file without a fitting card. Called at the end of ours.sh and site.sh.
For our version the card also holds what final_both.sh itself wrote down in every recording (MANIFEST.txt): the code, maps and weights that were
really used, and the code around ours. So a switch that was left in the environment shows up there. All recordings must agree.

  python card.py <converted folder> <work folder with INPUTS.sha256> system=file.pkl ...        code/edge/COMMIT names the commit of the code
"""
import hashlib
import json
import pathlib
import sys

sha = lambda p: hashlib.sha256(pathlib.Path(p).read_bytes()).hexdigest()


def card(data, work, system, boxes, commit):
    data = pathlib.Path(data); S = json.load(open(data / "site.json")); index = [x for x in json.load(open(data / "frame_index.json")) if x]
    M = [{l[66:]: l[:64] for l in p.read_text().splitlines() if not l[66:].startswith("data/")} for p in sorted(pathlib.Path(work).glob("*.pkl.work/MANIFEST.txt"))]; assert all(m == M[0] for m in M), "the recordings were made with different code or maps"
    near = pathlib.Path(work) / "around.txt"; used = M[0] if M else {l[66:]: l[:64] for l in near.read_text().splitlines()} if near.exists() else {}
    return dict(system=system, used=used, manifests=len(M), camera=S["camera"], recordings=list(dict.fromkeys(x["recording"] for x in index)), frames=len(index), setup=S["setup"], index=sha(data / "frame_index.json"), inputs=[[l[:64], l[66:]] for l in (pathlib.Path(work) / "INPUTS.sha256").read_text().splitlines()], commit=commit, boxes=sha(boxes))


if __name__ == "__main__":
    data, work, *files = sys.argv[1:]; commit = (pathlib.Path(__file__).resolve().parents[1] / "COMMIT").read_text().strip()
    for f in files: n, p = f.split("=", 1); pathlib.Path(p + ".json").write_text(json.dumps(card(data, work, n, p, commit), indent=1)); print("card:", n, p)

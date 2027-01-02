"""Were the maps of driving directions made as planned? Without labels, and without a look at how good our boxes are there.

  python check_directions.py 4 <RESOLVE work folder> [<folder with the files of directions.sh>]        camera 4 or 2. Without the last one the files
                                                                                                       are copied from the board into a new folder
It asks: are the recordings those of choose.py, all 127, each once and none of the test? Were code and set-up the ones of DIRECTIONS.sha256, at the
first and at the last piece? Does the map hold exactly the drivers of the 13 pieces? And it counts the drivers. Exit code 1 if anything is wrong.
"""
import collections
import json
import pathlib
import pickle
import subprocess
import sys
import tempfile

from choose import PIECE, chosen

LIST = pathlib.Path(__file__).resolve().parents[3] / "results_jetson/resolve/DIRECTIONS.sha256"; FIRST, EACH = 100000, 2000          # convert.py: LEARN, EACH


def short(text):
    """{name as in DIRECTIONS.sha256: hash} of an INPUTS.sha256 from the board"""
    files = [l.strip().split(None, 1) for l in text.splitlines() if l.strip()]
    code = next((n.removesuffix("resolve/directions.sh") for _, n in files if n.endswith("/resolve/directions.sh")), None)
    out = {}
    for h, n in files:
        for a, b in ((code, "code/edge/"), ("/home/sjsujetson/data/resolve-work/", "set-up/"), ("/home/sjsujetson/godeye/", "")):
            if a and n.startswith(a):
                n = b + n[len(a):]
                break
        out[n] = h
    return out


def check(k, C, F):
    """(what is wrong, what was counted). C: the catalogue, F: folder with cam<k>_<piece>.index.json and .places, cam<k>.pkl and inputs_cam<k>/"""
    bad, said = [], []; want = chosen(C, "directions"); test = set(chosen(C, "test")); n = -(-len(want) // PIECE); used, D, per, scans = [], [], [], 0
    plan = {a: h for a, h in short(LIST.read_text(encoding="utf-8")).items() if "pipeline_cam" not in a or f"pipeline_cam{k}/" in a}
    for f in ("INPUTS.sha256", "inputs.now"):
        have = short((F / f"inputs_cam{k}" / f).read_text()); diff = sorted(a for a in plan.keys() | have.keys() if plan.get(a) != have.get(a)); bad += [f"{f}: differs from {LIST.name} in {', '.join(diff)}"] if diff else []
    said.append(f"{len(plan)} hashes of code and set-up compared with {LIST.name}, at the first and at the last piece")
    for i in range(n):
        x, p = F / f"cam{k}_{i}.index.json", F / f"cam{k}_{i}.places"
        if not (x.is_file() and p.is_file()): bad.append(f"piece {i} is not there"); continue
        I = [r for r in json.load(open(x)) if r]; rec = list(dict.fromkeys(r["recording"] for r in I)); f = [int(r["frame"]) for r in I]; d = pickle.load(open(p, "rb")); used += rec; D += d; scans += len(I)
        if rec != chosen(C, f"directions:{i}"): bad.append(f"piece {i}: other recordings than choose.py names")
        if f != list(range(FIRST + EACH * i, FIRST + EACH * i + len(f))) or len(f) > EACH: bad.append(f"piece {i}: frame numbers out of order")
        where = {a: r["recording"] for a, r in zip(f, I)}; lost = [q[:2] for q in d if where.get(q[0]) is None or where.get(q[0]) != where.get(q[1])]; bad += [f"piece {i}: {len(lost)} drivers outside its recordings"] if lost else []; per.append(collections.Counter(where.get(q[0]) for q in d))
    if sorted(used) != sorted(want): bad.append(f"{len(used)} recordings used, {len(set(used))} different, {len(want)} planned")
    if inside := test & set(used): bad.append(f"recordings of the test: {sorted(inside)}")
    m = F / f"cam{k}.pkl"; M = pickle.load(open(m, "rb")) if m.is_file() else bad.append("the map is not there")
    if M is not None and M != D: bad.append(f"the map holds {len(M)} drivers, the pieces {len(D)}, or others")
    c = collections.Counter(); [c.update(x) for x in per]; none = [r for r in used if not c[r]]; said += [f"{len(set(used))} recordings in {len(per)} pieces, {scans} scans, {len(test & set(used))} of them in the test", f"{len(D)} drivers, {sum(len(d[2]) for d in D)} places; drivers per piece: {', '.join(str(sum(x.values())) for x in per)}", f"recordings without a driver: {len(none)}" + (f" ({', '.join(none)})" if none else "")]
    return bad, said


if __name__ == "__main__":
    k, work, *more = sys.argv[1:]; F = pathlib.Path(more[0] if more else tempfile.mkdtemp(prefix="directions_"))
    if not more:
        t = subprocess.run(["ssh", "-o", "BatchMode=yes", "jetson", f"cd ~/data/resolve-work/directions && tar cf - inputs_cam{k} $(ls | grep -E '^cam{k}(_[0-9]+\\.(index\\.json|places)|\\.pkl)$')"], capture_output=True); subprocess.run(["tar", "xf", "-"], input=t.stdout, cwd=F, check=True)
    bad, said = check(int(k), json.load(open(pathlib.Path(work) / "catalogue.json")), F); print(f"camera {k}, files in {F}", *(f"  {s}" for s in said), *(f"  WRONG: {b}" for b in bad), "  everything as planned" if not bad else f"  {len(bad)} things are wrong", sep="\n"); raise SystemExit(bool(bad))

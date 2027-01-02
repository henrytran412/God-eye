"""The freeze of the one-time test and of both final versions. One command on the laptop, in the repository. It freezes nothing by itself.

  python freeze.py [COMMIT] [--out FOLDER]          COMMIT: what would be frozen, origin/main if left out

It copies the program of COMMIT into a NEW folder on the Jetson (exp/freeze_<time>_<commit>), adds the files that are not in git, and writes
FROZEN.sha256 there with one_time.sh itself. It prints every file with its SHA-256 and says what is still missing. FOLDER on the laptop (a new one
by default) gets REPORT.md, FROZEN.sha256 and PROTOCOL_filled.md: a copy of the protocol with our blanks filled in. The user's blanks stay open.
No box, no score, no label. Nothing that exists is changed: no branch, no protocol, no approval, no marker.

Every line of the list must be a file of COMMIT, byte for byte, or stand in inputs.sha256: the 17 things git does not hold (maps, calibrations,
weights, container), with the hashes of the rehearsal of 1 January 2027. The code around ours is worked out anew and compared with around.txt.
"""
import argparse
import datetime
import hashlib
import io
import json
import pathlib
import re
import subprocess
import sys
import tarfile
import tempfile

HERE = pathlib.Path(__file__).resolve().parent; ROOT = HERE.parents[3]; sys.path.insert(0, str(HERE.parents[1]))
from freeze_form import report

J = "jetson_patches"; G = "/home/sjsujetson/godeye"; TEST = f"{G}/out/one_time"; NOTE = "results_jetson/teacher/HELDOUT_PROTOCOL.md"
PARTS = ("align_lidars.py", "north_points.py", "evaluate", "evaluate_checked", f"{J}/eval_repair.py", f"{J}/bootstrap_ci.py", f"{J}/final", f"{J}/lidar_det", f"{J}/one_time", f"{J}/second_camera")
V12 = r"lidar_det/live_closer\.|one_time/live12|final/(live_step\.py|boxfit\.c|fusefit_fast\.py)"
V11 = r"final/(?!final\.sh|live_|yolo_trt|propose_fast)|eval_repair\.py|lidar_det/(detect|pointpillars|refit)\.py|one_time/v11\.sh"          # refit.py, geom.py and some more are version 12's too
BLANKS = (("FROZEN", "frozen", "a list without a gap"), ("LIVE_ROW", None, "the user, yes or no"), ("WAIT_ROW", None, "the user, yes or no"), ("BRIGHT_ROW", None, "the user, yes or no"), ("CLAIMS", "as above", ""), ("DATE_OF_YES", None, "the user"))

# on the Jetson. $1: the new folder, $2: a program folder that has the inputs. The container only reads: its files stay in its own /tmp
BOARD = r'''set -euo pipefail; F=$1; S=$2; G=/home/sjsujetson/godeye; cd "$F"
grep -oE '  \./.*' jetson_patches/one_time/inputs.sha256 | cut -c3- | while read -r f; do [ ! -e "$S/$f" ] || { mkdir -p "$(dirname "$f")"; cp "$S/$f" "$f"; }; done
bash jetson_patches/one_time/one_time.sh --frozen > jetson_patches/one_time/FROZEN.sha256
echo "== list"; cat jetson_patches/one_time/FROZEN.sha256
echo "== around"; IMAGE=$(docker image inspect --format '{{.Id}}' cmpelkk/jetson-llm:latest)
"$G/dock.sh" "export PYTHONDONTWRITEBYTECODE=1 IMAGE=$IMAGE PTQ=$G/ptq_dair_calibrated.pth YOLO=$G/weights/yolo11m.pt PILLARS=$G/exp/t4/pointpillars.pth
echo '{\"root\": \"/home/sjsujetson/data/tumtraf-dair\", \"north\": \"$G/exp/t1/north4\", \"road\": \"$F/jetson_patches/final/inputs/road_s03b.pkl\", \"background\": \"own\", \"frames\": [564, 565], \"picture\": [1920, 1200]}' > /tmp/one.json
python3 -W ignore $F/jetson_patches/final/site_setup.py /tmp/one.json /tmp/w > /tmp/log 2>&1 && grep '  around/' /tmp/w/MANIFEST.txt || tail -3 /tmp/log" | grep -E '  around/|Error|refused' || true
echo "== runs"; cd "$G/out/one_time"; for a in disguised/attempt_*; do echo "$(sha256sum < "$a/FROZEN.sha256" | cut -c1-64) $(tail -1 "$a/RUN.status" | cut -d'|' -f2) $a"; done
for m in disguised test; do [ ! -e "$m/SCORING_STARTED" ] || echo "MARKER $m"; done
echo "== last"; a=$(ls -d disguised/attempt_* | sort -V | tail -1); cat "$a/FROZEN.sha256"
'''


def names(text):
    return {n: h for h, n in (l.split("  ", 1) for l in text.splitlines() if re.match(r"[0-9a-f]{64}  ", l))}


def group(n):
    if n == "container image": return "container"
    if n.startswith("around/"): return "around ours"
    if re.search(r"\.(pth|pt)$", n): return "weights"
    if re.search(r"(road\w*|places|bg)\.pkl$", n): return "maps"
    if n.startswith("./evaluate"): return "evaluator"
    if re.search(r"/inputs/|source_score\.json|calib_south2|north_to_south|reference_s03|frame_index\.json", n): return "set-up"
    return "code, version 12" if re.search(V12, n) else "code, version 11" if re.search(V11, n) else "code, the test and its other rows" if re.search(r"one_time/|second_camera/|lidar_det/(combine|add_camera)\.py|^\./\w+\.py$|bootstrap_ci|final/final\.sh", n) else "code, in the folder but not used"


def fill(text, value):
    """Our blanks filled in, the user's left open: (text, [(line, value or None, what it waits for)])"""
    out = []
    for k, v, w in BLANKS:
        v = value if v == "frozen" else v; line = re.search(rf"^ *{k} *= ____+.*$", text, re.M)
        if not line: out.append((k, None, "nothing, the protocol has no such blank")); continue
        out.append((k, v, w)); text = text.replace(line[0], re.sub("____+", v, line[0])) if v else text
    return text, out


def main():
    a = argparse.ArgumentParser(); a.add_argument("commit", nargs="?", default="origin/main"); a.add_argument("--main", default="origin/main", help="for a trial: another commit in the place of main"); a.add_argument("--out"); a.add_argument("--inputs", default=f"{G}/exp/one_time_v11", help="a program folder on the Jetson that has the files git does not hold"); a = a.parse_args()
    raw = lambda *c, **k: subprocess.run(c, cwd=ROOT, capture_output=True, **k); git = lambda *c: raw("git", *c).stdout.decode().strip(); inside = lambda x, y: raw("git", "merge-base", "--is-ancestor", x, y).returncode == 0
    raw("git", "fetch", "-q", "origin"); commit = git("rev-parse", "--verify", a.commit + "^{commit}") or sys.exit(f"no commit {a.commit}"); out = pathlib.Path(a.out or tempfile.mkdtemp(prefix="freeze_one_time_")); out.mkdir(parents=True, exist_ok=True)
    # --- the program of this commit into a new folder on the Jetson, unchanged: no line ends of Windows
    there = set(git("ls-tree", "-r", "--name-only", commit, "code/edge").splitlines()); tar = raw("git", "-c", "core.autocrlf=false", "archive", commit, *(f"code/edge/{p}" for p in PARTS)); tar.returncode and sys.exit(tar.stderr.decode())
    with tarfile.open(fileobj=io.BytesIO(tar.stdout)) as t: mine = {"./" + m.name[len("code/edge/"):]: hashlib.sha256(t.extractfile(m).read()).hexdigest() for m in t if m.isfile()}
    if not {f"./{J}/one_time/{n}" for n in ("inputs.sha256", "around.txt", "one_time.sh")} <= set(mine): sys.exit(f"{a.commit} does not hold the program of the one-time test")
    F = f"{G}/exp/freeze_{datetime.datetime.now():%m%d_%H%M%S}_{commit[:7]}"; ssh = ["ssh", "-o", "BatchMode=yes", "jetson"]
    r = raw(*ssh, f"mkdir {F} && tar -x -C {F} --strip-components=2", input=tar.stdout); r.returncode and sys.exit(r.stderr.decode())
    r = raw(*ssh, f"bash -s {F} {a.inputs}", input=BOARD.encode()); r.returncode and sys.exit((r.stdout + r.stderr).decode()[-2000:])
    _, text, near, runs, last = re.split(r"== (?:list|around|runs|last)\n", r.stdout.decode()); have, near, last = names(text), names(near), names(last); frozen = hashlib.sha256(text.encode()).hexdigest()
    # --- what stands in the way of the freeze
    show = lambda c, f: raw("git", "show", f"{c}:{f}").stdout.decode(); known = names(show(commit, f"code/edge/{J}/one_time/inputs.sha256")); listed = names(show(commit, f"code/edge/{J}/one_time/around.txt")); missing, later = [], []
    if "MARKER test" in runs: missing.append("STOP: the marker of the real test is there, so the test has started or is over. Nothing may be frozen any more")
    for n in sorted({**mine, **known}):
        if n not in have: missing.append(f"{n}: not on the Jetson")
    for n, h in have.items():
        if h != {**mine, **known}.get(n): missing.append(f"{n}: " + ("not the one of the commit" if n in mine else "another hash than in inputs.sha256" if n in known else "neither in git nor in inputs.sha256"))
    missing += [f"{n}: the code around ours is not the one of around.txt" for n in sorted({**near, **listed}) if near.get(n) != listed.get(n)]
    if not inside(commit, a.main): missing.append("this commit is not in main yet")
    source = next((c for c in (a.main, commit, "origin/protocol-v11") if re.search(r"^ *FROZEN *= ____", show(c, NOTE), re.M)), commit); pulls = json.loads(raw("gh", "pr", "list", "--state", "open", "--limit", "100", "--json", "number,title,headRefOid").stdout.decode() or "[]")
    missing += [f"pull request #{p['number']} is part of this and not merged yet: {p['title']}" for p in sorted(pulls, key=lambda p: p["number"]) if (inside(p["headRefOid"], commit) or inside(p["headRefOid"], source)) and not inside(p["headRefOid"], a.main)]
    if source != a.main: missing.append(f"the protocol with the blanks is not in main yet, the copy is made from {source}")
    # --- after the freeze
    done = [l.split()[2] for l in runs.splitlines() if l.startswith(frozen + " DONE")]; new = sorted(n for n in have if have[n] != last.get(n)); gone = sorted(set(last) - set(have))
    if not done:
        later.append("the last rehearsal, with exactly this list" + (f". Since the newest rehearsal {len(new)} files are new or changed: {', '.join(n.split(J + '/')[-1] for n in new)}" if new else "") + (f". Gone: {', '.join(gone)}" if gone else ""))
        if "MARKER disguised" in runs: later.append(f"before that rehearsal: the marker of the newest one has to be moved into its own folder, with a yes ({TEST}/disguised/SCORING_STARTED). Never the one of the real test")
    protocol, blanks = fill(show(source, NOTE), frozen if not any(n in m for m in missing for n in ("./", "/home", "container image")) else None); later += ["the user's four blanks: LIVE_ROW, WAIT_ROW, BRIGHT_ROW, DATE_OF_YES", "APPROVED, the SHA-256 of the filled protocol"]
    R, bad = report("the one-time test (frames 0-539), with version 11 and version 12", f"{commit} ({a.commit})", [(group(n), n, h) for n, h in have.items()] + [("around ours", n, h) for n, h in near.items()], blanks, missing, later); R += f"\nFROZEN.sha256: {len(have)} lines, SHA-256 {frozen}, in {F}/{J}/one_time\n"
    (out / "REPORT.md").write_bytes(R.encode()); (out / "FROZEN.sha256").write_bytes(text.encode()); (out / "PROTOCOL_filled.md").write_bytes(protocol.encode()); sys.stdout.reconfigure(encoding="utf-8"); print(R + f"Written to {out}"); return bad


if __name__ == "__main__":
    if sys.argv[1:] == ["test"]:
        t, b = fill("    FROZEN        = ________   (x)\n    CLAIMS   = ________   (as above. y)\n    LIVE_ROW      = ________   (z)\n", "ab"); assert "FROZEN        = ab   (x)" in t and "CLAIMS   = as above   (as" in t and t.count("________") == 1 and b[0][1] == "ab" and b[1][1] is None and fill("FROZEN = ____", None)[0] == "FROZEN = ____"
        g = lambda n: group(f"./{J}/{n}"); assert [g(n) for n in ("final/geom.py", "lidar_det/live_closer.py", "final/boxfit.c", "one_time/one_time.sh", "one_time/live_maps/bg.pkl", "final/inputs/calib_A.json", "final/inputs/road_s03b.pkl", "final/live_time.py")] == ["code, version 11", "code, version 12", "code, version 12", "code, the test and its other rows", "maps", "set-up", "maps", "code, in the folder but not used"]; print("freeze.py ok")
    else: raise SystemExit(main())

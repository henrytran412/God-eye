"""Dry run of the freeze for RESOLVE. One command, and it changes nothing: no file of the repository, none on the board, no approval.

  python freeze.py [--out FOLDER] [--code exp/resolve_v11] [--folder resolve-work/trial_cam4/data]        from the repository, on the laptop

It prints one report: every file that would be frozen with its SHA-256, the blanks of PROTOCOL.md with what goes in, and what is still missing.
FOLDER (a new one by default) gets REPORT.md, FROZEN.sha256 as it would be, and PROTOCOL_filled.md, a copy. The last line says whether the freeze can
be made, exit code 0 or 1. What comes after the freeze and before the test stands apart and does not count there. --code: the code on the board, below ~/godeye. --folder: any folder of convert.py below ~/data, one frame of it is enough
to look at the code around ours.

The list of files is that of one_run.py, so it cannot differ from the real one. What only a person can fill always stays open.
"""
import argparse
import collections
import datetime
import hashlib
import json
import pathlib
import re
import subprocess
import sys
import tempfile

HERE = pathlib.Path(__file__).resolve().parent; ROOT = HERE.parents[2]; PROTOCOL = ROOT / "results_jetson/resolve/PROTOCOL.md"
KNOWN = ROOT / "results_jetson/resolve/DIRECTIONS.sha256", ROOT / "results_jetson/teacher/version11_manifest.txt"          # hashes of the files that are not in git, written down before
GROUPS = ("code", "evaluator", "set-up", "maps", "weights", "container", "around ours", "labels, size only")
BLANKS = (("- Commit: ____", "commit", ""), ("Name of the frozen version: ____", "version", ""), ("- SHA-256 of `FROZEN.sha256`: ____", "frozen", "the files that are missing in the list"),
          ("the hashes of all box files: ____", None, "the boxes of both cameras, made with the frozen code (about 27 hours on the board), and `one_run.py check`"), ("Committed as: ____", None, "the commit of PREDICTIONS.sha256"), ("- The user's yes, date: ____", None, "the user"))


def group(n):
    """The group of one name of the frozen list"""
    return ("evaluator" if re.match(r"code/evaluate(_checked)?/", n) else "code" if n.startswith("code/") else "maps" if n.startswith("set-up/") and n.endswith((".pkl", ".npz")) else "set-up" if n.startswith("set-up/")
            else "weights" if n.startswith("weights/") else "container" if n == "around/container image" else "around ours" if n.startswith("around/") else "labels, size only")


def report(place, commit, files, blanks, missing, later):
    """The same form for both tests: (text, number of missing things). files: [(group, name, hash or None)], blanks: [(line, what goes in, or "open: ...")],
    missing: what stands in the way of the freeze, later: what comes after it and before the test"""
    G = collections.defaultdict(list); [G[g].append((n, h)) for g, n, h in files]; L = [f"# Freeze of {place}: DRY RUN, nothing is frozen", "", f"{datetime.datetime.now():%d %B %Y, %H:%M}. Commit {commit}.", "", "| Group | Files | Missing | One hash for the group |", "|---|---:|---:|---|"]
    for g, F in G.items(): gone = sum(h is None for _, h in F); L.append(f"| {g} | {len(F)} | {gone} | {'' if gone else hashlib.sha256(''.join(f'{h}  {n}' + chr(10) for n, h in F).encode()).hexdigest()} |")
    L += ["", "## Blanks of the protocol", "", "| Blank | Goes in |", "|---|---|"] + [f"| {b} | {v} |" for b, v in blanks] + ["", "## Still missing before the freeze", ""] + ([f"- {m}" for m in missing] or ["Nothing."]) + ["", "## After the freeze, before the test", ""] + [f"- {m}" for m in later]
    L += ["", "## The list", "", "```"] + [f"{h or 'MISSING'.ljust(64)}  {n}" for F in G.values() for n, h in F] + ["```", "", f"READY TO FREEZE: {'no, ' + str(len(missing)) + ' things are missing' if missing else 'yes'}"]; return "\n".join(L) + "\n", len(missing)


def facts(root, data):
    """On the board, in the container: the hashes of everything, and the code around ours as it is now. JSON, nothing is written outside a temporary folder"""
    import os
    import one_run as O
    from card import sha
    from data import at
    D = at(root); F = [(sha(p) if p.is_file() else None, n) for p, n in O.to_freeze(D)]; size = (D.root / "HSQJN_3.json").stat().st_size; t = pathlib.Path(tempfile.mkdtemp()); s = json.load(open(pathlib.Path(data) / "site.json")); s.update(root=data, frames=[s["frames"][0], s["frames"][0] + 1]); (t / "one.json").write_text(json.dumps(s))
    env = {**os.environ, **{k: next(w for w in O.WEIGHTS if x in w) for k, x in (("PTQ", "ptq"), ("YOLO", "yolo"), ("PILLARS", "pointpillars"))}}; r = subprocess.run([sys.executable, "-W", "ignore", str(O.EDGE / "jetson_patches/final/site_setup.py"), str(t / "one.json"), str(t / "w")], env=env, capture_output=True, text=True)
    near = {n: h for n, h in O.names((t / "w/MANIFEST.txt").read_text()).items() if n.startswith("around/")} if r.returncode == 0 else r.stderr[-300:]
    print("FACTS " + json.dumps(dict(files=F, size=size, near=near, listed=O.names((O.EDGE / "jetson_patches/one_time/around.txt").read_text()), commit=(O.EDGE / "COMMIT").read_text().strip())))


def main():
    a = argparse.ArgumentParser(); a.add_argument("--out"); a.add_argument("--code", default="exp/resolve_v11"); a.add_argument("--folder", default="resolve-work/trial_cam4/data"); a = a.parse_args(); out = pathlib.Path(a.out or tempfile.mkdtemp(prefix="freeze_resolve_")); out.mkdir(parents=True, exist_ok=True); missing = []
    sh = lambda *c: subprocess.run(c, cwd=ROOT, capture_output=True, text=True, encoding="utf-8").stdout.strip(); git = lambda *c: sh("git", *c); head = git("rev-parse", "HEAD"); J = "/home/sjsujetson"; X = f"{J}/godeye/{a.code}/resolve"
    cmd = f"IMAGE=$(docker image inspect --format '{{{{.Id}}}}' cmpelkk/jetson-llm:latest); {J}/godeye/dock.sh \"export IMAGE=$IMAGE RESOLVE_WORK={J}/data/resolve-work PYTHONDONTWRITEBYTECODE=1; cd {X}; python3 freeze.py facts {J}/data/RESOLVE {J}/data/{a.folder}\""
    r = subprocess.run(["ssh", "-o", "BatchMode=yes", "jetson", cmd], capture_output=True, text=True, encoding="utf-8", errors="replace"); f = next((l for l in r.stdout.splitlines() if l.startswith("FACTS ")), None) or sys.exit(f"the board gave no list:\n{(r.stdout + r.stderr)[-1500:]}"); f = json.loads(f[6:]); F = [(n, h) for h, n in f["files"]]
    # --- is the board's code that of this commit?
    mine = {"code/" + n[len("code/edge/"):]: hashlib.sha256(subprocess.run(["git", "show", f"HEAD:{n}"], cwd=ROOT, capture_output=True).stdout).hexdigest() for n in git("ls-tree", "-r", "--name-only", "HEAD", "code/edge").splitlines()}; board = {n: h for n, h in F if n.startswith("code/")}
    other = sorted(n for n in board if n in mine and mine[n] != board[n]); dirs = {n.rsplit("/", 1)[0] for n in board}; gone = sorted(n for n in mine if n.rsplit("/", 1)[0] in dirs and n not in board and not n.endswith(".md") and not n.startswith("code/jetson_patches/one_time/") and n.count("/") > 1 and (n.rsplit("/", 1)[0] != "code/jetson_patches" or n.endswith("eval_repair.py")))
    missing += [f"{n}: not there" for n, h in F if h is None] + [f"{n}: the board has another version than commit {head[:7]}" for n in other] + [f"{n}: in the commit, but not on the board" for n in gone]
    known = {("weights/" + n[13:] if n.startswith("code/weights/") else "code/" + n[10:] if n.startswith("code/edge/") else n): h for p in reversed(KNOWN) for h, n in (l.split(None, 1) for l in p.read_text(encoding="utf-8").splitlines() if l.strip())}; same = dict(known, **{"code/jetson_patches/lidar_det/pointpillars.pth": known.get("weights/pointpillars.pth")}); out_of_git = {n: h for n, h in F if h and n not in mine}
    missing += [f"{n}: another file than the one whose hash was written down before ({', '.join(p.name for p in KNOWN)})" for n, h in out_of_git.items() if same.get(n) not in (None, h)]; new = sorted(n for n in out_of_git if same.get(n) is None)
    if f["commit"] != head: missing.append(f"the board's code names commit {f['commit'][:7]}, this one is {head[:7]}")
    near = f["near"]
    if isinstance(near, str): missing.append(f"the code around ours could not be looked at: {near}"); near = {}
    missing += [f"{n}: not the one of around.txt" for n in sorted({**near, **f["listed"]}) if near.get(n) != f["listed"].get(n)]
    # --- is the repository ready?
    if d := [n for n in git("diff", "HEAD", "--numstat").splitlines()] + git("ls-files", "--others", "--exclude-standard").splitlines(): missing.append(f"changes that are not committed: {', '.join(n.split(chr(9))[-1] for n in d)}")
    if git("rev-parse", "origin/main") != head: missing.append(f"this is branch {git('rev-parse', '--abbrev-ref', 'HEAD')}, the freeze is made on main")
    for p in json.loads(sh("gh", "pr", "list", "--state", "open", "--limit", "100", "--json", "number,title,headRefOid") or "[]"):
        if subprocess.run(["git", "merge-base", "--is-ancestor", p["headRefOid"], "HEAD"], cwd=ROOT, capture_output=True).returncode == 0: missing.append(f"pull request #{p['number']} is a part of this code and not merged yet ({p['title']})")
    # --- the list, the blanks, the copy of the protocol
    there = all(h for _, h in F); text = "".join(f"{h or 'MISSING'.ljust(64)}  {n}\n" for n, h in F) + f"{f['size']:064d}  labels, only the size of the file\n"; (out / "FROZEN.sha256").write_bytes(text.encode()); P = PROTOCOL.read_text(encoding="utf-8")
    value = dict(commit=head, version=(re.search(r"Name of the frozen version: ____ \(candidate[^:]*: ([^)]*)\)", P) or [0, None])[1], frozen=hashlib.sha256(text.encode()).hexdigest() if there else None); blanks = [(b, value.get(k), w) for b, k, w in BLANKS]
    shown, later = [], ["the set-up is rebuilt from the raw files with the frozen code (protocol, section 8), and its hashes are compared with the groups set-up and maps: every difference is named"]
    for b, v, w in blanks:
        name = b.replace("____", "").strip(" -:"); shown.append((name, v or f"open: {w}"))
        if P.count(b) != 1: missing.append(f"the protocol has no blank '{b}' any more, look at freeze.py")
        elif v: P = P.replace(b, b.replace("____", f"`{v}`" if len(v) > 20 else v))
        elif b != BLANKS[2][0]: later.append(f"blank '{name}': {w}")
    later += ["one_run.py check, then PROTOCOL.md without blanks and its SHA-256 in APPROVED, by the user's yes", "one_run.py score, once"]
    if (n := P.count("____")) != sum(not v for _, v, _ in blanks): missing.append(f"{n} blanks are left in the protocol, not as many as freeze.py knows")
    files = sorted(((group(n), n, h) for n, h in F + sorted(near.items()) + [("labels, only the size of the file", f"{f['size']:064d}")]), key=lambda x: (GROUPS.index(x[0]), x[1])); (out / "PROTOCOL_filled.md").write_bytes(P.encode()); R, _ = report("RESOLVE", head, files, shown, missing, later)
    R = R.replace("## The list\n", f"## Not in git\n\n{len(out_of_git)} files of the list are not in git. {len(out_of_git) - len(new)} are the ones whose hash was written down before. Seen here for the first time: {', '.join(new) or 'none'}.\n\n## The list\n")
    (out / "REPORT.md").write_bytes(R.encode()); sys.stdout.reconfigure(encoding="utf-8"); print(R + f"written to {out}"); return 1 if missing else 0


if __name__ == "__main__":
    if sys.argv[1:2] == ["facts"]: facts(*sys.argv[2:])
    else: raise SystemExit(main())

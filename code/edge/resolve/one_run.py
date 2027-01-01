"""The one scored run at RESOLVE, from finished boxes to the result, for both cameras at once (PROTOCOL.md, section 8). Three steps:

  python one_run.py <RESOLVE folder> <run folder> frozen      the list for RUN/FROZEN.sha256: code, scorer, set-up files, weights. Runs nothing
  python one_run.py <RESOLVE folder> <run folder> check       everything that can go wrong without a label. Writes RUN/PREDICTIONS.sha256, to be committed
  python one_run.py <RESOLVE folder> <run folder> score       checks it all again, sets the marker, and only then reads the labels

The run folder holds cam4/ and cam2/, each with data/ (site.json, frame_index.json and files.sha256 of convert.py) and the seven box files with their cards
(card.py), and for the last step PROTOCOL.md without blanks. Both lists' SHA-256 stand in it, and its own stands in APPROVED.
SCORING_STARTED is the marker. It names the hash list, and from then on no other boxes are accepted. All tables are made before the first
number is drawn, and nothing of the result is shown before all of it is there. Every finished part is a file of its own, whole or not at all:
after a power cut or a crash the same command goes on. If the scoring itself must be repaired, `score --repaired` needs REPAIR.md (what, and
which second agent and user agreed) and allows changes to the scorer only. Then everything is worked out again from the same boxes. RUN.log has a line
with the hash of every finished table and part. What was finished before the repair is kept and compared, and what is no longer there is named. The
result always says whether there was a repair. Once it is printed, nothing may be repaired.
"""
import hashlib
import json
import os
import pathlib
import pickle
import re
import subprocess
import sys
import time
import warnings
from concurrent.futures import ProcessPoolExecutor

import numpy as np

import score as S
from card import sha
from choose import chosen
from data import at, stamp

EDGE = pathlib.Path(__file__).resolve().parents[1]; CAMERAS = (4, 2); DRAWS = 10000
G = "/home/sjsujetson/godeye"; WEIGHTS = os.environ.get("WEIGHTS", f"{G}/ptq_dair_calibrated.pth {G}/weights/yolo11m.pt {G}/exp/t4/pointpillars.pth").split()
CODE = ("resolve/*", "evaluate/*.py", "evaluate_checked/*.py", "jetson_patches/final/*", "jetson_patches/final/inputs/*", "jetson_patches/lidar_det/*", "jetson_patches/eval_repair.py", "jetson_patches/one_time/around.txt")
SETUP = lambda k: ("calibration.json", "clock.json", "catalogue.json", "brightness.json", f"pipeline_cam{k}/road.pkl", f"pipeline_cam{k}/bg.npz")
SCORER = re.compile(r"code/(resolve/(score|one_run|fast|entry_labels)\.py|evaluate(_checked)?/\w+\.py)")          # what may be repaired after a crash
MADE = ("convert.py", "choose.py", "data.py", "lidars.py")          # the code that writes pictures, points and calibration
NONE = 1 / 3                                       # a system without a car in more than this share of the recordings: stop and ask


def die(*a): raise SystemExit("REFUSED: " + "\n  ".join(a))


def put(path, data):
    """A file that is there whole or not at all, also after a power cut"""
    t = path.with_name(path.name + ".part")
    with open(t, "wb") as f: f.write(data.encode() if isinstance(data, str) else data); f.flush(); os.fsync(f.fileno())
    os.replace(t, path); getattr(os, "sync", lambda: None)()          # Windows has none


def to_freeze(D):
    """[(path, name)]: every file of the frozen list, also those that are not there yet"""
    return sorted([(p, "code/" + p.relative_to(EDGE).as_posix()) for g in CODE for p in EDGE.glob(g) if p.is_file() and p.suffix != ".pyc"] + [(D.work / n, "set-up/" + n) for n in dict.fromkeys(n for k in CAMERAS for n in (*SETUP(k), f"directions/cam{k}.pkl"))] + [(pathlib.Path(w), "weights/" + pathlib.Path(w).name) for w in WEIGHTS], key=lambda x: x[1])


def frozen(D):
    F = to_freeze(D)
    if gone := [n for p, n in F if not p.is_file()]: die("not there:", *gone)
    return "".join(f"{sha(p)}  {n}\n" for p, n in F) + f"{(D.root / 'HSQJN_3.json').stat().st_size:064d}  labels, only the size of the file\n"


def names(text): return {l[66:]: l[:64] for l in text.splitlines()}


def wanted(k, F, data):
    """What camera k's boxes must have been made with, {name: hash}: the files named by site.sh, those named by ours.sh, and what final_both.sh itself
    writes down in every recording (the code, maps and weights in its work folder, and the code around ours). F: the frozen list."""
    code = {"/".join(n.split("/")[-2:]): h for n, h in F.items() if n.startswith("code/")}; W = {n: h for n, h in F.items() if n.startswith("weights/")}; site = json.load(open(data / "site.json")); road, way = F[f"set-up/pipeline_cam{k}/road.pkl"], F[f"set-up/directions/cam{k}.pkl"]
    pick = lambda *ends: {n: h for n, h in code.items() if any(n.startswith(a) and n.endswith(b) for a, b in ends)}; both = {"data/site.json": sha(data / "site.json"), "data/frame_index.json": sha(data / "frame_index.json"), "data/road.pkl": road, **pick(("final/", ".py"), ("lidar_det/", ".py"), ("jetson_patches/eval_repair.py", ""), ("resolve/same_inputs.sh", ""))}
    other = {**both, **pick(("resolve/resolve.yaml", ""), ("resolve/as_shipped.py", ""), ("resolve/infos.py", ""), ("resolve/site.sh", "")), **{n: h for n, h in W.items() if "yolo" not in n}}
    ours = {**both, **pick(("final/", ".sh"), ("final/RANK", ""), ("inputs/", ""), ("lidar_det/", ".json"), ("resolve/ours.sh", "")), **W, "data/bg.pkl": site.get("maps", {}).get("bg.pkl"), f"directions/cam{k}.pkl": way}
    around = names((EDGE / "jetson_patches/one_time/around.txt").read_text()); own = lambda n: "code/" + n.split("/", 1)[1]
    used = {**{own(n): h for n, h in pick(("final/", ".py"), ("final/RANK", "")).items()}, "code/eval_repair.py": code["jetson_patches/eval_repair.py"], **{f"code/{n}": code[f"lidar_det/{n}"] for n in ("detect.py", "pointpillars.py", "refit.py")}, **{f"code/inputs/{n}": code[f"inputs/{n}"] for n in ("size_virtuallidar.json", "clip_virtuallidar.json")},
            "code/inputs/source_score.json": code["lidar_det/source_score.json"], "code/inputs/road_s03b.pkl": road, "code/inputs/places.pkl": way, "code/inputs/background.pkl": ours["data/bg.pkl"], **{f"code/{n}": h for n, h in W.items()}, **around}
    return {n: (ours, used) if n == "ours" else (other, around) for n in S.NAMES}


def unlike(have, want):
    """How two {name: hash} differ, in words"""
    return [f"{t}: {', '.join(v[:6])}{' and more' if len(v) > 6 else ''}" for t, v in (("missing", sorted(want.keys() - have.keys())), ("not expected", sorted(have.keys() - want.keys())), ("another file", sorted(n for n in want.keys() & have.keys() if want[n] != have[n]))) if v]


def rows(path):
    """[(frame, boxes, scores, classes)] as they stand in the file, broken numbers included"""
    from evaluate import records
    get = lambda v: v.tolist() if hasattr(v, "tolist") else v()
    with open(path, "rb") as f: R = records.LazyPredictions(f).load()
    return [(q["metas"]["token"].rsplit("/", 1)[-1][:6], np.array([b[:7] for b in get(q["boxes_3d"].tensor)], float).reshape(-1, 7), np.array(get(q["scores_3d"]), float), np.array(get(q["labels_3d"]))) for q in R]


def camera(D, C, run, k, F, bad, ask):
    """One camera's folder, without a label: (Site, {system: boxes}, files for the hash list). F: the frozen list. What is wrong goes
    to bad, what a person must decide to ask."""
    b = run / f"cam{k}"; no = lambda t: bad.append(f"camera {k}: {t}"); files = [b / "data/site.json", b / "data/frame_index.json", b / "data/files.sha256"]
    if gone := [str(p) for p in files + [b / f"{n}.pkl{e}" for n in S.NAMES for e in ("", ".json")] if not p.is_file()]: no("not there: " + ", ".join(gone)); return None
    site = json.load(open(files[0])); now = {n: sha(D.work / n) for n in SETUP(k)}; index = [x for x in json.load(open(files[1])) if x]
    if site.get("camera") != k: no(f"data/ belongs to camera {site.get('camera')}")
    if d := [n for n in now if site.get("setup", {}).get(n) != now[n]]: no(f"data/ was made with another {', '.join(d)} than the one in {D.work}")
    if d := unlike(site.get("code", {}), {n: F.get(f"code/resolve/{n}") for n in MADE}): no(f"data/ was made with other code than the frozen one. {'; '.join(d)}")
    if site.get("files") != sha(files[2]) or names(files[2].read_text()).get("frame_index.json") != sha(files[1]): no("data/files.sha256 is not the list that convert.py wrote, or frame_index.json is another one")
    recs = [x["recording"] for x in index]; order = list(dict.fromkeys(recs)); want = chosen(C, "test"); scans = [(x["recording"], S.scan(x)) for x in index]; t = {r: [stamp(s) for q, s in scans if q == r] for r in order}
    if order != want: no(f"other recordings than the protocol's: missing {sorted(set(want) - set(order))}, too many {sorted(set(order) - set(want))}, order {'differs' if set(order) == set(want) else 'not compared'}")
    if len(set(scans)) != len(scans): no(f"scans that stand twice in the index: {sorted({s for s in scans if scans.count(s) > 1})[:5]}")
    if sum(a != c for a, c in zip(recs, recs[1:])) != len(order) - 1: no("a recording is split or stands twice in the index")
    if len({x["frame"] for x in index}) != len(index): no("a frame number stands twice in the index")
    if fast := [r for r in order if min(np.diff(t[r]), default=1) < .075]: no(f"more than ten scans a second, or out of order: {fast}")
    runs, seen, commits, must = {}, {}, set(), wanted(k, F, b / "data"); role = lambda q: (lambda p: f"weights/{p[-1]}" if f"weights/{p[-1]}" in F else "/".join(p[-2:]))(q.replace("\\", "/").split("/"))
    for n in S.NAMES:
        p = b / f"{n}.pkl"; files += [p, pathlib.Path(f"{p}.json")]; c = json.load(open(files[-1])); h = sha(p); commits.add(c.get("commit")); fit = dict(system=n, camera=k, recordings=order, setup=now, index=sha(b / "data/frame_index.json"), boxes=h)
        if d := [f"{x} ({c.get(x)})" if x in ("system", "camera") else x for x in fit if c.get(x) != fit[x]]: no(f"the card of {n} does not fit: {', '.join(d)}")
        for t, have, want in (("its list of inputs", {role(q): a for a, q in c.get("inputs", [])}, must[n][0]), ("what was really used", c.get("used", {}), must[n][1])):
            if d := unlike(have, want): no(f"{n}, {t} is not the frozen one. {'; '.join(d)}")
        if n == "ours" and c.get("manifests") != len(order): no(f"ours: {c.get('manifests')} recordings on the card, not {len(order)}")
        if h in seen: no(f"{n} and {seen[h]} are the same file")
        seen[h] = n
        try: R = rows(p)
        except Exception as e: no(f"{n} cannot be read: {type(e).__name__}: {e}"); continue
        if [q[0] for q in R] != [x["frame"] for x in index]: no(f"{n} holds other frames than the index"); continue
        if w := [q[0] for q in R if not (np.isfinite(q[1]).all() and np.isfinite(q[2]).all() and (q[1][:, 3:6] > 0).all() and ((q[2] >= 0) & (q[2] <= 1)).all() and len(q[1]) == len(q[2]) == len(q[3]) and np.isin(q[3], range(10)).all())]: no(f"{n}: a broken number, a side of length 0, a confidence outside 0 to 1 or an unknown class in {len(w)} frames, first {w[0]}"); continue
        cars = {r: 0 for r in order}
        for x, q in zip(index, R): cars[x["recording"]] += int((q[3] == 0).sum())
        none = [r for r in order if not cars[r]]; print(f"  camera {k}, {n}: {sum(cars.values()) / len(index):.1f} cars a frame" + (f"; none at all in {len(none)} recordings" if none else ""))
        if not sum(cars.values()): no(f"{n} has no car at all")
        elif len(none) > NONE * len(order): ask.append(f"camera {k}, {n}: no car in {len(none)} of {len(order)} recordings")
        runs[n] = S.stored(p)
    if len(commits) != 1: no(f"box files from different commits: {sorted(map(str, commits))}")
    return S.Site(D.root, b / "data", k), runs, files


def checked(D, C, run):
    """Both cameras, or the end. Returns what camera() returns, the hash list and the commit."""
    F = run / "FROZEN.sha256"; F.is_file() or die(f"no {F.name} in {run}"); bad, ask, F = [], [], names(F.read_text())          # the boxes must come from the frozen code, also after a repair of the scorer
    X = {k: camera(D, C, run, k, F, bad, ask) for k in CAMERAS}
    if bad: die(*bad)
    if ask and not ((run / "GO_ON.md").exists() and (run / "GO_ON.md").read_text().strip()): die(*ask, "The user decides. If this is right: write who agreed, when and why into GO_ON.md")
    commit = {json.load(open(run / f"cam{k}/{n}.pkl.json"))["commit"] for k in CAMERAS for n in S.NAMES}; len(commit) == 1 or die("the two cameras' boxes come from different commits")
    return X, "".join(f"{sha(p)}  {p.relative_to(run).as_posix()}\n" for k in CAMERAS for p in X[k][2]), commit.pop()


def note(run, t, show=True):
    """A line in RUN.log. Whoever finishes a file writes its line at once, so that nobody can put the file away unseen"""
    with open(run / "RUN.log", "a") as f: f.write(f"{time.strftime('%F %T')}|{t}\n")
    if show: print(t, flush=True)


def finish(path, data): put(path, data); note(path.parents[1], f"finished {path.name} {sha(path)}", False)


def draw(job):
    """In a process of its own: one combination's tables to its result file"""
    tables, out, days = job; R, T = pickle.load(open(tables, "rb"))
    with warnings.catch_warnings(record=True) as said: warnings.simplefilter("always"); finish(pathlib.Path(out), json.dumps(S.drawn(R, T, days, DRAWS)))
    return [str(w.message) for w in said]                                # fast.py says here if it had to draw the slow way


def head(D, C, X):
    """What was left out or looked odd, and every recording's numbers: the top of the result"""
    L = []
    for k, (site, _, _) in X.items():
        N = site.notes; say = lambda t, v: L.append(f"- {t}: {len(v)}" + "".join(f"\n  - {' '.join(map(str, x)) if isinstance(x, tuple) else x}" for x in v[:200]))
        L += [f"### Camera {k}: what was left out, and what the labels hold", ""]; say("Label objects that cannot be used, left out (recording, scan, kind, number, reason)", N["unusable"]); say("Scans that stand twice in the label file, both entries used together", N["doubled"])
        say("Vehicles that share their number with another one in the same scan, both count", N["shared"]); say("Entries without a list of labels, treated as missing", N["without_list"]); say("Entries with an empty list: the scan was labelled, and nothing is there", N["empty"]); L.append(f"- Entries of the whole label file that name no scan: {N['nameless']}")
        rule = lambda n: "car" if n in S.CAR else "neither for nor against, pickups count in one of the two ways" if n == "truck" else "neither for nor against" if n in S.NEITHER else "**no rule names it, counts for nobody**" if n not in ("pedestrian", "motorcycle", "bicycle", "motorcyclist", "cyclist") else "counts for nobody"
        L += ["", "| Kind of label | Number | Counts as |", "|---|---:|---|"] + [f"| {n} | {c} | {rule(n)} |" for n, c in N["kinds"].most_common()]
        L += ["", "| Recording | Light | Scans in the recording | With a picture, used | With labels | Labels |", "|---|---|---:|---:|---:|---:|"]; light = {c["name"]: c["light"] for c in C}
        for r in chosen(C, "test"): q = [S.scan(x) for x in site.index if x["recording"] == r]; a = [site.labels[r, s] for s in q if (r, s) in site.labels]; L.append(f"| {r[8:]} | {light[r]} | {len(set(D.names(r, 'ouster128')) & set(D.names(r, 'ouster128b')))} | {len(q)} | {len(a)} | {sum(map(len, a))} |")
        L.append("")
    return L


def far(a, b, p=""):
    """[(where, before, after)]: everything in which two results differ"""
    if isinstance(a, dict) and isinstance(b, dict): return [x for k in {**a, **b} for x in far(a.get(k), b.get(k), f"{p}/{k}")]
    if isinstance(a, list) and isinstance(b, list) and len(a) == len(b): return [x for i, (u, v) in enumerate(zip(a, b)) for x in far(u, v, f"{p}/{i}")]
    return [] if a == b or a != a and b != b else [(p, a, b)]


def history(run, J):
    """Was the scorer repaired? If so, for the top of the result: why, what was finished before, what of it is gone, and every difference. J: the
    jobs of main(). All differences go to DIFFERENCES.txt, the first ones are shown."""
    if not (run / "FROZEN_repaired.sha256").exists(): return ["The scorer was not repaired.", ""]
    where = {p.name: (k, key) for k, key, T, O, _ in J for p in (T, O)}; new = {p.name: p for _, _, T, O, _ in J for p in (T, O)}; old = sorted((p for d in run.glob("before_repair_*") for p in d.iterdir() if p.name in where), key=lambda p: (p.parent.name, list(where).index(p.name)))
    def read(p):
        try:
            if p.suffix == ".json": return json.load(open(p))
            R = pickle.load(open(p, "rb")); return json.loads(json.dumps({n: R[0][n] for n in S.NAMES})) if R else None          # a table without its part: the scores are in it
        except Exception as e: return f"cannot be read: {type(e).__name__}"
    both = {(p.parent.name, p.stem) for p in old if p.suffix == ".json"}; D, main_, same, n = [], [], 0, 0
    for p in old:
        if p.suffix != ".json" and (p.parent.name, p.stem) in both: continue                                     # the finished part holds the same scores and more
        k, key = where[p.name]; a, b = read(p), read(new[p.name]); d = far(a, b); n += 1; same += not d; D += [f"{p.parent.name}, camera {k}, {key}, {q[1:]}: {str(u)[:90]} before, {str(v)[:90]} after" for q, u, v in d]
        if d and key == f"day | {S.MAIN}" and isinstance(a, dict) and isinstance(b, dict): main_ += [f"| {k} | {x} | " + " | ".join(f"{a[x]['ap'][m]:.2f} | {b[x]['ap'][m]:.2f}" for m in S.DECIDE) + " |" for x in S.NAMES]
    there = {sha(p) for d in (*run.glob("before_repair_*"), run / "tables", run / "results") for p in d.iterdir()}; gone = [l for l in (run / "RUN.log").read_text().splitlines() if "|finished " in l and l.rsplit(" ", 1)[1] not in there]
    put(run / "DIFFERENCES.txt", "\n".join(D) + "\n"); L = ["### The scorer was REPAIRED after the labels were opened", "", "What and why, and who agreed (REPAIR.md):", "", *(f"> {l}" for l in (run / "REPAIR.md").read_text(encoding="utf-8").splitlines()), "", *(f"- {l}" for l in (run / "RUN.log").read_text().splitlines() if "|REPAIRED" in l), ""]
    L += [f"Everything was worked out again. Finished before the repair and kept: {n} combinations, {same} of them the same to the last digit. Differences: {len(D)}, all in DIFFERENCES.txt."]
    if main_: L += ["", "| Camera, by day | System | Centre distance before | after | Strict 3D before | after |", "|---|---|---:|---:|---:|---:|", *main_]
    L += ["", *(f"- {d}" for d in D[:20])]; return L + (["", f"**{len(gone)} files that were finished are no longer there, and what was made in their place is not the same:**", *(f"- {l}" for l in gone)] if gone else ["", "Nothing that was finished is missing, or it was made again to the last digit."]) + [""]


def text(res):
    """The result in words and tables. res: {camera: {combination: result}}"""
    w = lambda v: f"{v:.1f}"; L = [f"- Camera {k}, {n}, {how} drawn, {s}: drawn the slow way, because {why}. The numbers are those of the slow way." for k, R in res.items() for n, v in R.items() for how, x in v["slow way"].items() for s, why in x.items()]
    L = ["### How the intervals were drawn", "", *(L or ["No combination needed the slow way."]), ""]
    for k, R in res.items():
        for light in ("day", "dusk and night"):
            key = f"{light} | {S.MAIN}"
            if key not in R: L += [f"## Camera {k}, {light}", "", "No labelled scan.", ""]; continue
            M = R[key]; L += [f"## Camera {k}, {light}" + (": this decides" if (k, light) == (4, "day") else ""), "", "| System | Centre distance | Strict 3D | BEV | Cars found | Cars never found |", "|---|---:|---:|---:|---:|---:|"] + [f"| {n} | {w(M[n]['ap']['centre'])} | {w(M[n]['ap']['3d@0.5'])} | {w(M[n]['ap']['bev@0.5'])} | {w(M[n]['overall']['recall'])} | {M[n]['overall']['never']} of {M[n]['overall']['vehicles']} |" for n in S.NAMES]
            L += ["", "| Comparison | Measure | Change | Recordings drawn | Days drawn | Smallest without one recording | The sign changes in |", "|---|---|---:|---:|---:|---:|---|"]
            for a, b in S.PAIRS:
                for m in S.DECIDE:
                    q, d = (M[f"{a} minus {b}, {g} drawn"][m] for g in ("recordings", "days")); flip = [n.split(" | ", 1)[1] for n in R if n.startswith(light + " |") and R[n] and np.sign(R[n][f"{a} minus {b}, recordings drawn"][m]["change"]) != np.sign(q["change"])]
                    L.append(f"| {a} - {b} | {m} | {q['change']:+.1f} | {q['low']:+.1f} to {q['high']:+.1f} | {d['low']:+.1f} to {d['high']:+.1f} | {q['alone']:+.1f} | {'; '.join(flip) or 'none'} |")
            one = all(v.startswith("shown") for v in M["marks"]["1. ours against the best run of the unchanged detector"].values()); L.append("")
            for n, v in M["marks"].items(): L.append(f"- **{n}:** " + ", ".join(f"{m} {x}" for m, x in v.items()) + (". Not claimed, because mark 1 does not pass" if n.startswith("2.") and not one else ""))
            other = {m: [n for n in S.UNCHANGED if not S.shown(*(M[f"ours minus {n}, {g} drawn"][m] for g in ("recordings", "days")))] for m in S.DECIDE}; L += [f"- Runs of the unchanged detector that ours is not shown to beat: " + ", ".join(f"{m}: {' and '.join(v) or 'none'}" for m, v in other.items()), ""]
    return L


def main(root, run, mode, *more):
    D = at(root); run = pathlib.Path(run).resolve(); C = json.load(open(D.work / "catalogue.json")); light, day = ({c["name"]: c[x] for c in C} for x in ("light", "day")); mark, out, tables, parts = run / "SCORING_STARTED", run / "RESULT.md", run / "tables", run / "results"
    if mode == "frozen": print(frozen(D), end=""); return
    assert mode in ("check", "score") and set(more) <= {"--repaired"} and not (more and mode == "check"), "see the top of this file"; fixed = bool(more)
    log = lambda t: note(run, t)
    if mode == "check":
        if mark.exists(): die("the scoring has started, no boxes are checked in any more")
        X, H, commit = checked(D, C, run); import fast; fast.test(); put(run / "PREDICTIONS.sha256", H); print(f"all {2 * len(S.NAMES)} box files fit, code of commit {commit}. Commit PREDICTIONS.sha256 now, its SHA-256 goes into the protocol:", hashlib.sha256(H.encode()).hexdigest()); return
    # --- what must be there before a label is read
    if out.exists(): die("already scored, see RESULT.md")
    for n in ("PROTOCOL.md", "APPROVED", "FROZEN.sha256", "PREDICTIONS.sha256"): (run / n).is_file() or die(f"no {n} in {run}")
    P = (run / "PROTOCOL.md").read_text(encoding="utf-8"); "____" not in P or die("the protocol still has blanks"); (run / "APPROVED").read_text()[:64] == sha(run / "PROTOCOL.md") or die("APPROVED does not hold this protocol's SHA-256")
    for n in ("FROZEN.sha256", "PREDICTIONS.sha256"): sha(run / n) in P or die(f"the protocol does not hold the SHA-256 of this {n}")
    repaired = run / "FROZEN_repaired.sha256"; old, now = names((repaired if repaired.exists() else run / "FROZEN.sha256").read_text()), frozen(D); new = names(now)
    diff = sorted(n for n in old.keys() | new.keys() if old.get(n) != new.get(n))
    if fixed:
        mark.exists() or die("--repaired is for a crash after the marker"); (run / "REPAIR.md").is_file() and (run / "REPAIR.md").read_text().strip() or die("no REPAIR.md: what was changed, and which second agent and user agreed")
        if no := [n for n in diff if not SCORER.fullmatch(n)]: die("after the marker only the scorer may be repaired, not:", *no)
        kept = run / f"before_repair_{len(list(run.glob('before_repair_*'))) + 1}"; kept.mkdir(); done = [p for d in (tables, parts) if d.exists() for p in sorted(d.iterdir())]; [os.replace(p, kept / p.name) for p in done]          # nothing of the old scorer is used again, and nothing is thrown away
        log(f"REPAIRED, see REPAIR.md. Changed: {' '.join(diff) or 'nothing'}. {len(done)} finished files are kept in {kept.name}. Nothing of them was printed")
        put(repaired, now)                                               # from now on this list counts
    elif diff: die("something differs from the frozen list:", *diff)
    X, H, commit = checked(D, C, run); H == (run / "PREDICTIONS.sha256").read_text() or die("the boxes are not the ones that were hashed"); commit in P or die(f"the boxes come from commit {commit}, and the protocol does not name it"); h = hashlib.sha256(H.encode()).hexdigest()
    # --- the marker: whole and on the disk, or not there. Whoever comes second finds it
    if not mark.exists():
        t = run / f"marker.{os.getpid()}"; put(t, json.dumps(dict(predictions=h, time=time.strftime("%F %T")))); os.link(t, mark); t.unlink(); getattr(os, "sync", lambda: None)(); log("SCORING_STARTED, the labels are read from here on")
    if json.load(open(mark))["predictions"] != h: die("the scoring was started with other boxes")
    os.environ["RESOLVE_LABELS"] = "approved"; tables.mkdir(exist_ok=True); parts.mkdir(exist_ok=True); J = []
    for k, (site, runs, _) in X.items():
        site.read(tuple(chosen(C, "test")))
        for i, (key, args) in enumerate(S.combinations(chosen(C, "test"), light)):
            T, O = tables / f"cam{k}_{i:02d}.pkl", parts / f"cam{k}_{i:02d}.json"; J.append((k, key, T, O, {r: day[r] for r in args["recs"]}))
            if not T.exists(): finish(T, pickle.dumps(S.measured(site, runs, args)))
        site.boxes.clear(); site.inside.clear(); runs.clear()               # room for the draws
    log("all tables are made, now the draws"); todo = [(str(T), str(O), days) for _, _, T, O, days in J if not O.exists()]; put(run / "HEAD.md", "\n".join(head(D, C, X)))
    for j in [j for j in todo if pickle.load(open(j[0], "rb")) is None]: finish(pathlib.Path(j[1]), "null"); todo.remove(j)
    with ProcessPoolExecutor(int(os.environ.get("WORKERS", 2))) as ex:
        for w in sorted({w for said in ex.map(draw, todo) for w in said}): log("warning: " + w)
    res = {k: {key: json.load(open(O)) for q, key, _, O, _ in J if q == k} for k in CAMERAS}; res = {k: {n: v for n, v in R.items() if v} for k, R in res.items()}; put(run / "RESULT.json", json.dumps(res, indent=1))
    put(out, "\n".join(["# RESOLVE, the one scored run", "", f"Boxes: {h}. {DRAWS:,} draws.", "", *history(run, J), *head(D, C, X), *text(res)]) + "\n"); log("DONE"); print(out.read_text(encoding="utf-8"))


if __name__ == "__main__":
    main(*sys.argv[1:])

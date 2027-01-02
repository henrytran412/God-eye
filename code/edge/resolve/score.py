"""The scoring rules of PROTOCOL.md for RESOLVE, with the common evaluator (code/edge/evaluate). The one scored run is started by one_run.py.

Our boxes are written back into the frame the labels follow; labels are never moved. A label or box counts only if it touches
the camera's picture (shipped calibration, the rule of tumtraf_to_dair.py). What cannot be used among the labels is left out and
written down, it never stops the scoring. Until the labels are released only the open recording can be read, and it is never
scored: for it this prints checks, not results.

  python score.py <RESOLVE folder> check <converted folder> <camera>                          on the open recording
"""
import collections
import json
import math
import pathlib
import re
import sys

import numpy as np

from convert import view
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))          # evaluate/
from data import at, stamp
from entry_labels import ENTRY, entries
from lidars import CENTRE

LIMIT = 50.0                                       # metres from the middle of the junction
PICKUP = (7.0, 2.6)                                # a "truck" up to this length and height is a pickup
CAR, TRUCK = {"car", "van"}, {"truck", "bus", "trailer", "construction_vehicle"}
NEITHER = TRUCK | {"golf_cart"}                    # a box on one of these counts neither for nor against
UNCHANGED = ("as_it_comes", "detector_own", "detector", "detector_raw")          # the four runs of the unchanged detector; ours must beat the best
BRIGHT = (("detector_own", "as_it_comes"), ("detector", "detector_raw"))          # brightness matched minus as shipped: own LiDAR (the claim), both (description)
NAMES = ("ours", *UNCHANGED, "lidar_alone", "lidar_alone_raw"); DECIDE = ("centre", "3d@0.5"); PAIRS = (*(("ours", n) for n in NAMES[1:]), *BRIGHT)
MAIN = "cars | 50 m | labels follow ouster128"     # the combination that decides, by day
OWN_FRAME = {1: "ouster128b", 2: "ouster128", 3: "ouster128b", 4: "ouster128"}      # the LiDAR nearest to the vehicles this camera sees
W, H = 1920, 1080


def moved(b, M):
    """Boxes (n, 7) x y z l w h yaw under a nearly level 4x4 motion."""
    b = np.array(b, float).reshape(-1, 7); d = np.c_[np.cos(b[:, 6]), np.sin(b[:, 6]), np.zeros(len(b))] @ M[:3, :3].T
    return np.c_[b[:, :3] @ M[:3, :3].T + M[:3, 3], b[:, 3:6], np.arctan2(d[:, 1], d[:, 0])]


def touches(b, cal):
    """Does the projected box overlap the picture? Corners in front of the camera only."""
    K, R, t = cal; c, s = np.cos(b[6]), np.sin(b[6]); u = np.array([(i, j, k) for i in (1, -1) for j in (1, -1) for k in (1, -1)]) * b[3:6] / 2
    q = (np.c_[u[:, 0] * c - u[:, 1] * s, u[:, 0] * s + u[:, 1] * c, u[:, 2]] + b[:3]) @ R.T + t; q = q[q[:, 2] > .1]
    if not len(q): return False
    uv = q @ K.T; uv = uv[:, :2] / uv[:, 2:]; lo, hi = uv.min(0), uv.max(0); return bool(hi[0] > 0 and hi[1] > 0 and lo[0] < W and lo[1] < H)


def scan(x):
    """Time of an index entry's scan, as the label file writes it"""
    return "-".join(x["source"].rsplit("/", 1)[1].split("_")[:2])


def kind(o): return o["label"].strip().lower().replace(" ", "_")


def trouble(o):
    """Why a label object cannot be used, or None"""
    if not isinstance(o, dict): return "not an object"
    if o.get("drawType") is None: return "no drawType"
    if not isinstance(o.get("label"), str) or not o["label"].strip(): return "no kind"
    p = o.get("points")
    if not isinstance(p, list) or len(p) < 9: return "no box"
    try: p = [float(v) if type(v) in (int, float) else math.nan for v in p[:9]]
    except OverflowError: p = [math.nan]
    if not all(map(math.isfinite, p)): return "a broken number in the box"
    if min(p[6:9]) < .01: return "a side shorter than 1 cm"
    return "no number" if o.get("id") is None else None


class Site:
    """Labels and the way back from the converted frames, for one camera."""
    def __init__(self, root, converted, k):
        self.D, self.k = at(root), k; self.index = [x for x in json.load(open(pathlib.Path(converted) / "frame_index.json")) if x]; self.recs = sorted({x["recording"] for x in self.index}); self.V = view(root, k)
        self.cal = json.load(open(self.D.work / "calibration.json")); self.shipped = {r: self.D.calib(r, k) for r in self.recs}; self.labels = {}
        self.boxes, self.inside = {}, {}            # what touches the picture, and where: asked for in many combinations, worked out once
    def read(self, names):
        """Labels of these recordings. notes says what was left out or looked odd, for the head of the table."""
        nameless = []; N = self.notes = dict(unusable=[], doubled=[], shared=[], without_list=[], empty=[], kinds=collections.Counter()); used = collections.defaultdict(list)
        for f in entries(self.D.root, names, nameless):
            r = next(n for n in names if f"/{n}/" in f["info"]); m = re.search(r"\d{10}-\d{9}", f["info"].rsplit("/", 1)[1])
            if not m: nameless.append(1); continue
            key = r, m.group()
            if not isinstance(f.get("labels"), list): N["without_list"].append(key); continue
            if not f["labels"]: N["empty"].append(key)
            if key in self.labels: N["doubled"].append(key)
            L = self.labels.setdefault(key, [])
            for o in f["labels"]:
                if isinstance(o, dict) and o.get("drawType") not in (None, "box3d"): continue          # the same box drawn in a picture
                why = trouble(o)
                if why: N["unusable"].append((*key, str(o.get("label")) if isinstance(o, dict) else "", str(o.get("id")) if isinstance(o, dict) else "", why)); continue
                me = str(o["id"]).replace("\0", ""); thing = kind(o), tuple(map(float, o["points"][:9]))
                if thing in used[key, me]: continue                                                     # the same object again: once is enough
                used[key, me].append(thing); N["kinds"][thing[0]] += 1
                if len(used[key, me]) > 1: N["shared"].append((*key, me)); o = dict(o, id=f"{me}\0{len(used[key, me])}")          # two vehicles, one number: both count. No label can have such a name
                L.append(o)
        N["nameless"] = len(nameless)

    def back(self, r, frame):
        """4x4 from the converted frame to the shipped fused cloud, as the LiDAR `frame` stands in it."""
        M = np.linalg.inv(self.V @ np.array(self.cal[r]["to_reference"])); return M if frame == "ouster128b" else np.linalg.inv(np.array(self.cal[r]["ouster128"])) @ M

    def counted(self, x, pred, limit=LIMIT, frame=None):
        """The boxes of index entry x that count, in the frame the labels follow: (score, kind, 7 numbers). Needs no label."""
        frame = frame or OWN_FRAME[self.k]; K = self.boxes.setdefault((pred, frame), {})
        if x["frame"] not in K:
            M, cal, out = self.back(x["recording"], frame), self.shipped[x["recording"]], []
            for c, kind, *b in pred(x):
                b = moved([b], M)[0]
                if touches(b, cal): out.append(((float(c), kind, *b.tolist()), float(np.hypot(*(b[:2] - CENTRE)))))
            K[x["frame"]] = out
        return [b for b, far in K[x["frame"]] if not (limit and far > limit)]

    def frames(self, pred, *, limit=LIMIT, pickups=False, frame=None, recs=None):
        """Input of the evaluator. pred(x) gives (score, kind, 7 numbers) rows in the converted frame for index entry x."""
        out, mid = [], np.array([*CENTRE, 0, 0, 0, 0, 0])
        for x in self.index:
            r = x["recording"]
            if recs is not None and r not in recs or (r, scan(x)) not in self.labels: continue
            if (r, scan(x)) not in self.inside:
                L = self.inside[r, scan(x)] = []
                for o in self.labels[r, scan(x)]:
                    p = np.array(o["points"], float); b = np.r_[p[:3], p[6:9], p[5]]
                    if touches(b, self.shipped[r]): L.append((str(o["id"]), kind(o), b))
            objs, ignore = [], []
            for me, what, b in self.inside[r, scan(x)]:
                small = what == "truck" and b[3] <= PICKUP[0] and b[5] <= PICKUP[1]; car = what in CAR or (pickups and small); far = limit and np.hypot(*(b[:2] - CENTRE)) > limit
                row = [me, "car", *(b - mid).tolist()]
                if car and not far: objs.append(row)
                elif car or what in NEITHER: ignore.append(row)
            dets = [[c, d, *(np.array(b) - mid).tolist()] for c, d, *b in self.counted(x, pred, limit, frame)]
            out.append(dict(seq=r, frame=x["frame"], t=stamp(scan(x)), objs=objs, ignore=ignore, north=[], dets=dets))
        return out


def stored(path):
    """Rows of a prediction file of the pipeline, by frame number. Cars only."""
    from evaluate import records
    with open(path, "rb") as f: rows = records.LazyPredictions(f).load()
    get = lambda v: v.tolist() if hasattr(v, "tolist") else v(); P = {}
    for q in rows: P[q["metas"]["token"].rsplit("/", 1)[-1][:6]] = [d for d in records.detections((get(q["boxes_3d"].tensor), get(q["scores_3d"]), get(q["labels_3d"]))) if d[1] == "car"]
    return lambda x: P[x["frame"]]


def groups(keys, of):
    return np.unique([of[k[0]] for k in keys], return_inverse=True)[1]


def paired(a, b, g, draws=10000, seed=11):
    """95% intervals of a minus b, whole groups (recordings or days) drawn with replacement, and the smallest change without any one group."""
    from evaluate.bootstrap import bounds, draw
    rng = np.random.default_rng(seed); n = g.max() + 1; d = lambda w: (lambda x, y: [x[k] - y[k] for k in x])(draw(a, w), draw(b, w)); names = list(draw(a, np.ones(len(g), int))); R = np.array([d(np.bincount(rng.integers(n, size=n), minlength=n)[g]) for _ in range(draws)])
    L = np.array([d((g != i).astype(int)) for i in range(n)]).min(0) if n > 1 else np.full(len(names), np.nan)
    return {k: dict(change=p, alone=float(l), **bounds(c)) for k, p, c, l in zip(names, d(np.ones(len(g), int)), R.T, L)}


def shown(rec, day):
    """PROTOCOL.md, section 5: both intervals above zero, and above zero without any one recording. A NaN is never above zero."""
    return rec["low"] > 0 and day["low"] > 0 and rec["alone"] > 0


def marks(res):
    """Section 6, from one combination's results: what each pass mark and the brightness claim come to, per measure."""
    test = lambda a, b, m: shown(*(res[f"{a} minus {b}, {g} drawn"][m] for g in ("recordings", "days"))); best = {m: max(UNCHANGED, key=lambda n: res[n]["ap"][m]) for m in DECIDE}; out = {}
    for name, ref in (("1. ours against the best run of the unchanged detector", best), ("2. ours against the LiDAR detector alone", dict.fromkeys(DECIDE, "lidar_alone"))):
        out[name] = {m: ("shown" if test("ours", ref[m], m) else "not shown") + f" against {ref[m]}" for m in DECIDE}
    out["brightness, own LiDAR"] = {m: "shown" if test(*BRIGHT[0], m) else "not shown" for m in DECIDE}; return out


def combinations(recs, light):
    """The 16 combinations of section 4: (name, arguments of Site.frames). light: {recording: day, dusk or night}"""
    for set_, day in (("day", True), ("dusk and night", False)):
        R = {r for r in recs if (light[r] == "day") is day}
        for cars in ("cars", "cars and pickups"):
            for lim in (LIMIT, None):
                for fr in ("ouster128", "ouster128b"):
                    if R: yield f"{set_} | {cars} | {'50 m' if lim else 'no limit'} | labels follow {fr}", dict(limit=lim, pickups=cars != "cars", frame=fr, recs=R)


def measured(site, runs, args):
    """One combination, everything but the draws: ({system: report}, {system: table}), or None if no scan of it has labels. runs: {system: pred}"""
    from evaluate.matching import build
    from evaluate.metrics import report
    F = {n: site.frames(p, **args) for n, p in runs.items()}
    return ({n: report(f) for n, f in F.items()}, {n: build(f, leave_one=False) for n, f in F.items()}) if F["ours"] else None


def drawn(R, T, days, draws=10000):
    """The same with the intervals and the marks. days: {recording: day}"""
    from fast import paired_all                       # the same digits as paired()
    res, D = dict(R), {name: paired_all(T, PAIRS, groups(T["ours"].keys, of), draws) for name, of in (("recordings", {r: r for r in days}), ("days", days))}
    for a, b in PAIRS:
        for name in D: res[f"{a} minus {b}, {name} drawn"] = D[name][a, b]
    res["slow way"] = {name: v["slow"] for name, v in D.items() if v["slow"]}          # {how drawn: {system: why fast.py did not trust itself}}
    res["marks"] = marks(res); return res


def check(site):
    """The adapter on the open recording. Made-up predictions only, so that nothing here is a score of a system."""
    from evaluate import records
    from evaluate.metrics import report
    from evaluate.matching import build
    def tables(hits):                                   # 8 recordings of 6 frames with 2 cars; hits(r): does the system find the cars of recording r?
        car = lambda i: [20. + 9 * i, 0., 0., 4., 2., 1.5, 0.]
        return build([dict(seq=f"r{r}", frame=f"{r}{f}", t=r * 100 + f * .1, objs=[[f"c{i}", "car", *car(i)] for i in range(2)], dets=[[.9, "car", *car(i)] for i in range(2) if hits(r)]) for r in range(8) for f in range(6)], leave_one=False)
    for name, hits, want in (("finds more everywhere", lambda r: True, True), ("finds more in one recording only", lambda r: r == 3, False), ("the same", lambda r: False, False)):
        A, B = tables(hits), tables(lambda r: False); q = [paired(A, B, groups(A.keys, of), 300)["centre"] for of in ({f"r{r}": f"r{r}" for r in range(8)}, {f"r{r}": r // 2 for r in range(8)})]; assert shown(*q) is want, (name, q)
    d = lambda v: {m: dict(low=v, alone=v) for m in DECIDE}; res = {n: dict(ap=dict.fromkeys(DECIDE, v)) for n, v in zip(UNCHANGED, (1, 5, 4, 2))}          # ours beats three of the four runs, and not the best one
    for n in NAMES[1:]: res.update({f"ours minus {n}, {g} drawn": d(-1 if n == "detector_own" else 1) for g in ("recordings", "days")})
    res.update({f"{a} minus {b}, {g} drawn": d(1) for a, b in BRIGHT for g in ("recordings", "days")}); k = list(marks(res).values()); assert set(k[0].values()) == {"not shown against detector_own"} and set(k[1].values()) == {"shown against lidar_alone"} and set(k[2].values()) == {"shown"}
    odd = [None, {}, dict(drawType="box3d", label="car", id=1), *(dict(dict(drawType="box3d", label="car", id=1, points=[1.] * 9), **c) for c in (dict(label=None), dict(id=None), dict(points=None), dict(points=[1.] * 8 + [0]), dict(points=[float("nan")] + [1.] * 8)))]; assert all(map(trouble, odd)) and trouble(dict(drawType="box3d", label="Golf Cart", id=0, points=[1.] * 9)) is None
    site.read((ENTRY,)); rng = np.random.default_rng(0)
    def perfect(frame, d=(0, 0, 0), turn=0., cars=CAR):
        """The labels themselves, carried into the converted frame as our boxes would be, then shifted."""
        def p(x):
            r = x["recording"]; M = np.linalg.inv(site.back(r, frame)); out = []
            for o in site.labels[r, scan(x)]:
                q = np.array(o["points"], float); b = moved([np.r_[q[:3] + d, q[6:9], q[5] + turn]], M)[0]
                if o["label"].lower().replace(" ", "_") in cars: out.append((.9 - .001 * o["id"], "car", *b))
            return out
        return p
    ap = lambda f: report(f)["ap"]; say = lambda n, a: print(f"{n:78s} " + " ".join(f"{k} {a[k]:.1f}" for k in ("centre", "cd0.5", "cd1", "3d@0.5", "bev@0.5"))); own = OWN_FRAME[site.k]; only = [ENTRY]
    F = site.frames(perfect(own), recs=only); a = ap(F); say("labels as predictions, there and back", a); assert min(a.values()) > 99.9
    a = ap(site.frames(perfect(own, (.7, 0, 0)), recs=only)); say("the same, 0.7 m off", a); assert a["cd0.5"] == 0 and a["cd1"] > 98          # a few cross the limit or the edge
    a = ap(site.frames(perfect(own, turn=np.pi), recs=only)); say("the same, turned by 180 degrees (must not matter)", a); assert a["3d@0.5"] > 99.9
    a = ap(site.frames(perfect(own, cars=CAR | NEITHER), recs=only)); say("boxes on trucks and golf carts too: they count neither for nor against", a); assert min(a.values()) > 99.9
    a = ap(site.frames(perfect(own, cars=CAR | TRUCK), pickups=True, recs=only)); b = ap(site.frames(perfect(own), pickups=True, recs=only)); say("cars and pickups together, all found", a); say("cars and pickups together, only cars found", b); assert min(a.values()) > 99.9 and b["centre"] < 80
    a = ap(site.frames(perfect(own), limit=None, recs=only)); say("no distance limit", a); assert min(a.values()) > 99.9
    for other in ("ouster128", "ouster128b"): say(f"boxes perfect for {own}, scored as if labels followed {other}", ap(site.frames(perfect(own), frame=other, recs=only)))
    # the evaluator's own RESOLVE adapter: fed with what the dataset's converter makes of the same labels (turned by -142.5 degrees)
    th = np.deg2rad(-142.5); Z = np.eye(4); Z[:2, :2] = [[np.cos(th), -np.sin(th)], [np.sin(th), np.cos(th)]]; alias = {"van": "barrier", "construction vehicle": "construction_vehicle", "golf cart": "traffic_cone"}; infos, P = [], {}; noise = {}
    for x in site.index:
        if (x["recording"], scan(x)) not in site.labels or x["recording"] != ENTRY: continue
        L = site.labels[ENTRY, scan(x)]; p = np.array([o["points"] for o in L], float); token = scan(x); b = np.c_[p[:, :3] @ Z[:3, :3].T, p[:, 6:9], p[:, 5] + th]
        infos.append(dict(scene_id="s", token=token, timestamp=stamp(scan(x)), tracking_id=[f"s_{o['id']}" for o in L], gt_names=np.array([alias.get(o["label"], o["label"]) for o in L]), gt_boxes=np.c_[b, np.zeros((len(b), 2))], num_lidar_pts=np.array([o.get("pointsCount") or 1 for o in L])))
        d = [[float(rng.random()), "car", *(q + np.r_[rng.normal(0, .5, 3), 0, 0, 0, rng.normal(0, .1)])] for q, o in zip(b, L) if o["label"] == "car" and rng.random() < .8]; P["s", token] = d; noise[x["frame"]] = [(c, k, *moved([v], np.linalg.inv(site.back(ENTRY, own)) @ np.linalg.inv(Z))[0]) for c, k, *v in d]
    A = records.resolve(infos, P); kinds = {o[1] for f in A for o in f["objs"]}; a = ap(A)
    keep, global_touch = touches, globals()
    global_touch["touches"] = lambda *_: True; site.inside.clear()                                                   # the adapter of the evaluator has no picture rule, no limit and no truck rule
    F = site.frames(lambda x: noise[x["frame"]], limit=None, recs=only); global_touch["touches"] = keep; site.inside.clear()
    for f in F: f["ignore"] = []
    b = ap(F); say("the evaluator's adapter, noisy made-up predictions", a); say("this adapter, same predictions and the same rules", b); assert all(abs(a[k] - b[k]) < .01 for k in a), "the two adapters disagree"
    print("classes the evaluator's adapter returns:", sorted(kinds)); n = {len(f["objs"]) for f in F}; print(f"{len(F)} sweeps, {min(n)}-{max(n)} cars a sweep. All checks passed.")


if __name__ == "__main__":
    root, mode, converted, k = sys.argv[1:]; assert mode == "check", "the one scored run is started by one_run.py"; check(Site(root, converted, int(k)))

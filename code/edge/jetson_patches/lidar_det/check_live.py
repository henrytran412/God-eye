"""Checks for live.sh without a label.

cut: does a frame's result depend on later frames? live.sh runs again on a recording that ends at frame t, and every box up to t must be the
same as in the full run. The later frames are gone from the dataset, the 2D boxes, the detector's boxes and the north points.
heading: cars that wait and then drive off. Their direction of travel tells how they stood while they waited. That uses later frames, which is
fine for a check. The live boxes of the waiting time are compared with it, without and with the detector's headings.

  python3 check_live.py cut full.pkl --work DIR --cuts s03:29,59 s04:29       environment as for live.sh; SH names another script to test
  python3 check_live.py heading boxes.props without.pkl with.pkl
  python3 check_live.py run LO HI script.py ...                               used by cut: runs a script on frames LO to HI-1 of the dataset
"""
import argparse
import json
import os
import pickle
import runpy
import shutil
import subprocess
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
STILL, NEAR, FAR, WAIT = .7, 2., 6., 10         # metres, metres, metres, frames
STRAIGHT = 5.                                   # degrees between the directions after NEAR and after FAR metres
BETTER = 2.                                     # degrees


def run(lo, hi, script, *args):
    import dev
    full = dev.dev_dataset

    def cut(*a, **k):
        cfg, ds = full(*a, **k); ds.infos = ds.infos[lo:hi]; assert len(ds) == hi - lo
        return cfg, ds
    dev.dev_dataset = cut; sys.argv = [script, *args]; runpy.run_path(script, run_name="__main__")


def rows(r):
    """One frame's boxes, scores and labels in a fixed order."""
    a = np.c_[r["boxes_3d"].tensor.numpy(), r["scores_3d"].numpy(), r["labels_3d"].numpy()].astype(float)
    return a[np.lexsort(a.T.round(3))]


def same(new, full):
    """Largest difference in any field, inf if a frame has another number of boxes; and the number of boxes."""
    worst = n = 0
    for x, y in zip(new, full):
        assert x["metas"]["token"] == y["metas"]["token"], "other frames"
        a, b = rows(x), rows(y); n += len(a); worst = max(worst, np.abs(a - b).max() if len(a) and a.shape == b.shape else 0. if len(a) == len(b) else np.inf)
    return worst, n


def cut(a):
    import frames
    import mmcv
    E = os.environ; full, base, yolo, det = mmcv.load(a.file), mmcv.load(E["PRED"]), json.load(open(E["YOLO"])), pickle.load(open(E["DETS"], "rb"))
    tokens = [r["metas"]["token"] for r in full]; base = frames.part(base, tokens); names = list(det["boxes"]); rec = frames.recordings(tokens); ok = True
    for c in a.cuts:
        s, ts = c.split(":")
        for t in map(int, ts.split(",")):
            lo, hi = rec[s][0], rec[s][0] + t + 1; assert hi < rec[s][1], "nothing is cut off"
            w = f"{a.work}/{s}_{t}"; shutil.rmtree(w, ignore_errors=True); env = dict(E, YOLO=f"{w}/yolo.json", DETS=f"{w}/dets.pkl", PRED=f"{w}/pred.pkl", OUT=f"{w}/out.pkl", RUN=f"python3 -W ignore {HERE}/check_live.py run {lo} {hi}")
            for k in ("NORTH", "NORTH4"):
                os.makedirs(f"{w}/{k}"); env[k] = f"{w}/{k}"
                for n in names[lo:hi]:
                    os.symlink(f"{E[k]}/{n}.npy", f"{w}/{k}/{n}.npy")
            json.dump({"tokens": tokens[lo:hi], **{str(i - lo): yolo.get(str(i), []) for i in range(lo, hi)}}, open(env["YOLO"], "w"))
            pickle.dump(dict(args=det["args"], boxes={n: det["boxes"][n] for n in names[lo:hi]}), open(env["DETS"], "wb")); mmcv.dump(base[lo:hi], env["PRED"])
            p = subprocess.run(["bash", E.get("SH", f"{HERE}/live.sh")], env=env, capture_output=True, text=True); assert p.returncode == 0, p.stdout[-2000:] + p.stderr[-2000:]
            new = mmcv.load(env["OUT"]); assert len(new) == hi - lo; d, n = same(new, full[lo:hi]); ok &= d < 1e-4
            print(f"CUT {s} after its frame {t}: {hi - lo} frames, {n} boxes, largest difference {d:.2g}", flush=True); shutil.rmtree(w)
    print("CUT check:", "PASS" if ok else "FAIL"); raise SystemExit(0 if ok else 1)


def waits(xy):
    """(number of waiting frames, place, direction of travel) of a track that stands still first and then drives off straight, else None.
    A turn shows in the direction from the place to where the car is NEAR and FAR metres on; their mean is the heading."""
    if len(xy) < WAIT:
        return None
    c = np.median(xy[:WAIT], 0); d = np.hypot(*(xy - c).T)
    if d[:WAIT].max() > STILL or d.max() < FAR:
        return None
    k2 = int(np.argmax(d >= FAR)); k1 = k2 - int(np.argmax(d[k2::-1] <= NEAR)); n = k1 - int(np.argmax(d[k1::-1] <= STILL)) + 1
    u, v = xy[k1] - c, xy[k2] - c; turn = (np.arctan2(v[1], v[0]) - np.arctan2(u[1], u[0]) + np.pi) % (2 * np.pi) - np.pi
    return (n, c, np.arctan2(u[1], u[0]) + turn / 2) if n >= WAIT and abs(turn) < np.deg2rad(STRAIGHT) else None


def heading(a):
    import assemble
    import frames
    import geom
    import mmcv
    d = pickle.load(open(a.file, "rb")); props, times = d["props"], frames.times(d["tokens"]); pair = [[rows(r) for r in mmcv.load(p)] for p in (a.without, a.with_)]; out = []
    for s, (lo, hi) in frames.recordings(d["tokens"]).items():
        for tr in geom.track(assemble.to_dets(props[lo:hi], .6), times[lo:hi]):
            w = waits(tr["state"][:, :2])
            if w is None:
                continue
            e = [[], []]
            for f in lo + tr["frames"][:w[0]]:
                near = []
                for boxes in pair:
                    b = boxes[f][boxes[f][:, 10] == 0]; r = np.hypot(*(b[:, :2] - w[1]).T) if len(b) else np.array([9.]); near.append(b[r.argmin(), 6] if r.min() < 1 else None)
                if None not in near:                                     # only frames in which both versions have the car
                    for q, h in zip(e, near):
                        q.append(np.degrees(abs((h - w[2] + np.pi / 2) % np.pi - np.pi / 2)))
            if len(e[0]) >= WAIT:
                out.append((s, len(e[0]), *map(np.median, e))); print(f"HEADING {s}, waits at {w[1].round(0)} for {w[0]} frames: median error {out[-1][2]:.1f} -> {out[-1][3]:.1f} degrees")
    A = np.array([o[2:] for o in out]).reshape(-1, 2); m = np.median(A, 0) if len(A) else (0, 0); fewer = (A[:, 1] < A[:, 0]).sum()
    ok = len(A) >= 5 and m[0] - m[1] >= BETTER and fewer > len(A) / 2
    print(f"HEADING {len(A)} cars: median over cars {m[0]:.1f} -> {m[1]:.1f} degrees; smaller error for {fewer} cars\nHEADING check:", "PASS" if ok else "FAIL")
    raise SystemExit(0 if ok else 1)


def self_test():
    g = np.random.default_rng(0); k = np.r_[np.zeros(40), np.arange(1, 30) * .5]; xy = np.c_[20 + k * np.cos(.5), 5 + k * np.sin(.5)] + g.normal(0, .02, (69, 2))
    n, c, h = waits(xy); assert 39 <= n <= 42 and abs(h - .5) < .03 and np.hypot(*(c - [20, 5])) < .05
    assert waits(xy[:45]) is None and waits(xy[35:]) is None and waits(xy[:5]) is None
    bend = np.r_[xy[:40], 20 + np.c_[6 * np.sin(np.arange(1, 30) / 8), 6 * np.cos(np.arange(1, 30) / 8) - 6 - 15]]; assert waits(bend) is None
    box = lambda *b: dict(metas=dict(token="a"), boxes_3d=type("B", (), dict(tensor=Arr(np.array(b)[:, :9]))), scores_3d=Arr(np.array(b)[:, 9]), labels_3d=Arr(np.array(b)[:, 10]))
    p, q = np.arange(11.), np.arange(11.) + 1; assert same([box(p, q)], [box(q, p)]) == (0, 2) and same([box(p)], [box(p, q)])[0] == np.inf and abs(same([box(p)], [box(p + .5)])[0] - .5) < 1e-9
    print("check_live.py ok")


class Arr(np.ndarray):
    """A NumPy array that answers .numpy(), for the self-test."""
    def __new__(cls, a): return np.asarray(a).view(cls)
    def numpy(self): return np.asarray(self)


if __name__ == "__main__":
    if len(sys.argv) == 1:
        self_test()
    elif sys.argv[1] == "run":
        run(int(sys.argv[2]), int(sys.argv[3]), *sys.argv[4:])
    else:
        ap = argparse.ArgumentParser(); ap.add_argument("what", choices=["cut", "heading"]); ap.add_argument("file")
        if sys.argv[1] == "cut":
            ap.add_argument("--work", required=True); ap.add_argument("--cuts", nargs="+", required=True)
        else:
            ap.add_argument("without"); ap.add_argument("with_", metavar="with")
        a = ap.parse_args(); (cut if a.what == "cut" else heading)(a)

"""The three checks of hold.py on T3's empty scenes with inserted DAIR cars. Rules and pass marks: results_jetson/teacher/hold-cars.md.

  python hold_check.py <exp/t3 folder> <T3 work dir> <checker folder> [scenes per recording]

Needs beams.py, dair_cars.py and gate.py prep, prep2 of T3 (branch henrytran412/lidar-proposals) to have run. Reads no target label:
of the checker's file only the shipped camera calibration is used.
"""
import json
import os
import sys
from concurrent.futures import ProcessPoolExecutor

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
T3, WORK, CHECK = sys.argv[1:4]
sys.path[:0] = [HERE, T3]
import pickle

import hold as H
import groups as G
import scenes as C
from beam_test import count
from beams import UNIT

SEQS, SEEDS, JITTER, SIZE, SCORE = ("s03", "s04"), (21, 22, 23, 24, 25, 26), (.16, .13), (1.87, 4.26, 1.55), .8
RIGHT, SIDE, CLEAR, EMPTY, SHIFT = 1.0, 3.5, 3.0, 2.0, 1.5


class Metres:
    """Stored range images, one sweep at a time in metres."""
    def __init__(self, r): self.r = r
    def __getitem__(self, f): return self.r[f] * UNIT


def load(seq):
    r = json.load(open(f"{CHECK}/obj_{seq}.json"))[0]
    st = G.Site(seq, f"{WORK}/cache", f"{WORK}/in", f"{WORK}/../../north_to_south.json", dict(K=r["K"], R=r["R"], tr=r["tr"]))
    d, o = (pickle.load(open(f"{WORK}/cache/{q}_wide{n}.pkl", "rb")) for q, n in ((seq, 2), (SEQS[seq == "s03"], "")))
    P = [x for x in o["T"] + d["T"][::2] if len(x["frames"]) >= 10 and np.hypot(*x["v"].T).max() > 4]      # as T3's lanes
    xy, v = (np.concatenate([x[k] for x in P]) for k in ("xy", "v")); k = np.hypot(*v.T) > 2
    return st, d["E"], d["T"][1::2], (xy[k], np.arctan2(v[k, 1], v[k, 0]))


def run(st, R, boxes, paths, live, t=None):
    beams = [(Metres(r), d, o) for r, d, o in zip(R, st.dir, st.org)]
    road = lambda p: -st.height(np.array([[*p, 0.]]))[0]
    return H.hold(boxes, st.t if t is None else t, beams, paths, road, lambda b: st.touches(b) > 0, live)


def seen(st, R, f, xy, yaw):
    """Beams that stop in the car at its true place."""
    z = -st.height(np.array([[*xy, 0.]]))[0]
    return sum(count(r[f] * UNIT, d, o, (*xy, z, SIZE[1], SIZE[0], yaw))[0] for r, d, o in zip(R, st.dir, st.org))


def detections(n, cars, rng, st, side=False):
    """Boxes of all cars with jitter, without the deleted stretches. side: everything moved one lane, left and right in turn."""
    B = [[] for _ in range(n)]
    for i, x in enumerate(cars):
        for f, (px, py), a in zip(x["frames"], x["xy"], x["yaw"]):
            if f in x["gone"] or not x["ok"][f]:
                continue
            c, s = np.cos(a), np.sin(a); u, v = rng.normal(0, JITTER); v += (SIDE if i % 2 else -SIDE) * side
            q = np.array([px + c * u - s * v, py + s * u + c * v]); z = -st.height(np.array([[*q, 0.]]))[0]
            B[f].append([*q, z if z == z else -2., *SIZE, a, SCORE])
    return [np.array(b).reshape(-1, 8) for b in B]


def near(added, xy, r):
    return len(added) > 0 and np.hypot(*(added[:, :2] - xy).T).min() < r


def put(st, E, R, car, xy, yaw, F, rank, N, rng):
    """One standing car into sweeps F: the inner loop of scenes.insert."""
    shots = [C.shoot(st, a, car, *xy, yaw) for a in range(2)]
    D = np.sort(np.abs(N[:, 0] - np.hypot(*xy))); want = np.quantile(N[np.abs(N[:, 0] - np.hypot(*xy)) <= max(5, D[30]), 1], rank)
    for f in F:
        todo = []
        for a, (j, r, close) in enumerate(shots):
            old = E[a][f, j] * UNIT; k = (old == 0) | (old > close); todo.append((a, j[k], r[k]))
        keep = min(1, want / max(sum((r > 0).sum() for *_, r in todo), 1))
        for a, j, r in todo:
            back = (r > 0) & (rng.random(len(r)) < keep)
            R[a][f, j] = np.where(back, (r + rng.normal(0, .02, len(r))) / UNIT, 0).astype(np.uint16)


def scene(job):
    seq, seed = job; st, E, T, paths = load(seq); cars = C.Cars.load(f"{WORK}/dair_cars.npz", 1); rng = np.random.default_rng([seed, seq == "s04"])
    R, _, info = C.insert(st, E, T, cars, 1000 * (seq == "s04") + seed, np.load(f"{WORK}/cache/{seq}_lag.npy")); n, rows, stray = len(st.t), [], []
    for i, x in enumerate(info):                            # one deleted stretch per car, a gap or the end in turn
        F = np.array([f for f, v in zip(x["frames"], x["vis"]) if v > 0]); x["ok"] = dict(zip(x["frames"].tolist(), (x["vis"] > 0).tolist())); x["gone"] = set()
        L = rng.uniform(1, 3); m = int(np.searchsorted(st.t[F], st.t[F[0]] + L)) if len(F) else 0; end = i % 2 == 1; room = len(F) - 5 - m - (0 if end else 5)
        x["use"] = m > 0 and room >= 0
        if x["use"]: k = len(F) - m if end else 5 + rng.integers(room + 1); x["gone"] = set(F[k:k + m].tolist()); x["end"] = end
    for side in (False, True):
        B = detections(n, info, rng, st, side)
        for live in (False, True):
            A = run(st, R, B, paths, live)
            if not side: stray.append(sum(all(np.hypot(*(b[:2] - y["xy"][f - y["frames"][0]])) > 2 for y in info if y["frames"][0] <= f <= y["frames"][-1]) for f in range(n) for b in A[f]) / n)
            for i, x in enumerate(info):
                for f, xy, a in zip(x["frames"], x["xy"], x["yaw"]):
                    if f not in x["gone"]: continue
                    if side:
                        q = xy + (SIDE if i % 2 else -SIDE) * np.array([-np.sin(a), np.cos(a)])
                        if any(y["frames"][0] <= f <= y["frames"][-1] and np.hypot(*(y["xy"][f - y["frames"][0]] - q)) < CLEAR for y in info): continue
                        rows.append((2, seq == "s04", live, seed * 100 + i, x["wait"], x["end"], 1, near(A[f], q, 2.)))
                    else:
                        rows.append((1, seq == "s04", live, seed * 100 + i, x["wait"], x["end"], seen(st, R, f, xy, a), near(A[f], xy, RIGHT)))
    N = C.counts(T); del R
    for i, x in enumerate(info):                            # check 3: a waiting car leaves, another one stops at its place
        if not x["wait"]: continue
        stay = rng.uniform(5, 15); f0 = int(rng.integers(0, max(np.searchsorted(st.t, st.t[-1] - stay - EMPTY - 5), 1))); t = st.t[f0:]; F = lambda a, b: np.flatnonzero((t >= t[0] + a) & (t < t[0] + b)); xy, yaw = x["xy"][0], x["yaw"][0]; way = np.array([np.cos(yaw), np.sin(yaw)])
        W = F(0, stay + EMPTY + 5); e = [q[f0:f0 + len(W)] for q in E]; t = t[W]; other = int(rng.integers(len(cars.c))); u = rng.uniform(-SHIFT, SHIFT); ra, rb = rng.random(2)
        for part, gap, move, found in (("a", EMPTY, 0, False), ("b", 0, 0, True), ("c", 0, u, False)):
            r = [q.copy() for q in e]; xb = xy + move * way; A_, B_ = F(0, stay), F(stay + gap, stay + gap + 5); put(st, e, r, cars.c[x["car"]], xy, yaw, A_, ra, N, rng); put(st, e, r, cars.c[other], xb, yaw, B_, rb, N, rng)
            one = lambda f, p: dict(frames=f, xy=np.repeat(p[None], len(f), 0), yaw=np.full(len(f), yaw), ok=dict.fromkeys(f.tolist(), True), gone=set())
            B = detections(len(t), [one(A_, xy)] + ([one(B_, xb)] if found else []), rng, st)
            for live in (False, True):
                A = run(st, r, B, paths, live, t); G_ = F(stay, stay + EMPTY) if part == "a" else B_
                for f in G_: d = np.hypot(*(A[f][:, :2] - xb).T).min() if len(A[f]) else 99.; rows.append(({"a": 3, "b": 4, "c": 5}[part], seq == "s04", live, seed * 100 + i, 1, 0, d, d < 2))
    return rows, (seq, seed, len(info), sum(x["use"] for x in info), stray)


if __name__ == "__main__":
    k = int(sys.argv[4]) if len(sys.argv) > 4 else len(SEEDS)
    with ProcessPoolExecutor(int(os.environ.get("WORKERS", 6))) as ex: out = list(ex.map(scene, [(s, d) for d in SEEDS[:k] for s in SEQS]))
    A = np.array([r for rows, _ in out for r in rows], float); np.save(f"{WORK}/../hold/check.npy", A)
    share = lambda q: f"{q[:, 7].mean():.1%} of {len(q)} sweeps, {len(set(q[:, 3]))} cars" if len(q) else "none"
    print("scenes", len(out), "cars", sum(x[1][2] for x in out), "with a deleted stretch", sum(x[1][3] for x in out))
    for live in (0, 1):
        ok = []
        for q, nm in enumerate(("day", "night")):
            B = A[(A[:, 2] == live) & (A[:, 1] == q)]; one = B[(B[:, 0] == 1) & (B[:, 6] >= 1)]; two, a, b, c = (B[B[:, 0] == z] for z in (2, 3, 4, 5)); marks = [one[:, 7].mean() >= .8, two[:, 7].mean() <= .05, a[:, 7].mean() <= .05, b[:, 7].sum() == 0]; ok += marks
            print(f"{'LIVE' if live else 'OFFLINE'}, {nm}: 1 back within 1 m {share(one)} [{'pass' if marks[0] else 'FAIL'}] | 2 one lane beside {share(two)} [{'pass' if marks[1] else 'FAIL'}] | 3a empty for 2 s {share(a)} [{'pass' if marks[2] else 'FAIL'}] | 3b second box {int(b[:, 7].sum())} of {len(b)} [{'pass' if marks[3] else 'FAIL'}] | 3c kept on the next car {share(c)}, median {np.median(c[c[:, 7] == 1, 6]) if c[:, 7].any() else 0:.1f} m off")
            print("      1 by kind: " + "; ".join(f"{t} {share(one[k_])}" for t, k_ in (("standing", one[:, 4] == 1), ("driving", one[:, 4] == 0), ("gap", one[:, 5] == 0), ("end", one[:, 5] == 1), ("1-9 hits", one[:, 6] < 10))) + f"; sweeps without a hit {np.mean(B[B[:, 0] == 1][:, 6] < 1):.0%}; stray boxes {np.mean([x[1][4][live] for x in out if x[1][0] == ('s04' if q else 's03')]):.2f} a sweep")
        print("   ==>", "PASS" if all(ok) else "FAIL")

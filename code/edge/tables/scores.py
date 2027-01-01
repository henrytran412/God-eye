"""One prediction file under both scorers: the values, and the same values for many random choices of time blocks.

The checked scorer runs its own functions. For the common evaluator, `common_ap` gives the value of evaluate.metrics.ap
without writing every copy of a frame out. `python -m tables.scores` tests that on made-up data.
"""
import os
import sys
from pathlib import Path

import numpy as np

from evaluate import matching, metrics, records

SETS = ("all", "day", "night")
DRAWN = ("strict3d", "bev", "centre", "found")            # these also get intervals
MEASURES = DRAWN + ("found_own_limit", "equal", "never")
SCORERS = ("checked", "common")
COLUMNS = [(s, q, m) for s in SCORERS for q in SETS for m in DRAWN]
BLOCKS, SEED = (2, 5, 10), 11


def common_ap(hit, false, copies, total, distance):
    """hit, false: per detection, best score first. copies: how often its frame was drawn."""
    tp, fp = np.cumsum(copies*hit), np.cumsum(copies*false)
    if not total or not len(tp) or not tp[-1]:
        return 0.
    if distance:                                          # between hit number k and k+1 no more false alarms come in
        want = metrics.GRID[metrics.GRID <= tp[-1]/total]
        k = np.floor(want*total+1e-9)
        k -= k/total > want                               # same rounding as the original where a hit falls on the grid
        i = np.searchsorted(tp, k, side="right")          # the detection that brings hit k+1
        f = np.where(i < len(tp), fp[np.minimum(i, len(tp)-1)], fp[-1])
        part = np.clip((want-k/total)*total, 0, 1)
        p = (1-part)*k/np.maximum(k+f, 1)+part*(k+1)/(k+1+f)
        return float((np.maximum(p-.1, 0)/.9).sum()/len(metrics.GRID)*100)
    precision = np.maximum.accumulate((tp/np.maximum(tp+fp, 1))[::-1])[::-1]
    return float(np.append(precision, 0)[np.searchsorted(tp/total, metrics.R40)].mean()*100)


class Common:
    def __init__(self, frames, north):
        self.t = t = matching.build(frames, north=north)
        rows, seq = [m[0] for m in matching.MEASURES], np.array([k[0] for k in t.keys])
        self.masks = [np.ones(len(seq), bool), seq == "s03", seq == "s04"]

        def pick(name, m):                                # ignored boxes and other recordings drop out once, not in every draw
            o = t.owner[rows.index(name)]
            i = np.flatnonzero((o != matching.IGNORE) & m[t.frame])
            return t.frame[i], o[i] >= 0
        names = dict(strict3d=["3d@0.5"], bev=["bev@0.5"], centre=[f"cd{d}" for d in matching.DISTANCES])
        self.rows = [{k: [pick(n, m) for n in v] for k, v in names.items()} for m in self.masks]
        self.hit, self.false = t.owner[rows.index("cd2")] >= 0, t.owner[rows.index("cd2")] == matching.FP

    def draw(self, w):
        t, out = self.t, []
        cw = w[t.frame]
        over = np.searchsorted(np.cumsum(cw*self.false), w.sum(), side="right")
        end = np.searchsorted(-t.score, -t.score[over]) if over < len(t.score) else over      # equal scores stay together
        found = np.bincount(t.frame[:end], (cw*self.hit)[:end], len(w))
        for m, rows in zip(self.masks, self.rows):
            total = int(w[m]@t.count[m])
            out += [float(np.mean([common_ap(h, ~h, w[f], total, name == "centre") for f, h in rs])) for name, rs in rows.items()]
            out.append(100*found[m].sum()/total if total else 0.)
        return out

    def points(self):
        t, r = self.t, {}
        for q, seq in zip(SETS, (None, "s03", "s04")):
            one, own = metrics.operating_point(t, seq), metrics.operating_point(t, seq, local=True)
            r[q] = dict(found=one["recall"], found_own_limit=own["recall"], equal=one["equal"], never=one["never"])
        return r


class Checked:
    def __init__(self, preds):
        import score_fixed as scorer
        from same_car import joined
        self.s, self.M = scorer, scorer.tables(preds)
        self.car = joined(scorer.ev.F)
        self.masks = [scorer.ev.SUB[q] for q in ("all", "s03", "s04")]
        cd, k = self.M["cd"], self.M["cdx"][2]
        part = lambda T, m: {a: b if a == "ng" else b[m[T["tf" if a[0] == "t" else "ef"]] > 0] for a, b in T.items()}
        self.kitti = [[part(self.M[x], m) for x in ("d3", "bev")] for m in self.masks]
        self.cd = [[(cd["f"][i], h[i]) for h, i in ((h, x & (m[cd["f"]] > 0)) for h, x in zip(cd["hit"], self.M["cdx"]))] for m in self.masks]
        self.hit, self.frame, self.who = cd["hit"][2][k], cd["f"][k], cd["who"][2][k]

    def end(self, w):
        return np.searchsorted(np.cumsum(w[self.frame]*~self.hit), w.sum(), side="right")

    def centre(self, w, total, rows):                     # the sum of evaluate_checked/ev.py, cd_ap, on the rows kept above
        out = []
        for f, h in rows:
            c = w[f]
            tp, n = np.cumsum(c*h), np.cumsum(c)
            first = np.searchsorted(n, 0, side="right")   # leading boxes that were not drawn
            p = np.interp(self.s.ev.RI, tp[first:]/total, tp[first:]/n[first:], right=0)[11:] if first < len(n) else np.zeros(1)
            out.append(100*np.clip(p-.1, 0, None).mean()/.9)
        return float(np.mean(out))

    def draw(self, w):
        ev, ng, n, out = self.s.ev, self.M["cd"]["ng"], self.end(w), []
        found = np.bincount(self.frame[:n], (w[self.frame]*self.hit)[:n], len(w))
        for m, (d3, bev), rows in zip(self.masks, self.kitti, self.cd):
            v = w*m
            total = (v*ng).sum()
            out += [ev.kitti_ap(d3, v), ev.kitti_ap(bev, v), self.centre(w, total, rows), 100*(found*m).sum()/total]
        return out

    def same(self, w):                                    # the shortcut above against the checked functions themselves
        for q, m in enumerate(self.masks):
            a = self.draw(w)[4*q:4*q+3]
            b = self.s.row(self.M, w*m)[:3]
            assert np.allclose(a, b, atol=1e-9, rtol=0), (q, a, b)

    def points(self):
        ev, G, n, r = self.s.ev, self.M["cd"]["G"], self.end(self.masks[0]), {}
        for q, m in zip(SETS, self.masks):
            seen, got = {}, {}
            for f in np.flatnonzero(m):
                for g in G[f]:
                    c = self.car[ev.F[f]["seq"], g[0]]
                    seen[c] = seen.get(c, 0)+1
            for f, h, j in zip(self.frame[:n], self.hit[:n], self.who[:n]):
                if h and m[f]:
                    c = self.car[ev.F[f]["seq"], G[f][j][0]]
                    got[c] = got.get(c, 0)+1
            r[q] = dict(found_own_limit=self.s.recall(self.M, m), equal=100*np.mean([got.get(c, 0)/k for c, k in seen.items()]),
                        never=len(seen)-len(got), found=100*sum(got.values())/sum(seen.values()))
        return r


def score(job):
    """job = (run, north, file with the cars labelled only for the north LiDAR, draws). Needs a process of its own."""
    name, north, north_file, draws = job
    os.environ["NORTH_ONLY"] = str(north_file)            # the checked scorer reads it once, when it is imported
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]/"evaluate_checked"))
    import boot3
    root = os.environ["CHECKED_DATA"]
    both = Checked(records.predictions(root, name)), Common(records.tumtraf(root, name, north_file), north)
    one, values = np.ones(len(both[1].t.keys), int), {}
    for s, x in zip(SCORERS, both):
        flat = iter(x.draw(one))
        for q, extra in x.points().items():
            v = {m: float(next(flat)) for m in DRAWN}
            assert abs(v["found"]-extra["found"]) < 1e-9, (name, s, q)
            values.update({(s, q, m): float(z) for m, z in {**v, **extra}.items()})
    ap = metrics.average_precisions(both[1].t.owner, both[1].t.count.sum())
    for m, key in (("strict3d", "3d@0.5"), ("bev", "bev@0.5"), ("centre", "centre")):
        assert abs(ap[key]-values["common", "all", m]) < 1e-9, (name, m)
    boot3.D, samples = draws, {}
    for sec in BLOCKS:
        W = boot3.wC(sec, SEED).astype(int)               # the same blocks for every run, so any two runs can be paired
        for w in W[:3]:
            both[0].same(w)
        samples[sec] = np.array([both[0].draw(w)+both[1].draw(w) for w in W], np.float32)
    return (name, north), values, samples


def self_test():
    rng = np.random.default_rng(0)
    for trial in range(3000):
        n, frames = rng.integers(5, 400), 30
        frame, kind = rng.integers(0, frames, n), rng.choice([0, metrics.FP, metrics.IGNORE], n, p=(.6, .3, .1))
        w = rng.integers(0, 4, frames)
        copies = w[frame]
        total = int(copies[kind >= 0].sum()+rng.integers(0, 60))
        written_out = np.repeat(kind, copies)
        for distance in (True, False):
            a = metrics.ap(written_out[written_out != metrics.IGNORE] >= 0, total, distance) if total >= 10 else 0
            b = common_ap(kind >= 0, kind == metrics.FP, copies, total, distance) if total >= 10 else 0
            assert abs(a-b) < 1e-8, (trial, distance, a, b)
    print("tables/scores.py ok")


if __name__ == "__main__":
    self_test()

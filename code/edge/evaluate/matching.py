"""One row per measure, one column per prediction. Cache only affected rematches."""
from collections import Counter, defaultdict
from dataclasses import dataclass

import numpy as np

from .geometry import quality
from .records import prepare

DISTANCES = (.5, 1, 2, 4)
MEASURES = [(f"cd{d}", 0, -d) for d in DISTANCES] + [
    (f"{name}@{t}", axis, t) for name, axis in (("3d", 1), ("bev", 2)) for t in (.5, .25)]
FP, IGNORE = -1, -2


def candidates(box, labels, ignored):
    pairs = [(i, quality(box, b)) for i, b in labels]
    pairs.extend((IGNORE, quality(box, b)) for b in ignored)
    for _, axis, threshold in MEASURES:
        good = [(i, q[axis]) for i, q in pairs
                if (q[axis] > threshold if axis == 0 else q[axis] >= threshold)]
        yield [i for i, _ in sorted(good, key=lambda item: -item[1])]


def assign(rows, leave=None):
    """Try normal objects in order of fit. An ignore region can absorb many FPs."""
    used = set()
    for options in rows:
        for i in options:
            if i != IGNORE and i != leave and i not in used:
                used.add(i)
                yield i
                break
        else:
            yield IGNORE if IGNORE in options or leave in options else FP


@dataclass
class Table:
    keys: list
    ids: list
    views: np.ndarray
    count: np.ndarray
    frame: np.ndarray
    score: np.ndarray
    owner: np.ndarray
    changes: dict | None
    truth: list


def build(frames, *, leave_one=True, **rules):
    data = list(prepare(frames, **rules))
    ids = sorted({i for _, labels, _, _ in data for i, _ in labels})
    index = {k: i for i, k in enumerate(ids)}
    truth = []
    views = Counter()
    frame, score = [], []
    owner = [[] for _ in MEASURES]
    changes = defaultdict(list)
    for n, (_, labels, ignored, dets) in enumerate(data):
        targets = [(index[k], b) for k, b in labels]
        truth.append((targets, sorted(ignored)))
        views.update(i for i, _ in targets)
        if not dets:
            continue
        choices = [list(candidates(b, targets, ignored)) for _, b in dets]
        base = len(score)
        for m, rows in enumerate(zip(*choices)):
            winners = list(assign(rows))
            owner[m].extend(winners)
            if leave_one:
                # Removing an unmatched target cannot alter assignment or absorb
                # another FP. Re-run the whole frame for each matched target.
                for i in set(winners) - {FP, IGNORE}:
                    for j, new in enumerate(assign(rows, i)):
                        if new != winners[j]:
                            changes[i].append((m, base+j, new))
        frame.extend([n]*len(dets))
        score.extend(s for s, _ in dets)
    # Stable global ordering breaks ties by recording, time, frame, then geometry.
    order = np.argsort(-np.asarray(score), kind="stable")
    rank = np.argsort(order)
    for i, edits in changes.items():
        m, j, new = np.array(edits).T
        changes[i] = m, rank[j], new
    return Table([row[0] for row in data], ids, np.array([views[i] for i in range(len(ids))], int),
                 np.array([len(g) for g, _ in truth]), np.array(frame, int)[order],
                 np.array(score, float)[order], np.array(owner, int)[:, order],
                 dict(changes) if leave_one else None, truth)

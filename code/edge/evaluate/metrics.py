"""All AP and recall values in percent. Unfilled recall bins contribute zero."""
import numpy as np

from .matching import FP, IGNORE, MEASURES, build

GRID = np.linspace(0, 1, 101)[11:]
R40 = np.arange(1, 41) / 40


def ap(hit, total, distance):
    if not total or not len(hit):
        return 0.
    tp = np.cumsum(hit)
    recall = tp / total
    precision = tp / np.arange(1, len(hit)+1)
    if distance:
        p = np.interp(GRID, recall, precision, right=0)
        return float((np.maximum(p - .1, 0) / .9).mean() * 100)
    envelope = np.maximum.accumulate(precision[::-1])[::-1]
    return float(np.append(envelope, 0)[np.searchsorted(recall, R40)].mean()*100)


def average_precisions(owner, total):
    values = {key: ap(row[row != IGNORE] >= 0, total, axis == 0)
              for (key, axis, _), row in zip(MEASURES, owner)}
    values["centre"] = float(np.mean(list(values.values())[:4]))
    return values


def without(table, i):
    if table.changes is None:
        raise ValueError("Build with leave_one=True before leaving out a vehicle")
    owner = table.owner
    if i in table.changes:
        m, j, values = table.changes[i]
        owner = owner.copy()
        owner[m, j] = values
    return average_precisions(owner, table.count.sum()-table.views[i])


def limit(score, owner, budget):
    """Lowest feasible inclusive confidence. Never split a score tie."""
    end = np.searchsorted(np.cumsum(owner == FP), budget, side="right")
    if end < len(score):
        end = np.searchsorted(-score, -score[end])
    return float(score[end-1]) if end else None


def operating_point(table, seq=None, *, local=False):
    scope = np.array([seq is None or k[0] == seq for k in table.keys])
    active = scope[table.frame]
    owner = table.owner[2]
    if local:
        cut = limit(table.score[active], owner[active], scope.sum())
    else:
        cut = limit(table.score, owner, len(scope))
    use = active & (table.score >= cut) if cut is not None else np.zeros_like(active)
    hits = np.bincount(owner[use & (owner >= 0)], minlength=len(table.ids))
    views = table.views if seq is None else table.views * np.array(
        [k[0] == seq for k in table.ids], bool)
    vehicles = np.flatnonzero(views)
    return dict(limit=cut, frames=int(scope.sum()), false_alarms=int((use & (owner == FP)).sum()),
                hits=int(hits.sum()), views=int(views.sum()),
                recall=float(100*hits.sum()/views.sum()) if views.sum() else 0.,
                vehicles=len(vehicles), never=int((hits[vehicles] == 0).sum()),
                equal=float(100*np.mean(hits[vehicles]/views[vehicles])) if len(vehicles) else 0.,
                per_vehicle=[dict(id=table.ids[i], hits=int(hits[i]), views=int(views[i]),
                                  percent=float(100*hits[i]/views[i])) for i in vehicles])


def report(frames, **rules):
    t = build(frames, **rules)
    main = operating_point(t)
    for i, vehicle in enumerate(main["per_vehicle"]):
        vehicle["ap_without"] = without(t, i)
    recordings = {seq: dict(global_limit=operating_point(t, seq),
                            local_limit=operating_point(t, seq, local=True))
                  for seq in sorted({k[0] for k in t.keys})}
    return dict(ap=average_precisions(t.owner, t.count.sum()), overall=main, recordings=recordings)

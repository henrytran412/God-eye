"""Paired percentile intervals. Circular blocks follow evaluate_checked/boot3.py."""
import numpy as np

from .metrics import average_precisions, limit


def weights(keys, seconds, seed, draws, period=.1):
    """seconds=None resamples whole scenes. Otherwise keep each scene's duration."""
    if period <= 0 or (seconds is not None and seconds <= 0):
        raise ValueError("Positive durations required")
    rng = np.random.default_rng(seed)
    scenes = np.array([k[0] for k in keys])
    names, group = np.unique(scenes, return_inverse=True)
    if seconds is None:
        samples = rng.integers(len(names), size=(draws, len(names)))
        freq = np.zeros_like(samples, dtype=np.int32)
        np.add.at(freq, (np.arange(draws)[:, None], samples), 1)
        return freq[:, group.ravel()]
    out = np.ones((draws, len(keys)), np.int32)
    for name in names:
        ix = np.flatnonzero(scenes == name)
        t = np.array([keys[i][2] for i in ix]) - keys[ix[0]][2]
        # Distinct frames with the same timestamp share block membership.
        if np.any(np.diff(t) < 0):
            raise ValueError("Need sorted times in seconds within a recording")
        span = t[-1] + period
        if seconds >= span:
            continue
        n = int(span//seconds)
        lengths = np.r_[np.full(n, seconds), span-n*seconds]
        starts = rng.uniform(0, span, (draws, n+1))
        ends = (starts + lengths).ravel()
        rows = np.repeat(np.arange(draws), n+1)
        delta = np.zeros((draws, len(t)+1), np.int32)
        np.add.at(delta, (rows, np.searchsorted(t, starts.ravel())), 1)
        np.add.at(delta, (rows, np.searchsorted(t, ends)), -1)
        wrap = ends > span
        np.add.at(delta, (rows[wrap], 0), 1)
        np.add.at(delta, (rows[wrap], np.searchsorted(t, ends[wrap]-span)), -1)
        out[:, ix] = delta.cumsum(axis=1, dtype=np.int32)[:, :-1]
    return out


def draw(table, w):
    # Copies have independent identical assignments. Repeat every detection,
    # including FPs, in rank order, so interpolation sees every step.
    copies = w[table.frame]
    owner = np.repeat(table.owner, copies, axis=1)
    total = w @ table.count
    values = average_precisions(owner, total)
    score = np.repeat(table.score, copies)
    cut = limit(score, owner[2], w.sum())
    hits = (owner[2] >= 0) & (score >= cut) if cut is not None else np.zeros(len(score), bool)
    values["recall"] = float(100*hits.sum()/total) if total else 0.
    return values


def bounds(deltas):
    lo, hi = map(float, np.percentile(deltas, [2.5, 97.5]))
    return dict(low=lo, high=hi, near_zero=min(abs(lo), abs(hi)) <= .1)


def paired(new, ref, seconds, seed=11, draws=10000, period=.1):
    if draws < 10000:
        raise ValueError("Need at least 10000 draws per seed")
    if new.keys != ref.keys or new.truth != ref.truth or new.ids != ref.ids:
        raise ValueError("Paired evaluation needs the same frames and labels")

    def delta(w):
        a, b = draw(new, w), draw(ref, w)
        return {key: a[key]-b[key] for key in a}

    point = delta(np.ones(len(new.keys), int))
    # Bound the frame-weight matrix for large collections of short scenes.
    # Keep one time-block batch to reproduce boot3's per-recording RNG order.
    batch = max(1, 8_000_000 // len(new.keys)) if seconds is None else draws
    rng = np.random.default_rng(seed)
    results = np.empty((draws, len(point)))
    for start in range(0, draws, batch):
        sample = weights(new.keys, seconds, rng, min(batch, draws-start), period)
        for i, w in enumerate(sample, start):
            results[i] = list(delta(w).values())
    return dict(seconds=seconds, seed=seed, draws=draws, intervals={
        k: dict(change=point[k], **bounds(col)) for k, col in zip(point, results.T)})

"""Some cars change their label ID while they are in view. Join them, so that "one vehicle" means one real car.

Two IDs are one car if the second starts at most 1 s after the first ends, its size is the same to the millimetre, and
it stands within 2 m of where the first car would be by then. On the development recordings this joins 7 pairs.
Two IDs that are both in view at the same time are never joined: one car cannot have two labels in one frame.
"""
import collections

import numpy as np


def joined(frames):
    """{(recording, id): (recording, first id of that car)} for every labelled object."""
    tracks = collections.defaultdict(list)
    for r in frames:
        for o in r["objs"]:
            tracks[r["seq"], o[0]].append((r["t"], *o[2:9]))
    first, last = {k: k for k in tracks}, {k: v[-1][0] for k, v in tracks.items()}          # last: when the joined car was last in view
    for a, A in sorted(tracks.items(), key=lambda x: x[1][0][0]):
        for b, B in tracks.items():
            dt = B[0][0] - A[-1][0]
            if a[0] != b[0] or not 0 < dt <= 1 or np.abs(np.subtract(A[-1][4:7], B[0][4:7])).max() > 1e-3:
                continue
            w = np.array([p[:3] for p in A if A[-1][0] - p[0] <= .5])
            v = [np.polyfit(w[:, 0] - w[-1, 0], w[:, c], 1)[0] for c in (1, 2)] if len(w) > 2 else (0, 0)
            if np.hypot(*(np.array(A[-1][1:3]) + np.multiply(v, dt) - B[0][1:3])) < 2 and B[0][0] > last[first[a]]:
                first[b] = first[a]; last[first[a]] = max(last[first[a]], B[-1][0])
    return first


if __name__ == "__main__":
    car = lambda i, x, n=5, l=4.: [dict(seq="s", t=.1 * (i + k), objs=[[f"c{i}", "Car", x + k, 0, 0, l, 2, 1.5, 0]]) for k in range(n)]
    assert joined(car(0, 0) + car(5, 5))["s", "c5"] == ("s", "c0")            # goes on where the first one stopped
    assert joined(car(0, 0) + car(5, 12))["s", "c5"] == ("s", "c5")           # another place
    assert joined(car(0, 0) + car(5, 5, l=4.01))["s", "c5"] == ("s", "c5")    # another size
    assert joined(car(0, 0) + car(5, 5) + car(10, 10))["s", "c10"] == ("s", "c0")
    both = joined(car(0, 0) + [dict(f, objs=[*f["objs"], ["twin", *f["objs"][0][1:]]]) for f in car(5, 5)])
    assert sorted(both["s", k] == ("s", "c0") for k in ("c5", "twin")) == [False, True]                          # two IDs follow at once: only one is the car
    print("same_car.py ok")

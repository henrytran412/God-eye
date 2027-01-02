"""Headings for the live version's box fit (propose.py --heads), from the LiDAR detector. Nothing later than the frame is used, no label.

The offline version knows from the whole track which way a car drives. A live system does not know it for a car that waits, and then the fit
alone has to find the heading from a few points. Here a detector car within 2 m of our box gives it: the direction in which the detector's
track has driven, or the mean of the detector's headings so far (refit.py's tracks with --live). The spread is the one headings.py uses.

  python3 live_heads.py base.props --dets both.pkl --source source_score.json --final DIR --out heads.pkl
"""
import argparse
import json
import pickle
import sys

import numpy as np

import refit


def heads(props, D):
    """{frame: [(2D box, [(heading, spread, weight)])]}, as propose.py reads it."""
    out = {}
    for i, (p, d) in enumerate(zip(props, D)):
        for r in p if len(d) else ():
            e = np.hypot(*(d[:, :2] - r[:2]).T); j = int(e.argmin())
            if e[j] < refit.MAX_CAR:
                out.setdefault(i, []).append((r[13:17], [(float(d[j, 6]), refit.SPREAD, 1.)]))
    return out


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("props")
    for k in ("dets", "source", "final", "out"):
        ap.add_argument(f"--{k}", required=True)
    a = ap.parse_args(); sys.path.insert(0, a.final)
    import assemble
    import frames
    d, det = pickle.load(open(a.props, "rb")), pickle.load(open(a.dets, "rb"))["boxes"]; t = d["tokens"]
    assert [x.rsplit("/", 1)[-1].split(".")[0] for x in t] == list(det), "other frames"
    refit.TRACKER.update(refit.LIVE)
    H = heads(d["props"], refit.tracks(det, json.load(open(a.source)), frames.times(t), list(frames.recordings(t).values()), assemble))
    pickle.dump(dict(tokens=t, heads=H), open(a.out, "wb")); print(f"{a.out}: {sum(map(len, H.values()))} of {sum(map(len, d['props']))} boxes get the detector's heading")


if __name__ == "__main__":
    if len(sys.argv) > 1:
        main()
    else:
        box = lambda x, q: np.r_[x, 0, np.zeros(11), q, 0, 0]; car = lambda x, h: np.array([x, 0, -2, 1.9, 4.3, 1.5, h, 0, 0, .9, 0])
        H = heads([np.array([box(10, [1, 2, 3, 4]), box(20, [5, 6, 7, 8])]), np.array([box(10, [1, 2, 3, 4])]), np.zeros((0, 19))], [np.array([car(11.5, .3), car(10.4, .2), car(22.1, .9)]), np.zeros((0, 11)), np.array([car(1, 0)])])
        assert list(H) == [0] and len(H[0]) == 1 and H[0][0][0].tolist() == [1, 2, 3, 4] and H[0][0][1][0][0] == .2
        print("live_heads.py ok")

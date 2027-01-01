"""The refit step of T4b with one part left out. The programs are T4b's own, only names in them are set from outside. No label, no score.

  python3 leave_out.py PART both.pkl --base B.pkl --bg bg.pkl --source source_score.json --final DIR --north DIR --out OUT.pkl

PART  nothing  the control: must give T4b again
      north    the second LiDAR: detector cars and points from the south LiDAR only
      track    cars are not linked over time: no smoothing, no heading from motion, no filled gaps, no pooled sweeps, no shared size or confidence
      calib    nothing changes here, the base was made with the shipped calibration
      road     no pooled road map: the road comes from each single sweep, as in propose.py without --roadmap
Leaving out the detector's cars needs no run: that version is t1_both.
"""
import os
import pickle
import sys

import numpy as np

import refit


def unlinked(props, times, a):
    """What assemble.tracked returns when every box stays as it was found."""
    return [np.c_[p[:, :10], p[:, 17]].astype(np.float32).reshape(-1, 11) for p in props]


def one_sweep_road(job):
    """refit.one with the road of this sweep, its 5th percentile where no cell has enough points, and v5's cells of 4 m."""
    from detect import cloud
    G, T = refit.G, refit.G.Q.T
    if not hasattr(T, "plain_fit"):
        T.CELL, T.plain_fit = 4.0, T.fit_box
    P = cloud(G.root, job[0], "both", G.north)[:, :3].astype(float)
    low = float(np.percentile(P[:, 2], 5))
    T.fit_box = lambda F, gmap, _, yaw, **k: T.plain_fit(F, gmap, low, yaw, **k)
    G.road = T.ground_map(P)
    return PLAIN_ONE(job)


PLAIN_ONE = refit.one


def main():
    part, dets = sys.argv[1], sys.argv[2]
    out, base, final = (sys.argv[sys.argv.index(k)+1] for k in ("--out", "--base", "--final"))
    assert part in ("nothing", "north", "track", "calib", "road"), part
    sys.path.insert(0, final)
    import mmcv
    d = pickle.load(open(dets, "rb"))
    assert d["args"]["lidars"] == ("south" if part == "north" else "both"), "the detector's cars come from other LiDARs"
    assert bool(d["args"]["road"]) == (part != "road"), "the detector's cars were found with another road"
    names = [r["metas"]["token"].rsplit("/", 1)[-1].split(".")[0] for r in mmcv.load(base)]
    d["args"]["lidars"], d["boxes"] = "both", {n: d["boxes"][n] for n in names}              # refit.py accepts "both" only; a short trial has fewer frames
    sys.argv[1:3] = [out+".dets"]
    pickle.dump(d, open(out+".dets", "wb"))
    if part == "north":
        import detect
        plain = detect.cloud
        detect.cloud = lambda root, frame, lidars, north: plain(root, frame, "south")
    if part == "track":
        import assemble
        assemble.tracked = unlinked
    if part == "road":
        refit.one = one_sweep_road
    refit.main()
    os.remove(out+".dets")


if __name__ == "__main__":
    main()

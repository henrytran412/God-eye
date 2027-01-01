"""Takes one part out of a COPY of version 11's programs. No label, no score. leave_out.sh makes the copy and runs it.

  python3 leave_out.py PART CODE        CODE = the copy, a folder with final/ and lidar_det/

PART  nothing     the control: no change, must give version 11 again
      north       the second LiDAR: its files become empty, so only the camera's own LiDAR gives points
      track       cars are not linked over time: no smoothing, no heading from motion, no filled gaps, no pooled sweeps, no shared size or confidence
      calib       the corrected camera calibration: the shipped one is used
      road        the pooled road map: the road comes from each single sweep, and the detector sees the cloud at its shipped height
      map         the repair of the road map, and
      directions  the driving directions: both are switches of alone.sh, so nothing changes here
"""
import json
import sys
from pathlib import Path

import numpy as np

UNLINKED = '''

# added by leave_out.py: what assemble.tracked returns when every box stays as it was found
import assemble
assemble.tracked = lambda props, times, a: [np.c_[p[:, :10], p[:, 17]].astype(np.float32).reshape(-1, 11) for p in props]
'''
ONE_SWEEP = '''

# added by leave_out.py: the road of this sweep, its 5th percentile where no cell has enough points, and v5's cells of 4 m
with_map = one


def one(job):
    from detect import cloud
    T = G.Q.T
    if not hasattr(T, "plain_fit"):
        T.CELL, T.plain_fit = 4.0, T.fit_box
    P = cloud(G.root, job[0], "both", G.north)[:, :3].astype(float)
    low = float(np.percentile(P[:, 2], 5))
    T.fit_box = lambda F, gmap, _, yaw, **k: T.plain_fit(F, gmap, low, yaw, **k)
    G.road = T.ground_map(P)
    return with_map(job)
'''


def without(path, *texts):
    s = path.read_text(encoding="utf-8")
    for t in texts:
        assert s.count(t) == 1, f"{path.name} has changed: {t}"
        s = s.replace(t, "")
    path.write_text(s, encoding="utf-8", newline="\n")


def add(path, text):
    """The program is imported by run_site.py, so a line after its end replaces a function above."""
    s = path.read_text(encoding="utf-8")
    assert "\ndef one(job):" in s and "assemble.tracked(" in s, f"{path.name} has changed"
    path.write_text(s+text, encoding="utf-8", newline="\n")


def main(part, code):
    steps, refit, site = code/"final"/"final_both.sh", code/"lidar_det"/"refit.py", code/"final"/"tumtraf.json"
    if part == "track":
        without(steps, " --heads heads.pkl --links links.pkl", " --track")
        add(refit, UNLINKED)
    elif part == "road":
        without(steps, ' --roadmap "$I/road_s03b.pkl"', ' --road "$I/road_s03b.pkl"')
        add(refit, ONE_SWEEP)
    elif part in ("north", "calib"):
        s = json.loads(site.read_text())
        if part == "calib":
            assert s.pop("calib")
        else:
            s["north"] = str((code/"no_north").resolve())
            (code/"no_north").mkdir()
            for i in range(*s["frames"]):
                np.save(code/"no_north"/f"{i:06d}.npy", np.zeros((0, 4), np.float32))
        site.write_text(json.dumps(s, indent=1))
    else:
        assert part in ("nothing", "map", "directions"), part


if __name__ == "__main__":
    main(sys.argv[1], Path(sys.argv[2]))

"""Regression checks on development data. Requires CHECKED_DATA and NORTH_ONLY."""
import os

import numpy as np

from .metrics import report
from .records import tumtraf


def main():
    root, north = os.environ["CHECKED_DATA"], os.environ["NORTH_ONLY"]
    # Published centre values with the checked rectangle, without and with north.
    for name, targets in (("r0_baseline", (6.45, 7.38)), ("k01_no_seeds", (42.50, 48.67)),
                          ("t1_both", (43.04, 49.78)), ("t4b", (48.65, 55.76))):
        for mode in ("all", "checked_range", "moderate"):
            frames = tumtraf(root, name, north, checked_range=mode == "checked_range",
                             moderate=mode == "moderate")
            for use_north, target in zip((False, True), targets):
                out = report(frames, north=use_north)
                overall, night = out["overall"], out["recordings"]["s04"]["global_limit"]
                expected = (3780, 68, 8) if mode == "moderate" else (5585, 79, 9)
                observed = overall["views"], overall["vehicles"], night["vehicles"]
                np.testing.assert_equal(observed, expected)
                np.testing.assert_equal(overall["frames"], 1620)
                np.testing.assert_equal(len(overall["per_vehicle"]), expected[1])
                if mode == "checked_range":
                    np.testing.assert_allclose(out["ap"]["centre"], target, atol=.05)
                if mode == "all" and use_north and name in ("t1_both", "t4b"):
                    np.testing.assert_allclose(night["recall"], 35.0 if name == "t1_both" else 65.8,
                                               atol=.05)
                print(name, mode, "north" if use_north else "south only", observed,
                      "centre %.4f night %.4f" % (out["ap"]["centre"], night["recall"]), flush=True)


if __name__ == "__main__":
    main()

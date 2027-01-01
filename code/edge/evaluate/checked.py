"""Reproduce the December scorer in its own process. Never use its eager pickle reader."""
import json
import os
from pathlib import Path
import sys

import numpy as np

from .records import predictions
from .metrics import ap


def main(names):
    # The reference imports its sibling scripts by bare name and reads the
    # development labels once at import. Set CHECKED_DATA and NORTH_ONLY first.
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]/"evaluate_checked"))
    import score_fixed as checked
    ev = checked.ev
    weights = ev.SUB["all"]
    for name in names:
        p = predictions(os.environ["CHECKED_DATA"], name)
        for old in (True, False):
            table = checked.tables(p, old=old)
            cd = table["cd"]
            keep = table.get("cdx", np.ones_like(cd["hit"]))
            centre = np.mean([ap(h[k], cd["ng"].sum(), True)
                              for h, k in zip(cd["hit"], keep)])
            values = checked.row(table, weights)
            if not np.isclose(centre, values[2], atol=1e-10, rtol=0):
                raise ValueError("Disagreement on checked centre matches")
            print(json.dumps(dict(name=name, rules="old" if old else "fixed",
                                  north=bool(checked.NORTH) and not old,
                                  d3=values[0], bev=values[1], centre=centre,
                                  recall=values[3])), flush=True)


if __name__ == "__main__":
    main(sys.argv[1:])

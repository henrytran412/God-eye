"""exp/score.py restricted to the scored frames; same arguments.

score.py's own s03 set (564-1596) contains the training frames. Here "all" is both scored
recordings pooled (1339-2159), "s03" is 1339-1596 and "s04" is 1597-2159. This reads target
labels and belongs to scoring only; nothing that trains imports it.
"""
import inspect

import score
from train_head import SCORE, SCORE_S03, SCORE_S04

score.SUBSETS = {k: (r.start - 540, r.stop - 540) for k, r in (("all", SCORE), ("s03", SCORE_S03), ("s04", SCORE_S04))}


def call(job):
    lo, hi, cut, tag = job
    if (lo, hi) == (0, 1620):                      # score.py spells its whole-split jobs this way
        lo, hi = score.SUBSETS["all"]
    return score.IOU(lo, hi, cut, tag)


if __name__ == "__main__":
    src = inspect.getsource(score.main)
    assert "pool.map(call," in src and "(0, 1620," in src, "score.py changed: this restriction no longer applies"
    score.call = call
    raise SystemExit(score.main())

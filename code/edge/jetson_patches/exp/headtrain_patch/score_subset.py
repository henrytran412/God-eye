"""exp/score.py restricted to the scored frames; same arguments.

score.py's own s03 set (564-1596) contains the training frames. Here "all" is both scored
recordings pooled (1339-2159), "s03" is 1339-1596 and "s04" is 1597-2159. This reads target
labels and belongs to scoring only; nothing that trains imports it.

Adapted to the fast scorer, which takes every frame set from score.SUBSETS. The original
evaluator (--official, --classes 3) spells its frames out, so it is refused here.
"""
import inspect
import sys

import score
from train_head import SCORE, SCORE_S03, SCORE_S04

score.SUBSETS = {k: (r.start - 540, r.stop - 540) for k, r in (("all", SCORE), ("s03", SCORE_S03), ("s04", SCORE_S04))}

if __name__ == "__main__":
    src = inspect.getsource(score.fast_iou) + inspect.getsource(score.fast_job)
    assert "SUBSETS" in src and "1620)}" not in src and "(0, 1620" not in src, "score.py changed: check the frame sets"
    assert not {"--official", "--classes", "--check"} & set(sys.argv), "only the fast scorer can be restricted"
    raise SystemExit(score.main())

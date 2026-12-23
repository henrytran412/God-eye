"""Are two prediction pickles identical? Exits 1 on any difference.

Compares, frame by frame and in order: token, number of boxes, class labels, all nine box
values and the score, exactly (no tolerance).

  python3 same.py a.pkl b.pkl [--sa N --sb N] [--n N]      N entries from entry sa of a and sb of b
"""
import argparse

import mmcv
import numpy as np


def differences(A, B):
    """First few differences between two lists of predictions, in words."""
    out = []
    if len(A) != len(B):
        return [f"{len(A)} against {len(B)} frames"]
    for i, (x, y) in enumerate(zip(A, B)):
        if x["metas"]["token"] != y["metas"]["token"]:
            out.append(f"frame {i}: token {x['metas']['token']} against {y['metas']['token']}"); continue
        p, q = x["boxes_3d"].tensor.numpy(), y["boxes_3d"].tensor.numpy()
        if p.shape != q.shape:
            out.append(f"frame {i}: {len(p)} against {len(q)} boxes"); continue
        for what, a, b in (("labels", x["labels_3d"].numpy(), y["labels_3d"].numpy()), ("boxes", p, q),
                           ("scores", x["scores_3d"].numpy(), y["scores_3d"].numpy())):
            if a.shape != b.shape or not np.array_equal(a, b):
                gap = np.abs(a.astype(float) - b).max() if a.shape == b.shape else np.nan
                out.append(f"frame {i}: {what} differ by up to {gap:.3g}")
    return out


if __name__ == "__main__":
    ap = argparse.ArgumentParser(); ap.add_argument("a"); ap.add_argument("b")
    ap.add_argument("--sa", type=int, default=0); ap.add_argument("--sb", type=int, default=0)
    ap.add_argument("--n", type=int, default=0, help="0: everything after sa and sb")
    a = ap.parse_args()
    A, B = mmcv.load(a.a)[a.sa:], mmcv.load(a.b)[a.sb:]
    if a.n:
        assert len(A) >= a.n and len(B) >= a.n, f"fewer than {a.n} entries: {len(A)}, {len(B)}"
        A, B = A[:a.n], B[:a.n]
    bad = differences(A, B)
    if bad or not A:
        print(f"DIFFERENT in {len(bad)} of {len(A)} frames:", *bad[:5], sep="\n  "); raise SystemExit(1)
    print(f"IDENTICAL {len(A)} frames, {sum(len(x['scores_3d']) for x in A)} boxes: tokens, labels, boxes and scores")

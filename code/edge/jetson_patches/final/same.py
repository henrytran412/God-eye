"""Are two prediction pickles the same boxes? python3 same.py a.pkl b.pkl [--sa N --sb N --n N]"""
import argparse
import mmcv
import numpy as np
ap = argparse.ArgumentParser(); ap.add_argument("a"); ap.add_argument("b")
ap.add_argument("--sa", type=int, default=0); ap.add_argument("--sb", type=int, default=0); ap.add_argument("--n", type=int, default=20)
a = ap.parse_args()
A, B = mmcv.load(a.a)[a.sa:a.sa + a.n], mmcv.load(a.b)[a.sb:a.sb + a.n]
assert len(A) == len(B) == a.n
dn, db, ds, n = 0, 0.0, 0.0, 0
for x, y in zip(A, B):
    p, q = x["boxes_3d"].tensor.numpy(), y["boxes_3d"].tensor.numpy()
    dn += abs(len(p) - len(q)); n += len(q)
    if len(p) == len(q) and len(p):
        db = max(db, np.abs(p - q).max()); ds = max(ds, np.abs(x["scores_3d"].numpy() - y["scores_3d"].numpy()).max())
print(f"SAME {a.n} frames, {n} boxes: count diff {dn}, max box diff {db:.2e}, max score diff {ds:.2e}")

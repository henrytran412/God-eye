"""Do two runs of the chain give the same? Arrays and tokens are compared, not file paths.

  python3 check_same.py new.props stored.props new.pkl stored.pkl      must be equal bit for bit
  python3 check_same.py a.pkl b.pkl                                    largest difference (the LiDAR detector's last digits vary on the GPU)
"""
import pickle
import sys

import mmcv
import numpy as np

same = lambda a, b: a.dtype == b.dtype and a.shape == b.shape and a.tobytes() == b.tobytes()
parts = lambda r: (r["boxes_3d"].tensor.numpy(), r["scores_3d"].numpy(), r["labels_3d"].numpy())

if __name__ == "__main__":
    c, d = (mmcv.load(p) for p in sys.argv[-2:]); assert len(c) == len(d) and all(x["metas"]["token"] == y["metas"]["token"] for x, y in zip(c, d)), "other frames"; n = sum(len(x["scores_3d"]) for x in c)
    if len(sys.argv) == 5:
        a, b = (pickle.load(open(p, "rb")) for p in sys.argv[1:3]); assert a["tokens"] == b["tokens"] and len(a["props"]) == len(b["props"]) and all(same(np.asarray(x), np.asarray(y)) for x, y in zip(a["props"], b["props"])), "proposals differ"
        assert all(all(map(same, parts(x), parts(y))) for x, y in zip(c, d)), "final boxes differ"; print(f"identical bytes: {sum(map(len, a['props']))} proposals and {n} final boxes in {len(c)} frames")
    else:
        odd = [i for i, (x, y) in enumerate(zip(c, d)) if len(x["scores_3d"]) != len(y["scores_3d"]) or not np.array_equal(parts(x)[2], parts(y)[2])]; E = [max(np.abs(p - q).max() if len(p) else 0 for p, q in zip(parts(x)[:2], parts(y)[:2])) for i, (x, y) in enumerate(zip(c, d)) if i not in odd]
        print(f"{n} boxes in {len(c)} frames; frames with another number or kind of boxes: {len(odd)}; largest difference elsewhere: {max(E, default=0):.6f}")

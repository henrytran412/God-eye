"""propose.py with its slowest parts replaced. Same arguments, same boxes.

  python3 propose_fast.py <the arguments of propose.py>
  python3 propose_fast.py --compare 8 <the arguments of propose.py>    old and new on every 8th frame, one process; writes no boxes

- With --roadmap, propose.frame still builds a road map from the sweep and then throws it away. That was the largest single cost.
- fusefit.fit is replaced by fusefit_fast.fit, project_boxes by one that adds a position part and a yaw part.
- Sweeps are kept in memory: pooled() reads the two previous ones again for every car. A live system has them anyway.
"""
import functools
import sys
import time

import numpy as np

import fusefit
import fusefit_fast
import propose as P


def project_boxes(X, Y, Z, yaw, w, l, h, K, l2c, W, H):
    """label_free_teacher.project_boxes without building every corner in 3D."""
    c, s = np.cos(yaw)[:, None], np.sin(yaw)[:, None]
    du = np.array([-1, -1, -1, -1, 1, 1, 1, 1]) * (l / 2); dv = np.array([-1, -1, 1, 1, -1, -1, 1, 1]) * (w / 2); dz = np.array([0, 1, 0, 1, 0, 1, 0, 1]) * h
    R, t = l2c[:3, :3], l2c[:3, 3]
    q = []
    for m, b in ((K[0, 0] * R[0] + K[0, 2] * R[2], K[0, 0] * t[0] + K[0, 2] * t[2]), (K[1, 1] * R[1] + K[1, 2] * R[2], K[1, 1] * t[1] + K[1, 2] * t[2]), (R[2], t[2])):
        q.append((m[0] * X + m[1] * Y)[:, None] + c * (m[0] * du + m[1] * dv) + s * (m[1] * du - m[0] * dv) + (m[2] * (Z + dz) + b))
    u, v, d = q; z = np.maximum(d, 1e-3)
    u, v = np.clip(u / z, 0, W - 1), np.clip(v / z, 0, H - 1)
    return np.stack([u.min(1), v.min(1), u.max(1), v.max(1)], 1), (d > 0.5).all(1)


OLD = dict(fit=fusefit.fit, project=P.T.project_boxes, ground=P.T.ground_map, load=P.load)
cached = functools.lru_cache(maxsize=4)(P.load)             # nothing in propose.py writes into a loaded sweep


def use(fast=True):
    fusefit.fit = fusefit_fast.fit if fast else OLD["fit"]
    P.T.project_boxes = project_boxes if fast else OLD["project"]
    P.T.ground_map = (lambda pts: {} if P.roads is not None else OLD["ground"](pts)) if fast else OLD["ground"]
    P.load = cached if fast else OLD["load"]


class Compare:
    """Stands in for the worker pool: old and new on every STEP-th frame."""
    STEP = 8

    def __init__(self, *a): pass
    def __enter__(self): return self
    def __exit__(self, *a): pass

    def map(self, f, frames, chunksize=1):
        fits = []

        def both(*k, **kw):                                  # every real fit, old against new, same inputs
            a, b = OLD["fit"](*k, **kw), fusefit_fast.fit(*k, **kw); fits.append((len(k[0]), *fusefit_fast.compare(a, b))); return a
        ids = list(frames)[::self.STEP]; f(ids[0]); ms = {}; rows = {}
        for name in ("old", "new"):
            use(name == "new"); ms[name] = []; rows[name] = []
            for i in ids:
                t = time.perf_counter(); rows[name].append(f(i)); ms[name].append(1e3 * (time.perf_counter() - t))
        use(False); fusefit.fit = both
        for i in ids:
            f(i)
        A, B = np.concatenate(rows["old"]), np.concatenate(rows["new"]); assert A.shape == B.shape and [len(r) for r in rows["old"]] == [len(r) for r in rows["new"]], "different number of boxes"
        d = np.array([fusefit_fast.compare(a[:7], b[:7]) for a, b in zip(A, B)]).reshape(-1, 2); rest = np.nanmax(np.abs(A[:, 7:] - B[:, 7:]))
        assert (np.isnan(A) == np.isnan(B)).all()
        F = np.array(fits)
        print(f"{len(ids)} frames, {len(A)} boxes ({int((A[:, 10] == 1).sum())} ground-plane): largest difference {d[:, 0].max():.6f} mm, {d[:, 1].max():.6f} deg, other columns {rest:.2g}")
        print(f"{len(F)} recorded fits, {int(F[:, 0].min())} to {int(F[:, 0].max())} points, {int((F[:, 0] < 10).sum())} with under 10: largest difference {F[:, 1].max():.6f} mm, {F[:, 2].max():.6f} deg")
        print("one process, ms a frame, median / mean / 95th: " + "; ".join(f"{k} {np.median(v):.0f} / {np.mean(v):.0f} / {np.percentile(v, 95):.0f}" for k, v in ms.items()), flush=True)
        assert d[:, 0].max() < 1 and d[:, 1].max() < .01 and rest < 1e-3 and F[:, 1].max() < 1 and F[:, 2].max() < .01, "different boxes"
        raise SystemExit(0)


if __name__ == "__main__":
    if sys.argv[1] == "--compare":
        Compare.STEP = int(sys.argv[2]); del sys.argv[1:3]
        P.get_context = lambda *_: type("Ctx", (), dict(Pool=Compare))
    use()
    raise SystemExit(P.main())

"""Self-checks for the camera-scale intrinsics, the face cost and the tracker."""
import numpy as np

import geom


def test_zoom():
    K = np.array([[1293., 0, 960], [0, 1293, 600], [0, 0, 1]]); s = 2183 / 1293
    p = np.array([3., -1, 30]); uv = (K @ p)[:2] / p[2]
    for x0, y0 in geom.tiles_for(1920, 1200, s):
        q = geom.zoom_K(K, s, x0, y0) @ p
        assert np.allclose(q[:2] / q[2], uv * s - [x0, y0])      # same pixel, seen in the window
        assert np.isclose(geom.zoom_K(K, s, x0, y0)[0, 0], 2183)
    T = geom.tiles_for(1920, 1200, s)
    assert T == [(0, 0), (1322, 0), (0, 946), (1322, 946)]
    pts = np.random.default_rng(0).uniform([0, 0], [1920 * s, 1200 * s], (500, 2))
    m = np.array([geom.margin(pts, t, 1920 * s, 1200 * s) for t in T])
    assert (m.max(0) > 0).all()                                  # some window sees every point
    for t, mt in zip(T, m):
        inside = (pts[:, 0] >= t[0]) & (pts[:, 0] <= t[0] + 1920) & (pts[:, 1] >= t[1]) & (pts[:, 1] <= t[1] + 1080)
        assert (inside <= (mt > -1)).all() and (mt[~inside] < 1).all()
    assert (geom.margin(np.array([[4000., 500]]), T[1], 1920 * s, 1200 * s) < 0).all()      # off the image
    # a car only the second window reports survives; one both report is counted once
    xy, mg, tl = np.array([[10., 0], [30, 0], [30.5, 0]]), np.array([5., 100, 40]), np.array([1, 0, 1])
    assert geom.cross_tile_nms(xy, mg, tl, 2.0).tolist() == [0, 1]


def test_faces():
    # a car at (30, 5) heading 0: the sensor sees its rear (x = 27.9) and its right side (y = 4.1)
    pts = np.r_[np.c_[np.full(20, 27.9), np.linspace(4.1, 5.9, 20)], np.c_[np.linspace(27.9, 32.1, 20), np.full(20, 4.1)]]
    X = np.array([30., 30.7, 29.3, 30]); Y = np.array([5., 5, 5, 5.6]); yaw = np.zeros(4)
    c = geom.face_cost(X, Y, yaw, 1.8, 4.2, pts)
    # depth errors cost their full size; the side seen at a grazing angle counts for little
    o = geom.face_cost(X, Y, yaw, 1.8, 4.2, pts, one_sided=True)      # too far costs, too near does not
    assert o[0] < 1e-6 and abs(o[1] - 0.7) < 0.02 and o[2] < 0.02
    assert c[0] < 0.02 and np.allclose(c[1:3], 0.7, atol=0.02) and 0.05 < c[3] < 0.3


def test_track():
    rng, t = np.random.default_rng(1), np.arange(60) * 0.1
    dets = []
    for k in range(60):
        rows = [[20 + 8 * t[k], 4, .6, .4, .8], [40, -10, .6, .4, .7]]
        if 25 <= k < 30:
            rows = rows[1:]                                       # the moving car is missed for 0.5 s
        d = np.array(rows); d[:, :2] += rng.normal(0, .4, (len(d), 2)); dets.append(d)
    tr = [x for x in geom.track(dets, t) if len(x["frames"]) > 10]
    assert len(tr) == 2 and all(len(x["frames"]) == 60 for x in tr)
    mv = max(tr, key=lambda x: x["state"][-1, 0])
    true = np.c_[20 + 8 * t, np.full(60, 4)]
    assert np.abs(mv["state"][:, :2] - true).mean() < 0.2          # below the 0.4 m input noise
    assert (mv["det"][25:30] == -1).all()
    y = geom.track_yaw(mv, np.full(60, np.pi / 2), np.ones(60))
    assert np.abs(np.rad2deg(y)).max() < 12                         # heading from motion, not the bad fits
    full, h = geom.lagged_states(mv, t, 1e9)
    assert np.allclose(full, mv["state"]) and (h == 59).all()          # all of the future: the offline smoother
    now, h = geom.lagged_states(mv, t, 0.0)
    assert (h == np.arange(60)).all() and np.allclose(now, [p[0] for p in mv["post"]])
    P = mv["post"]
    assert not geom.sure_speed(np.array([5., 0]), P[0][1]) and geom.sure_speed(P[20][0][2:], P[20][1])   # new track, then 2 s in
    pk = min(tr, key=lambda x: x["state"][:, 1].mean())
    assert geom.is_still(pk) and not geom.is_still(mv)
    assert np.allclose(geom.track_yaw(pk, np.full(60, 1.0), np.ones(60), guard=True), 1.0)   # noise is not a heading
    f = geom.fillable(mv["det"] >= 0, t, 0.35)
    assert not f.any() and geom.fillable(mv["det"] >= 0, t, 0.65)[25:30].all()   # 0.6 s gap: too long by default
    assert not geom.fillable(np.array([1, 0, 1, 1, 1], bool), t[:5], 1.0).any()     # one hit before it: unconfirmed
    assert np.isclose(abs(geom.axial_mean(np.array([.1, np.pi - .1]), np.ones(2))), 0, atol=1e-6)


def test_smooth():
    try:
        import roadmap                                                 # needs the board's packages
    except ImportError:
        print("road surface check skipped: no mmdet3d here"); return
    m = {(i, j): 0.01 * i - 0.0001 * j * j for i in range(5, 60) for j in range(-25, 25)}
    bad = {k: m[k] + 0.6 for k in list(m)[::5]}                        # a fifth of the cells hold a kerb or a car
    kept = roadmap.smooth({**m, **bad})
    far = {(i, j): 0.01 * 59 + 0.05 * (i - 59) - 0.0001 * j * j for i in range(60, 90) for j in range(-10, 10)}
    g = roadmap.grow({**m, **bad, **far}, {k: v for k, v in kept.items() if k[0] < 60})
    assert set(far) <= set(g) and not set(bad) & set(g)               # follows a slope change, not a step
    assert not set(bad) & set(kept) and len(kept) > 0.95 * (len(m) - len(bad))


if __name__ == "__main__":
    test_zoom(); test_faces(); test_track(); test_smooth(); print("ok")

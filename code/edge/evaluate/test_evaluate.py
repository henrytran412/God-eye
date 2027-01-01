"""Hand-computable cases. No dataset or calibration required."""
import math
import unittest

import numpy as np

from .bootstrap import bounds, draw, paired, weights
from .geometry import quality
from .matching import FP, IGNORE, build
from .metrics import ap, operating_point, report, without
from .records import detections, difficult, resolve


def box(key, x=0, kind="car", z=0, yaw=0):
    return [key, kind, x, 0, z, 3, 1, 2, yaw]


def frame(objs=(), dets=(), t=0., seq="a", **extra):
    return dict(seq=seq, frame=str(t), t=t, objs=objs, dets=dets, **extra)


class Cases(unittest.TestCase):
    def test_ignore(self):
        f = frame([box("a")], [box(.95, 10), box(.9, 10), box(.1)],
                  ignore=[box("i", 10), box("j")])
        t = build([f])
        for row in t.owner:
            self.assertEqual(list(row), [IGNORE, IGNORE, 0])
        self.assertEqual(report([f])["ap"]["centre"], 100)
        self.assertEqual(report([f])["ap"]["3d@0.5"], 100)

    def test_priority(self):
        # High score takes x=0 even though the lower score fits it better.
        f = frame([box("a"), box("b", 2.5)], [box(.1), box(.9, 1)])
        self.assertEqual(list(build([f]).owner[2]), [0, FP])
        self.assertEqual(list(build([f]).owner[4]), [0, FP])
        f["dets"] = [box(.1, 1), box(.9)]
        self.assertEqual(list(build([f]).owner[2]), [0, 1])

    def test_ties(self):
        a, b = box("a"), box("b", 2)
        p, q = box(.5, 1), box(.5)
        for labels in ([a, b], [b, a]):
            for dets in ([p, q], [q, p]):
                self.assertEqual(list(build([frame(labels, dets)]).owner[2]), [0, 1])
        self.assertEqual(build([frame([b, a], [p])]).owner[2, 0], 0)

    def test_duplicate(self):
        t = build([frame([box("a")], [box(.2), box(.1)])])
        self.assertEqual(list(t.owner[2]), [0, FP])
        self.assertEqual(operating_point(t)["false_alarms"], 1)

    def test_radius(self):
        t = build([frame([box("a", 5), box("b", 6)], [box(.9, 6), box(0, 5)])], radius=5)
        self.assertEqual(t.ids, [("a", "a")])
        self.assertEqual(list(t.score), [0])

    def test_nuscenes(self):
        # Precision interpolates from zero to 1/2. Sum (i-20)/200 for i=21..100.
        self.assertAlmostEqual(ap([0, 1], 1, True), 20.)
        self.assertAlmostEqual(ap([1], 2, True), 100*40/90)
        self.assertEqual(ap([1], 10, True), 0)

    def test_r40(self):
        self.assertEqual(ap([1], 3, False), 32.5)
        self.assertAlmostEqual(ap([0, 1, 1], 2, False), 100*2/3)

    def test_geometry(self):
        a = box(0)[2:]
        np.testing.assert_allclose(quality(a, box(0, yaw=math.pi/2)[2:]), [0, .2, .2])
        np.testing.assert_allclose(quality(a, box(0, z=1)[2:]), [0, 1/3, 1])
        np.testing.assert_allclose(quality(a, box(0, 3)[2:]), [-3, 0, 0])
        f = frame([box("a")], [box(.1, 1)])
        self.assertEqual(list(build([f]).owner[:, 0]), [FP, FP, 0, 0, 0, 0, 0, 0])
        f["dets"] = [box(.1, z=1)]
        self.assertEqual(list(build([f]).owner[4:, 0]), [FP, 0, 0, 0])

    def test_difficulty(self):
        row = ["Car", ".30", "1", "0", "0", "10", "80", "36"]
        self.assertFalse(difficult(row))
        for i, value in [(1, ".31"), (2, "2"), (7, "35")]:
            changed = row.copy()
            changed[i] = value
            self.assertTrue(difficult(changed))
        f = frame([box("d")], [box(.45)], exclude=["d"])
        t = build([f])
        self.assertEqual(t.ids, [])
        self.assertEqual(list(t.owner[4]), [IGNORE])

    def test_classes(self):
        kinds = ["Car", "Van", "Truck", "Bus", "Cyclist", "Motorcyclist", "Pedestrian"]
        f = frame([box(str(i), i, k) for i, k in enumerate(kinds)],
                  [box(.1, i, k) for i, k in enumerate(kinds)])
        self.assertEqual(len(build([f]).ids), 2)
        self.assertEqual(len(build([f]).score), 2)
        self.assertEqual(len(build([f], merged=True).ids), 6)
        self.assertEqual(len(build([f], merged=True).score), 6)

    def test_north(self):
        f = frame([], [box(.9, 1)], north=[box("n", 0, "VAN")])
        self.assertEqual(list(build([f]).owner[:, 0]), [FP, FP] + [IGNORE]*6)
        self.assertTrue(np.all(build([f], north=False).owner == FP))

    def test_empty(self):
        self.assertEqual(report([frame()])["overall"]["recall"], 0.)
        f = frame([box("x")], [box(.9, 10), box(.8, 20), box(.7)])
        self.assertEqual(operating_point(build([f]))["recall"], 0)
        self.assertEqual(operating_point(build([f, frame(t=1)]))["recall"], 100)

    def test_budget(self):
        f = frame([box("x")], [box(.7, 10), box(.7, 20), box(.7)])
        self.assertIsNone(operating_point(build([f]))["limit"])
        f["dets"][0][0] = .8
        other = frame(seq="b")
        out = report([other, f])["recordings"]["a"]
        self.assertEqual(out["global_limit"]["recall"], 100)
        self.assertEqual(out["local_limit"]["recall"], 0)

    def test_vehicle(self):
        fs = [frame([box("x"), box("z", 10)], [box(.9)]), frame([box("y")], t=.1)]
        r = report(fs)["overall"]
        self.assertEqual((r["vehicles"], r["never"], r["equal"]), (2, 1, 25.))
        self.assertAlmostEqual(r["recall"], 100/3)
        self.assertEqual(r["per_vehicle"][0]["ap_without"]["cd2"], 0)
        self.assertEqual(r["per_vehicle"][1]["ap_without"]["3d@0.5"], 50)

    def test_rematch(self):
        t = build([frame([box("x"), box("y", 1)], [box(.9)])])
        self.assertEqual(without(t, 0)["cd2"], 100)
        self.assertEqual(without(t, 0)["cd0.5"], 0)

    def test_full_rebuild(self):
        fs = [frame([box("x"), box("y", 1)], [box(.2), box(.8, .3), box(.7, 1)]),
              frame([box("x"), box("y", 2)], [box(.4, 2), box(.6, 1)], t=1)]
        t = build(fs)
        for i, (_, key) in enumerate(t.ids):
            expected = report([dict(f, exclude=[key]) for f in fs])["ap"]
            self.assertEqual(without(t, i), expected)

    def test_repeat(self):
        fs = [frame([box("x")], [box(.9)]), frame([box("x")], t=1)]
        sample = draw(build(fs), np.array([2, 1]))
        self.assertAlmostEqual(sample["recall"], 200/3)
        self.assertEqual(sample["bev@0.5"], 65.)
        self.assertAlmostEqual(sample["cd2"], 100*56/90)

    def test_scenes(self):
        keys = [("a", "1", 0), ("a", "2", .1), ("b", "1", 0)]
        w = weights(keys, None, 11, 20)
        self.assertTrue((w[:, 0] == w[:, 1]).all())
        self.assertTrue((w[:, 0]+w[:, 2] == 2).all())
        self.assertIn(2, w[:, 2])

    def test_seconds(self):
        keys = [("a", str(i), t) for i, t in enumerate([0, .1, .1, 1.9, 3.9])] + [("b", "0", 0)]
        w = weights(keys, 2, 11, 20)
        starts = np.random.default_rng(11).uniform(0, 4, (20, 3))[:, :2]
        for j, (_, _, t) in enumerate(keys[:5]):
            np.testing.assert_array_equal(w[:, j], (((t-starts) % 4) < 2).sum(axis=1))
        self.assertTrue((w[:, 5] == 1).all())

    def test_paired(self):
        t = build([frame([box("x")], [box(.2)]), frame(seq="b")])
        with self.assertRaises(ValueError):
            paired(t, t, 2, draws=9999)
        with self.assertRaises(ValueError):
            paired(t, build([frame([box("x", 1)], [box(.2)]), frame(seq="b")]), 2)
        self.assertTrue(bounds([-.1, -.1])["near_zero"])
        self.assertFalse(bounds([-1, 1])["near_zero"])
        out = paired(t, t, None)
        self.assertEqual(out["draws"], 10000)
        for result in out["intervals"].values():
            self.assertEqual((result["low"], result["high"], result["near_zero"]), (0., 0., True))

    def test_inputs(self):
        p = list(detections(([[1, 2, 3, 4, 5, 6, .7]], [.1], [0])))
        self.assertEqual(p[0], (.1, "car", 1, 2, 6, 5, 4, 6, .7))
        info = dict(scene_id="s", token="1", timestamp=3., tracking_id=["s_1", "s_2"],
                    gt_boxes=[[*p[0][2:], 0, 1], [10, 0, 0, 1, 1, 1, 0, 0, 0]],
                    gt_names=["barrier", "traffic_cone"], num_lidar_pts=[4, 2])
        fs = resolve([info], {("s", "1"): p})
        self.assertEqual(fs[0]["objs"][0], ["s_1", "van", *p[0][2:], 4])
        self.assertEqual(len(build(fs, merged=True).ids), 2)
        self.assertEqual(report(fs)["ap"]["3d@0.5"], 100)

"""Synthetic source-only scoring checks."""
import unittest

import numpy as np

import score


def box(x, p=.7):
    return [x, 0, x+30, 50, p]


def row(dets):
    return dict(size=[100, 200], labels=[[10, 0, 40, 50, 25, 0, 0],
                                        [70, 0, 100, 24, 55, 1, 0]],
                day=dets, dark=dets)


class Tests(unittest.TestCase):
    def test_ignore_duplicate_boundary(self):
        self.assertEqual(score.iou(box(10), box(20)), .5)
        a = [70, 0, 100, 24, .95]
        c = score.curve([row({"yolo": [box(10), a, box(20, .85)]})], "day", "yolo")
        self.assertEqual(list(c.label), [0, -1])
        self.assertEqual(c.hits(c.prefix(0)), {(0, 0)})

    def test_budget(self):
        c = score.curve([row({"df": [box(150, .99), box(10), box(150, .1)]})], "day", "df")
        self.assertEqual(c.prefix(0), 0)
        self.assertEqual(c.prefix(1), 2)
        self.assertEqual(c.prefix(2), 3)
        with self.assertRaises(ValueError):
            c.prefix(3)

    def test_union(self):
        dets = {"yolo": [box(10)], "rf": [box(11, .65), box(130, .3)]}
        self.assertEqual([b[0] for _, b in score.rank(dets, "yolo+rf", 0)], [10, 130])
        self.assertEqual([b[0] for _, b in score.rank(dets, "yolo+rf", 1)], [11, 130])

    def test_gain(self):
        # Each frame contains an extra hit before the same single false alarm.
        dets = {"yolo": [box(150, .3)], "rf": [box(10), box(150, .2)],
                "df": [box(150, .8), box(170, .5), box(10, .1)]}
        rows = [row(dets) for _ in range(3)]
        r = score.evaluate(rows, score.train(rows))
        self.assertEqual(r["day"]["rf"]["interval"], [100., 100.])
        self.assertEqual(r["dark"]["df"]["interval"], [0., 0.])
        self.assertEqual(r["dark"]["rf"]["fp"], 3)
        self.assertEqual(r["dark"]["rf"]["profile"]["mid"], 3)
        self.assertTrue(r["pass"]["rf"])
        self.assertFalse(r["pass"]["df"])

    def test_bootstrap(self):
        c = score.Curve(np.array([.9, .8, .7, .6]), np.array([0, 1, 0, 1]),
                        np.array([-1, 0, 0, -1]))
        # Repeating either frame uses both copies of its FP budget and label.
        self.assertEqual(score.interval(c, np.zeros(2, int), np.ones(2, int), np.ones(2, int)),
                         [100., 100.])


if __name__ == "__main__":
    unittest.main()

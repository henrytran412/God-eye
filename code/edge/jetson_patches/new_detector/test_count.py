"""Synthetic checks only. Run with python -B test_count.py."""
from pathlib import Path
import sys
from types import SimpleNamespace
import unittest
from unittest.mock import patch

import numpy as np

import count


def info(first=0, last=10, reach=0):
    values = count.track_info(np.array([[0., 0.], [reach, 0.]]), np.array([first, last]), 0, 10)
    return dict(emitted=101, **values)


class TestCount(unittest.TestCase):
    def test_vehicles(self):
        # Two RF boxes near one very low scoring car must both go.
        a = np.zeros((4, 10))
        a[:, 0] = [0, 10, 20, 30]
        b = np.array([[1, 0], [-1, 0], [10, 1], [21, 0], [30, 0], [2, 0]])
        classes = np.array([0, 1, 3, 2])
        self.assertEqual(count.new_cars(b, a, classes).tolist(),
                         [False, False, False, False, True, True])
        self.assertTrue(count.new_cars(b, a[:0], classes[:0]).all())
        self.assertEqual(count.new_cars(b[:0], a, classes).size, 0)

    def test_boundaries(self):
        self.assertTrue(info(reach=1.99)["stationary"])
        self.assertFalse(info(reach=2)["stationary"])
        self.assertFalse(info(first=1)["stationary"])
        self.assertTrue(info(first=1, last=9)["slack"])
        self.assertFalse(info(last=8.99)["slack"])

    def test_gate(self):
        tracks = {0: info(), 1: info(first=1), 2: info(reach=2)}
        def row(track, score=.4, points=5):
            return dict(track=track, score=score, points=points)
        rows = [row(0, .9)]*70 + [row(1)]*99 + [row(2, .35), row(2, .9, 4)]
        self.assertFalse(count.passed(count.summary(rows, tracks)))
        self.assertFalse(count.passed(count.summary(rows + [row(1)], tracks)))
        result = count.summary(rows + [row(2, .45)], tracks)
        self.assertTrue(count.passed(result))
        self.assertEqual(result["stationary"]["eligible"], 100)
        self.assertEqual(result["slack"]["eligible"], 1)
        self.assertEqual(result["above45"], 71)
        self.assertEqual(result["five45"], 70)
        self.assertFalse(count.passed(count.summary([], {})))

    def test_replay(self):
        import torch
        root = Path(__file__).resolve().parents[1]
        with patch.object(sys, "path", [str(root/"final"), str(root/"lidar_det"), *sys.path]), \
                patch.dict(sys.modules, {"mmcv": SimpleNamespace()}):
            import assemble
            import refit
            import frames
            with self.assertRaises(SystemExit):
                frames.numbers(["image/000539.jpg"])
            p = np.zeros((2, 19), np.float32)
            p[:, 0] = [20., 30.]
            p[:, 9] = [.5, .7]
            props = [p.copy() if i != 3 else p[:1].copy() for i in range(8)]
            rec = {"s04": (0, 8)}
            times = np.arange(8) * .1
            ids, tracks = count.identities(props, rec, times)
            self.assertEqual(sorted(t["hits"] for t in tracks.values()), [7, 8])
            self.assertEqual(len(ids[3]), 2)
            for row in props:
                row[:, 9] *= .6
            result = assemble.tracked(props, times, refit.opt(list(rec.values())))
            for matches, boxes in zip(ids, result):
                xy = np.array([v for _, v in matches], np.float32)
                np.testing.assert_array_equal(xy, boxes[:, :2])
            def make(boxes):
                return dict(boxes_3d=SimpleNamespace(tensor=torch.tensor(boxes[:, :9])),
                            scores_3d=torch.tensor(boxes[:, 9]), labels_3d=torch.tensor(boxes[:, 10]).long())
            base, other = make(result[0]), make(result[3])
            for keep in ([], [1]):
                joined = count.append(base, other, keep)
                for x, y, z in zip(count.arrays(base), count.arrays(other), count.arrays(joined)):
                    self.assertTrue(torch.equal(x, z[:2]) and torch.equal(z[2:], y[keep]))


if __name__ == "__main__":
    unittest.main()

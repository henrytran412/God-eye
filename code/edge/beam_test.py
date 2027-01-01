"""Does a car stand here? Count the laser beams that stop in a box and those that pass through it. No labels, no training.

A LiDAR says more than where its returns are: along every beam the space up to the return is empty (Hu et al., CVPR 2020,
arXiv 1912.04986, section 3.2). A car stops the beams; spray, leaves and an empty road let most of them through.

  hits, passed, silent = count(ranges, dirs, origin, box)      one sweep of one LiDAR; add the counts of both LiDARs
  aim() once and tally() per sweep do the same for a box that stays
  python code/edge/beam_test.py                                 self-check

ranges: distance per beam, 0 where nothing came back. dirs: unit vector per beam. origin: the LiDAR's place.
box: x, y, road height, length, width, heading of the car to look for. exp/t3/beams.py makes such range images.
"""
import numpy as np

# Set once by judgement, before any result: the inner part of a car, above the clutter near the road and below the windows' top.
INNER, LOW, HIGH = 0.8, 0.3, 1.2
BEFORE, BEHIND = 0.6, 0.3                # a return this far in front of or behind the inner box still belongs to the car


def entry_exit(dirs, origin, box):
    """Distance at which each beam enters and leaves the inner box; it misses the box where entry > exit."""
    x, y, road, l, w, yaw = box
    c, s = np.cos(yaw), np.sin(yaw)
    turn = np.array([[c, s, 0], [-s, c, 0], [0, 0, 1]])
    p = turn @ (np.asarray(origin, float) - [x, y, road + (LOW + HIGH) / 2])
    d = np.asarray(dirs, float) @ turn.T
    d = np.where(np.abs(d) < 1e-9, 1e-9, d)
    h = np.array([l * INNER, w * INNER, HIGH - LOW]) / 2
    a, b = (-h - p) / d, (h - p) / d
    return np.minimum(a, b).max(1), np.maximum(a, b).min(1)


def aim(dirs, origin, box):
    """The beams that cross the inner box, with entry and exit. The same for every sweep while the box stays."""
    near, far = entry_exit(dirs, origin, box)
    m = np.flatnonzero((far > near) & (near > 0))
    return m, near[m], far[m]


def tally(ranges, aimed):
    """Of one sweep: beams that stop in the car, that return from behind it, and that return nothing."""
    m, near, far = aimed
    r = np.asarray(ranges, float)[m]
    back = r > 0
    return np.array([(back & (r > near - BEFORE) & (r <= far + BEHIND)).sum(), (back & (r > far + BEHIND)).sum(), (~back).sum()])


def count(ranges, dirs, origin, box):
    return tally(ranges, aim(dirs, origin, box))


if __name__ == "__main__":
    az, el = np.meshgrid(np.deg2rad(np.arange(-20, 20, .176)), np.deg2rad(np.arange(-25, 0, .7)))
    D = np.stack([np.cos(el) * np.cos(az), np.cos(el) * np.sin(az), np.sin(el)], -1).reshape(-1, 3)
    o, box = np.array([0, 0, 7.]), (30., 2., 0., 4.3, 1.9, .3)
    road = -o[2] / D[:, 2]
    near, far = entry_exit(D, o, box)
    car = np.where(far > near, near + .1, road)
    assert count(road, D, o, box)[0] <= 2 and count(road, D, o, box)[1] > 20          # an empty road: all pass
    h, p, n = count(car, D, o, box)
    assert h > 20 and p == n == 0                                                      # a car: all stop
    assert count(np.where(far > near, 0, road), D, o, box)[2] == h                     # a wet black car: silence is not proof
    assert count(np.where(far > near, 10, road), D, o, box).sum() == 0                 # something nearer hides the place
    print("beam_test.py ok", (h, p, n))

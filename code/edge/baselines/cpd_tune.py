"""CPD's settings chosen on DAIR-V2X-I TRAINING sweeps, thinned to the density of our two LiDARs. No target sweep, no target label.

  python cpd_tune.py data DAIR/single-infrastructure-side WORK              reads the sweeps once, in 4 processes
  python cpd_tune.py run  CPD_REPOSITORY WORK [sweeps per mast]             every setting of the grid, in 4 processes
"""
import json
import shutil
import sys
from concurrent.futures import ProcessPoolExecutor
from itertools import product
from pathlib import Path

import numpy as np

import cpd_labels as adapter
from cpd_dair_check import cloud, quality

KEEP = .2507*1.723                                        # source_rank.py thins to our south LiDAR (9,508 of 37,930 points); both LiDARs give 1.723 times its points
PER_MAST, STILL_SWEEPS, FAR = 30, 100, 80                  # CPD's distance score ends at 80 m
# The grid, written down before the first run. First of each list: as published.
HEIGHT = [(.8, 1.), (.5, .5), (.3, .3)]                   # up to the first a group is "small", from the second on it can be a vehicle
GROUP = [(10, .5), (5, .5), (5, .8)]                      # points needed within a radius
NOISE_STILL = [(.2, False), (.4, False), (.4, True)]      # radius of the noise filter; still background removed first
GRID = list(product(HEIGHT, GROUP, NOISE_STILL))
GRID += [(h, (5, 1.2), (.4, True)) for h in HEIGHT]         # added after a technical trial on 5 sweeps, where the best radius was the largest


def split(dair):
    """Sweeps per mast: those that are scored, and others that show the still background."""
    info, train = json.loads((dair/"data_info.json").read_text()), set(json.loads((dair/"split_data.json").read_text())["train"])
    masts = {}
    for r in info:
        name = Path(r["pointcloud_path"]).stem
        if name in train:
            masts.setdefault(r["intersection_loc"], []).append(name)
    for m, names in sorted(masts.items()):
        scored = [names[i] for i in np.linspace(0, len(names)-1, PER_MAST).astype(int)]
        rest = [n for n in names if n not in scored] or names          # one mast has only 30 sweeps: they serve for both
        yield m, scored, [rest[i] for i in np.unique(np.linspace(0, len(rest)-1, STILL_SWEEPS).astype(int))]


def read(job):
    dair, work, mast, scored, others = job
    clouds = [cloud(dair/"velodyne"/f"{n}.pcd") for n in others]
    T, _ = adapter.road(np.concatenate(clouds[::10]))
    still = adapter.still(adapter.move(T, p) for p in clouds)
    for n in scored:
        p = cloud(dair/"velodyne"/f"{n}.pcd")
        p = adapter.move(T, p[np.random.default_rng(int(n)).random(len(p)) < KEEP])
        labels = [[*(float(o["3d_location"][k]) for k in "xyz"), *(float(o["3d_dimensions"][k]) for k in "lwh"), float(o["rotation"]), o["type"] in ("Car", "Van")]
                  for o in json.loads((dair/"label"/"virtuallidar"/f"{n}.json").read_text()) if o["type"] in ("Car", "Van", "Truck", "Bus")]
        g = np.array(labels).reshape(-1, 8)
        g[:, :3] = adapter.move(T, g[:, :3])
        np.savez(work/f"{n}.npz", p=p.astype(np.float32), moving=~adapter.on_still(still, p), g=g, mast=mast)
    return f"{mast}: {len(scored)} sweeps scored, {len(others)} for the background, which holds {np.mean([1-np.load(work/f'{n}.npz')['moving'].mean() for n in scored]):.0%} of their points"


def counts(b, g):
    """Right boxes (BEV IoU 0.5 with a car, one to one), boxes, cars. Boxes on a truck or bus count neither for nor against."""
    g = g[np.hypot(g[:, 0], g[:, 1]) < FAR]
    car = g[:, 7] == 1
    if not len(g):
        return 0, 0, 0
    side, near = np.arctan2(g[:, 1], g[:, 0]), np.hypot(b[:, 0], b[:, 1]) < FAR
    turn = np.arctan2(b[:, 1], b[:, 0])
    b = b[near & (turn > side.min()-.02) & (turn < side.max()+.02)]                         # labels exist only in the camera's picture
    q = np.array([[quality(tuple(x), tuple(y[:7]))[2] for y in g] for x in b]).reshape(len(b), len(g))
    right = on_big = 0
    for i, j in sorted(np.argwhere(q >= .5).tolist(), key=lambda c: -q[c[0], c[1]]):
        if q[i, j] >= .5:                                 # neither of the two is taken yet
            right, on_big = right+car[j], on_big+(not car[j])
            q[i], q[:, j] = -1, -1
    return right, len(b)-on_big, car.sum()


def one(job):
    repo, work, k, names = job
    (small, vehicle), (points, radius), (noise, still) = GRID[k]
    out = []
    for n in names:
        z, folder = np.load(work/f"{n}.npz"), work/f"run{k}"/n
        p = z["p"][z["moving"] | (not still)]
        adapter.write(folder, "scene", [p], np.eye(4))
        adapter.run(repo, folder, "scene", small=small, vehicle=vehicle, points=points, radius=radius, noise=noise)
        kind, _, b = next(adapter.result(folder, "scene"))
        out.append(counts(b[kind == "Vehicle"], z["g"]))
        shutil.rmtree(folder)
    return k, out


def main(what, *a):
    if what == "data":
        dair, work = Path(a[0]), Path(a[1])
        work.mkdir(parents=True)
        with ProcessPoolExecutor(4) as ex:
            print(*ex.map(read, [(dair, work, *m) for m in split(dair)]), sep="\n")
        return
    repo, work, names = a[0], Path(a[1]), sorted(Path(a[1]).glob("*.npz"))
    masts = {}
    for f in names:
        masts.setdefault(str(np.load(f)["mast"]), []).append(f.stem)
    names = [n for v in masts.values() for n in v[:int(a[2]) if len(a) > 2 else None]]
    jobs = [(repo, work, k, names[i::3]) for k in range(len(GRID)) for i in range(3)]
    N = {}
    with ProcessPoolExecutor(4) as ex:
        for k, out in ex.map(one, jobs):
            N.setdefault(k, []).extend(out)
    N = np.array([N[k] for k in range(len(GRID))], float)                                    # setting, sweep, (right, boxes, cars), sweeps in the same order
    f1 = lambda s: 200*s[..., 0]/np.maximum(s[..., 1]+s[..., 2], 1)
    total, w = N.sum(1), np.random.default_rng(0).multinomial(N.shape[1], np.ones(N.shape[1])/N.shape[1], 2000)
    best, draws = f1(total).argmax(), f1(np.einsum("ds,ksc->kdc", w, N))
    print(f"{N.shape[1]} sweeps, {int(total[0, 2])} cars within {FAR} m\nsmall up to, vehicle from | points, radius | noise radius, still background removed | boxes, precision, recall, F1 (95% interval) | F1 minus the best")
    for k in np.argsort(-f1(total)):
        lo, hi = np.percentile(draws[k], [2.5, 97.5])
        dl, dh = np.percentile(draws[k]-draws[best], [2.5, 97.5])
        print(GRID[k], f"| {int(total[k, 1])} {100*total[k, 0]/max(total[k, 1], 1):.1f} {100*total[k, 0]/total[k, 2]:.1f} {f1(total[k]):.1f} ({lo:.1f} to {hi:.1f}) | {f1(total[k])-f1(total[best]):+.1f} ({dl:+.1f} to {dh:+.1f})", "<- published" if k == 0 else "")
    (work/"grid.json").write_text(json.dumps(dict(grid=GRID, counts=N.tolist())))


if __name__ == "__main__":
    main(*sys.argv[1:])

"""Vehicles inside our camera's picture that only the north LiDAR's label files hold. Frames 540-2159, or those of span.py.

A north label is paired one-to-one with a south label (cars, vans, trucks, buses) by centre distance, nearest first, up to 2.5 m.
What stays unpaired and projects into the picture is written. score_fixed.py lets the cars among them count neither for nor against.
An object that cannot be used (usable.py) is skipped and written to skipped_<file name>. A missing point count is no reason: it is only printed.

  python make_north_only.py raw/dataset/TUMTraf north_to_south.json $CHECKED_DATA/north_only.json      transforms from align_lidars.py
"""
import json, os, pathlib, sys
import numpy as np
from span import END, FIRST, SEQS
from usable import objects, unusable
KINDS = (("CAR", "VAN", "EMERGENCY_VEHICLE"), ("TRUCK", "BUS", "TRAILER"))
def corners(x, y, z, l, w, h, yaw):
    c, s = np.cos(yaw), np.sin(yaw); return np.array([[x+c*a*l/2-s*e*w/2, y+s*a*l/2+c*e*w/2, z+u*h/2] for a in (1, -1) for e in (1, -1) for u in (1, -1)])
def main(root, transforms, dst):
    T = np.array(json.load(open(transforms))["s03"]); stamp = lambda p: int(p.name[:10])+int(p.name[11:20])*1e-9; out, res, skipped = {}, [], []
    for q in SEQS:
        # by name, not by time: some files are 1 ns apart, which a float cannot hold, and then the disk's order decided
        N = sorted((pathlib.Path(root)/f"a9_dataset_r02_{q}"/f"a9_dataset_r02_{q}"/"labels_point_clouds"/"s110_lidar_ouster_north").glob("*.json")); tn = np.array([stamp(p) for p in N])
        for r in json.load(open(f"{os.environ['CHECKED_DATA']}/obj_{q}.json")):
            if not FIRST <= r["frame"] < END: continue
            p = N[int(np.abs(tn-r["t"]).argmin())]; sx = np.array([o[2:4] for o in r["objs"] if o[1] in ("Car", "Van", "Truck", "Bus")]).reshape(-1, 2)
            R, t, K = map(np.array, (r["R"], r["tr"], r["K"])); cand = []
            for k, od in objects(p).items():
                why = unusable(od, KINDS[0]+KINDS[1])
                if why: skipped.append([r["frame"], "north", k, od.get("type"), why])
                if why or why is None: continue
                v = od["cuboid"]["val"]; c = T[:3, :3]@np.array(v[:3])+T[:3, 3]; yaw = 2*np.arctan2(v[5], v[6])+np.arctan2(T[1, 0], T[0, 0])
                n = next((x["val"] for x in od["cuboid"].get("attributes", {}).get("num", []) if x.get("name") == "num_points"), 0); cand.append((k, od["type"], c[0], c[1], c[2]+5.23, v[7], v[8], v[9], yaw, n))
            d = np.linalg.norm(np.array([c[2:4] for c in cand]).reshape(-1, 1, 2)-sx[None], axis=2) if len(cand) and len(sx) else np.zeros((len(cand), 0)); free = set(range(len(cand)))
            while d.size and d.min() < 2.5: i, j = np.unravel_index(d.argmin(), d.shape); free.discard(int(i)); res.append(d[i, j]); d[i] = np.inf; d[:, j] = np.inf
            for i in free:
                c = cand[i]; X = corners(*c[2:9])@R.T+t
                if X[:, 2].max() <= .1: continue
                uv = X[X[:, 2] > .1]@K.T; uv = uv[:, :2]/uv[:, 2:]; b = [max(uv[:, 0].min(), 0), max(uv[:, 1].min(), 0), min(uv[:, 0].max(), 1920), min(uv[:, 1].max(), 1200)]
                if b[2] > b[0] and b[3] > b[1]: out.setdefault(r["frame"], []).append([c[0], *c[1:], *map(float, b), q])
    dst = pathlib.Path(dst); json.dump(out, open(dst, "w")); json.dump(skipped, open(dst.with_name(f"skipped_{dst.name}"), "w")); L = [o for v in out.values() for o in v]
    print("distance between paired labels: median %.2f m, 90%% %.2f m" % (np.median(res), np.quantile(res, .9)) if res else "no label is paired"); print(f"SKIPPED {len(skipped)}: {skipped}" if skipped else "none skipped")
    for q in SEQS:
        for ty in KINDS: M = [o for o in L if o[-1] == q and o[1] in ty]; print(q, "/".join(ty), len(M), "sightings of", len({o[0] for o in M}), "vehicles; with 5 or more north points", sum(o[9] >= 5 for o in M))
if __name__ == "__main__": main(*sys.argv[1:4])

"""How many different cars does each system find? Runs on the PC, development frames only.

One parked or waiting car can supply hundreds of hits, so frame counts mislead. Uses the
OpenLABEL object ids; a car counts as found when a car box is within 2 m of it, one-to-one,
in at least 10 frames.

  python distinct_cars.py --labels raw/dataset/TUMTraf name=preds.pkl ...
"""
import argparse
import json
import pathlib
import sys

import numpy as np

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent))
import bootstrap_ci as B

ap = argparse.ArgumentParser(); ap.add_argument("--labels", required=True); ap.add_argument("systems", nargs="+")
a = ap.parse_args()
files = sorted(pathlib.Path(a.labels).glob("a9_dataset_r02_s0*/a9_dataset_r02_s0*/labels_point_clouds/" + B.LID + "/*.json"))[540:2160]
G = []
for f in files:
    ol = json.loads(f.read_text(encoding="utf-8"))["openlabel"]
    T = np.array(ol["coordinate_systems"][B.CAM]["pose_wrt_parent"]["matrix4x4"]).reshape(4, 4)
    ip = ol["streams"][B.CAM]["stream_properties"]["intrinsics_pinhole"]; K = np.array(ip["camera_matrix_3x4"]).reshape(3, 4)[:, :3]
    row = []
    for uid, ob in next(iter(ol["frames"].values())).get("objects", {}).items():
        od = ob["object_data"]; c = od.get("cuboid", {}).get("val")
        if c and od["type"] in B.CAR_TYPES and B.in_range(np.array([c[:2]]))[0] and B._in_image(
                c, T[:3, :3], T[:3, 3], K, int(ip["width_px"]), int(ip["height_px"])):
            row.append((uid, c[0], c[1]))
    G.append(row)
seq = np.array([f.parents[2].name[-3:] for f in files])
for spec in a.systems:
    name, path = spec.split("=", 1); out = B.load_outputs(path); out = out[540:] if len(out) == 2160 else out
    seen, hits = {}, {}
    for i, (row, (b, s, l)) in enumerate(zip(G, out)):
        b, s = b.reshape(-1, 9)[l == 0], s[l == 0]; free = [True] * len(row)
        for u, *_ in row:
            seen[seq[i], u] = seen.get((seq[i], u), 0) + 1
        for k in np.argsort(-s, kind="stable"):
            d = [np.hypot(b[k, 0] - x, b[k, 1] - y) if free[j] else np.inf for j, (_, x, y) in enumerate(row)]
            if d and min(d) < 2:
                j = int(np.argmin(d)); free[j] = False; hits[seq[i], row[j][0]] = hits.get((seq[i], row[j][0]), 0) + 1
    print(f"{name:<22}" + "  ".join(f"{q}: {sum(v >= 10 for (p, _), v in hits.items() if p == q)} of "
          f"{sum(p == q and v >= 10 for (p, _), v in seen.items())} cars" for q in ("s03", "s04")))

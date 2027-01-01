"""Frames 540-2159, or those of span.py (the files of other frames are never opened): every object the converter kept, in label-file order, plus calibration.
An object that cannot be used (usable.py) is skipped and written to skipped_<file name> beside the output.

  python make_objects.py raw/dataset/TUMTraf s03 $CHECKED_DATA/obj_s03.json
"""
import json, pathlib, sys, math, re
from span import END, FIRST, SEQS, START
from usable import objects, unusable
src, seq = pathlib.Path(sys.argv[1]), sys.argv[2]; off = START[seq]; assert seq in SEQS, f"{seq} has none of the chosen frames"
CAM = "s110_camera_basler_south1_8mm"; out, skipped = [], []; DZ = 5.23
MAP = {"CAR": "Car", "VAN": "Van", "TRUCK": "Truck", "TRAILER": "Truck", "BUS": "Bus", "PEDESTRIAN": "Pedestrian", "BICYCLE": "Cyclist", "MOTORCYCLE": "Motorcyclist", "EMERGENCY_VEHICLE": "Car"}
fs = sorted(src.glob(f"a9_dataset_r02_{seq}/a9_dataset_r02_{seq}/labels_point_clouds/s110_lidar_ouster_south/*.json"))
for i, p in enumerate(fs):
    if not FIRST <= off+i < END: continue
    a, b = re.match(r"(\d+)_(\d+)", p.name).groups(); ol = json.loads(p.read_text(encoding="utf-8"))["openlabel"]
    T = ol["coordinate_systems"][CAM]["pose_wrt_parent"]["matrix4x4"]; T = T if isinstance(T[0], list) else [T[4*r:4*r+4] for r in range(4)]
    ip = ol["streams"][CAM]["stream_properties"]["intrinsics_pinhole"]; K = ip["camera_matrix_3x4"]; K = [r[:3] for r in K] if isinstance(K[0], list) else [K[4*r:4*r+3] for r in range(3)]
    W, H = int(ip["width_px"]), int(ip["height_px"]); R = [r[:3] for r in T[:3]]; t = [T[r][3] - DZ*T[r][2] for r in range(3)]
    rec = dict(frame=off+i, seq=seq, t=int(a)+int(b)/1e9, R=R, tr=t, K=K, objs=[])
    for k, od in objects(p).items():
        why = unusable(od, MAP)
        if why: skipped.append([off+i, "south", k, od.get("type"), why])
        if why or why is None: continue
        c = od["cuboid"]["val"]; ty = MAP[od["type"]]
        x, y, z, qx, qy, qz, qw, l, w, h = c[:10]; z += DZ; yaw = math.atan2(2*(qw*qz+qx*qy), 1-2*(qy*qy+qz*qz)); cs, sn = math.cos(yaw), math.sin(yaw); us, vs = [], []
        for e in (1, -1):
            for f in (1, -1):
                for g in (1, -1):
                    P = (x+cs*e*l/2-sn*f*w/2, y+sn*e*l/2+cs*f*w/2, z+g*h/2); q = [sum(R[r][j]*P[j] for j in range(3))+t[r] for r in range(3)]
                    if q[2] > .1: v = [sum(K[r][j]*q[j] for j in range(3)) for r in range(3)]; us.append(v[0]/v[2]); vs.append(v[1]/v[2])
        if us and min(W, max(us)) > max(0, min(us)) and min(H, max(vs)) > max(0, min(vs)): rec["objs"].append([k, ty, x, y, z, l, w, h, yaw])
    out.append(rec)
dst = pathlib.Path(sys.argv[3]); json.dump(out, open(dst, "w")); json.dump(skipped, open(dst.with_name(f"skipped_{dst.name}"), "w"))
print(seq, len(out), "frames", sum(len(r["objs"]) for r in out), "objects;", f"SKIPPED {len(skipped)}: {skipped}" if skipped else "none skipped")

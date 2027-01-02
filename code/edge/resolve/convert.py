"""RESOLVE recordings in the layout of tumtraf_to_dair.py, so the same pipeline reads them. Never reads a label.

Three things differ from TUMTraf and are settled here:
  view       our pipeline looks along +x from the LiDAR. Every scan is first moved into the reference recording's frame,
             because the masts bend. Then one fixed step per camera turns it about the vertical until the camera looks to +x,
             puts the camera's own LiDAR at the origin and lifts the road at the junction to ROAD_Z, as at TUMTraf. Cameras 2
             and 4 belong to ouster128b, cameras 1 and 3 to ouster128. So one road map and one background serve all recordings.
  time       each scan takes the picture that shows the same moment by work/clock.json, not by file order.
  calibration  work/calibration.json (prepare.py): pose and focal length for this very recording, because the masts bend.
             ouster128 is put right against ouster128b before the two are joined; the shipped fused file is not used.

The folder must be a new one: old files among new ones would go unnoticed. files.sha256 lists every file of it, and site.json holds the hash of that
list, of the set-up and of the code that made it. ours.sh and site.sh check all of it before they start.

The folder is complete for run_site.py: velodyne/ holds the camera's own LiDAR, north/ the other one (x y z brightness, as
north_points.py writes it for TUMTraf), road.pkl and bg.pkl the maps of prepare.py, site.json what differs from TUMTraf.
Brightness is multiplied by one factor for the place (bright.py), so that its median inside the picture is DAIR's.
Nine recordings have 20 scans a second. Every second one is used, chosen by the clock, because our constants count scans and every recording
shall count by its seconds. In all others the smallest gap is 0.0997 s, so they lose none.

Frames are numbered from FIRST on: TUMTraf uses 0-2159, and its first 540 are guarded. frame_index.json is padded so that
frame n is its n-th entry, and "source" carries a three-letter recording code and the scan time, as frames.py expects. The pieces for the
driving directions start at LEARN instead, so no frame of a test run has the number of one of them (places.py leaves out by number).

  python convert.py <RESOLVE folder> <out folder> <camera 1-4> day|night|test|open|directions:<piece>|recording ...        (choose.py)
"""
import hashlib
import json
import pathlib
import pickle
import sys
from concurrent.futures import ThreadPoolExecutor

import numpy as np

from choose import chosen
from data import at, stamp
from lidars import REF

FIRST, LEARN, EACH, ROAD_Z, MAX_GAP, MIN_STEP = 3000, 100000, 2000, -2.25, 0.06, 0.075         # s: a scan without a picture this near is left out
OWN = {1: "ouster128", 2: "ouster128b", 3: "ouster128", 4: "ouster128b"}


def level(K, R, t, origin, road):
    """4x4 from the reference frame to the camera's view frame."""
    a = R.T @ [0, 0, 1]; y = -np.arctan2(a[1], a[0]); c, s = np.cos(y), np.sin(y); V = np.eye(4); V[:3, :3] = [[c, -s, 0], [s, c, 0], [0, 0, 1]]
    V[:3, 3] = V[:3, :3] @ -np.array([origin[0], origin[1], 0]) + [0, 0, ROAD_Z - road]; return V


def view(root, k):
    c = json.load(open(at(root).work / "calibration.json"))[REF]; return level(*(np.array(c[str(k)][x]) for x in "KRt"), c["origin"][OWN[k]], c["road"])


def ten(names):
    """At most ten scans a second: a scan less than MIN_STEP after the last one kept is left out."""
    out = []
    for s in names:
        if not out or stamp(s) - stamp(out[-1]) >= MIN_STEP: out.append(s)
    return out


def write_pcd(path, p):
    n = len(p); head = ("# .PCD v0.7 - Point Cloud Data file format\nVERSION 0.7\nFIELDS x y z intensity\nSIZE 4 4 4 4\nTYPE F F F F\nCOUNT 1 1 1 1\n"
                        f"WIDTH {n}\nHEIGHT 1\nVIEWPOINT 0 0 0 1 0 0 0\nPOINTS {n}\nDATA binary\n")
    path.write_bytes(head.encode() + np.ascontiguousarray(p, np.float32).tobytes())


def main(root, out, k, recs):
    D = at(root); out = pathlib.Path(out); out.mkdir(parents=True); clock, cal, C = (json.load(open(D.work / f"{n}.json")) for n in ("clock", "calibration", "catalogue")); first = LEARN + EACH * int(recs[0].partition(":")[2]) if recs[0].startswith("directions:") else FIRST; n, index, info = first, [None] * first, []
    recs = [r for x in recs for r in (chosen(C, x) if x in ("day", "night", "test", "open") or x.startswith("directions:") else [x])]; assert 0 < len(recs) < 1000 and len(set(recs)) == len(recs), "no recording, or one twice"; own = OWN[k]; other = "ouster128" if own[-1] == "b" else "ouster128b"
    for d in ("image", "velodyne", "north", "calib/camera_intrinsic", "calib/virtuallidar_to_camera", "label/camera", "label/virtuallidar"): (out / d).mkdir(parents=True, exist_ok=True)
    V = view(root, k); factor = json.load(open(D.work / "brightness.json"))["factor"]
    for m, r in enumerate(recs):
        c = cal[r]; K, R, t = (np.array(c[str(k)][x]) for x in "KRt"); M = V @ np.array(c["to_reference"]); I = np.linalg.inv(M); R2, t2 = R @ I[:3, :3], R @ I[:3, 3] + t; fix = np.array(c["ouster128"]); every = sorted(set(D.names(r, own)) & set(D.names(r, other))); names = ten(every)
        pics = D.names(r, f"axis{k}"); tp = D.times(r, f"axis{k}") - clock[r][str(k)]["gap_both"]; used = 0
        def cloud(l, s):
            p = D.cloud(r, l, s).copy(); p = p[np.isfinite(p).all(1)]; p[:, 3] *= factor; A = M @ fix if l == "ouster128" else M; p[:, :3] = p[:, :3] @ A[:3, :3].T + A[:3, 3]; return p
        for s in names:
            j = int(np.abs(tp - stamp(s)).argmin())
            if abs(tp[j] - stamp(s)) > MAX_GAP: continue
            f = f"{n:06d}"; (out / "image" / f"{f}.jpg").write_bytes(D.raw(r, f"axis{k}_sync/{pics[j]}")); write_pcd(out / "velodyne" / f"{f}.pcd", cloud(own, s)); np.save(out / "north" / f"{f}.npy", cloud(other, s).astype(np.float32))
            (out / "calib/camera_intrinsic" / f"{f}.json").write_text(json.dumps(dict(height=1080, width=1920, cam_D=[0.0] * 5, cam_K=K.ravel().tolist(), P=np.c_[K, np.zeros(3)].ravel().tolist())))
            (out / "calib/virtuallidar_to_camera" / f"{f}.json").write_text(json.dumps(dict(rotation=R2.tolist(), translation=t2.reshape(3, 1).tolist())))
            for l in ("camera", "virtuallidar"): (out / "label" / l / f"{f}.json").write_text("[]")
            index.append(dict(image_path=f"image/{f}.jpg", frame=f, recording=r, picture=pics[j], picture_minus_scan_ms=round(1e3 * (tp[j] - stamp(s)), 1), source=f"resolve_{m:03d}/{own}/{s[:10]}_{s[11:20]}_{own}.bin")); n += 1; used += 1
            info.append({a: f"{b}/{f}{e}" for a, b, e in (("image_path", "image", ".jpg"), ("pointcloud_path", "velodyne", ".pcd"), ("calib_camera_intrinsic_path", "calib/camera_intrinsic", ".json"),
                         ("calib_virtuallidar_to_camera_path", "calib/virtuallidar_to_camera", ".json"), ("label_camera_std_path", "label/camera", ".json"), ("label_lidar_std_path", "label/virtuallidar", ".json"))})
        print(f"{r}: {used} of {len(names)} scans with a picture" + (f" (every second of {len(every)})" if len(names) < len(every) else "") + f", code {m:03d}, frames {n - used}-{n - 1}, picture {clock[r][str(k)]['gap_both']:.3f} s ahead", flush=True)
    assert first == FIRST or n - first <= EACH, "a piece runs into the next one's numbers"
    (out / "frame_index.json").write_text(json.dumps(index)); (out / "data_info.json").write_text(json.dumps(info)); (out / "tumtraf-split-data.json").write_text(json.dumps(dict(train=[], val=[x["frame"] for x in index if x], test=[])))
    maps = D.work / f"pipeline_cam{k}"; (out / "road.pkl").write_bytes((maps / "road.pkl").read_bytes()); z = np.load(maps / "bg.npz"); one = dict(size=float(z["size"]), keys=z["keys"]); pickle.dump({f"{m:03d}": one for m in range(len(recs))}, open(out / "bg.pkl", "wb"))
    sha = lambda p: hashlib.sha256(p.read_bytes()).hexdigest(); F = sorted(p for p in out.rglob("*") if p.is_file()); (out / "files.sha256").write_bytes("".join(f"{h}  {p.relative_to(out).as_posix()}\n" for h, p in zip(ThreadPoolExecutor(6).map(sha, F), F)).encode())
    (out / "site.json").write_text(json.dumps(dict(place="RESOLVE", camera=k, frames=[first, n], picture=[1920, 1080], brightness_factor=factor,
        setup={p.relative_to(D.work).as_posix(): sha(p) for p in (*(D.work / f"{n}.json" for n in ("calibration", "clock", "brightness", "catalogue")), maps / "road.pkl", maps / "bg.npz")},
        maps={n: sha(out / n) for n in ("road.pkl", "bg.pkl")}, files=sha(out / "files.sha256"),
        code={n: sha(pathlib.Path(__file__).resolve().parent / n) for n in ("convert.py", "choose.py", "data.py", "lidars.py")}), indent=1))          # with which set-up and code these files were made


if __name__ == "__main__":
    K = np.diag([2600, 2600, 1.0]); K[:2, 2] = 960, 540; a = np.radians(137); R = np.array([[np.sin(a), -np.cos(a), 0], [0, 0, -1], [np.cos(a), np.sin(a), 0]]); t = -R @ [-7, -15, 2.3]          # self-check: same pixels, looks along +x
    V = level(K, R, t, np.array([1.0, 2, 0]), -5.5); I = np.linalg.inv(V); R2, t2 = R @ I[:3, :3], R @ I[:3, 3] + t; p = np.array([-29.0, 5, -5.5]); q = V[:3, :3] @ p + V[:3, 3]; assert np.allclose(R @ p + t, R2 @ q + t2) and np.allclose((R2.T @ [0, 0, 1])[1], 0) and (R2.T @ [0, 0, 1])[0] > 0 and np.isclose(q[2], ROAD_Z)
    main(sys.argv[1], sys.argv[2], int(sys.argv[3]), sys.argv[4:])

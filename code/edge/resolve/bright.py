"""LiDAR brightness at the three places, measured the same way: median of the whole cloud, and of the points inside the picture that
the detector can use (0 to 102.4 m ahead, 51.2 m to the sides). No labels.

The rule for a new place: its brightness is multiplied by DAIR's median inside the picture over its own, both LiDARs together, main
camera. One factor for the place and not one per recording: a wet road is darker, and the detectors may see that.

  python bright.py dair <single-infrastructure-side>         every 126th training sweep
  python bright.py tumtraf <converted folder> [north folder]   every 20th development sweep (540-2159); the south LiDAR, and both
  python bright.py resolve <RESOLVE folder> <camera>         the middle sweep of every recording; own LiDAR, and both
                                                             camera 4 also writes work/brightness.json for convert.py
"""
import json
import struct
import sys

import numpy as np


SOURCE = 20.0                                      # DAIR's median inside the picture, the first mode's result


def pcd(path):
    raw = open(path, "rb").read(); head, _, body = raw.partition(b"DATA "); kind, _, body = body.partition(b"\n"); n = int(next(x for x in head.split(b"\n") if x.startswith(b"POINTS")).split()[1])
    if kind == b"binary": return np.frombuffer(body, np.float32, 4 * n).reshape(n, 4)
    import lzf; c, u = struct.unpack("II", body[:8]); return np.frombuffer(lzf.decompress(body[8:8 + c], u), np.float32).reshape(4, n).T


def seen(P, K, R, t, size):
    q = P[:, :3] @ np.asarray(R, float).T + np.ravel(t); z = np.maximum(q[:, 2], 1e-3); u, v = q @ np.reshape(K, (3, 3))[0] / z, q @ np.reshape(K, (3, 3))[1] / z
    return (q[:, 2] > 1e-3) & (u >= 0) & (u < size[0]) & (v >= 0) & (v < size[1]) & (P[:, 0] > 0) & (P[:, 0] < 102.4) & (abs(P[:, 1]) < 51.2)


def show(name, sweeps):
    """sweeps: (brightness, inside the picture) per sweep. Prints the medians over sweeps of each sweep's median; returns the ones inside."""
    a, b = [np.median(x) for x, _ in sweeps], [np.median(x[k]) for x, k in sweeps]; print(f"{name}: {len(sweeps)} sweeps; median of the whole cloud {np.median(a):.1f}, inside the picture {np.median(b):.1f} (factor {SOURCE / np.median(b):.4f})"); return b


def folder(root, f, size, more=None):
    c = json.load(open(f"{root}/calib/virtuallidar_to_camera/{f}.json")); K = json.load(open(f"{root}/calib/camera_intrinsic/{f}.json"))["cam_K"]; P = pcd(f"{root}/velodyne/{f}.pcd")
    if more: P = np.concatenate([P, np.load(f"{more}/{f}.npy")[:, :4].astype(np.float32)])
    return P[:, 3], seen(P, K, c["rotation"], c["translation"], size)


if __name__ == "__main__":
    place, root, *rest = sys.argv[1:]
    if place == "dair":
        ids = json.load(open(root + "/split_data.json")); show("DAIR", [folder(root, f, (1920, 1080)) for f in ids.get("batch_split", ids)["train"][::126]])
    elif place == "tumtraf":
        F = [f"{i:06d}" for i in range(540, 2160, 20)]; show("TUMTraf, south LiDAR", [folder(root, f, (1920, 1200)) for f in F])
        if rest: show("TUMTraf, both LiDARs", [folder(root, f, (1920, 1200), rest[0]) for f in F])
    else:
        from convert import OWN, view
        from data import at
        D = at(root); k = rest[0]; cal = json.load(open(D.work / "calibration.json")); V = view(root, int(k)); S = {"own LiDAR": [], "both LiDARs": []}
        for c in json.load(open(D.work / "catalogue.json")):
            r = c["name"]; q = cal[r]; M = V @ np.array(q["to_reference"]); I = np.linalg.inv(M); K, R, t = (np.array(q[k][x]) for x in "KRt"); P = {}
            for l in ("ouster128b", "ouster128"):
                n = D.names(r, l); p = D.cloud(r, l, n[len(n) // 2]).copy(); p = p[np.isfinite(p).all(1)]; A = M @ np.array(q["ouster128"]) if l == "ouster128" else M; p[:, :3] = p[:, :3] @ A[:3, :3].T + A[:3, 3]; P[l] = p
            for name, p in (("own LiDAR", P[OWN[int(k)]]), ("both LiDARs", np.concatenate(list(P.values())))): S[name].append((p[:, 3], seen(p, K, R @ I[:3, :3], R @ I[:3, 3] + t, (1920, 1080))))
        show(f"RESOLVE camera {k}, own LiDAR", S["own LiDAR"]); b = show(f"RESOLVE camera {k}, both LiDARs", S["both LiDARs"]); m = float(np.median(b)); R = [c["name"] for c in json.load(open(D.work / "catalogue.json"))]
        print("darker than 70% of that, so probably a wet road:", [(r[8:], round(float(x))) for r, x in zip(R, b) if x < .7 * m])
        if k == "4": json.dump(dict(factor=SOURCE / m, recordings={r: float(x) for r, x in zip(R, b)}), open(D.work / "brightness.json", "w"))

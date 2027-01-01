"""Work folder for final_both.sh from a site file: all code and inputs in one place, a config, an info file without labels, and a manifest.

Site file (JSON). Paths are relative to its own folder; a key that is left out has the default, which is what resolve/convert.py writes:
  frames      [first, one past last], picture [width, height]: always needed
  root        "."                 converted folder with image/, velodyne/ (the camera's own LiDAR) and calib/
  north       root/north          the other LiDAR's points in the same frame, x y z intensity, one .npy a frame
  index       root/frame_index.json
  road        root/road.pkl       road map
  background  root/bg.pkl         still background, or "own": background.py makes it from the recording itself
  calib       null                corrected camera calibration, if the one in root/calib is not the right one
  places      null                driving directions from earlier recordings (places.py), for cars that are not seen driving

  python3 site_setup.py SITE.json WORK        needs PTQ, YOLO and PILLARS (the three weight files); refuses if WORK holds another set-up
"""
import hashlib
import json
import os
import pathlib
import shutil
import sys
from concurrent.futures import ThreadPoolExecutor

HERE = pathlib.Path(__file__).resolve().parent
MODEL = "V2X-I/det/centerhead/lssfpn/camera+pointpillar/resnet34"
CONFIG = """# written by site_setup.py; the model comes from the default.yaml files above this folder, which are copies
dataset_type: V2XDataset
dataset_root: {root}
dataset_kitti_root: {work}/no_labels
result_root: {work}/eval
point_cloud_range: [0, -51.2, -5, 102.4, 51.2, 3]
voxel_size: [0.2, 0.2, 8]
image_size: [864, 1536]
data:
  samples_per_gpu: 1
  workers_per_gpu: 2
  test:
    type: ${{dataset_type}}
    dataset:
      dataset_root: ${{dataset_root}}
      dataset_kitti_root: ${{dataset_kitti_root}}
      result_root: ${{result_root}}
      ann_file: {work}/infos.pkl
      final_dim: ${{image_size}}
      object_classes: ${{object_classes}}
      H: {h}
      W: {w}
      is_train: false
      use_cbgs: false
      num_sweeps: 1
      img_mean: [123.675, 116.28, 103.53]
      img_std: [58.395, 57.12, 57.375]
      to_rgb: true
      return_depth: false
"""


def resolve(site, folder):
    """The site file with every default filled in and every path absolute."""
    folder = pathlib.Path(folder).resolve(); s = dict(site); s["root"] = str((folder / s.get("root", ".")).resolve()); root = pathlib.Path(s["root"])
    for k, name in (("north", "north"), ("index", "frame_index.json"), ("road", "road.pkl"), ("background", "bg.pkl")):
        s[k] = s[k] if k == "background" and s.get(k) == "own" else str((folder / s[k]).resolve()) if s.get(k) else str(root / name)
    for k in ("calib", "places"): s[k] = str((folder / s[k]).resolve()) if s.get(k) else None
    (a, b), (w, h) = s["frames"], s["picture"]; assert 0 <= a < b and w > 0 and h > 0
    return s


def sha(path):
    return hashlib.sha256(pathlib.Path(path).read_bytes()).hexdigest()


def sha_all(paths, base):
    """One hash for many files: of their sorted names and hashes."""
    with ThreadPoolExecutor(6) as ex:
        paths = sorted(paths); return hashlib.sha256("".join(f"{h}  {p.relative_to(base)}\n" for h, p in zip(ex.map(sha, paths), paths)).encode()).hexdigest()


def infos(s, names):
    """TUMTraf's own info builder, with every label file left closed."""
    import types
    import numpy as np
    import scripts.gen_info_tumtraf as gen
    gen.mmcv = types.SimpleNamespace(load=lambda _: dict(val=names)); gen.get_annos = lambda _: ([], np.zeros((0, 7))); gen.tqdm = lambda x: x
    out = gen.generate_info_dair(s["root"], "val")
    for x in out:
        x["cam_infos"]["CAM_FRONT"]["width"], x["cam_infos"]["CAM_FRONT"]["height"] = s["picture"]
    return out


def main(site, work):
    import mmcv
    import torchpack
    import scripts.gen_info_tumtraf as gen
    sys.path.insert(0, str(HERE)); import frames
    s = resolve(json.load(open(site)), pathlib.Path(site).parent); work = pathlib.Path(work).resolve(); code, bev = work / "code", pathlib.Path(gen.__file__).resolve().parents[1]
    names = [f"{i:06d}" for i in range(*s["frames"])]; frames.numbers([f"image/{n}.jpg" for n in names])        # refuses held-out frames
    for d in ("inputs", "weights"):
        (code / d).mkdir(parents=True, exist_ok=True)
    det = HERE.parent / "lidar_det"
    for p in (*HERE.glob("*.py"), HERE / "RANK", HERE.parent / "eval_repair.py", *(det / n for n in ("detect.py", "pointpillars.py", "refit.py"))):
        shutil.copyfile(p, code / p.name)
    for p in (HERE / "inputs/size_virtuallidar.json", HERE / "inputs/clip_virtuallidar.json", det / "source_score.json"):
        shutil.copyfile(p, code / "inputs" / p.name)
    shutil.copyfile(s["road"], code / "inputs/road_s03b.pkl")                     # the name refit.py looks for, whatever the site
    for k in ("calib", "background", "places"):
        if s[k] not in (None, "own"):
            shutil.copyfile(s[k], code / "inputs" / f"{k}{pathlib.Path(s[k]).suffix}")
    for k in ("PTQ", "YOLO", "PILLARS"):
        q = code / "weights" / pathlib.Path(os.environ[k]).name; q.unlink(missing_ok=True); q.symlink_to(pathlib.Path(os.environ[k]).resolve())
    folder = bev / "configs"; chain = [folder / "default.yaml"]
    for part in MODEL.split("/"):
        folder = folder / part; chain.append(folder / "default.yaml")
    chain = [p for p in chain if p.exists()]
    for p in chain:
        q = work / p.relative_to(bev); q.parent.mkdir(parents=True, exist_ok=True); shutil.copyfile(p, q)
    (work / "configs" / MODEL / "site.yaml").write_text(CONFIG.format(root=s["root"], work=work, w=s["picture"][0], h=s["picture"][1]))
    root, L = pathlib.Path(s["root"]), [(sha(p), f"code/{p.relative_to(code)}") for p in sorted(code.rglob("*")) if p.is_file() and "__pycache__" not in p.parts]
    for name, base in (("V2XFusion code (bevfusion: mmdet3d, scripts)", bev), ("Python packages (deps/site)", pathlib.Path(torchpack.__file__).resolve().parents[1])):
        F = [p for d in ((base / "mmdet3d", base / "scripts") if base == bev else (base,)) for e in ("*.py", "*.so") for p in d.rglob(e)]; L.append((sha_all(F, base), f"around/{name}, {len(F)} files"))
    L += [(sha_all(chain, bev), "around/model configs"), (os.environ.get("IMAGE", "not given").split(":")[-1], "around/container image")]
    for name, F in (("image", [root / f"image/{n}.jpg" for n in names]), ("velodyne", [root / f"velodyne/{n}.pcd" for n in names]), ("north", [pathlib.Path(s["north"]) / f"{n}.npy" for n in names]),
                    ("calib", [root / f"calib/{d}/{n}.json" for d in ("camera_intrinsic", "virtuallidar_to_camera") for n in names])):
        L.append((sha_all(F, F[0].parents[1]), f"data/{name}, {len(F)} files"))
    L += [(hashlib.sha256(json.dumps(json.load(open(s["index"]))[slice(*s["frames"])], sort_keys=True).encode()).hexdigest(), "data/frame_index.json, these frames"),
          (hashlib.sha256(json.dumps({k: s[k] for k in ("frames", "picture")} | {"own background": s["background"] == "own", "corrected calibration": bool(s["calib"])}, sort_keys=True).encode()).hexdigest(), "data/site settings")]
    text, old = "".join(f"{h}  {n}\n" for h, n in L), work / "MANIFEST.txt"
    if old.exists() and old.read_text() != text:
        raise SystemExit(f"refused: {work} was made with other code or inputs")
    mmcv.dump(infos(s, names), str(work / "infos.pkl")); json.dump(s, open(work / "site.json", "w"), indent=1); old.write_text(text)
    print(f"{len(names)} frames, {len(L)} manifest lines")


if __name__ == "__main__":
    if len(sys.argv) == 1:
        a = resolve(dict(frames=[3000, 3100], picture=[1920, 1080]), "/x"); R = str(pathlib.Path("/x").resolve()); j = lambda *p: str(pathlib.Path(R, *p))
        assert a["root"] == R and a["north"] == j("north") and a["road"] == j("road.pkl") and a["background"] == j("bg.pkl") and a["index"] == j("frame_index.json") and a["calib"] is a["places"] is None
        b = resolve(dict(frames=[540, 2160], picture=[1920, 1200], root="/d", north="/n", road="inputs/r.pkl", background="own", calib="inputs/c.json", places="p.pkl"), "/x"); assert b["places"] == j("p.pkl")
        assert b["background"] == "own" and b["road"] == j("inputs", "r.pkl") and b["calib"] == j("inputs", "c.json") and b["index"] == str(pathlib.Path("/d").resolve() / "frame_index.json") and b["north"] == str(pathlib.Path("/n").resolve())
        print("site_setup.py ok")
    else:
        main(*sys.argv[1:3])

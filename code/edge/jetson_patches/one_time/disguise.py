"""Development recordings under the names of the locked ones, so that one_time.sh can be rehearsed as the real test, with every guard,
file name and frame number of it: bash one_time.sh --disguised FOLDER.

s01 (282 sweeps) are the first 282 of s03, by day; s02 (282, of which the test uses 258) the first 282 of s04, at night. Only hard links
are made, so nothing is copied. No file of the real s01 or s02 is read: they are not even listed.

  python3 disguise.py DATA FOLDER          DATA holds tumtraf/, tumtraf-dair/ and tumtraf-dair-kitti/. On the same disk, for the links
"""
import json
import os
import pathlib
import sys

PARTS = (("s01", 0, "s03", 564), ("s02", 282, "s04", 1597)); N = 282


def link(src, dst):
    dst.parent.mkdir(parents=True, exist_ok=True); os.link(src, dst)


def main(data, out):
    data, out = pathlib.Path(data), pathlib.Path(out); out.mkdir(parents=True); rows = json.load(open(data / "tumtraf-dair/frame_index.json")); index, n = [], 0
    inside = lambda q: pathlib.Path(f"a9_dataset_r02_{q}/a9_dataset_r02_{q}")
    for new, first, old, start in PARTS:
        assert start >= 564, "only whole development recordings"
        for d in sorted(p for p in (data / "tumtraf" / inside(old)).glob("*/*") if p.is_dir()):          # images, point_clouds, labels_point_clouds, each by sensor
            files = sorted(p for p in d.iterdir() if p.is_file())
            for p in files[:N]:
                link(p, out / "tumtraf" / inside(new) / d.relative_to(data / "tumtraf" / inside(old)) / p.name); n += 1
        for i in range(N):
            a, b = f"{start + i:06d}", f"{first + i:06d}"; r = dict(rows[start + i]); assert r["frame"] == a and r["source"].startswith(f"a9_dataset_r02_{old}/")
            r.update(frame=b, image_path=f"image/{b}.jpg", source=r["source"].replace(f"_{old}/", f"_{new}/")); index.append(r)
            for d in ("image", "velodyne", "calib/camera_intrinsic", "calib/virtuallidar_to_camera", "label/camera", "label/virtuallidar"):
                for p in (data / "tumtraf-dair" / d).glob(f"{a}.*"):
                    link(p, out / "tumtraf-dair" / d / (b + p.suffix)); n += 1
            link(data / f"tumtraf-dair-kitti/training/label_2/{a}.txt", out / f"tumtraf-dair-kitti/training/label_2/{b}.txt")
    (out / "tumtraf-dair/frame_index.json").write_text(json.dumps(index)); (out / "tumtraf-dair/DISGUISED").write_text("".join(f"{a} {b}-{b + N - 1} is {c} {d}-{d + N - 1}\n" for a, b, c, d in PARTS))
    print(f"{out}: {n} links,", (out / "tumtraf-dair/DISGUISED").read_text().replace("\n", "; "))


if __name__ == "__main__":
    main(*sys.argv[1:3])

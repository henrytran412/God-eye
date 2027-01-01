"""Reads RESOLVE straight from its zips. It never opens the label file. Results go to <RESOLVE folder>/work, or to
$RESOLVE_WORK. work/toc.json lists the zips' contents and is made on first use. work/rain.json is optional: the hourly
precipitation of the place as the Open-Meteo archive returns it, {"hourly": {"time": [...], "precipitation": [...]}}.

  python data.py <RESOLVE folder>      catalogue of all recordings, from file names only -> work/catalogue.json
"""
import collections
import datetime
import functools
import io
import json
import os
import pathlib
import re
import sys
import zipfile

import numpy as np

AZ = datetime.timezone(datetime.timedelta(hours=-7))        # Arizona has no summer time
stamp = lambda name: int(name[:10]) + int(name[11:20]) * 1e-9
LIDARS = ("ouster128b", "ouster128", "ouster64b", "ouster64", "rslidar16b", "rslidar16")


class Resolve:
    def __init__(self, root):
        self.root = pathlib.Path(root); self.work = pathlib.Path(os.environ.get("RESOLVE_WORK", self.root / "work")); self.work.mkdir(exist_ok=True); f = self.work / "toc.json"
        if not f.exists(): f.write_text(json.dumps({z.name: [[i.filename, i.compress_size, i.file_size] for i in zipfile.ZipFile(z).infolist() if not i.is_dir()] for z in sorted(self.root.glob("seq*.zip"))}))
        toc = json.load(open(f))
        self.files, self.zip = collections.defaultdict(lambda: collections.defaultdict(list)), {}
        for z, L in toc.items():
            for p, _, n in L:
                q = p.split("/"); self.zip[q[0]] = z
                if len(q) > 2: self.files[q[0]]["/".join(q[1:-1])].append(q[-1])
        for r in self.files.values():
            for v in r.values(): v.sort()

    def here(self, r): return (self.root / self.zip[r]).exists()

    @functools.lru_cache(4)
    def open(self, z): return zipfile.ZipFile(self.root / z)

    def raw(self, r, path): return self.open(self.zip[r]).read(f"{r}/{path}")

    def names(self, r, sensor): return self.files[r][f"{sensor}_sync"]

    def times(self, r, sensor): return np.array([stamp(n) for n in self.names(r, sensor)])

    def cloud(self, r, sensor, name):
        """(n, 4): x, y, z, intensity in the sensor's own frame."""
        return np.frombuffer(self.raw(r, f"{sensor}_sync/{name}"), np.float32).reshape(-1, 4)

    def image(self, r, k, name):
        from PIL import Image
        return Image.open(io.BytesIO(self.raw(r, f"axis{k}_sync/{name}"))).convert("RGB")

    def calib_names(self, r, k):
        """(picture time, scan time) of every calibration file of camera k."""
        return np.array([[stamp(a) for a in n[:-16].split("__")] for n in self.files[r][f"calibration_txt/axis{k}__ouster128b"]])

    def calib(self, r, k, i=0):
        """K, R, t (LiDAR 128b to camera) of the i-th calibration file."""
        s = self.raw(r, f"calibration_txt/axis{k}__ouster128b/" + self.files[r][f"calibration_txt/axis{k}__ouster128b"][i]).decode()
        g = lambda key, n: np.array([float(x) for x in re.findall(r"[-+]?\d+\.\d+(?:e[-+]?\d+)?", s.split(key)[1])[:n]])
        return g("Intrinsic:", 9).reshape(3, 3), g("R:", 9).reshape(3, 3), g("\nt:", 3)

    def state(self, r): return json.loads(self.raw(r, "session_state.json"))


@functools.lru_cache(1)
def at(root):
    """One reader per process: the listing and the zip indexes are large."""
    return Resolve(root)


def catalogue(D):
    f = D.work / "rain.json"; rain = json.load(open(f))["hourly"] if f.exists() else dict(time=[], precipitation=[]); rain = dict(zip(rain["time"], rain["precipitation"])); out = []
    for r in sorted(D.files):
        t = D.times(r, "128_128b"); a = datetime.datetime.fromtimestamp(t[0], AZ); gap = []
        for k in range(1, 5):
            c = D.calib_names(r, k); gap.append(round(float(np.median(c[:, 0] - c[:, 1])), 3))
        out.append(dict(name=r, zip=D.zip[r], day=str(a.date()), start=a.strftime("%H:%M:%S"), seconds=round(t[-1] - t[0], 1), scans=len(t),
                        longest_gap=round(float(np.diff(t).max()), 2), pictures=[len(D.names(r, f"axis{k}")) for k in range(1, 5)],
                        name_gap=gap, rain_mm=rain.get(a.strftime("%Y-%m-%dT%H:00"))))
    json.dump(out, open(D.work / "catalogue.json", "w"), indent=0); return out


if __name__ == "__main__":
    C = catalogue(Resolve(sys.argv[1])); days = collections.defaultdict(list)
    for c in C: days[c["day"]].append(c)
    print(f"{len(C)} recordings on {len(days)} days, {sum(c['seconds'] for c in C) / 60:.0f} minutes")
    for d, v in days.items():
        g = np.array([c["name_gap"] for c in v])
        print(f"{d}: {len(v):3d} recordings {v[0]['start']}-{v[-1]['start']}, {sum(c['seconds'] for c in v):5.0f} s, longest {max(c['seconds'] for c in v):.0f} s, >=10 s: {sum(c['seconds'] >= 10 for c in v):2d} | zips {sorted({c['zip'][3:-4] for c in v})} "
              f"| clock gap by calibration names, camera 1: {g[:, 0].min():.2f}..{g[:, 0].max():.2f}, others minus camera 1 {np.median(g[:, 1:] - g[:, :1], 0).round(3)} | rain max {max((c['rain_mm'] or 0) for c in v)}")

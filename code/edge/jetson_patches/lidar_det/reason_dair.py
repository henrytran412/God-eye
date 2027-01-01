"""Do TUMTraf's fewer points, darker points and other camera scale explain why the unchanged detector fails there?
DAIR-V2X-I sweeps (training, then validation) get these properties one by one and together. Source labels, no target. Rule: results_jetson/brightness/TUMTRAF_REASON.md

  on the Jetson, in the container, from the V2XFusion folder, after bright_dair.py frames (same OUT):
  python3 reason_dair.py look OUT config.yaml                  does the shrunk picture fit its camera matrix? Stops if not
  python3 reason_dair.py v2x OUT config.yaml weights.pth RUN   RUN = thin, small, sham or all
  python3 reason_dair.py pillars DAIR OUT weights.pth          PointPillars with fewer and darker points
  anywhere, from code/edge:
  python jetson_patches/lidar_det/reason_dair.py score OUT     the table, and the share that is explained
"""
import sys
import types
from pathlib import Path

import numpy as np

import bright_dair as B

KEEP, DARK, SCALE = .25, .4, 2183/1293                    # points kept; brightness; focal length of DAIR over TUMTraf's
GREY = (104, 116, 124)                                    # zero for the detector, which swaps red and blue
RUNS = dict(thin=("points",), small=("small",), sham=("sham",), all=("points", "small"))


def thin(P, frame):
    return P[np.random.default_rng(int(frame)).random(len(P)) < KEEP]


def place(size, K):
    """Size of the shrunk picture, its corner, and the matrix that moves pixels there. The optical centre stays where it is."""
    w, h = (round(v/SCALE) for v in size)
    x, y = round(K[0][2]*(1-w/size[0])), round(K[1][2]*(1-h/size[1]))
    return (w, h), (x, y), np.array([[w/size[0], 0, x], [0, h/size[1], y], [0, 0, 1.]])


def fewer_points(data):
    plain = data.load_pcd

    def load(file, *a, **k):
        P, *rest = plain(file, *a, **k)
        return (thin(P, Path(file).stem), *rest)
    data.load_pcd = load


def small_picture(data, sham=False):
    """The picture shrunk to TUMTraf's focal length on a grey frame of the old size. Sham: shrunk and enlarged again, same matrix."""
    from PIL import Image
    from mmdet3d.datasets import v2x_dataset as V
    size, K = (data.ida_aug_conf["W"], data.ida_aug_conf["H"]), {}
    for info in data.infos:
        for cam in info["cam_infos"].values():
            c, name = cam["calibrated_sensor"], Path(cam["filename"]).name
            K[name] = np.array(c["camera_intrinsic"], float)
            if not sham:
                c["camera_intrinsic"] = (place(size, K[name])[2] @ K[name]).tolist()

    def opened(path):
        picture = Image.open(path).convert("RGB")
        assert picture.size == size, picture.size
        (w, h), corner, _ = place(size, K[Path(path).name])
        less = picture.resize((w, h), Image.BICUBIC)
        if sham:
            return less.resize(size, Image.BICUBIC)
        full = Image.new("RGB", size, GREY)
        full.paste(less, corner)
        return full
    V.Image = types.SimpleNamespace(**{**vars(Image), "open": opened})


def change(run):
    def apply(data):
        if "points" in RUNS[run]:
            fewer_points(data)
        if run != "thin":
            small_picture(data, run == "sham")
    return apply


def look(out, config, n=12):
    """On the very tensors the detector gets: does a label's 3D box, drawn with the new matrix, show the same car as before?"""
    import json

    import mmcv
    from mmdet3d.datasets import build_dataset
    from mmdet3d.datasets import v2x_dataset as V
    from mmdet3d.utils import recursive_eval
    from PIL import Image, ImageDraw
    from torchpack.utils.config import configs
    configs.load(config, recursive=True)
    cfg = mmcv.Config(recursive_eval(configs), filename=config)
    cfg.data.test.dataset.ann_file = str(out/"infos.pkl")
    labels = list(json.loads((out/"labels.json").read_text())["labels"].items())
    use = np.linspace(0, len(labels)-1, n).astype(int)
    got = {}
    for run in ("plain", "small", "sham"):
        V.Image = Image
        data = build_dataset(cfg.data.test)
        if run != "plain":
            small_picture(data, run == "sham")
        got[run] = []
        for i in use:
            r = data[int(i)]
            picture = r[0][0, 0].numpy()*data.img_std[:, None, None]+data.img_mean[:, None, None]
            picture = Image.fromarray(picture[::-1].transpose(1, 2, 0).clip(0, 255).astype(np.uint8))
            got[run].append((picture, r[3][0, 0].double().numpy(), r[2][0, 0].double().numpy(), np.linalg.inv(r[1][0, 0].double().numpy())))

    def frame(box, picture, ida, K, cam):
        """The label's box in the detector's picture, or None if it is not fully inside."""
        x, y, z, l, w, h, yaw = box
        u = np.array([[a*l/2, b*w/2, c*h/2] for a in (-1, 1) for b in (-1, 1) for c in (-1, 1)])
        p = cam @ np.c_[u @ np.array([[np.cos(yaw), np.sin(yaw), 0], [-np.sin(yaw), np.cos(yaw), 0], [0, 0, 1]])+[x, y, z], np.ones(8)].T
        if p[2].min() < 1:
            return None
        q = K[:3, :3] @ (p[:3]/p[2])
        q = ida[:2, :2] @ q[:2]+ida[:2, 3:]
        r = (*q.min(1), *q.max(1))
        return r if min(r[:2]) > 0 and r[2] < picture.size[0] and r[3] < picture.size[1] else None

    def patch(picture, r):
        v = np.asarray(picture.convert("L").resize((16, 16), Image.BILINEAR, box=r), float).ravel()
        return (v-v.mean())/(v.std()+1e-6)
    alike = dict(new=[], old=[], sham=[])
    for j, i in enumerate(use):
        plain, small, sham = (got[k][j] for k in ("plain", "small", "sham"))
        assert np.allclose(plain[3], small[3]) and np.allclose(plain[2], sham[2])
        drawn = [plain[0].copy(), small[0].copy()]
        for box in labels[i][1]:
            a, b = frame(box, *plain), frame(box, *small)
            if a is None or b is None or b[2]-b[0] < 12:
                continue
            p = patch(plain[0], a)
            for k, q in (("new", patch(small[0], b)), ("old", patch(small[0], a)), ("sham", patch(sham[0], a))):
                alike[k].append(float(p @ q/256))
            for d, r in zip(drawn, (a, b)):
                ImageDraw.Draw(d).rectangle(r, outline=(255, 0, 0), width=2)
        if j % 3 == 0:
            sheet = Image.new("RGB", (drawn[0].size[0], 2*drawn[0].size[1]))
            sheet.paste(drawn[0], (0, 0))
            sheet.paste(drawn[1], (0, drawn[0].size[1]))
            sheet.save(out/f"look_{j}.jpg", quality=85)
    m = {k: (np.median(v), np.percentile(v, 10)) for k, v in alike.items()}
    print(len(alike["new"]), "vehicles in", n, "sweeps. Likeness of the same car to the plain picture, median and worst tenth:", {k: (round(a, 2), round(b, 2)) for k, (a, b) in m.items()}, flush=True)
    assert len(alike["new"]) >= 30 and m["new"][0] > .9 and m["new"][1] > .7 and m["sham"][0] > .9 and m["old"][0] < .5, "the matrix does not fit the picture"
    (out/"look_ok").write_text("ok")


TABLE = [("Points thinned to 25%", "v2x_thin", "v2x_1"), ("Brightness times 0.4", "v2x_0.4", "v2x_1"), ("Camera scale", "v2x_small", "v2x_1"), ("Control: shrunk and enlarged again", "v2x_sham", "v2x_1"),
         ("All three together", "v2x_all", "v2x_1"), ("PointPillars: fewer and darker points", "pillars_thin_0.4", "pillars_1")]
THERE = 7.38                                              # centre distance of the unchanged detector at TUMTraf


def score(out):
    import json
    d = json.loads((out/"labels.json").read_text())
    labels, n = d["labels"], len(d["labels"])
    rng, blocks = np.random.default_rng(B.SEED), int(np.ceil(n/B.BLOCK))
    W = [np.ones(n, int)]+[np.bincount(rng.integers(0, blocks, blocks), minlength=blocks).repeat(B.BLOCK)[:n] for _ in range(B.DRAWS)]
    done = {}
    print("| | Strict 3D | Change | Centre distance | Change | Found | Change | Sure boxes a sweep |\n|---|---:|---|---:|---|---:|---|---:|")
    for label, run, base in TABLE:
        for name in (run, base):
            if name not in done:
                t, sure = B.measured(labels, out/f"{name}.npz")
                done[name] = np.array([B.values(t, w) for w in W]), sure
        v, c = done[run][0], done[run][0]-done[base][0]
        lo, hi = np.percentile(c[1:], [2.5, 97.5], axis=0)
        print(f"| {label} | "+" | ".join(f"{v[0, i]:.1f} | {c[0, i]:+.1f} ({lo[i]:+.1f} to {hi[i]:+.1f})" for i in range(3))+f" | {done[run][1]:.2f} |", flush=True)
        if run == "v2x_all":
            share = -c[:, 1]/(done[base][0][:, 1]-THERE)
            word = "above half: the input explains most of it" if share[0] > .5 else "below a quarter: the place itself" if share[0] < .25 else "between: both"
            print(f"Share explained: {share[0]:.2f} ({np.percentile(share[1:], 2.5):.2f} to {np.percentile(share[1:], 97.5):.2f}), {word}")


def self_test():
    """The matrix moves a pixel to where the picture is pasted, the optical centre stays, and thinning is the same every time."""
    K = np.array([[2183, 0, 940.], [0, 2330, 560.], [0, 0, 1]])
    (w, h), (x, y), A = place((1920, 1080), K)
    assert np.allclose(A @ [0, 0, 1], [x, y, 1]) and np.allclose(A @ [1920, 1080, 1], [x+w, y+h, 1]) and x > 0 and y > 0 and x+w < 1920 and y+h < 1080
    N = A @ K
    assert abs(N[0, 0]-1293) < 2 and np.abs(N[:2, 2]-K[:2, 2]).max() < 1, N
    P = np.arange(40000.).reshape(-1, 4)
    assert np.array_equal(thin(P, "000123"), thin(P, "000123")) and abs(len(thin(P, "000123"))/len(P)-KEEP) < .02
    print("reason_dair.py ok")


if __name__ == "__main__":
    what, a = (sys.argv[1], sys.argv[2:]) if len(sys.argv) > 1 else ("", [])
    if what == "look":
        look(Path(a[0]), a[1])
    elif what == "v2x":
        out, run = Path(a[0]), a[3]
        assert run == "thin" or (out/"look_ok").exists(), "look first"
        B.v2x(out, a[1], a[2], DARK if run == "all" else 1., change(run), run)
    elif what == "pillars":
        B.pillars(a[0], Path(a[1]), a[2], (DARK,), thin, "pillars_thin")
    else:
        sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
        score(Path(a[0])) if what == "score" else self_test()

"""Did a camera move between recordings? One homography per still picture against a reference recording, from
matched patches. The same camera position gives an exact homography. No labels, no LiDAR.

  python moved.py <RESOLVE folder> [reference recording]     -> work/moved.json: per camera and recording H (reference -> picture)
"""
import functools
import json
import sys
from concurrent.futures import ProcessPoolExecutor

import cv2
import numpy as np

from data import Resolve

REF = "rosbag2_2025_10_17-09_29_02"
cv2.setNumThreads(1)
P = 48                                             # half patch in pixels
ROAD = np.float64([[x, y] for x in range(160, 1920, 320) for y in range(330, 1080, 180)])


def edges(path):
    g = cv2.GaussianBlur(cv2.imread(str(path), 0), (0, 0), 1.5).astype(np.float32)
    g = np.log1p(g); m = np.hypot(cv2.Sobel(g, cv2.CV_32F, 1, 0), cv2.Sobel(g, cv2.CV_32F, 0, 1))      # log: night and day contrast compare
    return np.minimum(m, np.quantile(m, 0.98))


def match(a, b, H0, search, P=P, step=100):
    """Patch centres in a, and where they are in b. H0 is a first guess."""
    src, dst = [], []; h, w = a.shape
    for y in range(P + h // 18, h - P, step):       # the first rows hold sky and swinging lights
        for x in range(P, w - P, step):
            t = a[y - P:y + P, x - P:x + P]
            if t.std() < 0.35 * a.std(): continue
            u, v = (cv2.perspectiveTransform(np.float64([[[x, y]]]), H0)[0, 0]).round().astype(int)
            x0, y0, x1, y1 = u - P - search, v - P - search, u + P + search, v + P + search
            if x0 < 0 or y0 < 0 or x1 > w or y1 > h: continue
            c = cv2.matchTemplate(b[y0:y1, x0:x1], t, cv2.TM_CCOEFF_NORMED); _, s, _, (i, j) = cv2.minMaxLoc(c)
            if s < 0.45 or not (0 < i < c.shape[1] - 1 and 0 < j < c.shape[0] - 1): continue
            far = c.copy(); far[max(j - 6, 0):j + 7, max(i - 6, 0):i + 7] = -1
            if s - far.max() < 0.08: continue      # a second place fits nearly as well: a line, not a corner
            q = lambda m, o, p: 0.5 * (m - p) / (m - 2 * o + p) if m - 2 * o + p else 0
            src.append((x, y)); dst.append((x0 + P + i + q(c[j, i - 1], s, c[j, i + 1]), y0 + P + j + q(c[j - 1, i], s, c[j + 1, i])))
    return np.float64(src), np.float64(dst)


def fit(a, b):
    """H from a to b: a wide search at half size, then a narrow one at full size."""
    half = lambda m: cv2.resize(m, None, fx=0.5, fy=0.5, interpolation=cv2.INTER_AREA); Z = np.diag([2, 2, 1.0]); H = np.eye(3)
    for x, y, search, size, step in ((half(a), half(b), 35, 32, 50), (a, b, 8, P, 100)):
        s, d = match(x, y, H, search, size, step)
        if len(s) < 12: return None, s, d, None
        H, ok = cv2.findHomography(s, d, cv2.USAC_MAGSAC, 1.5, maxIters=5000, confidence=0.999)
        if H is None: return None, s, d, None
        if x is not a: H = Z @ H @ np.linalg.inv(Z)
    return H, s, d, ok


@functools.lru_cache(1)
def folder(root): return Resolve(root).work


def one(job):
    root, r, k, ref = job; a, b = (edges(folder(root) / "still" / f"{x}_cam{k}.png") for x in (ref, r)); H, s, d, ok = fit(a, b)
    if H is None: return r, k, None
    e = np.linalg.norm(cv2.perspectiveTransform(s[None], H)[0] - d, axis=1); ok = ok.ravel() > 0
    v = cv2.perspectiveTransform(ROAD[None], H)[0] - ROAD
    return r, k, dict(H=H.tolist(), patches=int(len(s)), agree=int(ok.sum()), residual=float(np.median(e[ok])), shift=float(np.median(np.linalg.norm(v, axis=1))), dx=float(np.median(v[:, 0])), dy=float(np.median(v[:, 1])))


if __name__ == "__main__":
    a = cv2.GaussianBlur(np.random.default_rng(0).random((1080, 1920), np.float32), (0, 0), 3)          # self-check: a known shift comes back
    T = np.float64([[1, 0, 7.4], [0, 1, -5.2], [0, 0, 1]]); assert np.abs(fit(a, cv2.warpPerspective(a, T, (1920, 1080)))[0] - T).max() < 0.15
    root = sys.argv[1]; ref = sys.argv[2] if len(sys.argv) > 2 else REF; D = Resolve(root); C = [c for c in json.load(open(D.work / "catalogue.json")) if D.here(c["name"])]; out = {}
    with ProcessPoolExecutor(4) as ex:
        for r, k, v in ex.map(one, [(root, c["name"], k, ref) for c in C for k in (1, 2, 3, 4)], chunksize=4): out.setdefault(r, {})[k] = v
    json.dump(out, open(D.work / "moved.json", "w"))
    for c in C:
        print(c["day"][2:], c["start"], " ".join("   none             " if (v := out[c["name"]][k]) is None else f"{v['dx']:+6.1f} {v['dy']:+6.1f} ({v['agree']:3d},{v['residual']:.2f})" for k in (1, 2, 3, 4)))

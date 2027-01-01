"""What does a new version change against a reference? Counted without labels, cars only, on the same frames.

  python changes.py REF.pkl NEW.pkl [REF.pkl NEW.pkl ...]       files of frames 540-2159 or parts of them; several pairs are counted together

A box pairs with the nearest one of the other version within 1 m. "Above the cut" means a confidence above 0.45, the checked scorer's cut.
"""
import pathlib
import sys

import numpy as np

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[2] / "evaluate_checked"))
from agree import pairs
from loadpkl import load

CUT, NIGHT = .45, 1597


def cars(path):
    """{frame: (n, 10) as agree.pairs wants them: frame, x y z w l h yaw, score, 0}"""
    P, tok = load(path, True); out = {}
    for (B, S, L), t in zip(P, tok):
        f = int(t.rsplit("/", 1)[-1][:6]); b = np.array([[f, *x[:7], s, 0] for x, s, c in zip(B, S, L) if c == 0], float).reshape(-1, 10); out[f] = b
    return out


def row(files, night):
    """One column of the table: counts over all pairs of files"""
    R, N, far = [], [0, 0, 0, 0], [0, 0, 0, 0]
    for a, b in files:
        A, B = cars(a), cars(b); assert list(A) == list(B), "other frames"; f = [x for x in A if (x >= NIGHT) == night]
        if not f: continue
        x, y = (np.concatenate([P[i] for i in f]) for P in (A, B)); p = pairs(x, y); k = (p[:, 2] >= 0) & (p[:, 3] >= 0); i, j = p[k, 2].astype(int), p[k, 3].astype(int); u, v = x[i], y[j]
        N[0] += len(x); N[1] += len(y); N[2] += (x[:, 8] > CUT).sum(); N[3] += (y[:, 8] > CUT).sum(); far[0] += (p[:, 3] < 0).sum(); far[1] += (p[:, 2] < 0).sum(); far[2] += ((p[:, 3] < 0) & (p[:, 0] > CUT)).sum(); far[3] += ((p[:, 2] < 0) & (p[:, 1] > CUT)).sum()
        R.append(np.c_[v[:, 3] - u[:, 3], np.hypot(*(v[:, 1:3] - u[:, 1:3]).T), np.degrees(np.abs((v[:, 7] - u[:, 7] + np.pi / 2) % np.pi - np.pi / 2)), u[:, 8], v[:, 8]])
    if not R: return None
    R = np.concatenate(R); K = np.maximum(R[:, 3], R[:, 4]) > CUT; pc = lambda m: f"{int((m & K).sum())} ({np.mean(m[K]):.1%})"; h = R[:, 0]
    return [f"{N[0]} / {N[1]}", f"{far[0]} / {far[1]}", f"{far[2]} / {far[3]}", f"{N[2]} / {N[3]}", f"{((R[:, 3] > CUT) & (R[:, 4] <= CUT)).sum()} / {((R[:, 3] <= CUT) & (R[:, 4] > CUT)).sum()}", str(int(K.sum())), pc(np.abs(h) > .03), pc(np.abs(h) > .1), f"{int((K & (h < -.1)).sum())} down, {int((K & (h > .1)).sum())} up", pc(R[:, 1] > .1), pc(R[:, 2] > 5), pc(R[:, 2] > 20), pc(np.abs(R[:, 4] - R[:, 3]) > .05)]


if __name__ == "__main__":
    F = list(zip(sys.argv[1::2], sys.argv[2::2])); C = {n: row(F, k) for n, k in (("Day", False), ("Night", True))}; C = {n: c for n, c in C.items() if c}
    T = ("Cars, reference / new", "Without a partner, reference / new", "of these above the cut", "Above the cut, reference / new", "Pairs that fall below the cut / rise above it", "**Pairs, one of them above the cut**", "Bottom moves by more than 3 cm", "Bottom moves by more than 10 cm", "of these", "Place moves by more than 10 cm", "Turned by more than 5 degrees", "Turned by more than 20 degrees", "Score changes by more than 0.05")
    print("| | " + " | ".join(C) + " |\n|---|" + "---:|" * len(C)); [print(f"| {t} | " + " | ".join(c[i] for c in C.values()) + " |") for i, t in enumerate(T)]

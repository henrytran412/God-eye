"""Which frames is this run about? Everything is read from the frame tokens and frame_index.json."""
import json
import os

import numpy as np

INDEX = "/home/sjsujetson/data/tumtraf-dair/frame_index.json"


def numbers(tokens):
    """Original frame numbers, which must be consecutive. Frames 0-539 are held out: they are
    refused unless FINAL_HELDOUT=approved is set, which only the approved joint test may do."""
    f = [int(t.rsplit("/", 1)[-1].split(".")[0]) for t in tokens]
    assert f == list(range(f[0], f[0] + len(f))), "frames are not consecutive"
    if f[0] < 540 and os.environ.get("FINAL_HELDOUT") != "approved":
        raise SystemExit(f"refused: frame {f[0]} is held out")
    return f


def recordings(tokens, index=INDEX):
    """{recording: (first, one past last)} as positions in tokens, in order."""
    f = numbers(tokens); rows = json.load(open(index))[f[0]:f[0] + len(f)]
    assert [r["frame"] for r in rows] == [f"{x:06d}" for x in f], "frame_index.json does not match"
    name = [r["source"].split("/")[0][-3:] for r in rows]; out = {}
    for i, n in enumerate(name):
        lo, hi = out.get(n, (i, i))
        assert hi == i, f"{n} is split"
        out[n] = (lo, i + 1)
    return out


def times(tokens, index=INDEX):
    """Seconds since the first frame, from each LiDAR file name; increasing in a recording."""
    f = numbers(tokens); rows = json.load(open(index))[f[0]:f[0] + len(f)]
    ns = [int(s) * 10 ** 9 + int(n) for s, n in (r["source"].rsplit("/", 1)[1].split("_")[:2] for r in rows)]
    for lo, hi in recordings(tokens, index).values():
        assert all(b > a for a, b in zip(ns[lo:hi], ns[lo + 1:hi])), "time must increase"
    return np.array([(t - ns[0]) * 1e-9 for t in ns])


def part(outputs, tokens):
    """The run's own entries of a detector pickle holding either all 2,160 frames or just these."""
    f = numbers(tokens); out = outputs[f[0]:f[0] + len(f)] if len(outputs) == 2160 else outputs[:len(f)]
    assert [o["metas"]["token"] for o in out] == list(tokens), "detector outputs belong to other frames"
    return out


if __name__ == "__main__":
    import tempfile
    rows = [dict(frame=f"{i:06d}", source=f"a9_dataset_r02_{s}/x/{100 + i}_{i:09d}_l.json") for i, s in
            enumerate(["s01"] * 300 + ["s02"] * 264 + ["s03"] * 1033 + ["s04"] * 563)]
    p = tempfile.mktemp(); json.dump(rows, open(p, "w")); tok = lambda a, b: [f"image/{i:06d}.jpg" for i in range(a, b)]
    assert recordings(tok(540, 2160), p) == {"s02": (0, 24), "s03": (24, 1057), "s04": (1057, 1620)}
    assert recordings(tok(1327, 1867), p) == {"s03": (0, 270), "s04": (270, 540)}
    assert np.allclose(np.diff(times(tok(1327, 1867), p)), 1, atol=1e-6)
    out = [dict(metas=dict(token=t)) for t in tok(0, 2160)]
    assert part(out, tok(1327, 1867)) == part(out[1327:1867], tok(1327, 1867)) == out[1327:1867]
    for bad in (tok(0, 540), tok(539, 600)):
        try:
            numbers(bad)
        except SystemExit:
            continue
        raise AssertionError("held-out frames were not refused")
    os.unlink(p); print("frames.py ok")

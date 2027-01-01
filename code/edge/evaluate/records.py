"""Inputs for the common evaluator. Keep empty frames and recording-local IDs."""
import json
import math
from itertools import groupby
from pathlib import Path

from evaluate_checked import loadpkl, same_car
from evaluate_checked.span import END, FIRST, SEQS

CARS = {"car", "van", "emergency_vehicle"}
WHEELS = CARS | {"truck", "bus", "trailer", "construction_vehicle", "golf_cart",
                 "motorcycle", "motorcyclist", "bicycle", "cyclist"}
CLASSES = ("car", "truck", "construction_vehicle", "bus", "trailer", "barrier",
           "motorcycle", "bicycle", "pedestrian", "traffic_cone")


class LazyPredictions(loadpkl.Outer):
    """Leave storage bytes opaque until we have selected development tokens."""
    def find_class(self, module, name):
        factory = super().find_class(module, name)
        if factory is loadpkl.storage_from_bytes:
            return lambda raw: raw
        if factory is loadpkl.rebuild:
            return lambda raw, *args: lambda: factory(loadpkl.storage_from_bytes(raw), *args)
        return factory


def predictions(root, name):
    def decode(value):
        return value.tolist() if isinstance(value, loadpkl.Arr) else value()

    with (Path(root)/"pkl"/(name+".pkl")).open("rb") as f:
        rows = LazyPredictions(f).load()
    tokens = [int(Path(r["metas"]["token"]).stem) for r in rows]
    wanted = list(range(FIRST, END))
    start = tokens.index(FIRST) if FIRST in tokens else 0
    if tokens[start:start+len(wanted)] != wanted:
        raise ValueError(f"Expected frames {FIRST}..{END-1}, in order")
    rows = rows[start:start+len(wanted)]
    return [(decode(r["boxes_3d"].tensor), decode(r["scores_3d"]), decode(r["labels_3d"]))
            for r in rows]


def detections(pred):
    boxes, scores, classes = pred
    if len(boxes) != len(scores) or len(scores) != len(classes):
        raise ValueError("Prediction count mismatch")
    for b, s, k in zip(boxes, scores, classes):
        x, y, bottom, w, length, h, yaw = b[:7]
        if not 0 <= k < len(CLASSES):
            raise ValueError(f"Unknown detection class {k}")
        yield (s, CLASSES[k], x, y, bottom+h/2, length, w, h, yaw)


def difficult(row):
    """KITTI moderate exclusions for a label (independent of the predicted box)."""
    return int(row[2]) > 1 or float(row[1]) > .3 or float(row[7])-float(row[5]) <= 25


def tumtraf(root, name, north_path, *, moderate=False, checked_range=False):
    frames = [f for q in SEQS
              for f in json.loads((Path(root)/f"obj_{q}.json").read_text())
              if FIRST <= f["frame"] < END]
    if [f["frame"] for f in frames] != list(range(FIRST, END)):
        raise ValueError("Expected objects of the chosen frames only")
    north = json.loads(Path(north_path).read_text())
    for f, p in zip(frames, predictions(root, name)):
        f["north"] = north.get(str(f["frame"]), [])
        f["dets"] = list(detections(p))
        if checked_range:
            f["dets"] = [b for b in f["dets"] if 0 <= b[2] <= 102.4 and -51.2 <= b[3] <= 51.2]
        if moderate:
            path = Path(root)/"ev"/"label_2"/f"{f['frame']:06d}.txt"
            rows = [line.split() for line in path.read_text().splitlines()]
            if len(rows) != len(f["objs"]) or any(
                    abs(float(r[8])-o[7]) >= .002 or abs(float(r[10])-o[5]) >= .002
                    for r, o in zip(rows, f["objs"])):
                raise ValueError("Development labels out of order")
            f["exclude"] = [o[0] for r, o in zip(rows, f["objs"]) if difficult(r)]
    return frames


def resolve(infos, by_token):
    """Output of RESOLVE tools/create_sunlakes_data_v3.py, already rotated/masked."""
    frames = []
    seen = set()
    for info in infos:
        key = str(info["scene_id"]), str(info["token"])
        if key in seen:
            raise ValueError("Duplicate RESOLVE scene and token")
        seen.add(key)
        fields = [info[k] for k in ("tracking_id", "gt_names", "gt_boxes", "num_lidar_pts")]
        if len(set(map(len, fields))) != 1:
            raise ValueError("Unaligned RESOLVE fields")
        objects = []
        for track, name, box, count in zip(*fields):
            kind = {"barrier": "van", "traffic_cone": "golf_cart"}.get(name, name)
            objects.append([str(track), str(kind), *map(float, box[:7]), int(count)])
        frames.append(dict(seq=key[0], frame=key[1], t=float(info["timestamp"]),
                           objs=objects, dets=by_token[key]))
    if seen != set(by_token):
        raise ValueError("Unexpected prediction frames")
    return frames


def prepare(frames, *, merged=False, radius=None, north=True):
    """Return sorted frames with explicit normal, ignored and prediction sets."""
    if not frames or (radius is not None and (radius <= 0 or not math.isfinite(radius))):
        raise ValueError("Need frames and a positive finite radius")
    frames = sorted(frames, key=lambda f: (f["seq"], f["t"], str(f["frame"])))
    if len({(f["seq"], str(f["frame"])) for f in frames}) != len(frames):
        raise ValueError("Duplicate frame")
    kinds = WHEELS if merged else CARS

    def select(rows, any_kind=False):
        for key, kind, *box in rows:
            b = tuple(map(float, box[:7]))
            if len(b) != 7 or not all(map(math.isfinite, b)) or min(b[3:6]) <= 0:
                raise ValueError("Invalid box")
            if not any_kind and kind.lower().replace(" ", "_") not in kinds:
                continue
            if radius is None or math.hypot(*b[:2]) <= radius:
                yield key, b

    # Join before spatial filtering so a smaller radius cannot split a track.
    ordered = [dict(f, objs=sorted(f["objs"], key=lambda o: str(o[0]))) for f in frames]
    joined = {}
    for _, group in groupby(ordered, key=lambda f: f["seq"]):
        joined.update(same_car.joined(group))
    for f in ordered:
        seq = f["seq"]
        excluded = set(f.get("exclude", []))
        selected = list(select(f["objs"]))
        labels = [(joined[seq, k], b) for k, b in selected if k not in excluded]
        if len(set(k for k, _ in labels)) != len(labels):
            raise ValueError("Repeated vehicle in one frame")
        ignored = [b for _, b in select(f.get("ignore", []), True)]
        ignored.extend(b for k, b in selected if k in excluded)
        if north:
            ignored.extend(b for _, b in select(f.get("north", [])))
        dets = [(float(s), b) for s, b in select(f["dets"])]
        if not math.isfinite(f["t"]) or not all(math.isfinite(s) for s, _ in dets):
            raise ValueError("Non-finite timestamp or confidence")
        yield (seq, str(f["frame"]), f["t"]), labels, ignored, sorted(dets, key=lambda d: (-d[0], d[1]))

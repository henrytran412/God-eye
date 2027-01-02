"""What the label readers do with an object they cannot use: skip it, and write down which one. table.py prints every skipped object at
its top, so that nobody can overlook one. In the development files there is none."""
import json
import math
import pathlib


def unusable(obj, kinds):
    """Why an object cannot be used, "" if it can, or None if it is of a kind that is not scored. obj: the label file's object_data."""
    kind = obj.get("type")
    if kind and kind not in kinds:
        return None
    val = (obj.get("cuboid") or {}).get("val")
    if not kind:
        return "no type"
    if not val or len(val) < 10:
        return "no box"
    if not all(isinstance(v, (int, float)) and math.isfinite(v) for v in val[:10]):
        return "a number is missing"
    return "" if min(val[7:10]) > 0 else "a side of length 0"


def objects(path):
    """{id: object_data} of a label file's frame. Empty if the frame has no list, as the format allows when nothing is there."""
    frame = next(iter(json.loads(pathlib.Path(path).read_text(encoding="utf-8"))["openlabel"].get("frames", {}).values()), {})
    return {k: o.get("object_data", {}) for k, o in (frame.get("objects") or {}).items()}


if __name__ == "__main__":
    box = dict(type="CAR", cuboid=dict(val=[1, 2, 3, 0, 0, 0, 1, 4, 2, 1.5])); K = {"CAR"}; cut = lambda i, v: dict(type="CAR", cuboid=dict(val=[*box["cuboid"]["val"][:i], v, *box["cuboid"]["val"][i + 1:]]))
    assert unusable(box, K) == "" and unusable(dict(type="OTHER"), K) is None and unusable(dict(type="CAR"), K) == "no box" and unusable(dict(cuboid=box["cuboid"]), K) == "no type"
    assert unusable(cut(9, 0), K) == "a side of length 0" and unusable(cut(0, float("nan")), K) == unusable(cut(3, None), K) == "a number is missing"; print("usable.py ok")

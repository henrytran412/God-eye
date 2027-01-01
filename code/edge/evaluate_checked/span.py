"""Which frames are scored: 540-2159, unless CHECKED_FRAMES="first end" (end not included) says otherwise. Every scorer reads it here.
Frames 0-539 are held out: they are refused unless FINAL_HELDOUT=approved, which only the approved one-time test may set."""
import os

START = {"s01": 0, "s02": 282, "s03": 564, "s04": 1597, "end": 2160}            # first frame of each recording, as in tumtraf_to_dair.py


def span(text, approved):
    """(first, end, recordings they touch)"""
    a, b = map(int, text.split())
    if not 0 <= a < b <= 2160:
        raise SystemExit(f"no such frames: {text}")
    if a < 540 and not approved:
        raise SystemExit(f"refused: frame {a} is held out")
    q = list(START)
    return a, b, tuple(s for s, e in zip(q, q[1:]) if START[s] < b and START[e] > a)


FIRST, END, SEQS = span(os.environ.get("CHECKED_FRAMES", "540 2160"), os.environ.get("FINAL_HELDOUT") == "approved")

if __name__ == "__main__":
    assert span("540 2160", False) == (540, 2160, ("s02", "s03", "s04")) and span("1327 1867", False)[2] == ("s03", "s04")
    assert span("0 540", True)[2] == ("s01", "s02") and span("564 1597", False)[2] == ("s03",)
    for bad in ("0 540", "539 600", "600 600", "540 2161"):
        try:
            span(bad, False)
        except SystemExit:
            continue
        raise AssertionError(bad)
    print("span.py ok")

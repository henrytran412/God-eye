"""Recordings by light, length and weather only: the basis for choosing test recordings. No labels, no pictures.

  python choose.py <RESOLVE folder>
"""
import collections
import datetime
import json
import sys

import numpy as np

from data import AZ, at

LAT, LON = 33.22, -111.84                          # Riggs Rd and Dobson Rd, Arizona


def sun(when):
    """Height of the sun above the horizon in degrees (good to about 0.3)."""
    u = when.astimezone(datetime.timezone.utc); d = (u - datetime.datetime(2000, 1, 1, 12, tzinfo=datetime.timezone.utc)).total_seconds() / 86400
    g, q = np.radians(357.529 + .98560028 * d), 280.459 + .98564736 * d; l = np.radians(q + 1.915 * np.sin(g) + .02 * np.sin(2 * g)); e = np.radians(23.439)
    ra, dec = np.arctan2(np.cos(e) * np.sin(l), np.cos(l)), np.arcsin(np.sin(e) * np.sin(l)); h = np.radians((18.697374558 + 24.06570982441908 * d) * 15 + LON) - ra
    return float(np.degrees(np.arcsin(np.sin(np.radians(LAT)) * np.sin(dec) + np.cos(np.radians(LAT)) * np.cos(dec) * np.cos(h))))


OPEN = "rosbag2_2025_10_17-09_29_02"               # its labels were opened for the entry check
NEXT = "rosbag2_2025_10_17-09_29_32"               # 18 s later, the same red light and the same cars


APART, PIECE = 5, 10                               # minutes between a test recording and one the driving directions are learned from; recordings in one piece


def chosen(C, which):
    """Recordings of PROTOCOL.md: day, night (with dusk), test (both), open, directions (far enough from every test recording, in order of time)
    or directions:3 (the fourth ten of them)."""
    if which.startswith("directions"):
        when = lambda c: datetime.datetime.fromisoformat(f"{c['day']}T{c['start']}"); test = set(chosen(C, "test")); T = [when(c) for c in C if c["name"] in test]; far = sorted((when(c), c["name"]) for c in C if c["name"] not in test and min(abs(when(c) - t) for t in T) >= datetime.timedelta(minutes=APART))
        n = [r for _, r in far]; i = which.partition(":")[2]; return n[int(i) * PIECE:(int(i) + 1) * PIECE] if i else n
    day = [c["name"] for c in C if c["light"] == "day" and c["seconds"] >= 10 and c["name"] not in (OPEN, NEXT)]; night = [c["name"] for c in C if c["light"] != "day"]; return dict(day=day, night=night, test=day + night, open=[OPEN])[which]


def light(c):
    h = sun(datetime.datetime.fromisoformat(f"{c['day']}T{c['start']}").replace(tzinfo=AZ)); return ("day" if h > 0 else "dusk" if h > -6 else "night"), round(h, 1)


if __name__ == "__main__":
    assert abs(sun(datetime.datetime(2025, 12, 21, 12, 26, tzinfo=AZ)) - 33.3) < .5 and abs(sun(datetime.datetime(2025, 12, 21, 17, 24, tzinfo=AZ))) < 1.5      # self-check: noon height and sunset on the shortest day
    D = at(sys.argv[1]); C = json.load(open(D.work / "catalogue.json")); T = collections.defaultdict(list)
    for c in C: c["light"], c["sun"] = light(c); T[c["light"]].append(c)
    json.dump(C, open(D.work / "catalogue.json", "w"), indent=0)
    print("light  recordings  minutes   >=10 s   >=15 s   >=20 s   longest   in rain")
    for k in ("day", "dusk", "night"):
        s = np.array([c["seconds"] for c in T[k]]); print(f"{k:6s} {len(s):6d} {s.sum() / 60:10.1f} {(s >= 10).sum():8d} {(s >= 15).sum():8d} {(s >= 20).sum():8d} {s.max():9.1f} {sum((c['rain_mm'] or 0) > 0 for c in T[k]):8d}")
    for k in ("dusk", "night"):
        for c in T[k]: print(k, c["name"][8:], c["seconds"], "s, sun", c["sun"], "rain", c["rain_mm"], c["zip"][3:-4])
    print("rain:", [(c["name"][8:], c["light"], c["seconds"], c["rain_mm"]) for c in C if (c["rain_mm"] or 0) > 0])
    print("longest by day:", [(c["name"][8:], c["seconds"]) for c in sorted(T["day"], key=lambda c: -c["seconds"])[:14]])

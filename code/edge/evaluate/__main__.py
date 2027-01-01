"""Run from code/edge with python -m evaluate."""
import argparse
import json
from pathlib import Path
from time import perf_counter

from .bootstrap import paired
from .matching import build
from .metrics import report
from .records import tumtraf


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("input", help="checked run name, or a JSON array of frames")
    parser.add_argument("--checker", type=Path, help="development checker directory")
    parser.add_argument("--north", type=Path, help="north_only.json (required with --checker)")
    parser.add_argument("--merged", action="store_true")
    parser.add_argument("--moderate", action="store_true", help="ignore difficult TUMTraf labels")
    parser.add_argument("--checked-range", action="store_true", help="use the checked prediction rectangle")
    parser.add_argument("--radius", type=float)
    parser.add_argument("--reference", help="also compute paired intervals, input minus reference")
    parser.add_argument("--scenes", action="store_true", help="sample scenes instead of time blocks")
    parser.add_argument("--period", type=float, default=.1)
    parser.add_argument("--seed", type=int, default=11)
    parser.add_argument("--draws", type=int, default=10000)
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    if bool(args.checker) != bool(args.north):
        parser.error("supply both --checker and --north for TUMTraf")
    if (args.moderate or args.checked_range) and not args.checker:
        parser.error("--moderate and --checked-range require --checker")
    filters = dict(moderate=args.moderate, checked_range=args.checked_range)

    def load(path):
        if args.checker:
            return tumtraf(args.checker, path, args.north, **filters)
        return json.loads(Path(path).read_text(encoding="utf8"))

    start = perf_counter()
    frames = load(args.input)
    rules = dict(merged=args.merged, radius=args.radius)
    results = dict(run=args.input, reference=args.reference, rules=rules, filters=filters)
    for north in (False, True):
        key = "with_north" if north else "without_north"
        results[key] = report(frames, north=north, **rules)
        print(key, results[key]["ap"], flush=True)
    results["seconds_before_intervals"] = perf_counter()-start
    print("seconds before intervals", results["seconds_before_intervals"], flush=True)
    if args.reference:
        ref = load(args.reference)
        for north in (False, True):
            key = "with_north" if north else "without_north"
            a, b = [build(f, north=north, leave_one=False, **rules) for f in (frames, ref)]
            intervals = []
            for seconds in ([None] if args.scenes else [2, 5, 10]):
                result = paired(a, b, seconds, args.seed, args.draws, args.period)
                intervals.append(result)
                print(key, json.dumps(result), flush=True)
            results[key]["paired"] = intervals
    args.out.write_text(json.dumps(results, indent=2, allow_nan=False), encoding="utf8")


if __name__ == "__main__":
    main()

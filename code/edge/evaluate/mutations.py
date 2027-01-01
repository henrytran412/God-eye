"""Each deliberate fault must cause a specific assertion failure, not an exception."""
import inspect

from . import bootstrap as bs, matching as match, metrics, records
from .test_evaluate import Cases

# Test, function, exact source fragment and its deliberate replacement.
FAULTS = [
    ("ignore", metrics.average_precisions, "row[row != IGNORE]", "row"),
    ("priority", records.prepare, "-d[0]", "d[0]"),
    ("ties", records.prepare, "(-d[0], d[1])", "-d[0]"),
    ("duplicate", match.assign, "and i not in used", ""),
    ("radius", records.prepare, 'select(f["objs"])', '[(k, tuple(b)) for k, _, *b in f["objs"]]'),
    ("nuscenes", metrics.ap, "p - .1", "p"),
    ("nuscenes", metrics.ap, "np.interp(GRID,", "np.interp(np.linspace(0, 1, 101),"),
    ("nuscenes", metrics.ap, "/ .9", "/ 1"),
    ("r40", metrics.ap, "recall, R40", "recall, np.linspace(0, 1, 41)"),
    ("geometry", match.candidates, ">= threshold", "> threshold"),
    ("geometry", match.candidates, "> threshold if", ">= threshold if"),
    ("geometry", match.candidates, "q[axis] >=", "q[2] >="),
    ("difficulty", records.difficult, "<= 25", "< 25"),
    ("difficulty", records.prepare, 'set(f.get("exclude", []))', "set()"),
    ("classes", records.prepare, "else CARS", 'else {"car"}'),
    ("classes", records.prepare, "if merged else", "if False else"),
    ("north", records.prepare, "if north:", "if False:"),
    ("empty", metrics.operating_point, "owner, len(scope)", "owner, len(set(table.frame))"),
    ("budget", metrics.limit, "end = np.searchsorted(-score, -score[end])", "pass"),
    ("budget", metrics.operating_point, "if local:", "if True:"),
    ("vehicle", records.prepare, "joined[seq, k]", "(seq, k)"),
    ("vehicle", metrics.operating_point, "np.mean(hits[vehicles]/views[vehicles])", "hits.sum()/views.sum()"),
    ("rematch", match.build, "assign(rows, i)", "winners"),
    ("repeat", bs.draw, "copies = w[table.frame]", "w = w.clip(max=1); copies = w[table.frame]"),
    ("scenes", bs.weights, "freq[:, group.ravel()]", "np.ones((draws, len(keys)), int)"),
    ("seconds", bs.weights, "ends > span", "ends < 0"),
    ("seconds", bs.weights, "t[-1] + period", "len(t)*period"),
    ("paired", bs.paired, "draws < 10000", "draws < 9999"),
    ("paired", bs.paired, "draw(ref, w)", "draw(ref, w[::-1])"),
    ("paired", bs.bounds, "<= .1", "< .1"),
    ("inputs", records.resolve, '"barrier": "van"', '"barrier": "truck"'),
    ("inputs", records.detections, "bottom+h/2", "bottom"),
]


def main():
    for name, function, old, new in FAULTS:
        source = inspect.getsource(function)
        if source.count(old) != 1:
            raise ValueError(old)
        namespace = {}
        exec(source.replace(old, new), function.__globals__, namespace)
        original = function.__code__
        try:
            function.__code__ = namespace[function.__name__].__code__
            result = Cases("test_"+name).run()
        finally:
            function.__code__ = original
        if result.errors or not result.failures:
            raise AssertionError((name, old, result.errors))
        print(name, old, "->", new, "caught")
    print(len(FAULTS), "faults caught")


if __name__ == "__main__":
    main()

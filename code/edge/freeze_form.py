"""The report of a freeze, one form for both tests (one_time/freeze.py for frames 0-539, resolve/freeze.py for RESOLVE). By Scarlet and Thor."""
import collections
import datetime
import hashlib

GROUPS = ("code", "evaluator", "set-up", "maps", "weights", "container", "around ours", "labels")          # a group may have an addition after a comma: "code, version 11"


def report(place, commit, files, blanks, missing, later=()):
    """files: [(group, name, SHA-256 or None)]. blanks: [(line of the protocol, value or None, who or what it waits for)]. missing: what stands
    in the way of the freeze, in plain words. later: what comes after the freeze and before the test. Gives (text, 0 if ready or 1)."""
    G = collections.defaultdict(list); [G[g].append((h, n)) for g, n, h in files]; order = sorted(G, key=lambda g: (GROUPS.index(g.split(",")[0]), g))
    part = lambda title, lines: ["", f"## {title}", ""] + ([f"- {x}" for x in lines] or ["Nothing."]); lost = sum(h is None for _, _, h in files)
    L = [f"# Freeze of {place}: {'DRY RUN, nothing is frozen' if missing or lost else 'ready'}", "", f"{datetime.datetime.now():%d %B %Y, %H:%M}. Commit {commit}.", "", "| Group | Files | Missing | One hash for the group |", "|---|---:|---:|---|"]
    for g in order:
        gone = sum(h is None for h, _ in G[g]); L.append(f"| {g} | {len(G[g])} | {gone} | {'' if gone else hashlib.sha256(''.join(f'{h}  {n}' + chr(10) for h, n in G[g]).encode()).hexdigest()} |")
    L += ["", "## Blanks of the protocol", "", "| Blank | Goes in |", "|---|---|"] + [f"| {b.replace('____', '').strip(' -:=')} | {v or 'open, waits for: ' + w} |" for b, v, w in blanks]
    missing = [*missing, *([f"{lost} files of the list"] if lost else [])]; L += part("Still missing for the freeze", missing) + part("After the freeze, before the test", later)
    L += ["", "## The list", "", "```"] + [f"{h or 'MISSING'.ljust(64)}  {n}" for g in order for h, n in G[g]] + ["```", "", f"READY TO FREEZE: {'no, ' + str(len(missing)) + (' things are' if len(missing) > 1 else ' thing is') + ' missing' if missing else 'yes'}"]
    return "\n".join(L) + "\n", int(bool(missing))


if __name__ == "__main__":
    t, bad = report("X", "abc", [("maps", "b", "1" * 64), ("code, version 11", "a", "2" * 64)], [("    FROZEN = ____", None, "the freeze")], [], ["the user's yes"])
    assert not bad and t.endswith("READY TO FREEZE: yes\n") and t.index("| code, version 11 | 1 | 0 |") < t.index("| maps | 1 | 0 |") and "| FROZEN | open, waits for: the freeze |" in t and "- the user's yes" in t
    t, bad = report("X", "abc", [("maps", "b", None)], [], []); assert bad and "DRY RUN" in t and t.endswith("no, 1 thing is missing\n"); print("freeze_form.py ok")

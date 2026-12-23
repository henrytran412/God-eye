"""Build results_jetson/teacher/EXPERIMENTS.md from the run ledger, so no run can be left out.

  python3 experiments_md.py <results_jetson/teacher/exp> > EXPERIMENTS.md

The folder holds scores.jsonl (every scored run), STATUS (times, code hash, expected effect,
written before the score), jobs/ (each job script) and notes.json: {"intro": markdown,
"runs": {name: "what changed; kept or dropped, and why"}, "tail": markdown}.
"""
import json
import pathlib
import re
import sys

R = pathlib.Path(sys.argv[1])
rows = [json.loads(x) for x in (R / "scores.jsonl").read_text(encoding="utf8").splitlines()]
notes = json.loads((R / "notes.json").read_text(encoding="utf8"))
status = {}
for ln in (R / "STATUS").read_text(encoding="utf8").splitlines():
    f = ln.split("|")
    if len(f) > 4 and f[2] == "START":
        status[f[1]] = dict(time=f[0], code=re.search(r"code (\w+)", ln).group(1), expect=ln.split("#EXPECT ")[-1])
jobs = {p.stem: p.read_text(encoding="utf8") for p in (R / "jobs").glob("*.job")}
job_of = lambda n: next((j for j, t in jobs.items() if re.search(rf"score {re.escape(n)} ", t)), None)
v = lambda d, k: f"{d[k]:.2f}" if d and k in d else "-"

print(notes["intro"], "\n")
print("| run | 3D@.5 | BEV@.5 | 3D@.25 | BEV@.25 | CD-AP | no cut: 3D@.5 | BEV@.5 | cars only: 3D@.5 | BEV@.5 | recall, 1 FP/frame |")
print("|---|" + "---|" * 10)
for r in rows:
    a, n, c = r["all"], r.get("nocut"), r.get("caronly")
    print(f"| `{r['name']}` | {v(a,'3D@0.5')} | {v(a,'BEV@0.5')} | {v(a,'3D@0.25')} | {v(a,'BEV@0.25')} | {v(a,'CD')} "
          f"| {v(n,'3D@0.5')} | {v(n,'BEV@0.5')} | {v(c,'3D@0.5')} | {v(c,'BEV@0.5')} | {a.get('rec_1fp','-')} |")
print("\n### By recording: s03 (sunny day) and s04 (rainy night)\n")
print("| run | s03 3D@.5 | BEV@.5 | CD-AP | recall 1 FP | s04 3D@.5 | BEV@.5 | CD-AP | recall 1 FP |")
print("|---|" + "---|" * 8)
for r in rows:
    print(f"| `{r['name']}` | " + " | ".join(
        f"{v(r[s],'3D@0.5')} | {v(r[s],'BEV@0.5')} | {v(r[s],'CD')} | {r[s].get('rec_1fp','-')}" for s in ("s03", "s04")) + " |")
print("\n## Run log\n")
for r in rows:
    j = job_of(r["name"]); s = status.get(j, {})
    print(f"### `{r['name']}`\n\n- **Started** {s.get('time','?')} (board clock); code `{s.get('code','?')}`; output `{r['sha']}`")
    print(f"- **Expected, written before the score:** {s.get('expect','not recorded')}")
    print(f"- **Verdict:** {notes['runs'].get(r['name'], 'NOT YET JUDGED')}")
    if j:
        body = [x for x in jobs[j].splitlines() if x.startswith(("run ", "score ", "$D "))]
        print("- **Commands:**\n\n```\n" + "\n".join(body) + "\n```")
    print()
print(notes["tail"])

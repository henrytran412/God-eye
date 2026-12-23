# God-eye

Undergraduate research for the SJSU Davidson Student Scholars initiative (AY2026–27, mentor
Prof. Kaikai Liu): what fails when a roadside 3D detector, NVIDIA's V2XFusion trained on
DAIR-V2X-I, is deployed unchanged on TUMTraf Intersection, and whether that can be repaired
without target labels. Measurements run on a Jetson Orin Nano. See the
[component attribution and repair tests](results_jetson/repair/ATTRIBUTION.md) and the later
[label-free teacher results](results_jetson/teacher/TEACHER.md).

The repo is public — GitHub Pages serves `docs/`. Documents carrying the DSS cover page
(student ID, GPA, the mentor's signature) live in `proposal/private/`. Git ignores those
documents. Keep every copy there.

`archive/ghostguard/` is an abandoned earlier project on cooperative-perception security. Its
figures come from the synthetic sandbox in `archive/ghostguard/code/ghostguard/sim.py`, with no
real dataset and no trained detector: quote them as design checks, never as benchmark
performance.

Baselines include the unchanged V2XFusion control and prior-art methods used for comparison.
An oracle uses target ground truth to estimate a ceiling under the experiment's fixed
assumptions. Report it as a diagnostic reference outside the method comparison.

## Working style

Adapted from [Anthropic's guide to prompting Claude Opus 5.6](https://platform.claude.com/docs/en/build-with-claude/prompt-engineering/prompting-claude-opus-5-6).

- **Plan first.** Before you start, say in a sentence or two what you plan to do. Give a short
  update when you start a major new part, change the plan, or launch something slow.
- **Focused research.** When searching papers, docs or notes, use narrow terms and print only the
  lines you need; widen if the first look misses. Put everything that matters in the final answer.
  This does not limit how much code you read before changing it.
- **Check-ins.** Honor task scope, privacy rules, tool requirements and approval gates. Verify
  informal cautions and earlier assumptions against the evidence. Continue authorized work and
  report minor side effects. Ask before taking a step that could cause serious harm the user may
  be unaware of. If required approval is pending, say so and wait.
- **Slow commands.** Parallelize independent checks when their outputs and resources allow it.
  Preserve run dependencies and serialize jobs that contend for a shared evaluator. Keep Jetson
  latency runs alone on the board. Aim for about a minute for new check scripts when that gives a
  reliable result. Run every check the task requires at its full scope.
- **Full detail in research writing.** In findings, reports and proposals, keep each point tight but
  leave none out; the reader will not re-read the sources. Keep summaries short.
- **Word limits.** For proposals, forms and edits to the user's text, aim just under a stated
  maximum. For other replies with a maximum, aim for about 70% when the task permits. Follow
  requested minimums and exact counts.
- **Calculations.** Work a number out step by step or with a tool before giving it, even when only
  the number is asked for.
- **Lists.** Indent a quote or code block under the bullet it belongs to.

## Agent skills

### Issue tracker

Issues and specs live as GitHub issues, driven through the `gh` CLI. See
`docs/agents/issue-tracker.md`.

### Git workflow

Work lands through one branch and one pull request per task; the lead agent reviews and commits, and
the user merges. See `docs/agents/git-workflow.md`.

### Domain docs

Single-context: `CONTEXT.md` at the repo root and ADRs in `docs/adr/`, both created lazily by
`/domain-modeling` rather than upfront. See `docs/agents/domain.md`.

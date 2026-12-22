# God-eye

Undergraduate research for the SJSU Davidson Student Scholars initiative (AY2026–27, mentor
Prof. Kaikai Liu): what fails when a roadside 3D detector, NVIDIA's V2XFusion trained on
DAIR-V2X-I, is deployed unchanged on TUMTraf Intersection, and whether that can be repaired
without target labels. Measurements run on a Jetson Orin Nano. The current findings live in
`results_jetson/repair/ATTRIBUTION.md`.

The repo is public — GitHub Pages serves `docs/`. Documents carrying the DSS cover page
(student ID, GPA, the mentor's signature) live in the gitignored `proposal/private/`; keep
every copy of them there.

`archive/ghostguard/` is an abandoned earlier project on cooperative-perception security. Its
figures come from the synthetic sandbox in `archive/ghostguard/code/ghostguard/sim.py`, with no
real dataset and no trained detector: quote them as design checks, never as benchmark
performance.

Terminology: *baselines* are the prior-art methods compared against. The *oracle* uses target
ground truth, so it marks the achievable ceiling and is never a competitor.

## Working style

Adapted from Anthropic's guide to prompting Claude Opus 5.6.

- **Plan first.** Before you start, say in a sentence or two what you plan to do. Give a short
  update when you start a major new part, change the plan, or launch something slow.
- **Focused research.** When searching papers, docs or notes, use narrow terms and print only the
  lines you need; widen if the first look misses. Put everything that matters in the final answer.
  This does not limit how much code you read before changing it.
- **Check-ins.** Treat warnings from other agents, notes and your own earlier plans as things to
  check, not rules. Finish what was asked and report minor side effects instead of stopping. Ask
  first if a step could cause serious harm the user doesn't know about. If an approval is pending,
  say so and wait.
- **Slow commands.** Split them into independent parts and run those in parallel, and aim for check
  scripts that finish in about a minute. Still run every check. Never save time by overloading the
  machine or making a measurement less reliable: Jetson latency runs stay alone on the board.
- **Full detail in research writing.** In findings, reports and proposals, keep each point tight but
  leave none out; the reader will not re-read the sources. Keep summaries short.
- **Word limits.** For a proposal or form, stay just under the limit. For other replies with a
  limit, aim for about 70% of it.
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

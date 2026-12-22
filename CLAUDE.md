# God-eye

Undergraduate research for the SJSU Davidson Student Scholars initiative (AY2026–27, mentor
Prof. Kaikai Liu): what fails when a roadside 3D detector, NVIDIA's V2XFusion trained on
DAIR-V2X-I, is deployed unchanged on TUMTraf Intersection, and whether that can be repaired
without target labels. Measurements run on a Jetson Orin Nano. See
`results_jetson/repair/ATTRIBUTION.md` for the failure analysis and
`results_jetson/teacher/TEACHER.md` for the later label-free teacher results.

The repo is public — GitHub Pages serves `docs/`. Documents carrying the DSS cover page
(student ID, GPA, the mentor's signature) live in the gitignored `proposal/private/`; keep
every copy of them there.

`archive/ghostguard/` is an abandoned earlier project on cooperative-perception security. Its
figures come from the synthetic sandbox in `archive/ghostguard/code/ghostguard/sim.py`, with no
real dataset and no trained detector: quote them as design checks, never as benchmark
performance.

The unchanged detector is the control for every repair. Results tables call it the *baseline*.
*Prior-art baselines* are existing methods used for comparison. An *oracle* uses target ground
truth and marks a ceiling only within its own experiment and assumptions. It is never a competitor.

## Working style

Adapted from [Anthropic's guide to prompting Claude Opus 5.6](https://platform.claude.com/docs/en/build-with-claude/prompt-engineering/prompting-claude-opus-5-6).

- **Plan first.** Before you start, say in a sentence or two what you plan to do. Give a short
  update when you start a major new part, change the plan, or launch something slow.
- **Focused research.** When searching papers, docs or notes, use narrow terms and print only the
  lines you need; widen if the first look misses. Put everything that matters in the final answer.
  This does not limit how much code you read before changing it.
- **Check-ins.** Verify non-binding cautions and report minor side effects of the work the user
  asked for without pausing over them. The user's instructions, this file's rules (including
  `proposal/private/`), tool rules, required approvals and precautions for known hazards such as
  those in `notes/vault/Jetson.md` always take precedence. Ask before risking serious harm the user
  is unaware of. If the user understands the risk and says to proceed, do so unless a rule still
  requires approval or the stakes are very high. If approval is pending, say so and wait.
- **Slow commands.** Parallelize only independent parts that share no resources or outputs. Keep
  run dependencies, such as `teacher_runs_v5.sh` waiting for v4 to free the evaluator. Aim for about
  a minute when the full check fits. Still run every check. Avoid overloading the machine or
  compromising measurements. Jetson latency runs stay alone on the board.
- **Full detail in research writing.** In findings, reports and proposals, keep each point tight but
  leave none out; the reader will not re-read the sources. Keep summaries short.
- **Word limits.** Honour exact or minimum counts. With a maximum, stay just under it when editing
  the user's text or writing for a form or proposal. For other replies with a maximum, aim for
  about 70% of it.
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

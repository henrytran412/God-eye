# Domain Docs

How the engineering skills should consume this repo's domain documentation when exploring the codebase.

## Before exploring, read these

- **`CONTEXT.md`** at the repo root, or
- **`CONTEXT-MAP.md`** at the repo root if it exists: it points at one `CONTEXT.md` per context. Read each one relevant to the topic.
- **`docs/adr/`**: read ADRs that touch the area you're about to work in. In multi-context repos, also check `src/<context>/docs/adr/` for context-scoped decisions.

If any of these files don't exist, **proceed silently**. Don't flag their absence; don't suggest creating them upfront. The `/domain-modeling` skill creates them lazily when terms or decisions actually get resolved.

## File structure

This repo is **single-context**:

```
/
├── CONTEXT.md          ← created lazily by /domain-modeling
├── docs/
│   ├── adr/            ← created lazily by /domain-modeling
│   └── agents/         ← this configuration
├── code/edge/          ← Jetson benchmarking, export and evaluation
│   └── jetson_patches/ ← dataset converter, repair runs, label-free teacher
├── results_jetson/     ← measurements and the written findings
└── archive/ghostguard/ ← abandoned earlier project; its terms do not apply here
```

Multi-context layout (a root `CONTEXT-MAP.md` pointing at per-context `CONTEXT.md` files) is not in
use here and should not be introduced unless the repo grows into genuinely separate packages.

## Use the glossary's vocabulary

When your output names a domain concept (in an issue title, a refactor proposal, a hypothesis, a test name), use the term as defined in `CONTEXT.md`. Don't drift to synonyms the glossary explicitly avoids.

If the concept you need isn't in the glossary yet, that's a signal: either you're inventing language the project doesn't use (reconsider) or there's a real gap (note it for `/domain-modeling`).

Terms already load-bearing in this project, for reference until `CONTEXT.md` exists: *source
domain* (DAIR-V2X-I) and *target domain* (TUMTraf Intersection).

- **Component attribution.** Substitute ground truth for individual predicted fields to estimate
  their effects, and for multiple fields together to measure the joint effect.
- **Label-free repair.** A change that reads no target label while it produces boxes and is not
  trained on any. If target labels helped to choose between versions, say so beside the result. The
  **label-free teacher** lifts YOLO boxes to 3D with LiDAR geometry.
- **Centre-distance AP.** The nuScenes metric based on ground-plane centre distance. Name the AP
  metric alongside every reported number.
- **Baseline.** The unchanged V2XFusion control for repair experiments, or a prior-art method used
  for comparison. Specify the precision and evaluation split when quoting the unchanged control.
- **Oracle.** A diagnostic reference that uses target ground truth to estimate a ceiling under
  fixed assumptions. For example, the component-substitution oracle holds the set of detections
  fixed. Report oracles outside the method comparison.

See the [research vault index](../../notes/vault/00%20Index.md) for experimental context.

## Flag ADR conflicts

If your output contradicts an existing ADR, name the decision and explain why it may need to be
reopened. For example:

> _This proposal conflicts with the ADR on calibration split isolation. Reopen the decision if the
> experiment requires a different split._

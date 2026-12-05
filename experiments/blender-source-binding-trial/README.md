# Blender source-binding trial

Exploratory, unregistered trial; no production or architecture contract.

Experiment lifecycle: running
Evidence closure: open
Technology outcome: none
Owner: Overseer/root integrates and adjudicates; delegated executors implement
and collect evidence after a root source-ready signal.
Date started: 2026-10-04
Date completed: —

This bounded internal experiment is authorized under Ben's 2026-10-04 renewed
autonomous continuation. Earlier construction, contour and quality-ceiling
trials remain closed. This trial does not resume or extend their budgets or
claims.

## Question

Can source-owned skin binding make whole-body tissue follow its declared
structural owners across the current human and upright-anthro bodies, while
leaving the generated rest geometry fixed?

## Hypothesis

With rest vertices, faces and pose inputs held fixed, a source-owned binding
method can produce a meaningful and repeatable change in tissue motion relative
to the current generic binder across both contexts and baseline/combined
variants. Evidence that it only reproduces the old gross motion, alters the rest
mesh, or works in only one context does not support this hypothesis.

## Decision impact

The comparison can inform whether the current construction approach has a
credible path toward convincing, reproducible body form and movement, and what
shared implementation step should follow. It cannot establish product
acceptance, a supported runtime promise, universal anatomy, or an accepted
architecture direction. Main/root owns local comparisons and continuation
judgment within the Active runway. Ben's judgment is reserved for the actual
integrated quality/direction checkpoint and the boundaries listed there.

## Inputs and fixtures

- Frozen human and upright-anthro baseline and combined fixtures from the
  completed quality-ceiling candidate.
- Baseline width/length/fullness controls: `1.0/1.0/1.0`.
- Combined controls for both contexts: `0.9/1.06/1.15`.
- Existing structure, tissue construction, bone definitions, skin geometry,
  current binder, restrained combined shoulder/hip poses, and isolated hip
  flexion at 35° and 70°.
- The [closed quality-ceiling checkpoint](../blender-quality-ceiling-trial/results/checkpoint.md)
  records why the current binder's gross tissue motion remains a limit.

The pinned preparation API projects declared tissue-surface owners onto the
existing skin triangles, with explicit adjacent-source junction blending and
no unrestricted bone fallback. It keeps the supplied rest vertices and
triangles unchanged. Input directories use the `-new` fixture suffix; the
runner retains concise baseline/combined case IDs in its receipts. The pre-run
source and input hash manifest is at
`/home/ben/.cache/creature-kernel/blender-source-binding-20261004/initial-source/source-manifest.json`.

## Method

Compare the existing binding method with the source-owned method on all four
fixtures. Hold each fixture's rest geometry fixed between the two binding
methods: verify identical vertex/face topology and identical rest coordinates
before evaluating poses. Change binding ownership only; keep geometry
generation, controls, skeleton and shared render inputs fixed. Evaluate rest,
the existing restrained combined pose, isolated hip/knee poses at 35° and 70°,
and one distinct 45° shoulder abduction / 60° elbow pose. Data-only poses add an
isolated hand.L rotation of 40°, thigh.L-only rotation of 35°, and tail.0-only
rotation of 25° where that bone exists. Source-contribution and landmark-near
motion summaries accompany these poses; they do not create extra renders.

Before any helper execution, diagnostic, render or Blender process, freeze the
complete source and inputs into an immutable, repository-relative snapshot and
record hashes. Use the existing
`experiments/blender-construction-trial/scripts/run_blender.sh` launcher,
headless serial execution and two CPU threads. Run one Blender process at a
time. If a source or integrity defect appears, preserve the candidate and
evidence and return the diagnosis for root's disposition; do not start an
unapproved additional anatomy pass.

## Environment and resources

Use the installed WSL Blender and existing serialized two-thread launcher.
The four-case run is stored under
`/home/ben/.cache/creature-kernel/blender-source-binding-20261004/initial/`.
Capture exact software version, commands, exit status, timing, input hashes and
machine profile with each run. No new renderer/tool selection or infrastructure
is in scope.

## Metrics and interpretation

The checker reports rest-geometry identity, complete source coverage, normalized
finite weights, declared-owner compliance, source contribution diagnostics,
pose matrix correspondence, arithmetic LBS replay, and required native captures.
It also retains per-pose finite/local geometry diagnostics and source-mask plus
landmark-near motion summaries. Shared mesh edges are counted once per incident
triangle in descriptive weight-variation summaries. Preserve subjective visual
comparison as a distinct finding. A zero count in sampled contact or
intersection diagnostics is not a continuous collision guarantee. Keep
integrity/replay separate from visual quality. No anatomy score, universal pass
threshold or technology outcome is inferred.

## Reproduction and results

The [initial candidate record](results/initial-candidate.md) contains the
completed first attempt and its rejection rationale. Its cache receipts and
native captures remain preserved. Further trial execution is held pending
Ben's construction-direction choice; the experiment remains running/open/none.

Run from the frozen snapshot, with a fresh output directory:

```bash
PYTHONDONTWRITEBYTECODE=1 python3 /home/ben/.cache/creature-kernel/blender-source-binding-20261004/initial-source/repo/experiments/blender-source-binding-trial/scripts/run_trial.py --input-root /home/ben/.cache/creature-kernel/blender-quality-ceiling-20261004/refinement --output /home/ben/.cache/creature-kernel/blender-source-binding-20261004/replay-001
PYTHONDONTWRITEBYTECODE=1 python3 /home/ben/.cache/creature-kernel/blender-source-binding-20261004/initial-source/repo/experiments/blender-source-binding-trial/scripts/check_trial.py --root /home/ben/.cache/creature-kernel/blender-source-binding-20261004/replay-001
```

Record failures and inconclusive evidence; keep large meshes, renders and caches
outside Git. The lifecycle remains running/open/none until execution and
evidence disposition are recorded.

## Limitations and boundaries

The four scheduled jobs are complete. Root and an independent reviewer rejected
the first candidate for retention after visual review found joint pinches and
the hip-region crossing diagnostic worsened; details are in the
[initial-candidate record](results/initial-candidate.md). No further trial run
is scheduled. The experiment remains running/open/none while Ben's
construction-direction choice is pending; the authored-body comparison and the
proposed shared reconciliation solver are both held for that decision. This
work does not implement a universal schema, full muscle physics, per-artist body
repair, a new toolchain, production skinning, or a runtime/fidelity promise.

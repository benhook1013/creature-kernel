# Jointly authored pelvic mass and covering-skin study

Experiment lifecycle: finished

Evidence closure: complete

Technology outcome: reject

Study type: exploratory, unregistered; experimental comparison only

Owner: root selects scope and judges decisive evidence; Astra authors the shared
construction; bounded executors provide tooling and independent critique.

Date selected: 2026-10-05

Execution started: 2026-10-05 04:01:20 NZDT, after complete source-001 freeze.
The original 60-minute internal window ended at 05:01:20 NZDT and expired
during interruption. Root adjudicated a resumed 45-minute window from 09:42 to
10:27 NZDT; this does not reset the authoring-refinement count.

## Question and construction

Can a jointly authored pelvic support, four-mass system and coherent covering
skin produce a visibly better rest form, then preserve meaningful forward
structure, fullness and pose response in ordinary human and upright-anthro
contexts?

Author the support sites, mass extents, covering patches and correspondence
together once per authoring candidate. This is calibrated construction, not
reconstruction of independently supplied anatomy. The independently controllable
masses are `glute_main`, `glute_medius`, `adductor` and proximal `hamstring` per
side. Their dimensions and attachment laws remain stylized, unmeasured anatomical
abstractions; transfer to upright-anthro does not establish species anatomy.

Treat the pelvis and proximal thighs, including the waist and proximal-thigh
transition boundaries. Reuse the frozen frame-envelope context outside the
declared treatment. Inside it, generate skin from recorded mass/support geometry
and explicit covering patches; no hidden reference-vertex fallback is permitted.
Author bridge patches from mass/support boundaries and tangents. No automatic
union, nearest-mass selection, output projection, repair or per-body fitting is
authorized. Both contexts use one shared construction and parameter recipe.

Freeze coherent treatment coverage, boundary handling, material correspondence,
bridge rules and attachment weights for each authoring candidate. Record any
contextual contribution at the declared boundary explicitly. Persist the
mass/support inputs and intermediate geometry so the skin dependency can be
inspected. One-time rest-form calibration is allowed; fitting an intervention
output is not.

The previous [anatomical-mass study](../blender-anatomical-mass-trial/README.md)
is closed as a rejected initial candidate and remains unchanged. Its observed
mass escapes and inconclusive form improvement motivate this separate study;
they are not evidence that this new construction succeeds. The frozen corrected
frame-envelope remains the comparator, with provenance described in the
[corrected-envelope receipt](../blender-authored-body-trial/results/integration-corrected.md).

## Rest-form gate and authoring budget

First compare matched rest views of both contexts against the frozen comparator.
Root directly inspects opaque covering skin, exposed support/masses and paired
rear, side and three-quarter views. Require clear form improvement and credible
mass coverage before running interventions. A smoother surface alone does not
establish improvement. Report mass escape, skin cutting through masses, folded
patches, pinches and boundary discontinuities as failures; numeric integrity or
replay cannot substitute for this appraisal.

Allow one initial authoring candidate and at most two shared authoring
refinements. Changes address the common construction and retain prior candidates,
failures and provenance. Do not fit the contexts independently. Each refinement
requires a new root-reviewed source freeze. The resumed window does not reset
the authoring-refinement count. If the paired rest gate fails within this
allowance, stop and record the failed or inconclusive result without running the
intervention matrix.

After the rest gate passes, freeze shared constants, correspondence, coverage and
the matrix below. No held-out tuning or per-output correction is permitted.

## Frozen forward probes

Both contexts receive the same six cases and control meanings:

| Case | Inputs |
| --- | --- |
| Baseline | Default frame, support and masses; rest pose |
| Support intervention | Bilateral iliac-site spread +0.012 m per side; structural joints held fixed |
| Mass intervention | `glute_main` fullness 1.12; support sites held fixed |
| Midpoint | Left hip flexion 17.5 degrees and knee flexion 7.5 degrees |
| Pose | Left hip flexion 35 degrees and knee flexion 15 degrees |
| Held-out combination | Same left 35/15-degree pose, frame hip spread +0.008 m per side, limb-length scale 1.04 and `glute_main` fullness 1.08 |

Other mass fullness controls remain 1.0. These values are diagnostic inputs,
not supported morphology or motion promises. Record causal propagation through
support, masses and covering skin, unchanged anchors for the mass-only probe,
frozen correspondence, and repeat/replay results with their arithmetic limits.
Inspect matched rest and posed views and record failures in either context.
Sampled containment diagnostics must name their sampling and ambiguity rules;
they do not establish complete containment or collision safety.

## Source barrier, execution and evidence

Before any project-module import, helper execution, geometry construction or
render, root reviews all outcome-affecting code and authorizes a complete
immutable source/input snapshot with SHA-256 provenance. This barrier cleared
for source-001 at 04:01:20 NZDT and source-002 at the resumed source review;
their manifests and exact dependencies are recorded in the rest-gate receipts.
The runner separates `--phase rest` from `--phase forward`; forward remains
gated on root's direct rest-form and enclosure review.

Use the existing
`experiments/blender-construction-trial/scripts/run_blender.sh` launcher, one
headless Blender process at a time and two CPU threads. No installation or new
renderer is authorized. Keep outputs under
`/home/ben/.cache/creature-kernel/blender-coupled-cover-20261005/`.

The original internal 60-minute window began at source-001 freeze and expired
at 05:01:20 NZDT during interruption. Root adjudicated a resumed 45-minute
window from 09:42 to 10:27 NZDT; it does not reset the authoring-refinement
count. Local gates and previews are not Ben checkpoints. Preserve exact
reproduction commands, inputs, source/input hashes, software versions, images,
native artifacts and actual check outcomes. Keep large generated artifacts
outside Git. Source review, arithmetic checks, visual judgment and geometric
observations remain distinct evidence.

Candidate-001 was rejected at the rest gate; its original replay failures at
`1e-10` remain unchanged. Candidate-002 was also rejected in both contexts:
2 of 192 fixed diagnostic samples escaped skin in each. Its checker passed 72
checks and failed those two sampled-parity checks; same-binding replay passed
the preregistered `1e-6 m` comparison. See the [candidate-001 receipt](results/rest-gate-initial-001.md)
and [candidate-002 receipt](results/rest-gate-candidate-002.md). The
one-micrometre comparison applies only to same-binding cross-interpreter replay
and makes no runtime accuracy claim. Same-process repeat checks remain exact
and separate from replay; they do not claim repeated-render proof.

Candidate-003 completed the paired baseline rest render and passed all 74
mechanical checks, including 192/192 sampled points inside skin in both
contexts. Root directly reviewed the native views and rejected the candidate:
clear overall form gain was not demonstrated. The checker and sampled coverage
results remain bounded evidence; they do not establish complete containment or
overall form improvement. No forward case ran. The study is closed for this
authored construction, with no claim that all possible constructions fail.
See the [candidate-003 receipt](results/rest-gate-candidate-003.md), the
[published native comparison](http://localhost:8765/review/coupled-cover-candidate-003-rest-wip),
and its [source manifest](results/candidate-003-review-wip.json). The page and
API returned HTTP 200 with 4 groups and 24 images; no broader UI coverage claim
is made.

## Decision boundary

This study adopts no product, specification, architecture, native runtime,
production geometry, physical muscle law, collision guarantee or supported
morphology. Existing native-first product direction remains unchanged. Root
judges this bounded internal comparison; Ben retains quality and direction
decisions. His checkpoint remains a decision-ready integrated body-form and
movement appraisal or a retained-human boundary, not a local rest gate or
infrastructure result. No push or merge is authorized.

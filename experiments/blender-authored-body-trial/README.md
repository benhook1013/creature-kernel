# Blender authored-body comparison

Experiment lifecycle: running

Evidence closure: open

Technology outcome: none

Owner: Astra authors the shared body method; root sets internal gates and
performs decisive inspection; Luna owns frozen source capture, serial execution,
mechanical checks and native captures; Sol provides a separate critique.

Date authorized: 2026-10-05

Date started: 2026-10-05

Date completed: —

Research questions: body form, reusable authored knowledge, and structure-to-skin
causality; no registered RQ is assigned yet.

Related DRs: Proposed [DR-0005](../../docs/decisions/DR-0005-initial-product-boundary-and-reference-workflow.md)
and [vision and scope](../../docs/product/vision-and-scope.md); this experiment
does not amend either.

This bounded experiment is authorized by Ben as an experimental comparison. It
does not adopt authored meshes as the product or production reference, and it
does not change the Proposed native-without-handcrafted-base first path.
Construction, contour, quality-ceiling and source-binding attempts remain
separate historical evidence; none is reopened here.

## Question

Can shared authored body knowledge produce coherent human and upright-anthro
rest forms, then support genuine structure, tissue and skin relationships that
transfer to unseen variants and movement without per-variant hand repair?

Current experimental-method hypothesis: authoring may fit shape and structure
in both directions once. After reference compilation, repeated generation
should proceed forward from structure, frozen authored patch/attachment
knowledge, and independently controlled transverse/depth tissue envelopes to
skin and movement, without per-variant artist or LLM repair. This is a working
hypothesis, not an accepted product architecture.

## Original hypothesis and staged gate

Stage 1 is a rest-form gate: one symmetric connected quad-cage method with
shared topology and torso knowledge can express coherent human and anthro bodies
with explicit shoulder-to-arm and pelvis-to-leg transitions. Root makes this
internal quality judgment before any integration expansion; it is not a Ben
checkpoint after each model.

Root retained revision 03 as a coarse reference, so the planned later stage was
run as recorded below. It tested structure/tissue/skin response, frozen and
unseen width/length/fullness combinations, intermediate poses, and separate
causal probes. The frame-attached envelope is not independent anatomical
tissue, and passing these finite checks does not imply finished-body quality.

## Candidate disposition and current result

The initial pair passed its 52 listed artifact-integrity checks but was
rejected at root's internal rest-form gate as a smooth mannequin. Shared
refinement 02 also passed all 52 integrity checks and was retained only as
improved blockout evidence; root and Astra judged it below the strong body-form
gate, with Sol's independent review agreeing. Revision 03 also passed all 52
integrity checks and is retained by root, Astra and Sol as a coarse authored
reference for the completed causal-generation comparison, not as finished or
anatomically accepted form. Its rear glutes remain weak, the side projection is
emphatic, and shoulder/hock forms remain generic. The candidate receipts,
[initial](results/initial-candidate.md) and
[refinement 02](results/refinement-02.md), and
[refinement 03](results/refinement-03.md), preserve separate evidence.
Root retains revision 03 as the coarse authored reference for a completed
causal-generation batch. The initial integration matrix completed, but its
checker rejected exact cross-interpreter result equality despite tiny numeric
differences; native review also found distal-hand off-arm ownership and a hook.
One shared attachment-coverage correction was tested in a fresh corrected batch
and retained as limited geometric-envelope evidence. It showed structure and
fullness changes reaching the generated source cage and evaluated skin,
repeatable recipe-only generation, and no distal-arm source-cage motion during
the hip-only witness. It does not establish independent anatomical tissue or
finished-body quality. The earlier source-binding trial remains separate
historical evidence. The full
[corrected result](results/integration-corrected.md) records both runs,
receipts, reproduction and limitations. The experiment remains running/open/none
because broader quality and representation questions remain unresolved; no
human quality checkpoint has been reached. Root published the nonblocking
[native comparison preview](http://localhost:8765/review/authored-envelope-corrected-20261005).

## Causal-generation method and completed batch

Each frozen revision-03 body served as its authored reference. The core compiled
the saved body and metrics once per context into an immutable recipe; fresh
generation processes received only that recipe and did not reopen the reference
scene or call the authoring module. The eight per-context cases were:

1. Baseline.
2. Shoulder spread +0.012 m on each side only.
3. Hip spread +0.010 m on each side only.
4. Fullness 1.12 with anchors fixed.
5. Left combined pose: shoulder abduction 20°, elbow flexion 15°, hip flexion
   25°, knee flexion 15°.
6. Half-angle midpoint pose.
7. Held-out rest: shoulder spread −0.009 m per side, hip spread +0.013 m per
   side, limb length 1.055, fullness 0.92.
8. The same held-out variant in pose.

A fresh same-process recipe-only repeat checked numeric determinism; it was not
a ninth visual fixture, and no render repeatability is claimed. The batch used
four matched views for baseline, posed and held-out posed results, and
front/side views for the remaining diagnostic cases. It allowed one shared
attachment-coverage correction.

The corrected checker passed its listed integrity, response, replay and
ownership checks. Those checks establish only the recorded finite-sample
geometric responses and source-cage witnesses. Integrity or causal-probe
success does not establish collision safety, biological accuracy, all-body
anatomy quality or production readiness; see the corrected result for precise
limits.

## Authorized model API and fixtures

The authoring module exposes
`build_body(context='human') -> {body, guides, landmarks, metadata}` for human
and upright anthro. It creates one connected symmetric authored quad cage,
shared anatomically shaped torso sections, shoulder/arm openings and bridges,
and the pelvic crotch-to-leg branch. Both contexts share topology; anthro
varies parameters. The body retains an unapplied subdivision modifier at level
2; `guides` are hidden-render structural landmark empties, and landmarks use
metres with x lateral, y posterior (front is −Y), z vertical. There is no
armature, tissue integration or pose API in Stage 1.

The runner saves each context's source cage, modifier and guides in a native
`.blend`, writes compact JSON metadata, and uses a temporary evaluated mesh for
mechanical rest checks. It captures matched native front, side, rear and
three-quarter views of the authored model and frozen procedural reference. It
must not change the authored mesh or imply that placeholders or a clay surface
demonstrate tissue integration.

## Rest-form checks and visual review

The original rest-form checker validated artifact hashes, finite coordinates,
face/index validity, connected closed mesh topology, nondegenerate faces,
retained subdivision settings, and human/anthro source topology correspondence.
It reported symmetry error without inventing a quality threshold. These checks
and root's visual rest-form judgment did not establish tissue or movement.

## Execution and source control

Use the existing headless Blender launcher, one process at a time and two CPU
threads. No GPU, Windows UI, installation, or new renderer is in scope. Root's
initial internal budget is 60 minutes and may be adjudicated locally; it is not
a per-attempt Ben checkpoint. Cache outputs under
`/home/ben/.cache/creature-kernel/blender-authored-body-20261005/`.

The original rest-form stages used repository-relative immutable source
snapshots and SHA-256 hashes. Root reviewed each complete source before
execution. The first run used the snapshot at
`/home/ben/.cache/creature-kernel/blender-authored-body-20261005/initial-source/`.
The initial outputs are under
`/home/ben/.cache/creature-kernel/blender-authored-body-20261005/initial/`.
To reproduce into a fresh output directory, run:

```bash
PYTHONDONTWRITEBYTECODE=1 python3 /home/ben/.cache/creature-kernel/blender-authored-body-20261005/initial-source/experiments/blender-authored-body-trial/scripts/run_trial.py --input-root /home/ben/.cache/creature-kernel/blender-quality-ceiling-20261004/refinement --output /home/ben/.cache/creature-kernel/blender-authored-body-20261005/replay-001
python3 /home/ben/.cache/creature-kernel/blender-authored-body-20261005/initial-source/experiments/blender-authored-body-trial/scripts/check_trial.py --root /home/ben/.cache/creature-kernel/blender-authored-body-20261005/replay-001
```

The output path must not exist. The two reference `.blend` inputs are hashed
before execution and checked unchanged afterward; the checker validates their
recorded hashes, generated image filenames/hashes, mesh integrity and shared
source topology. It does not establish visual quality, tissue, binding or
movement. Preserve failures and all candidates; keep generated meshes, images
and caches outside Git.

Revision 02 used its own frozen source snapshot and a separate fresh output:

```bash
PYTHONDONTWRITEBYTECODE=1 python3 /home/ben/.cache/creature-kernel/blender-authored-body-20261005/refinement-source/experiments/blender-authored-body-trial/scripts/run_trial.py --input-root /home/ben/.cache/creature-kernel/blender-quality-ceiling-20261004/refinement --output /home/ben/.cache/creature-kernel/blender-authored-body-20261005/refinement-replay-001
python3 /home/ben/.cache/creature-kernel/blender-authored-body-20261005/refinement-source/experiments/blender-authored-body-trial/scripts/check_trial.py --root /home/ben/.cache/creature-kernel/blender-authored-body-20261005/refinement-replay-001
```

The later causal-generation batch used a separate corrected snapshot and fresh
outputs; its authoritative receipt contains the commands and source/input
hashes. The initial checker failure is retained alongside those results. The
batch is complete; no additional implementation stage is dispatched. Root
retains the next-step disposition and recommends a future anatomical mass-and-
skin study; this recommendation is not an adopted architecture.

## Limits and decision boundary

This experiment compares one shared authored method with the existing
procedural reference. It does not authorize per-variant repairs, a universal authoring
schema, full muscle physics, a production skinning system, runtime or fidelity
promises, or architecture adoption. Ben's human checkpoint is the integrated
body-form and movement judgment or a retained product/direction boundary, not
the initial rest-form gate. Legacy lanes remain paused; no push, merge or
production adoption is authorized.

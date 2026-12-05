# Bounded shared-method polish — 2026-10-04

Status: this polish stopped; Ben's appraisal received; separate continuation active.

Ben authorized a bounded shared-method polish after the original paired
whole-body checkpoint and before further human appraisal. The Overseer set the
45-minute execution cap and two-correction maximum. The checkpoint and
its results remain the prior frozen candidate; this record owns only the new
attempt and its evidence. The original checkpoint's wait for appraisal was
superseded as the continuation stop by this explicit bounded authorization;
the original artifacts remain unchanged.

## Scope and stop

Focus was torso proportions, actual structural torso coupling, and the shoulder
and hip/glute transitions. Ben deferred head refinement. The Overseer set a
maximum of two body-contour correction passes and a 45-minute cap, from
2026-10-04 21:04 NZDT (08:04 UTC) through 21:49 NZDT (08:49 UTC). Both contour
passes were used; the final body design is the second pass. A bounded
validation-defect repair within that same cap did not make a third anatomical
redesign or weaken checks. Execution stopped before any further anatomy work at
the polished paired visual checkpoint.

Legacy lanes remain paused. No merge or push is authorized. The earlier
two-hour trial window and its correction allowance are closed and do not extend
this authorization. The polished candidate is
`/home/ben/.cache/creature-kernel/blender-trial-20261004/polish-02-validated/`;
the original `final/` directory is untouched.

## Evidence

The first collector failed on the anthro baseline with component counts
`[11404, 8, 8]`. The failure and artifacts are preserved under
`/home/ben/.cache/creature-kernel/blender-trial-20261004/polish-02/`. A bounded
validation repair removed only disconnected components of at most 8 vertices
whose maximum bounding span was at most `min(0.002 m, voxel_size × 0.125)`;
the largest component is preserved, and larger fragments continue to fail.
The anthro baseline lost two 8-vertex submillimetre voxel islands near the
posterior hip/tail root. The human baseline required no removal. This repair
kept the one-connected-component gate unchanged. Source snapshots are retained
for all polish cache candidates.

Final `polish-02-validated/evidence.json` reports `status: passed`, with every
listed check true: all 16 jobs exited zero, baseline repeats matched, rest
meshes passed the connected-component and closed-edge-incidence checks, and
variant and dependency checks passed. The
separate pure-Python `polish-dependencies.json` also passed. Thin replay maximum
errors were 3.3181413716847647e-07 m anthro and 3.328918612649121e-07 m human.
These results apply to this pinned experiment and do not prove runtime
portability or general deformation quality.

Overseer/root directly inspected the final paired sheet, anthro posed
three-quarter view, and human rear view. Independent visual review found the
shoulder notch and hip shelf reduced; schematic posterior glute/torso forms
remain. These are subjective observations for this candidate. Ben deferred
head work. No broader quality, product, or architecture conclusion follows.

## Ben's appraisal

Ben's 2026-10-04 appraisal is scoped to this exact
`polish-02-validated` candidate:

> I agree: It’s an improved coarse body; torso and buttock shaping remain schematic. Head work stays deferred. The results and handover are saved.

This is subjective human feedback, not anatomical acceptance, a supported
morphology promise, production adoption, or a formal technology outcome.

The informal WIP preview is available at
`http://localhost:8765/review/wip-blender-body-polish-20261004`; the original
checkpoint reference is at
`http://localhost:8765/review/wip-blender-body-initial-20261004`. Both were
HTTP-verified with matching pose/context identities for model and prior-pack
switching. The gallery is an appraisal aid, not acceptance.

Legacy lanes remain paused. This completed polish authorizes no further work by
itself. A separate bounded torso/rear-pelvis refinement is now recorded as an
active continuation in [body-mass-refinement.md](body-mass-refinement.md); that
record owns its scope, budget, and stop. No push, merge, production adoption,
or legacy-lane activation is authorized.

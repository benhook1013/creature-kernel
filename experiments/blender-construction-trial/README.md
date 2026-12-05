# Bounded Blender construction trial

Exploratory, unregistered trial; not EXP-0001 or a formal comparison.
Experiment lifecycle: finished
Evidence closure: incomplete
Technology outcome: none
Owner: Overseer/root for the bounded continuation; Ben owns human quality and direction decisions.
Date started: 2026-10-04
Research questions: RQ-002, RQ-012, RQ-020, RQ-021

The bounded polish stopped at its human checkpoint and Ben's appraisal is
recorded in `results/polish.md`. The later bounded torso/rear-pelvis refinement
also stopped at candidate02, selected by root as the next coarse WIP checkpoint.
Both candidate allowances are exhausted. Candidate01 is preserved as mixed,
not-selected evidence; candidate02 passed its numeric suite and collector and
received root and independent-reviewer appraisal. Its evidence, limits, and
stop are recorded in `results/body-mass-refinement.md`. No technology outcome
is calculated. This contour trial is finished and candidate evidence is
collected; broader-pose, deformation, and feasibility obligations remain open,
so evidence closure is incomplete. Ben separately authorized the bounded
[quality-ceiling trial](../blender-quality-ceiling-trial/README.md); it is a
distinct experiment and does not reopen this contour pass or change its results.

## Authority and budget

Ben explicitly authorized execution on 2026-10-04 in the Blender proposal
worktree, retaining paused legacy lanes and prohibiting merge/auto-merge.
[Active runway](../../docs/project/status.md#active-runway) owns scope and the
paired whole-body human checkpoint. Maximum two hours from 20:27 NZDT, at
most two shared-method correction passes; stop earlier at checkpoint or scope
boundary. This disposable Python experiment changes no production semantics,
numeric contracts, Rust/backend boundaries, canonical graph or supported bodies.
The [direction](../../docs/research/blender-construction-direction.md),
[anatomical critique](../../docs/research/blender-construction-direction-review-01.md),
[integration critique](../../docs/research/blender-construction-direction-review-02.md)
and [plan](../../docs/research/blender-construction-trial-plan.md) govern the question.

## Hypothesis and quality floor

A shared landmark-driven, layered procedure with Blender loft construction,
voxel union and explicit source-derived bindings can produce coherent coarse
human and upright anthropomorphic forms across the pinned moderate controls.
Expect readable ribcage, waist, pelvis, neck, shoulder and seated hip roots,
connected limbs and recognizable simplified heads/hands/feet, without dominant
seams, detached pieces or collapsed restrained joints. This is a subjective
floor for Ben's appraisal, not a measured quality score or adoption gate.

Reference set: ordinary human major-mass proportions and the existing authored
upright digitigrade context in `examples/body-documents/stylized-digitigrade-biped.json`;
retained failed visual baseline `successor-stylized-anatomy-five-profile-checkpoint-v1`
identified in the visual-quality protocol. These are local design/contrast
references, not licensed external anatomical meshes. Historical baseline effort
is unknown. Matched new rest/pose camera settings are mandatory; a baseline
comparison is descriptive only unless compatible mesh/captures are available.

## Pinned local handoff

Meters; right-handed X lateral, Y posterior, Z up; forward is -Y. Rest arms
angle slightly outward, legs planted; landmarks and bones are derived once
from morphology controls. Source IDs are experiment-local `trial.<region>`.
Seed 0; no stochastic geometry. Inputs are experimental, not resolved canonical
CK graph outputs. No fixture identity branches or authored mesh inputs.

Controls: context human/anthro; width [0.9,1.1], limb length [0.94,1.06],
fullness [0.85,1.15]. Variants: baseline, width=1.1, length=1.06,
fullness=1.15, combined width=.9/length=1.06/fullness=1.15. Reject outside range.
Anthro-only declared modules: muzzle, ears, tail, digitigrade ankle/paw route;
all torso/shoulder/hip rules and skin backend shared.

Shoulder dependency: sternum/clavicle-to-humeral-head anchors derive from thorax
width; deltoid center and proximal arm envelope derive from those anchors and
upper-arm axis. Fullness changes transverse tissue radii, never attachment
positions. Skin is the voxel union of these tissue envelopes, not an independently
parameterized surface. Hip dependency: pelvic rim and hip center derive from
pelvis width; gluteal/hip-root envelope and proximal thigh derive from rim,
hip and knee axes. Fullness changes radii, structure carries centers and skin.
Counterfactuals must check both actual tissue placements and final skin change.

Module interface: `recipe.make_recipe(context, width=1, length=1, fullness=1)`
returns `landmarks` name -> xyz, `bones` list of name/head/tail/parent/region,
`controls`, and `dependencies`. `limbs.make_tissues(recipe)` returns primitive
records: ellipsoid `{kind,name,region,center,radii}` or loft
`{kind,name,region,points,radii}` with radii per point `[lateral,depth]` in a
perpendicular frame. `recipe.make_core_tissues(recipe)` supplies torso/head.
Main joins primitive meshes, voxel-remeshes, smooths gently, binds to source
bones using explicit weights and retains region attribution. Pose is restrained
combined shoulder and hip rotation; no per-body surface repairs.

## Execution and retention

Required launcher: `scripts/run_blender.sh`; installed `blender` only,
background factory startup, two threads, CPU preview. Main owned Blender
execution during the original trial; Overseer/root owned execution and
integration for the bounded polish and owns the separate body-mass continuation.
The persistent Main was not resumed. Workers may write code and run named
pure-Python/static checks. Native PNGs,
.blend snapshots, meshes and detailed sidecars stay under
`/home/ben/.cache/creature-kernel/blender-trial-20261004/`; preserve failed runs
and use distinct attempt outputs. No generated binaries in Git. Small summaries,
recipe, scripts and artifact hashes may be retained here. Exact reproduction
commands and measured environment will be recorded before final presentation.

Custom responsibilities tested: regional skin meshing/union, smoothing, and
rig evaluation/preview. Anatomy rules, landmarks, controls, weight policy,
source IDs and evidence checks remain authored experiment procedures.
Setup was completed by Ben before this trial; installation is not rerun.
Blender license/distribution and portable asset obligations remain adoption
questions; no distribution or portability claim is made by native renders.

## Results and effort

Execution findings and artifact identities are recorded in
[the checkpoint results](results/checkpoint.md). Manual per-body repairs remain
prohibited. Thin exported LBS replay is scoped separately from runtime
portability. Ben authorized a bounded shared-method polish before further human
appraisal; that execution stopped at a new polished checkpoint, which Ben has
appraised. Its scope, bounded validation repair, results, feedback and remaining
visual limits are recorded in the [polish record](results/polish.md). The
original checkpoint remains intact; head refinement stays deferred. A separate
torso/rear-pelvis continuation then stopped at candidate02, selected by
Overseer/root as the next coarse WIP checkpoint. Both candidate allowances are
exhausted for that continuation. Its scope, receipts, appraisal limits and stop
are in [the refinement record](results/body-mass-refinement.md). The separate
quality-ceiling experiment is recorded at
[`experiments/blender-quality-ceiling-trial`](../blender-quality-ceiling-trial/README.md).
No adoption follows from either appraisal.

## Reproduction

From the assigned worktree, choose a fresh output path; the launcher uses only
installed Blender and serializes each process. The suite includes ten morphology
fixtures, two baseline repeats, and four unposed direct-landmark consumer probes:

```bash
python3 experiments/blender-construction-trial/scripts/run_suite.py \
  --output /home/ben/.cache/creature-kernel/blender-trial-20261004/reproduction-001
python3 experiments/blender-construction-trial/scripts/check_dependencies.py \
  --output /home/ben/.cache/creature-kernel/blender-trial-20261004/reproduction-001/dependencies.json
/home/ben/.cache/creature-kernel/surface-preview-venv/bin/python \
  experiments/blender-construction-trial/scripts/collect_evidence.py \
  --root /home/ben/.cache/creature-kernel/blender-trial-20261004/reproduction-001
```

The collector uses existing Pillow 11.1.0 in the reusable surface-preview Python
environment only to compose labeled sheets
from unchanged native pixels. Authoritative sources are the recipe, limb and
builder scripts plus the pinned variants file; `run_suite.py` is the regeneration
command owner. Source/artifact hashes and a source snapshot remain in the local
cache. Numeric hashes compare rounded mesh coordinates/topology in this exact
Blender/platform profile, not byte-identical `.blend` files or portable float
contracts. Direct landmark probes hold controls and bones unchanged and inject
+0.02 m X into one tissue attachment; they test tissue-to-skin dependence only,
not an admitted morphology, pose or binding candidate.

## Environment

Observed WSL2 kernel `6.18.40.1-microsoft-standard-WSL2`; exposed CPU Intel
Core i7-12700KF with 12 logical processors. Host Python 3.10.12; Blender reports
5.2.2 LTS, build hash `d13f752e3b9c`. Reused executable:
`/home/ben/.local/opt/blender-5.2.2-linux-x64/blender`. Cycles CPU, two render
threads, OMP/OpenBLAS two threads, 12 samples, 360 x 480 native views, 0.016 m
voxel size, four mild geometry smoothing iterations. Matched orthographic
scale 2.3 m, target (0,0,.95), neutral clay, no textures, two area lights.
Shared-hardware run durations are diagnostics, not a general performance claim.

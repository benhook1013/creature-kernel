# Bounded torso and rear-pelvis refinement — 2026-10-04

Status: stopped at candidate02, selected as the next coarse WIP checkpoint.
Both candidate allowances are exhausted; no further execution is authorized.

Ben's appraisal of `polish-02-validated` is recorded in the
[polish record](polish.md). An independent reviewer found no blocker and
endorsed a bounded torso/rear-pelvis refinement. Overseer/root selected this
technical continuation under Ben's existing broad authorization. This record
does not accept anatomy, a product direction, or a production contract.

## Scope and limits

Refine the shared, source-connected torso anterior/posterior and
glute/pelvis/thigh masses across both human and anthro contexts, current
variants, and the current matched pose. Allow one initial candidate and at most
one refinement pass. Keep landmarks, bones, control ranges, skin backend,
resolution, cleanup rules, and validation gates unchanged.

Defer head, hands, feet, and tail work. Broader poses are a separate later
challenge. Stop at the next meaningfully changed paired body-mass visual
checkpoint, a scope issue, or the execution cap. No production adoption, merge,
push, or legacy-lane activation is authorized.

Overseer/root owns this local execution and integration; delegates are bounded
executors. The cap is 45 minutes, from 2026-10-04 21:48 NZDT (08:48 UTC) through
22:33 NZDT (09:33 UTC). This cap is Overseer/root's limit, not a duration Ben
specified.

## Reproduction and evidence

The checker adds +0.02 m Y counterfactuals at `ribcage_lower.back` and
`pelvic_rim.L` with controls unchanged. It requires axial tissue placement to
respond to both; the pelvic perturbation must also move left gluteal tissue
while the right glute remains fixed. This tests source primitive response only,
not final skin or a valid shifted morphology. Existing dependency gates remain.

The retained candidate outputs below are the original run receipts. To
reproduce either candidate, use that candidate's frozen `source-snapshot/`
directory and a fresh replay output path. Do not use the current worktree
scripts to reproduce an earlier candidate.

Candidate01:

```bash
trial_snapshot=/home/ben/.cache/creature-kernel/blender-trial-20261004/body-mass-01/source-snapshot
trial_replay=/home/ben/.cache/creature-kernel/blender-trial-20261004/body-mass-01-replay-001
python3 "$trial_snapshot/scripts/run_suite.py" --output "$trial_replay"
python3 "$trial_snapshot/scripts/check_dependencies.py" --output "$trial_replay/dependencies.json"
/home/ben/.cache/creature-kernel/surface-preview-venv/bin/python \
  "$trial_snapshot/scripts/collect_evidence.py" --root "$trial_replay"
```

### Candidate01 evidence and disposition

The immutable source snapshot is
`/home/ben/.cache/creature-kernel/blender-trial-20261004/body-mass-01-source/`;
the dependency receipt is
`body-mass-candidate-dependencies.json` there. Candidate output and its copied
source snapshot are under
`/home/ben/.cache/creature-kernel/blender-trial-20261004/body-mass-01/`.
The collector reports `status: passed`, all 35 listed checks true, and no
errors. All 16 jobs exited zero, baseline repeats matched, and thin replay
maximum errors were 3.3181413716936046e-07 m (anthro) and
3.3289227542801375e-07 m (human), against a 2e-06 m tolerance. The dependency
diagnostics passed their direct primitive-response checks. These checks do not
establish final-skin support response, pose quality, runtime portability, or
general deformation quality.

Root's initial visual review found modest torso gain and a high, angular
glute/posterior shelf regression; candidate01 was not selected. The later
independent review included candidate01 in its matched image comparison across
all three candidates. Its cache, evidence, source snapshot and preview material
remain preserved.

### Candidate02 evidence and disposition

The sole correction replaced the sharp glute loft with a shared,
source-derived anisotropic ellipsoid in `limbs.py`; torso and other tissues were
unchanged. The ellipsoid's center and structural anchors remain fixed while
fullness changes its radii, including vertical extent. Do not describe this
candidate's glute fullness as transverse-only. The immutable source capture and
hashes are in
`/home/ben/.cache/creature-kernel/blender-trial-20261004/body-mass-02-source/`
and were copied to the candidate's `source-snapshot/` directory. Its dependency
receipt is `dependencies.json`; full candidate evidence is at
`/home/ben/.cache/creature-kernel/blender-trial-20261004/body-mass-02/evidence.json`.

The retained evidence and dependency receipt are the original run records.
Reproduce candidate02 from its frozen snapshot with a fresh replay output:

```bash
trial_snapshot=/home/ben/.cache/creature-kernel/blender-trial-20261004/body-mass-02/source-snapshot
trial_replay=/home/ben/.cache/creature-kernel/blender-trial-20261004/body-mass-02-replay-001
python3 "$trial_snapshot/scripts/run_suite.py" --output "$trial_replay"
python3 "$trial_snapshot/scripts/check_dependencies.py" --output "$trial_replay/dependencies.json"
/home/ben/.cache/creature-kernel/surface-preview-venv/bin/python \
  "$trial_snapshot/scripts/collect_evidence.py" --root "$trial_replay"
```

The suite exited successfully: all 16 jobs returned zero. The collector reports
`status: passed`, all 35 listed checks true, and no errors; both baseline repeat
hashes matched. Thin exported LBS replay maximum errors were
3.3181413716847647e-07 m for anthro and 3.32892275254096e-07 m for human,
against a 2e-06 m tolerance. This covers the pinned fixtures, rest-mesh
integrity, recorded pose bounds, and thin replay only. It does not establish
runtime or portability, posed collision/connectivity/topology, larger-angle
behavior, general deformation quality, product support, or direction acceptance.

Overseer/root directly inspected final human rest side and rear, the final
paired sheet, and anthro combined-pose side. An independent reviewer inspected
72 matched native side/rear/three-quarter images across all three candidates,
plus the final front views. They found candidate02 removes candidate01's
posterior corner and gives a modest, worthwhile local improvement over the
previously appraised polish: the human lumbar-to-buttock transition is smoother
and combined-fullness vertical extents are smoothly buried. The anthro gain is
subtler, and no major new continuity or restrained-pose regression was seen.
These are subjective judgments for the exact candidate and views. The rear
buttock-to-thigh mass remains column-like and schematic; chest, abdomen, and
back differentiation remains weak. Larger joint angles were not tested. Root
selects candidate02 as the next coarse WIP checkpoint; this does not claim all
target anatomy has been achieved or accept a product or technology direction.

The 16 native baseline images are published for appraisal at
`http://localhost:8765/review/wip-blender-body-masses-20261004`; root verified
the route returned HTTP 200. The unpublished manifest used the same
context/pose/view identities as the previous review packs. This preview is not
an acceptance gate. Both candidate allowances are exhausted and execution is
stopped at this paired checkpoint. Root's next recommendation is a broader-pose
challenge before any further contour polishing; that work has not been
authorized. Head work remains deferred. There is no production adoption,
formal technology support, push, merge, or legacy-lane activation.

# Paired visual checkpoint

Date: 2026-10-04. Execution stopped at 10:09 UTC, before the 11:05 UTC cap.

## Candidate and judgment

The retained candidate is the single shared v2 correction under
`/home/ben/.cache/creature-kernel/blender-quality-ceiling-20261004/refinement/`.
Root and an independent reviewer selected it as a modest local experimental
advance over the unchanged old method and the rejected v1 attempt. The v1
candidate had a high-knob/shelf rest regression and sampled corrected-pose
crossings: human baseline 46/114/173/225 and anthro baseline 17/64/118/172 at
17.5°/35°/52.5°/70°; combined human 47/98/165 and anthro 23/85/141 at
35°/52.5°/70°. V2 recovers from those observed v1 issues and shows a local
form and transfer improvement in inspected views. It does not establish hands-off
convincing characters, successful major-mass binding, or whole-body artistic
quality.

V2 changed `attachment_model.py` only. It revised the attachment-fan profile
and controls, then computes a source-driven target and subtracts the fan's own
two-owner LBS reference before adding the nonlinear residual to the existing
skin LBS. The gross skin binder remains unchanged. Thus v1 and v2 rest shapes
differ; within each candidate's comparison, LBS-only and corrected poses use
that candidate's same frozen rest skin. Both candidates keep the same fixtures,
poses and other sources. Baseline width/length/fullness is `1.0/1.0/1.0`;
combined human and anthro are both `0.9/1.06/1.15`.

Remaining visual limitations include longitudinal grooves and U-shaped troughs
(especially in the anthro body), a human proximal-thigh dimple, and gross tissue
motion that follows the existing binder. Further contour polishing is stopped.
Root recommends a clearer anatomical source and binding-ownership benchmark
before additional contour work or global expansion. This is a recommendation,
not an accepted project direction. The retained-human checkpoint is Ben's
judgment: **Is the demonstrated improvement in reusable body form and movement
meaningful toward the desired characters?** No automatic adoption follows.

## Evidence

The frozen v2 source is at
`/home/ben/.cache/creature-kernel/blender-quality-ceiling-20261004/refinement-source/`;
its 15 recorded hashes verify internally. The 14 executable and input files
match the live v2 sources after collection; README documentation changed
separately.
V2 changed `attachment_model.py` only and used `PYTHONDONTWRITEBYTECODE=1`.
Initial v1 source and output remain preserved at `initial-source/` and
`initial/`; v1's live files no longer all match because `attachment_model.py`
was revised for v2.

All eight v2 Blender jobs exited zero. All eight expected case/method records
are present and the checker reports integrity/replay passed. Rest meshes
were finite, single-component and passed the closed edge-incidence gate;
sampled posed meshes were finite and had no degenerate triangles. Same-function
replay passed the 2 micrometre comparison tolerance, and the identity-correction
diagnostic was below 1 micrometre. The recorded residuals are near floating
point roundoff and do not express geometric accuracy. The maximum sampled
correction displacement was 28.60 mm.

The checker found zero proper noncoplanar crossings between sampled
nonadjacent local triangles in corrected states. Tangency, coplanar contact,
geometry outside the local region and continuous motion between samples remain
unverified. This is not collision proof. The open regional skin patch has no
defined volume. A human-baseline construction probe changed the left
attachment fan and sampled skin with controls and bones held, but landmarks
were not held; it is not a valid shifted morphology or proof of final-skin
binding ownership. The original thin exporter demonstrates LBS arithmetic
only. The trial bundle serializes material coordinates and matrices and
replays the same correction function; this is not an independent algorithm
check or runtime portability evidence.

The four unchanged old-method control meshes have matching v1/v2 rest hashes.
All 36 corresponding old-method native PNGs have matching dimensions and
identical decoded RGBA pixels; PNG file hashes differ. This supports unchanged
control geometry and rendered pixels, not PNG byte repeatability or candidate
remesh repeatability.

## Reproduction

Reproduce each candidate only from its frozen source snapshot and a fresh,
absent output directory. The retained `initial/` and `refinement/` outputs are
evidence, not reusable run targets. These example reproduction commands were
not run:

```bash
trial_snapshot=/home/ben/.cache/creature-kernel/blender-quality-ceiling-20261004/initial-source
trial_replay=/home/ben/.cache/creature-kernel/blender-quality-ceiling-20261004/initial-replay-001
PYTHONDONTWRITEBYTECODE=1 python3 "$trial_snapshot/experiments/blender-quality-ceiling-trial/scripts/run_trial.py" \
  --output "$trial_replay" \
  --causal-probes
PYTHONDONTWRITEBYTECODE=1 python3 "$trial_snapshot/experiments/blender-quality-ceiling-trial/scripts/check_trial.py" \
  --root "$trial_replay"

trial_snapshot=/home/ben/.cache/creature-kernel/blender-quality-ceiling-20261004/refinement-source
trial_replay=/home/ben/.cache/creature-kernel/blender-quality-ceiling-20261004/refinement-replay-001
PYTHONDONTWRITEBYTECODE=1 python3 "$trial_snapshot/experiments/blender-quality-ceiling-trial/scripts/run_trial.py" \
  --output "$trial_replay" \
  --causal-probes
PYTHONDONTWRITEBYTECODE=1 python3 "$trial_snapshot/experiments/blender-quality-ceiling-trial/scripts/check_trial.py" \
  --root "$trial_replay"
```

Both candidates used the original `run_blender.sh` launcher, headless serial
two-thread execution, matched 8 mm sampling and four smoothing iterations.

The published native image review is at
http://localhost:8765/review/wip-blender-body-movement-20261004. Visual
judgment above is scoped to the four tested body fixtures, sampled poses and
shown captures; it does not settle broader body quality, runtime, or product
direction.

# Blender quality-ceiling trial

Experiment lifecycle: finished; evidence closure: incomplete; technology outcome: none.

Owner: Overseer/root integrates and inspects; Luna owns serialized execution and evidence.
Execution date: 2026-10-04; stopped at the paired checkpoint at 10:09 UTC.

This Ben-authorized continuation followed the stopped coarse-body checkpoint in
the [construction trial](../blender-construction-trial/README.md). It tested
whether attachment-driven body form and movement can make a meaningful step
toward hands-off convincing characters. It did not aim to finish hips or prove
the whole-body artistic quality ceiling. It changes no product, engine or
canonical compiler contract.

## Comparison and execution

The trial compared existing LBS with an attachment-fan pose correction on four
bodies: human and anthro baseline and combined variants. Baselines use
width/length/fullness controls `1.0/1.0/1.0`. Combined human uses
`0.9/1.06/1.15`; combined anthro uses `0.9/1.06/1.15`. Both methods use the
same 8 mm sampling, four smoothing iterations, fixtures and rest/left-hip
35°/70° knee-bend poses. Within each candidate, the corrected poses use that
candidate's same frozen rest skin as its LBS-only control.

The v1 attempt changed the shared attachment-driven shape and added a
material-coordinate correction. Root and the independent reviewer rejected it after seeing a
high-knob/shelf rest regression, a jagged fold and proper local crossings in
sampled corrected poses. The one authorized v2 correction revised the fan
profile and controls, then changed transfer to subtract the fan's own two-owner
LBS reference before adding its nonlinear attachment-driven residual to the
existing skin LBS. The existing gross skin binder remains unchanged. V1 and v2
therefore have different rest shapes. No third candidate was authorized.

Overseer/root set a 90-minute cap from 09:35 to 11:05 UTC. Execution stopped at
10:09 UTC after the final paired comparison. Both runs used the original
`experiments/blender-construction-trial/scripts/run_blender.sh` launcher, one
headless Blender process at a time, and two CPU threads.

## Evidence and limits

Before each run, the 15 required source/input files were captured with
repository-relative paths and hash manifests. The immutable snapshots are
`/home/ben/.cache/creature-kernel/blender-quality-ceiling-20261004/initial-source/`
and `/home/ben/.cache/creature-kernel/blender-quality-ceiling-20261004/refinement-source/`.
Both verify internally; after v2, its 14 executable/input files still matched
the live sources. The README was updated separately. Run outputs, images,
receipts and meshes are retained in cache at `initial/` and `refinement/` and
are not repository artifacts.

All eight expected case/method records are present for both runs, every job
exited zero, and the checker reports `integrity_and_replay_status: passed`.
Rest meshes passed finite, single-component and closed-edge-incidence checks;
sampled posed meshes were finite and had no degenerate triangles. The v2
same-function replay passed the 2 micrometre comparison tolerance, and the
identity-correction check stayed below 1 micrometre. Its largest sampled
correction displacement was 28.60 mm. The trial bundle replays the same
correction function from stored material coordinates and matrices; this is not
independent algorithm verification or runtime validation. The original thin
export remains LBS arithmetic only.

V2 had zero proper noncoplanar crossings among sampled nonadjacent local
triangles. Tangency, coplanar contact, geometry outside the local region, and
continuous motion between samples are unverified; this is not collision proof.
The open regional skin patch has no defined volume. A human-baseline
construction probe changed the left fan and sampled skin with controls and
bones held, but landmarks were not held; it is not a valid shifted morphology
or proof of final-skin binding ownership.

Across v1 and v2, the four unchanged old-method control rest meshes have
matching hashes, and all 36 paired old-method PNGs have matching dimensions
and identical decoded pixels. PNG file hashes differ. This confirms unchanged
control geometry and rendered pixels, not candidate remesh repeatability.

Root and the independent reviewer retained v2 as a modest local experimental
advance over old LBS. They still observed longitudinal grooves and U-shaped
troughs (especially in anthro), a human proximal-thigh dimple, and gross tissue
motion that follows the existing binder. This does not establish convincing
characters, successful major-mass binding or whole-body artistic quality. Root
recommends a clearer anatomical source and binding-ownership benchmark before
more contour work or global expansion; this is a recommendation, not an
accepted project direction.

The [paired checkpoint record](results/checkpoint.md) contains the detailed
candidate disposition, visual limits, diagnostic scope, source receipts,
reproduction commands and Ben's remaining question: is the demonstrated
improvement in reusable body form and movement meaningful toward the desired
characters? No automatic adoption or formal technology support follows.

## Reproduction

Reproduce a candidate only from its corresponding immutable source snapshot and
a new, absent output directory. The retained outputs are evidence and are not
reusable run targets. The v1 run and checker were:

```bash
PYTHONDONTWRITEBYTECODE=1 python3 /home/ben/.cache/creature-kernel/blender-quality-ceiling-20261004/initial-source/experiments/blender-quality-ceiling-trial/scripts/run_trial.py \
  --output /home/ben/.cache/creature-kernel/blender-quality-ceiling-20261004/initial-replay-001 \
  --causal-probes
PYTHONDONTWRITEBYTECODE=1 python3 /home/ben/.cache/creature-kernel/blender-quality-ceiling-20261004/initial-source/experiments/blender-quality-ceiling-trial/scripts/check_trial.py \
  --root /home/ben/.cache/creature-kernel/blender-quality-ceiling-20261004/initial-replay-001
```

The v2 pair uses the corresponding refinement snapshot and a separate fresh
output path:

```bash
trial_snapshot=/home/ben/.cache/creature-kernel/blender-quality-ceiling-20261004/refinement-source
trial_replay=/home/ben/.cache/creature-kernel/blender-quality-ceiling-20261004/refinement-replay-001
PYTHONDONTWRITEBYTECODE=1 python3 "$trial_snapshot/experiments/blender-quality-ceiling-trial/scripts/run_trial.py" \
  --output "$trial_replay" \
  --causal-probes
PYTHONDONTWRITEBYTECODE=1 python3 "$trial_snapshot/experiments/blender-quality-ceiling-trial/scripts/check_trial.py" \
  --root "$trial_replay"
```

These reproduction paths are examples and were not run. The published native
image review is at
http://localhost:8765/review/wip-blender-body-movement-20261004.

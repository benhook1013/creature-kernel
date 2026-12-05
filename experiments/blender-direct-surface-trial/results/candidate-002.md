# Candidate 002

Status: rendered and appraised; no clear overall form gain. Candidate 002 was
not retained as the static reference. Root authorized the final core-only
revision.

This is the first core-only revision of the static human candidate. It adds two
intermediate torso rows; semantic vertex IDs for existing landmarks remain
stable. No further source revision or linkage test has run.

## Frozen inputs and reproduction

The immutable source/input snapshot is
`/home/ben/.cache/creature-kernel/blender-direct-surface-20261005/direct-surface-source-002/`.
Its `source-capture-manifest.sha256` verifies all 13 captured files and has
SHA-256 `ad62928f0c96484ea8cbaf891983532b3dbc4f5cc84f085be9f2e62117561368`.
It retains the exact corrected frame backend, renderer, launcher, human recipe
and provenance from source-001. Candidate-002 used the same fixed camera,
material, lights and 12 samples at 720×960 resolution.

The output is
`/home/ben/.cache/creature-kernel/blender-direct-surface-20261005/candidate-002/`.
It ran with Blender 5.2.2 LTS through the captured CPU2 serial launcher in
76.2 seconds; source and reference hashes were unchanged. Reproduction:

```bash
PYTHONDONTWRITEBYTECODE=1 python3 /home/ben/.cache/creature-kernel/blender-direct-surface-20261005/direct-surface-source-002/experiments/blender-direct-surface-trial/scripts/run_trial.py --output /home/ben/.cache/creature-kernel/blender-direct-surface-20261005/candidate-002
PYTHONDONTWRITEBYTECODE=1 python3 /home/ben/.cache/creature-kernel/blender-direct-surface-20261005/direct-surface-source-002/experiments/blender-direct-surface-trial/scripts/check_trial.py --root /home/ben/.cache/creature-kernel/blender-direct-surface-20261005/candidate-002
```

## Recorded evidence

The frozen checker passed 11 checks and failed 0. All 12 expected frame,
candidate, and cage/landmark PNGs were present and their recorded hashes
verified. The candidate cage (599 vertices, 573 faces), evaluated candidate
(9,362 vertices, 9,360 faces), frame-reference cage (1,750 vertices, 1,748
faces), and evaluated frame reference (27,970 vertices, 27,968 faces) each
passed finite-coordinate, connected/closed, winding, and degenerate-face
checks. These mechanical results do not judge form quality.

Root, Sol and Astra observed a new hip ledge in the front and rear views and
peaky gluteal forms in the side view; they found no clear overall form gain.
The candidate remains preserved as evidence. Root authorized the final
coordinate-only core revision, with no added rows or topology. No source-003
capture or final render has occurred yet.

Native images, `.blend`, source and evaluated meshes, logs, run record, and
checker report are retained in the output directory. No linkage test has run.

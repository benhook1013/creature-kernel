# Initial candidate 001

Status: rendered and appraised; no clear overall form gain. Candidate 001 was
not retained as the static reference. Root authorized one core-only revision.

This is one static human rest comparison, not a technology outcome. Root, Sol,
and Astra judged the native images to show a smooth, continuous surface but no
clear overall form gain. The candidate remains preserved as evidence. A first
core-only revision is authorized; no revised source has been captured or run.

## Frozen inputs and reproduction

The immutable source/input snapshot is
`/home/ben/.cache/creature-kernel/blender-direct-surface-20261005/direct-surface-source-001/`.
Its `source-capture-manifest.sha256` verifies 12 captured files and has SHA-256
`9915a480d9dd4f7c89f357762c686f84d3b577c45f491e70f21ee1dc17e560db`. The
snapshot includes the reviewed study sources, corrected frame backend, native
renderer, executable launcher, compiled human recipe and parent provenance.
The pinned frame backend hash is
`efd174601ffb78bc282d93d3d4ba8145e13d3a3650c2cae03a219fc8e9b48c3a`; renderer
hash `05c7e2cd3629dddd9e9c9843eb7f7648ae56ce0edc02562e4d5d6e4e4ef06eb9`.

The candidate output is
`/home/ben/.cache/creature-kernel/blender-direct-surface-20261005/candidate-001/`.
It ran with Blender 5.2.2 LTS through the captured CPU2 serial launcher in
47.2 seconds. Source and reference hashes were unchanged after execution.
Reproduction commands:

```bash
PYTHONDONTWRITEBYTECODE=1 python3 /home/ben/.cache/creature-kernel/blender-direct-surface-20261005/direct-surface-source-001/experiments/blender-direct-surface-trial/scripts/run_trial.py --output /home/ben/.cache/creature-kernel/blender-direct-surface-20261005/candidate-001
PYTHONDONTWRITEBYTECODE=1 python3 /home/ben/.cache/creature-kernel/blender-direct-surface-20261005/direct-surface-source-001/experiments/blender-direct-surface-trial/scripts/check_trial.py --root /home/ben/.cache/creature-kernel/blender-direct-surface-20261005/candidate-001
```

## Recorded evidence

The frozen checker passed 11 checks and failed 0. The authored cage, evaluated
candidate, frame-reference cage, and evaluated frame-reference mesh were each
finite, connected, closed, consistently wound, and free of faces below the
recorded area threshold. The candidate cage has 567 vertices and 541 faces; its
evaluated surface has 8,850 vertices and 8,848 faces. The comparator cage has
1,750 vertices and 1,748 faces; its evaluated surface has 27,970 vertices and
27,968 faces. All 12 expected matched native images were present and all
recorded artifact hashes verified. These checks do not judge form quality.

Native images, `.blend`, source and evaluated mesh captures, logs, run record,
and checker report are retained in the candidate output. No later candidate or
linkage test has run. The appraisal supports no generator, tissue, linkage or
movement claim.

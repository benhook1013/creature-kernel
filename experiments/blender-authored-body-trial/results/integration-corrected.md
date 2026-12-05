# Corrected frame-envelope integration

Status: retained as limited experimental evidence; not a finished body or
production skinning result

The question was whether a frozen shared authored reference could drive
repeatable structure, a controllable geometric tissue envelope, and movement
through the generated source cage for human and upright-anthro bodies. Root
retains this corrected candidate as promising limited envelope evidence. It
does not demonstrate independently reconstructed anatomical tissue or a
convincing finished character.

## Execution and checks

The first 20-job run completed, but its checker rejected exact Blender-versus-
Python result equality despite only tiny float64 numeric differences, up to
2.23e-16. That run and its failed receipt remain preserved at
`/home/ben/.cache/creature-kernel/blender-authored-body-20261005/integration-initial/`.
The checker was corrected to distinguish two exact recipe-only calls in the
same Python process from numeric agreement between Python and Blender.

One shared correction in `integrate_body.py` added smooth own-arm support that
rises from the shoulder through the upper arm. The corrected 20-job run and
checker passed; every listed check was true. The same-process repeats matched
exactly. Blender-to-Python result shape and non-numeric fields matched exactly;
the largest numeric difference across 95,765 values was 2.23e-16. No render
repeatability is claimed. Baseline reconstruction differed from the frozen
reference by at most 2.38e-16 m.

Saved recipe attachments show zero off-arm and leg weights across 128 sampled
forearm/hand source nodes per side in both contexts; the support floor rises
smoothly from the shoulder through the upper arm. A separate pure-Python
hip-only witness measured zero displacement across those distal arm source
nodes while the left proximal thigh moved 0.163 m human and 0.145 m anthro.
This is a source-cage witness; it does not prove zero movement at every
evaluated subdivision vertex.

Independent shoulder spread, hip spread, and fullness inputs changed the
recorded tissue points and evaluated skin. Fullness kept structural anchors
fixed. Root inspected corrected human baseline and posed views and anthro
held-out views; the earlier hand hook was absent and broad continuity remained
at the sampled poses. Astra independently reviewed four human views and found
no conspicuous shoulder or hip regression. The anatomy remains coarse.

## Limits and provenance

The tissue layer is a frame-attached geometric envelope surrogate. It has no
independent muscle paths, insertion anatomy, interior dimensions, or volume
laws. The rear glutes remain weak, the posterior projection emphatic, and
shoulder and hock forms generic. The sampled poses do not prove continuous
movement, collision safety, broad anatomical quality, or independent-artist
quality. A source-cage hand witness must not be read as an evaluated-surface
motion guarantee.

The immutable source snapshot and input/provenance SHA-256 manifest are at
`/home/ben/.cache/creature-kernel/blender-authored-body-20261005/integration-corrected-source/`
and
`/home/ben/.cache/creature-kernel/blender-authored-body-20261005/integration-corrected-source-manifest.json`.
The corrected outputs and receipts are under
`/home/ben/.cache/creature-kernel/blender-authored-body-20261005/integration-corrected/`.
Root published 32 native images from the local manifest at
`/home/ben/.cache/creature-kernel/blender-authored-body-20261005/integration-review-manifest.json`:
http://localhost:8765/review/authored-envelope-corrected-20261005. The gallery
page/API returned HTTP 200; no full browser UI review is claimed.

Reproduce into a fresh output directory with the frozen runner and checker:

```bash
PYTHONDONTWRITEBYTECODE=1 python3 /home/ben/.cache/creature-kernel/blender-authored-body-20261005/integration-corrected-source/experiments/blender-authored-body-trial/scripts/run_integration.py --reference-root /home/ben/.cache/creature-kernel/blender-authored-body-20261005/revision03 --output /home/ben/.cache/creature-kernel/blender-authored-body-20261005/integration-replay-001
python3 /home/ben/.cache/creature-kernel/blender-authored-body-20261005/integration-corrected-source/experiments/blender-authored-body-trial/scripts/check_integration.py --root /home/ben/.cache/creature-kernel/blender-authored-body-20261005/integration-replay-001
```

The experiment remains running/open/none because its broader quality and
representation questions remain unresolved. Root recommends a future
anatomical mass-and-skin study, but no further implementation stage is
dispatched. No product or architecture adoption is implied.

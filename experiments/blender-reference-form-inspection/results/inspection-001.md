# Inspection 001 — independent body-form reference

Experiment lifecycle: finished

Evidence closure: complete

Technology outcome: support

This outcome is scoped only to the usefulness of this exact independent body
as a coarse human form reference under the captured views.

## Source and selected object

The inspected source was Blender's *Human Base Meshes v1.4.1*, whose official
download listing states “49 MB – CC0” and Blender 4.2 LTS or newer. The 50,643,039-byte
ZIP is at
`/home/ben/.cache/creature-kernel/blender-human-reference-20261005/human-base-meshes-bundle-v1.4.1.zip`
with SHA-256
`811f43accbb31a88266d932f8f5563b2d13586fca0ba2693aad1f5fe582b3515`. The
archive has no license or README member; the CC0 statement is the Blender
listing's, not a legal opinion.

The selected bundle object is `GEO-body_male_realistic`, but its mesh is named
`female_v006lowresUV`. The name mismatch is recorded without inferring identity.
The raw mesh has 10,582 vertices, 21,170 edges, 42,340 loops, and 10,590
polygons; no parent and no shape keys were recorded. The source has a level-3
Multires modifier. It remained unevaluated and disabled in the preview. The
preview added a fresh Catmull–Clark subdivision level 1.

Source archive and selected bundle member remain unchanged outside Git:

- Bundle member: `/home/ben/.cache/creature-kernel/blender-human-reference-20261005/extracted/human_base_meshes_bundle.blend`
- Bundle member size and SHA-256: 49,420,489 bytes;
  `3c121505651140ceb4d69fd1d8923f7788ffadd81672f5be14845a5f2c75c137`
- Inventory and source provenance: `/home/ben/.cache/creature-kernel/blender-human-reference-20261005/extracted/inspection.json`
- Inventory execution receipt: `/home/ben/.cache/creature-kernel/blender-human-reference-20261005/inventory-001/execution-receipt.json`
- Selected raw metadata: `/home/ben/.cache/creature-kernel/blender-human-reference-20261005/selected-metadata-001/inspection.json`
- Source capture manifests: `source-001` SHA-256
  `f18774c7b8b5f2446ca648c2ea81446ce9370323f2089df0fa0524f4c9b9f099`;
  `source-002` SHA-256
  `177bf4aa94987ed709d25bfa36f8c97e4c5776f8f4238f94f5713e7f4f70f866`

## Capture

The preview applied zero-degree XYZ rotation, uniform scale factor
`1.1242862846882857` from oriented height `1.6899610231630504 m` to `1.90 m`,
and translation `(0.00009043361790101777, 0.03848494919750881,
0.006237347499861154) m`. No anatomical edits, remesh, or source-bundle write
occurred.

Blender 5.2.2 LTS rendered four 720×960 views with two CPU threads, 12 Cycles
samples, a 2.3 m orthographic scale, target `(0, 0, 0.95 m)`, and the fixed
clay treatment. The cameras match the native comparisons, but the reference has
different pose, proportions, and head terminals; this is not exact pose or
proportion matching.

The final recorded command was:

```bash
/home/ben/.cache/creature-kernel/blender-human-reference-20261005/source-002/experiments/blender-construction-trial/scripts/run_blender.sh /home/ben/.cache/creature-kernel/blender-human-reference-20261005/source-002/inspect_reference.py --mode selected --object GEO-body_male_realistic --target-height-m 1.90 --rotation-degrees 0 0 0 --subdivision-level 1 --render --output /home/ben/.cache/creature-kernel/blender-human-reference-20261005/reference-base-001
```

It exited 0 in 34.465 seconds without timing out. The execution receipt
records a PATH prefix of `/home/ben/.local/opt/blender-5.2.2-linux-x64` and
`PYTHONDONTWRITEBYTECODE=1`; use that environment and a fresh `--output` path
for reproduction rather than overwriting the retained output. The receipt,
`inspection.json`, and launcher log are in
`/home/ben/.cache/creature-kernel/blender-human-reference-20261005/reference-base-001/`.
The rendered images are:

- Front: `/home/ben/.cache/creature-kernel/blender-human-reference-20261005/reference-base-001/renders/HumanReference_01_GEO-body_male_realistic-front.png`
- Side: `/home/ben/.cache/creature-kernel/blender-human-reference-20261005/reference-base-001/renders/HumanReference_01_GEO-body_male_realistic-side.png`
- Rear: `/home/ben/.cache/creature-kernel/blender-human-reference-20261005/reference-base-001/renders/HumanReference_01_GEO-body_male_realistic-rear.png`
- Three-quarter: `/home/ben/.cache/creature-kernel/blender-human-reference-20261005/reference-base-001/renders/HumanReference_01_GEO-body_male_realistic-threequarter.png`

The [review manifest](review-manifest.json) references these four captures,
the retained frame-envelope views, and direct-surface candidate 003. The
twelve-image comparison is published at
http://localhost:8765/review/independent-body-form-reference-20261005.
Its group titled “Current native frame-envelope reference” is the retained
comparator from the experimental authored-body framework, not evidence of the
canonical kernel native path.

## Root's scoped visual judgment

Root personally viewed all four independent-reference views and the front/side
views of the prior frame reference and direct-surface candidate 003. Root judged
the independent reference clearly stronger as a coarse anatomical form target
in chest, deltoid, abdomen, glute, and limb hierarchy. Root also judged it not
to be finished production anatomy. This is a subjective observation about this
asset and this capture. The two existing native comparisons remain separately
scoped evidence: direct-surface candidate 003 was rejected for no clear overall
form gain, and coupled-cover candidate 003 was rejected for no clear overall
form gain despite passing its bounded mechanical checks.

This support does not extend to a generator, independent tissue, supports,
layer fitting, movement, runtime behavior, native product direction, or
production use. It makes no population-representativeness or anatomical-
correctness claim. Root selected preparation of a bounded top-down
reference-driver-residual control experiment. That preparation is not executed
and this inspection provides no native proof. No template adoption follows
from this inspection.

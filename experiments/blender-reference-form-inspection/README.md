# Blender Human Reference Form Inspection

Experiment lifecycle: finished

Evidence closure: complete

Technology outcome: support

Study type: bounded exploratory inspection; temporary external visual reference

Owner: Root selects the reference object and directly appraises the fixed views.

Date selected: 2026-10-05

Date completed: 2026-10-05

Execution window: 2026-10-05 11:10–11:40 NZDT. This 30-minute bound includes
the inventory and selected-reference capture. It does not reopen or extend any
closed study.

Research questions: Unassigned; this is an exploratory input to the current
Active Runway.

Related records: [Active Runway](../../docs/project/status.md#active-runway),
[direct-surface study](../blender-direct-surface-trial/README.md),
[body-construction path check](../../docs/research/body-construction-path-check.md).

## Question

Does one selected independent realistic body provide a stronger neutral
torso, pelvis, and attachment-form target under the fixed four-view clay
renderer, before any support, tissue, or layer fitting?

## Hypothesis

The selected independent reference may provide a more useful coherent outer-form
target than the retained generated frame reference. The captured source protocol
preserves this pre-inspection hypothesis.

Observed result:

Root found the selected reference clearly stronger as a coarse anatomical form
target in chest, deltoid, abdomen, glute, and limb hierarchy. This support is
limited to the usefulness of this independent reference under the captured
views. It does not support a generator, tissue model, motion method, or native
product path. The body is not finished production anatomy. There is no formal
aesthetic score or threshold; no forward cases or layer fitting ran.

## Decision impact

The outcome is narrowly scoped to the usefulness of this exact external body
as a coarse human form reference under the captured views. Root selected
preparation of a bounded top-down reference-driver-residual control experiment;
that preparation is not executed. This result does not choose a direction or
adopt the external mesh as a base template, source input, native rule,
conformance target, production asset, or runtime path. It does not change the
native-first product direction or reopen closed studies. Ben retains product,
quality, direction, licensing, and other retained-human decisions.

## Inputs and provenance

The temporary public reference is Blender's *Human Base Meshes v1.4.1* bundle.
The Blender download listing describes it as “49 MB – CC0” and requires
Blender 4.2 LTS or newer. The archive itself contains no license or README
file; the CC0 statement is from the [official Blender listing](https://www.blender.org/download/demo-files/),
not an independent license review.

- Source URL: <https://download.blender.org/demo/asset-bundles/human-base-meshes/human-base-meshes-bundle-v1.4.1.zip>
- Archive: `/home/ben/.cache/creature-kernel/blender-human-reference-20261005/human-base-meshes-bundle-v1.4.1.zip`
- Archive size: 50,643,039 bytes
- Archive SHA-256: `811f43accbb31a88266d932f8f5563b2d13586fca0ba2693aad1f5fe582b3515`
- Blender member: `human-base-meshes-bundle-v1.4.1/human_base_meshes_bundle.blend`
- Extracted Blender file SHA-256: `3c121505651140ceb4d69fd1d8923f7788ffadd81672f5be14845a5f2c75c137`
- Male preview thumbnail: `/home/ben/.cache/creature-kernel/blender-human-reference-20261005/extracted/realistic_body_male.png`
- Female preview thumbnail: `/home/ben/.cache/creature-kernel/blender-human-reference-20261005/extracted/realistic_body_female.png`
- Inventory and member hashes: `/home/ben/.cache/creature-kernel/blender-human-reference-20261005/extracted/inspection.json`

The source archive and bundle remain unchanged outside Git under
`/home/ben/.cache/creature-kernel/blender-human-reference-20261005/`. Their
recorded hashes were verified for the inventory, selected-metadata inspection,
and render. The exact selected-object metadata, execution receipts, and logs
are preserved there.

## Method

One inventory selected `GEO-body_male_realistic`. The selected metadata
inspection recorded raw mesh data and state before the reference render. The
render used a separately captured and hashed inspection script and source
snapshot.

The source geometry remained unchanged. The preview used no rotation, uniform
normalization from 1.689961 m to 1.90 m, and recorded translation/floor
placement. The object had no parent and no shape keys. Its source Multires
modifier is level 3 and was not evaluated. The preview used a fresh Catmull–Clark
subdivision level 1; it did not use or alter the bundled modifier.

The render used the fixed front, side, rear, and three-quarter cameras at
720×960, 2.3 m orthographic scale, and target `(0, 0, 0.95 m)`, with the same
clay treatment as the native comparisons. The external body's pose, proportions,
and head terminals differ, so the views are not an exact pose/proportion match.
Root directly appraised the captures; no numeric aesthetic score was assigned.

The run used installed Blender 5.2.2, headless, CPU, two threads, through the
existing
[`run_blender.sh`](../blender-construction-trial/scripts/run_blender.sh)
launcher. No DCC, add-on, package, or renderer was installed. The exact command,
receipt, log, raw metadata and captured images are linked from
[inspection-001](results/inspection-001.md). Captures remain outside Git.

## Results and limits

The inspection is finished/complete/support for the narrow reference-use
question. The [result receipt](results/inspection-001.md) records the selected
object's raw metadata, transforms and modifiers, source hashes, exact command,
software, logs, and four captures. Its twelve-image comparison is published at
http://localhost:8765/review/independent-body-form-reference-20261005 from the
[review manifest](results/review-manifest.json).
In that published gallery, the group titled “Current native frame-envelope
reference” is the retained comparator from the experimental authored-body
framework; “native” there does not mean canonical kernel-path evidence.

The result covers one selected authored human body, one normalization, one
renderer configuration, and four static views. Root personally compared all
four external-reference views and the front/side views of the retained frame
reference and candidate 003. It does not establish population
representativeness, anatomical correctness, exact pose/proportion parity,
support or tissue quality, layer linkage, forward motion, generation,
runtime behavior, or production suitability. Root selected preparation of a
bounded top-down reference-driver-residual control experiment; that preparation
is not executed and this inspection provides no native proof. No template
adoption follows automatically.

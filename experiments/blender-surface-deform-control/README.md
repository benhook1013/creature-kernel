# Blender Surface Deform Control

Experiment lifecycle: finished

Evidence closure: complete

Technology outcome: reject

Study type: temporary built-in surface-deformation comparator

Owner: Root freezes the inputs and source, reviews the initial evidence, and
adjudicates this experiment. This is a diagnostic comparison only. It does not
adopt Blender Surface Deform, an external template, or a production runtime.

Internal window: 2026-10-05 13:20–14:20 NZDT, including source preparation,
review, immutable capture, one five-case run, and appraisal. There is no
authoring refinement allowance.

## Question and claim boundary

How does Blender 5.2.2's built-in Surface Deform modifier transport the same
borrowed human surface over the already frozen driver when the driver changes
structure, glute-proxy volume, pose, or proportions? This isolates a whole-stack
deformation comparison against the saved reference-driver residual control. It
does not isolate interpolation alone: Surface Deform has no corresponding
owner-class masks, so its bind and transfer operate across the whole source and
target surfaces.

The comparator uses Blender's [Surface Deform modifier](https://docs.blender.org/manual/pt/5.2/modeling/modifiers/deform/surface_deform.html)
with falloff `4`, strength `1`, sparse bind disabled, and no vertex group. It
binds once at the frozen human neutral target. The borrowed reference and driver
target use identity object transforms. The target stays the same object and
mesh throughout the matrix; each later case changes only its point
coordinates. A failed bind, raw-neutral identity error above `1e-6 m`, or
topology drift stops the run. There is no automatic retry, repair, refit, or
per-case bind.

This is not an anatomical result or an endorsement of a deformation method.
The frozen reference-driver baseline already has sampled glute points outside
its full-residual skin. The comparison must retain and report that failure.
Surface Deform may not improve layer compatibility, and successful image or
identity checks do not prove tissue, anatomy, collision freedom, or runtime
readiness.

## Frozen inputs and method

Root captures a new immutable `source-001` and `frozen-inputs-001` before any
Python module or Blender execution. The source capture contains this README and
`scripts/run_control.py`. The frozen inputs are copied from the preserved
reference-driver control evidence, not regenerated:

- `baseline/baseline-state.json`, `baseline/baseline-metrics.json`,
  `baseline/baseline-enclosure.json`, and `baseline/run.json` from
  `baseline-run-004`;
- `forward/forward-summary.json` and `forward/run.json` from `forward-run-004`;
- each of the four case directories under `forward/{human,anthro}/`, with its
  saved `driver-result.json`, `metrics.json`, and `glute-enclosure.json`;
- `helpers/build_control.py` from the approved reference-driver `source-004`
  capture, used only for its reviewed mesh-quality, BVH, and enclosure
  classifiers; and
- `renderer/render_scene.py` and mode-0755 `renderer/run_blender.sh` from
  `frozen-inputs-002`.

The input manifest records each copied path, byte count, mode, and SHA-256.
The runner verifies the manifest and the earlier baseline/forward completion
receipts before starting Blender, then confirms the captured inputs are
unchanged. It imports no geometry backend and does not regenerate the driver.
The reference source mesh and its original polygon connectivity are read from
the frozen `baseline-state.json`; the target triangles and IDs are read from
the same frozen baseline state. For every forward case, the saved skin
coordinates must match the frozen reference-driver vertex IDs, face IDs,
polygon connectivity, and face regions exactly.

Before binding, the adapter checks the triangulated driver target for finite
coordinates, duplicate-coordinate vertices, invalid indices, degenerate faces,
boundary or nonmanifold edges, and connected components. It reports the same
mesh diagnostics for the borrowed source, but source duplicate-coordinate
vertices alone do not reject the bind. It does not call Blender's mesh repair
or validation operators. These checks are preconditions, not anatomy scores. Surface Deform
is added before a single Catmull-Clark display subdivision modifier at level
one. Raw identity is measured before subdivision; the same fixed clay camera,
lighting, and 720×960 four-view renderer is used for every case.

The captured reference-driver helper classifies the saved 80 bilateral
`glute_main` boundary samples against the evaluated level-one output using its
fixed three-ray parity and edge ambiguity rules. The adapter also records the
nearest evaluated-surface point, unsigned distance, and normal for each sample.
Nearest distance is a separate diagnostic and does not override parity. These
finite samples are not collision proof. Raw connectivity, stable source IDs,
finite coordinates, source-face normal reversals/collapses, evaluated mesh
quality, per-case driver topology, and artifact hashes are recorded.

## Cases and evidence

The one bind and five matched cases are:

1. Frozen neutral human baseline.
2. Human shoulder-span probe.
3. Human bilateral glute-main nominal volume +20% probe.
4. Human LEFT hip-flexion 20° probe.
5. Held-out anthro recipe proportions, using the same human-reference bind.

Each case has four native clay views. The target is updated in place between
cases; the Surface Deform modifier is not rebound. The baseline's known
glute-boundary failure is reported as a compatibility failure, while the full
matrix remains a qualified transport comparison if bind, identity, and
topology preconditions pass. Any case failure or diagnostic ambiguity is kept
in the output.

The bounded reproduction command, after Root approves the complete immutable
source and input captures, is:

```bash
PATH="/home/ben/.local/opt/blender-5.2.2-linux-x64:$PATH" \
PYTHONDONTWRITEBYTECODE=1 \
python3 /home/ben/.cache/creature-kernel/blender-surface-deform-control-20261005/source-002/scripts/run_control.py \
  --control-root /home/ben/.cache/creature-kernel/blender-surface-deform-control-20261005/source-002 \
  --inputs-root /home/ben/.cache/creature-kernel/blender-surface-deform-control-20261005/frozen-inputs-001 \
  --output /home/ben/.cache/creature-kernel/blender-surface-deform-control-20261005/run-002
```

The runner invokes the captured existing launcher serially with two CPU
threads and a 20-minute owned-process-group timeout. The output directory must
be fresh. Blender, source, inputs, calibration, topology, and material remain
fixed for the one authorized packaging retry. No second Surface Deform run,
fit, or geometry correction was made. Root separately authorized the
presentation-only smooth-shading replay of saved raw outputs described below.

## Status

The first frozen attempt (`source-001`, `frozen-inputs-001`, `run-001`) exited
after 1.62 seconds with `FileNotFoundError` while writing
`blender-output/worker-state.json`: the worker had not created its parent
directory. By control flow, pre-bind checks, Surface Deform bind, raw topology
readback, and the neutral identity threshold had passed; the identity error
value was not serialized before the write failed. No case update or render
completed. Root authorized one packaging-only retry. The unchanged scientific
matrix completed in `source-002` / `run-002` in 121.33 seconds: one bind, all
five cases, and 20 native 720×960 images. Neutral raw identity error was
`6.828569911354541e-07 m`; source and input hashes remained unchanged.

The helper classified 80 saved proxy-boundary samples per case: neutral and
shoulder-span were 68 inside, 12 outside, 0 ambiguous; glute-volume was 67, 12,
1; hip-flexion was 68, 12, 0; held-out anthro was 66, 12, 2. The known sampled
layer-compatibility failure therefore remains across all cases. The anthro
source-polygon normal diagnostic reported 123 reversed polygons and no
collapsed polygons; the four human cases reported zero for both. Polygon
counts are not directly comparable to the earlier control's fan-triangle
counts.
See the [final evidence receipt](results/run-002-presentation-001.md) for the
scoped appraisal and outcome. Run artifacts and per-file hashes are under
`/home/ben/.cache/creature-kernel/blender-surface-deform-control-20261005/run-002/`.

The original `run-002` renders were flat-shaded because their polygons were
not marked smooth. A separate presentation replay loaded only the five saved
raw-deformed vertex arrays, checked each float32 materialized point and frozen
polygon loop exactly, marked polygons smooth, and applied the same level-one
display subdivision and captured renderer. It did not bind Surface Deform,
alter saved coordinates, or regenerate geometry. All 20 matched 720×960 views
completed with the nine frozen presentation inputs unchanged. Artifacts are
under `/home/ben/.cache/creature-kernel/blender-surface-deform-control-20261005/presentation-001/`;
the source and input manifests are `presentation-source-002` and
`presentation-inputs-001`. The shading-only gallery draft remains private at
`/home/ben/.cache/creature-kernel/blender-surface-deform-control-20261005/presentation-review-draft.json`;
the five-case residual-versus-Surface-Deform gallery manifest is at
`/home/ben/.cache/creature-kernel/blender-surface-deform-control-20261005/residual-vs-surface-deform-review-draft.json`.
Root published that comparison at
http://localhost:8765/review/residual-vs-surface-deform-run-002 and verified
the page, API and all 40 served asset hashes. Browser UI behaviour was not
tested. The shading-only draft remains unpublished.

See the [final evidence receipt](results/run-002-presentation-001.md) for
Root, Sol, and Astra's scoped appraisal and the retained human movement
observations. A semantic rest-chart diagnostic is the suggested next
investigation; no tuning of this closed study is planned.

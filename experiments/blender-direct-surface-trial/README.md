# Blender direct-surface reference study

Experiment lifecycle: finished

Evidence closure: complete

Technology outcome: reject

Study type: unregistered, bounded exploratory reference comparison

Owner: Root sets the local gate and directly judges form; Astra authors the
static surface; Luna prepares the frozen harness, captures and checks evidence;
Sol provides an independent critique.

Date selected: 2026-10-05

Internal window: 2026-10-05 10:08–12:08 NZDT. This two-hour bound includes
source authoring, review, capture and renders; it does not restart at first
render.

## Question

Can one explicitly art-directed neutral human surface improve the overall
body-form comparison against the strongest retained frame reference, when both
are rendered at identical fixed cameras, scale, material and lighting?

This is a static reference-quality diagnostic. It does not test a reusable
generator, tissue, frame linkage, binding, pose, motion, collision, or product
architecture. The next-step recommendation is evidence only and does not amend
the active runway or adopt a production direction.

## Scope and gate

Author one fresh neutral human cage as a single full bilateral closed mesh.
Keep only a simple neck/head terminal stub, hand stub and foot stub to support
whole-body silhouette; those regions are deferred and are not anatomy claims. Upright-anthro transfer,
frame-grid constraints, inherited mass profiles, and procedural reuse are out
of scope. The source may choose its own topology and coordinates.

Compare the candidate with the strongest retained human frame-envelope
reference using the same native camera, fixed framing and scale, clay material,
lights and render settings. Capture matched front, side, rear and three-quarter
views for both. Also render separate candidate control-cage and landmark views
from the same four cameras. Inspect the full form, including torso and
attachments, so a local shape gain cannot hide a worse overall result.
The frozen renderer uses a fixed 2.3 m orthographic scale and a (0, 0, 0.95 m)
target for every view; no candidate-specific bounding-box fit is applied.

Root directly judges the four-view form gate. The allowed sequence is one
initial candidate and at most two visible, art-directed revisions. Keep
every failed candidate and its captures; do not tune from forward poses or
relabel a failed result. Root, Sol and Astra appraised candidate 001 as smooth
and continuous but with no clear overall form gain; it was not retained as the
static reference. Root authorized one core-only revision. The revised authored
cage adds two intermediate torso rows while retaining existing semantic vertex
IDs; Root reviewed and cleared the coordinate/topology change. Candidate 002
was rendered at 720×960 and passed its 11 mechanical checks, but Root, Sol and
Astra found no clear overall form gain: a new hip ledge appeared in front and
rear views, with peaky gluteal forms in side view. Candidate 002 was not
retained. The final coordinate-only core revision changed four existing pelvic
rows without adding topology. Candidate 003 passed its mechanical checks and
repaired those local features, but Root, Sol and Astra still judged the result
mannequin-like with no clear overall form gain over the frozen frame reference.
It was not retained. This study is finished/complete/reject for this authored
cage and its two-revision process only. No forward or linkage phase ran.

## Source and method

Astra authored the pure-standard-library
[`author_body.py`](scripts/author_body.py). Its `default_definition()` returns
the static authored cage data, and `author_body(definition=None)` returns
vertices, polygon faces, stable IDs/regions, named landmarks, provenance,
display settings and limitations. The Blender adapter will create one candidate
mesh from those arrays, apply only the declared Catmull–Clark subdivision
levels, and render it with the frozen corrected frame-envelope human recipe as
an independent comparator. There is no projection, union, remesh, mass fitting,
repair or hidden frame fallback.

Candidate 001 used a 540×720 native render at the frozen camera framing.
Candidate 002 used 720×960 to improve image detail while keeping the same fixed
world camera, material, lights and samples. Their source snapshots, commands,
mesh checks and limitations are in the [candidate-001 receipt](results/initial-001.md)
and [candidate-002 receipt](results/candidate-002.md). Each source/input
snapshot was verified before its render. Candidate 003 is the final captured
source revision and received one rest render; its exact snapshot and receipt
are linked above.

The only mechanical checks are finite coordinates, valid faces, one connected
closed mesh with no degenerate faces, and source/output provenance. Cage and
landmark images are diagnostic. These checks do not measure form quality or
establish tissue, linkage or movement.

Before any module import, helper execution or geometry construction, Root must
review all outcome-affecting source and authorize a complete immutable
source/input snapshot with hashes. Sources 001 and 002 were reviewed, captured
and run; each later visible revision requires its own reviewed snapshot.
Outputs stay in fresh candidate directories. Preserve source and rendered failures. Do not
install dependencies, acquire assets, use browser UI, or change the launcher.

Use the installed Blender 5.2.2 through the existing
`experiments/blender-construction-trial/scripts/run_blender.sh` launcher, one
headless process at a time and two CPU threads. Keep outputs outside Git under
`/home/ben/.cache/creature-kernel/blender-direct-surface-20261005/`. A single
runner attempt is bounded to ten minutes; a timeout remains a recorded failure.
The runner terminates only its owned launcher/Blender process group on timeout.

## Results and limits

The [candidate-001](results/initial-001.md),
[candidate-002](results/candidate-002.md), and
[candidate-003](results/candidate-003.md) receipts record exact source
snapshots, reference and renderer hashes, commands, native image sets, `.blend`
files, mesh checks, and scoped judgments. The comparison covers one stylized
human fixture and one static rendering setup. It cannot establish broad body
quality, human anatomy, interoperability, reuse, causal construction, motion,
or production readiness. This is not a general Blender or procedural
construction impossibility result. Root published a 20-image native comparison
at [the local review page](http://localhost:8765/review/direct-surface-final-static-comparison),
covering the frame reference, three candidates and final cage/landmark views.
The page/API and all 20 image assets returned HTTP 200; no browser UI coverage
test was performed. Its manifest is [final-review-manifest.json](results/final-review-manifest.json).

The subsequent independent body-form reference inspection is recorded in the
[inspection study](../blender-reference-form-inspection/README.md). Root found
that exact external body useful as a coarse form reference in the captured
views. Root selected preparation of a bounded top-down reference-driver-
residual control experiment; it has not run and adopts no production direction.

## Decision boundary

Any retained-human product, architecture, platform, quality-promise, licensing,
cost, privacy or irreversible decision remains outside this experiment.

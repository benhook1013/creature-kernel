# Whole-body reference-envelope construction trial

Experiment lifecycle: running

Evidence closure: open

Technology outcome: none

Root selected this exploratory study on 2026-10-05 inside the
[Active runway](../../docs/project/status.md#active-runway), following the
[reference-envelope result](../blender-reference-envelope-trial/results/run-001.md).
It extends experimental authored body knowledge to upper/lower construction
and restrained movement. It accepts no product path, template dependency,
anatomical model, runtime, physics or production architecture. The two previous
calf world-normal gate failures remain recorded; this study does not revise them.

## Ownership and budget

The local window is **2026-10-05 16:10–17:40 NZDT**, including implementation,
capture review, chart appraisal, execution and evidence appraisal. One initial
candidate and at most one Root-authorized shared-method correction are allowed;
definite correctness repairs require reviewed replacement captures. No per-case
fit, observed-landmark tuning, binding replacement or automatic parameter search.
Root owns consequential source review, exact capture approval, chart appraisal,
final native-image judgment and publication. Astra authored the initial
`build_upper_chart.py`; Root assigned Sol its narrow preparation repair and
`build_body.py`; Luna owns `run_trial.py` and `inspect_case.py`.
Executors have no descendant, Git, PR, merge or production-adoption authority.

Use pinned headless Blender 5.2.2, one process and two CPU threads, the captured
renderer/launcher and existing Blender task lock. No Windows UI or browser tests.
The runner enforces owned process-group timeout and the study deadline, preserves
stdout/exit receipts and verifies exact source/input hashes before and after.

## Immutable reference and source chart

Reuse the **unchanged** 2,012-vertex/4,020-triangle cage and frozen skin binding
in `/home/ben/.cache/creature-kernel/blender-reference-envelope-trial-20261005/runs/run-001/compiled-reference.json`.
Reuse the corresponding captured external human baseline, raw human/anthro
recipes, lower semantic chart, pure lower adapter and skin decoder. Do not
decimate again, revive failed proxies or use old authored-cage IDs as external
surface correspondence. Exact input hashes belong to the new capture manifest.
External reference provenance remains in the preceding study; it is borrowed
CC0 form knowledge, not native generation or anatomy recovered from geometry.

Compile the upper chart once from actual source coordinates and topology.
Retain explicit source vertex/face selections for neck base, sternum/back,
shoulder surface tips, axillary folds, elbow level and wrist narrowing; retain
closed arm sections and provenance away from the branching shoulder. Separate
exterior landmarks from operational interior joint centres, declared offsets,
thorax axes and uncertainty. These centres are hypotheses, not skeletal anatomy.
Retain right-handed segment frames for thorax, shoulder bridges, upper arms and
forearms, and normalized geodesic cage attachments with explicit parent sets.
Section constraints live at their exact edge/plane intersection points as
graph-only virtual Dirichlet nodes. Split graph edges in intersection order,
retain fixed medial thorax/neck and bridge seeds, solve the same inverse-edge-
length harmonic law, and emit attachments only for original cage vertices.
Original upper-proximal cutting-edge endpoints are an unresolved boundary,
not evidence of thorax ownership: exclude them from the lower-plane/outside-
distal thorax seed clause and leave them free unless independently protected.
The existing cut domains, section planes and protected medial/neck criteria
remain unchanged.
Coincident constraints with different segment roles stop preparation. This
changes neither the cage mesh nor its skin binding.
Avoid Euclidean-only assignment of adjacent armpit and trunk surfaces.

Preparation emits an immutable chart/attachment artifact and matched native
front, side, rear and three-quarter chart/collar guides. **Root directly appraises
this overlay before the matrix.** That is an internal preparation gate, not a
new Ben checkpoint. Matrix execution requires Root approval of the exact
prepared artifact hash and reuses it without recompilation or fitting.

## Shared construction and declared composition

Apply recipe shoulder/elbow/wrist deltas relative to the source chart, calibrated
once with the retained raw-recipe transform. Human-to-anthro arm deltas translate
the entire chain laterally; they do not by themselves test arm length or thorax
variation. Lower hip/knee/ankle and foot semantics remain those of the retained
adapter. Both cases are **human and upright-anthro structural contexts**; head,
hands, tail and species-specific anatomy are unvaried or deferred.

The single composition is: retained lower Gaussian/posterior map first, add
upper rest-dimension/profile displacement, then apply rotation-aware normalized
dual-quaternion segment pose blending with frozen source attachment weights and
an identity thorax parent. Local length changes precede pose. The short shoulder
bridge is a geometric transition, not a scapular motion model. Source-weight
queries use the frozen source cage, with retained triangle/barycentric provenance;
they do not refit to any generated case.

Independent upper-arm girth scales transverse rest coordinates by 10%, with a
sine-squared material-length window from 0.12 to 0.88, masked by upper-arm
attachment weight and tapering through shoulder/elbow collars. Forearm girth is
unvaried. Retain the independent posterior-depth profile. Skin receives only
the evaluated cage and the unchanged frozen binding/detail decoder.

Each context uses the exact five cases below. Freeze pose axis conventions and
source measurement populations before matrix execution. The combined case is
not a tuning witness.

| Case | Structural inputs | Independent profiles | Pose |
| --- | --- | --- | --- |
| baseline | Context recipe deltas only | None | Rest |
| structural | Shoulder span +8%; upper-arm length +10%; thigh length +10% | None | Rest |
| profiles | Context deltas only | Upper-arm girth +10%; posterior depth +20% | Rest |
| pose | Context deltas only | None | Left shoulder flexion 25°; left elbow flexion 20°; bilateral hip flexion 20° |
| combined | All structural inputs | Both profiles | Same pose |

## Evidence and failure conditions

Require finite, connected, closed cage and raw/level-one decoded skin, positive
finite signed volumes and no degenerate/collapsed faces. Record distortion and
local orientation with **rotation-invariant** diagnostics. For cage triangles,
compare the actual current normal with the full composed map's transported
material normal, using a cofactor Jacobian and including position-dependent
attachment weights. Evaluate all 4,020 source triangle centroids with central
differences at 1e-5 m. Source-facet barycentric attachment weights vary along
the facet and extend constantly in its normal direction. Require local
determinants above 1e-8 and positive actual/transported-normal cosine; actual
area and edge lengths divided by differential predictions must lie in [0.2, 5].
These broad distortion limits are frozen before observations. Known rigid
rotations must not falsely fail the diagnostic.
Bare world-normal angles are informational, including for decoded skin where
the decoder has a different mapping law. These checks prove neither collision
freedom, global injectivity, tissue containment nor physical volume conservation.

Freeze arm measurement IDs, frame anchors and neck/contralateral populations
in preparation, before cases. The central girth population comprises source
cage vertices with upper-arm attachment weight at least 0.5 and material
length fraction in [0.25, 0.75]; skin IDs qualify only when all three frozen
binding-triangle corners belong to that population. Both sides must be nonempty,
or preparation stops without changing thresholds. Use the chart's actual
source neck/right-arm masks for isolation, without favourable binding subsets.
Independent girth must preserve its frame anchors and produce at least 1 mm
p95 cage and skin movement in the frozen central populations. Replacing the
modified envelope by the corresponding
baseline envelope with unchanged binding must restore baseline skin within
1e-6 m. Structural spans/lengths must follow their declared targets; measure
upper/lower coupling and preserve credible cage-alone bulk.

Compare upper pose with a pose-off counterfactual using **the same** context,
lower hip pose, structural inputs and profiles. Neck and contralateral anchors
and frozen vertex populations must differ by at most 1e-6 m. Report their
movement relative to rest separately: the retained lower map can cause drift,
so this counterfactual does not claim absolute rest isolation. The retained lower
adapter alone remains subject to its 2 mm drift limit on the previously frozen
above-chest population, relative to its corresponding lower-context baseline;
legitimate upper structural/profile displacement is not scored as lower drift.

Root inspects native cage and decoded-skin baseline, pose and combined views.
An axillary cleft, shoulder flattening/cuff, neck drag, arm–torso crossing or
loss of convincing bulk in the unseen combined case rejects integrated adequacy
even if isolated controls pass. This is a subjective gate scoped to these
captures. No mechanical score replaces it or authorizes a new product direction.

## Artifacts and continuation

The required launcher is `scripts/run_trial.py`; its capture, preparation and
matrix commands and approval hashes are recorded in the local receipt. Use
`/home/ben/.cache/creature-kernel/blender-whole-body-envelope-trial-20261005/`
for generated meshes, charts, weights and 720×960 native PNGs. Retain four views
for each baseline cage/skin and side/rear for other cases: 48 matrix PNGs, plus
preparation guides. Commit no generated meshes, images or caches.

This study advances internal prerequisites under the existing experimental
authorization. Bring Ben a decision-ready body-form/movement or product-path
choice when his judgment is needed; an internal batch or timebox is not that
checkpoint. Legacy work remains parked; no push or merge is authorized.

## Preparation correctness repair

The initial frozen `source001`/`input001` preparation stopped before chart
artifacts or renders: left elbow-collar cage vertices 1453, 1476 and 1485 were
promoted to conflicting upper-arm and forearm seeds because section selections
used both endpoints of every crossed edge. The declared intersection locations
were distinct. Root selected the graph-only virtual intersection rule above,
with independent semantic challenge, as a shared correctness repair. Preserve
the failed `preparation/prep-001` receipt; new reviewed `source002`/`input002`
and `preparation/prep-002` replace execution inputs without overwriting them.
No body candidate ran in the failed preparation.

## Operational pause after the initial candidate

Ben requested a safe pause on 2026-10-05; the already-running initial matrix
completed before stopping at 17:03 NZDT. Ten cases and 48 PNGs are preserved,
with no accepted candidate. The [run receipt](results/run-001.md) owns numerical
results, provenance and limits. Root directly inspected selected baseline,
pose and combined images and verified all 79 artifact-manifest entries.
Independent final image appraisal remains unrun. No shared body-method
correction, presentation rerender or gallery publication followed the pause.
Resume only on Ben's instruction; choose any new bounded execution window then.

Virtual Dirichlet nodes constrain the augmented harmonic solve only. Runtime
weights are interpolated from the original coarse cage, so their values at
exact section points need not equal the virtual constraints. This is a coarse
attachment surrogate, not exact section-weight conformance or mesh refinement.
The fixed renderer floor occludes lengthened feet; the saved geometry does not
show numerical foot collapse. A common scene-only repair is deferred.

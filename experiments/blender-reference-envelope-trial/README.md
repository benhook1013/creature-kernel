# Blender reference-derived structural body-envelope trial

Experiment lifecycle: finished

Evidence closure: complete

Technology outcome: reject

Root selected this bounded exploratory construction study on 2026-10-05 within
the [Active runway](../../docs/project/status.md#active-runway). It is an
experimental body-envelope surrogate using external reference shape knowledge,
not anatomical tissue, muscle containment, native generation, template adoption,
or a production architecture. The [construction path question](../../docs/research/body-construction-path-check.md)
owns the research context. Related open questions are RQ-002, RQ-012, RQ-020 and
RQ-021; this study supplies only scoped exploratory evidence.

Closure: the candidate is rejected for the declared integrated-adequacy
criteria. The run retains scoped evidence that the reference-derived cage
carries bulk and that its fixed-anchor posterior-depth intervention moves the
decoded skin; two lower-body upright-anthro pose cases fail the frozen cage
orientation gate. See the [run-001 receipt](results/run-001.md).

## Budget and execution ownership

The maximum 90-minute window begins **2026-10-05 15:15 NZDT** and ends
**16:45 NZDT**, including implementation, freeze, Root review, execution and
appraisal. One initial candidate is allowed. At most one shared-method correction
requires Root's explicit authorization, a new source/input freeze and replay of
all cases. Ordinary definite correctness repairs remain allowed inside the
window. No per-case fitting, ratio search, landmark editing, transition-width
tuning, binding replacement or appearance repair follows observations.

Root owns execution approval and direct native-image appraisal. The launcher
must capture and hash the exact implementation, inspection, launcher, retained
semantic helper and renderer before execution; it must capture baseline,
chart receipt and raw recipes with hashes. An approval digest for that exact
capture is required. Use only pinned headless Blender 5.2.2 at
`/home/ben/.local/opt/blender-5.2.2-linux-x64/blender`, one process with two CPU
threads under
`/home/ben/.cache/creature-kernel/blender-trial-20261004/blender-task.lock`.
No browser or Windows UI work is part of this trial.

## Frozen inputs and construction hypothesis

The immutable source human skin is
`/home/ben/.cache/creature-kernel/blender-semantic-rest-trial-20261005/input003/baseline/baseline-state.json`:
10,582 raw vertices, 10,590 polygons, height 1.9 m, one closed connected mesh.
The external Blender Human Base Meshes reference is CC0; its exact provenance
and normalization remain in `reference_metadata` and the retained
[reference inspection](../blender-reference-form-inspection/README.md).
Use the raw human and anthro recipes from the same `input003/recipes/` and the
chart in the immutable `runs/run-002/chart-receipt.json`. Do not extract new
landmarks, regenerate the chart, import anatomical drivers, or evaluate proxies.
The captured semantic helper is reused only for its 43-control construction,
Gaussian solve/evaluation and sampled Jacobian diagnostic.

Hypothesis: a substantially coarser continuous closed reference-derived cage
can retain the major body form itself, accept independent posterior pelvic
depth and lower-body frame inputs, and reconstruct a convincing moving skin
through one frozen local correspondence. Smooth movement alone is insufficient:
the envelope must own bulk, and the decoder must causally depend on it.

## One-time compilation

Create a mesh from the immutable raw source. Apply Blender `DECIMATE`,
`decimate_type=COLLAPSE`, `ratio=0.19`, `use_collapse_triangulate=True`,
`use_symmetry=False`, with identity object transforms. Read the resulting
triangles without subdivision, projection, smoothing, remeshing or cleanup.
Require 1,500–2,500 cage vertices, one connected closed manifold, finite
coordinates and no degenerate triangles. Failing these limits does not permit
an automatic ratio search. The cage is a reduced reference-derived surface,
explicitly not a dense skin renamed as an envelope.

For each source skin vertex, freeze the nearest cage triangle and nearest-point
barycentric coordinates. Resolve its residual in the triangle's two edge
vectors and unit normal: two dimensionless tangential components and a normal
distance in metres. The decoder uses the current triangle edges and normal;
the frozen normal distance scales by the square root of current/reference
triangle double-area. This is a geometric detail heuristic, not a thickness,
material or volume law. The binding stores topology, IDs, fixed populations,
triangle IDs, barycentric/local components and reference areas; it contains no
source-world skin position fallback.

The decoder signature is strictly
`decode_skin(evaluated_cage, frozen_binding) -> skin_vertices`. It receives no
context, morphology, frame, fullness parameter or source world skin positions.
The exact original skin topology is retained as an explicitly reference-derived
construction. Head, arms/hands and foot detail are deferred; body bulk cannot be
hidden in large residuals.

## Frozen populations, profiles and measurements

All source populations are selected once from the immutable source coordinates
and chart and emitted as exact source vertex IDs before the case loop. Let
`a=chart.rings.ankle.centroid.z`, `k=chart.rings.knee.centroid.z`,
`p=chart.rings.proximal.centroid.z`, `h=chart.axes.hip.L.z`, and
`hy=chart.axes.hip.L.y`. Classification priority is head (`z>=1.55`), feet
(`z<a`), arms/hands (`z>=p` and `abs(x)>0.26`), calf (`a<=z<k`), thigh
(`k<=z<p`), pelvis (`p<=z<=h+0.15`, `abs(x)<=0.26`), torso
(`h+0.15<z<1.55`, `abs(x)<=0.26`). Every source vertex has one population.
These are operational coordinate populations, not verified anatomical partitions.
The fixed posterior-pelvis intervention population is the pelvis population
with `y>=hy+0.04` and `h-0.15<z<h+0.15`.

The independent envelope profile is compiled once at each cage vertex:
`sin(pi*(z-(h-0.15))/0.30)^2` inside the open z window, zero outside,
multiplied by `smoothstep(0.02,0.10,y-hy)` and
`1-smoothstep(0.22,0.26,abs(x))`. Its displacement direction/magnitude is
`[0,max(y-hy,0),0]`. A **+20% posterior-depth control** adds
`0.20*profile*direction` before the structural field. This preserves the
reference's noncircular cross sections and is independent of frame anchors;
it is not a claimed 20% volume change. No primitive ellipse cover is created.

Bulk measurements trace closed loops from exact triangle-plane intersections
and mesh-edge provenance on both source and cage, with no residual offsets.
At glute `z=h-0.035`, select the unique central closed trunk loop crossing
`x=0`; multiple or missing central loops stop execution. Disjoint arm/hand
loops are excluded by component. Its positive-X half, including exact midline
intersections, measures lateral width `max(x)-min(x)` and posterior projection
`max(y)-hy`. At calf `z=(k+a)/2`, select the unique complete closed leg loop
wholly on positive X, measuring lateral width and anterior/posterior depth
`max(y)-min(y)`. Missing or ambiguous left-leg loops stop execution. Record
all loop points, mesh-edge/vertex intersection provenance, triangle IDs, areas,
and the selected loop for reference and cage. Every cage metric must differ from the
source by **at most 5% AND at most 0.010 m**. These finite section checks do
not replace Root's matched cage-alone appraisal of torso, glute projection,
thigh/calf taper, and joint continuity.

Per-population residual count, p50, p95 and maximum Euclidean size are recorded.
Torso, pelvis, thigh and calf each require p95 <=0.008 m and maximum <=0.020 m.
Deferred populations are still reported and cannot be cited as validated form.
Neutral decoded skin maximum error must be <=0.000001 m.

## Shared evaluator and ten-case matrix

Both contexts use the same compiled cage, populations, envelope profile,
binding, 43 semantic controls and Gaussian width 0.180 m. Human baseline is
identity. The upright-anthro context applies only raw recipe
`rest_anchors.hip.L/R`, `knee.L/R`, `ankle.L/R` deltas plus the retained declared
foot stance. Pelvis, chest, upper body, tail and other recipe fields remain
unapplied. Labels must say **lower-body upright-anthro control** rather than
claiming complete animal generation.

Each context runs the exact five cases below, in this order. Parameters are
fixed before compilation; the combined case is unevaluated before freeze and
is not a tuning case.

| Case | Thigh length multiplier | Posterior-depth control | Bilateral hip flexion |
| --- | --- | --- | --- |
| baseline | 1.00 | 0.00 | 0 degrees |
| thigh-length | 1.10 | 0.00 | 0 degrees |
| posterior-depth | 1.00 | 0.20 | 0 degrees |
| hip-flexion | 1.00 | 0.00 | 20 degrees |
| combined | 1.10 | 0.20 | 20 degrees |

Length extends each context's target thigh from its fixed hip; the knee delta
translates the ankle and the complete baseline foot stance controls while
leaving shank length unchanged. Semantic ring targets use the retained chart law.
Pose then rigidly rotates all each-side
target leg/foot controls except the hip control by 20 degrees around that
context's target hip, about -X (front is -Y). No ground contact is claimed.
Gaussian interpolation maps the independent-profile cage to these targets;
skin construction thereafter sees only the evaluated cage and frozen binding.

## Checks and fail conditions

Record finite coordinates, exact topology preservation, closure, component
count, degenerate faces, triangle collapse/orientation reversals against each
corresponding baseline, signed volume and sampled Gaussian Jacobians. Require
closed one-component cage and skin, zero degenerate/collapsed/reversed
triangles, finite positive signed volume, zero negative/near-zero sampled
Jacobians. Volume is measured without a conservation claim; sampled folds and
Jacobians are not collision, injectivity, anatomical or movement-quality proof.
Level-one skin subdivision uses the existing captured renderer and is inspected
separately from the unsubdivided cage. Direct native hip and combined views
remain decisive because nearest-triangle bindings can fail at decimated hips.

For fullness alone, all target frame anchors must match their corresponding
baseline within 1e-12 m, while posterior-population skin p95 displacement and
profile-active cage p95 displacement must each be >=0.005 m. Decode the
posterior-depth case again using its **corresponding evaluated human or anthro
baseline cage** and the unchanged binding; maximum difference from that
context's baseline skin must be <=1e-6 m. Replacing the envelope must restore
baseline skin. This cheap intervention has no alternative fullness input to
the decoder. Report lower-body length response and upper-body motion under
pose; upper source vertices `z>=chart.fixed.chest[0].z` must move <=0.002 m.
This population is also frozen before cases. Fullness alone must increase
posterior envelope projection and skin projection; anchors must remain fixed.

Failure of coarsening, regional detail limits, bulk checks, causal intervention,
integrity, or direct hip/combined quality rejects this candidate's integrated
adequacy. Do not compensate with altered residuals or a source-world fallback.
Root may retain scoped positive evidence while recording the failure honestly.
No general impossibility or production result follows this bounded trial.

## Reproduction and artifacts

The experiment-local launcher is `scripts/run_trial.py`; its capture and run
commands, exact approval digest and artifacts are recorded by the runner.
Generated meshes, bindings, receipts and matched modest native PNGs live only
under `/home/ben/.cache/creature-kernel/blender-reference-envelope-trial-20261005/`.
Keep scripts, hashes and small textual receipts in the repository; do not commit
large mesh arrays, images, caches or datasets. Seed is absent because the
declared construction is deterministic; pinned Blender reduction is still
implementation-dependent and requires exact capture identity.

No geometry has run at protocol creation. Root owns final lifecycle, evidence
closure, outcome and recommendation after personally reviewing exact source,
inputs and decisive captured images. This record cannot change product intent,
architecture, native-first direction, licensing policy or the human checkpoint.

# Blender semantic-rest and continuous correspondence diagnostic

Experiment lifecycle: finished

Evidence closure: complete

Technology outcome: reject for integrated adequacy; retain scoped lower-body transport evidence

Owner: Root selected and adjudicated this offline diagnostic. The reviewed
source003/input003 paired run is complete. Root and Sol reject integrated
adequacy while retaining a scoped visual lower-leg transport gain. This result
does not adopt a product, template, or native implementation path.

## Purpose and limits

Test whether one frozen, coarse surface-landmark correspondence and a separate
rest-axis reconciliation remove the observed lower-leg cuff/ankle collapse when
the external human reference is transported using only lower-body endpoint
deltas from the held-out upright-anthro recipe. The external CC0 Human Base
Meshes body remains a form control. Neither
native generation nor independent anatomical tissue is demonstrated by this
study, even if its diagnostic succeeds.

The [reference-driver receipt](../blender-reference-driver-control/results/forward-004.md)
records qualified human transport, 12/80 neutral glute samples outside, and the
anthro regression. The [Surface Deform comparison](../blender-surface-deform-control/README.md)
retains the compatibility failure and similar anthro defects. Smooth-shaded
presentations show that these are geometry problems. Another global height fit
does not supply missing semantic correspondence.

This study separates two questions: compatibility of unchanged nominal tissue
laws with a fixed human skin after hypothesized rest-axis placement, and skin
transport through a smooth landmark field. Proxy construction uses the captured
coupled driver's monotone cubic Hermite (PCHIP) material law and its frozen
glute-main centerline/profile authoring values over the unchanged anatomical
support, attachment, nominal radii and resolution; the anatomical evaluator
alone does not reproduce the archived proxy samples. A
smooth common invertible warp of
already incompatible layers would preserve the containment failure; that is
not the proposed rest operation. Exterior skin cannot establish true joint
centres, muscle dimensions or interior anatomy. Failure of baseline compatibility
remains a failure of integrated adequacy even if forward transport improves.

The [Active runway](../../docs/project/status.md#active-runway) governs scope.
Legacy work remains paused; no production, template or native-path adoption is
implied. Ben's checkpoint remains appraisal of an integrated body candidate.

The held-out case is a lower-body correspondence control: it holds the pelvis,
chest and upper body fixed and applies only the recipe's hip, knee and ankle
endpoint deltas plus the declared foot-stance target. Other recipe anchors,
upper-body shape, fullness, tail and other morphology fields are not applied.
The rendered result is a transported lower-body surface diagnostic, not a new
animal anatomy model or evidence that the complete anthro recipe was reproduced.

## Protocol and input freeze

The complete study ends by **2026-10-05 15:35 NZDT**, including preparation,
review, capture, execution and Root appraisal. Allow one initial candidate and
ordinary correctness repairs within that deadline. No anatomy, fit, radius,
landmark, transition-width or held-out recipe refinement follows a failure.
Geometry execution followed Root's review of the exact source and inputs; Root
and Sol inspected the captured outputs before closing this evidence record.

Reuse the immutable comparator `frozen-inputs-001` baseline and the
reference-driver `source-004` helper and `frozen-inputs-002` human/anthro recipes,
anatomical/frame helpers and renderer. Copy only the needed saved arrays and
definitions, retaining their existing manifest identities; no driver regeneration
or new reference import is needed for landmark extraction. Root records the
small source/input manifest and exact paths once in the execution receipt.

The complete source, selector rules, recipes, external mesh and renderer were
captured and reviewed before geometry calculations or imports. The owned run
extracted and serialized the human chart, selector provenance, exterior points
and inferred axes before either candidate case; that chart remained immutable
for both cases. No selector changed after viewing anthro results. Reflected
exterior ring/foot points are compared with the actual right surface; inferred
interior hip/knee/ankle axes are reported as clearance from that surface, not as
bilateral mismatch or asymmetry.

Coordinates are metres, +X left, +Y posterior, +Z superior; front is -Y.
Saved `baseline_structure.rest_anchors` and recipe anchors are raw recipe
coordinates. Convert exactly once with scale `1.0686164771846538` and Z shift
`-0.024578179023017916`; rotation is identity. Saved
`support_sites.rest_sites` are already calibrated world coordinates. Their
readback must not be calibrated again. For example human hip.L is approximately
`(0.10151856, 0.00961755, 0.98953897)` world, while human raw knee/ankle are
`(0.110, -0.013, 0.486)` / `(0.104, 0.009, 0.132)`.
The saved endpoint names are structural labels, not verified anatomical centres.

## Frozen method

### Human exterior chart and interior hypotheses

Use triangle/plane intersection on the fixed external reference, retaining
source polygon/triangle IDs and edge interpolation fractions. Sample horizontal
sections every `0.002 m`; identify closed left-leg loops by positive-X centroid
and select the loop nearest the calibrated human leg axis. Never use the old
nearest-segment skin ownership as anatomical evidence. Stop on ambiguous or
missing loops. Define these operational landmarks before candidate generation:

- Knee region: within `±0.080 m` of calibrated raw knee height, select the
  section with the greatest anterior prominence relative to the line joining
  the two band-end anterior extrema. This is a patella-region hypothesis, not
  a detected anatomical knee. Ties select the nearest seed height, then lower Z.
- Ankle region: within `±0.060 m` of calibrated raw ankle height, select the
  closed leg section with minimum enclosed area. Ties use the same rule.
- Hip region: retain calibrated raw hip height as an explicit unresolved seed.
  Scan downward from `0.060 m` to `0.240 m` below it for the first two separate
  leg loops whose lower-surface branches remain connected to the independently
  identified left/right foot components below the ankle cut; exclude arms,
  cross-midline loops and branches still joined below the plane. Use the section
  `0.020 m` below that split to infer proximal thigh XY, carrying that XY to hip
  height. Stop if those loops cannot be separated unambiguously.
  No skin-derived claim about the true hip centre is made. The thigh and shank
  intermediate stations are axis midpoints.
- At the selected knee, ankle and proximal-thigh sections retain anterior,
  posterior, medial and lateral exterior extrema. The section's enclosed-area
  centroid supplies an **inferred interior axis point**, separately named from
  those skin landmarks. These inferred centres are not ground truth.
- Foot continuation: from the connected positive-X foot below the selected
  ankle plane, take the posterior-most source vertex as heel and the
  anterior-most source vertex as forefoot/toe tip; tie by stable vertex ID.
  Retain their complete XYZ and source IDs. These are exterior endpoints,
  not inferred heel or metatarsal joint centres.

Extract left once; reflect X for the right chart. Compare mirrored exterior
ring/foot points with the actual right surface rather than moving the chart to
fit. Distances from inferred interior axes to the surface are clearance
measurements, not bilateral mismatch or asymmetry. Freeze the full chart,
seeds, selector bands, mirror rule and ambiguity results.
Root and Sol retained the frozen selector interpretation and rejected
integrated adequacy; no automatic fallback or alternative selector search was
used.

### Separate rest reconciliation

Keep the external human skin and topology exactly fixed. Replace only the
human internal hip/knee/ankle axis hypotheses with the chart's inferred points
(convert back to recipe space at the frame-helper boundary). Rebuild the
internal segment frames and recompute support sites and glute proxies using the
captured anatomical support/mass laws. Keep pelvis and upper-body anchors,
support local offsets, femoral attachment fractions, centreline knots, profiles,
nominal semiwidth/semidepth, fullness, resolution and radius multiplier fixed.
Do not project supports onto skin, shrink proxies, solve for enclosure, or apply
a skin warp during this step. Record original versus reconciled support
positions, nominal dimensions and measured proxy volume; changed attachment
length can change measured volume without changing nominal radii.

The frozen laws are stylized and unmeasured. This step tests their geometric
compatibility under a declared placement hypothesis; it cannot solve missing
anatomy. Report the original 80 glute material samples and reconciled samples
against the same fixed human skin, with the existing parity/ambiguity rule and
nearest-surface signed-direction/unsigned-distance diagnostics. An outside or
ambiguous reconciled sample prevents an integrated-adequacy success claim.
Transport may still run once to answer its separate mapping question.

### Continuous forward field

Use one constrained smooth ambient landmark warp rather than a nearest-segment
assignment. This is the minimal diagnostic substitute for a continuous
pelvis→thigh→knee→shank→ankle→heel/forefoot correspondence; it is not a general
anatomical chart or a proof of invertibility.

Root settled the following operational clarification before capture; it is not
a new variant. Freeze exactly **43 controls**: one calibrated raw pelvis point
and four actual ±X/±Y extrema of the largest central-trunk closed section at
calibrated raw chest Z, all fixed; and 19 controls per side: hip/knee/ankle axes
(3), thigh/shank axis midpoints (2), proximal-thigh/knee/ankle ring extrema
(4 each, 12), and heel/toe tip (2). Reflect the left leg controls to the right;
do not add foot rings, extraction controls or controls chosen after results.

Define target hip/knee/ankle points as reconciled human chart points plus the
calibrated held-out-minus-human raw structural endpoint deltas, including the
hip delta. Target thigh/shank midpoints are the midpoints of their target axes.
For the proximal ring, let its actual source centroid be `c`, source hip/knee
be `a,b`, and target hip/knee be `a',b'`. Use
`t = dot(c-a,b-a)/||b-a||²`, without clamping, and shortest-arc rotation `R`
from source to target thigh direction. Its target centroid is
`c' = a' + t(b'-a') + R(c-[a+t(b-a)])`; each ring extremum `p` targets
`c' + R(p-c)`. Preserve the full three-dimensional offset, including its
longitudinal component. Knee-ring centres are the source and target knee axes;
their rotation maps the normalized sum of source thigh/shank unit directions
to the normalized sum of target directions. Ankle-ring centres are the source
and target ankle axes; their rotation maps source to target shank direction.
Each knee/ankle extremum uses the same centre-plus-rotated-full-offset rule.
Reject zero-length axes or bisectors. No transverse-size fitting is permitted.

Freeze one ankle→forefoot stance hypothesis:
target forefoot/toe tip equals the extracted human forefoot plus the ankle's
lateral X displacement only; its Y/Z remain at the human reference contact
level. This is a prescribed target, with no post-hoc ground snap or
anthro-specific art adjustment. Define source foot axis from human ankle to
human forefoot and target foot axis from target ankle to target forefoot. For
the heel, decompose its human
ankle-relative offset into parallel and transverse components along the source
foot axis. Scale only its parallel component by target/source foot-axis length,
then rotate both components with the shortest-arc source→target foot-axis
rotation and add target ankle. Reject a zero-length axis. Human neutral uses
identity rotation, unit length scale and the original points exactly. No
heel/forefoot landmarks exist in the saved recipes: this is an explicit stance
and elongated distal-foot hypothesis, not verified digitigrade anatomy, ground
contact or force support. Report the resulting heel height, foot-axis length
and rotation; do not repair them. The hip region bridges fixed pelvis to moving
leg. Before solving, all 43 neutral targets must equal their source controls
within `1e-12 m`; otherwise stop rather than overriding the neutral result.

At these distinct frozen source control points `p_i`, solve once per case for
`W(x) = x + sum_i a_i exp(-||x-p_i||² / (2 L²))`, with `L = 0.180 m`.
The target-minus-source displacements are the right-hand sides. Use the same
control list and kernel width in all cases, no regularization or per-case fit.
A small partial-pivot Gaussian solve needs only existing Python/Blender tools;
reject duplicate controls, pivots below `1e-10`, nonfinite coefficients or
control residual above `1e-6 m`. There is no segment endpoint clamp and the
spatial field is smooth across segment boundaries. Kernel width is the frozen
transition scale, not an optimization variable.

Apply `W` directly to original reference vertices, reconciled internal guide
points and proxy samples/vertices; preserve all source topology and material
IDs. Do not use either earlier binder or Surface Deform. Human neutral has
zero displacements and must reproduce raw reference coordinates within
`1e-6 m`. Measure proxy deformation and volume rather than assuming physical
preservation.
Common forward warping of skin and proxies supplies no tissue-to-skin causal
evidence; this study may answer only the transport subquestion.

## Matrix, falsifier and evidence

Run only human neutral and the held-out lower-body correspondence control. No
pose witness, shoulder, volume, alpha, width or morphology variants are planned.

For each case retain matched fixed-reference, candidate raw-skin, evaluated
smooth level-one skin, and structure/support/proxy-overlay views under the
captured 720×960 four-view clay renderer. Root personally inspects decisive
human and anthro evidence; visual-review operations follow their existing
workflow. Record landmark-target residuals separately from shape appraisal.
If intended knee/ankle/heel positions are reached but cuffs, collapsed ankle or
rear-knee defects persist, reject sufficiency of this frozen shared-chart
mapping. Landmark agreement alone cannot pass. Baseline tissue incompatibility
also remains independently disqualifying for integrated adequacy.

Serialize exact raw-deformed coordinates with source vertex IDs, polygon loops,
face IDs and deterministic fan-triangle IDs; also serialize evaluated skin
coordinates, connectivity and evaluation-specific IDs. Retain per-source-face
and per-fan-triangle normal reversal/collapse IDs, normals/areas and reference
comparators, and corresponding evaluated diagnostics. Retain per-sample mass,
station, angle, world coordinates, classification, nearest evaluated point,
normal and distance. Overlay geometry must refer to those same saved arrays.
Record mesh quality, finite-coordinate checks, sampled warp Jacobian signs,
nominal/actual proxy measurements and hash identities; sampled Jacobians and
parity are diagnostics, not injectivity or collision proofs.
Evaluate the analytic Gaussian-field Jacobian on a `0.05 m` Cartesian lattice
anchored at the fixed reference bounding-box minimum, clipping the last sample
on each axis to the corresponding maximum bound.

## Execution and stop conditions

Reuse the captured `renderer/run_blender.sh` launcher, headless, CPU two,
serial under one existing experiment lock; no UI, dependency installation or
parallel Blender processes. The owning runner uses a fresh exact output path,
captures stdout/stderr, start/end times, process-group identity, exit/timeout
and source/input hash checks, and imposes a timeout no longer than 20 minutes
or the remaining study deadline. Preserve all failed attempts and receipts.
Ordinary packaging/arithmetic repairs require a new reviewed source capture;
they cannot change the frozen semantic hypothesis or become a refinement round.

The run stopped on the original replay guard before paired cases; that failed
attempt is preserved. The corrected, reviewed run completed the two frozen
cases without refinement or replacement variants. The saved evidence does not
meet integrated-adequacy criteria. Root records the scoped reject and retained
transport evidence in [the final receipt](results/run-002.md); the
[gallery manifest](results/run-002-gallery.json) references exact image hashes.
The nonblocking preview is http://localhost:8765/review/semantic-rest-lower-body-run-002.
Root verified its page, API and all 20 served image hashes and byte counts;
browser UI interaction was not tested.

Capture command: `python3 experiments/blender-semantic-rest-trial/scripts/run_trial.py --capture`.
It creates the immutable source and input captures at
`/home/ben/.cache/creature-kernel/blender-semantic-rest-trial-20261005/source003`
and `/home/ben/.cache/creature-kernel/blender-semantic-rest-trial-20261005/input003`.
The approved geometry command was: `CK_SEMANTIC_REST_APPROVED_CAPTURE_SHA256=ccbcef397953df6e6903acee9e46a3eed9b5ef4eccba9d03e90ccf405e3f6d2a python3 experiments/blender-semantic-rest-trial/scripts/run_trial.py --run-output /home/ben/.cache/creature-kernel/blender-semantic-rest-trial-20261005/runs/run-002`.
The source001/input001 captures remain preserved after pre-execution review;
source002/input002 also remain preserved. Its authorized run-001 attempt stopped
at the original-proxy replay guard before paired cases or renders; its chart
receipt and failure log are retained. Run-002 completed in 109.6 seconds with
exit code 0 and source/input hashes unchanged. Source003 and input003 manifest
SHA-256 values, approval digest, run receipt, measurements and limitations are
recorded in the final receipt.

Recommended adversarial level: Single — bounded diagnostic and reversible
implementation; anatomical assumptions and the sufficiency claim need one
independent challenge, without implying product adoption.

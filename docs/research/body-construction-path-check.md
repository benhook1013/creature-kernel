# Proposed body-construction path check

**Status: Proposed.** This research note is non-normative. On 2026-10-05 Ben
authorized a bounded experimental comparison using Astra-authored human and
upright-anthro bodies. This authorizes only the experiment, not a production
direction or adoption of authored meshes.

> **Historical research synthesis.** This note records evidence and the
> recommendations made at the time. The current experimental hypothesis is the
> [reference-informed body-construction direction](blender-construction-direction.md);
> execution remains governed by the paused [Active runway](../project/status.md#active-runway).

## Evidence prompting the question

The first source-binding candidate was run on four frozen human and
upright-anthro baseline/combined skins. All jobs and integrity checks passed:
rest geometry stayed fixed, all vertices had normalized weights within declared
owner sets, and arithmetic replay matched the saved output. These checks do not
establish good movement. Root and an independent reviewer rejected this
candidate after seeing joint pinches; local hip-region proper-crossing counts
rose from zero under the existing binder to 82/190–191 at baseline hip 35°/70°
and 193/650 at combined hip 35°/70°. These finite local samples do not prove
continuous collision or general anatomy quality. The complete record is the
[initial source-binding candidate](../../experiments/blender-source-binding-trial/results/initial-candidate.md).

The candidate also had localized benefits: isolated tail movement reduced
glute-mask motion substantially, and isolated hand movement increased hand
motion. Hip/glute motion was mixed, including reduced human-baseline glute
movement. The largest adjacent-edge L1 weight jumps reached 2.0, concentrated
at axial/arm or forearm source boundaries. Thus the method has measurable
ownership effects but its result was not retainable.

There is a design mismatch to resolve before treating this as a reusable
construction method. Current shoulder-trunk rows can include neck/head owners,
while upper-hip rows can include spine owners. Proposed collar targets are
spine/clavicle/humerus at the shoulder and pelvis/thigh at the upper hip.
Hard-remapping those coarse rows to the collars would silently change boundary
semantics; the first experiment did not test the proposed collar targets.

## Completed authored-body comparison

The authorized experiment began with human and upright-anthro rest form only;
root used this as an internal quality gate, not a Ben-per-attempt checkpoint.
Revision 03 remains a coarse authored reference. The completed bounded
comparison compiled its frozen references, then generated baseline, isolated
structure and fullness changes, restrained and midpoint poses, and an unseen
width/length/fullness combination for both contexts. The corrected checker
measured independent structure and fullness responses through the frame-
attached envelope to evaluated skin, with anchors fixed under fullness. A
source-cage hip-only witness showed distal arm nodes unchanged while the thigh
moved. See the [corrected result](../../experiments/blender-authored-body-trial/results/integration-corrected.md)
for exact receipts, reproduction and limits.

This is a controllable geometric envelope surrogate, not independently
reconstructed anatomical tissue: it has no independent muscle paths, insertion
anatomy, interior dimensions or volume laws. Root retained it as limited
experimental evidence, not finished-body quality. Rear glutes remain weak,
posterior projection emphatic, and shoulder/hock forms generic. Sampled results
do not prove continuous movement, collision safety or broad anatomy quality.
No per-variant hand repair was used.

The working method hypothesis allowed shared authoring to fit shape and
structure once; after reference compilation, generation proceeded from
structure, frozen authored patch/attachment knowledge and independently
controlled transverse/depth envelope inputs to skin and sampled movement,
without per-variant artist or LLM repair. This is experimental evidence, not an
accepted product architecture. Broader, more demanding poses remain a later
challenge.

One bounded shared joint-reconciliation solver around explicit source or
geodesic collars and coherent targets remains a separate Proposed mechanism;
it has not been implemented or tested. Astra's source and native-image
inspection concluded that current primitive-union construction is
underdeveloped for the quality goal. The separate anatomical-mass study
finished with a rejected candidate; its sampled mass points escaped evaluated
skin in every matrix case. See its
[study record](../../experiments/blender-anatomical-mass-trial/README.md) and
[result](../../experiments/blender-anatomical-mass-trial/results/initial-002.md).
The bounded jointly authored coupled-cover study finished/complete/reject.
Candidates 001–003 were rejected for no clear overall form gain. Candidate 003
passed 74 mechanical checks and had 192/192 sampled points inside skin in both
contexts, but these bounded samples do not establish complete containment.
No forward cases ran and no general impossibility claim is made. See the
[study](../../experiments/blender-coupled-cover-trial/README.md) and its
[candidate-001](../../experiments/blender-coupled-cover-trial/results/rest-gate-initial-001.md),
[candidate-002](../../experiments/blender-coupled-cover-trial/results/rest-gate-candidate-002.md),
and [candidate-003](../../experiments/blender-coupled-cover-trial/results/rest-gate-candidate-003.md)
receipts. Neither Astra's assessment nor this experiment accepts a production
direction.

The separate [Blender reference-form inspection](../../experiments/blender-reference-form-inspection/README.md)
supports only the usefulness of that exact external body as a coarse form
reference under its captured views. The bounded
[reference-driver control](../../experiments/blender-reference-driver-control/README.md)
is finished/complete/reject for integrated adequacy while retaining limited
borrowed-human transport evidence. Sampled tissue escapes and held-out
lower-leg ridges remain; see the [forward-004 receipt](../../experiments/blender-reference-driver-control/results/forward-004.md).
The separate [Surface Deform comparison](../../experiments/blender-surface-deform-control/README.md)
also rejected integrated adequacy: matched smooth views retain modest human
form but preserve the baseline tissue escapes and held-out distal-leg
distortion. Shared relative rest placement and continuous semantic
correspondence were examined separately in the
[semantic-rest diagnostic](../../experiments/blender-semantic-rest-trial/README.md).
Its combined rest/chart/stance method visibly improved lower-leg transport,
while inferred rest-axis placement worsened sampled tissue compatibility.
The [run-002 receipt](../../experiments/blender-semantic-rest-trial/results/run-002.md)
retains that useful transport result and rejects integrated adequacy. A common
warp supplies no tissue-to-skin causality and cannot repair existing containment
if it is invertible. At the time this synthesis was written, further transport
comparisons appeared to have diminishing value, and the next useful milestone
was proposed to preserve convincing form while demonstrating independent
tissue/envelope inputs influencing skin. That recommendation is superseded by
the current direction and pause; it is not an execution instruction. It was
Root's experimental prioritization, not an accepted architecture or native-path
change. Current continuation belongs to the Active runway.

Root selected a bounded [reference-derived body-envelope trial](../../experiments/blender-reference-envelope-trial/README.md)
after Astra's difficult-3D advice and an independent Sol challenge. Compile
convincing reference form once into a substantially coarser bulk envelope,
freeze local skin correspondence and detail, then test independent frame and
posterior-depth controls through envelope-only skin reconstruction. The cage
alone must retain major body form; residual offsets cannot supply missing bulk.
The failed glute proxies remain archived, while this replacement explicitly
claims a structural body-envelope surrogate. Its scoped causal intervention
and paired matrix supplied scoped positive evidence: a 2,012-vertex cage carries
bulk with body detail below 4 mm, and independent depth drives skin with fixed
anchors and a passing baseline-envelope intervention. The
[run-001 receipt](../../experiments/blender-reference-envelope-trial/results/run-001.md)
preserves two calf world-normal failures under the frozen protocol; these
indicate reorientation without proving folding or inversion. No anatomical,
native-generation or product-path adoption follows.

Root selected the [whole-body envelope trial](../../experiments/blender-whole-body-envelope-trial/README.md)
after bounded Astra advice and Sol evidence challenge. It adds an upper chart,
geodesic shoulder/arm parentage, segment-local dimension/profile controls and
rotation-aware pose blending to the lower adapter. The unchanged cage and
decoder must preserve form under an unseen upper/lower combination. Root
appraised the prepared chart before the ten-case matrix. The initial candidate completed and
Ben then requested a safe pause. Root's selected native inspection retains
promising coarse form and restrained movement, but posed neck skin fails
isolation and all five anthropomorphic structural cases fail a local calf
orientation check. No candidate is accepted; independent final image review,
shared correction and floor-only presentation repair remain unrun. See the
[paused run receipt](../../experiments/blender-whole-body-envelope-trial/results/run-001.md).
The envelope remains a geometric bulk surrogate; independent anatomical tissue,
full anthro construction, broader movement and a native production path remain
unproven. No new product or architecture direction is accepted.

The proposed product reference path is native programmatic generation without
a handcrafted base mesh; external authored-mesh conformance is a later path in
[vision and scope](../product/vision-and-scope.md) and [DR-0005](../decisions/DR-0005-initial-product-boundary-and-reference-workflow.md).
This comparison tested whether authored body knowledge is a useful construction
alternative and whether the proposed native-first boundary merits
reconsideration. It did not test or claim success of the canonical native
pipeline, adopt or revise the product reference path, or make a production,
runtime, anatomy or architecture claim. It does not reopen any closed trial.

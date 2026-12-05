# Current experimental direction: reference-informed body construction

Status: Current experimental working hypothesis; production adoption undecided
Revision: 2
Date: 2026-10-05

This document records one current research direction. It is not a product,
specification, or architecture contract, and it does not authorize geometry
work while the [Active runway](../project/status.md#active-runway) is paused.
The [current handover](../project/current-handover.md) is a live pointer only.

## Intended outcome

The long-term goal is hands-off generation of convincing ordinary human and
upright anthropomorphic characters, with equal importance given to both
contexts. The long-term aspiration is to approach the quality of good
independent and hobby character-animation artists. Recognizable coarse bodies
are intermediate results, not the endpoint. Each generated body should come
from a reusable process rather than per-body manual repair. Assets should retain
semantic body knowledge and a path to runtime use and higher-quality offline
scenes; this research selects no engine or fidelity split.

A successful construction method must preserve meaningful body structure and
make independent bulk, tissue, attachments, and skin responsibilities affect
one another coherently. Head, hands, and species-specific detail may remain
coarse during early evidence, but structural collapse or disconnected body
parts cannot be deferred as a detail issue. These are goals, not demonstrated
quality claims.

## Current experimental hypothesis

Learn from credible authored or external reference form before generation.
Compile reusable construction knowledge from it: a coarse structural envelope,
attachments, and controls that can be evaluated for new human and upright
anthropomorphic inputs. Generate skin from the evaluated envelope plus frozen
local detail. The construction method should explain how structural changes
carry attached tissue and how independent fullness or depth changes influence
the resulting skin, without per-case artist or model repair.

Creature Kernel owns source meaning, semantic identity and construction lineage;
Blender consumes derived experimental inputs for geometry, binding and preview.
The route uses Blender as an offline experimental construction and inspection
tool. It does not adopt an authored asset or template as the production body,
select Blender as a required runtime, or decide the product's reference path.
The proposed native-generation boundary remains in
[vision and scope](../product/vision-and-scope.md) and
[DR-0005](../decisions/DR-0005-initial-product-boundary-and-reference-workflow.md);
this research does not alter it or reactivate a parked builder. Portability
beyond the current offline setup is unproven.

## Evidence and limits

The reference-derived envelope study showed scoped construction evidence: its
2,012-vertex cage carried coarse bulk, and independent depth affected decoded
skin with fixed anchors. Under its frozen protocol, integrated adequacy was
rejected; see the
[reference-envelope run receipt](../../experiments/blender-reference-envelope-trial/results/run-001.md).

The later whole-body envelope run compiled that reusable cage and upper-body
chart, then completed ten human and upright-anthro cases with 48 images. It
showed the candidate's failures as well as its retained coarse form. Four posed
cases exceeded fixed neck-skin isolation by about 0.633–0.636 mm, and all five
upright-anthro structural cases failed a local right-calf material-orientation
check. Those checks do not prove continuous inversion. Root inspected selected
native images; independent final image appraisal remains pending. The
[whole-body run receipt](../../experiments/blender-whole-body-envelope-trial/results/run-001.md)
owns exact measurements, gates, and provenance.

The envelope is a geometric bulk surrogate, not independently reconstructed
anatomical tissue. The work has not demonstrated a complete anthropomorphic
body model, muscle anatomy, physics, collision safety, a portable runtime
boundary, or production quality. A fixed preview floor occludes part of some
lengthened feet; no presentation rerender is authorized while paused.

## Conditional next steps

After Ben resumes, Root chooses a fresh bounded step and time window within the
recorded scope:

1. Review the whole-body failures and remaining visual evidence.
2. Decide whether to authorize a bounded shared attachment or construction
   repair. Any repair applies to the common method, without per-case changes or
   newly tuned thresholds.
3. If that shared method is credible, test it on paired human and upright
   anthropomorphic shape and pose cases using the same construction process.
4. If those results support continuation, test experimental integration of
   meaningful construction layers with Creature Kernel source inputs and gather
   thin portability evidence. Bring Ben a decision-ready body-form and movement assessment before any product,
   native-path, runtime, or quality promise is made.

The current pause is not lifted by this sequence. Do not create a checkpoint
after each batch, extend an expired timebox, or return to contour-only polish.
Any execution must follow the applicable contributor workflow and experiment
README. Model and role choices follow the existing delegation workflow; the
resource default is one headless Blender process using two CPU threads.

## Relationship to prior critique

The two linked independent reviews assessed Revision 1 only, at its recorded
target. They recommended acceptance for a trial subject to scoped design and
adoption findings. They did not review this Revision 2, execute Blender, or
verify the resulting capabilities:

- [Revision 1 anatomical and generative feasibility review](blender-construction-direction-review-01.md)
- [Revision 1 integration, scope, and tooling review](blender-construction-direction-review-02.md)

The former [parallel trial plan](blender-construction-trial-plan.md) and
[quality-ceiling assessment](blender-quality-ceiling-assessment.md) are
historical planning evidence, not operative procedures. Current execution
status belongs only to the [Active runway](../project/status.md#active-runway).

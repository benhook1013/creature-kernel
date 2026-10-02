# Proposed Blender trial: parallel execution plan

Status: Proposed execution plan; Ben's approval and resume instruction pending
Revision: 1
Date: 2026-10-02

This plan turns the reviewed [Blender construction direction](blender-construction-direction.md)
and its [anatomical review](blender-construction-direction-review-01.md) and
[integration review](blender-construction-direction-review-02.md) into a
plan for two or three active execution agents. It is planning only:
it does not accept the product direction, authorize a trial, change the
recorded Active runway, or resume the paused Main Worker. On an authorized
resume, the lead records a short trial timebox within Ben's agreed scope. The
current [Active runway](../project/status.md#active-runway)
and [pause handover](../project/current-handover.md) remain the live checks.

## Proposed execution shape

Treat “two or three” as execution agents, excluding the Overseer. Keep one
existing Astra Main Worker as anatomy and integration lead, with up to two
bounded Sol 6.1 workers on demanding geometry or visual tasks; use Luna for
mechanical setup and routine checks. This routing is provisional and must be
checked against the delegation workflow and capacity at resume. It predicts no
throughput. Use two active lanes whenever a third cannot consume settled
inputs. Do not create three persistent chats or a standing team.

The Main Worker owns one integrated generator and all changes to shared source
and Blender scenes. The Overseer prioritizes work and reviews consequential
images, evidence, and architecture implications; it does not duplicate worker
investigations. Before parallel work, the lead pins a small experimental input
and output handoff: landmarks, units, rest axes, morphology controls and ranges,
baseline references, plus the named shoulder and hip relationships from
structure through tissue to skin. This is a local recipe record, not a
canonical graph, universal schema, or worker protocol. The lead settles the
initial representation, mapping, and rebuild path, then owns headless setup
and the first whole-human body. The shared handoff is the brief serial step;
B can prepare the variant harness and C can investigate its local construction
question as soon as those inputs are clear, before the first body is finished.

| Lane | Initial assignment | Later assignment and boundary |
| --- | --- | --- |
| A — Main / integration lead | Pin recipe and dependencies; build the shared construction method, human baseline, and first complete coarse body. | Integrate all source and scene changes; build upright anthropomorphic context and repair shared systemic issues. |
| B — proof and controls | From settled inputs, exercise structure-only and fullness-only counterfactuals, shared source-to-rig data, morphology variants, skin/region mapping, and export evidence. | Return reproducible results and focused diffs; rerun only affected checks after integrated fixes. |
| C — bounded geometry / visual | Scout one difficult shoulder/hip construction or topology question using the pinned landmarks and controls; return a module or recommendation, not a competing body builder. | Once the first body exists, independently critique anatomy and deformation against identified references; recommend reusable corrections, not per-body mesh edits. |

Give workers disjoint source files or snapshots, separate `.blend` files,
output paths, and processes. Only the lead edits the shared scene or integrates
source. Never edit one live Blender file concurrently. Use headless builds and
renders to avoid unexpected desktop windows. Scope commands to the candidate
and requested evidence. Escalate difficult 3D judgment to bounded Astra advice
only when it can materially help.

## Milestones and stop points

1. **Get an integrated body early.** Produce one shared-recipe human with a
   coarse whole-body silhouette and connected limbs before polishing any one
   region. B and C develop against the settled handoff in parallel, then consume
   actual body outputs as they become available.

2. **Prove the recipe across both contexts.** Build human and upright
   anthropomorphic baselines, then width-only, fullness-only, limb-length-only,
   and one predefined interacting variant per context. Choose the combined
   variant to stress a shoulder or hip transition. Rebuild from the pinned
   recipe without fixture-ID repairs. Record context-specific modules and
   coefficients, and test nominated anchors: fullness changes preserve them;
   structural changes carry attached tissue through the named dependencies.
   Compare structural layers separately from final skin. Exercise baseline and
   combined variants in representative restrained shoulder/hip poses; a full
   matrix of pose-by-variant combinations is unnecessary.

3. **Reach Ben's visual checkpoint.** Spend a short, explicit correction
   window on systemic issues that affect reusable construction, then show
   matched whole-body rest and restrained-pose views, the variants, structural
   overlays, and residual issues. Agree a small reference set and concrete
   quality floor before the run. Lighting and materials must not hide form.
   The lead and visual worker inspect independently; the Overseer synthesizes
   consequential judgments. Bring Ben overall quality and scope choices at the
   named checkpoint, not routine part-by-part reviews. Use an existing
   lightweight preview if readily available; do not build a gallery for this
   trial. This checkpoint is evidence for Ben's appraisal, not an adoption
   decision.

4. **Test a thin export after bindings stabilize.** B can own an inspectable
   export of one mesh, joints, weights, regions/source identifiers, and any
   pose-correction data needed to explain one demonstrated pose outside live
   Blender evaluation. This is not a game-engine or full-runtime project. If it
   misses the timebox, report construction evidence separately and portability
   as inconclusive. Then probe one reusable quality-ceiling feature at a
   difficult transition, preserving its contour through the selected pose;
   do not attempt a finished human. If the timebox requires more than this
   trial, ask Ben before extending it.

Keep lightweight effort notes for setup, anatomy rules, backend debugging,
integration, manual intervention, automatic rerun, and export. Mark historical
effort unknown where it is unknown. Attribute results to the tested recipe and
backend operations, not to Blender universally. If the native procedure misses
the agreed quality or effort floor, a parameterized authored-template
comparison is a separate option for Ben to disposition, not an unannounced
third lane. Procedural recipes and authored mesh inputs retain distinct
provenance.

At resume, the lead sets an explicit trial timebox based on available reset capacity and
setup uncertainty; do not promise completion in one reset or substitute a
calendar day for the agreed scope. Parallel work should shorten the critical
path, not keep agents busy. Continue beyond the early visual checkpoint only
for the remaining trial Ben agreed to. Stop at a scope or retained-human
direction boundary, budget boundary, or human checkpoint. Routine reversible
construction choices and shared corrections remain the lead's responsibility.
The final report should state
whether the trial produced a better repeatable body, what the dependency and
pose checks showed, the effort and export result, residual quality risks, and
whether to continue, adopt, or revise. Adoption still requires Ben's decision
and the relevant canonical updates.

The proposed ordering makes the bounded Blender trial the primary geometry
work on an explicitly authorized resume. It preserves the PR #128 / upper and
CI/decoder workstreams without requiring them to finish before the trial; it
does not itself reorder the Active runway. Pending dual Sol CI reviews remain
separate from the completed Blender direction reviews and are not a trial
checkpoint. No implementation, trial execution, or adoption is authorized by
this plan alone.

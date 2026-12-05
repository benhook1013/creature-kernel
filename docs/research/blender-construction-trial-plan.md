# Proposed Blender trial: parallel execution plan

Status: Proposed execution plan; Ben's approval and resume instruction pending
Revision: 3
Date: 2026-10-04

> **Historical planning record — inactive.** This plan preserves its original
> proposed execution design; its role, model, lane, and checkpoint instructions
> are not operative. Current status belongs to the [Active runway](../project/status.md#active-runway)
> and the [current experimental direction](blender-construction-direction.md).

This plan turns the reviewed [Blender construction direction](blender-construction-direction.md)
and its [anatomical review](blender-construction-direction-review-01.md) and
[integration review](blender-construction-direction-review-02.md) into a
launch plan for one Main Worker and three available bounded subagent slots.
It is planning only:
it does not accept the product direction, authorize a trial, change the
recorded Active runway, or resume the paused Main Worker. On an authorized
resume, the lead records a short trial timebox within Ben's agreed scope. The
current [Active runway](../project/status.md#active-runway)
and [pause handover](../project/current-handover.md) remain the live checks.

## Proposed execution shape

Use Sol 6.1 by default for the Main Worker and Overseer, consistent with this
usage-conscious side project. The three subagent slots available to each
persistent chat remain available; use any or all when independent work warrants
it, without quotas or permanent staffing. Route routine setup, tooling, and
checks to Luna, and demanding geometry, proof, or visual work to Sol 6.1.
Astra is an optional, scoped escalation for consequential anatomy or
representation problems, not a required reviewer at every checkpoint. Check
capacity and the delegation workflow at resume; this routing predicts no
throughput. The lanes below are optional work partitions; no subagent is
required when independent work does not warrant one. Do not proliferate
persistent chats or create a standing team.

Proposed compute default: keep all three agent slots usable for independent
reasoning, while initially serializing actual Blender build and render
processes because hardware is shared with Ben's main-project threads, separate
from token or model budget. Start previews with two CPU threads and modest mesh,
image, and sampling sizes; increase only when evidence needs it. Headless runs
avoid interface overhead, but geometry and rendering still consume compute.

The Main Worker owns the integrated generator and shared Blender scene.
Subagents may implement assigned modules and tooling in disjoint files or
isolated snapshots, with separate processes and output paths; Main integrates
their changes. The Overseer prioritizes work and reviews consequential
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
| B — proof and controls | From settled inputs, build the variant harness and exercise structure-only and fullness-only counterfactuals, shared source-to-rig data, morphology variants, and skin/region mapping. | Return reproducible evidence and focused implementation diffs; rerun only affected checks after integrated fixes. |
| C — demanding geometry / visual | Scout one difficult shoulder/hip construction or topology question using the pinned landmarks and controls; return a recommendation or bounded module, not a competing body builder. | Once the first body exists, independently critique anatomy and deformation against identified references; recommend reusable corrections, not per-body repairs. |
| D — routine tooling / reruns | Prepare headless tooling in assigned files, lightly schedule Blender processes serially at first, and rerun the pinned recipe against settled inputs, reporting reproducible outputs and failures. | After bindings stabilize, produce thin-export evidence from isolated inputs; return focused diffs and results for Main Worker integration, without editing the shared live `.blend` file. Scheduling is task-local; add no permanent monitoring or infrastructure. |

Give subagents disjoint writable files or isolated snapshots, separate `.blend`
files, output paths, and processes. Keep one writer per source file and let Main
integrate shared-scene changes. Never edit one live Blender file concurrently.
Use headless builds and renders to avoid unexpected desktop windows. Scope
commands to the candidate and
requested evidence. Escalate consequential anatomy or representation questions
to Astra only when scoped advice can materially help. Do not change global WSL
settings to manage compute use.

## Milestones and stop points

1. **Get an integrated body early.** Produce one shared-recipe human with a
   coarse whole-body silhouette and connected limbs before polishing any one
   region. B, C, and D may develop against the settled handoff in parallel when
   independent work warrants it, then consume actual body outputs as they
   become available.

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

4. **Test a thin export after bindings stabilize.** D can own an inspectable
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

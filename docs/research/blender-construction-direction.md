# Proposed direction: anatomy-driven creature generation using Blender

Status: Proposed for critique
Revision: 1
Date: 2026-10-02
Ben approval: Pending

This document proposes a direction hypothesis for critique. It is not evidence,
an adopted product or architecture contract, an implementation authorization,
or authorization to resume or reorder any workstream. The Main Worker remains
paused under Ben's instruction. This draft does not replace the named human
checkpoint in the [Active runway](../project/status.md#active-runway).

## User outcome and current gap

The intended outcome is hands-off generation of convincing human and upright
anthropomorphic characters. Over time, they should approach the animation and
scene quality of good independent character and animation artists, while
retaining runtime-capable assets and meaningful body structure. Recognizable
rough bodies are intermediate evidence, not the intended endpoint. Ordinary
human anatomy matters as much as the anthropomorphic case. The near-term target is the two current
contexts in the runway, not arbitrary anatomy and not a detailed wolf-specific
mandate. These are quality goals, not measured or demonstrated results. See the
[vision](../product/vision-and-scope.md) and [requirements](../product/requirements.md),
especially CK-PROD-010, -012, -013, -020, -024, and -041.

Current experiments contain useful source and binding work, and useful
separation of thorax and abdomen responsibilities. They do not yet establish
an accepted, complete anatomical construction system. Cage indices, topology,
and formula constraints belong to experiments unless promoted through the
appropriate owner; they are not the user outcome. Recent effort has also gone
to integration and review. Demos do not establish quantitative speed,
capability, or quality claims.

## Proposed construction boundary

Creature Kernel would own the semantic meaning of source inputs: dimensions,
frames, attachments, independently meaningful structural and soft-tissue
responsibilities, lineage, repeatable controls, and checks against downstream
consumers. Blender is proposed as an offline geometry, binding, and preview
backend, driven by derived inputs through Python procedures, Geometry Nodes,
modifiers, or a combination selected by evidence. Reusable procedures should
let AI help design and refine the construction method; generating a new body
should not require hand repair of that body. Blender would not be a required
runtime or game engine, and using it would not supply anatomical knowledge by
itself.

The boundary is logical, not a claim that a production graph already exists.
Any prototype may use explicitly identified experimental records and mappings;
it must not describe them as a canonical graph implementation. The proposed
lineage is shared from source through skeleton and structural envelope, tissue
and form, skin, and then binding and poses. The internal layers may use curves,
envelopes, fields, or other representations. Each layer should have inspectable
dependencies and an independent purpose; labels alone do not make layers
meaningful, and the proposal does not require a full finite-element muscle
simulator.

Use Blender to replace candidate custom geometry responsibilities when
comparative evidence supports it. The test should exercise the construction
method itself, rather than append Blender as another renderer to the old
builder. There is no requirement to preserve legacy cage indices, geometry
algorithms, or low-resolution constraints. Existing admitted numeric and
identity contracts remain intact; Blender floating-point behaviour does not
silently change specifications. Versioned experiment inputs, configuration,
and mappings should be enough for this investigation; it does not call for a
new universal schema.

## First bounded prototype

One reusable construction method should feed both current human and
anthropomorphic contexts. It should produce a simplified whole body with
readable major masses and connected limbs. Head, hands, and feet may be
simplified, but their treatment should be stated clearly. For each context,
compare a baseline with a small predefined set of structural width, limb-length,
and soft-tissue-fullness changes. Apply the same method without
profile-specific surface repairs. Declared morphology parameters and reusable
anatomy-specific modules may differ between the contexts; sharing a method
does not require making their anatomy identical.

Structural changes should move joints and attachments and update the surface
coherently; fullness changes should preserve structural anchors. Check the
actual joint and region mapping, plus restrained combined hip and shoulder
poses. Inspect intermediate structural output separately from the final skin.
Show the setup process and an automatic rerun from a pinned recipe. A person
should not need to edit each body or invoke an LLM to reproduce it; AI use in
design and development is allowed. State the supported range, and reject
unsupported variation explicitly instead of reporting silent success. Record
the changes, effort, and tool versions needed to understand the result; no new
evidence platform is proposed.

Compare against the existing baseline with matched framing and scale in neutral
front, side, rear, and three-quarter views, at rest and in restrained poses.
Assess silhouette, anatomy boundaries, joints, deformation, and shading or
topology artifacts. Use a small, identified set of visual references to make
the target concrete. Judge the form without lighting or material camouflage.
Because the representation changes, earlier visual feedback is a reference,
not inherited acceptance. Record whole-character appraisal and repeatability,
usable rig, weights, and region outputs, and, if appropriate, one thin
feasibility export to neutral conventional assets with a sidecar. Do not select
a game engine or build a full export subsystem in this prototype. Select a
small prototype scope and timebox before execution; do not let it become an
open-ended single-region correction loop.

## Decision criteria and alternatives

The direction gains support if it produces a materially better integrated body
at sustainable effort, demonstrates causal dependencies and repeatable
variants, survives the selected pose checks, and leaves a plausible portable
export boundary. Improvement over the rough baseline must also show a credible
route to polished anatomy and deformation; the critique should flag any
representation limit that would make that destination implausible. The first
prototype need not achieve finished cinematic quality. A good render alone is
insufficient, as are passing numbers without a convincing body. A hybrid result may retain useful current source and
selected modules and replace only surface portions for which evidence supports
replacement. Historical evidence remains available. If only per-body edits
work, poses break, provenance or region mappings disappear, or variants are
unreliable, revise or reject the direction rather than polish the demo
indefinitely.

Procedural Blender construction is the recommended first test. An AI-authored
template is an optional alternative only if it materially improves the result.
Using a handcrafted base mesh would revisit the proposed native-generation
rule in the [vision](../product/vision-and-scope.md); it requires Ben's explicit
disposition and the relevant canonical changes. An external mesh must be
identified as an authored input, not described as native generation. Detailed
downstream simulation and the fidelity split between higher-quality offline
output and live runtime remain deferred. This proposal does not claim that
muscle, physics, or animation is nearly solved. It selects no extra library,
engine, or plugin. Model choice remains provisional and should reflect the
task; neither Astra nor Sol 6.1 nor an assumed Blender benchmark is evidence
of performance.

## Questions for critique

- Can skeleton and tissue coupling reach the intended quality, and is the
  proposed ownership boundary clear and small enough to implement?
- Do the two contexts, variation set, and pose checks provide enough evidence
  to judge the direction?
- What portability, setup, licensing, backend-dependence, and compile-cost
  trade-offs would Blender introduce, and are they acceptable?
- Does the no-handcrafted-base-mesh-first rule help the end goal, or should it
  change?

The current workstreams for CI and decoder integration and PR #128 / upper work
remain preserved; this proposal authorizes no sequencing change or resumption.
It does not create a decision record. If the direction is later considered for
adoption, first map affected product, specification, and architecture owners.
The native-without-a-handcrafted-base-mesh-first rule remains in the proposed
product material, and external-mesh mapping remains deferred under CK-PROD-041.
A procedural Blender backend may fit those directions, but production
adoption, portability, and any dependency lock-in require the relevant decision
process and Ben's approval. See the [execution model](../architecture/execution-model.md#creature-compilation)
and [decision-record process](../decisions/README.md).

Recommended adversarial level: **Double** — anatomical and generative quality
feasibility; integration, scope, and tooling trade-offs.

## Review record

At Ben's explicit request, two fresh independent GPT-6.1 Sol reviewers at
`high` assessed Revision 1 at commit
`650ad756360a03a489edcb426cbeae723680e86d` on 2026-10-02:
[anatomical and generative feasibility](blender-construction-direction-review-01.md)
and [integration, scope, and tooling](blender-construction-direction-review-02.md).
Both recommend **Accept-for-trial**, subject to their scoped trial-design and
adoption findings. Neither executed Blender or verified model capabilities.
This records completed critique, not Ben's acceptance or authorization to run
the prototype. The reviewed proposal remains Revision 1; the Main Worker
remains paused.

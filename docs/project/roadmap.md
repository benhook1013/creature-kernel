# Outcome roadmap

Status: Provisional planning baseline

This roadmap defines outcomes rather than dates. Movement between stages depends
on evidence and accepted decisions.

These are proposed long-term outcomes, not the current execution plan. Current
experimental work is described in the [Blender construction direction](../research/blender-construction-direction.md)
and the [Active runway](status.md#active-runway); the runway's pause governs
whether any work proceeds. The roadmap outcomes below remain unchanged.

## Stage 0: Govern the unknowns

Exit outcomes:

- Canonical documentation authority has a Proposed lightweight process and
  remains pending Ben's disposition.
- Consequential decisions have a lightweight decision record and one-pass
  adversarial review when the trigger applies.
- Open research questions and experiments have stable identifiers.
- Documentation and decision-record structure remain operational under the
  provisional trial; consolidated validation reports their current state.

## Stage 1: Prove semantic body generation

Exit outcomes:

- A minimal body document and resolved body graph exist.
- One bounded creature morphology family is defined.
- Several substantially different bodies generate without a handcrafted base mesh.
- Semantic part identity and local fields survive surface generation.
- Every declared valid fixed fixture passes every mandatory Stage 1 structural
  check and the recorded subjective visual floor. Failed or inconclusive valid
  fixtures keep the gate open and remain evidence; invalid fixtures fail
  expected diagnostics and are not counted as valid pass fixtures.
- Source-linked semantic joint frames and semantic region intent/lineage are
  mandatory Stage 1 embodiment outputs. A usable bone hierarchy, bind
  weights/skinning, analytic collision proxies, and actual contact artifacts
  are deferred; Stage 1 does not claim animation, contact, deformation, or
  real-time performance.
- Before EXP-0001 execution or evidence, stable fixture IDs, concrete source
  inputs, discriminating parameters, seed/configuration, and provenance are
  frozen. Hypothesis selection may precede this freeze.
- Builds are reproducible through a headless command.

Before Stage 2 begins, the Stage 1 result must also pass an explicit
pre-Stage-2 gate:

- human visual acceptance at the named checkpoint;
- a coherent, watertight surface;
- preserved semantic regions and ownership;
- repeatable output across the declared profiles without profile patches.

The representative bend/binding check is deferred to an early Stage 2
continuation gate after a provisional rig and weights exercise. The formal
five-branch comparison remains parked and is not activated by this gate.

## Inactive conditional direction: Stage 2, Stage 3, and Stage 4

The following roadmap outcomes are inactive for the current runway. They may be
considered only after Ben appraises the named human checkpoint, explicitly
authorizes the checkpoint/PR merge, and a newly recorded active runway names
the next work. The checkpoint presentation and technical evidence do not
authorize this direction on their own.

### Stage 2: Prove embodiment

Exit outcomes:

- After the pre-Stage-2 gate and an early Stage 2 continuation gate pass,
  generated rig, weights, collision proxies, and one meaningful shared pose or
  control scenario are developed and pass reference checks together.
- Multiple generated bodies share that meaningful animation or control
  scenario.
- Stage 2 uses Stage 1 semantic frames and region intent; it does not yet claim
  actual contact behaviour, deformation quality, or runtime performance.
- Structured diagnostics identify known geometry and rigging failures.

Early Stage 2 continuation gate: after a provisional rig and weights exercise,
one representative bend/binding scenario must have adequate topology and
correspondence stability. Correctives may be evaluated as a candidate
technical approach, but they are not a mandatory product contract.

Non-gating compatibility guardrail: Stage 2 embodiment choices must not make
animation clips the exclusive pose source or foreclose later external pose or
target inputs. No external-tracking, headset, OpenXR, device, or first-person
implementation is required by this stage.

### Stage 3: Prove bounded real-time interaction

Exit outcomes:

- After accepted Readiness 3, the repository-evolution host-adapter trigger has
  fired through its accepted adapter DR, and DR-0013 T4 has a retained-human
  disposition, a production or provisional host adapter may be developed
  alongside the bounded semantic contact and deformation slice and load the
  runtime avatar package. Disposable experiment-host evidence may precede
  these prerequisites, but it is not the adapter.
- Two generated characters establish semantic contact.
- Local deformation and physical response run within a declared hardware budget.
- Quality tiers and at least one fallback path are demonstrated.
- The claim is limited to the declared scenario, hardware evidence, and
  fallback; it does not imply an unbounded runtime budget or a permanent engine
  selection. Semantic contact, deformation, and budget evidence are developed
  together with the provisional adapter rather than treated as earlier-stage
  claims.

### Stage 4: Prove extensibility

Candidate outcomes:

- A second morphology module or substantial structural variation.
- A first external-mesh conformance path.
- More advanced regional deformation.
- Versioned package compatibility and migration.

## Provisional longer-horizon capability envelope

Stage 3 already owns bounded inter-body contact, local deformation, and quality
tiers. Beyond that baseline, this provisional capability envelope—not a
detailed implementation queue—may include:

- Compliant boundary regions and internal contact paths.
- Through-thickness coupling so internal contact can produce controlled
  external regional displacement.
- Optional bounded regional shape adaptation, while structural body-plan
  changes remain build/recompile-time changes.

Activate and rebaseline one evidence-bearing checkpoint at a time. Intermediate
evidence may reorder, split, combine, or retire later outcomes. This envelope
selects no muscles, anatomy, topology, SDF/PBD/FEM, solver, engine, schema,
hardware target, or exact ordering.

## Retained bounded morphology knowledge and pilot dossiers

Fine-grained optional morphology modules may fit inside functional assemblies:
for example, pelvis-trunk may expose a tail-root while tail is its own optional
segmented module. Parts are structural identity; Regions, Fields, and
Capabilities may overlap rather than requiring one file per visible body
region. When fine-grained authoring is activated, module dossiers may record
source-backed 3D shape, behaviour, control, and appearance knowledge, with only
a very small number of discrete alternatives where sliders cannot express a
real structural difference.

The bounded morphology knowledge lane is closed as a current-runway activity.
Its bounded inventory plus exactly two pilot dossiers were completed and
retained as research context under the already recorded research procedure.
They did not activate a general dossier framework, schema, executable anatomy
library, or supported morphology promise. Any additional dossier or
implementation use requires a later newly authorized runway.

The inventory and pilot dossiers remain research and planning artifacts, not
executable truth or an accepted contract. Generic reusable concepts stay in the
public core; downstream-specific private material stays downstream. This is not
a current schema, file layout, implementation queue, anatomy library, fidelity
promise, or commitment to supported new morphology; intermediate evidence may
reshape it.

## Later productization

Potential outcomes, not commitments:

- Creator-facing GUI.
- Published SDK and engine adapters.
- User and technical-artist workflows.
- Release, security, and artifact-distribution processes.
- Optional cinematic-quality pipeline.

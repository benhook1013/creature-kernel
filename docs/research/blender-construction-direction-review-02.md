# Blender construction direction: independent review 02

Date: 2026-10-02
Reviewer: GPT-6.1 Sol / high
Target: [Blender construction direction](blender-construction-direction.md), Revision 1, exact commit `650ad756360a03a489edcb426cbeae723680e86d`
Lens: Integration, scope, and tooling trade-offs
Independence: I did not author the proposal and did not read the other review.
Recommendation: **Accept-for-trial**
Confidence: Medium; document assessment, without implementation or tool-capability verification.

This recommendation supports considering a bounded feasibility trial, not human
acceptance, production adoption, or permission to execute. Main remains paused.
There is no identified technical blocker to running a disposable trial once Ben
authorizes it and its scope/timebox are fixed. The strongest issues concern what
that trial could establish and what a later adoption decision would require.

## Findings

### 1. Measure the work displaced, including new integration work

**Trial-plan correction.** “Materially better integrated body at sustainable
effort” lacks a comparison that can distinguish reduced development burden from
moving that burden into custom Blender procedures. Blender would not remove
the need to encode anatomy, parameter coupling, bindings, attribution, and
diagnostics. A better-looking baseline comparison establishes visual improvement;
it cannot establish cheaper development. Setup, failed approaches, mapping
repairs, and backend-specific debugging can dominate the result.

Counterargument: exact comparative productivity cannot be established by one
prototype, and the proposal already requests effort records. That is sufficient
reason to keep the accounting small, not to infer savings.

Smallest correction: before execution, name the custom responsibilities being
replaced and record setup/development effort, manual interventions, automatic
rerun time, and variant/export effort separately. Record the environment and
tool versions; mark historical baseline effort unknown where it is unknown.
Include setup availability and license/dependency assumptions without inventing
cost or portability claims. Unresolved production distribution obligations belong
before adoption. A successful visual trial may still leave cost inconclusive.

### 2. Optional export cannot establish the proposed portable boundary

**Condition for a positive runtime-feasibility result, not a gate to starting.**
“If appropriate, one thin feasibility export” allows a successful result whose
rig, corrective behaviour, or geometry evaluation works only inside Blender.
Rest-pose meshes and poses captured there would not distinguish exportable
prepared assets from backend-dependent evaluation. This matters to
[CK-PROD-013/020/024](../product/requirements.md), whose runtime ambitions exceed
an offline preview.

Counterargument: selecting a runtime engine or implementing regional simulation
would overwhelm the feasibility question. Neither is needed now.

Smallest correction: require one representative thin export before claiming
portable feasibility: mesh, joint transforms, weights, region/source mapping,
and any pose-dependent operation needed by the demonstrated pose. Check that
those exported inputs explain that pose without live Blender evaluation. If this
does not fit the timebox, report construction evidence with portability
inconclusive. Selective contact deformation remains unproven; ordinary skinning
must not stand in for it.

### 3. Separate the disposable backend trial from production ownership

**Pre-execution clarification; production adoption condition.** The
[execution model](../architecture/execution-model.md#decision-direction) records
an accepted stable Rust semantic/compiler boundary, a backend-neutral seam,
and a particular initial geometry/backend evaluation order. Its platform flow
also reserves Python for disposable experiments and workbench tooling.
“Offline geometry, binding, and preview backend” is therefore too broad to
interpret as an already authorized production substitution.

Counterargument: the proposal explicitly disclaims adoption and allows temporary
records; this is not a present competing implementation contract.

Smallest correction: label the trial a disposable construction experiment and
identify the minimal handoff: CK-derived dimensions/frames and source identifiers
in; generated geometry/bindings and explicit attribution out. Keep semantic
frame resolution and numeric claims outside Blender's construction authority.
Do not build a universal schema or production worker protocol. Before adoption,
explicitly reconcile the accepted core/backend direction and the affected
canonical owners rather than treating successful experiment output as authority.

### 4. Preserve an authored-template alternative without disguising its status

**Retained-human adoption choice; not a prerequisite for this trial.** The
optional “AI-authored template” is ambiguous between generated construction
procedures and reusable baked mesh geometry. AI authorship alone does not
establish native generation. A template could offer useful fixed topology,
binding reuse, or reduced construction effort, but these benefits remain
hypotheses and its provenance must remain explicit under
[CK-PROD-010/041](../product/requirements.md).

Smallest correction: distinguish procedural recipes from authored mesh inputs.
If native construction misses the agreed quality/effort target, retain a
parameterized authored-template comparison as a possible next option for Ben's
disposition. Do not require that second implementation now or silently relax
the proposed native-first product boundary.

## Scope and validation

Reviewed the pinned proposal, contributor and delegation instructions, documentation
authority, Active runway, immediate pause pointer, relevant product requirements,
and compile/runtime responsibility boundaries. No Blender execution, experiments,
builds, tests, external review, or capability verification occurred. Documentation
and whitespace validation are **deferred** to the parent thread's consolidated
checks. This review changes only this file and settles no product or architecture
direction.

# Experiments

Status: Active workflow; EXP-0002 remains planned with open evidence closure
and technology outcome `none`; its phase-one attempt-001 evidence is complete
and passed, while broader experiment obligations remain open. The owned-root
assembly successor is closed historical evidence. The current continuation is
defined by the authoritative [Active runway](../docs/project/status.md#active-runway).

Experiments provide reproducible evidence for research questions and decisions.
They do not become product or architecture contracts automatically. Research
question lifecycle is separate: a question may be `Open`, `Experiment
planned`, `Partially answered`, `Answered for current scope`, `Deferred`, or
`Invalidated`; those labels do not replace experiment fields below.

## Canonical experiment fields

Every experiment records three independent fields:

- **Experiment lifecycle:** `planned | running | finished | abandoned`.
- **Evidence closure:** `open | complete | incomplete`.
- **Technology outcome:** `none | support | reject | inconclusive`.

Use these constraints:

- `planned` and `running` require `open` evidence closure and `none`
  technology outcome.
- `finished` with `complete` evidence closure may record `support`, `reject`,
  or `inconclusive` and may carry a feasibility annotation.
- An experiment that ends without closure is `finished` or `abandoned` with
  `incomplete` evidence closure and `none` technology outcome.
- `abandoned` always has `incomplete` evidence closure and `none` technology
  outcome.
- Only `complete` evidence closure permits a technology outcome or feasibility
  annotation.

`none` means that no technology outcome is calculated. Specific activated
protocols may define additional outcome or attribution states, but the generic
workflow does not prescribe comparative ledgers or adjudication machinery.
Link the activated protocol from the experiment record when those rules are
needed.

## Registration

Use a stable directory name:

```text
experiments/EXP-NNNN-short-title/
├── README.md
├── inputs/              # small committed inputs when appropriate
├── scripts/             # reproduction and analysis
└── results/             # small textual summaries; large artifacts external
```

Copy [the experiment template](experiment-template.md). Keep the registry
below current as experiments are created.

## Registered experiments

- [EXP-0002 numeric/frame profile](EXP-0002-numeric-frame-profile/README.md) —
  registered four-operation phase-one exact-artifact persistent-conformance
  package; one persistent candidate is specified to receive the frozen
  development, held-out, and adversarial roles in order. Its 49 exact frozen
  case adjudications and runner classifications for 26 registered named case
  groups, manifest identities, bounded runner, synthetic checks, and one-shot
  receipt wrapper are implemented and frozen. Attempt-001 passed all 49 cases
  and 26 registered relations at source commit
  `d88f5eca3ad3c0c0cb00dcf7dd012471be979305`; see the package's
  [human-readable results summary](EXP-0002-numeric-frame-profile/RESULTS.md).
  Overall experiment remains planned, evidence closure open, and technology
  outcome `none` because broader obligations remain.
  The [authored-conflict successor preregistration](EXP-0002-numeric-frame-profile/phase2-authored-conflict/README.md)
  is a separate draft-only, non-executing preflight package.

The phase-one claim is limited to 49 exact frozen case adjudications plus
runner classifications for 26 registered named case groups, including
represented boundary/resource/error/environment observations. Only
`lexical-equivalence`, `signed-zero-canonicalization`, and `environment-repeat`
have explicit cross-case checks; the other groupings organize member-case
outcomes. Held-out is non-tuning, not blind or process-isolated. This package
cannot establish role isolation, fresh-process behavior, order independence,
repeatability, broad generalization, profile selection, a production-domain
claim, or a technology outcome. See the
[package README](EXP-0002-numeric-frame-profile/README.md) for the
preregistered identity, resource budgets, and classification rules.

## Required properties

- Target research question IDs.
- A falsifiable or decision-relevant hypothesis.
- Explicit inputs, versions, configuration, and random seeds.
- Hardware and software environment when performance is involved.
- Metrics and thresholds selected before results where practical.
- Reproduction commands.
- Raw result location and retention policy.
- Limitations, failed runs, and negative evidence.
- Decision impact stated as a recommendation, not an automatic contract change.

Exploratory prototypes may use this workflow without registering a confirmatory
experiment. They should label observations and limitations clearly and must not
claim formal comparative support or reject under the parked surface protocol.

The disposable exploratory current-form surface preview, when present at
`experiments/current-form-surface-preview/`, is an unregistered current-source
bridge for a human visual appraisal. It is not `EXP-0001`, does not register an
experiment, and cannot activate Readiness 3/4, Stage 1, DR-0009/0010, a
production geometry backend or seam, or any rigging, animation, collision,
deformation, or runtime claim.

The [programmatic root-complex surface trial](programmatic-root-complex-surface/README.md)
is an unregistered exploratory pre-Readiness-4 trial from the Active runway.
It is not `EXP-0001` and does not calculate formal support or reject. Its
candidate-local frozen contract, neutral-first visual checkpoint, and
experiment-local launcher are not product, Stage 1, production, or formal
surface-comparison authority.

The [owned root assembly successor](owned-root-assembly-successor/README.md)
is a finished, stopped, and superseded historical experiment targeting open
`RQ-002`, `RQ-012`, `RQ-020`, and `RQ-021`. It is not `EXP-0001`; its
candidate-local design contract is frozen and SHA-256-bound, and its shared
correction budget is closed unused. Its neutral evidence and fail-closed
exact-five attempt remain historical; they cannot establish a formal technology
outcome, production surface contract, or Stage 1 result, and they do not
reactivate the experiment.

The [bounded Blender construction trial](blender-construction-trial/README.md)
is the original, stopped disposable exploratory run; its paired whole-body
checkpoint remains historical and it adopts no production direction. Ben
separately authorized the now-stopped [Blender quality-ceiling trial](blender-quality-ceiling-trial/README.md)
to test attachment-driven movement within a bounded experiment; this does not
reopen contour polishing or adopt a production direction. Legacy lanes remain
paused.

The [Blender source-binding trial](blender-source-binding-trial/README.md) is
running/open with technology outcome `none`. Its four initial jobs are complete
and the first candidate was rejected for retention after joint pinches and
increased sampled hip-region crossings; no further run is scheduled. See the
[initial candidate record](blender-source-binding-trial/results/initial-candidate.md).

Ben authorized the bounded [Blender authored-body comparison](blender-authored-body-trial/README.md)
on 2026-10-05. It remains running/open/none: the rest-form and causal-generation
batches are complete, with a limited frame-attached envelope result retained;
broader quality and representation questions remain open. Root selected a
bounded anatomical-mass study within the existing runway. That study is
finished/complete/reject: the full six-case matrix ran in both contexts, but
sampled mass-surface points escaped the evaluated skin in all 12 cases, and
root and reviewers rejected the candidate's form. See its
[study record](blender-anatomical-mass-trial/README.md) and
[initial-002 result](blender-anatomical-mass-trial/results/initial-002.md).
The rejected-candidate comparison is published at
http://localhost:8765/review/anatomical-mass-initial-002; it is scoped to the
captured views and is not a full browser UI appraisal. This is experimental
evidence only, not product or production adoption. See also the [corrected authored-envelope result](blender-authored-body-trial/results/integration-corrected.md)
and current [Active runway](../docs/project/status.md#active-runway).

Root selected a separate bounded [coupled-cover study](blender-coupled-cover-trial/README.md)
within the existing runway. Two reviewed candidates have failed the paired
rest-form gate. Candidate-001 had all 192 diagnostic samples inside skin in
both contexts but was rejected for appearance; its checker had 2 replay
failures at the original tolerance. Candidate-002 was also rejected for
appearance and had 2 of 192 samples outside skin in each context; its checker
passed 72 and failed those 2 parity checks, while same-binding replay passed
the preregistered comparison. Candidate-003 passed all 74 mechanical checks,
with 192/192 sampled points inside skin in both contexts, but Root rejected it
because clear overall form gain was not demonstrated. The bounded results do
not establish complete containment or form improvement. This authored
construction study is finished and rejected; no forward cases ran and no
general impossibility claim is made. See the [candidate-001 receipt](blender-coupled-cover-trial/results/rest-gate-initial-001.md)
and [candidate-002 receipt](blender-coupled-cover-trial/results/rest-gate-candidate-002.md)
and [candidate-003 receipt](blender-coupled-cover-trial/results/rest-gate-candidate-003.md).

Root selected the separate bounded [direct-surface reference study](blender-direct-surface-trial/README.md)
for a static authored-human comparison against the retained frame reference.
Candidate 001 was rendered and passed 11 mechanical checks; Root, Sol and Astra
found no clear overall form gain and did not retain it as the reference. The
authorized core-only revision, candidate 002, was also rendered and passed 11
mechanical checks, but Root, Sol and Astra found no clear overall form gain and
did not retain it. Candidate 003, the final coordinate-only revision, also
passed 11 mechanical checks and repaired local hip/glute features, but was
judged mannequin-like with no clear overall form gain. The study is
finished/complete/reject for this authored cage and two-revision process only;
no forward or linkage tests ran, and no general impossibility claim is made.
This does not alter the Active runway or Ben's checkpoint. See the
[candidate-003 receipt](blender-direct-surface-trial/results/candidate-003.md)
for the rejected authored cage evidence.
The 20-image native comparison is published at
http://localhost:8765/review/direct-surface-final-static-comparison; page/API
and image requests returned HTTP 200, without a browser UI coverage test.

The [Blender reference-form inspection](blender-reference-form-inspection/README.md)
is finished/complete/support for the usefulness of this exact external body as
a coarse form reference under the captured views. It supports no generator,
tissue, movement, or native path. The inspection adopts no template, native
rule, production asset, or runtime path.

The bounded [Blender reference-driver control](blender-reference-driver-control/README.md)
is finished/complete/reject for integrated layer compatibility, while retaining
qualified limited transport evidence. See its
[forward-004 receipt](blender-reference-driver-control/results/forward-004.md).
The read-only follow-up diagnostic is recorded in that receipt.

The [Blender Surface Deform comparator](blender-surface-deform-control/README.md)
is finished/complete/reject for integrated adequacy: 12 of 80 saved glute-boundary
samples remained outside in all five cases, and Root, Sol, and Astra rejected
the lower-leg/ankle and rear-foot form. The modest human movement probes remain
useful qualified transport evidence. A render-only smooth-shading replay
preserved saved coordinates and topology. See the [final evidence receipt](blender-surface-deform-control/results/run-002-presentation-001.md);
the outcome is scoped to this comparator and makes no general Blender or
Surface Deform impossibility claim.

The separate [semantic-rest diagnostic](blender-semantic-rest-trial/README.md)
is finished/complete/reject for integrated adequacy. Its frozen continuous
landmark mapping retains a visible held-out lower-leg transport improvement,
but relative rest reconciliation worsens sampled glute compatibility and the
distal foot remains schematic. See the [run-002 receipt](blender-semantic-rest-trial/results/run-002.md).
This external lower-body control establishes no tissue-to-skin causality,
verified anatomy, complete anthro generation or native construction.

The separate [reference-derived structural body-envelope trial](blender-reference-envelope-trial/README.md)
is finished/complete/reject for its declared integrated-adequacy gates. The
2,012-vertex cage carries bulk and passes fixed-anchor causal depth response;
ten cases completed with two frozen calf world-normal flags. See the
[run-001 receipt](blender-reference-envelope-trial/results/run-001.md). Retain
qualified construction evidence, not muscle anatomy, native or template adoption.

The separate [whole-body envelope trial](blender-whole-body-envelope-trial/README.md)
is running/open/none, operationally paused at Ben's request after its initial
matrix completed. Ten cases produced 48 PNGs; posed neck-skin isolation and all
five anthropomorphic local calf-orientation checks fail. Root retains promising
scoped envelope evidence but accepts no candidate. Final independent image
appraisal and any correction remain unrun. See the
[paused run receipt](blender-whole-body-envelope-trial/results/run-001.md).
No product or architecture is adopted.

## Artifact policy

Large meshes, caches, videos, captures, and datasets must not be committed until
an artifact-storage DR is accepted. Store small text, scripts, fixtures, hashes,
and manifests in Git so external artifacts remain attributable.

# Paired whole-body checkpoint — 2026-10-04

Status: Experimental candidate awaiting Ben's visual appraisal.
This is a partial evidence checkpoint, not production adoption, formal EXP-0001
comparison, accepted anatomy, runtime behaviour or a supported morphology promise.

## Candidate and visible observations

One procedural recipe constructs ordinary-human and upright-anthropomorphic
contexts. The shared torso, shoulder and hip tissue rules feed Blender lofts,
voxel union, bounded smoothing and an explicit source-derived armature. Anthro
adds declared muzzle/ear/tail and digitigrade paw modules; no fixture identity
branch or per-body repair was used. Main directly inspected initial and corrected
native front/side/three-quarter images, structural overlays and the historical
failed baseline. Sol 6.1 independently inspected selected native images and
identified the shoulder lobes and interacting-variant hip flange.

Two shared correction passes were used. Pass 1 added a clavicle connector,
reduced deltoid/gluteal roundness, improved neutral lighting contrast, and used
continuous normalized source-region weight fields plus topology smoothing.
The combined narrow/long/full variant then revealed arm-weight leakage into the
hip. Pass 2 made medial arm support follow the actual derived arm route and
fullness rather than a fixed X cutoff. This removed the prominent pointed hip
flange in Main's inspected combined-human pose. Initial/correction1 images and
correction1 source snapshot remain available; initial source was not separately
frozen, so initial observations have limited exact regeneration provenance.

A final independent Sol 6.1 check found the pointed flange absent in both
combined poses and recommended presentation, while retaining hand, stylized
proportion and tail limits. Main's scoped judgment: suitable to present for coarse whole-body appraisal;
recognizable complete bodies and readable neck/waist/shoulder/hip masses are
visible. Ben decides whether they clear his intended whole-character floor.
This is an authored coarse mannequin anatomy recipe, not a muscle simulation.
Silhouette and quality observations remain subjective.

## Measured checks

[The small checkpoint receipt](checkpoint.json) records final source and artifact
hashes. Raw evidence, native rest/pose front/side/rear/three-quarter views,
structural overlays, tissue-layer images, failed receipts and source snapshots
remain at `/home/ben/.cache/creature-kernel/blender-trial-20261004/` outside Git.
Final candidate is its `final/` directory. Cache retention is local and indefinite
until Ben chooses cleanup; no remote artifact storage was created.

- **Passed:** all 16 serial final jobs exited zero (10 morphology fixtures,
  two baseline repeats and four unposed dependency probes). Every rest mesh has
  one connected component and zero edges with nonmanifold incidence; rest and
  evaluated pose coordinates are finite. This is not a posed geometry-quality gate.
- Human baseline: 10,852 vertices / 10,850 faces / 18 bones. Anthro baseline:
  11,642 vertices / 11,640 faces / 20 bones. Across normal fixtures, 10,852–13,426
  vertices. Maximum reported normalized weight error is at floating-point roundoff.
- **Passed:** fresh-process baseline mesh-coordinate/topology hashes match for
  both contexts. Width, length, fullness and interacting variant skin hashes
  differ from their baseline. This establishes change, not anatomical correctness.
- **Passed:** actual tissue placements and all landmarks remain fixed under
  fullness-only variation while tissue radii change; named deltoid/gluteal/thigh
  placements follow structural width and length. Direct +0.02 m shoulder/rim
  perturbations at unchanged controls move nominated tissue, preserve opposite-side
  primitive placements, and change the final skin mesh in both contexts.
  Out-of-range controls and unsupported context are rejected.
- **Passed:** baseline thin exported LBS replays outside Blender: maximum
  positional error 0.333 micrometres human and 0.358 micrometres anthro, below
  the predeclared 2 micrometre threshold. Finite normalized weights, complete
  bone source IDs and per-vertex region labels are checked. These are neutral
  experimental arrays, not a conventional production asset export.
- **Passed:** labeled paired, overlay and variant sheets were composed with
  unchanged native pixels. First collection **failed** only because default
  Python lacked Pillow; its receipt is retained as `final/evidence-no-pillow.json`.
  Reusing the existing surface-preview interpreter/Pillow 11.1.0 succeeded,
  without installation, geometry rerun or reactivation of a legacy lane.

Final repository checks: **passed** `python3 dev-tools/validation/validate_docs.py`
and **passed** `dev-tools/validation/check_worktree_whitespace.sh`. Initial
validation found five cache-image links escaping the repository and one EOF blank
line; replacing durable links with literal cache paths and trimming the blank
line fixed both. Final collector source hashes were refreshed afterward; no
geometry or binding code changed.

Final suite total observed process wall time: 153.88 seconds; baseline build +
all views/layers/export took 26.92 seconds human and 28.93 seconds anthro;
build-only repeated baselines took 1.82 and 1.92 seconds respectively. These are
shared-hardware diagnostics with the pinned preview settings, not comparative
speed or labour savings. Trial reached this checkpoint well within
the two-hour maximum; both shared correction passes were consumed.

Paired rest/pose sheet at `/home/ben/.cache/creature-kernel/blender-trial-20261004/final/paired.png`,
structural overlays at `/home/ben/.cache/creature-kernel/blender-trial-20261004/final/overlays.png`,
variation sheet at `/home/ben/.cache/creature-kernel/blender-trial-20261004/final/variations.png`,
human tissue layer at `/home/ben/.cache/creature-kernel/blender-trial-20261004/final/baseline-human/tissue-layer.png`,
and anthro tissue layer at `/home/ben/.cache/creature-kernel/blender-trial-20261004/final/baseline-anthro/tissue-layer.png`
present the exact candidate. Orange overlay rods are actual source-derived bone
segments; green markers are shoulder/hip attachment landmarks. Separate tissue
images show actual pre-union envelopes (green shoulder, blue hip/thigh).


## Limits and interpretation

- Heads/faces are very simplified; hands/fingers merge into mitt-like forms at
  0.016 m voxel resolution. Raised hands and the tail tip retain rough edges.
- Waist/thorax/pelvis proportions are authored stylized assumptions, not
  calibrated ordinary-person anatomy or a reference-fitted anatomy system.
  Shoulder and hip surface contours remain broad smooth envelopes; their
  quality ceiling under refinement is not demonstrated.
- The pose is a source-driven restrained display pose with linear blend
  skinning, not grounded locomotion, joint limits, contact or selective tissue
  deformation. Posed self-intersection, triangle collapse and volume retention
  are unmeasured; finite coordinates alone do not establish deformation quality.
  Full human variants can slightly cross the floor datum in rest.
- Landmark and primitive inputs are experiment-local. They are not a resolved
  canonical CK graph, CK numeric conformance proof or a production Rust/backend
  handoff. Region assignment is a heuristic strongest-weight projection.
- Identical-control shoulder/hip probes deliberately perturb a tissue landmark
  without updating bones. They test causal skin construction, not a valid rigged
  morphology. Moderate control intervals are admitted, but only the pinned
  samples are exercised; the continuous interval is not exhaustively validated.
- Thin mesh/joint/weight/region arrays and skinning transforms can be replayed
  without Blender for one captured pose per baseline. Conventional export,
  engine integration, dynamic poses, collisions and production portability are
  unverified. No live corrective is required by this demonstrated LBS pose.
- The retained historical failed baseline was inspected as a visual reference.
  It uses different proportions, rest stance, capture and source inputs; no
  matched historical human or posed mesh was consumed. New paired views are
  matched to each other; comparative improvement and productivity savings remain
  inconclusive. Results support investigating this particular authored recipe
  and backend combination, not replacing custom geometry in general.

## Effort and tools

Setup: reuse of Ben's verified installation; no installation, GUI launch,
engine selection or global WSL changes. Authoring, tooling, integration and
backend debugging overlapped across Main and three disjoint workers and were
not independently timed. Record automatic build/render durations from the suite
receipt rather than inventing additive labour accounting. Two systemic
correction passes; zero manual per-character edits. Historical baseline effort
unknown. Sol 6.1 handled the limb module and bounded native-image critique;
Luna handled tooling and evidence checks. No Astra escalation was used.

Direct Overseer coordination tools were unavailable in the session. No update
was delivered to that chat; the current handover records a concise continuation
pointer and this evidence limitation. Legacy PR #128 / upper and CI/decoder
workstreams remain paused. No commit, push, PR, merge or auto-merge was performed.

## Human disposition and next trigger

Execution stops at the paired whole-body checkpoint. Ben is asked to appraise
overall coarse form, proportions, shoulder/hip continuity and restrained pose
quality for these exact pinned artifacts. No further automatic construction,
quality-ceiling refinement, extension or adoption follows from passing numeric
checks. If Ben authorizes continuation, a bounded shoulder/hip contour-refinement
and more meaningful deformation probe would address the current quality ceiling
before any production-direction decision. No template or authored-mesh lane
was activated.

Recommended adversarial level: **Single** — independent examination of the
checkpoint's evidence interpretation would be useful before broader claims;
production-direction adoption remains a separate retained-human decision.

# Pelvic anatomical mass and skin study

Experiment lifecycle: finished

Evidence closure: complete

Technology outcome: reject

Study type: exploratory, unregistered; not a confirmatory surface comparison

Owner: root selects scope and judges decisive evidence; Astra owns anatomical
design; Luna owns frozen capture, serial execution and mechanical checks; Sol
provides bounded independent critique.

Date selected: 2026-10-05

Execution started: 2026-10-05 03:28:19 NZDT after the complete source-003
freeze at 03:28:10 NZDT. The initial-001 attempt failed before Blender import
or geometry execution; source-003 is the executed candidate.

Research question: can independently authored pelvic support and attached soft
masses improve the treated region's form and movement through causal skin
generation, without per-case repairs?

## Hypothesis and treatment

Independent pelvic support, four attached masses per side, and an explicit skin
allowance can materially improve pelvic and proximal-thigh
form and deformation over the retained geometric envelope. Both ordinary human
and upright-anthro contexts use one shared anatomical recipe.

The masses are a main maximus-like gluteal mass (`glute_main`), a smaller
medius-like upper/lateral mass, a proximal adductor mass and a proximal-hamstring
group. These are independently authored anatomical abstractions with stylized,
unmeasured dimensions. Human anatomical references inform them; this is not
validated wolf or other species anatomy.

The treatment is pelvic/proximal-thigh only. Untreated upper body and distal
limbs remain coarse contextual references; head, hand, foot, tail and species
detail are outside the treatment. A local improvement cannot
establish broad body quality or independent character-artist quality.

The [corrected authored-envelope result](../blender-authored-body-trial/results/integration-corrected.md)
is the frozen comparison context. Its revision-03 authored bodies, corrected
reference recipes, inputs and failures remain unchanged. Original source and
provenance are at
`/home/ben/.cache/creature-kernel/blender-authored-body-20261005/integration-corrected-source/`
and `integration-corrected-source-manifest.json` in the same cache root;
corrected outputs are under `integration-corrected/`.

Anatomical support and mass extents must be independently authored inputs with
observable intermediate surfaces. Their attachments and movement must affect
the generated mass surfaces; skin in the treatment region must genuinely derive
from those extents and the stated skin allowance. Interior objects added after
skin generation, output-fitted masses, and reference-skin morphs merely renamed
as muscle do not test this hypothesis. The mass model remains an anatomical
geometric abstraction; no biological or full-muscle simulation is implied.

The superficial skin allowance is 0.006 m at the source cage; subdivision does
not guarantee that final evaluated skin remains exactly that distance from a
mass. Persist source-node correspondence, mass sampling coordinates and
nonnegative normalized blend weights. For treatment weight `alpha = 1`, skin
must derive entirely from actual generated mass surfaces and the allowance,
with zero reference-point contribution. Fixed collars have `0 < alpha < 1`.
At `alpha = 0`, contextual skin must match the frozen frame backend under the
same inputs. Keep new mass-patch binding separate from that contextual frame
law, while using the same posed material points for visible masses and skin.

Freeze the alpha array and actual treatment region before the first results.
Do not shrink treatment or widen collars to conceal a failure. Inspect mass
surfaces and skin independently and report mass protruding through skin or skin
passing through masses. No automatic union, projection or output repair is
authorized. Any one allowed correction must address shared mass profiles,
attachments or correspondence and follow the observed evidence.

## Bounded evidence

The six diagnostic cases and source/API were reviewed before execution:

| Case | Inputs |
| --- | --- |
| Baseline | Default support, masses and frame inputs; rest pose |
| Support intervention | Bilateral iliac-site spread +0.012 m per side; structural joints held fixed |
| Mass intervention | `glute_main` fullness 1.12; support sites held fixed |
| Midpoint | Hip flexion 17.5 degrees, knee flexion 7.5 degrees |
| Pose | Hip flexion 35 degrees, knee flexion 15 degrees |
| Held-out combination | Same 35/15-degree pose, frame hip spread +0.008 m per side, limb-length scale 1.04, `glute_main` fullness 1.08 |

Both contexts receive the same six cases and shared control meanings. Values
are diagnostic inputs, not a supported morphology or motion promise. Freeze
the executable matrix and source before results; do not tune the held-out
combination separately.

Keep support-only and mass-only interventions distinct. A mass intervention must
preserve structural support anchors; a support intervention must propagate
through mass attachments into the final skin. Inspect mass and skin separately
in matched rest/pose views, including rear, side and three-quarter views of the
treated region. Numeric integrity, correspondence, repeatability and binding
checks do not replace direct form and movement inspection. Report failed and
inconclusive cases and any remaining crossings, pinches or anatomy limits.

## Source barrier, execution and budget

Before any module import, helper, geometry construction or render, root reviews
the complete source and signals source-ready. The complete capture and
per-file provenance are recorded with the result. Execution used reviewed
source-003. Source-002's first run failed in pure generation before Blender
launch because finite-difference tangents were scaled by the square of their
parameter interval; root approved a single shared derivative-scaling fix in
`_mass_sample`, captured as source-003. No anatomy profile, mass extent,
correspondence, treatment or collar was changed. Source-001 is an incomplete
capture that contains only a README: its capture setup omitted the scripts
directory, and it was never imported or executed. The checked-only source-004
snapshot records a mechanical mapping correction after the first checker
invocation raised `KeyError: 'human'`; its checker ran against the unchanged
initial-002 outputs.

Use the existing launcher
`experiments/blender-construction-trial/scripts/run_blender.sh`, with one
headless Blender process at a time and two CPU threads. Keep outputs under
`/home/ben/.cache/creature-kernel/blender-anatomical-mass-20261005/`.
No installation or new renderer is authorized. Record actual frozen reproduction
commands, inputs, versions, source/input hashes and artifact locations in the
result before claiming evidence closure; see [initial-002](results/initial-002.md)
for those details.

Root's 45-minute execution deadline was 04:09:13 NZDT, beginning at the
complete source-003 freeze (03:28:10 NZDT). The candidate run ended at
03:36:14 NZDT and the study closed after review, before the deadline; no anatomy
correction was made. Preserve all source snapshots,
failed attempts and outputs in the external cache. Keep large meshes, native
files, images and caches outside Git. The reproduction commands, hashes,
results, limitations and artifact paths are in the
[initial-002 result](results/initial-002.md).

The checker completed 620 mechanical checks: 608 passed and 12 failed. The
only failures were the prespecified three-ray mass-surface/evaluated-skin
parity diagnostic: every one of the 12 complete case/context samples had
14–26 sampled mass points classified outside the evaluated skin. All
ambiguous and bounded-out ray samples were zero. This is a bounded diagnostic,
not a full collision proof. Root rejected the method after direct review of
human baseline, hip-35 and held-out captures, including rear views, plus anthro
baseline and held-out rear views. Independent reviews also rejected the
candidate: an independent review covered human baseline, and the author reviewed
human pose. The critique was that fixed skin collars inadequately cover
independently moving masses. Scoping that appraisal to these captures does not
make a broad movement or quality claim. The study is closed with outcome
`reject`; this does not reject anatomical modeling generally or authorize a
replacement technology.

## Decision boundary

This is an internal experiment within the current experimental continuation,
not product, specification or architecture acceptance. It does not adopt a
production geometry or skinning backend, runtime integration, a canonical
compiler schema, physical muscle laws, collision/contact guarantees, or a new
supported morphology promise. Earlier closed trials and paused lanes remain
separate.

Previews and local evidence gates are internal and nonblocking. Ben's actual
checkpoint is the integrated body-form/movement appraisal or a retained-human
direction or material trade-off. Present that judgment when required; a local
mass result or infrastructure check cannot replace it. No production adoption,
push or merge is authorized. This README changes no canonical authority,
governing runway or product direction.

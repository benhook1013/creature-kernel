# Initial-002 result: rejected candidate

Experiment lifecycle: finished
Evidence closure: complete
Technology outcome: reject

## Execution and provenance

The reviewed source-003 snapshot was frozen at 2026-10-05 03:28:10 NZDT.
The 12 serial Blender jobs began at 03:28:35 and completed at 03:36:14.
All jobs exited successfully. The 45-minute internal execution deadline was
04:09:13. The study closed after review, before the deadline; no anatomy
correction was used.

The run used Blender 5.2.2 at
`/home/ben/.local/opt/blender-5.2.2-linux-x64/blender`, the existing
construction-trial CPU-two headless launcher, and the captured reference root.
The source-003 snapshot is
`/home/ben/.cache/creature-kernel/blender-anatomical-mass-20261005/anatomical-mass-source-003/`
with manifest SHA-256
`1126caac7312039501a8236bcd998719d9f6390d8ab46fd3eb36e4a17bc52ed0`.
Its complete file manifest and input provenance are retained there. The
initial-002 output is
`/home/ben/.cache/creature-kernel/blender-anatomical-mass-20261005/initial-002/`.
The run records unchanged input hashes and all job commands in `run.json`.

Source-001 is an incomplete capture containing only the README because its
setup omitted the scripts directory; it was never imported or executed.
Source-002 was captured and attempted first, but failed in pure generation
before Blender launch with a degenerate-surface exception. Root reviewed and
approved one finite-difference derivative-scaling correction in the shared
`_mass_sample` helper; source-003 contains that correction and no changes to
the anatomy profiles, extents, correspondence, treatment or collars. Earlier
snapshots and the source-002 failure traceback remain preserved. The first
source-003 checker invocation raised `KeyError: 'human'` before producing
checks. A root-approved mechanical context-record mapping correction is
captured in checker-only source-004 (manifest SHA-256
`e89236bb4290c11c4d5e812e16f2caa4a55f12c0229942e98cc122b74a9f7448`) and was
run over the unchanged initial-002 outputs.

Reproduction commands:

```bash
PYTHONDONTWRITEBYTECODE=1 python3 /home/ben/.cache/creature-kernel/blender-anatomical-mass-20261005/anatomical-mass-source-003/experiments/blender-anatomical-mass-trial/scripts/run_trial.py --reference-root /home/ben/.cache/creature-kernel/blender-anatomical-mass-20261005/anatomical-mass-source-003/reference-root --output /home/ben/.cache/creature-kernel/blender-anatomical-mass-20261005/initial-002
PYTHONDONTWRITEBYTECODE=1 python3 /home/ben/.cache/creature-kernel/blender-anatomical-mass-20261005/anatomical-mass-source-004/experiments/blender-anatomical-mass-trial/scripts/check_trial.py --root /home/ben/.cache/creature-kernel/blender-anatomical-mass-20261005/initial-002
```

## Result

The frozen six-case matrix ran in both human and upright-anthro contexts. The
checker recorded 608 passed, 12 failed, and no inconclusive or unavailable
checks. Identity and control hashes, mesh integrity, causal-response checks,
exact same-input alpha-zero comparisons and own-binding arithmetic replay
passed. The repeat check was same-process generation only; it did not establish
render repeatability.

All 12 failures were complete 192-sample mass-surface/evaluated-skin parity
diagnostics. The ray classifier found no ambiguous or bounded-out samples;
sampled mass points classified outside skin were:

| Case | Human outside / 192 | Anthro outside / 192 |
| --- | ---: | ---: |
| Baseline | 14 | 14 |
| Iliac support intervention | 20 | 22 |
| Glute fullness intervention | 16 | 18 |
| Midpoint pose | 16 | 19 |
| Hip-35 pose | 19 | 20 |
| Held-out combination | 24 | 26 |

The parity test uses fixed mass-surface samples and three ray directions against
the evaluated Blender skin. It is a bounded diagnostic, not a complete
containment or collision proof. The observed outside counts remain failures;
they were not repaired or tuned per case.

Root directly inspected human baseline, hip-35 and held-out captures, including
rear views, plus anthro baseline and held-out rear views; root rejected the
candidate for form and lack of quality gain. An independent review covered
human baseline, and the author reviewed human pose. Reviewers rejected the
candidate, with the recorded critique that fixed skin collars inadequately
cover independently moving masses. These judgments are scoped to the displayed
captures. They do not establish broad movement quality, general anatomical
quality, or a rejection of anatomical modeling as a direction. No replacement
method or product direction is selected by this experiment.

## Captures and limits

The cache-local `review-manifest.json` is a factual comparison receipt with
candidate status `REJECTED`; it is not the gallery publisher schema. The
gallery-ready local manifest is
`/home/ben/.cache/creature-kernel/blender-anatomical-mass-20261005/initial-002/anatomical-mass-gallery-manifest.json`
(SHA-256 `b8addcc6d8a71d067d2a1701574230fdb93f3d7c4c58a5c454a69a4664acda78`). It
includes the 20 available paired
native close-view comparisons: human baseline, hip-35 and held-out, plus
upright-anthro baseline and held-out, across front, side, rear and three-quarter
views. It labels the candidate rejected. Root published it at
`http://localhost:8765/review/anatomical-mass-initial-002`; the page and API
returned HTTP 200 and the title, groups and item counts were verified. No full
browser UI appraisal is claimed. The publisher copied the images; the frozen
source and original comparison receipt remain unchanged.

Large outputs remain outside Git under the cache root. Captures are native
Blender renders; no image editing was used. The trial does not establish full
collision safety, continuous movement, broad character quality, species
anatomy, independent-artist quality, or a production skinning/runtime contract.

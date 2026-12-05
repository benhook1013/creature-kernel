# Reference-driver control — forward-004 closure

**Disposition:** finished / complete / reject for integrated control adequacy.
Root's appraisal supports qualified transport of borrowed human form through
the shoulder, glute-volume, and hip probes, but rejects this result as a
coherent layered body. The glute layer remains incompatible across the five
matrix cases. The held-out anthro has a visible lower-leg cuff and rear-knee
transition regression in Root's four-view appraisal, independently agreed by
Sol. These judgments apply to these frozen artifacts and this method only.

This does not establish native generation, general impossibility, animal
anatomy, production suitability, or adoption of the external mesh. There was
no shared correctness refinement after the completed matrix.

## Frozen run and provenance

The completed baseline and forward runs used Blender 5.2.2, headless, CPU 2,
with `source-004` and `frozen-inputs-002`. The forward matrix reused the one
baseline binding without refit. Both run receipts report exit 0, no timeout,
and unchanged inputs. Elapsed times were 144.50 s (baseline) and 490.80 s
(forward).

| Evidence | Cache path | SHA-256 |
| --- | --- | --- |
| Source manifest | `/home/ben/.cache/creature-kernel/blender-reference-driver-control-20261005/source-004/source-manifest.json` | `077cbcd121673e7fe4feb60c80c6546e9dc681cbddd93c0acec14a1ff3663aab` |
| Frozen-input manifest | `/home/ben/.cache/creature-kernel/blender-reference-driver-control-20261005/frozen-inputs-002/manifest.json` | `298c9ca3fc2ce5cb91cf7e24263af911e33afb31a87561d28031ed23dfa08a9e` |
| Baseline receipt | `/home/ben/.cache/creature-kernel/blender-reference-driver-control-20261005/baseline-run-004/run.json` | `dc6a130549e3b2cb97e566bf80c0f3fe1a7ba0e4adea44131fb9a4e62dafc442` |
| Forward receipt | `/home/ben/.cache/creature-kernel/blender-reference-driver-control-20261005/forward-run-004/run.json` | `93d0727b1a6a412a37c35a94fce8f4f7c6bd8e9d8affe111e67e3b8eacff7ba6` |
| Forward summary | `/home/ben/.cache/creature-kernel/blender-reference-driver-control-20261005/forward-run-004/blender-output/forward-summary.json` | `e34342ed6d2772a2197015173f37c02400aa97bd92e2f573790486bf3320c8c5` |

The baseline's full-residual reconstruction maximum error was `2.293e-16 m`,
an arithmetic identity check. The zero-residual anchor maximum distance from
the reference was `0.1563 m`. Baseline glute-boundary parity was 68 inside,
12 outside, and 0 ambiguous of 80 samples. The single declared baseline
calibration was uniform scale `1.0686164771846538`, Z translation
`-0.024578179023017916 m`, and unchanged proxy-radius multiplier `1.0`.

## Matrix measurements

All cases retained matching semantic IDs and the same 2,650-vertex,
2,612-face, 5,296-triangle driver cage. It had one component, no boundary,
degenerate, or nonmanifold elements, and finite coordinates. Evaluated skin
had 42,342 vertices and 42,340 faces with the same valid closed/finite
diagnostics in every case. Each glute proxy had 1,490 vertices and 1,536 faces
with valid closed/finite diagnostics. The frozen cage-triangle hash was
`1227a05c397225d5bb34e263253b5c1e8ee67a1ca4d786383c35f3c39eba5047`.

| Case | Support change | Structural anchor change | Closed proxy volume, L/R (m³) | Boundary samples inside / outside / ambiguous |
| --- | --- | --- | --- | --- |
| Neutral human baseline | — | — | 0.0020563 / 0.0020563 | 68 / 12 / 0 |
| Shoulder span +10% | 0 sites; max 0 m | max 0.0182 m (shoulders, elbows, wrists) | 0.0020563 / 0.0020563 | 68 / 12 / 0 |
| Glute nominal volume +20% | 0 sites; max 0 m | 0 m | 0.0024676 / 0.0024676 | 67 / 12 / 1 |
| Left hip flexion 20° | 3 sites; max 0.08431 m at left proximal shaft | 0 m | 0.0022640 / 0.0020563 | 68 / 12 / 0 |
| Held-out anthro | 16/18 sites; max 0.03646 m at bilateral proximal shafts | max 0.14528 m at both ankles; knees 0.06993 m | 0.0019166 / 0.0019166 | 67 / 12 / 1 |

The glute-volume probe used fullness/radius multiplier `sqrt(1.2) =
1.095445`; measured closed volume increased by approximately 20% with fixed
anchors. For hip flexion, the other changed supports were the left gluteal
tuberosity (`0.04352 m`) and left greater trochanter (`0.00156 m`). Anthro's
other changed support was the bilateral gluteal tuberosity (`0.01763 m`).
Anchor displacement is not support displacement.

For the full-residual (`alpha=1`) variant, selected frozen-owner displacement
summaries (p95 / max, metres) were:

| Case | Per-class values |
| --- | --- |
| Shoulder span | upper arm L `0.01945 / 0.02070`, R `0.01945 / 0.02087`; upper trunk `0.00236 / 0.00402` |
| Glute volume | pelvis L `0.00654 / 0.01237`, R `0.00645 / 0.00665`; thigh L `0.00355 / 0.00720`, R `0.00364 / 0.00719` |
| Hip flexion | thigh L `0.16599 / 0.17163`, R `0 / 0.00942`; calf L `0.34323 / 0.34581`, R `0 / 0` |
| Held-out anthro | thigh L/R `0.07275 / 0.07500`; calf L `0.15121 / 0.18334`, R `0.15303 / 0.18466`; pelvis L/R `0.00886 / 0.01188`, `0.00874 / 0.00933` |

These are separate owner-class summaries, not a pooled average. Class sample
counts differ substantially (for example, calf has 1,473 vertices per side,
pelvis 61/55, and upper arm 376 per side). Baseline coarse axis-aligned
Y-thickness ratios included trunk lower/upper `0.874/0.840`, pelvis L/R
`0.975/0.961`, thighs `1.079/1.078`, calves `1.022/1.022`, and upper arms
`0.954/0.960`. These are bounding-box ratios, not anatomical thickness.

The alpha-1 normal-orientation diagnostic recorded 0 collapsed triangles in
all four forward cases; reversed counts were 0 for shoulder, glute, and hip,
and 168 for held-out anthro. This is an orientation diagnostic, not proof of
folds, intersections, or tissue failure. The runner compares alpha 0 and 0.5
against the full-residual baseline reference vertices, so those counts do not
measure changes against their own-alpha rest states. No per-triangle reversal
IDs were retained.

Sampled proxy enclosure is finite parity evidence, not a collision proof.
Read-only follow-up localized baseline and forward outside samples to
bilateral mid-belly bands at stations 0.25 and 0.50, angles 0°, 45°, and 90°.
The saved results lack nearest-skin distances, so radial placement versus
surface/correspondence mismatch remains unresolved. The per-triangle IDs needed
to localize anthro calf normal reversals were also not retained.

## Visual review and next evidence

Root directly appraised the matched native baseline and selected shoulder,
glute, hip, and anthro views. Root found qualified limited transport through
shoulder, glute-volume, and hip probes. Root rejected the
integrated control as a coherent layered body: sampled glute proxy compatibility
failed across the five matrix cases, and held-out anthro showed visible lower-
leg cuffs and a rear-knee transition regression. Independent Sol review agreed
on that anthro regression. These visual judgments are scoped to this frozen
renderer, geometry, and revision.

The 40-image gallery is published at
http://localhost:8765/review/reference-driver-control-forward-004. The
manifest `/home/ben/.cache/creature-kernel/blender-reference-driver-control-20261005/forward-review-manifest-004.json`
has SHA-256
`0a8da05f7528877ef883fefba235f1461ba3f3bf741c1bdb0ee25fa9f5e0b7eb`. Root
verified the page, API, and all 40 asset requests returned HTTP 200 and the
served hashes matched the manifest. No browser UI test was performed.

No post-matrix correctness refinement was used. The read-only diagnostic is
reported above. Continuation belongs to the [Active runway](../../../docs/project/status.md#active-runway);
this closed result does not adopt a production direction or reopen fitting.

## Preserved earlier failures

The earlier `baseline-run-001` argument-forwarding failure, `baseline-run-002`
collinear fan failure, and `baseline-run-003` 76-inside/4-outside sample result remain
preserved with their exact receipts and logs in the cache and in the study
README's execution history. They are not overwritten by the successful
source-004 runs.

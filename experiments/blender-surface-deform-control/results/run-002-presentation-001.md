# Frozen Surface Deform run and shading replay

The original frozen run (`source-002`, `frozen-inputs-001`, `run-002`)
completed in 121.33 seconds. Blender bound Surface Deform once with falloff 4,
strength 1, sparse bind disabled, and no vertex group. The raw neutral mesh
retained its frozen connectivity and had maximum identity error
`6.828569911354541e-07 m`. All five cases completed and produced 20 native
720×960 images; source and inputs remained unchanged. The failed packaging
attempt `run-001` is preserved separately.

The saved 80-point proxy-boundary parity counts were:

| Case | Inside | Outside | Ambiguous |
| --- | ---: | ---: | ---: |
| Human neutral | 68 | 12 | 0 |
| Human shoulder span | 68 | 12 | 0 |
| Human glute volume | 67 | 12 | 1 |
| Human hip flexion | 68 | 12 | 0 |
| Held-out anthro | 66 | 12 | 2 |

The sampled layer-compatibility failure persists in every case. The
normal-reversal diagnostic reports source polygons; the held-out anthro case
has 123 reversed polygons and no collapsed polygons, while the four human
cases report zero for both. Those polygon counts are not comparable to the
prior control's fan-triangle counts.

The original images were flat-shaded because polygon smooth shading was not
enabled. Presentation replay `presentation-001` used only the frozen baseline
faces and five saved raw-deformed vertex arrays. Each mesh's float32 coordinates
and polygon loops matched the saved inputs exactly before rendering. The replay
enabled smooth polygon shading and the same level-one display subdivision and
renderer; it did not bind, refit, repair, or regenerate geometry. All 20
720×960 images completed in 119.33 seconds and the nine captured inputs stayed
unchanged. Original flat renders remain preserved.

Root, Sol, and Astra rejected this whole-surface comparator for integrated
adequacy: lower-leg and ankle constriction, a rear crease, and a crumpled-foot
transition remain. The modest human movement probes remain useful transport
evidence. The 12 baseline glute-boundary samples outside skin persisted in
every case. Smooth-shading replay preserved coordinates and topology, so it
changed presentation only. This reject is scoped to this control and does not
claim a general limitation of Blender or Surface Deform. A semantic rest-chart
diagnostic is suggested separately; no further tuning of this study is
planned.

The experiment is finished with complete evidence closure and technology
outcome `reject` for integrated adequacy.

Run artifacts are under `/home/ben/.cache/creature-kernel/blender-surface-deform-control-20261005/`.
The source captures are `source-002` and `presentation-source-002`; the frozen
inputs are `frozen-inputs-001` and `presentation-inputs-001`. A 20-group,
40-image matched-pair manifest was prepared at
`presentation-review-draft.json` and has not been published.

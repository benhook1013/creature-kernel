# Initial source-binding candidate

This first candidate is preserved as a rejected attempt, not a technology
outcome. Root and the independent reviewer rejected it for retention after
visual review found joint pinches and the sampled hip-region crossing counts
rose relative to the existing binder. No production or architecture conclusion
follows.

All four serial Blender jobs exited zero. The frozen skin topology and rest
coordinates matched exactly in every case; source coverage was complete, weight
rows were finite, normalized and within declared owner sets, and the checker
passed. Standard-library LBS replay differed from saved points by at most
4.48e-16 m. These establish integrity and arithmetic replay, not deformation
quality. The 11-file source snapshot and 16 external fixture hashes are recorded
in `/home/ben/.cache/creature-kernel/blender-source-binding-20261004/initial-source/source-manifest.json`;
run and checker receipts are under
`/home/ben/.cache/creature-kernel/blender-source-binding-20261004/initial/`.

| Fixture | Vertices | Local proper crossings, existing → source-owned at hip 35° / 70° |
| --- | ---: | ---: |
| Human baseline | 42,876 | 0 → 82 / 190 |
| Anthro baseline | 46,618 | 0 → 82 / 191 |
| Human combined (`.9/1.06/1.15`) | 49,042 | 0 → 193 / 650 |
| Anthro combined (`.9/1.06/1.15`) | 52,964 | 0 → 193 / 650 |

The diagnostic tests proper noncoplanar crossings between nonadjacent triangles
in a hip-region sample. It does not test continuous motion, tangency,
coplanar contact, or the whole body. Maximum/p95 adjacent-edge L1 weight jump
was 1.80/.205, 1.80/.197, 2.00/.199, and 2.00/.186 across the four fixtures;
the maximum occurred at an axial/arm or forearm source boundary.

Locality evidence was mixed. Isolated tail motion retained roughly 127–131 mm
mean tail displacement while reducing glute-mask motion from 15–25 mm under the
old binder to about 0.01 mm. Isolated hand motion increased the hand-mask mean
from about 39–40 mm to 47–48 mm. However, source-owned hip-flexion motion
roughly halved human-baseline glute-mask motion, and the crossing increase
remains unresolved. Further trial execution is held pending Ben's
construction-direction choice; the experiment remains running/open/none. This
candidate itself is not retained.

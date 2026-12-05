# Candidate 003

Status: rendered and appraised; no clear overall form gain. The candidate was
not retained as the static reference. This was the final authorized source
revision and render in the study.

## Frozen inputs and reproduction

The immutable source/input snapshot is
`/home/ben/.cache/creature-kernel/blender-direct-surface-20261005/direct-surface-source-003/`.
Its `source-capture-manifest.sha256` verifies all 14 captured files and has
SHA-256 `e2f44ad664e52549f155185052969f01db4da21b80cf21098ba47541954e6a29`.
The source changes only coordinates in four existing pelvic rows and version
and provenance metadata; topology, IDs and the pinned renderer/input set match
source-002. The candidate used 720×960 native views with the same fixed camera,
material, lights and samples.

Output is retained at
`/home/ben/.cache/creature-kernel/blender-direct-surface-20261005/candidate-003/`.
Blender 5.2.2 LTS completed through the captured CPU2 serial launcher in 79.8
seconds. Source and reference hashes were unchanged. Reproduction commands:

```bash
PYTHONDONTWRITEBYTECODE=1 python3 /home/ben/.cache/creature-kernel/blender-direct-surface-20261005/direct-surface-source-003/experiments/blender-direct-surface-trial/scripts/run_trial.py --output /home/ben/.cache/creature-kernel/blender-direct-surface-20261005/candidate-003
PYTHONDONTWRITEBYTECODE=1 python3 /home/ben/.cache/creature-kernel/blender-direct-surface-20261005/direct-surface-source-003/experiments/blender-direct-surface-trial/scripts/check_trial.py --root /home/ben/.cache/creature-kernel/blender-direct-surface-20261005/candidate-003
```

## Recorded evidence and judgment

The frozen checker passed 11 checks and failed 0. All 12 expected native images
and their recorded artifact hashes verified. The candidate control cage
(599 vertices, 573 faces) and evaluated mesh (9,362 vertices, 9,360 faces)
passed finite, connected/closed, winding and face-area checks. The matched
frame comparator and evaluated mesh also passed those checks. These results
are mechanical integrity evidence, not form scoring.

Root, Sol and Astra found the candidate smooth and continuous but still
mannequin-like, with no clear overall form gain over the frame reference. It
was not retained. The experiment is closed as `finished/complete/reject` for
this authored cage and two-revision process only. It does not establish a
general Blender or procedural-construction limitation. No linkage or
anthropomorphic transfer test ran. The candidate images, `.blend`, source and
evaluated meshes, logs, run record and check are preserved in the output.

Root published the final 20-image native comparison at
[the local review page](http://localhost:8765/review/direct-surface-final-static-comparison).
The page and API returned HTTP 200 and all 20 image assets were served; no
browser UI coverage test was performed. The source manifest is
[`final-review-manifest.json`](final-review-manifest.json).

The next investigation is reference-guided static reproduction before layer
fitting; that is a plan only, not an adopted method or production direction.

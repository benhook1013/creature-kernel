# Candidate-003 rest-gate receipt

Candidate status: rejected by Root because clear overall form gain was not demonstrated

Experiment status: finished; no forward cases ran

Technology outcome: reject

## Capture and run

The immutable source-003 snapshot is
`/home/ben/.cache/creature-kernel/blender-coupled-cover-20261005/coupled-cover-source-003/`.
Its `source-capture-manifest.sha256` SHA-256 is
`390acc6bfb7a882c0cf5cc2af48f77133f9b0051cf6a2c0590bfcf9b316d4dee`; all 14
entries verified before execution and after the run. The five study source
files matched the root- and Sol-cleared worktree. The anatomical dependency,
frame backend, renderer, launcher, references and parent provenance match the
pinned prior capture; the launcher mode is 0755. The runner recorded references
unchanged.

Only the paired `baseline` rest case ran, with identical input SHA-256
`7d3fbd1d13fde9a8689192f181e54b84cd45fa36e8642d90bdb31ca8b2270176` in both
contexts. Blender 5.2.2 LTS jobs exited 0: human 66.13 s and anthro 66.77 s.
The run started at 09:58:54 and ended at 10:01:22 NZDT on 2026-10-05. Captured
runner Python was `/usr/bin/python3` 3.10.12. Native outputs, `run.json`,
inputs, recipes, and results remain under
`/home/ben/.cache/creature-kernel/blender-coupled-cover-20261005/candidate003/rest/`.

Reproduction used the frozen runner and checker:

```bash
PYTHONDONTWRITEBYTECODE=1 python3 /home/ben/.cache/creature-kernel/blender-coupled-cover-20261005/coupled-cover-source-003/experiments/blender-coupled-cover-trial/scripts/run_trial.py --phase rest --reference-root /home/ben/.cache/creature-kernel/blender-coupled-cover-20261005/coupled-cover-source-003/reference-root --output /home/ben/.cache/creature-kernel/blender-coupled-cover-20261005/candidate003/rest
PYTHONDONTWRITEBYTECODE=1 python3 /home/ben/.cache/creature-kernel/blender-coupled-cover-20261005/coupled-cover-source-003/experiments/blender-coupled-cover-trial/scripts/check_trial.py --phase rest --root /home/ben/.cache/creature-kernel/blender-coupled-cover-20261005/candidate003/rest
```

## Mechanical result

The frozen checker recorded 74 passed and no failed, inconclusive, or
unavailable checks. The fixed sampled-parity diagnostic classified all 192
samples inside evaluated skin for human and all 192 inside for anthro, with no
outside, ambiguous, or bounded-out samples. This bounded sample test is not a
complete containment proof.

Same-binding replay passed the preregistered `1e-6 m` comparison: human maximum
absolute delta was `6.43e-11 m` at rest and `1.43e-10 m` posed; anthro was
`1.52e-10 m` at rest and `1.55e-10 m` posed. This criterion applies only to
same-binding cross-interpreter replay and makes no runtime accuracy claim.
Separate same-process generation repeats matched exactly in both contexts;
`render_repeat_claim` is false, so this is not repeated-render proof.

Root directly reviewed the paired native images, including frame comparators
and exposed-mass diagnostics, in both contexts. Clear overall form gain was not
demonstrated, so Root rejected this authored construction. The mechanical
checks and sampled-coverage result remain valid bounded evidence; they do not
prove complete containment or overall form improvement. No forward case ran.
The author independently agreed with the rejection and identified incomplete
mass/cover shape authoring as the primary known issue; topology was not
established as its cause. This result does not establish that all possible
constructions fail. The final native review was published at
http://localhost:8765/review/coupled-cover-candidate-003-rest-wip. The page and
API returned HTTP 200 and exposed four groups with 24 images. This verifies the
published page and data endpoint only; no broader browser UI coverage claim is
made. Its source manifest is at
`experiments/blender-coupled-cover-trial/results/candidate-003-review-wip.json`.

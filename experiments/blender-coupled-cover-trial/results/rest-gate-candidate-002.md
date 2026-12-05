# Candidate-002 rest-gate receipt

Candidate status: rejected by Root at the paired rest-form gate

Experiment status: running; final shared refinement remains unrendered

Technology outcome: none

## Capture and run

The immutable source-002 snapshot is
`/home/ben/.cache/creature-kernel/blender-coupled-cover-20261005/coupled-cover-source-002/`.
Its `source-capture-manifest.sha256` SHA-256 is
`3aa9f0936401655d44c4ade825ea324806a6c6d7b2cb1dd0018dbcc9b64ab2a6`; all 14
entries verified before execution and again after the run. The five coupled
study source files matched the reviewed worktree. The pinned anatomy, frame
backend, renderer, executable launcher (mode 0755), references, and parent
provenance matched source-001 byte-for-byte. The run recorded both references
unchanged.

Only the paired `baseline` rest case ran, with identical input SHA-256
`7d3fbd1d13fde9a8689192f181e54b84cd45fa36e8642d90bdb31ca8b2270176` in both
contexts. Blender 5.2.2 LTS jobs exited 0: human 69.07 s and anthro 71.50 s.
The run started at 09:45:41 and ended at 09:48:16 NZDT on 2026-10-05. Captured
runner Python was `/usr/bin/python3` 3.10.12. The exact native outputs,
`run.json`, inputs, recipes and results remain under
`/home/ben/.cache/creature-kernel/blender-coupled-cover-20261005/candidate002/rest/`.

Reproduction used the frozen runner and checker:

```bash
PYTHONDONTWRITEBYTECODE=1 python3 /home/ben/.cache/creature-kernel/blender-coupled-cover-20261005/coupled-cover-source-002/experiments/blender-coupled-cover-trial/scripts/run_trial.py --phase rest --reference-root /home/ben/.cache/creature-kernel/blender-coupled-cover-20261005/coupled-cover-source-002/reference-root --output /home/ben/.cache/creature-kernel/blender-coupled-cover-20261005/candidate002/rest
PYTHONDONTWRITEBYTECODE=1 python3 /home/ben/.cache/creature-kernel/blender-coupled-cover-20261005/coupled-cover-source-002/experiments/blender-coupled-cover-trial/scripts/check_trial.py --phase rest --root /home/ben/.cache/creature-kernel/blender-coupled-cover-20261005/candidate002/rest
```

## Mechanical result and appraisal

The frozen checker recorded 72 passed and 2 failed checks, with no inconclusive
or unavailable checks. The only failures were the fixed sampled-parity
checks: human 190/192 samples inside and 2 outside; anthro 190/192 inside and
2 outside. Each diagnostic was complete, with zero ambiguous or bounded-out
samples. This bounded 192-sample test is not a complete containment proof.

Same-binding replay passed the preselected `1e-6 m` comparison: human maximum
absolute delta was `7.88e-11 m` at rest and `1.58e-10 m` posed; anthro was
`1.55e-10 m` at rest and `2.84e-10 m` posed. This criterion applies only to
same-binding cross-interpreter replay and makes no runtime accuracy claim.
Separate same-process generation repeats matched exactly in both contexts;
`render_repeat_claim` is false, so this is not repeated-render proof. The
initial candidate-001 replay failures at `1e-10` remain recorded and were not
regraded.

Root rejected candidate-002's appearance in both contexts. The two sampled
escapes remain visible failures; no correction or forward case was run. Root
approved the final shared authoring refinement (#2 of 2) in the new core only.
It requires its own complete source freeze and paired rest gate before any
further phase decision. A four-group, 16-image manifest is prepared as an
unpublished review draft at
`experiments/blender-coupled-cover-trial/results/candidate-002-review-wip.json`.

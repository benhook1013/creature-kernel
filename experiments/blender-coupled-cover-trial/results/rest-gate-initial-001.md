# Initial candidate rest-gate receipt

Experiment lifecycle: running
Evidence closure: open
Technology outcome: none

## Frozen capture and execution

The complete source-001 snapshot was captured at 2026-10-05 04:01:20 NZDT
under `/home/ben/.cache/creature-kernel/blender-coupled-cover-20261005/coupled-cover-source-001/`.
Its `source-capture-manifest.sha256` has SHA-256
`47bb227bc522f44898c933f5711cbc45104d971aba17913c1bd445680b53c9de`; all 14
entries verified. The captured anatomical dependency is byte-identical to the
reviewed source-003 repair; the frame backend is byte-identical to the frozen
corrected frame-envelope-02 backend. Both captured references and their parent
provenance are included.

The first runner attempt created `candidate001/rest/` but failed before Blender
launch because the captured launcher had mode 0644. Root approved restoring
the verified origin mode 0755; launcher bytes and SHA-256
`c4f29d66004f2ecce84afb256ee0493ae99666ccb53861b86cc8e3f22303710c` did not
change. That attempt ran no geometry and used no authoring refinement. Its
failure receipt is in `candidate001/rest/run.json` and
`candidate001/rest/pre-blender-failure.txt`.

The reviewed source then ran only `--phase rest` into the fresh
`candidate001/rest-retry-002/` directory. The human and anthro baseline Blender
jobs both exited 0, from 04:03:34 to 04:06:12 NZDT (74.43 s and 72.92 s).
The run and frozen checker commands were:

```bash
PYTHONDONTWRITEBYTECODE=1 python3 /home/ben/.cache/creature-kernel/blender-coupled-cover-20261005/coupled-cover-source-001/experiments/blender-coupled-cover-trial/scripts/run_trial.py --phase rest --reference-root /home/ben/.cache/creature-kernel/blender-coupled-cover-20261005/coupled-cover-source-001/reference-root --output /home/ben/.cache/creature-kernel/blender-coupled-cover-20261005/candidate001/rest-retry-002
PYTHONDONTWRITEBYTECODE=1 python3 /home/ben/.cache/creature-kernel/blender-coupled-cover-20261005/coupled-cover-source-001/experiments/blender-coupled-cover-trial/scripts/check_trial.py --phase rest --root /home/ben/.cache/creature-kernel/blender-coupled-cover-20261005/candidate001/rest-retry-002
```

## Mechanical result and gate

The rest checker recorded 72 passed and 2 failed checks, with no inconclusive
or unavailable checks. All mesh-integrity, source-asset, pinned-input,
refinement-ID/attribute, cross-context topology, same-input untreated-point,
context-boundary, and sampled parity checks passed. The fixed three-ray parity
diagnostic classified all 192 sampled mass points inside evaluated skin in
each context, with zero outside, ambiguous or bounded-out samples. This is a
sampled diagnostic, not a complete containment proof.

Both failures were own-binding arithmetic replay deltas at the checker
tolerance `1e-10`: human baseline was `4.75e-8` rest and `4.75e-8` posed;
anthro baseline was `1.44e-7` rest and `2.89e-7` posed. The runner's separate
same-process pure-generation repeats matched exactly in both contexts. The
replay discrepancies are preserved; no tolerance, core or geometry change has
been made. A bounded frozen replay-only diagnostic is saved at
`candidate001/rest-retry-002/replay-diagnostic.json`; it includes the five
largest coordinate deltas per context and pose state with exact saved/replayed
XYZ values, stable node IDs, classes and material charts. The largest human
delta is on boundary node `cover:face:105` (torso, level 3.5); the largest
anthro delta is on `cover:edge:1158:1178` (left leg, level 2.5). All reported
worst nodes are boundary-chart interpolation points. Their saved IDs and
material charts align, and source/topology/correspondence checks passed. This is
consistent with finite-difference tangent variation amplified by bridge
evaluation across Python interpreters; the diagnostic does not isolate or prove
that cause. Runner Python was `/usr/bin/python3` 3.10.12 and Blender was 5.2.2
LTS. The Blender-embedded Python version is not recorded in the existing
artifacts.

Root rejected this initial candidate's appearance in both contexts while
recognizing the 192/192 sampled-coverage result as a real gain. Astra is making
the root-approved first shared authoring refinement of at most two. No forward
cases have run; the candidate refinement remains subject to a new source freeze
and root rest review.

The original internal 60-minute window began at 04:01:20 and expired at
05:01:20 NZDT during interruption. Root adjudicated a resumed 45-minute window
from 09:42 to 10:27 NZDT; the resumed window does not reset the authoring-
refinement count. These are internal execution bounds, not a Ben checkpoint.

The human and anthro native baseline anatomy, frame-comparator and mass
diagnostic images, Blender files, result/metrics, and hashes are retained under
the cache output above. Root has the native image paths for direct inspection.
No visual outcome or experiment technology outcome is recorded here.

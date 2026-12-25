# BM21 result: the revision-2 import is accepted under evaluator erratum 1

**The bounded authoring/backend gate passes.** The unchanged revision-2 raw
output ([candidate](../undercastle-l2-v2/run-01/candidate.yaml)) is BM21's
accepted level-two import. The two failing driver assumptions were corrected
by a recorded, user-approved [evaluator erratum](ERRATUM.md); nothing was
generated, repaired or replaced.

| Gate step | Result | Evidence |
| --- | --- | --- |
| CLI validation and composition after the opening and `@3` | pass | [revision 2](../undercastle-l2-v2/run-01/validation.json) |
| 45 route checks | **45 pass** under erratum 1 (39 under the frozen drivers) | [erratum run](run-01/routes.json), [frozen run](../undercastle-l2-v2/run-01/routes.json) |
| 6 real-fight, persistence and migration checks | 6 pass | [revision 2](../undercastle-l2-v2/run-01/fights.json) |
| 20 negative probes | 20 isolated rejections | [revision 2](../undercastle-l2-v2/run-01/negative-validation.json) |
| Oracle mapping | complete: 0 missing, 0 mismatches, 7/7 edges, 33/33 cases | [revision 2](../undercastle-l2-v2/run-01/mapping.json) |
| Primary review (sealed before the independent one) | content accepted | [revision 2](../undercastle-l2-v2/run-01/evaluation.json) |
| Independent review (fresh context) | source fidelity pass | [revision 2](../undercastle-l2-v2/independent-review.md) |
| Reconciliation | no unreconciled material difference | [revision 2](../undercastle-l2-v2/RECONCILIATION.md) |

Record: [run-01/evaluation.json](run-01/evaluation.json). Driver changes:
[routes.diff](routes.diff), [harness.diff](harness.diff). The raw output's hash
was asserted equal to its pre-validation hash before and after the erratum run.
The erratum checks passed the BM20 fixture 45/45 in preflight before the freeze.

## What BM21 shows, and what it does not

- Across both revisions the generator and both reviewers were Claude Opus 5.5
  subagents in fresh contexts on a shared filesystem: not OS isolation, not
  model diversity. Revision 2's generator saw revision 1's commit headline (not
  its content) in the harness's git-status snapshot.
- Each linked check certifies only its assertions. Every oracle case keeps
  `runtime_proven: false` for its full player-facing scope; synthetic `win`
  settlements, labelled state edits and real seeded fights stay distinct.
- Not covered: bindings, art and map masking (BM22); registration, normal-UI
  journeys and balance (BM23). Presentation notes for BM22/BM23 are listed in the
  [revision-2 results](../undercastle-l2-v2/RESULTS.md#provenance-and-limits).
- Two failed attempts stay as evidence, each with a learning: an enforced rule
  missing from the packet ([revision 1](../undercastle-l2/RESULTS.md)) and drivers
  shaped by the evaluator's fixture ([revision 2](../undercastle-l2-v2/RESULTS.md)).

Root Verify now validates the accepted import with the unchanged v5 CLI and
both freezes, and checks this erratum's freeze.

Rules: `rules/SRD_CC_v5.2.pdf`; see [NOTICE](../../../../../NOTICE).

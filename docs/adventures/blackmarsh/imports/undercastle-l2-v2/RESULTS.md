# BM21 revision-2 results: raw import faithful, frozen gate failed on evaluator assumptions

**Outcome:** the user chose option 1. Under the recorded [evaluator erratum](../undercastle-l2-v2-erratum/RESULTS.md)
the same unchanged raw output passes all 45 route checks and BM21's gate.
This record of the frozen-driver result is otherwise unchanged.

The revision-2 raw import validates and composes, passes every fight,
persistence and migration check and every negative probe, and both reviews accept
its content. The frozen gate still **fails**: 6 of 45 route checks fail, all
because the drivers encode the evaluator's own fixture rather than the contract.
Per the [procedure](../../IMPORT_PROCEDURE_UNDERCASTLE_L2_V2.md) and the user's
decision (1 October 2026), the output and evidence are retained unrepaired and
work stops here for the user's decision.

| Gate step | Raw `run-01` | Evidence |
| --- | --- | --- |
| CLI validation and composition (after the opening and `@3`) | pass | [validation.json](run-01/validation.json) |
| 45 route checks | 39 pass, **6 fail** | [routes.json](run-01/routes.json) |
| 6 real-fight, persistence and migration checks | 6 pass | [fights.json](run-01/fights.json) |
| 20 negative probes | 20 isolated rejections | [negative-validation.json](run-01/negative-validation.json) |
| Oracle mapping | 0 missing inventory, 0 fixed-value mismatches, 7/7 edges, 33/33 cases linked | [mapping.json](run-01/mapping.json) |
| Primary review (sealed) | content accepted; gate not met | [evaluation.json](run-01/evaluation.json) |
| Independent review (fresh context) | source fidelity pass; no material violation | [independent-review.md](independent-review.md) |

Reconciliation: [RECONCILIATION.md](RECONCILIATION.md).

## The six failures

- **Five dart-passage checks** (L2-13, two L2-14, two L2-15). The drivers look
  for discovery tiers named `holes` and `plate`, the BM20 fixture's IDs. The
  candidate's tiers are `darts_holes` and `darts_plate`. The contract describes
  what the search finds, not tier IDs, so both are valid.
- **The dark binding room** (L2-20). The driver requires no actions at all; the
  candidate offers Withdraw. Oracle BM-L2-20 forbids only attack, chart and take,
  and the contract says pre-combat withdrawal is always available.

## Diagnostic (not frozen, not gate evidence)

[`diagnostic-drivers/`](diagnostic-drivers/) holds copies of `routes.py` and
`harness.py` changed only on those two points (tiers resolved from the tier
each disarm method requires; the dark-room check asserts no attack, chart or
take). They pass the unchanged raw `run-01` 45/45 and the BM20 fixture 45/45
([logs](diagnostic-drivers/)).

## What revision 2 fixed

Revision 1's single defect, an interior room declared known, did not recur.
The new [authoring guide revision 6](../../../../adventure-candidates/authoring-guide-v6.md)
states every enforced validator rule ([learning](../../../../../learnings/2026-10-01-undocumented-validator-rule-in-import-packet.md)).
This trial exposed the opposite gap: drivers shaped by the fixture
([learning](../../../../../learnings/2026-10-01-fixture-shaped-import-drivers.md)).

## Provenance and limits

- Generator and both reviewers ran as Claude Opus 5.5 subagents in fresh
  contexts on a shared filesystem: not OS isolation, not model diversity.
- The harness put the project instructions, memory index and a git-status
  snapshot into each subagent's context. That snapshot's commit subjects
  included revision 1's headline ("gate failed on one field"), without naming
  the field or showing any output. Both reports disclose it.
- Notes for later milestones: the castellan's challenge fires on the first
  conversation (BM22/BM23 UI must open it on arrival); the gate can show two
  choices reading "Leave" (`@3`'s and this package's); Withdraw shows in the dark
  binding room; timed lit actions need light for their whole duration (plug
  and force: 100 rounds); withdraw is a dismissal, retreat is ordinary travel;
  journal visibility needs bindings. BM20's Life Drain lethality finding stays
  open for BM23.

## Verification

Local root Verify (log `tmp/bm21-r2-verify.log`) passed: 1,807 backend tests, 3
skipped, 882/882 image decodes and every authoring and import-procedure freeze,
including this revision's. Browser cases run on hosted Verify; the exact-commit
result is in the publication handoff.

## Options for the next step (user decision)

1. **Evaluator erratum (recommended)**: version the drivers with only the two
   corrections, recorded and frozen as a driver revision, and re-evaluate this
   same unchanged raw output. No generation and no candidate change. The failing
   assertions encoded the evaluator's fixture, not the oracle.
2. **Revision 3**: freeze corrected drivers (after auditing them for other
   candidate-chosen IDs) and run one more fresh import.

Rules: `rules/SRD_CC_v5.2.pdf`; see [NOTICE](../../../../../NOTICE).

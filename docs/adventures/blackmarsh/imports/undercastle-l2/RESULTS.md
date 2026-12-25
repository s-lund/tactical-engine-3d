# BM21 results: one fresh-context level-two import, gate failed

The single raw import **fails** the bounded authoring/backend gate. The unchanged
v5 CLI rejects it on one field. Both reviews find the authored content otherwise
source-faithful. Per the [procedure](../../IMPORT_PROCEDURE_UNDERCASTLE_L2.md)
and the user's decision (1 October 2026), the output and evidence are retained
unrepaired and work stops here until the user decides on a versioned revision.

| Gate step | Raw `run-01` | Evidence |
| --- | --- | --- |
| CLI validation and composition | **fail**: `$.locations[0].initially_known: interior requires visit discovery in this profile` | [validation.json](run-01/validation.json) |
| 45 route checks | 0 pass, 45 fail (all at load, same error) | [routes.json](run-01/routes.json) |
| 6 fight, persistence and migration checks | 0 pass, 6 fail (same) | [fights.json](run-01/fights.json) |
| 20 negative probes | all rejected, none isolated (invalid baseline) | [negative-validation.json](run-01/negative-validation.json) |
| Oracle mapping | 0 missing inventory, 0 fixed-value mismatches, 7/7 edges, 33/33 cases linked | [mapping.json](run-01/mapping.json) |
| Primary review (sealed) | not accepted: the one blocking defect; otherwise faithful | [evaluation.json](run-01/evaluation.json) |
| Independent review (fresh context) | source fidelity pass; did not raise the defect | [independent-review.md](independent-review.md) |

Reconciliation: [RECONCILIATION.md](RECONCILIATION.md).

## Cause

The generator set the descent `initially_known: true`, citing the contract
sentence "the public lower-works map shows the broken stair only" (generation
report, Assumptions 6). The validator rule that an interior location is
discovered on visit has existed since v1 but is stated in none of the fifteen
packet files; the schema shows only `default: false`. The independent reviewer,
reading the same packet, also accepted the field. This is a packet defect, and a
tension between contract prose about the public map (a BM22 presentation
binding) and discovery state. The preflight on the evaluator's own fixture
could not catch it ([learning](../../../../../learnings/2026-10-01-undocumented-validator-rule-in-import-packet.md)).
The v1–v5 validators have 107 distinct error messages. In a sample of seven
(this rule, deployment-zone overlap, contradictory conditions, duplicate writes,
site-local routes, persistent actors and timed dark discovery), the packet has no
matching wording. A paraphrase was not ruled out; a full audit belongs to any
revision.

## Diagnostic (not an import, not gate evidence)

[`run-91`](run-91/DIAGNOSTIC.md) is `run-01` with that one field set to `false`.
It validates and composes, and passes 45/45 route checks, 6/6 real-fight,
persistence and migration checks, and 20/20 isolated negative probes. It shows
the defect is single. It is not a generator output and must not be registered.

## Retained limits

- Generation and both reviews ran as Claude Opus 5.5 subagents in fresh contexts
  on a shared filesystem: not OS isolation, not model diversity. The harness
  showed the subagents the project instructions, memory index and a git-status
  file list (disclosed in the generation report).
- Presentation notes for BM22: contents text can show twice after opening a box;
  the castellan's challenge fires on the first conversation, so the UI must open
  it on arrival; withdraw is a dismissal, retreat is ordinary travel; journal
  visibility needs bindings.
- No balance evidence: BM20's Life Drain lethality finding stays open for BM23.

## Verification

Local root Verify (`uv run --project engine-backend --locked --group qa python
scripts/verify.py`, log `tmp/bm21-verify.log`) passed: 1,807 backend tests, 3
skipped, 882/882 image decodes, every authoring and import-procedure freeze
(including this procedure's), the new undercastle extension surface check,
TypeScript, zero-warning lint and frontend assertions. Browser cases run on
hosted Verify; the exact-commit result is in the publication handoff. The
retained raw candidate is evidence only and is not validated by root Verify.

## Options for the next step (user decision)

1. **Revision 2, one new fresh-context import**: version the procedure with a
   guide that states the enforced validator rules (at least interior discovery),
   and say explicitly that the contract's public-map sentence is presentation.
   Content inputs, oracle, contract v5 and drivers stay unchanged.
2. **Accept with a recorded erratum** (as BM17 did for `@3`): register the
   one-field correction as an authored erratum against `run-01`. This departs from
   BM16 decision 3's fresh-import evidence and needs explicit approval.

Rules: `rules/SRD_CC_v5.2.pdf`; see [NOTICE](../../../../../NOTICE).

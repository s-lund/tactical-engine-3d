# BM21 evaluator erratum 1

Authorized by the user on 1 October 2026 (option 1 after the
[revision-2 results](../undercastle-l2-v2/RESULTS.md)). It corrects two evaluator
assumptions in the frozen revision-2 route drivers and re-runs those route
checks on the **same unchanged** revision-2 raw output. Nothing is generated,
repaired or replaced. The revision-2 procedure, drivers, evidence and freeze stay
byte-identical; this erratum has its own [freeze](procedure-freeze.json).

## What changes

| Frozen assumption | Why it is wrong | Correction |
| --- | --- | --- |
| Discovery tiers are named `holes` and `plate` (`harness.search_until`, L2-13's two assertions, L2-15's archive call). | These are the BM20 fixture's IDs. The contract only says the search finds "the holes and the plate"; tier IDs are the author's choice. | `tier_id` resolves each tier from the candidate's own trap: plate is the tier the item disarm requires, holes the tier the no-item disarm requires. |
| A dark binding room offers no actions at all (L2-20). | Oracle BM-L2-20 forbids attack, chart and take only; the contract says pre-combat withdrawal is always available. | Assert none of attack, chart or take is offered. The check's later assertions (listing hidden, dark attack, chart and take refused unchanged) are untouched. |

`harness.py` also points `BASE` at `../undercastle-l2-v2` so the checks load the
retained raw output. `run_erratum.py` asserts that output's hash equals the hash
recorded before revision-2 validation, before and after the run. No other line
differs from the frozen revision-2 files (see the diffs in the
[results](RESULTS.md)).

## What does not change

The other 42 route checks, the 6 fight, persistence and migration checks, the 20
negative probes, the CLI result, the oracle mapping and both reviews are the
revision-2 evidence as retained. Only the route suite is re-run.

## Audit for further fixture-shaped assumptions

Before freezing, every literal in `routes.py`, `fights.py` and `harness.py` was
checked. All others are contract-fixed IDs (locations, encounters, quests,
traps, containers, items, gear), registered `@3` or opening IDs, or engine IDs.
One more check is stricter than the oracle but was **not** changed, because it
passes and this erratum is limited to the two approved corrections: L2-16
requires a dark archive to show no paragraphs and no actions, while BM-L2-16
forbids only the ledger listing, coffer, dart and chart choices. Future driver
sets should assert the oracle's wording
([learning](../../../../../learnings/2026-10-01-fixture-shaped-import-drivers.md)).

Preflight on the BM20 development fixture passed 45/45 before the freeze.

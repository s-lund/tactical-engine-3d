# BM29b-STATE — closed botanical record preparation

Worker `/root/bm25a`; separate reviewer coordinator. Assigned branch
`codex/blackmarsh-bm29b-state`, base
`0a1b764f1ce1f68ceeadc9a66dbfea6fb016030e`, exact
[Verify success](https://github.com/s-lund/tactical-engine/actions/runs/37106144498).
This publishes typed helper records only. Schema5/digest5 stay closed; actual
State6 fields, package join, contextual validation, migration, operations, clock,
Web lifecycle and player/visual acceptance remain separately assigned.

Source is the reviewed [G1 botanical contract](BOTANICAL_CONTRACTS.md),
`bm25c-g1-v1`, Git-blob SHA256
`3809b028e2cf43a65d17a0827d33c59c4caf7d5334b2a89974699c4a225a3c4e`.
The exact [task prompt](../../../prompts/2026-10-03-blackmarsh-bm29b-state.md)
records the narrow shared alias reservation.

The five records are `RepairAttempt`, `AuthoredSpanState`,
`AuthoredObjectState`, `WebContactCell` and `MonsterWebState`. All durable keys
are required, integers strict and extra keys forbidden. Repair attempts reuse
the existing Roll shape/authority, with strict raw nested hero/d20/total/success
validation. Failed revision history starts at zero and stays contiguous through
actual preparation increments; a repaired phase has exactly one final successful
attempt and no later attempt. Cabinet HP is 0..10 without a structural refill.
Web contact cells are unique on one stand height; HP0 iff a retained destruction
stamp exists and is not earlier than creation. Actual pin/party/arena bounds,
clock, full-footprint agreement, source-owned conditions and aftermath consistency
are contextual validation obligations, not invented type-level facts.

Importing Roll from `district_state` would cycle once State imports these child
types. The coordinator produced new `district_record_base.py` containing the
unchanged Model and Roll declarations. The narrow `district_state.py` patch
imports and re-exports those same classes. No State key, field default, container
literal, migration/version, new roll shape or independent Roll authority is
introduced. The helper branch is based before the v6 candidate preparation and
does not accidentally include its commit or non-attack draft operations.

The worker's initial standalone draft passed 29 tests in 0.71s. After the import
correction, the coordinator independently checked the exact source against its
real moved Roll/State6 imports: 29 passed in 0.66s. On the actual helper branch,
30 tests passed in 0.61s including a meaningful re-export identity, unchanged
legacy model dump and actual shared Roll reuse probe. Source review accepted
strict nested Roll and contiguous history derived from real preparation.

The historical candidate-v3 freeze pins `district_state.py`. Its exact alias
change requires a new recorded release preserving all nine earlier releases and
the original frozen hashes; neither the historical freeze nor predecessor
release may be overwritten. The coordinator separately produced/reviewed and
exclusively reserved the new
[BM29b release](candidate-contract-v3-bm29b-release.json), SHA256
`4dd202f713a204094f33e410a956584c285337b1062257c6e4607d315448821a`.
The worker copied those unchanged bytes; the real release checker passed with
all nine predecessor paths and only the original frozen `district_state.py` hash
added.
The initial run exposed two historical tests that passed a fixed BM18 release
when certifying the current tree. Separate reproduction failed exactly at that
unreleased alias path. The coordinator read both callers and exclusively
authorized changing only their current-tree release selection to the same latest
v3 release lookup as root Verify. All BM17/BM18 predecessor, delta,
shrunken-release and frozen-v1 assertions remain unchanged, as do all historical
freeze/release bytes. The corrected two tests plus all state probes passed
**32 in 1.76s**. The already-failed initial run was stopped; the corrected full
root run passed: **1967 backend tests, 3 skipped in 698.47s** and all reviewed
text, schema, asset/894 image decoding, fixture/inventory, historical freeze with
the actual ten-path release, capability/C2/config, fresh route types, strict
TypeScript, zero-warning lint and frontend assertion checks. No frontend or
player-visible change is included in this step. Local packet review checked
**10 allowlisted files, 3 real links, 0 anchors**, no trailing whitespace and
`git diff --check` passed. The final exact pushed-SHA Verify conclusion will be
reported in the worker handoff and execution ledger; local success alone does
not certify hosted CI or the remaining contextual/runtime gates.

Exact writes: new `engine-backend/adventure/botanical_state.py`, new
`district_record_base.py`, only the reviewed Model/Roll alias move in
`district_state.py`, new `tests/test_bm29b_state.py`, this evidence and unique
prompt/learning and the exact new release JSON above; additionally, only the
reviewed current-tree release caller selection in `tests/test_bm17_upgrade.py`
and `tests/test_bm18_exploration_healing.py`. Non-attack consumers remain
ignored scratch until
actual State6, composed definition tables, server operation transaction ID and
source-correct Rope price/weight are released.

This work includes material from the System Reference Document 5.2 (“SRD 5.2”) by Wizards of the Coast LLC, available at https://www.dndbeyond.com/srd. The SRD 5.2 is licensed under the Creative Commons Attribution 4.0 International License, available at https://creativecommons.org/licenses/by/4.0/legalcode.

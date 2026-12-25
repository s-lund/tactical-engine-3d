# BM30a candidate7 runtime preparation

Author and reviewer: Codex worker `/root/g2_v3_contract_review`, explicit separate
same-agent implementation/review passes. This is evaluator/runtime preparation,
not a source-only generation context, fresh import, admission certificate or
earned/visual journey.

Base: `7f91cb57dd1edd57ce41ead30560ba518e9ef83b`, exact-head
[Verify37145244855 SUCCESS](https://github.com/s-lund/tactical-engine/actions/runs/37145244855).
Own branch: `codex/blackmarsh-v7-runtime-preparation`. Own isolated worktree:
`tmp/blackmarsh-parallel/v7-runtime-preparation`.

## Reviewed scope and source anchors

The four [BM24 decisions](BM24_RECONCILIATION.md#accepted-decisions) remain:
botanical dwellings 0814; Champion/Draconic/Life/Thief first; continuing full route
earns level five; connected optional arcs. The [parallel plan](PARALLEL_PLAN.md)
retains G2 through G5. Historical contracts/catalogs/freezes/retained raw trials
are read-only. No withheld botanical expectation/oracle is read by this worker.

The accepted [candidate7 proposal](BM30A_PROCEDURE_V3_REVIEW.md) and
[direct contract implementation](BM30A_V7_IMPLEMENTATION_EVIDENCE.md) own shape
and static policy. Source anchors remain the reviewed G1
[BOTANICAL_CONTRACTS.md](BOTANICAL_CONTRACTS.md): Hero-scoped operations and
shared authored attack-action round (lines 140–197), durable State6 (216–256),
herbarium peaceful isolation (279–285), persistent actor-outcome hazard
(317–320), and exclusive Safe Access variants (329–340).
[BOTANICAL.md](BOTANICAL.md) lines 165–190 require the actual 20-round check,
same encounter on failure, alert on attack/cabinet noise, and cabinet damage
settled through the actual shared Attack action.

Rules reused, not replaced: SRD 5.2 Playing the Game → D20 Tests / Ability Checks
page 6; Fighter → Tactical Mind page 48; Giant Spider pages 350–351,
`rules/SRD_CC_v5.2.pdf`. The consumer calls existing `roll_check`, `elapse` and
native arena construction. No independent dice formulas, geometry adaptation,
monster substitution or new asset/prose is supplied.

## Tracked deliverables

- [district_v7_operations.py](../../../engine-backend/adventure/district_v7_operations.py):
  `DistrictV7OperationsMixin`, placed before the unchanged interpreter in MRO.
- [test_bm30a_v7_runtime_consumers.py](../../../engine-backend/tests/test_bm30a_v7_runtime_consumers.py):
  synthetic actual-input/session preparation probes. Its explicitly approved
  test-scoped `Package.of` adapter validates/copies actual `Candidate7`, delegates
  unchanged versions and preserves all actual fields/effects/predicates.
- This delivery record, [prompt](../../../prompts/2026-10-03-blackmarsh-v7-runtime-preparation.md)
  and [learning](../../../learnings/2026-10-03-blackmarsh-v7-runtime-mixin-dispatch.md).

No tracked edits to composition, DistrictSession, campaign state, registry,
storage, verify script, source/text catalogs, frontend, PLAN or execution ledger.

## Actual execution and ownership

`execute` handles only actual `EncounterCheck`; unrelated actions delegate to
the ordinary session unchanged. Confirmation and selected eligible hero are
required. The normal `_guard` checks prerequisites, location, attempt and once
policy on every initial execution and every normal Use/Skip replay. The consumer
also proves its actual own local encounter/definition, unresolved outcome,
unclaimed event and false latch before the roll. Dark checks require actual
carried fuel for the entire authored interval.

The existing optional-check transaction copies Work/state/RNG. AwaitCheck
publishes no attempt, time, spend, reward or arena. The existing signature
resolver replays against that same baseline and spends Tactical Mind only under
its actual rule. Refresh, cancelled decisions, stale revisions and duplicate
answers cannot roll/spend twice.

After the one actual roll settles, real `elapse` charges the declared duration
once. Before publishing either outcome, selected hero/party eligibility, local
encounter, unresolved state, reward availability and false latch are checked
again. Full-duration light is a pre-interval resource proof: exactly sufficient
fuel may expire at completion, without demanding a second whole interval.
Isolated negative injections after actual `elapse` verify transactional refusal;
they are not source route evidence.

Success solely sets that encounter peaceful and calls the existing `_reward`
primitive; actor outcomes remain untouched, including dead/unconscious/departed.
Failure has no authored StartEncounter/effects. The consumer retains the normal
pre-trigger quiet checkpoint and starts the native encounter after elapsed time.
The real arena owns deployment, party resources, monster blocks and subsequent
combat. Interrupted-combat recovery follows the existing policy: it restores
that checkpoint and RNG, including the pre-trigger attempt/time/latch/resources;
it is an explicit rewind, not an extra attempt charged to the completed action.

The common `_start_encounter` hook validates the actual v7 owner, own initially
false unique latch, unresolved encounter and real permitted location. It builds
the actual arena first, then latches the flag in the same transaction. Ordinary
confirmed starts and the shared object-noise entry seam therefore use identical
latching. Authored SetFlag writes to either true or false are refused at runtime
preflight as well as static validation. A real arena refusing a dead enemy
discards the speculative roll/time/attempt/latch together.

The new own-quest all-null milestone needs no payout/state-model change. Actual
transactions pay once across variants while preserving active, failed, completed
and abandoned owner statuses. XP division/remainder, gp distribution, raw JSON
roundtrip and durable resume use unchanged primitives. Terminal delivery still
requires its actual carried source, atomic consumption and nonterminal owner
transition. No active-survey-only gate or new quest is added.

## Ignored shared review packet

All proposed shared hooks and actual-API snapshot tests remain under the own
ignored `tmp/v7-runtime-v1/` directory, excluded from any generation packet:

- `stage_packet.py`: deterministic two-file shadow builder from this exact base.
- `shared-hooks.patch`: proposed actual `composition_current.py` and `district.py`
  changes only. Schema7 dispatch calls direct v7 validation on actual copied IR;
  `v5_import_issues` includes version7 for actual ordinary-fact/transitive-site
  enforcement. All old branches/dependency objects remain unchanged.
- `staged/adventure/`: precise shared module snapshot. The unchanged interpreter
  is retained as `_DistrictSessionBase`; public
  `DistrictSession(DistrictV7OperationsMixin, _DistrictSessionBase)` gives the
  new hooks precedence. A plain base-class addition is insufficient because the
  existing class defines its own execute/start/guard/preflight methods.
  The new module lazily imports its needed district helpers, so both direct
  module-first and district-first imports work without a circular import.
- `test_actual_api.py`, `run_staged.py`, `pins.json`, `staged-api.log`: genuine
  opening@1, undercastle@3, lowerworks@1 composition, proven/unproven transitive
  imports, normal campaign endpoints/projection, SessionMiddleware idempotence,
  real optional checks, own milestone, named pending-save/load and fresh-process
  deterministic replay. Synthetic diagnostic party/IR/RNG is explicitly labelled.

The snapshot uses the actual existing player projection/presentation fallback;
it does not install a dummy API, replace a validator, filter errors, neutralize
predicates/effects or convert Candidate7 to a historical Candidate. The proposed
shared hook must be reviewed/reproduced by Root on its actual integrated tree.
Current tracked production still has no version7 dispatch.

## Verification and remaining gates

Final focused preparation suite: **31 passed in 4.82s**, after the lazy-import
correction. Staged exact actual-API snapshot: **6 passed in 20.25s**, including
both fresh-process import orders. Affected existing district/campaign/botanical
regressions plus the new probes: **147 passed in 95.28s**, before the subsequent
lazy-import-only correction. Final full root `scripts/verify.py` passed on the
approved implementation: **3121 passed, 3 skipped in 943.01s** for the backend,
followed by all root source/freeze/schema/text/asset checks and frontend route
types, TypeScript, zero-warning lint and assertions. The own ignored log is
`tmp/v7-runtime-v1/fullverify-final.log`.

`campaign_state.py` remains unchanged: actual check attempts inherit SkillCheck
enumeration, milestone ownership/claims/statuses and latch fields roundtrip
through existing complete State6 snapshots. No actual roundtrip failure justifies
a campaign-state change.

Cabinet damage itself remains held. This base lacks the source-required shared
authored attack-round consumer. G1 lines 171–197 expressly require real Action /
Extra Attack accounting and forbid an ad-hoc world attack counter. The tracked
object-noise probe exercises only its actual metadata and common post-round
encounter-start seam: it does not strike, damage/open/collect a cabinet or certify
the absent owner. Measured flight, retained Web and quiet presentation remain
outside this worker's allowlist.

Root owns shared hooks, actual admission/operation installation, additional
runtime consumers, independent source acceptance, reviewed writing supplement,
next frozen procedure plus five fresh-context initial trials, and subsequent
earned/restart/normal-UI/visual/publication integration gates. No fresh generator
receives this evaluator evidence or earlier rejection history.

Publication uses only the five tracked deliverables listed above. The final
handoff records the scoped commit, pushed branch and exact-head hosted Verify
result/URL; a previous commit's green run does not certify this preparation.

This work includes material from the System Reference Document 5.2 (“SRD 5.2”) by Wizards of the Coast LLC, available at https://www.dndbeyond.com/srd. The SRD 5.2 is licensed under the Creative Commons Attribution 4.0 International License, available at https://creativecommons.org/licenses/by/4.0/legalcode.

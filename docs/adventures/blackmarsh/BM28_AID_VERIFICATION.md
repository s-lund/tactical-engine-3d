# BM28 — typed Aid source preparation

Author: BM25q sub-agent, 3 October 2026. Separate source/code reviewer: root.
Root reviewed the source and released the typed contract and HP transition
interpretation before implementation. Root then separately accepted the actual
source/code packet for bounded helper publication. Exclusive
files are `srd/c5_aid.py`, `tests/test_bm28_aid_sources.py`, this evidence and a
unique prompt. No Unit/schema, shared timer/resources, UI, source data or oracle
edits are authorized in this packet. Real application and expiry remain root-owned.

## Named source and contract before code

Read Aid p107, Combining Spell Effects p106, and Hit Point Maximum of 0 p17
directly from the pinned
[rules/SRD_CC_v5.2.pdf](../../../rules/SRD_CC_v5.2.pdf), SHA-256
`cf18e1f88a360646940b6fada63fd1bd04c1c02581ca668a9115c2f4577bf8aa`.
Source changes apply only to the retained Aid source/planning interface;
existing actual cast target/range/component/slot/action admission is shared.

| Property | Rule / bounded consumer requirement | Owner/source |
| --- | --- | --- |
| Casting | Level2 Abjuration; Action;30ft;V/S/M white cloth;up to3 creatures;8hours;no concentration | actual root cast admission; Aid107 `pdf` |
| Benefit | Current and maximum HP increase5, plus5 per slot above2, for the duration | pure projection + root application; Aid107 `pdf` |
| Overlap | Same spell never stacks; strongest active benefit wins, most recent equal benefit wins; retain other unexpired castings | pure typed ledger; Combining106 `pdf` |
| Ownership | Per-recipient stable server serial, actual caster ID; imported legacy owner is explicitly unknown | root-proposed carrier `common-sense`; no invented actor |
| Storage | Existing `Unit.spell_modifiers['aid_sources']`; closed `next_serial`/typed `sources` JSON; distinct from overwritten Metamagic `'aid'` record | root-reviewed adaptation `common-sense`; no new Unit key |
| Import | Legacy bonus and timer import logically once with explicit legacy provenance, no guessed caster; active mirror must agree with retained ledger | pure validation/import; root shared compatibility owner |
| Timing | Independently decrement every source, remove expired ones, preserve older weaker/equal sources and monotonic serial; no time increment in helper | pure planning; root combat/campaign/rest clock owner |
| HP transition | Aggregate active-bonus delta changes both current/max; same-rank renewal adds no HP, weaker resumption grants no fresh healing; clamp losses at0 | Aid107/Combining106 `pdf`, interpretation explicitly reviewed by root |
| Death/status | No revival; a dead recipient or existing maximum0 refuses new casts; projected current/max0, death provenance, zero-HP/recovery conditions, drops and timers handled once by shared consumers | Hit Point Maximum of0 p17 `pdf`; root existing dying/provenance owner; no helper mutation |
| Defenses/materials | No damage/attack/save/crit/typed resistance/projectile/healing-dice or material spending in ledger helpers | n/a; shared original ability pipeline retained |
| Atomicity | Refuse corrupt closed source bags before any state/resource mutation; return a plan, never mutate Unit/input ledger | strict Pydantic/backend source authority |
| Acceptance | Actual multi-caster overlap, stronger expiry/resumed weaker, same-rank renewal, true named/current/precombat restart, ordinary UI and earned tools remain separate | user execution/acceptance; no pure-helper completion claim |

## Released typed signatures

Closed Pydantic `AidSource`: positive integer `serial`, actual nonblank
`caster_id` or explicit `None` for `legacy_import`, closed provenance,
strict `effective_rank`/`bonus` exact source relation, positive `remaining_rounds`.
`AidLedger`: positive monotonic `next_serial`, unique source serials below it,
and immutable/deep-copied typed source collection. `AidPlan` carries new ledger,
old/new effective bonus, HP/max projections and whether the new source can
benefit during the remaining overlap envelope.

- `read_aid(unit: Unit) -> AidLedger`: validate the exact carrier or logically
  import the legacy bonus/timer without writing or inventing an owner.
- `plan_aid_cast(unit: Unit, *, caster_id: str, effective_rank: int,
  duration_rounds: int) -> AidPlan`: validate before planning one new stable
  source; a dead recipient cannot be revived by this cast.
- `plan_aid_elapsed(unit: Unit, *, elapsed_rounds: int) -> AidPlan`: derive
  expiration/projection only; the actual elapsed time is supplied by the root
  clock consumer, including rest and campaign simulation.

Before code, root reviewed negative current-HP expiry semantics,
maximum0 treatment and the exact current mirror/carrier application signature.
The coordinator released implementation after completing that source/contract review.
Current mirrors are the winning bonus and winning source's remaining duration;
inactive mirrors may be absent or strict integer0. Carrier sources are a JSON
array of closed objects. A present carrier never reimports legacy mirrors.
Guaranteed-no-effect batch refusal and actual spend are shared;
benefit analysis must consider all remaining source durations, not only the
current winning bonus.

## Prepared helper and focused verification

The closed frozen Pydantic source/ledger/plan uses immutable source tuples and
positive monotonic serials. The formula accepts source slot ranks2–9 without
granting any new cast capacity or catalog entries; current actual consumers are
bounded to represented slots. One source with bonus at least the candidate's
bonus covers that candidate for its remaining duration. The maximum of all such
durations decides whether a new cast can help later, including weaker casts
that outlast stronger ones. The helper returns a source plan even when that
recipient has no future benefit; root decides the actual batch refusal/spend.

Author focused checks in a unique actual-source copy: **103 passed in 0.65 s**.
No mocked GameSession, fake damage/application hook or external data was used.
Checks cover exact formula/current HP and maximum deltas, both expiry orders,
latest-equal winner and older-equal resumption without healing, full future
benefit envelopes, independently elapsed durations, unknown legacy ownership,
source/serial preservation through JSON roundtrip, strict closed carrier/mirror
corruption refusals, deep immutability, input/resource/status preservation,
maximum0/current0 plans and existing maximum0/dead cast refusal. The test-only
projection fixture builds a subsequent Unit input; it is not a live application
or true saved-process restart consumer.

Input source came from tracked backend files at worker commit
`4ca21c489dd7faf369e3ae19776b4a107307dfb2`, which contains the accepted foundation.
Own Aid code/tests were overlaid only in ignored named scratch. The earlier
93-test freeze was retained; the second named refinement passed 103 checks.
Root independently read the complete source and meaningful tests against the
named PDF, then copied the exact two code/test pins into its retained 325-file
actual source packet. Independent result: **103 passed in 0.68 s**. Root packet
manifest SHA-256:
`07f19f72dcee7b50d7e237bad1a90d37ee8a817513d1e7a03597d91622afc4af`.
The separate reviewer accepted closed carrier/mirrors, retained overlap,
future benefit, current/max deltas and no mutation. This is actual root review;
the author did not claim independent self-review.

| Root-reviewed file | SHA-256 |
| --- | --- |
| `engine-backend/srd/c5_aid.py` | `774b57e213f621fdfa8cc8238f1f4daa6c930623e452abe545c76833887dd4dc` |
| `engine-backend/tests/test_bm28_aid_sources.py` | `eb17f32aab151f3bb7dce6e7ca6b1ba49144308c41dfe419d069047b19ce1806` |

Focused verification on the actual publication branch: **103 passed in 0.62 s**.

Publication was released on `codex/blackmarsh-bm28-aid` from exact-green worker
base `4ca21c489dd7faf369e3ae19776b4a107307dfb2` (Sorcerer helper Verify
[37111529799](https://github.com/s-lund/tactical-engine/actions/runs/37111529799)).
Only the new Aid module/test and this unique evidence/prompt belong to the step.
Full local `scripts/verify.py` completed successfully without `--browser`:
**2,055 passed, 3 skipped in 949.89 s**, with every static check passing,
including TypeScript, zero-warning lint, frontend assertions, source/authoring
freezes, schemas, text, assets and capability inventories. The root verifier
used isolated data/scratch. Four-file/pin/link/whitespace checks passed, and all
16 retained BM23 original/copy hashes still matched. Browser/visual work belongs
to the sole visual operator and is not a helper-only acceptance claim.

At commit, exact hosted Verify remains pending and must be reported in the
worker handoff before this bounded step is released as green. A green base
does not certify the new revision. No actual timer/persistence/visual/earned gate
is claimed. The earlier shared caster packet
explicitly preserves its Aid overlap limitation until this separately reviewed
interface and real consumers are integrated and accepted.

## Precise shared integration needs

Root must validate all target plans before spending, refuse a batch with no
future benefit, then apply each accepted plan atomically. Copy the ledger as
`model_dump(mode='json')`, apply its HP/current maximum and winning bonus/timer
mirrors, and retain unrelated `spell_modifiers['aid']` Metamagic state. This
application is a required consumer, not implemented by this helper.

Combat, campaign and rest clocks must supply actual elapsed integer rounds to
every retained source. Generic single-Aid timer expiry must not independently
subtract the bonus or discard nonwinning sources. Current0 must trigger the
existing zero-HP consumer once; maximum0 must trigger actual death/provenance
once. A positive current-HP increase needs existing recovery cleanup without
an invented revival, action refresh or lost unrelated status/drop/drain state.
Caster disappearance or death does not remove this nonconcentration spell.

Current/precombat/named save durability and subprocess restart, true legacy
import with immutable originals/refusal, real multi-caster ordinary controls,
visual inspection and earned-player acceptance remain separate required gates.

This work includes material from the System Reference Document 5.2 (“SRD 5.2”) by Wizards of the Coast LLC, available at https://www.dndbeyond.com/srd. The SRD 5.2 is licensed under the Creative Commons Attribution 4.0 International License, available at https://creativecommons.org/licenses/by/4.0/legalcode.

# BM28-L — prepared Life spell helpers

Author: BM25q/BM28-L sub-agent, 3 October 2026. Isolated publication on
`codex/blackmarsh-bm28-l` from exact-green foundation
`9fec2417a29a27d7e6198f67af802362ebceb655`, separate from Fighter, Rogue and CS.
Root separately accepted the actual source, code, tests and checklist, and ran
the exact two helper/test pins: **79 passed in 0.95 seconds**. These helpers do not implement an actual cast, corpse picker,
personal diamond consumption or spirit consent journey.

## Source and contract

Read [the pinned PDF](../../../rules/SRD_CC_v5.2.pdf): Mass Healing Word p148,
Revivify p159, Life Domain: Disciple of Life p39, Dead p180, Components p105–106,
Healing and Hit Point Maximum of 0 p17. Pin SHA-256 is
`cf18e1f88a360646940b6fada63fd1bd04c1c02581ca668a9115c2f4577bf8aa`.
Read [G0-L](C5_L5_CONTRACTS.md#new-spell-contracts),
[slot/material/time hooks](C5_L5_INTERFACES.md#slot-material-time-and-spell-hooks),
[ownership](PARALLEL_PLAN.md#file-ownership-and-integration),
[PLAN](../../../PLAN.md) and the full
[ability-creation](../../../.agents/skills/ability-creation/SKILL.md)
property/batch workflow before code.

Coordinator approved additive **G0-L v2** on 3 October: `revivify_reason`
receives an explicit strict checked `body_eligible: bool` from the server-only
attempt's actual corpse consumer, never a client declaration or guessed Unit
metadata. Unknown body eligibility refuses before spending. Eligible means
adequate for life; missing nonessential parts are not restored and do not
automatically forbid revival. No new schema-five body field is authorized.
Coordinator separately confirmed unknown death cause, absent/unknown/future or
overdue timestamp refuses. Only known `combat` or `hp_max_zero` provenance can
pass; the latter still requires a current maximum above zero. The coordinator
released the concrete [G0-L v2 interface](C5_LIFE_INTERFACES_V2.md) before this
publication. Its root-authored file was copied without edits, SHA-256
`8fac701f9790e43abc0b627105dc83eeef0d99884027c66268134f74c7b54bc0`.
The older planning-base links retain v1; the concrete additive v2 governs the
body-eligibility signature and unknown-provenance refusal.

Two existing source gaps remain explicit: Dead p180 reduces already-present
Exhaustion by one and ends attunements. The current engine represents neither
Exhaustion levels nor attunements. These helpers add no invented zero-valued
fields or claim a complete revival simulator. All represented ongoing
conditions/source payloads, reduced maximum, Prone and dropped gear are retained.
The source-specific revival return is exactly 1 HP; Disciple's healing bonus is
not added, as separately accepted in G0-L.

The four accepted BM24 decisions remain fixed. Source rules do not turn party
currency, another hero's diamond, stash text or proficiency into the caster's
actual personal accessible diamond. No botanical oracle is a worker input.

## Batch and pure interfaces

| Slice | Contract / pure helper | Actual access and consumer | Art / runtime / acceptance |
| --- | --- | --- | --- |
| Mass Healing Word | G0-L v1 unchanged; actual common Dice roll/effective rank/qualifying Disciple prepared | Life always-prepared metadata is reviewed; catalog, actual up-to-six chosen cast, current-max caps and correct paid slot consumer pending | Dedicated icon/per-recipient impact, ordinary cast/Skip/refusal/earned use pending |
| Revivify | G0-L v2; strict fact refusal and exact return-state cleanup prepared | Actual retained corpse/body/death-clock/material/consent/atomic paid slot+item transaction pending | Dedicated icon/corpse picker/Accept-Refuse/revival impact, save/restart/earned use pending |

Owned files are new `srd/c5_life_spells.py`, unique
`tests/test_bm28_life_spells.py`, this document and its unique prompt. The fifth
publication file is the coordinator-authored v2 contract, copied by explicit
permission without edits. No shared
models, inventory, clock, catalog, resolver, UI, services or saved data are edited.
No slot/material is spent by these helpers. No spell or access is granted.

`mass_word_healing(caster, *, effective_rank, dice)` rolls one common
`(2 + effective_rank - 3)d4`, adds the real represented casting modifier and,
for the canonical qualifying Life Cleric, `2 + effective_rank` Disciple. Strict
integer effective rank below three refuses before rolling. The returned common
nonnegative healing is capped separately against every recipient's **current**
maximum by the shared consumer. It does not recheck a paid last slot or mutate
the caster/targets. Higher arithmetic is metadata, no higher progression grant.

`revivify_reason(caster, target, *, now_round, personal_diamond, willing,
body_eligible)` refuses invalid clock/bools, wrong canonical accepted build or
actual preparation, inability to take the Action, missing represented L3 slot,
living target, old-age/unknown cause, unknown/future/>10-round timestamp,
nonpositive current maximum, inadequate/unknown body, missing checked personal
diamond or known spirit refusal. The actual target/caster Unit is unchanged.
Canonical explicit kit overrides sprite; empty-kit behavior follows the existing
classifier. Ordinary shared cast rules still own silence/Rage/form restrictions,
turn/economy, target path and legal paid/effective slot context. Only the accepted
Life build is admitted by this bounded helper, not every source-listed class.

`revive(target)` is the return-state mutation called only inside the shared
already-validated atomic transaction. It guards actual dead/current positive
maximum, sets 1 HP/dead false, clears the old death provenance and uses existing
`recover_consciousness` to clear death saves/Stable/recovery and only the zero-HP
source/downed state. Separate magical sleep may keep the revived creature
Unconscious at 1 HP. Ongoing Chill Touch remains represented; revival's fixed
return state grants no subsequent healing permission. Prone, dropped obligations,
drain, slots/uses/Hit Dice/temp HP and other effects survive. A duplicate return
or invalid maximum refuses without mutation. No initiative/action refresh occurs.

## Completed property checklist

Every property is filled; `n/a` identifies a source-inapplicable value. Source
tags distinguish named rules, accepted player/material scope and engine mapping.

| Property | Mass Healing Word | Revivify | Source |
| --- | --- | --- | --- |
| Name / section / kind / spell rank | Mass Healing Word; p148; level-3 Abjuration spell | Revivify; p159; level-3 Necromancy spell | `pdf`, named pin |
| Id / label / class list / access | `mass_healing_word`; Mass Healing Word; Bard/Cleric source list, accepted Life Cleric 5 always prepared | `revivify`; Revivify; Cleric/Druid/Paladin/Ranger source list, accepted Life Cleric 5 always prepared | name/list/grant `pdf` Life p39; ids `common-sense`; bounded quartet `user` BM24 |
| Reuse key | New dedicated icon; existing cast/heal impacts per recipient | New dedicated icon/revival impact, no generic heal cast substitute | `common-sense` G0 art |
| Cost / paid slot / consumption / rest | Bonus Action, actual paid rank 3; slot once after entire legal confirmation; slot-limited, no separate rest use | Action, actual paid rank 3 and consumed personal accessible 300+GP diamond; item+slot+return atomic after consent; slot/material-limited | economy/material `pdf`; personal item `user` BM24; atomic/guaranteed-no-op refusal `common-sense` G0 |
| Concentration / duration / ritual / components | No concentration; instantaneous; nonritual; V | No concentration; instantaneous; nonritual; V/S/M consumed diamond 300+GP, no focus/currency substitute | `pdf`; existing general component limitation retained `user` |
| Shape / origin / range / radius-length | Up to six chosen creatures within 60 ft/12 squares of caster; n/a radius/length | Touch one actual retained dead body within 5 ft/one square; n/a radius/length | `pdf`; grid/retained identity `common-sense` |
| LOS / line of effect / target sides / max | Seeing required, total-cover/path consumers; permitted creatures including self/allies/enemies, maximum six distinct recipients | Actual touch clear path/body identity, no ordinary living target filter; one creature | `pdf`; corpse/path consumer `common-sense` |
| Preview / cancel | Backend selected recipients/max lists, confirm once; invalid/duplicate/>6/all-full/all-blocked/dead-only refuses no spend; mixed real benefit permits zero on unaffected recipients | Backend legal corpse list and stable attempt-specific spirit Accept/Refuse; Cancel/refusal/invalid unknown requirements no spend | `common-sense` existing hybrid/decision policy; spirit refusal `pdf` Dead |
| Resolve / save / DC / success / critical | Auto common healing; n/a save/DC/success/critical | Auto revival after actual consent; n/a save/DC/critical | `pdf` |
| Dice / type / upcast | 2d4+casting modifier; +1d4 per effective rank above3; qualifying Disciple +2+effective rank per healed creature; no damage type | No damage/dice/upcast; exactly1 HP, no Disciple addition | `pdf`; fixed revival interpretation separately reviewed G0-L |
| Heal cap / temp HP | Current maximum cap, reduced maximum retained; no temp HP | Exactly1 fits current positive maximum; no maximum restoration or temp HP grant | `pdf` Healing/maximum0; fixed-state guard `common-sense` |
| Conditions / forced move / terrain | Living downed may recover zero-HP consciousness; unrelated sleep/curses remain; no cure/forced move/terrain | Clear actual death/zeroHP/counters, retain Prone/drops and ongoing effects; no missing-part restoration/forced move/terrain | `pdf` Dead/return state; represented cleanup `common-sense` |
| Defense / cover / full / wrong cure | No damage defenses; healing block/full target zero; mixed targets allowed; sight/total cover apply; no cure | No damage defenses or ordinary healing cap/blocked-target filter; current maximum0, known old age or inadequate body refuses; no cure | `pdf`; hybrid/body safeguards `common-sense` |
| Downed / dead | Living at0 may heal; dead cannot regain HP without revival | Living/downed but alive refuses; actual dead within ten campaign rounds only; old unknown death stays unknown on load | `pdf` Dead/Revivify; clock/provenance mapping `common-sense` G0-L v2 |
| Partial / overlap / own area | Chosen partial benefit spends once, one common roll/no separate target rerolls; no area overlap; self legal | One corpse/attempt; no area/overlap; no duplicate item/slot/return on retry | `pdf`; common roll/atomicity `common-sense` G0 |
| Ally / enemy / scenery / empty / footprint | Permitted living creatures, not scenery/empty; full footprint one recipient | Actual retained creature body, not arbitrary scenery/empty; full footprint one body | `pdf`; backend creature/body transport `common-sense` |
| Ranged melee / existing concentration | No attack, no ranged-melee disadvantage; no new concentration replacing existing effect | No attack, no ranged-melee disadvantage; no new concentration | `pdf` |
| Adventure tags / AI | Tags imply no injuries/cures/access; no new automatic AI casts | Tags do not prove recent death/body/diamond/consent; no new NPC willingness or AI casts | `common-sense` bounded scope |
| Icon / travel / impact / persist / pose | Dedicated icon pending; existing cast pose/heal impact each selected creature; n/a travel/persist, instant healing | Dedicated icon/picker/revival impact pending; cast pose; n/a travel/persist, instant return | `common-sense` G0 |
| Demo / REST / durable state | No new demo/protocol/state here; owned slot/resource consumers shared | No new demo/protocol/durable body/consent field here; actual BM26a death fields retained through named save/load | `common-sense` ownership/schema closure |

## Precise shared integration requests

Audit date 3 October 2026, accepted planning-base locators; reread on integration.

1. Register both actual spell definitions/access consumers deliberately. Current
   BM26a `spell_access.grant_selection:174` filters always-prepared grants through
   executable `ABILITIES`; metadata alone cannot produce a live control before
   catalog registration. Keep Life's two grants outside nine ordinary prepared
   spells; retain lower picks/slots and do not fabricate a whole spell catalog.
   Passive or enabled controls alone do not prove actual gameplay.
2. Mass Word uses a real up-to-six selection/confirmation path. Existing
   `_cast` (`game.py:2747`) sends generic `multi_confirm` through `_cast_bless`;
   adding that flag alone does not implement multi-target healing. Reuse backend
   stable selected ids but validate unique count, current sight/range/path, live
   targets and at least one real beneficiary atomically. All-full/heal-blocked
   guaranteed-no-op refuses before Bonus/slot; mixed recipients receive zero
   where full/blocked, living0 can recover, dead cannot. Call the common roll
   once, cap separately at current drained maximum, log real healed amounts,
   remove only zero-HP state and preserve unrelated sleep. Dedicated impact
   sequence must not apply healing a second time during playback.
3. Shared `_spend_cast:2930` currently charges every rank>=2 against L2 at `:2983`.
   Implement the reviewed paid/effective slot context for actual L3 consumers;
   Bonus/Action and paid slot once, effective rank for dice/Disciple/detail.
   Preserve the slot-spell-per-turn limit/Metamagic validation and lower-spell
   contracts. Do not make the MHW count recheck a last slot already paid. Actual
   cast enablement/target projection/admission must use the same reviewed context.
4. Current `srd.abilities.legal_targets:1308` unconditionally excludes dead
   targets at `:1333`. Revivify needs a deliberate separate actual corpse/body
   projection, preserving durable id/state even when combat removes a dead arena
   unit. Validate touch path/range and known body adequate for life from the
   corpse owner, never client flags, sprite/condition guesses or text tags.
   Explicit known nonessential losses are not restored and do not automatically
   make that checked body inadequate. No new schema5 body payload; if new durable
   body simulation is required, stop for schema/version review rather than
   hiding it in arbitrary status dictionaries.
5. Fill the reviewed death provenance at the first actual alive→dead transition
   through shared `_record_death`, once. Existing `srd.dying` deaths (`:30`, `:50`,
   `:52`, `:89`) and `srd.drain:41` plus every other actual combat/death path need
   authoritative campaign-relative stamping. Actual now is campaign origin plus
   existing arena round progress, not wall time or a client value. Existing
   `DistrictSession.combat` settlement already ticks round delta/final partial
   round; avoid double ticking. Refresh/settle/old named load cannot move a death
   timestamp or turn unknown legacy cause/time into current supported provenance.
   Test current/precombat named saves, actual process restart, 0/9/10/11-round
   boundaries, zero-maximum death, unknown/future and old-age refusal.
6. Inventory owner proves the caster's accessible physical diamond item worth
   >=300GP and quantity once, using actual personal-material service. Party gold,
   another hero/stash's gem, component pouch/focus or tool proficiency is not
   that item. No mutation on targeting, Cancel/refusal/stale choice/invalid body
   or timestamp. On legal confirmation, paid slot + exactly one item + revival
   occur in the same campaign transaction, with rollback and idempotent retry;
   no subtract-gold substitute or double consumption after replay/restart.
7. Dead p180 requires an attempt-specific spirit choice that knows the caster.
   Use actual backend `revivify_consent` pending Accept/Refuse owned by the
   appropriate controller; unknown NPC willingness cannot be fabricated.
   Preserve attempt/caster/body/item identities and original eligible facts,
   revalidate current clock/target/body/material/slot/Action on Accept, forbid
   unrelated actions while pending, and refuse stale/duplicate/Refuse/Cancel
   before spending. `revive` then commits only the fixed return state once.
   Never reuse a previous attempt's consent or store durable universal consent.
   Do not call generic `_stand_up:3241` branches that refresh side-turn resources:
   revival grants no new turn/movement/Action/Bonus/Reaction and no Disciple HP.
8. Ordinary exploration healing (`district_healing:89`) currently supports only
   rank-one Cure Wounds/Healing Word and shared potions with a one-round time
   adaptation. Preserve that accepted behavior; new Life consumers need deliberate
   MHW chosen recipients/L3 spend and Revivify personal item/dead-body/consent
   transactions, with one existing clock and true death deadline. Sole visualizer
   owner provides dedicated icons, corpse and allocation controls and reads
   ordinary-player screenshots for mixed heal/downed, Accept/Refuse, consumed
   personal gem, retained Prone/drops and exact1HP. Runtime, persistence/restart
   and earned player acceptance are required separately from helper CI.

## Verification and writing

Publication focused suite: **79 passed in 0.62 seconds**. Full root
`scripts/verify.py` exited zero: **1,999 passed, 3 skipped in 880.41 seconds**,
plus every reviewed-text/schema/asset/fixture/freeze/coverage/capability/adapter,
fresh Next types/strict TypeScript/zero-warning lint/frontend assertion check.
No browser or service scope was used. Root log:
`tmp/bm25q/bm28-l-publication-verify.log`, SHA-256
`509c7cb7ae0165ed53cf8b2d4c01402aad21d83accddf9beb07b250324ef6100`.
Local docs: 17 links, 6 anchors, zero failures; source/test pins unchanged.
Hosted Verify of this publication is pending. The accepted base has [exact successful Verify](https://github.com/s-lund/tactical-engine/actions/runs/37103142954).
Hash-only recheck confirmed all sixteen immutable root-source/preserved-copy
files unchanged; neither SQLite was operated. These helpers do not certify
the actual runtime or earned acceptance gates.

Copied the independently reviewed corrected BM26a foundation to unique ignored
Life scratch by its 1,022-file manifest/hash checks; no owner tree/data operated.
The two new source/test files were copied exactly. Final meaningful focused
suite: **79 passed in 0.66 seconds**. It uses real Unit, strict new slot/death
fields, canonical classifier, actual Dice/ScriptedRng and existing zero-HP
source cleanup. Tests cover common exact count/real casting modifier/effective
Disciple, last-slot post-pay arithmetic, invalid ranks before rolls, class-kit
overrides, actual access/action/personal slot, supported/unknown/old-age/future/
0–10–11-round provenance, current reduced maximum, strict checked booleans and
clock, mutated malformed stamps, no preview mutation, duplicate refusal, exact
return and real ongoing Sleep/Chill/Poison/Prone/dropped item/drain/resource
preservation. No helper tests claim item ownership, transaction rollback, actual
clock stamping, target geometry, consent UI or true process restart.

Reviewed source/test SHA-256:

| File | SHA-256 |
| --- | --- |
| `srd/c5_life_spells.py` | `13050837175d4a27e797e761790d0fa76e6cb172dca01c34c1a64f3a171f91e9` |
| `tests/test_bm28_life_spells.py` | `1b17113da916a02c98fde391c24c7edfeba0ed908c0075a65d45b552905df539` |

Applied [text-authoring](../../../.agents/skills/text-authoring/SKILL.md) and
[writing guide](../../../docs/writing/guide.md) to draft English refusal strings.
BM25q writing pass uses concrete spell/slot/death/material/body/spirit reasons;
separate same-agent editorial pass checked exact1HP, unknown provenance, no
currency substitution and no promise of missing-part restoration. No separate
writer/model is claimed. Root separately reviewed the actual helper/source and
full checklist, including the bounded refusal copy. Actual supported catalog/
consumer copy migration and HUD rendering remain pending. No new narrative clues/rewards.

This work includes material from the System Reference Document 5.2 (“SRD 5.2”) by Wizards of the Coast LLC, available at https://www.dndbeyond.com/srd. The SRD 5.2 is licensed under the Creative Commons Attribution 4.0 International License, available at https://creativecommons.org/licenses/by/4.0/legalcode.

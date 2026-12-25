# BM28 paid spell-slot turn rule

Status: Root reviewed/joined v2; the normal-source focused suite passed all 136
cases with zero skips and unchanged source pins. Root's combined full check and
visual verification remain. This document does not close C5 or a player journey.

## Source and contract

Read `rules/README.md` and extracted the actual pinned
`rules/SRD_CC_v5.2.pdf`, printed p105: Spellcasting → Casting Time →
One Spell with a Spell Slot per Turn. A caster can pay one spell slot to cast on
any one turn, including a reaction on another creature's turn. Sorcerer →
Metamagic Options → Quickened Spell, p67, separately restricts level-1+ casting,
including a cast that pays no slot. The two predicates cannot share a flag.

| Identity row | Contract | Source |
|---|---|---|
| SRD name and section | One Spell with a Spell Slot per Turn; Spellcasting, p105, `rules/SRD_CC_v5.2.pdf` | pdf |
| Machine ID | n/a: shared admission primitive, no new ability | common-sense |
| English label | n/a: existing ability labels are retained | common-sense |
| Kind, class list and spell level | n/a: applies to paid casts of existing spells at represented ranks 1–3 | pdf |
| Prepared/known/always-on | Always applies to each legal spell-slot casting | pdf |
| Reuse key | n/a: no new art or active control | common-sense |

| Economy row | Contract | Source |
|---|---|---|
| Action/Bonus/Reaction cost | Existing named spell cost; this primitive grants none | pdf |
| Slot level | Record actual paid rank, independently of Metamagic effective rank | pdf |
| Spend seam | Admission before rolls/costs; ledger recorded only when a casting debits its slot | pdf |
| Concentration | Existing named spell rules; no change | pdf |
| Duration | Current creature's actual turn; diagnostic side turns retain their existing turn adaptation | pdf / user |
| Uses/rest | n/a: turn restriction, never a portable/rest resource | pdf |
| Ritual | n/a: no new ritual consumer | common-sense |
| Components | Existing spell consumers; no new component waiver or cost | pdf |

| Targeting row | Contract | Source |
|---|---|---|
| Shape/range/radius/origin | n/a: shared admission, existing spells retain their geometry | common-sense |
| LOS/clear path and valid targets | Existing named spells retain their targeting | pdf |
| Friendly fire and target caps | Existing named spells retain their rules | pdf |
| Preview lists | Existing backend lists; ledger supplies enablement reason only | common-sense |
| Cancel/refusal | No paid-turn mutation, resource spend or RNG advance | common-sense |

| Resolution row | Contract | Source |
|---|---|---|
| Attack/save/contest/DC/ability/success/crit | n/a: admission restriction supplies no resolution roll | common-sense |
| Damage/type/upcast/heal cap/temp HP | Existing spell resolution unchanged; actual paid rank tracked | pdf |
| Forced movement/conditions/terrain/traits/cover | n/a: no new resolution effect | common-sense |

| Interaction | Outcome | Source |
|---|---|---|
| Overheal, wrong condition, invalid/downed/immune targets | Existing no-effect/target guards remain; refusals do not record a payment | common-sense |
| Partial area, ally/enemy/scenery/empty tile, multi-tile footprints, caster in area | Existing spell targeting remains; a legal paid cast records once | pdf |
| Ranged-in-melee, overlapping areas, adventure tags | Existing rules remain; no new geometry or condition mapping | pdf / common-sense |
| Concentration already active | Existing source replacement/retention remains | pdf |
| Enemy AI | Same paid ledger guards resolver spending; enemy authored cast policy unchanged | common-sense |
| Revivify then Mass Healing Word, or reverse | Second paid cast refused before HP/slot/diamond/RNG/Action/Bonus mutation | pdf |
| Free Hunter's Mark/Divine Smite | Do not record slot payment; still level-1+ for Quickened | pdf |
| Cantrip | Does not pay or consume the paid-turn allowance | pdf |
| Retained Spiritual Weapon/Flame Blade activation | Existing casting uses no new slot; not a new level-1+ cast | pdf |
| Font conversion | Debits a resource slot without casting; does not record a payment | pdf |
| Shield on own turn | Paid allowance applies; free leveled cast alone does not block it; Quickened's existing restriction still applies | pdf |
| Shield off turn | Record payment on the current actor's turn; next real turn clears it for all casters | pdf |

| Art/demonstration row | Contract | Source |
|---|---|---|
| Icon/travel/impact/persist/caster pose | n/a: no new active ability or effect; existing art remains | common-sense |
| Demo flag | n/a: focused tests use diagnostic actors through normal dispatch | common-sense |
| Visual | Root is sole visualizer owner; inspect existing ability's disabled reason after join | user |

## Implementation boundary

`game_spell_slot_turn.py` holds a strict Pydantic `SpellSlotTurn` ledger and the
shared actual-payment predicate. The GameSession owns it beside Attack budgets;
each caster ID maps to the slot rank actually paid on the current turn. The
ledger is transient and introduces no Unit field or save-schema migration.

Frozen shared-file proposals are under
`tmp/spell-slot-turn/source-review-v1/{before,after}`. Only Root may join them:

- `game.py`: initialize/clear the ledger, reset at true side starts, admit before
  cast selection/readiness and resolver mutation, record actual slot debits.
- `game_initiative.py`: reset all casters' payments at every actual individual
  turn start, including an incapacitated combatant's turn.
- `game_c5_actions.py` / `srd/abilities.py`: backend action/arm/cast enablement uses
  the same paid predicate, while Quickened excludes retained activations.
- `game_reactions.py`: Shield admission/acceptance records paid casting and
  keeps own-turn Quickened separate from the paid restriction.
- `game_c5_revivify.py`: use shared paid admission; remove its broader leveled
  flag refusal. Deadline, consent, material and native body authority stay.
- `game_chromatic.py` / `game_decisions.py`: initial Orb and Dragon's Breath
  consent revalidate shared admission before points, slots or rolls.
- v2 `game_l2.py`: Quickened readiness uses its existing backend action-row
  admission before changing readiness, including a previous free leveled cast.
  Other Metamagic readiness remains unchanged.

Audit of direct `srd.abilities.enablement` consumers found Preserve Life,
Lay on Hands, Divine Sense and End Sacred Weapon additionally call it directly.
They are non-slot consumers; `_spend_cast` is also guarded. C5 Fly delegates its
enablement to the shared wrapper. Fear, Aid, Mass Healing Word, normal targeted
and area casting enter through guarded `_cast`/`_resolve_ability` or shared
enablement. Chromatic leaps retain the original cast and never record again.

Ordinary optional replay captures the whole `host.__dict__`; HTTP mutation
rollback deepcopies the complete GameSession; District Work transactions
deepcopy their GameSession graph before publishing. Each therefore includes
the Pydantic ledger automatically. Revivify replay fingerprinting also walks
the complete Pydantic graph. No exclusions or manual reconstruction are added.
Durable restart/recovery discards the live combat turn and reconstructs the
precombat exploration checkpoint with an empty ledger. `clear_arena` and init
clear it. Playback settlement, movement, targeting, cancellation and refusal
never reset the ledger.

Quiet actions create a fresh GameSession for one separately clocked exploration
round, so its ledger is intentionally empty. Native's separate quiet caster
normalization proposal is not adopted here. It must remain a reviewed fresh
action boundary; it must never clear a retained live combat ledger on refusal.

## Source review and verification

Base: `6c7d1ddec93b2af0f2d3d02daf835d5f397dae31`, branch
`codex/blackmarsh-spell-slot-turn`. Shared before bytes were read from Root's
ordinary uncommitted Revivify runtime integration; hashes and sources are in
`read-pins.json`. `allbeforeafter.diff`, `newsource/` and `manifest.json` freeze
the proposal. Root must reconcile any changed shared before pin explicitly.

`test_bm28_spell_slot_turn.py` exercises actual normal-source Game/Work dispatch:
both spell orders with atomic refusals and resource snapshots; real side and
individual boundaries; cantrips/free casts/retained activations; Font conversion;
own/off-turn Shield; Quickened; replay/deepcopy and failed Work publication.
It never refills an Action to bypass the rule. Synthetic setup is labelled and
does not claim an earned or normal UI journey.

Root reviewed/adopted all 13 v1 paths with exact before/after checks. The single
leased normal-source focused suite ran against that Root checkout using
`uv run --project engine-backend --locked --group qa python -m pytest` and seven
explicit modules. Result: **132 passed, four failed, zero skipped** (136 cases).
Both Revivify/Mass Healing Word order/refusal cases, all 18 Revivify production
cases and four presentation cases passed. All 6,898 non-ignored tracked/untracked
repository files retained exact SHA pins before/after:
`725811a33c4bc9d4687a627898707ca917236e2efebbefd14738849094c443c4`.

Complete argv, environment overrides, log and result are retained under this
worker checkout's ignored `tmp/spell-slot-turn/focus-v1c/`; complete log SHA:
`d41b98de20030111be91d71400bd80c19a052fd8aaa04e115389cc39d652d934`.
Two earlier uv launch failures (default cache and sandbox-inaccessible existing
interpreter) never reached backend collection and remain in `focus-v1/` and
`focus-v1b/`. The actual suite used the existing frozen uv environment through
authorized escalation with isolated data, basetemp, Python/pytest and uv caches.

v2 retains the four failures and prepares separate exact corrections: use a
normal SelectAction after the actual side turn clears selection; provide an
actual incoming hit instead of a natural-1 miss for free/paid Shield; align
Quickened's actual readiness admission with its disabled backend row; and make
the old free Hunter assertion distinguish the p67 broader level marker (true)
from p105 paid casting (empty ledger). Existing free-use, exhausted-slot,
concentration and Action/Bonus assertions remain. No Action is refilled.

`source-review-v2/{before,after}` freezes six exact revisions (one resolver,
two test files, three evidence documents). Root reviewed/adopted all six; the
second leased suite ran the same seven modules on the actual joined checkout.
Result: **136 passed, zero failed/errors/skipped**, in 45.89 seconds. JUnit
records all 136 cases and zero skips. Every one of the 6,898 non-ignored source
files retained its exact bytes before/after; aggregate raw manifest SHA:
`ded120a8aef866fb0a881482869741daaaddf8dac843cecf20aaf2134e056c16`.
Evidence is retained in this worker's `tmp/spell-slot-turn/focus-v2/` with exact
argv, isolated environment overrides, complete output, exits, before/after
source hashes and JUnit. Complete log SHA:
`5ee818a6bbc391c6644be79a3e84030a46ff3b017a6c05697830b18fc028aa9c`;
JUnit SHA:
`d8394973d97af02f034afa9c54f5a7519b6c4903ce5b0dd32b4aee29b662e40a`.
The worker released both execution leases and never edited Root's checkout.

Worker publication includes only the new ledger module, its focused test file,
this record and the dedicated prompt/learning files. Those Python bytes match
the passed actual-source run. Shared v1/v2 resolver and old-test corrections
remain Root-owned exact proposals; the worker branch alone does not contain
their joined runtime. Root still owns combined full unchanged-source checks,
the sole visualizer follow-through and final integrated publication. Local
source/doc diff and link review supplement the focused suite. No worker full,
service or browser check is claimed.

An old Shield diagnostic's broader-flag-only mode does not independently prove
a paid-cast refusal; the new test uses actual incoming hits with free and paid
casting state. Further fixture turn corrections must preserve behavioral
assertions and advance real turns.

GitHub Actions is explicitly waived and disabled for this session; never invoke
it. Worker publication reports exact commit and verified remote SHA separately;
no hosted result is claimed.

## Player-facing reason review

Scene brief: a disabled backend ability row and a rejected repeated paid cast
must explain the current-turn resource restriction without exposing internal
IDs or implying that all leveled spells are forbidden. Wording:
“You already used a spell slot to cast a spell this turn.” Revivify's separate
death guard is “The caster must be alive.”

Writer and continuity/editorial reviewer: the same task agent; no independent
model pass is claimed. Reviewed against p105/p67, existing Action/Bonus/Reaction
language and free/source activation cases. These Python message consumers are
not catalog-backed; no supported adventure prose or legacy allowance changes.
Root's pending HUD inspection is separate evidence and is not claimed here.

## Legacy diagnostic follow-through

The reviewed five-file worker scope was published on
`codex/blackmarsh-spell-slot-turn` at
`f51df257eec954d9ce565e8db11576999539809e`; normal Git confirmed the exact
origin branch SHA after the human approved the exact payload and destination.
Both earlier pre-execution automatic push rejections remain recorded. This
documentation follow-through changes no worker runtime or focused-test source.

Root's subsequent frozen full-v1 verification retained **3,996 passed, five
failed and three existing skips** in 1,034.04 seconds of backend pytest
(1,358.984 seconds for the wrapper). All 6,899 raw input pins stayed unchanged.
Its static/frontend checks, 936 image decodes and eight browser checks passed;
the full result still failed because of the five backend diagnostics. Complete
full result and output remain in Root's ignored
`tmp/root-revivify-runtime-v1/full-v1/` evidence.

The failures were an old Fly recast, Web then Thunderwave, Bless then Shield of
Faith, repeated Shield of Faith and Extended Alter Self then Quickened Command.
They reached the correct paid-slot guard, or had both paid-slot and Bonus
prohibitions. The reviewed test-only successors reject same-turn paid repeats
atomically, then use actual individual/side turn consumers for legal later
casting. The Bonus-only case now casts Spiritual Weapon, advances a real turn
and activates its retained source before asking for Shield of Faith. Every
original assertion remains; slots, concentration clocks, Sorcery Points and
Action/Bonus costs gain explicit checks. No runtime rule or budget refill was
introduced. Rules: Spellcasting p105, Quickened Spell p67 and Spiritual Weapon
p165 in `rules/SRD_CC_v5.2.pdf`.

The first normal 6,899-file stage (`focus-v3`) retained **99 passed, two failed,
zero errors/skips** in 17.17 seconds. Both failed because an expected refusal
restored the Game graph while the diagnostic retained old Unit references.
Actual actor validation caught the old Fly caster; the old F3 caster failed the
new clock assertion. All source pins stayed unchanged; full output and JUnit
remain preserved. The successor adds only six live actor/source binding lines
and preserves all 267 prior assertion ASTs exactly.

The fresh normal `focus-v4` stage passed **101 tests, zero failures/errors/skips**
in 25.12 seconds (27.985 seconds for the wrapper). All 6,899 before/after raw
input pins match:
`665af18ddbdd850cde8f78c133c8e6febdf2c909a7666afac0466837116e7226`.
Complete log:
`056fe1c5bd1c1f90066aa8d881b6772478973cc2ad293a174bf4c87703c444d9`;
JUnit:
`c8a7f2c6f6ded603874baea45eb34d671d61961e43b42a922709631e8f6e0b8b`.
The reviewed launcher, exact argv/environment, complete streams, process
receipt, JUnit and raw hashes remain in the worker's ignored
`tmp/spell-slot-turn/focus-v4/`. Pytest and wrapper exits were zero; owned
process completion was confirmed and the execution lease released.

Root adopted these exact four Root-owned test after-images after the green
focus. The worker rechecked all current Root bytes against the passed stage;
Root's adoption receipt SHA is
`5c1e59a604013e549fa69de39296a0a577807175495ed0931866532683f506a4`.
Root's fresh full-v2 `--browser` gate is now pending. The
101-case focus supplements the earlier 136-case paid-casting focus; it does
not certify a joined full run or a new browser/visual result. Root's subsequent
fresh whole joined full/browser gate remains required.
During the two regression runs the worker made no Root checkout edit,
runtime/test publication, browser/service run or Actions invocation.
Actions remains waived/disabled.

This work includes material from the System Reference Document 5.2 (“SRD 5.2”) by Wizards of the Coast LLC, available at https://www.dndbeyond.com/srd. The SRD 5.2 is licensed under the Creative Commons Attribution 4.0 International License, available at https://creativecommons.org/licenses/by/4.0/legalcode.

# BM28-D — prepared Fear helpers, G0-D-FEAR v2

Author: BM25q/BM28-D sub-agent, 3 October 2026. Isolated draft in ignored
scratch, then separately published on `codex/blackmarsh-bm28-d` from exact-green
foundation `9fec2417a29a27d7e6198f67af802362ebceb655`. Root separately accepted
the whole source/code/tests/evidence against fresh Fear130/Draconic70 and
independently copied the declared exact pins into the actual integrated tree:
**65 passed in 0.59 seconds**. Publication local checks passed; exact pushed
commit hosted CI must still pass before completed handoff. Fly remains held
pending the user's choice. No Fly
helper or movement grant is prepared here. This packet is not an actual cast,
held-item drop, compelled route or end-turn save implementation.

## Source and concrete v2 release

Read [the pinned SRD 5.2 PDF](../../../rules/SRD_CC_v5.2.pdf): Fear p130,
Dash p180, Frightened p182, Incapacitated p184 and Opportunity Attacks p15/185 and Draconic Spells p70.
Pin SHA-256:
`cf18e1f88a360646940b6fada63fd1bd04c1c02581ca668a9115c2f4577bf8aa`.
Read [G0-D](C5_L5_CONTRACTS.md#new-spell-contracts),
[shared interfaces](C5_L5_INTERFACES.md#slot-material-time-and-spell-hooks),
[ownership](PARALLEL_PLAN.md#file-ownership-and-integration),
[PLAN](../../../PLAN.md) and the full
[ability creation workflow](../../../.agents/skills/ability-creation/SKILL.md).

Coordinator concretely released **G0-D-FEAR v2** on 3 October 2026 before code:

- `fear_requires_dash(unit: Unit, *, affected: bool, has_safest_route: bool) -> bool`
- `fear_retry_due(unit: Unit, *, affected: bool, source_visible: bool) -> bool`

These are an additive pure adaptation of the earlier proposed
`fear_turn(game, unit, source) -> GameState`. Strict checked booleans come from
an actual validated source-owned Fear effect, shared safest-route query and
actual LOS query. They are not client statements or guessed condition text.
Invalid nonboolean inputs refuse. Dash requires a living conscious creature
able to take an Action; an available existing additional Action can take Dash.
An end-turn Wisdom save is not an Action: living 0HP, Incapacitated and spent
Action/Bonus/Reaction do not independently prohibit the retry. Dead refuses.

Root will record this concrete additive release in shared interfaces before
consumer integration. The packet does not modify those shared interfaces.
Source expiry, concentration and dead-caster cleanup remain shared. No new
models, status payloads, inventory, durable fields or timers are introduced.
The four accepted BM24 decisions remain fixed; botanical oracle unavailable.

## Batch and completed property checklist

| Slice | Source / pure helper | Actual consumer / art / acceptance |
| --- | --- | --- |
| Fear | G0-D-FEAR v2 predicates using real Unit and checked facts | Actual catalog, cone save/drop/status, compelled Dash/route, source-owned end-turn retry, dedicated icon/preview, persistence and earned use pending |
| Fly | Source/interface slice remains unreleased | User choice and measured flight/landing/fall primitives remain required; no helper or gameplay claim |

All properties below are complete before implementation. `n/a` means the named
source has no such effect. `pdf` identifies the pinned named rules; `user`
identifies the accepted quartet/held Fly scope; `common-sense` identifies backend
transport, hybrid refusal or original presentation.

| Property | Fear contract | Source |
| --- | --- | --- |
| Name / section / kind / rank | Fear; Spell Descriptions p130; level-3 Illusion spell | `pdf` |
| Id / label / class list / preparation | `fear`; Fear; Bard/Sorcerer/Warlock/Wizard; actual accepted Draconic Sorcerer 5 always prepared, outside nine ordinary choices | id `common-sense`; list/grant Draconic p70 `pdf`; bounded quartet `user` |
| Reuse / art | Dedicated active HUD icon; existing cast pose, cone preview/impact and persistent condition; n/a traveling projectile | `common-sense` G0 |
| Cost / paid slot / use / rest | Magic Action, one actual paid L3 slot after legal confirmation; slot limited, no separate rest use | `pdf`; atomic spend/no cancel spend `common-sense` |
| Concentration / duration / ritual / components | Concentration up to 1 minute/10 rounds, no second clock; nonritual; V/S/M white feather, existing unpriced-component limitation retained | named `pdf`; shared clock/component limitation `common-sense` G0 |
| Shape / range / origin / length / radius / max | Self-origin 30-foot/6-square Cone, every qualifying creature in it; n/a radius, no target-number cap | `pdf`; grid/footprint projection `common-sense` |
| LOS / path / sides / self | Clear-path cone, includes allies/enemies; no silent target exemption; caster on cone origin boundary follows shared canonical cone geometry | `pdf` area/creature rules; shared shape `common-sense` |
| Preview / cancel / full footprint | Backend aim/affected lists; each footprint once; Cancel/invalid/whole guaranteed no-op before any spend; mixed possible effects proceed once | `common-sense` G0 |
| Resolve / save / DC / success / critical | WIS vs actual spell DC, success no effect, failure drops actual held objects and applies source-owned Frightened unless immune; n/a attack/critical | `pdf` Fear/Spellcasting; sourced status `common-sense` |
| Dice / damage / heal / upcast / temp HP | No damage dice/type/heal/temp HP; no numeric upcast, actual paid rank still explicit | `pdf` |
| Conditions / immunity / wrong cure | Frightened only, not Turn Undead Incapacitated; immunity blocks the condition but does not cancel separately failed-save drops; no cure | `pdf`; distinct effect consumption `common-sense` G0 |
| Movement / terrain / OA | On affected turn Dash and safest route away unless nowhere; route must use actual current Speed, normal costs and full footprints; no terrain edits/teleport/wall clip | `pdf` Fear/Dash; path checks `common-sense` |
| Opportunity / compelled distinction | Compelled Fear movement uses its own Speed/Action and can provoke; never classify it as an OA-exempt push or feature free move | inference from Fear130 plus Opportunity15/185 `pdf`; playback type `common-sense` |
| End-turn / source / overlap / expiry | Retry WIS only at actual target end-turn with no LOS to caster; success ends only this source on this target; concentration expiry/source loss cleanup shared, no blanket removal of unrelated fear | `pdf`; source ownership/one hook `common-sense` |
| Downed / dead / full / resist / cover | Actual living creature, dead/scenery invalid; living unconscious cannot Dash but no invented WIS retry prohibition; HP fullness/damage defenses irrelevant, clear-path cone/LOS apply | `pdf`; bounded eligibility `common-sense` |
| Partial / empty / scenery / own area | Mixed effect resolves once; empty/no creature guaranteed no-op refuses; objects not save targets; no select-only-enemies shortcut | `pdf`; hybrid refusal `common-sense` |
| Held equipment / drops / retrieval | All actual held main/off-hand items, shield and lit light; deactivate corresponding equipment effects, retain same owned item and tile, no duplicate salvage; Fear ending does not retrieve gear | `pdf` holding; explicit ownership/durable drop primitives `common-sense` G0 |
| Ranged-in-melee / existing concentration | No attack roll/disadvantage; new concentration replaces old via actual shared consumer | `pdf` |
| Adventure tags / AI | Tags prove no Frightened immunity/equipment; actual players and AI affected use same compelled-turn source; no new automatic AI casting | `common-sense` |
| REST / demo / persistence | Pure helpers add no intent/demo/schema/resource field; shared owner versions actual manual replay, retains actual drop obligations through rest/named save/restart | `common-sense` G0 |

## Shared integration requests

Audit 3 October 2026 against green foundation 9fec; locators must be reread on
integration. These are necessary runtime work, not completed helper behavior.

1. Register actual Fear definition before `spell_access.grant_selection:174`
   can expose the reviewed separate grant. Catalog metadata alone cannot enable
   live gameplay. Preserve nine ordinary choices and retained lower spells.
2. Real cone aim/clear-path/current footprint lists include every creature,
   not an optional enemy-only subset. Resolve one actual WIS save per target;
   on failure drop actual held objects even when Frightened is immune, while
   Frightened is separately sourced. Known no-effect all-immune/unheld areas
   refuse; mixed effects spend Action/paid L3 slot once and start concentration.
3. Shared source owner supplies `affected` only after validating this exact Fear
   source, effect and live duration. Ordinary Frightened text, Turn Undead,
   missing caster or stale concentration must not fabricate it. Source-owned
   cleanup removes only its own condition and never retrieves dropped objects.
4. `game_initiative._advance_initiative:219` calls `_start_individual_turn:138`
   then branches directly to player controls or AI plans. Insert compelled Fear
   turn admission before both branches and coordinate `_advance_queue:1442`
   with retained original turn identity. Call Dash predicate only after actual
   current Speed/path query. If nowhere to move, the spell mandates neither
   Dash nor movement; ordinary remaining legal turn follows reviewed source.
   No ordinary Action/Bonus refresh, repeated Dash grant, duplicate turn advance
   or save after every animation settle. Dash increases movement by current
   modified Speed; movement spends it at actual terrain/diagonal/prone costs.
5. Shared safest-route query must move away through legal full footprints,
   actual occupancy/hazards/sight/discovery and current costs, then revalidate
   actor/path at admission and every playback beat. Fear compels use of the
   creature's own Speed and Action, so ordinary Opportunity Attack checks remain
   active. Old `PendingMove.free` at `game.py:1910` forwards `forced=True` and
   preserves normal movement: neither behavior implements Fear movement.
6. `game_initiative._end_individual_turn:172` needs one actual end-turn WIS retry
   hook for this exact source when current caster LOS is absent. Retry is not an
   Action; do not gate on Incapacitated/0HP/Action availability. Do not use global
   turn/settle ticks to reroll. Resolve actual source DC/save bonuses/conditions,
   end only this target's source on success, preserve it on failure. Do not
   replace the source-sight check with observer detection or arbitrary range.
7. Inventory owner proves each actual held item and quantity. Preserve typed
   BM26a `DroppedHeldItem` and legacy dropped-weapon obligations without
   inventory in status dictionaries, inferred focus possession, duplicated loot
   or automatic retrieval at expiry/rest. Real shield removal/donning, light
   deactivation, weapon equip/attack allowance and item retrieval are shared.
8. Sole visual worker supplies icon/cone/dropped-gear/control proof, runtime
   target/partial/immune/own-side/nowhere/blocked-route/OA/save boundaries and
   actual current/precombat/named load/true process restart/earned use. Fly
   remains separately held and must not be inferred from its structural defaults.

## Verification

Copied the reviewed corrected foundation by its 1,022 checked file hashes to
independent ignored D scratch. Focused suite: **65 passed in 0.55 seconds**.
Separate actual root source/code review is accepted at the two exact pins below. Tests cover strict invalid booleans, no mutation, actual Action
and additional Action, live/dead/0HP and all Incapacitated conditions, unrelated
fear text versus checked exact effect, nowhere-to-move, and living incapable
end-turn WIS retry. Helpers never roll, move, drop gear or change resources.
Actual publication branch focused check: **65 passed in 0.54 seconds**. Full root
`uv run --project engine-backend --locked python scripts/verify.py` passed:
**1,985 passed, 3 skipped in 702.00 seconds**, with all reviewed-text/schema,
assets/fixtures/import freezes, capability/adapters and frontend static/assertion
checks. No browser scope was requested for this pure helper publication.
Log `tmp/bm25q/bm28-d-publication-verify.log` SHA-256:
`67a68ac70ce5bb6713880659590ddfffe310e475543ff0eb8aff405364d4ae5f`.
Local docs: nine links, three anchors, exact tested code/test pins and whitespace
passed. All 16 retained source and immutable-copy file sizes/hashes stayed
unchanged. Hosted Verify remains required for this exact publication revision.
No actual runtime, UI, persistence or earned acceptance claim follows pure CI.

Reviewed-packet source/test SHA-256:

| File | SHA-256 |
| --- | --- |
| `srd/c5_draconic_spells.py` | `c96856399f977800f65cf058c34293d02250544c1f6dd50f6173eef95ebd0493` |
| `tests/test_bm28_draconic_spells.py` | `a4300905d1a3d50da7bc37987ffd8396b429034f39fdb92c103803db691a44a5` |


This work includes material from the System Reference Document 5.2 (“SRD 5.2”) by Wizards of the Coast LLC, available at https://www.dndbeyond.com/srd. The SRD 5.2 is licensed under the Creative Commons Attribution 4.0 International License, available at https://creativecommons.org/licenses/by/4.0/legalcode.

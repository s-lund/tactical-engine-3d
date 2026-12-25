# W7 equipment/reward coverage

Scope requested 10 September 2026: additional party compositions and equipment
routes under the accepted W6 contract. This is a coverage increment, not completion
of every remaining W7 rule or R3 player journey.

## Implementation order

1. **Finished — image audit.** No new items, portraits or billboard appearances are
   introduced. Existing equipment presentation needs no generated images.
2. **Finished — ownership and persistence.** Exercise collection, useful equipment
   changes, disk checkpoint reload with a fresh store, and departure into the other
   adventure, in both directions.
3. **Finished — failure and alternate routes.** Check atomic rejected transfers,
   location-owned overflow and recovery, failed picking followed by quiet key use,
   failed/successful disarming across reload, and exhausted regional reward pools.
4. **Finished — authored salvage handoffs.** Seed defeated authored enemies and use
   combat completion to collect declared physical gear; check conservation across
   pickup, capacity leftovers, reload and repeated pickup.
5. **Finished — verification.** Focused equipment suites and root
   `scripts/verify.py` passed; results below.

## Matrix

| Party size | Composition | Routes |
| --- | --- | --- |
| 1 | Wizard | Both adventure orders; both regional pools and salvage encounters |
| 2 | Rogue, Ranger | Both adventure orders; both regional pools and salvage encounters |
| 3 | Fighter, Barbarian, Paladin | Both adventure orders; both regional pools and salvage encounters |
| 4 | Fighter, Wizard, Cleric, Rogue | Both adventure orders; both regional pools and salvage encounters |

The 28 new cases live in
[`test_w7_equipment_routes.py`](../engine-backend/tests/test_w7_equipment_routes.py).
Eight API routes open an authored cache, collect exactly one regional reward,
equip it (transferring armor to its consumer where needed), verify its AC or attack
effect, save/reopen the disk store/load, retry collection without duplication, and
carry owned equipment into the other adventure. HP survives reload. Eight cases
verify no filler when every regional candidate is already owned. Eight exercise
Mill bandit and Hollowbeck skeleton salvage handoffs. Four cover transfer/overflow,
quiet key access, and the two trap outcomes.

## UI acceptance follow-up

The repeatable runner is `scripts/qa_w7_journeys.py`, using disposable services
on 3047/8047 and the existing saved-party flows. `qa_w7_fixtures.py` supplies
starting state only. Browser actions open/collect, equip/switch, save, load in a
fresh browser context, and depart. No gameplay assertion is fulfilled by an API
mutation. The combat starting fixture has living authored enemies at 1 HP; it
tests the actual UI victory handoff, not encounter balance or a full adventure.
The runner supports cache/combat journeys across both scenarios and sizes 1–4.
Decision cancellation uses one normal click on the exact Skip or targeting Cancel
control, matches the submitted action and verifies the resulting decision state.
Missing or obscured controls fail; no forced clicks or alternative choices are used.
Combat salvage must match the encounter source and initial declared gear of enemies
observed defeated before arena cleanup, independently of the generated loot list.
The corresponding item quantities must be visible before collection.

Review regressions (14 September):
`python -m unittest discover -s scripts -p test_qa_w7_journeys.py` passes three
tests, including real Chromium checks for missing/obscured Skip controls and
negative salvage cases. Root `scripts/verify.py` passed again: 860 backend tests,
3 skipped, and all asset, repository and frontend checks. Review log:
`tmp/w7-review-verify.log`. The interpreter runs outside the workspace sandbox;
QA services and game data remain disposable.

- [x] Cache/container UI collection: both starting adventures, sizes 1–4.
- [x] Save/load UI: carried quantities, equipment controls, HP, exhausted sources.
- [x] Combat UI: formation, attacks/playback, optional salvage, equip and checkpoint.
- [x] Both departure orders retain equipment and HP in the destination UI (cache matrix).
- [x] Screenshots inspected and root verification completed.

The full `--kind all` matrix passed again on 14 September with the stricter
decision and salvage checks. `tmp/visual-checks/w7-journeys.json` records these rows:

- drowned_mill-1-cache
- drowned_mill-2-cache
- drowned_mill-3-cache
- drowned_mill-4-cache
- hollowbeck-1-cache
- hollowbeck-2-cache
- hollowbeck-3-cache
- hollowbeck-4-cache
- drowned_mill-1-combat
- drowned_mill-2-combat
- drowned_mill-3-combat
- drowned_mill-4-combat
- hollowbeck-1-combat
- hollowbeck-2-combat
- hollowbeck-3-combat
- hollowbeck-4-combat

This confirms the full slice coverage requested for UI cache/combat journeys across both
scenarios, sizes 1–4, and both orderings.

## Prior backend evidence and limits

Focused suite: 41 passing cases (28 new plus 13 existing equipment tests).
Root `scripts/verify.py` passed: 860 backend tests, 3 skipped; asset validation,
directional coverage, generated mappings, 772 image decodes, fixture and capability
inventories, skill mirrors, fresh route types, TypeScript, lint and frontend
assertions. Windows execution used the project virtualenv Python and an absolute
writable pytest basetemp (`tmp/w7-verify-pytest`) via `PYTEST_ADDOPTS`.
No production code or player-visible presentation changed in this increment.

Reward locations and enemy defeat are seeded; the cache API routes use real action,
party, save and load endpoints. These are not normal UI combat playthroughs, browser
acceptance, exhaustive class/style coverage, or a backend process restart. The
reload replaces the store and world in the same test process. The seeded UI
salvage/equip/save/second-adventure journeys are covered above; full adventure
playthroughs, draw/stow, armor timing, untrained armor, broader traps and unsupported
source item powers remain outside this coverage.
The initial increment was locally verified. The 14 September publication follow-up
adds the focused W7 regressions and full UI matrix to the hosted Verify workflow,
with `w7-*` artifacts uploaded alongside existing QA evidence. Hosted status is
reported against the exact pushed commit; the local results above are separate.

## W7 remaining rules increment (29 November 2026)

Shipped without modifying frozen `gear.py`, `srd/equipment.py`, `srd/checks.py`, or existing Mill/Hollowbeck stories:

- **SRD 5.2 Armor Training, Heavy Armor & Don/Doff Timing (`srd/w7_equipment.py`, `srd/character.py`, `combat.py`, `srd/saves.py`, `srd/components.py`, `game.py`, `game_initiative.py`, `adventure/equipment.py`, `adventure/world.py`, `adventure/w4_spells.py`):**
  - Untrained Light/Medium/Heavy armor equips in `WorldSession` with amber UI warnings, Disadvantage on STR/DEX D20 Tests (attacks, saves, skills, Initiative, escape), and blocked spellcasting (combat, reactions, Subtle Spell, exploration utility/light/Prayer of Healing).
  - Untrained Shields can be held for `+0` AC; `Chain Mail` enforces STR 13 (`-10 ft` Speed) and Stealth Disadvantage.
  - Body-armor changes in combat fail with exact SRD 5.2 p. 92 don/doff minutes (`Light 1/1m`, `Medium 5/1m`, `Heavy 10/5m`); exploration swaps remain 0 elapsed rounds per player decision.
- **Combat Draw / Stow & Shield Economy (`srd/w7_equipment.py`, `adventure/equipment.py`, `CombatWeaponSets.tsx`, `BattleHUD.tsx`, `app/page.tsx`):**
  - Single-weapon draw/stow (or 1-weapon non-shield set switch) uses 1 free interaction/turn; a 2nd interaction, 2-weapon set swap, or Shield `don`/`doff` (`Utilize`) spends an Action, preserving accepted P6 preset tests.
- **Reusable Typed SRD 5.2 Trap Engine (`srd/traps.py`, `adventure/traps.py`, `adventure/ir.py`, `adventure/world.py`, `adventure/w4_spells.py`):**
  - Supports all seven SRD 5.2 pp. 199–201 L1–L4 (tier-scalable) traps: `poisoned_needle`, `falling_net`, `hidden_pit`, `spiked_pit`, `collapsing_roof`, `fire_casting_statue`, and `poisoned_darts` with saves, typed damage/resistances, timed conditions, resets, search/study/disarm/escape actions, and W4 spell hooks (`Find Traps`, `Detect Magic`, `Knock`, `Mage Hand`).
- **Verification:** `tests/test_w7_remaining_rules.py` (8/8), `tests/test_w7_equipment_routes.py` (28/28), 279 focused backend tests across 14 suites, `tsc --noEmit` (0 errors), `eslint` (0 warnings), 9 frontend library assertion suites, 10/10 authoring freeze checks, 960/960 image decodes, and isolated live Playwright visual QA on ports `3063`/`8063` (6 inspected PNGs, 0 console/page/HTTP errors). Full ~3,800-test `scripts/verify.py` sweep was not run in this turn.

Rules context: Equipment (Armor, Armor Training, Weapons, Carrying Capacity), Rules Glossary (Attack [Action], Utilize [Action]), Gameplay Toolbox (Traps), `rules/SRD_CC_v5.2.pdf`.

This work includes material from the System Reference Document 5.2 (“SRD 5.2”) by Wizards of the Coast LLC, available at https://www.dndbeyond.com/srd. The SRD 5.2 is licensed under the Creative Commons Attribution 4.0 International License, available at https://creativecommons.org/licenses/by/4.0/legalcode.

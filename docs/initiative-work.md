# Individual Initiative and turn lifecycle

Delivered 9 September 2026 for PLAN E1. Rules source: **The Order of Combat**, **Reactions**, the applicable conditions in **Rules Glossary**, and **Spell Descriptions** in `rules/SRD_CC_v5.2.pdf`.

## Accepted contract

- Establish positions through the existing formation phase, then roll once. Each hero rolls a Dexterity check; identical monsters share a roll but take separate turns. The order remains fixed across rounds.
- Players order tied heroes in a small chooser. Engine GM policy resolves monster ties by stable ID and places monsters before heroes on a mixed tie. No reroll or delayed-turn mechanic is introduced.
- Surprise is explicit encounter data (`Encounter.surprised_unit_ids`), never inferred from attacking/stumble or entry edge. Existing Invisible, Poisoned, Incapacitated and visible-source Frightened conditions affect the check; Advantage and Disadvantage cancel. No new encounter is declared surprised by this change.
- Confirming formation and resolving ties starts combat automatically. AI turns run one at a time through the existing playback acknowledgments, stopping for the next hero. Normal gameplay accepts actions only from the active combatant. Inactive portraits still serve inspection and valid spell targeting.
- The backend sends `initiative_order`, `initiative_ties`, `active_unit_id` and `round_number`. `active_side` remains a compatibility/presentation field. `initiative_order` action submits a permutation of the currently pending hero tie. The client only edits the proposed ordering and renders authoritative state.

## Lifecycle migration

Movement, Action, Bonus Action, Reaction and per-turn spell/attack flags refresh for the entering combatant. Reaction remains available off-turn until spent; another ally's turn does not refresh it. Sneak Attack/Savage Attacker turn-use tracking resets on every individual turn. Reckless Attack/Frenzy own-turn checks compare actor IDs; Rage uses its owner's start/end hooks.

Concentration duration and source-owned status expiry tick on the caster's turn. Target start hooks retain Heroism, Searing Smite and Ensnaring Strike. Hold Person and Blindness/Deafness repeat saves at target end; Sleep's second save occurs at the end of the target's next turn, including allied targets. Color Spray and Guiding Bolt expire at the end of the caster's next turn. Acid Arrow and Vicious Mockery use target-end boundaries. Dodge expires at owner start, Disengage at owner end. Existing longer non-concentration timers retain their bounded round counters.

Adventure elapsed time counts rounds, including boundaries crossed by enemy playback, rather than counting each hero's End Turn. A completed fight counts its final partial round once. Combat weapon-set changes and authored Escape availability also respect the active actor.

## Boundaries

Explicit diagnostic fixtures that skip formation retain the old side-turn scheduler for isolated ability/presentation checks. Normal sandbox and adventure combat use Initiative. Exploration's six-second effect simulation remains separate from combat turn ownership.

At E1 delivery, downed combatants kept their order slot and were skipped under the then-existing zero-HP model. Healing does not grant a fresh turn or refill spent resources. E2 subsequently delivered death saves/stabilization and recovery turns; E3 delivered Champion Initiative and optional critical movement. Alert's modifier/swap remains C1; E1 supplies their lifecycle prerequisite, not those features. E4/E6 subsequently delivered optional decisions and persistent areas. E1 itself does not claim these features, live-combat disk persistence or mid-fight reinforcement insertion.

Refresh retains the live session, including pending ties/active actor/playback. Backend restart still recovers a durable adventure checkpoint under R2, not the interrupted arena. The unchanged debug query also resumes a live session; switching debug queries can initialize another fixture.

## Evidence

- Focused tests cover shared monster rolls, stable ties and invalid permutations, explicit surprise/condition modifiers, individual resource refresh, wrong-actor rejection, sequential enemy playback, downed/healed turns, source/target expiry, round clocks and combat equipment ownership.
- HTTP tests cover duplicate End Turn and settlement, and refreshed session state. Existing persistence/consumable tests now reach actors through normal turn/settlement intents; their resource assertions remain intact.
- Isolated Playwright uses `initiative-ties` (seed 2), real formation/tie buttons, End Turn and automatic playback. Screenshot artifacts are under `tmp/visual-checks/initiative-*.png`; these are disposable evidence, not committed assets. The initial strip/title overlap was fixed before delivery.
- Full `scripts/verify.py` passed: 734 backend tests, frontend TypeScript/zero-warning lint/assertions, 768 image decodes, manifest/mapping/inventory checks and skill mirrors. Browser confirmed Mage-before-Cleric, separate enemy movement/attack playback, zero page errors, active Mage and unchanged order/round after normal-route refresh, and the rotated HUD at 1280×720. This is an E1 fixture check, not a repeat of R3's whole-adventure certification.
- Browser then cast Mage Armor through the spell button and Mage portrait, observed the spent Action, ended Mage/Cleric turns and reached Rogue's turn in round two after enemy playback. Normal resume was checked by loading the fixture into the existing session, setting only the UI resume marker and opening the normal route; no combatant/order/resource state was edited by the browser driver.
- Console was free of errors during the interaction checks. After intentional QA server shutdown, the still-open development tab logged five refused HMR WebSocket reconnects before it was closed; these are cleanup events, not a claim of a completely empty console archive.

This work includes material from the System Reference Document 5.2 (“SRD 5.2”) by Wizards of the Coast LLC, available at https://www.dndbeyond.com/srd. The SRD 5.2 is licensed under the Creative Commons Attribution 4.0 International License, available at https://creativecommons.org/licenses/by/4.0/legalcode.

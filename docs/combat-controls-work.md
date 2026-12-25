# Combat controls delivery — 9 September 2026

Scope: P5/P6 plus focused R3/W7 combat and equipment journeys. The complete R3/W7 matrices remain open.

## Accepted interaction contract

- Common row: movement remaining, attacks, owned weapon sets and End Turn. Actions, Abilities and Spells open below it. Casters have a wider spell grid with All / Cantrips / spell-level filters; other panels are compact. Empty categories and unavailable owned-equipment controls are omitted. No favorites editor.
- Each hero remembers their expanded panel and filter during the combat HUD's lifetime, including enemy turns and deselection. This is local presentation state, not a saved character feature. In individual Initiative, clicking another hero inspects them; the backend selects the new actor when its turn begins. The diagnostic side-turn fixture allows unrestricted hero selection for the memory regression.
- Panel/filter changes and closing a panel preserve the armed action. Its label, targeting instructions, slot/condition/skill choices, Confirm and Cancel stay outside the scrolling list. Existing backend arming, casting, confirmation and cancellation remain authoritative.
- Category/filter changes wait for pending action or selection updates, so they cannot be applied to an outgoing hero render.
- The backend supplies category, base spell level and cost from existing catalogs. Spell-list metadata distinguishes actual spells from follow-up actions such as Hurl Flame and Flame Blade Attack. Dispatch groups remain unchanged for compatibility. Cards show resource detail and unavailable reasons; hover descriptions and keyboard-accessible Details work even for unavailable actions.
- Controls anchor inside the viewport, beside the portraits. The status panel and adventure sidebar scroll within the remaining height. Expanded controls reduce the camera's displayed zoom proportionally; closing them restores the chosen zoom. World positions, billboard pivots, tile picking, yaw and gameplay reachability are unchanged.
- Weapon controls show both complete presets, active state, contents and backend availability. The existing Action-cost adaptation is retained. A successful switch resets armed action, selected targets, area aim and slot selection. Full draw/stow rules remain W7.

## Normal UI evidence

Official Playwright MCP on disposable ports 3035/8035. Characters and named parties were created through the normal creator; gameplay used UI intents. State/resource reads were read-only. No enemies were removed, HP granted or resources replenished through a test API.

**Three heroes — Combat explorers:** Fighter Rook, Cleric Mira, Wizard Lyra. Configured Rook's second preset with his owned shortbow in Mill exploration. Confirmed formation, cast Bless on all three heroes while switching categories/filters, and confirmed one slot was spent. Armed a greatsword and switched directly to shortbow: Action spent, HP/movement/Bonus Action/Reaction preserved, targeting reset. Won the dogs encounter with Magic Missile and shortbow attacks. Collected the pry bar, used the sluice and strongbox routes, then lost the bandit encounter. Save → Menu → Load exactly preserved projected HP/slots/uses/conditions, party, inventory and equipment. The selected shortbow preset carried into Hollowbeck. This is a failure/persistence branch, not a full-adventure success claim; the wiped party subsequently could not continue travel.

**Four heroes — Control vanguard:** fresh copies of Rook/Mira/Lyra plus Fighter Bran. Accepted Bettan's work and won Hollowbeck's cemetery skeleton fight using normal Initiative, movement, Guiding Bolt, Magic Missile and weapon attacks. Collected three shortbows and three shortswords through Equipment & loot (distributed according to capacity). Configured Bran's alternate shortbow preset and transferred a bow to Mira for her alternate set. Save → Menu → Load matched resources, party, equipment and remaining loot. Started Mill with the same named party; both new presets and HP persisted. In its next combat, Mira switched directly from mace/shield to shortbow: AC 14 → 12, Action spent, slots/movement/Bonus Action preserved, targeting cleared. These are bounded combat-to-equipment-to-next-adventure journeys; neither adventure was fully completed in this package.

Artifacts are disposable files under `tmp/visual-checks/`: `combat-controls-journeys.json`, `combat-controls-deployment.png`, `combat-controls-caster.png`, `combat-controls-small.png`, `combat-controls-weapons.png`, `combat-controls-stress.png` and `combat-controls-yaw1/2/3.png`. PNGs were inspected. Early screenshots exposed clipping and were overwritten after the fix. The initial stress screenshots have 94 spell-kind catalog actions; the final classification places the two follow-up actions in Abilities, leaving 92 spells.

## Repeatable checks

Final result: **738 backend tests passed**, full root verification with browser smoke passed, and the fresh `combat-controls` browser regression passed with no console errors. Inspected its final `qa-3037-combat-controls.png` (92 spells plus two follow-up abilities at 1280×720).

After the final pending-navigation guard, TypeScript and zero-warning lint passed again; both `combat-controls` and `status-spells` browser cases passed on fresh services. Inspected `qa-3039-status-spells.png`; Sleep's area preview/three-target confirmation spent one slot and applied Incapacitated to all three targets.

- `uv run --project engine-backend --group qa python scripts/verify.py --browser`: backend, types, zero-warning lint, frontend assertions, asset/capability/skill inventories and isolated exploration/movement browser smoke.
- `uv run --project engine-backend --group qa python scripts/qa.py --case combat-controls --frontend-port 3037 --backend-port 8037`: fresh level-four presentation stress case, four yaws, 1280×720 panel/filter memory, retained targeting, visible Cancel, keyboard arm/Escape, unavailable details and restored zoom. Its oversized grants are test setup, not a legal character build or level-five implementation.
- Backend regressions cover spell/feature/follow-up classification, complete targeting cleanup, weapon-set AC/resource preservation and truthful unavailable reasons.
- `scripts/qa_combat_controls.js` drives one normal Initiative turn per invocation through UI intents, using a caller-specified isolated backend and recording responses. It is an operator helper, not a solver or proof of every combat option.

The exploratory run included expected disabled-state failures, helper timing/selector mistakes and development refresh warnings. It is not a claim that the entire exploratory session was error-free. No hosted CI or push is claimed.

This work includes material from the System Reference Document 5.2 (“SRD 5.2”) by Wizards of the Coast LLC, available at https://www.dndbeyond.com/srd. The SRD 5.2 is licensed under the Creative Commons Attribution 4.0 International License, available at https://creativecommons.org/licenses/by/4.0/legalcode.

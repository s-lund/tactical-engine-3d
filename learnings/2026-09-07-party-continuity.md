# Party continuity audit

Status: implemented and verified for the two registered adventures.

User request: create and save parties, then carry XP, money and gear into a new
adventure. The user accepted independent named parties, individual XP, shared
money/loot, departure outside combat, and branching older checkpoints.

## Existing behavior

- `CharacterRecord` persists hero stats, equipped/carried items, gold and personal
  stash. No XP field. `PartySelect` chooses IDs, but no named-party store exists.
- `WorldSnapshot` persists shared XP, currency, inventory, item metadata and
  durable combatants inside a single adventure.
- `/game/start` constructs a new world from library heroes, dropping XP, shared
  currency and inventory. Simulation: mill XP 1200/money 80/gear → Hollowbeck
  XP 0/money 5/empty shared inventory.
- `_write_character_hp` writes progress into globally shared library characters.
  Old saves load those current character records; stash reconciliation protects
  some transfers but does not isolate independent adventure histories.
- Mill money is silver; Hollowbeck money is gold. Carrying the raw numeric value
  would change its value tenfold. Equipment → Coins / Coin Values,
  rules/SRD_CC_v5.2.pdf: use an integer copper balance across adventures.
- Equipped/carried gear already has persistent character ownership; shared
  adventure loot also needs durable metadata, quantity and expended wand charges.
- `put_save` used an in-place write, unlike character writes. Changed it to use
  the existing temporary-file/atomic-replacement helper.

This work includes material from the System Reference Document 5.2 (“SRD 5.2”) by Wizards of the Coast LLC, available at https://www.dndbeyond.com/srd. The SRD 5.2 is licensed under the Creative Commons Attribution 4.0 International License, available at https://creativecommons.org/licenses/by/4.0/legalcode.

## Implementation and ownership

- `SavedParty` owns copies of its heroes, XP, shared inventory, item metadata,
  copper balance, resource snapshots and recovery clock. Creating another party
  from the same library heroes does not couple their subsequent progress.
- `parties.py` captures party state and starts fresh adventure worlds. Quest
  flags, map discovery and deadlines belong to the adventure checkpoint; hero
  progression, gear, supplies and spent resources belong to the traveling party.
  Starting an adventure is not a rest. Mill starter rations are granted only on
  the party's first expedition; starting coin balances are pooled once.
- Shared XP rewards split equally into individual balances; indivisible XP stays
  in a remainder until a later reward can distribute it. Existing unequal XP
  balances stay unequal. Previously earned levels remain available on arrival;
  the existing Hollowbeck gate applies to new level-3 progress there.
- Every exploration autosave journals both party and adventure checkpoint.
  Interrupted materialization rolls forward. A failed pre-commit action restores
  the in-memory world, so retrying a stash transfer cannot duplicate it.
- Latest saves resume their party. Older saves create a new party and save ID,
  leaving the original checkpoint and later party untouched. Legacy UI loads
  import a copy, preserving the original save and library. Historical gear that
  legacy saves never stored cannot be reconstructed; import uses their existing
  library records plus the saved world and stash reconciliation.
- `/parties` supports creation/listing/rename; `/parties/{id}/adventures` validates
  expected revision and the combat guard. Main menu exposes Saved parties and
  Continue current adventure. The latter returns to an in-memory combat after
  opening the menu or refreshing, without attempting a prohibited save load.

## Verification

- Final checks: 580 backend tests passed; TypeScript and targeted ESLint passed.

- Regression cases: mill → Hollowbeck → mill, unequal hero XP, silver/gold/copper
  conservation, equipped gear and personal stashes, wand charges/spent slots,
  recovery clock, store/session restart, old-save branching, legacy import,
  stale departure, combat guards, interrupted journal recovery and stash rollback.
  A potion carried from Hollowbeck is usable in actual mill combat.
- Isolated Playwright at 3051/8051: created a party through the UI, started mill,
  restored a disposable earned-reward fixture (601 shared XP, 83 sp, two potions,
  wand with three charges), departed for Hollowbeck, checked purse/supplies and
  level-up badges, branched the older mill checkpoint, renamed the branch, and
  refreshed/continued during combat. Screenshots inspected at 1280×900 and
  390×844; saved-party controls scroll without horizontal overflow.
- Evidence: `tmp/visual-checks/saved-parties.png`, `saved-parties-mobile.png`,
  `party-hollowbeck.png`, `party-combat-continue.png`, `party-menu.png`.

Level-4 advancement, unfinished subclasses, roster editing, and equipping new
adventure loot remain separate features. This change preserves existing gear
and the existing implemented resource/item mechanics.

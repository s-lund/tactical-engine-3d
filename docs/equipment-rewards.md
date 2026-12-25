# Equipment, rewards and obstacles

Accepted 8 September 2026. Python owns equipment, weights, cache selection, checks,
traps and noise; the visualizer sends intents through `/game/action`.

## Accepted contract

- Slots: head, neck, cloak, body armor, hands, belt, boots, two rings; two main/off-hand weapon presets. Two-handed weapons occupy both hands. A preset references owned items and adds no duplicate weight. Equipment changes do not change portrait or billboard artwork.
- Exploration permits equipment changes and transfers. Combat preset switching spends the Action, preserves other resources and cannot interrupt playback, deployment, transformation or incapacitation. The complete set includes its shield: melee-and-shield can switch to a two-handed bow. This is a bounded engine adaptation, not complete SRD draw/stow and armor don/doff timing.
- Carried equipment is personal. Shared quest items/consumables retain their existing authoritative stock and are assigned to carriers deterministically; assignments are visible. Weights include personal stashes and coins. Small/Medium capacity is Strength ×15 lb; other sizes use the pinned table. Overflow remains at a location-owned source. An overloaded party must redistribute or leave equipment before travel.
- Enemy drops come from declared recoverable equipment captured before the arena is cleared. Dead enemies yield physical gear; living fleeing/surrendering actors retain it. No natural attacks, innate defenses or conjured Pact Blade become items. Loot is grouped and optional, never a per-enemy popup or automatic bag fill.
- Party adaptation happens in authored caches, not enemy equipment. Each cache grants at most one missing usable equipment choice from its regional pool. Favor armor improvement, missing attack ranges, relevant tools, fighting styles and finesse builds. Never generate irrelevant class-specific magic. If the pool has no useful candidate, it grants no extra equipment rather than filler. Existing authored treasure remains.
- Optional hidden caches make one Perception roll per eligible living party member on entry. Any success reveals the cache. Results persist. Only an explicit authored retry flag changes the attempt revision. Essential keys remain on reliable routes.
- Lock picking requires physical Thieves' Tools (the diagnostic quartet retains its tool fixture). Disarming uses the tool check, and a failed attempt triggers the authored trap. A trap's damage/consequence is previewed and happens once. Current authored trap type is a mechanical damage trap; other trap effects require a new typed resolver.
- Forcing uses a suitable held melee weapon against object AC/HP. Every attempt makes noise; damage persists. Authored alerted encounters start on entry instead of waiting for manual engagement. Preview the exact consequence. Quiet key/tool approaches remain available.

## Existing adventure distribution

| Adventure | Early/middle rewards | Later rewards and alternatives |
| --- | --- | --- |
| Drowned Mill | Pry bar utility, reliable strongbox keys/ledger/silver; one optional floorboard equipment cache | Physical river-bandit/Kessel salvage, existing commission and wheel resolution; key approach preserves quiet ledger route, chopping alerts Kessel |
| Hollowbeck | Clue/noncombat XP, crypt money/treasure/potion plus one regional equipment choice | Encounter XP, physical undead/cultist gear, existing wand/potion/purse and rescue-dependent settlement; crypt spring trap warns of 3 HP damage and supports disarming |

These are explicit game adaptations to the original fixture content. Source prose and
original goldens remain historical references; do not claim unchanged source equivalence.
There is no random micro-loot generator. This is a bounded reward distribution, not
a claim that encounter balance and every roster's full playthrough are certified.

## New adventure acceptance

1. Populate `adventure.reward_review`: reward locations/pacing, combat and noncombat paths, useful character progression, money uses, regional exceptions and specialization fit. Preserve essential story dependencies.
2. Declare physical enemy gear, explicit cache `gear_pool`, `reward_note`, and item weight. Pools must contain supported equipment. Do not generate unfamiliar weapons outside regional context.
3. Declare optional `perception_dc`/`retry_flag`, lock/object stats, trap damage/DC/warning, and noise warning/encounter IDs. Avoid putting essential keys behind one-shot Perception failures.
4. Run `adventure.rewards.validate_rewards(ir)`; catalog loading enforces it. Test representative caster, melee, ranged and mixed parties, pickup/overflow/transfers, repeated collection/reload, failed checks, disarming, forced locks, noise and alternate endings.
5. Inspect the actual UI for equipment/loot and consequence previews. A metadata paragraph cannot substitute for route evidence. Keep R3 open until the full journey matrix passes.

## Verification evidence

Root `scripts/verify.py` passed: 704 backend tests, asset/manifests/decoding, fixture
and capability inventories, skill mirrors, TypeScript, lint and frontend assertions.
The final focused equipment suite contains 13 passing tests, including the added
shield-to-bow and cross-adventure coin-weight regressions. Windows pytest uses an
explicit writable `--basetemp` directory for this run.

Official Playwright on isolated backend 8041: configured a melee preset, switched
from the ranged preset, saved/refreshed and verified selection; inspected desktop and
390px screenshots and fixed portrait overlap. A disposable crypt checkpoint verified
the disclosed failed-disarm damage, opening the cache, grouped optional pickup,
backend restart/save load, and equipping found armor (AC 14 → 15). These are focused
routes/fixtures, not a complete new playthrough of either adventure.

Screenshots: `tmp/visual-checks/equipment-desktop.png`, `equipment-mobile.png`,
`equipment-loot.png`, `equipment-upgrade.png` (gitignored).

## Remaining boundaries

10 September coverage increment: [ordered plan, roster matrix and evidence](w7-equipment-coverage.md).
Added 28 seeded integration cases spanning party sizes 1–4, both adventure orders,
regional reward usefulness, authored salvage handoffs, transfer/overflow recovery
and quiet/trap alternatives. The focused equipment suites pass 41 cases. These
extend backend/API coverage; full normal UI W7 journeys remain open.
Root `scripts/verify.py` passed for this increment: 860 backend tests, 3 skipped,
plus all repository, asset and frontend checks. No push or hosted CI run.

Body apparel slots do not invent AC bonuses. Equipment only grants implemented catalog
effects. As of the 29 November 2026 W7 remaining-rules increment (`srd/w7_equipment.py`,
`srd/traps.py`, `adventure/traps.py`), `WorldSession` allows equipping untrained armor
(enforcing SRD 5.2 Disadvantage on STR/DEX D20 Tests and blocking combat/exploration
spellcasting) and untrained Shields (`+0` AC), enforces `Chain Mail` STR 13 speed
reduction (`-10 ft`) and Stealth Disadvantage, discloses SRD armor don/doff minutes while
blocking body-armor swaps in combat (keeping exploration swaps at 0 elapsed rounds),
supports once-per-turn free single-weapon draw/stow alongside Action-cost 2-weapon swaps
and Utilize Shield don/doff, and adds a reusable typed SRD 5.2 trap engine (`poisoned_needle`,
`falling_net`, `hidden_pit`, `spiked_pit`, `collapsing_roof`, `fire_casting_statue`,
`poisoned_darts`) without editing frozen `gear.py`, `srd/equipment.py`, or existing
Mill/Hollowbeck fixture stories. No new magic-item powers, merchant/economy simulation,
ammunition depletion, item durability, container volume, dragging or lifting actions are
certified by this work. Existing art depicts the chosen appearance, not every equipped item combination.

Rules read: Equipment (Weapons, Armor, Adventuring Gear, Thieves' Tools, Coins), Rules
Glossary (Carrying Capacity, Breaking Objects), Playing the Game (D20 Tests), all in
`rules/SRD_CC_v5.2.pdf`. Narrative object/trap weights and fixed trap damage are authored.

This work includes material from the System Reference Document 5.2 (“SRD 5.2”) by Wizards of the Coast LLC, available at https://www.dndbeyond.com/srd. The SRD 5.2 is licensed under the Creative Commons Attribution 4.0 International License, available at https://creativecommons.org/licenses/by/4.0/legalcode.

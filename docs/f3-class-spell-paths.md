# F3: focused quartet class and spell paths

## Accepted scope and contract

The F1 level-one through level-four quartet and automatic subclass grants are
the scope. User decisions: reuse owner-only dropped-weapon retrieval; show and
store changed appearance without invented NPC responses; retain Thaumaturgy's
presentation-only boundary and F4 story utility work. This is feature evidence,
not F5 journey acceptance or exhaustive C2/C4 completion.

Source: Spell Descriptions → Command and Alter Self, Classes → Sorcerer /
Draconic Sorcery, `rules/SRD_CC_v5.2.pdf`; attribution: [NOTICE](../NOTICE).

| Contract property | Command | Alter Self | Source |
| --- | --- | --- | --- |
| Identity, ID, kind, level | Command, `command`, spell, 1 | Alter Self, `alter_self`, spell, 2 | pdf / common-sense IDs |
| Access | Bard/Cleric/Paladin lists; Draconic always-prepared at L3 | Sorcerer/Wizard lists; Draconic always-prepared at L3 | pdf |
| Cost and spending | Magic Action; slot only after legal targets and command confirmed | Magic Action and L2 slot; subsequent option changes use Magic Action without another slot | pdf; cancellation common-sense |
| Concentration / duration | None; instruction on target's next turn | Concentration up to 1 hour (600 rounds), existing exploration clock | pdf / existing engine clock |
| Uses, ritual, components | Slots; not ritual; V | Slots; not ritual; V/S | pdf; existing component abstraction retained |
| Shape, range, origin, radius | Visible creature within 60 ft/12 squares; no radius | Self; no radius | pdf / grid lock |
| Targets, sides, footprints | Any living creature, one plus one per higher slot; each creature once | Caster only; footprint and size unchanged | pdf |
| Preview and cancel | Backend target list; choose command; cancel before spending | Backend option dialog; cancel before spending | common-sense |
| Resolution, DC, save, crit | WIS save versus 8+PB+casting modifier; success no effect; no crit | Automatic transformation; natural Unarmed Strikes roll attacks and can crit | pdf |
| Damage and scaling | None; L2 adds one target | Natural weapons: 1d6 Slashing/Piercing/Bludgeoning, casting modifier for attack/damage; no upcast | pdf |
| Healing, temp HP, terrain | n/a, none | n/a, none | pdf |
| Movement / conditions | Approach, Drop, Flee, Grovel, Halt; movement uses backend paths and normal opportunity attacks | Aquatic mode: underwater breathing and Swim Speed equal to Speed; natural weapons or appearance are mutually exclusive | pdf |
| Defenses / cover | No remembered language/Undead exclusions; sight/total cover still enforced | Natural damage uses existing typed defenses; ordinary melee reach | pdf |
| Full HP / wrong condition | n/a, not healing or cure | n/a, not healing or cure | common-sense |
| Downed / invalid / immune | Downed targets excluded; invalid targets/cancel spend nothing; save success spends normally | Cannot cast while unable to act; natural damage respects defenses | common-sense / pdf |
| Partial / overlapping / own area | Independent saves; no area; repeated same spell does not stack | One mode at a time; replaces caster's existing concentration | pdf |
| Ranged in melee | n/a, saving throw | n/a, self cast and melee strike | pdf |
| Adventure tags / AI | No reinterpretation of authored tags; AI obeys commands, does not choose casts | No reinterpretation of drowning/injury tags; no automatic social success | user / common-sense |
| Held items | Existing dropped-weapon abstraction, owner-only retrieval; full hand inventory remains W7 | Existing equipment remains owned; natural attacks do not erase weapons | user |
| Appearance | n/a | Same-size bipedal appearance presets, visible status; no identity/stat/species changes or new sprite promise | user / common-sense |
| Art / travel / impact / persist / pose | Dedicated icon; no projectile; sound feedback, pending-command status; existing attack pose | Existing dedicated icon; no projectile; buff feedback and mode status; existing attack pose | common-sense |
| Recovery / persistence | Slot follows normal recovery; pending instruction must not leak into later encounters | Mode follows concentration lifetime through saves and transitions; resting expires it | pdf / common-sense |

## Adventure-authoring follow-up

Future adventure creation must declare NPC/guard reactions to perceived changes
and events, including disguises, suspicious sounds, visible spellcasting,
lighting, discovered theft, and hostile acts. Author triggers, witnesses,
recognition/check requirements, consequences, persistence, and reset conditions
in adventure data; do not infer free-form reactions from a spell name. Track
this under W4/story authoring. F3 appearance changes confer no automatic dialogue
access, guard deception, or quest bypass.

## Audit (16 September 2026)

Existing models, `game.py`, `game_status.py`, `game_initiative.py`,
`srd/metamagic.py`, `adventure/resources.py` and maintained C1/F1/F2 tests provide
concentration, decisions, initiative, typed defenses, optional Metamagic, Life
allocation, Fighter pools, Thief items and persistence. Command lacks a catalog
and resolver; Alter Self is disabled. F1's other selected spells have consumers;
each still needs targeted path evidence rather than catalog-only certification.

## Per-option boundary and evidence

The following rows refer to the exact saved F1 builds, advanced sequentially to
level four. `test_f3_spells.py` exercises each direct cast and its spent slot,
action cost, serialized resources and recovery. Shield has separate reaction
evidence. Existing detailed C1/C2 tests supplement these access-path checks;
the [full spell inventory](c2-spell-inventory.md) remains the wider C2 boundary.

| Option | Implemented path / explicit retained boundary |
| --- | --- |
| Fire Bolt | Spell attack and Fire damage; existing object/story scope retained |
| Ray of Frost | Spell attack, Cold damage and temporary Speed reduction |
| Shocking Grasp | Melee spell attack, Lightning damage and reaction restriction |
| Sorcerous Burst | Damage/roll choices; existing elemental consumer |
| Acid Splash | Backend area preview, save and Acid damage |
| Magic Missile | Automatic darts, existing targeting and Shield interaction |
| Shield | Optional hit-triggered reaction; one slot and Reaction, original roll retained |
| Mage Armor | Unarmored target restriction, timed AC effect |
| Burning Hands | Cone preview/confirmation, saves, Fire damage and existing object eligibility |
| Web | Floor area, saves/restraint, escape/burning and concentration |
| Misty Step | Backend empty-tile list and teleport; no broader traversal inference |
| Mirror Image | Timed duplicates and incoming-attack consumer |
| Chromatic Orb | Damage-type choice, attack and existing bounce consumer |
| Dragon's Breath | Target/type choice, granted cone action and concentration |
| Command | Five next-turn instructions, WIS save, upcast/Twinned targets; Drop uses the accepted owner-only weapon abstraction |
| Alter Self | Mutually exclusive natural weapons, authored swimming and descriptive appearance presets; mode changes retain duration and spend no slot |
| Guidance | Selected skill and existing check consumer; no free-form story actions |
| Sacred Flame | DEX save, Radiant damage and column presentation |
| Spare the Dying | Dying target stabilization; not resurrection |
| Thaumaturgy | **Presentation-only**, explicitly retained from F1; no distraction/guard/quest effects |
| Bless | Explicit recipients, concentration and attack/save bonus |
| Cure Wounds | Healing, slot/action spend and Life bonus; capped by missing HP |
| Healing Word | Bonus Action healing with Life bonus |
| Guiding Bolt | Spell attack, Radiant damage and next-attack benefit |
| Shield of Faith | AC bonus and concentration |
| Hold Person | Humanoid eligibility, saves and paralysis |
| Spiritual Weapon | Existing summoned weapon/attack consumer and concentration |
| Protection from Evil and Good | Typed creature protection and concentration |
| Protection from Poison | Poisoned removal, Poison resistance and save advantage |
| Aid | Existing multi-recipient maximum/current HP increase and expiry |
| Lesser Restoration | Existing supported condition removal and no-op rejection |

| Class path | Evidence |
| --- | --- |
| Fighter / Champion | Saved F1 Second Wind and Action Surge share actual feature pools and recover correctly; maintained Fighter Tactical Mind/Champion regressions cover optional use and passives |
| Sorcerer / Draconic | Saved grants cast normally; cancellation retains readied Metamagic and points; Quickened/Extended and L1/L2 Twinned Command checks; maintained C1 tests cover Empowered and the other supported Metamagic consumers |
| Cleric / Life | Saved Dawn's Cure Wounds includes Disciple of Life; Preserve Life uses validated allocation and one Channel Divinity use; maintained C1 tests cover caps/Skip/invalid requests |
| Rogue / Thief | Saved Shade's two-charge Fast Hands wand uses Bonus Action only; F2 retains acquisition/transfer/shared-stock evidence and maintained C1 tests cover Steady Aim and authored interactions |

Alter Self appearance presets do not change the billboard, creature type, size,
ability scores, identity or dialogue. The natural attack uses casting ability
and ordinary attack/defense/critical rules, preserves equipment, and cannot use
Savage Attacker's weapon-only reroll. The existing equipment attack remains an
alternative. General hand occupancy, dropping worn shields, combat item theft
and full draw/stow are not introduced here.

Aquatic movement consumes explicit `EncounterTerrain.swimming_tiles`; ordinary
wading art does not become swimming terrain. Underwater breathing is retained in
the active aquatic capability, but the existing adventures have no general
oxygen/suffocation clock or authored aquatic shortcut. Kessel's authored
`drowning`/hold tag is unchanged, rather than silently redefined. Broader
underwater adventure solutions belong to F4/W4 and need authored semantics.

## Verification

- 49 F3 tests cover the saved build's 30 direct spell paths, Shield, class
  resources, five Commands, independent saves, invalid/stale decisions,
  cancellation, natural attacks, authored swimming costs, Metamagic,
  concentration expiry, model roundtrip and real JsonStore checkpoint reload.
- `scripts/qa.py --case f3-spells`: seed 1617, 8×8 diagnostic arena, F1 quartet
  advanced through normal backend choices, 1440×1000 viewport, yaw 0, zoom 24.
  HUD cancels Alter Self, previews/cancels upcast Command, selects/ confirms a
  target, casts Grovel, observes the next-turn instruction, and casts Claws.
  No test-only runtime grants certify adventure acquisition or F5 journeys.
- Playwright MCP screenshots and PNG inspection use
  `tmp/visual-checks/f3-alter-dialog-mcp.png`, `f3-command-dialog-mcp.png` and
  `f3-alter-active-mcp.png`. Repeatable QA also writes `f3-alter-choice.png`,
  `f3-command-choice.png`, `f3-alter-active.png` and its JSON report.
- Root `scripts/verify.py` passed: 1,114 backend tests passed, 3 skipped, plus
  frontend/assets/inventory checks. The isolated F3 browser case passed with no
  console errors; final Playwright MCP inspection also had no console errors.
  Hosted `--browser` now includes the F3 HUD case. Exact-commit hosted
  status is reported in the task closeout, not inferred from older green runs.

This work includes material from the System Reference Document 5.2 (“SRD 5.2”) by Wizards of the Coast LLC, available at https://www.dndbeyond.com/srd. The SRD 5.2 is licensed under the Creative Commons Attribution 4.0 International License, available at https://creativecommons.org/licenses/by/4.0/legalcode.

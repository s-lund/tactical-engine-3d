# Remaining L1 class kits — what shipped

Contract: `learnings/2026-08-29-l1-remaining-class-kits-contract.md`. Canonical PDF: `rules/SRD_CC_v5.2.pdf`. Prompts: `prompts/2026-08-29-l1-remaining-classes.md`, then `prompts/2026-08-29-l1-class-choices-character-dev.md` (one-variant tests; other SRD 5.2 choices for later character development; commit docs).

## What landed

- **Wizard bar:** Fire Bolt, Light, Mage Hand, Mage Armor, Magic Missile, Sleep, Thunderwave, Arcane Recovery. Light / Mage Hand / Sleep / Thunderwave / Arcane Recovery disabled with English `reason`. Mage Armor is 13+DEX for 8 hours (4800 rounds, not Concentration). Magic Missile is three 1d4+1 Force darts, automatic hit, one target.
- **Fighter:** Second Wind Bonus Action, 1d10+level, 2 uses. Fighting Style Defense already on the Soldier sheet. Weapon Mastery unwired.
- **Rogue:** no extra HUD abilities. Sneak Attack unchanged. Cunning Action is L2. Ranger demos on the `elf_rogue` sprite do **not** get Sneak (`class_kit` check).
- **Sorcerer / Bard / Paladin / Druid / Ranger:** backend `class_kit` sheets + resolvers. Party is still the four heroes. `?check=<ability_id>` parks a temp hero (reuse fighter/mage/cleric/elf_rogue art).
- **Paladin/Ranger:** 2 first-level slots at L1 in this PDF. Lay On Hands pool 5. Hunter’s Mark 2 free casts then slots. Searing Smite is a post-hit Bonus Action, not Concentration.
- **Druid:** Primal Order Warden. Produce Flame (BA) then Hurl Flame (Action). Wild Shape is L2.
- **HUD:** dedicated icons; compact bar reused; `effects[]` for the new timed / Concentration tags.

## Gaps left honest

Area playback (Sleep, Thunderwave, Burning Hands, Color Spray, Faerie Fire, Dancing Lights) stays disabled. Charm / Restrained / Beasts / Short Rest / objects-to-light are disabled. Dissonant Whispers does not force a flee Reaction. Shocking Grasp does not suppress Opportunity Attacks (OA unwired). Heroism’s Frightened immunity is not modeled. Weapon Mastery / Nick / Ritual Adept / Expertise are not buttons.

## User decision 2026-08-29 (character development)

Sandbox / pytest / `?check=` keep **one named loadout per class**. Do not swap the Wizard prepared four, Warden Druid, or single-target Magic Missile for tests.

Those kits are not the only forever rules. Later character creation must pick other valid SRD 5.2 L1 options (other prepared lists, Magician vs Warden, Magic Missile split, subclasses at L3, other class-list spells). Architecture: `engine-backend/srd/kits.py` (`ClassLoadout`, `CLASS_SPECS`, `register_loadout`, `Unit.granted_abilities` / `primal_order` / `divine_order` / `fighting_style` / `subclass` / `magic_missile_split` / `loadout_id`). Combat reads those fields; do not fork a frontend kit.

How to pick a variant later: set `class_kit`, optionally `loadout_id` (or overlay `granted_abilities` via `compose_bar`), plus order / style / subclass / `magic_missile_split`. Non-empty overlays survive `apply_sheet`. Grant only ids in `ABILITIES`. Magician / Thaumaturge extra cantrips are **not** auto-granted yet — `primal_order="magician"` only preserves the choice key.

Magic Missile split is a resolver mode (`CastAction.target_ids`) gated by `magic_missile_split` (sandbox False). HUD copy stays “all three darts hit one creature” unless the flag is on.

Fighter sheet AC is Chain Mail 16; **Defense +1** is applied from `fighting_style` so Archery later does not keep a baked +1. Archery / Great Weapon Fighting / Two-Weapon Fighting remain unwired. This PDF’s Fighting Style feats are those four only (no Protection). Paladin **Blessed Warrior** and Ranger **Druidic Warrior** are L2 extras (`fighting_style_extras`). This PDF ships **one subclass per class**, all L3.

Full remaining spell/subclass implementation is a later creator pass, not this kit freeze.


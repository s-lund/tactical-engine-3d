# Level 1 remaining class kits — ability contracts

Canonical PDF: `rules/SRD_CC_v5.2.pdf` (pin: `rules/README.md`). Legal: repo-root `NOTICE` / CC-BY-4.0. Do not re-grill PDF-locked numbers.

Sandbox duration clock (`user`, Cleric lock reused): each End Turn cycle = 1 round (~6 seconds). Concentration and non-Concentration timed buffs decrement at the **start of that controller’s side**. Components V/S/M ignored (`user`). Cover math unimplemented — do not fake Half Cover +2. Ritual n/a in this fight (`user`). Identity `id`/`label` are `common-sense` machine keys + PDF English names.

**Test vs later creator (user 2026-08-29):** the rows below are the **sandbox / pytest / `?check=` loadout**, not the only legal L1 build. Character creation must be able to select other PDF-valid options via `srd/kits.py` + unit choice fields. Do not change these defaults for tests.

Grill: `tactical_skills` was not in the session catalog. Engine adaptations were locked to the Cleric-kit precedents and the prompt’s out-of-scope list rather than blocking the pass. Documented below as `user`.

## Sandbox locks (`user` unless noted)

| Choice | Fill | Source |
| --- | --- | --- |
| Wizard cantrips | Fire Bolt (already live; stand-in for recommended Ray of Frost) + Light + Mage Hand | `user` + `pdf` (Fire Bolt is on the Wizard list) |
| Wizard prepared 4 of 6 recommended | Mage Armor, Magic Missile, Sleep, Thunderwave. Detect Magic / Feather Fall off the bar | `user` |
| Ritual Adept | not a HUD button | `user` |
| Druid Primal Order | Warden (martial analog of Cleric Protector). Wild Shape is L2 — skip | `pdf` + `user` |
| Weapon Mastery | L1 for Fighter/Rogue/Paladin/Ranger but unwired, no HUD button (Cleric Mace / no Sap pattern). No Nick dual-wield | `pdf` + `user` |
| Non-party demos | temp extra player units via `?check=` / `<ability_id>_demo=1`. Reuse sprites (`kind`) + `class_kit`. Do not delete the party. No new UnitKinds | `user` |
| Area/cone/cube | on the bar, disabled: “Area spells are not in this fight.” | `user` (Fog Cloud / area playback out of scope) |
| Utility no-ops | Light, Mage Hand, Detect Magic, Charm Person, Animal Friendship, Speak with Animals, Arcane Recovery — disabled with English reasons | `user` (Guidance pattern) |
| Ensnaring Strike | disabled “Restrained is not in this fight.” | `user` |
| Cunning Action | L2 — do not implement. Expertise / Thieves’ Cant: not HUD abilities | `pdf` |
| Subclasses | all L3 in this PDF (Sorcerer included). Innate Sorcery is the L1 sorcerer feature | `pdf` |
| Paladin/Ranger L1 slots | Features tables give **2** 1st-level slots at level 1 | `pdf` |
| Fighter Fighting Style Defense | sandbox loadout `fighting_style=defense`; sheet AC is Chain Mail 16, +1 applied from the style. Paladin/Ranger Fighting Style is L2. This PDF’s Fighting Style feats are Archery, Defense, Great Weapon Fighting, Two-Weapon Fighting (no Protection). Paladin Blessed Warrior / Ranger Druidic Warrior are L2 extras | `pdf` + `user` |
| Magic Missile | all 3 darts on **one** target unless `Unit.magic_missile_split` (PDF allows split; sandbox False). Resolver accepts `target_ids` | `pdf` + `user` |
| Sorcerous Burst | sandbox damage type Fire; exploding 8s up to CHA mod extra d8s | `pdf` + `user` |
| Bardic Inspiration | auto-spend on a **failed** attack roll (add d6 to the d20 total; skip nat 1). Duration 1 hour = 600 rounds | `pdf` + `user` |
| Produce Flame | BA lights flame; separate **Hurl Flame** action while `produce_flame` is on | `pdf` + `common-sense` |
| Searing Smite | enabled only after a **weapon hit this turn** (`last_weapon_hit_id`). Not Concentration in 5.2 | `pdf` + `user` |
| Hunter’s Mark | 2 free casts/LR (`hunters_mark_free`) then slots; +1d6 Force on weapon hits vs marked target | `pdf` |
| Demo ASI | +2 primary, +1 CON (Paladin STR+2 CHA+1; Ranger DEX+2 WIS+1) like party backgrounds | `user` |
| Standard Array by Class | Bard 8/14/12/13/10/15; Druid 8/12/14/13/15/10; Paladin 15/10/13/8/12/14; Ranger 12/15/13/8/14/10; Sorcerer 10/13/14/8/12/15 | `pdf` (Character Creation → Standard Array by Class) |

Shared rows for every ability below unless overridden: Ritual `n/a` (`user`); Components ignored (`user`); Cover `n/a` (`user`); Friendly fire `n/a` unless area (areas disabled); `reuse_key` = new stem unless noted; HUD group `spell` (`common-sense`); cancel / Esc / empty ground = no spend (`user`).

---

## Wizard (`Classes → Wizard`, Features table L1: Spellcasting, Ritual Adept, Arcane Recovery)

Prepared kit on the bar: Fire Bolt (live), Light, Mage Hand, Mage Armor, Magic Missile, Sleep, Thunderwave, Arcane Recovery. 3 cantrips / prepare 4 / 2 L1 slots (`pdf`).

### Mage Armor (`mage_armor`)

| Field | Fill | Source |
| --- | --- | --- |
| SRD name / section | Mage Armor; Spell Descriptions, `rules/SRD_CC_v5.2.pdf` | `pdf` |
| Kind / level / cost | spell / 1 / Action | `pdf` |
| Slot | 1st, consumed on legal cast only | `pdf` |
| Concentration / duration | no / 8 hours = 4800 rounds | `pdf` + `user` clock |
| Shape / range / targets | creature (unarmored), Touch, 1 | `pdf` |
| Resolution | AC becomes 13 + Dexterity modifier | `pdf` |
| Hybrid no-op | refuse if target is wearing armor | `pdf` + `common-sense` (kit armor) |

### Magic Missile (`magic_missile`)

| Field | Fill | Source |
| --- | --- | --- |
| SRD name / section | Magic Missile; Spell Descriptions | `pdf` |
| Kind / level / cost | spell / 1 / Action | `pdf` |
| Slot | 1st | `pdf` |
| Shape / range | three darts, 120 ft, automatic hit | `pdf` |
| Damage | 1d4+1 Force per dart; sandbox: all three on one target | `pdf` + `user` |
| Attack roll / Disadvantage | none; skip ranged-in-melee Disadvantage | `pdf` |

### Light, Mage Hand, Sleep, Thunderwave, Arcane Recovery

Stay on the bar. `disabled_reason` English (`user`). Sleep is a 5-ft Sphere Wisdom save → Incapacitated then Unconscious in **this** PDF (not a 2014 HP pool) — still disabled because area playback is missing. Thunderwave is a 15-ft Cube. Arcane Recovery is Short Rest, half Wizard level slots (`pdf`); no Short Rest in this fight.

Fire Bolt: already contracted in the Cleric pass.

---

## Fighter (`Classes → Fighter`, L1: Fighting Style, Second Wind, Weapon Mastery)

Fighting Style Defense already on the sheet (`pdf`). Weapon Mastery unwired (`user`).

### Second Wind (`second_wind`)

| Field | Fill | Source |
| --- | --- | --- |
| SRD name / section | Second Wind; Classes → Fighter → Level 1 | `pdf` |
| Kind | class_feature | `pdf` |
| Cost | Bonus Action | `pdf` |
| Slot | n/a | `pdf` |
| Uses | 2 / long rest (sandbox: 2/encounter) | `pdf` + `user` |
| Heal | 1d10 + Fighter level, cap `hp_max - hp` | `pdf` |
| Full HP | refuse before spend | `user` (Cure Wounds pattern) |
| Targets | self | `pdf` |

---

## Rogue (`Classes → Rogue`, L1: Expertise, Sneak Attack, Thieves’ Cant, Weapon Mastery)

Expertise / Thieves’ Cant / Weapon Mastery not HUD abilities. Cunning Action is **level 2** (`pdf`). Sneak Attack already live; do not retune (`user` / existing lock). Dagger stays Attack.

---

## Sorcerer (`Classes → Sorcerer`, L1: Spellcasting, Innate Sorcery. Subclass L3)

Cantrips: Light, Prestidigitation, Shocking Grasp, Sorcerous Burst. Prepared: Burning Hands, Detect Magic. 2 slots. 4 cantrips / 2 prepared (`pdf`).

### Innate Sorcery (`innate_sorcery`)

| Field | Fill | Source |
| --- | --- | --- |
| SRD name / section | Innate Sorcery; Classes → Sorcerer → Level 1 | `pdf` |
| Kind | class_feature | `pdf` |
| Cost | Bonus Action | `pdf` |
| Uses | 2 / long rest | `pdf` |
| Duration | 1 minute = 10 rounds, not Concentration | `pdf` + `user` clock |
| Effect | +1 spell save DC; Advantage on sorcerer spell attacks | `pdf` |

### Sorcerous Burst (`sorcerous_burst`)

| Field | Fill | Source |
| --- | --- | --- |
| SRD name / section | Sorcerous Burst; Spell Descriptions | `pdf` |
| Kind / cost | cantrip / Action | `pdf` |
| Attack | ranged spell attack, 120 ft | `pdf` |
| Damage | 1d8; sandbox type Fire; a face of 8 explodes another d8, up to CHA mod extra d8s | `pdf` + `user` |

### Shocking Grasp (`shocking_grasp`)

Melee spell attack, 1d8 Lightning (`pdf`). Opportunity Attack denial until the target’s next turn is **not** modeled (OA unwired) — documented gap, not faked.

Prestidigitation: cosmetic spark like Thaumaturgy (`user`). Light / Burning Hands / Detect Magic: disabled on-bar (`user`).

---

## Bard (`Classes → Bard`, L1: Bardic Inspiration, Spellcasting. Subclass L3)

Cantrips: Dancing Lights, Vicious Mockery. Prepared: Charm Person, Color Spray, Dissonant Whispers, Healing Word. 2 slots. Uses of Bardic Inspiration = Charisma modifier (minimum 1) (`pdf`).

### Bardic Inspiration (`bardic_inspiration`)

| Field | Fill | Source |
| --- | --- | --- |
| SRD name / section | Bardic Inspiration; Classes → Bard → Level 1 | `pdf` |
| Cost | Bonus Action | `pdf` |
| Range / targets | 60 ft, another creature (sandbox: ally, not self) | `pdf` + `user` |
| Die | d6 | `pdf` |
| Duration | 1 hour = 600 rounds | `pdf` + `user` clock |
| Spend | auto on a failed attack roll that is not a nat 1; add d6 to the d20 total | `pdf` + `user` |

### Vicious Mockery (`vicious_mockery`)

60 ft, Wisdom save, 1d6 Psychic, Disadvantage on the next attack (`pdf`). Sandbox: tag clears on that attack or at the start of the player side so goblins keep it through their enemy turn (`user`).

### Healing Word (`healing_word`)

Bonus Action, 60 ft, **2d4 + spellcasting modifier** (`pdf`). Heal cap as Cure Wounds.

### Dissonant Whispers (`dissonant_whispers`)

Wisdom save, 3d6 Psychic, half on success (`pdf`). Failed-save Reaction flee is **not** modeled — full damage still applies; document gap (`user`).

Dancing Lights / Charm Person / Color Spray: disabled on-bar (`user`).

---

## Paladin (`Classes → Paladin`, L1: Lay On Hands, Spellcasting, Weapon Mastery. Fighting Style L2)

2 L1 slots (`pdf`). Prepared: Heroism, Searing Smite. No Divine Sense in this Features table (`pdf`).

### Lay On Hands (`lay_on_hands`)

| Field | Fill | Source |
| --- | --- | --- |
| SRD name / section | Lay On Hands; Classes → Paladin → Level 1 | `pdf` |
| Cost | Bonus Action | `pdf` |
| Pool | 5 × Paladin level (sandbox 5) | `pdf` |
| Range | Touch | `pdf` |
| Slot | n/a (pool, not slots) | `pdf` |

### Heroism (`heroism`)

Action, Touch, Concentration, Immune to Frightened (not modeled), Temporary Hit Points = spellcasting modifier at the start of each of the target’s turns (`pdf`). Clock: start of that controller’s side (`user`).

### Searing Smite (`searing_smite`)

Bonus Action after a weapon hit (`pdf`). Extra 1d6 Fire now, then 1d6 Fire at the start of the target’s side, Constitution save ends. **Not** Concentration in this PDF (`pdf`). Sandbox enablement: `last_weapon_hit_id` this player turn (`user`).

---

## Druid (`Classes → Druid`, L1: Spellcasting, Druidic, Primal Order. Wild Shape L2)

Primal Order: Warden (`user`). Cantrips: Druidcraft, Produce Flame. Prepared: Animal Friendship, Cure Wounds, Faerie Fire, Thunderwave + Speak with Animals always (Druidic) (`pdf`). 2 slots.

### Produce Flame (`produce_flame`) + Hurl Flame (`hurl_flame`)

| Field | Fill | Source |
| --- | --- | --- |
| Light | Bonus Action, 10 minutes = 100 rounds, flame in hand | `pdf` + `user` clock |
| Hurl | Magic action, 60 ft, ranged spell attack, 1d8 Fire | `pdf` |
| Split | two HUD buttons; hurl disabled until flame is lit | `common-sense` |

Druidcraft: cosmetic like Thaumaturgy (`user`). Animal Friendship / Faerie Fire / Speak with Animals / Thunderwave: disabled on-bar (`user`). Cure Wounds reuses the Cleric resolver.

---

## Ranger (`Classes → Ranger`, L1: Spellcasting, Favored Enemy, Weapon Mastery. Fighting Style L2)

2 L1 slots (`pdf`). Hunter’s Mark always prepared, 2 free casts (`pdf`). Prepared: Cure Wounds, Ensnaring Strike + Hunter’s Mark.

### Hunter’s Mark (`hunters_mark`)

Bonus Action, 90 ft, Concentration, extra 1d6 Force when **you** hit the marked creature (`pdf`). Spend free uses first, then slots (`pdf`).

### Ensnaring Strike (`ensnaring_strike`)

Bonus Action after a weapon hit; Strength save or Restrained (`pdf`). Disabled: Restrained not in this fight (`user`).

---

## Art / playback (`common-sense` / existing locks)

Dedicated grimdark HUD icons under `assets/sprites/abilities/icons/`. Magic Missile / Hurl Flame reuse `mage_bolt` / `fire_bolt` orbs. No new area playback sheets. Compact HUD unchanged (`bottom-36`, `gridToWorld` / stand nudge locked).

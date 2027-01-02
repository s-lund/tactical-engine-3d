# SRD 5.2.1 → engine map

Cite `rules/SRD_CC_v5.2.1.pdf` (migrated from SRD 5.2 on 2027-01-02; pp. 5–208 unchanged, Magic Items A–Z pp. 209–253, Monsters pp. 254–364; see `docs/srd-5.2.1-migration.md`). Legal text: `NOTICE` and `rules/README.md`. Do not copy chapter prose here.

## Locked by SRD (do not re-grill)

These are in SRD 5.2. Implement them as written when that slice is built.

| Topic | SRD location (section) | Engine note |
| --- | --- | --- |
| Round down fractions | Playing the Game (opening) | Integer HP, damage, Speed squares |
| d20 tests | D20 Tests | Attack, save, ability check share one roller |
| Hit / crit / auto-miss | Attack Rolls → Rolling 20 or 1 | Nat 20 hits and crits; nat 1 misses |
| Advantage | Advantage/Disadvantage | Two d20s; they cancel; they do not stack |
| Proficiency | Proficiency | PB from level or CR |
| Action / Bonus / Reaction | Actions, Bonus Actions, Reactions | One of each; Reaction until start of next turn |
| Grid | Playing on a Grid | 1 square = 5 ft; **user-chosen Euclidean grid circle** (orthogonal step costs `1.0`, diagonal step costs `√2 ≈ 1.414`, Difficult Terrain doubles step cost, circular spell areas & ranged distances use Euclidean `hypot` radius; 5-ft melee/touch reach stays all 8 adjacent squares; no corner-clip through blocking terrain) |
| Turn structure | Combat → Your Turn | Move up to Speed **and** one action; break up movement around the action |
| Cover | Making an Attack → Cover | Half +2 AC and Dex saves; three-quarters +5; total prevents direct targeting; degrees do not stack. Source/target rays and authored declarations drive live math; a tint alone supplies no degree. |
| Ranged in melee | Ranged Attacks in Close Combat | Disadvantage if an enemy is within 5 ft and can see you |
| Melee reach | Melee Attacks | Default 5 ft (1 square) |
| Opportunity Attack | Opportunity Attacks | Trigger: seen creature **leaves your reach**; costs Reaction; Disengage / teleport / forced move do not provoke |
| Damage / crit dice | Damage Rolls, Critical Hits | Roll damage dice twice on a crit; add modifiers once |
| 0 HP | Dropping to 0 Hit Points | Monsters die at 0 unless treated as characters; PCs use death saves |
| Size / space | Creature Size and Space | Medium/Small = 1 square; Large = 2×2 |
| Occupied spaces | Moving around Other Creatures | Allies pass; enemy space is difficult terrain; cannot willingly end in occupied space |
| Skill / tool checks | D20 Tests; Skill Proficiencies | d20 + ability + PB once; Expertise doubles PB; Guidance +1d4 on matching checks |
| Expertise | Rules Glossary → Expertise; Rogue L1 | Two known skills; Bard Expertise is L2 and not this sandbox |
| Hide | Rules Glossary → Hide [Action] | DC **15** Dexterity (Stealth) while out of every enemy’s attack LOS; success → Invisible; the total is the find DC. Cover AC math is not this |
| Invisible | Rules Glossary → Invisible | Attack rolls against you have Disadvantage; yours have Advantage; ends on an attack roll, a Magic action, or a find — not merely walking into the open |
| Search / Passive Perception | Rules Glossary → Search [Action], Passive Perception | Search is Wisdom (Perception) vs stealth_dc; Passive = 10 + Perception bonus (Adv +5 / Disadv −5) |
| Guidance | Spell Descriptions → Guidance | Touch, Concentration, choose a skill, +1d4 on ability checks using that skill |
| Savage Attacker | Feats → Origin Feats | Once per turn on a weapon hit, reroll weapon damage dice and keep either set |

## Current sandbox vs SRD (gaps)

Core combat resolution, Magic Initiate, and sequential L1–L20 advancement are implemented in SRD 5.2.1 terms; remaining slice limits are tracked in `PLAN.md` and `CAPABILITIES.md`.

| Live engine | SRD 5.2.1 |
| --- | --- |
| d20 + attack bonus vs Armor Class (`resolve_attack` / `estimated_hit_chance` in `engine-backend/srd/attack.py`, wired via `engine-backend/combat.py`, verified in `engine-backend/tests/test_srd_combat.py`), including Advantage/Disadvantage, natural 20 crit / natural 1 auto-miss, and cover AC bonuses | Playing the Game → Attack Rolls, Advantage/Disadvantage; Combat → Making an Attack (`rules/SRD_CC_v5.2.1.pdf`) |
| Weapon/spell damage dice + ability modifier, doubled damage dice on critical hits, and typed damage with Resistance / Vulnerability / Immunity (`engine-backend/srd/attack.py`, `engine-backend/combat.py`, `engine-backend/tests/test_srd_combat.py`, `engine-backend/tests/test_combat_damage_reactions.py`); SRD flat-damage exceptions (e.g. Unarmed Strike) follow SRD | Playing the Game → Damage and Healing → Damage Rolls, Critical Hits, Damage Types, Resistance and Vulnerability, Immunity (`rules/SRD_CC_v5.2.1.pdf`) |
| Speed in feet ÷ 5 (usually 6 squares) plus one Action; Attack, Dash, Dodge, Hide, Search, and Disengage are live; Bonus Action **economy** is live (Shield of Faith, Cunning Action Dash / Hide / Disengage, Second Wind); Opportunity Attacks spend the Reaction | Speed in feet plus one Action (Attack, Dash, Dodge, Hide, Search, …); Dash grants extra movement equal to Speed; class Bonus Actions as written |
| Tiny / Incapacitated / two-size pass-through exceptions, Grappled speed/escape/dragging and source release are live | Moving around Other Creatures / Grappling / Grappled |
| Individual Initiative after normal formation confirmation; diagnostic side-turn fixtures retained; Champion Initiative/critical movement and Alert bonus/optional swap live | The Order of Combat / Initiative / Reactions; Feats → Alert. See docs/initiative-work.md, docs/combat-engine-work.md and docs/c1-class-features.md |
| Melee = one hop (all 8 adjacent squares); ranged Euclidean `hypot` radius (`euclidean_distance` in `engine-backend/combat.py:can_ranged_from()`) + LOS/cover; ranged-in-melee Disadvantage when an eligible hostile is adjacent **and can see you** | Reach 5 ft; weapon/spell range in feet; cover degrees alter AC/DEX saves (`rules/SRD_CC_v5.2.1.pdf`) |
| Zero HP has source-owned Unconscious, death counters, stable/dead and recovery state | Dropping to 0 Hit Points / instant death / death saves / stabilization |
| BM20: `hp_max` is the current maximum and `hp_max_reduction` records a drain; a maximum of 0 kills; a Long Rest restores it (`srd/drain.py`) | Hit Point Maximum of 0; Rules Glossary → Long Rest ("If your Hit Point maximum was reduced, it returns to normal") |
| BM20 v5 districts: exact Specter (Incorporeal Movement, Fly 50 ft. as ground movement, Life Drain) and Wight (Multiattack, save-based Life Drain); Poisoned Darts on a route | Monsters → Specter, Wight; Gameplay Toolbox → Traps → Poisoned Darts. See docs/adventure-candidates-v5.md |
| Sneak Attack on flank or behind (facing), **or** Advantage (including from Hide) | Advantage on the attack, or an ally within 5 feet (not Incapacitated) and no Disadvantage |
| L0–L9 spell kits, Spell Scrolls (L0–L9, pp. 241–242) and area playback are live (139/139 eligible L0–L2 spells, 42/42 L3 spells, 103/103 L4–L6 spells, and 36 implemented L7–L9 spells across 53/53 reconciled L7–L9 matrix rows; `srd/spell_matrix/`, `srd/c5_scrolls.py`, `tests/test_milestone_coverage.py`), with slots 1–9, Pact Magic, Mystic Arcanum L6–L9, saves, Concentration, area previews/lifetimes, and Rogue Thief L13 Use Magic Device; `starry_wisp` is a player-castable Bard/Druid cantrip in `ABILITIES` with its own dedicated projectile `sprites/projectiles/orb/starry_wisp/starry_wisp_spritesheet_1024x256.png`. Limits: 44 of the 52 L4–L6 exploration spells work only outside Blackmarsh districts (`TKT-145`), combat refuses Divination and Secret Chest although both have a casting time of Action (`TKT-147`), and 17 L7–L9 spells remain tracked as explicit deferred matrix gaps (`TKT-210`..`TKT-226`); see `docs/c5-l4-l6-spell-matrix.md` and `docs/c5-l7-l9-spell-matrix.md` | Spellcasting → Spell Slots, Casting a Spell, Concentration, Areas of Effect; Spell Descriptions; Magic Items → Spell Scroll (pp. 241–242, `rules/SRD_CC_v5.2.1.pdf`) |
| Core combat conditions are wired via source-owned status tracking (`engine-backend/srd/status.py`, `engine-backend/srd/effects.py`, `engine-backend/tests/test_srd_combat.py`): Blinded, Charmed, Frightened, Grappled, Incapacitated, Invisible, Paralyzed, Petrified, Poisoned, Prone, Restrained, Stunned, and Unconscious (with condition immunities, Calm Emotions / Heroism suppression, and contextual wake/escape/stand/stabilize actions) | Rules Glossary → Conditions (Blinded, Charmed, Frightened, Grappled, Incapacitated, Invisible, Paralyzed, Petrified, Poisoned, Prone, Restrained, Stunned, Unconscious; `rules/SRD_CC_v5.2.1.pdf`) |
| Hide remains source-owned concealment; normal combat shares sight, remembers terrain and stops on newly visible enemies; Fog Cloud obscures | Vision / Heavily Obscured / Hide. General lighting and every sense remain beyond this bounded observer model |
| Magic Initiate (Cleric, Druid, Wizard) is live: two cantrips + one always-prepared 1st-level spell with chosen INT/WIS/CHA casting ability, one free cast per Long Rest plus casting with owned spell slots, level-up spell replacement, and repeatable across distinct spell lists (`engine-backend/srd/magic_initiate.py`, `engine-backend/tests/test_c1_magic_initiate.py`). Bounded limits: forbids overlap with spells already known/prepared by class or another Magic Initiate grant, spends the free cast before an L1 slot at L1, and flags legacy Acolyte/Sage saves lacking choices for nonblocking review | Feats → Origin Feats → Magic Initiate (`rules/SRD_CC_v5.2.1.pdf`): two cantrips + one 1st-level spell 1/Long Rest |
| Portable individual character XP, explicit `level_up` confirmation, sequential L1–L20 advancement (120,000 → 355,000 XP, PB +5/+6, L7–L9 slots, Mystic Arcanum L7–L9) and all L13–L20 class & subclass features across all 12 SRD classes & 12 SRD subclasses (Barbarian/Berserker, Bard/Lore, Cleric/Life, Druid/Land, Fighter/Champion, Monk/Open Hand, Paladin/Devotion, Ranger/Hunter, Rogue/Thief, Sorcerer/Draconic, Warlock/Fiend, Wizard/Evoker), Ability Score Improvement (+2 or +1/+1 up to 20), and all 17 printed SRD 5.2 feats — including all 7 Level 19+ Epic Boons with ability cap 30 — are live (`engine-backend/srd/c5_tier4.py`, `engine-backend/game_c5_tier4.py`, `engine-backend/srd/epic_boons.py`, `engine-backend/game_epic_boons.py`, `engine-backend/srd/advancement_stats.py`, `engine-backend/adventure/resources.py`, `engine-backend/tests/test_c5_l13_l20_progression.py`, `engine-backend/tests/test_c5_l13_l20_classes.py`, `engine-backend/tests/test_epic_boon_feats.py`, `engine-backend/tests/test_milestone_coverage.py`). Remaining limits: class level/HP does not imply every high-level adventure journey is certified; non-core subclasses remain pending | Character Creation → Level Advancement (p. 23); Classes (pp. 27–83); Feats → Origin, General, Fighting Style, and Epic Boon Feats (pp. 86–88, `rules/SRD_CC_v5.2.1.pdf`) |

Presentation that stays engine-original (not SRD, not a rules deviation): isometric camera, 8-dir billboards, REST, `playback` timing, ground-XZ overlays, CRPG HUD portraits (`kind` → 3:4 bust).

## Build order

1. **Legal / source (done):** `NOTICE`, `rules/`, `AGENTS.md`, this map.
2. **Sheets + d20 + Action (done 2026-08-21):** `engine-backend/srd/`. Speed 6 squares. Attack spends the Action.
3. **Grid costs (done 2026-08-21):** diagonal enter 1; Difficult Terrain 2; pass allies / enemy space is DT; cannot willingly end stacked.
4. Action economy shipped: Dodge, Hide, Search, Disengage, Cunning Action Dash / Hide / Disengage, Opportunity Attacks (Reaction). *(Historical note: character-store leveling and L4 ASI were deferred here and are now shipped in item 12.)*
5. Cover degrees and AC/DEX-save math delivered in the 10 September E increment.
6. Shared tactical sight and new-enemy movement interruption delivered; adventure discovery remains separate.
7. Initiative shipped 9 September; Champion consumers added 10 September. Alert proficiency and optional Initiative Swap added with the C1 increment; see docs/c1-class-features.md.
8. Common mastery resolution and typed Resistance / Vulnerability / Immunity delivered. Mastery advancement, legacy backfill and Long Rest replacement cover the live weapon catalog; C1/C4 ten-class L1–L4 choices (including Magic Initiate in `engine-backend/srd/magic_initiate.py`, `engine-backend/tests/test_c1_magic_initiate.py`) are delivered.
9. **Spells & area playback (L0–L9 shipped; 17 L7–L9 matrix gaps tracked):** *(Historical target: originally tracked remaining class L1 kits and area playback while Starry Wisp shared `mage_bolt`.)* 139/139 eligible L0–L2 spells, 42/42 L3 spells, 103 L4–L6 spells, and 36 implemented L7–L9 spells (53/53 reconciled in `srd/spell_matrix/`, `tests/test_milestone_coverage.py`), L0–L9 Spell Scrolls, area playback/previews, and dedicated `starry_wisp` projectile art are live, with limits tracked in `docs/c5-l4-l6-spell-matrix.md` (`TKT-145`, `TKT-147`) and `docs/c5-l7-l9-spell-matrix.md` (`TKT-210`..`TKT-226`).
10. **Conditions (combat set shipped):** *(Historical target: originally tracked combat conditions beyond Hide's Invisible.)* Blinded, Charmed, Frightened, Grappled, Incapacitated, Invisible, Paralyzed, Petrified, Poisoned, Prone, Restrained, Stunned, and Unconscious are wired in `engine-backend/srd/status.py` and `engine-backend/srd/effects.py`.
11. Hero death saves/stabilization/recovery and instant death delivered; ordinary monsters die at 0.
12. **Character advancement (L1–L20 across all 12 classes & 12 SRD subclasses + all 17 SRD 5.2 feats shipped):** *(Historical target: originally deferred until after the battle sandbox read as 5E compatible.)* Portable individual XP, sequential L1–L20 advancement and all L13–L20 class & subclass features across all 12 classes, Ability Score Improvement, and all 17 printed SRD 5.2 feats (Origin, General, Fighting Style, and all 7 Level 19+ Epic Boons with ability cap 30) are live (`engine-backend/srd/c5_tier4.py`, `engine-backend/game_c5_tier4.py`, `engine-backend/srd/epic_boons.py`, `engine-backend/game_epic_boons.py`, `engine-backend/srd/advancement_stats.py`, `engine-backend/adventure/resources.py`, `engine-backend/tests/test_c5_l13_l20_progression.py`, `engine-backend/tests/test_c5_l13_l20_classes.py`, `engine-backend/tests/test_epic_boon_feats.py`, `engine-backend/tests/test_milestone_coverage.py`). Non-core subclasses remain pending.

## Sandbox roster

Locked 2026-08-21: level 1 Fighter / Wizard / Cleric / Wood Elf Rogue (standard array + background). Enemies: Goblin Warrior math for spear/club; shaman is a 5E-compatible Warrior body with WIS 14 and Starry Wisp (no Shaman class in the SRD). Sandbox also spawns three SRD Skeletons (`kind: skeleton`, Shortsword) with the goblin warband — not a Cover/Initiative slice and not a `?check=` demo.

## Code layout when the next slice starts

Keep SRD math in the Python backend. Suggested package:

- `engine-backend/srd/` — dice, attack/save resolution, sandbox sheets
- Point those modules at repo-root `NOTICE` (URI satisfies CC-BY “reasonable manner”); do not paste the full legal page into every file

Visualizer stays dumb: it still paints backend lists. New fields (AC, d20 roll, damage dice) are optional display of backend results, not a second rules engine.

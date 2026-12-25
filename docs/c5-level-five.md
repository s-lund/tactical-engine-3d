# C5 — Level 5 Progression Across All 10 Classes & Iconic Level 3 Spells

Rules authority: `rules/SRD_CC_v5.2.pdf` (see `NOTICE` for verbatim CC-BY-4.0 attribution). Presentation choices (HUD icons, 3D area VFX, decision prompts, and the `?check=c5` diagnostic showcase) follow classic CRPG / Baldur's Gate 3 conventions without altering SRD 5.2 rules.

## Delivered Scope (5 December 2026)

### 1. Level 5 Advancement for All 10 Supported Classes
Expanded `LEVEL_FIVE_SUBCLASSES` (`engine-backend/adventure/progression.py`), `srd/spell_access.py`, `adventure/advancement.py`, `adventure/resources.py`, and `adventure/world.py` (`level_cap = 5`) from the initial BM26–BM28 quartet slice to all 10 supported classes:

- **Fighter (Champion):** Extra Attack (2 attacks/Attack action), Tactical Shift, +3 Proficiency Bonus, L5 HP gain.
- **Barbarian (Berserker):** Extra Attack (2 attacks/Attack action), Fast Movement (+10 ft / +2 squares when not wearing Heavy armor; `srd/c5_classes.py`, `srd/mastery.py`), 3 Rage capacity.
- **Paladin (Devotion):** Extra Attack, 4×L1 and 2×L2 spell slots, 6 prepared spells, subclass spells (`Aid`, `Zone of Truth`), **Faithful Steed** (`Find Steed` always prepared + 1 free cast/Long Rest, Large 2×2 Otherworldly Steed with Celestial Healing Touch / Fey 60-ft Fey Step / Fiend Fell Glare and Life Bond healing sharing).
- **Ranger (Hunter):** Extra Attack, 4×L1 and 2×L2 spell slots, 6 prepared spells, 3 free `Hunter's Mark` casts/Long Rest.
- **Rogue (Thief):** Uncanny Dodge, 3d6 Sneak Attack, Cunning Strike.
- **Wizard (Evoker):** 2×L3 slots, 9 prepared spells, L3 Arcane Recovery (`arcane_recovery_options_l3` / `use_arcane_recovery(..., third=...)`), **Memorize Spell** (swap 1 prepared spell from spellbook on Short Rest).
- **Cleric (Life Domain):** 2×L3 slots, 9 prepared spells, Sear Undead, `Mass Healing Word` + `Revivify`.
- **Druid (Circle of the Land):** 2×L3 slots, 9 prepared spells, Land Spells L5 (`Arid: Fireball`, `Polar: Sleet Storm`, `Temperate: Lightning Bolt`, `Tropical: Stinking Cloud`), **Wild Resurgence** (`wild_resurgence_shape` 1/turn slot→Wild Shape when empty; `wild_resurgence_slot` 1/Long Rest Wild Shape→L1 slot).
- **Bard (College of Lore):** 2×L3 slots, 9 prepared spells, d8 Bardic Inspiration & Cutting Words (`bard_checks.py`), **Font of Inspiration** (refill Bardic Inspiration on Short Rest + No-Action slot→Inspiration conversion).
- **Sorcerer (Draconic Sorcery):** 2×L3 slots, 9 prepared spells, 5 Sorcery Points, Sorcerous Restoration, `Fireball` + `Fear` + `Fly`.

### 2. Full Cantrip L5 Scaling
Added `Hurl Flame` (`Produce Flame`, p. 156), `Starry Wisp` (p. 166), and `Vicious Mockery` (p. 172, 1d6 → 2d6) to `srd/c5_cantrips.py` alongside existing L5 damaging cantrips.

### 3. Iconic Level 3 Spell Roster (20 L3 Spells Total + Find Steed)
Added 15 new SRD 5.2 Level 3 spells alongside the existing 5 (`Fireball`, `Fear`, `Fly`, `Mass Healing Word`, `Revivify`) in `engine-backend/srd/c5_l3_spells.py` and `engine-backend/game_c5_l3.py`:

| Spell | SRD 5.2 Mechanics Wired |
|---|---|
| **Spirit Guardians** | 15-ft Emanation following caster (allies exempt), Radiant/Necrotic modal choice, enemy half-Speed inside, 3d8 WIS save (half on success) on entry or turn end (once per turn). |
| **Lightning Bolt** | 100-ft × 5-ft Line, 8d6 Lightning (DEX save for half). |
| **Haste** | Concentration; +2 AC, doubled Speed, DEX save Advantage, 1 extra Haste Action (max 1 weapon attack or Dash/Disengage/Hide/Use), 1-round Lethargy (Speed 0, Incapacitated) when ended. |
| **Counterspell** | 60-ft seen-caster Reaction prompt (`tactical_checks.py`), CON save vs spell DC or cast dissipates with no effect. |
| **Hypnotic Pattern** | 30-ft Cube within 120 ft (non-Verbal), WIS save or Charmed + Incapacitated + Speed 0 until damaged or woken via `Shake Awake`. |
| **Sleet Storm** | 20-ft-radius Cylinder within 150 ft, Heavily Obscured Difficult Terrain, douses exposed flames, DEX save on entry/turn-start or Prone + lose Concentration. |
| **Stinking Cloud** | 20-ft-radius Heavily Obscured Sphere within 90 ft (dispersed by `Gust of Wind`), CON save at turn start or Poisoned + no Action/Bonus Action. |
| **Call Lightning** | 3d10 Lightning within 5 ft of target point (DEX save half), repeatable via `Call Lightning Bolt` Magic Action while concentrating. |
| **Slow** | Up to 6 creatures in 40-ft Cube; WIS save or half Speed, −2 AC, −2 DEX saves, no Reactions, Action *or* Bonus Action only, max 1 attack, repeatable WIS save at turn end. |
| **Dispel Magic** | Auto-ends L≤3 spell effects & areas on a creature or point. |
| **Vampiric Touch** | Melee spell attack for 3d6 Necrotic + heal half damage dealt; repeatable via `Vampiric Touch Strike` while concentrating. |
| **Beacon of Hope** | Allies within 30 ft gain WIS & Death save Advantage and maximized healing dice. |
| **Protection from Energy** | Touch; modal choice grants Acid, Cold, Fire, Lightning, or Thunder Resistance. |
| **Daylight** | 60-ft Bright Light sphere; dispels L≤3 Darkness areas. |
| **Bestow Curse** | Touch; WIS save or chosen curse mode (ability Disadvantage, attack Disadvantage vs caster, turn-start WIS save waste, or +1d8 Necrotic on caster hits/spells). |

### 4. HUD Art, 3D VFX & Diagnostic Showcase
- Generated and indexed 17 hand-painted 256×256 HUD icons in `assets/sprites/abilities/icons/` (`assets_index.json`, `map-visualizer/lib/generated-assets.ts`).
- Added 3D animated persistent area VFX in `map-visualizer/components/PersistentAreas.tsx` (`SpiritGuardiansTile`, `SleetStormTile`, `StinkingCloudTile`, `DaylightTile`) and impact colors in `map-visualizer/components/ImpactVfx.tsx`.
- Added `?check=c5` showcase arena (`engine-backend/game_demos.py`, `demo_catalog.py`) with L5 Life Cleric, Evoker Wizard, Devotion Paladin, and Circle of the Land Druid.

## Verification Scope
- **Backend unit & regression tests:** `tests/test_c5_level_five.py` (36 passed), `tests/test_advancement.py` (11 passed), plus 680+ progression/C1/C2/C4/BM26–BM28/W4 tests passed.
- **Static, contract, asset & frontend verification:** `scripts/verify.py --without-backend` passed (1,060/1,060 decoded images, all authoring/procedure freezes, 251 capability entries, 135 C2 eligible spell rows, strict TypeScript, zero ESLint warnings, all 9 frontend assertion suites).
- **Live isolated Playwright playtest + PNG visual inspection:** Ran isolated backend (`8085`) + frontend (`3085`) against `?check=c5` at 1440×900 with 0 console/page/HTTP errors; visually inspected all 8 captured PNGs covering Cleric L3 spells, Spirit Guardians decision modal icon + 3D emanation (yaw 0 & yaw 1), Wizard L3 spells + Sleet Storm 3D VFX, Paladin Faithful Steed Large 2×2 Celestial Steed summon, and Druid Wild Resurgence abilities.
- **Not yet exercised (at 5 December 2026 baseline):** Levels 6–12 campaign progression bands, remaining L3 spells, and L4–L6 spells — subsequently completed and live-verified on 6 December 2026; see [docs/c5-progression.md](c5-progression.md). Hosted GitHub Actions CI is skipped with `[skip ci]` per the pre-2027-01-01 policy.

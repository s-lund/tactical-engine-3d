# Level 7–9 Spell Coverage Matrix & Reconciliation (`TKT-207`..`TKT-226`)

Canonical rules authority: **Classes → `<Class>` Spell List** (pp. 34–81), **Warlock Mystic Arcanum** (pp. 74–76), **Bard Level 20 Words of Creation** (p. 33), **Spellcasting → Casting a Spell → Longer Casting Times** (p. 105), and **Spell Descriptions** (pp. 108–176) in `rules/SRD_CC_v5.2.pdf` (SRD 5.2; verbatim CC-BY-4.0 attribution in [NOTICE](../NOTICE)).

## 1. Machine-Readable Matrix & Validator

- **PDF facts (generated, never hand-edited):** [engine-backend/srd/spell_matrix/facts.json](../engine-backend/srd/spell_matrix/facts.json), extended from L4–L6 (103 spells) to **L4–L9 (156 spells)** by [engine-backend/srd/spell_matrix/extract.py](../engine-backend/srd/spell_matrix/extract.py) straight from `rules/SRD_CC_v5.2.pdf` (zero discrepancies between class spell tables and Spell Descriptions).
- **Per-spell maintained rows (156 files total: 103 L4–L6 + 53 L7–L9):** `engine-backend/srd/spell_matrix/rows/<spell_id>.json`.
- **Validator & CLI:** [engine-backend/srd/spell_matrix/__init__.py](../engine-backend/srd/spell_matrix/__init__.py) (`uv run --project engine-backend --locked python -m srd.spell_matrix --table`).
- **Automated reconciliation suites:** [engine-backend/tests/test_spell_matrix_l4_l6.py](../engine-backend/tests/test_spell_matrix_l4_l6.py) and [engine-backend/tests/test_spell_matrix_l7_l9.py](../engine-backend/tests/test_spell_matrix_l7_l9.py).

## 2. Level 7–9 Reconciled Counts (53 Spells)

| Level | PDF (`SRD_CC_v5.2.pdf`) | Implemented (`srd/spells_l7_l9/`) | Implemented (`srd/c5_tier4.py`) | Total Implemented | Explicit `gap` Rows | Closeout Owner |
| --- | ---: | ---: | ---: | ---: | ---: | --- |
| Level 7 | 20 | 11 | 1 (`etherealness`) | **12** | 8 (`TKT-210`..`TKT-217`) | `TKT-207` |
| Level 8 | 17 | 13 | 0 | **13** | 4 (`TKT-218`..`TKT-221`) | `TKT-208` |
| Level 9 | 16 | 11 (incl. `wish`) | 0 | **11** | 5 (`TKT-222`..`TKT-226`) | `TKT-209` |
| **Total L7–L9** | **53** | **35** | **1** | **36** | **17** | — |

### Implemented Spells (36)

- **Level 7 (12):** `arcane_sword`, `conjure_celestial`, `delayed_blast_fireball`, `divine_word`, `etherealness`, `finger_of_death`, `fire_storm`, `forcecage`, `prismatic_spray`, `regenerate` *(1-min exploration + combat turn-start regen + Wish)*, `resurrection` *(1-hr exploration + Wish)*, `reverse_gravity`.
- **Level 8 (13):** `antimagic_field`, `antipathy_sympathy` *(1-hr exploration + combat aura + Wish)*, `befuddlement`, `dominate_monster`, `earthquake`, `glibness`, `holy_aura`, `incendiary_cloud`, `maze`, `mind_blank`, `power_word_stun`, `sunburst`, `tsunami` *(1-min exploration + moving wave + Wish)*.
- **Level 9 (11):** `foresight` *(1-min exploration + combat D20 hooks)*, `mass_heal`, `meteor_swarm`, `power_word_heal`, `power_word_kill`, `prismatic_wall`, `storm_of_vengeance`, `time_stop`, `true_resurrection` *(1-hr exploration)*, `weird`, `wish` *(primary SRD 5.2 mode: duplicates any implemented L0–L8 spell without slot, component, or casting-time costs and with no Wish stress)*.

### Explicit Gap Rows (17 Deferred Open-Ended / Extraplanar / Domain / Polymorph Spells)

| Level | Spell ID | Ticket | Why Deferred (`needs_decision`) |
| --- | --- | --- | --- |
| 7 | `magnificent_mansion` | `TKT-210` | Extradimensional rest hub & 100 servants |
| 7 | `mirage_arcane` | `TKT-211` | 1-square-mile 10-day tactile terrain rewrite |
| 7 | `plane_shift` | `TKT-212` | Multi-plane travel graph & tuned forks |
| 7 | `project_image` | `TKT-213` | 500-mile cross-region illusory avatar |
| 7 | `sequester` | `TKT-214` | Indefinite stasis with free-form end trigger |
| 7 | `simulacrum` | `TKT-215` | Permanent half-HP snow duplicate roster lifecycle |
| 7 | `symbol` | `TKT-216` | Persistent location rune trap & open-ended trigger |
| 7 | `teleport` | `TKT-217` | Overworld familiarity mishap table |
| 8 | `animal_shapes` | `TKT-218` | Party-wide repeating Beast-form picker |
| 8 | `clone` | `TKT-219` | 120-day remote vessel gestation resurrection |
| 8 | `control_weather` | `TKT-220` | 5-mile multi-hour weather simulation layer |
| 8 | `demiplane` | `TKT-221` | Persistent extradimensional room storage registry |
| 9 | `astral_projection` | `TKT-222` | Astral Plane silver-cord travel layer |
| 9 | `gate` | `TKT-223` | Interplanar portal & true-name entity directory |
| 9 | `imprisonment` | `TKT-224` | Permanent five-mode containment & custom end clause |
| 9 | `shapechange` | `TKT-225` | Full bestiary CR-bounded form switching retaining features |
| 9 | `true_polymorph` | `TKT-226` | Permanent Creature↔Object / Creature↔Creature replacement |

## 3. Architectural Contracts & Bounded Adaptations

1. **Longer Casting Times (SRD 5.2 p. 105):** The 6 implemented spells with 1-minute or 1-hour casting times (`regenerate`, `resurrection`, `antipathy_sympathy`, `tsunami`, `foresight`, `true_resurrection`) are disabled in direct combat with exact SRD reasons, cast in exploration via `adventure/world_spells_l7_l9/exploration.py` (and bridged into Blackmarsh districts via `adventure/district_w5_spells.py` & `adventure/district_w4.py` for all 11 L7–L9 exploration spells), carry their ongoing effects into combat, and L7–L8 ones are directly castable as 1 Action in combat via `Wish`.
2. **Primary SRD Mode of `Wish` (p. 175):** Implemented as a 3-step cancel-safe prompt (Level `0..8` → Spell → Target/Aim) that spends one 9th-level slot and invokes the real backend resolver for any implemented L0–L8 spell without needing slots, components, or longer casting times, and without triggering Wish stress. Off-list free-form reality wishes remain outside deterministic engine scope.
3. **Warlock Mystic Arcanum (pp. 74–76) & Bard Words of Creation (p. 33):** Every Warlock L7–L9 spell records `warlock/mystic_arcanum@13/15/17` in `grants` and `mystic_arcanum` in `access.restrictions`; `power_word_heal` and `power_word_kill` record `bard/words_of_creation@20` and allow targeting two creatures within 10 feet for Level 20 Bards.
4. **Module Layout:**
   - `engine-backend/srd/spells_l7_l9/`: pure catalog, specs, class lists, dynamic follow-ups, enablement guards.
   - `engine-backend/game_spells_l7_l9/`: combat resolvers (`l7_spells.py`, `l8_spells.py`, `l9_spells.py`, `_common.py`) and lifecycle/attack/spell/teleport/movement hooks.
   - `engine-backend/adventure/world_spells_l7_l9/`: exploration actions & clock ticking.
   - `assets/sprites/abilities/icons/<spell_id>.png`: dedicated 256×256 RGBA HUD icons for all 36 implemented L7–L9 spells.
   - 3D VFX in `map-visualizer/components/ImpactVfx.tsx`, `PersistentAreas.tsx`, `game-godot/scripts/look.gd`, and `areas.gd`.

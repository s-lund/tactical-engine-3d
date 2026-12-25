# C1 & C4 — Ten-class L1–L4 progression acceptance

Accepted **3 December 2026** for the ten SRD 5.2 single classes through character level 4: **Barbarian, Bard, Cleric, Druid, Fighter, Paladin, Ranger, Rogue, Sorcerer, and Wizard**. Canonical rules: `rules/SRD_CC_v5.2.pdf`; license and attribution: [NOTICE](../NOTICE).

## Scope & retained boundaries

- **Accepted scope:** Character Creator options and recommendations → saved character / named `SavedParty` → Drowned Mill entry → sequential L1→L2→L3→L4 advancement with spent resources never refunded → feature-specific Short Rest and Long Rest recovery → nonblocking legacy same-level reviews with atomic stale/invalid rejection → durable save/reload (`WorldSnapshot` + `JsonStore`) → cross-adventure departure to Hollowbeck → reconstructed L4 combat activation across all ten classes.
- **Retained explicit boundaries (not claimed closed):**
  - **C3 (user-deferred):** Druid Wild Shape currently supports Wolf form only; expanded Beast forms remain deferred and are truthfully disclosed on Druid L2+ advancement reviews.
  - **Remaining W4:** 28 exploration/ritual utility spells (`13` disabled with icons + `15` missing without icons), Blackmarsh district W4 extensions, and authored NPC/guard reactions to disguises/noise/casting remain open in W4 (7 core utility spells, Primal Knowledge exploration checks, and the 3 cantrip consumers shipped in W4 Batches 1–2).
  - **Later scope:** Monk, Warlock, species innate spells (`Hellish Rebuke`), Wizard scroll transcription, and L5+ progression outside the C5 Blackmarsh quartet (`Fighter/Champion`, `Sorcerer/Draconic`, `Cleric/Life`, `Rogue/Thief`).

## Defects caught and fixed during acceptance

1. **Created Bard `bardic` Inspiration capacity (`engine-backend/srd/character.py`):** `unit_from_character` ran `apply_sheet` before copying `record.charisma`, leaving created Bards at the sandbox CHA 16 default (`3` uses) instead of `max(1, ability_modifier(record.charisma))`. Fixed immediately after setting `unit.charisma`.
2. **Ranger L2 Deft Explorer language sync (`engine-backend/adventure/world.py`):** `LevelUpAction` previously synced `slot.record.languages` only for `rogue`, dropping Ranger's two Deft Explorer languages from `slot.record`. Now synced unconditionally for all classes.
3. **SavedParty capture & Hollowbeck L4 entry cap (`engine-backend/parties.py`):**
   - `capture()` now copies `level_four_feat`, `hunter_rest_pending`, `hp_max_reduction`, `familiar_state`, and all six ability scores (`strength`..`charisma`) from durable `Unit`s to `SavedParty.members`.
   - `begin_adventure()` raised `entry_earned_levels` cap from `min(3, ...)` to `min(4, ...)` so an earned-L4 party entering Hollowbeck retains earned L4 before Hollowbeck's final settlement.
4. **L4 ASI / Grappler off-hand weapon recalculation (`engine-backend/srd/advancement_stats.py`):** `apply_increases` now updates `unit.offhand_profile['attack_bonus']` and `damage_modifier` alongside main-hand bonuses when STR/DEX modifiers change.
5. **Truthful readiness, previews & sheet summaries (`srd/character.py`, `srd/c1_choices.py`, `srd/kits.py`, `adventure/advancement.py`, `map-visualizer/components/CharacterSummary.tsx`, `scripts/capabilities.py`):**
   - Cleared stale `UNWIRED_REASON["thaumaturge"]` ("Thaumaturge extra cantrip is not granted yet.") and stale `CLASS_SPECS` `subclasses_unwired` / `unwired_l1` entries across all ten classes.
   - Updated Sorcerer Metamagic choice label from `'Metamagic (Subtle has no component consumer yet)'` to `'Metamagic'`.
   - Replaced Druid's stale `'Subclass coverage is incomplete'` limitation with the exact C3 boundary (`'Wild Shape currently supports Wolf form only (expanded Beast forms remain deferred C3).'`).
   - Added truthful SRD 5.2 L1–L4 `class_features()` summaries for all ten classes in `adventure/advancement.py` (both level-up previews and attained character sheets).
   - Extended `CharacterRecord` (`map-visualizer/lib/frame.ts`) and `CharacterSummary.tsx` to display progressed `subclass`, `level_four_feat`, `hunters_prey`, `mastery_weapons`, and `metamagic_choices`.
   - Updated `scripts/capabilities.py` boundary notes and regenerated `CAPABILITIES.md`.

## Local verification evidence

- **New ten-class acceptance suite:** `engine-backend/tests/test_c4_ten_class_acceptance.py` — **14 passed** (creator catalog/specs, parametrized all-10-class full L1→L4 + save/reload + Hollowbeck transfer + live combat use, feature-specific Short/Long Rest recovery across all classes, L4 ASI offhand/Bardic/Draconic derived stats, and legacy nonblocking pending reviews).
- **Affected backend suites:** **439 passed** across 25 backend test files (24 suites in sandbox + `test_party_persistence.py` and `test_c4_ten_class_acceptance.py`; `test_w4_utility_spells.py` passed 10/10 in isolation).
- **Static, inventory, asset, schema & freeze checks:** `scripts/capabilities.py` (210 catalog entries), `scripts/c2_inventory.py` (135 rows), `scripts/import_capabilities.py`, `scripts/text_assets.py`, `scripts/validate_assets.py`, `scripts/sync_assets.py`, `scripts/qa_fixtures.py`, `scripts/sync_agent_config.py`, all 8 adventure candidate schemas, and all 10 authoring freezes passed.
- **Frontend checks:** TypeScript (`tsc --noEmit`), ESLint (`--max-warnings 0`), and all **9 frontend assertion suites** passed.
- **Live isolated Playwright playtest & visual inspection (`127.0.0.1:3075` / `127.0.0.1:8075`, disposable `ENGINE_DATA_DIR`, 0 console/page/HTTP errors):**
  - Inspected `c4_creator_cleric.png`: Creator Class step shows `Cleric` → `Divine Order: Thaumaturge` with no stale unwired warning.
  - Inspected `c4_druid_levelup_l3.png` & `c4_druid_l4_sheet.png`: Real sequential UI level-up L1→L2→L3→L4 for `Rowan Solo` (Druid), showing truthful Circle of the Land / Land's Aid / Wild Companion gains and C3 Wolf-only limitation.
  - Inspected `c4_druid_l4_saved_party_summary.png` & `c4_druid_l4_hollowbeck.png`: `Saved parties` expanded `CharacterSummary` displays Level 4, `Circle Of The Land`, `Ability Score Improvement`, `Herbalism Kit`, `Druidic`, and spells; real UI departure to Hollowbeck arrives in `The Kettle and Crow` at Level 4.
  - Inspected `c4_sorcerer_metamagic_l2.png`: Real L2 Sorcerer review shows `Metamagic · 2/2` with all ten options cleanly laid out and no stale Subtle warning.
  - Inspected `c4_mill_nonquartet_explore.png`, `c4_nonquartet_combat_1440.png`, and `c4_nonquartet_combat_1280.png`: Four-hero non-quartet party (`Barbarian`, `Bard`, `Druid`, `Paladin`) in Mill Floor exploration and 15×15 Sandbox combat (deployment confirmed, Initiative tie chooser cleanly framed at both `1440×900` and `1280×720`).
- **Hosted CI:** Not run yet (no push executed in this session).

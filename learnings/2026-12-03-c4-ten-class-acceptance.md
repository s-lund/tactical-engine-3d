# C1/C4 Ten-Class L1–L4 Acceptance — Bugs Caught & Fixed

Date: 2026-12-03

## Bugs caught during ten-class acceptance

1. **Created Bard `bardic` Inspiration capacity stuck at sandbox default (`3`):**
   - **Root cause:** In `engine-backend/srd/character.py` (`unit_from_character`), `apply_sheet()` ran before `unit.charisma = record.charisma`, initializing `unit.feature_uses["bardic"]` from the sandbox Bard's CHA 16 (`3`) rather than the created character's actual Charisma modifier.
   - **Fix:** Recompute `unit.feature_uses["bardic"] = max(1, ability_modifier(unit.charisma))` immediately after copying `record.charisma` onto `unit`.

2. **Ranger L2 Deft Explorer languages dropped from `slot.record` on level-up:**
   - **Root cause:** `engine-backend/adventure/world.py` guarded `slot.record.languages = list(upgraded.languages)` behind `if upgraded.class_kit == "rogue":`, omitting Ranger's two Deft Explorer languages.
   - **Fix:** Sync `slot.record.languages = list(upgraded.languages)` unconditionally for all classes (matching `adventure/district_progression.py`).

3. **Earned Level 4 capped to 3 on Hollowbeck entry & incomplete `SavedParty` member sync:**
   - **Root cause:** `engine-backend/parties.py` still capped `world.entry_earned_levels` at `min(3, ...)` from the pre-L4 era and omitted `level_four_feat`, `hunter_rest_pending`, `hp_max_reduction`, `familiar_state`, and ability scores from `capture()`'s direct `unit`→`member` sync loop.
   - **Fix:** Raised `entry_earned_levels` cap to `min(4, ...)` and synced all durable build/stat fields in `capture()`.

4. **L4 ASI / Grappler missed `unit.offhand_profile`:**
   - **Root cause:** `engine-backend/srd/advancement_stats.py` (`apply_increases`) updated `unit.attack_bonus` and `unit.damage_modifier` for the main-hand weapon, leaving two-weapon `unit.offhand_profile` attack/damage bonuses stale until re-entry.
   - **Fix:** Apply the matching STR/DEX modifier delta to `unit.offhand_profile['attack_bonus']` and `damage_modifier` when present.

5. **Stale readiness disclosures across Creator, Level-Up, and `CAPABILITIES.md`:**
   - Removed stale `UNWIRED_REASON["thaumaturge"]`, stale `'Metamagic (Subtle has no component consumer yet)'` label, stale `CLASS_SPECS` `subclasses_unwired` / `unwired_l1` entries, and stale Druid `'Subclass coverage is incomplete'` text (replaced with explicit C3 Wolf-only Wild Shape limitation); added full L1–L4 `class_features()` sheet summaries for all ten classes and regenerated `CAPABILITIES.md`.

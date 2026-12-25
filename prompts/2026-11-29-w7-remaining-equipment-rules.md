# W7 Remaining Equipment & Typed SRD 5.2 Trap Rules

**Date:** 29 November 2026
**Branch:** `codex/blackmarsh-parallel`
**Image generations used:** 0

## User prompt & resolved design decisions
- User selected: `W7 Remaining Equipment Rules next`.
- Resolved decisions via grill:
  1. **Combat draw/stow & Shield timing (A1):** Single-weapon draw/stow is free once per turn (plus explicit combat Draw / Stow / Shield controls in `CombatWeaponSets`); 2-weapon set swaps and Shield don/doff spend an Action (`Utilize`), preserving accepted P6 preset tests.
  2. **Armor rules (A2):** Full SRD 5.2 armor package — allow equipping untrained armor (STR/DEX D20 Test Disadvantage + no spellcasting) & untrained Shield (`+0` AC), plus `Chain Mail` STR 13 speed penalty (`-10 ft`) and Stealth Disadvantage.
  3. **Armor don/doff timing (A3):** Block body armor changes in combat with explicit SRD 5.2 minute timing reasons (`Light 1/1m`, `Medium 5/1m`, `Heavy 10/5m`) and show timing notes in `EquipmentPanel`, while keeping exploration armor swaps at `0` elapsed rounds.
  4. **Broader SRD 5.2 traps (A4):** Add a reusable typed SRD 5.2 trap engine in `WorldSession` (`poisoned_needle`, `falling_net`, `hidden_pit`, `spiked_pit`, `collapsing_roof`, `fire_casting_statue`, `poisoned_darts`) with saves, typed damage/resistances, timed conditions, resets, search/study/disarm/escape actions, and W4 spell hooks (`Find Traps`, `Detect Magic`, `Knock`, `Mage Hand`), leaving Mill & Hollowbeck stories unchanged.

## Key files
- New: `engine-backend/srd/w7_equipment.py`, `engine-backend/srd/traps.py`, `engine-backend/adventure/traps.py`, `engine-backend/tests/test_w7_remaining_rules.py`, `learnings/2026-11-29-w7-equipment-double-ac-delta.md`.
- Updated: `engine-backend/adventure/equipment.py`, `engine-backend/adventure/ir.py`, `engine-backend/adventure/world.py`, `engine-backend/adventure/w4_spells.py`, `engine-backend/srd/character.py`, `engine-backend/srd/components.py`, `engine-backend/srd/saves.py`, `engine-backend/combat.py`, `engine-backend/game.py`, `engine-backend/game_initiative.py`, `engine-backend/tests/test_f4_lighting.py`, `map-visualizer/lib/equipment.ts`, `map-visualizer/components/EquipmentPanel.tsx`, `map-visualizer/components/CombatWeaponSets.tsx`, `map-visualizer/components/BattleHUD.tsx`, `map-visualizer/app/page.tsx`.
- Frozen files untouched: `gear.py`, `srd/equipment.py`, `srd/checks.py`, `srd/sheets.py`, and all Blackmarsh campaign/district files (10/10 authoring freeze checks pass).

## Rules baseline
System Reference Document 5.2 (`rules/SRD_CC_v5.2.pdf`): Equipment → Armor / Armor Training / Donning and Doffing / Strength / Stealth (p. 92); Rules Glossary → Armor Training / Attack [Action] (Equipping and Unequipping Weapons) / Utilize [Action] (pp. 177, 191); Gameplay Toolbox → Traps (pp. 199–201). Verbatim attribution in `NOTICE`.

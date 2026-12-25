# P9 — Combat Tactical UX & Ergonomics Learnings

Date: 7 December 2026

## 1. Backend-authoritative XCOM hover previews without breaking legacy contracts
- Existing HUD contract tests (`test_hud_presentation.py::test_sneak_flag_absent_until_weapon_armed`) assert that `AttackableUnit.sneak_applied` and `implicit_effects` remain `False` / `[]` before the Rogue explicitly arms Dagger. Keeping those legacy fields gated on `weapon_armed` while adding `sneak_formula` and full trait-adjusted `damage_min`/`damage_max` in `engine-backend/combat_preview.py` satisfies both the existing contract and immediate unarmed XCOM hover breakdowns.
- Cover bonuses only apply to attack rolls and DEX saving throws (excluding *Sacred Flame*, automatic hits like *Magic Missile*, healing/buffs, and non-DEX saves such as *Vicious Mockery* or *Thunderwave*). Computing `cover_relevant` in `ability_target_preview` prevents misleading `+2 Cover` badges on spells that ignore cover.

## 2. Unconscious (0 HP) hero auto-skip authority & all-down safety
- Rather than skipping unconscious 0 HP turns instantaneously inside `_advance_initiative` (which would hide the Death Saving Throw roll and break tests inspecting the downed turn), `GameSession.to_state()` computes an explicit backend-authoritative `auto_end_turn: bool` plus a structured presentation-only `death_save_callout: DeathSaveCallout`.
- `auto_end_turn` is `True` only during initiative combat when the active player hero is at 0 HP and unconscious, has no pending decision/playback, AND at least one other living hero remains conscious (`hp > 0` and not dead). When all heroes are down (both in adventures with *Accept defeat…* and in sandbox), or when a natural 20 wakes the hero with 1 HP, `auto_end_turn` stays `False`.
- Live screenshot inspection caught that the floating `DEATH SAVE ✓` sublabel at `footY + 1.85` slightly touched the downed hero's `DY DO PR` status icons; lifting the callout anchor to `footY + 2.45` and placing sublabels inside a high-contrast dark-iron pill fixed both overlap and legibility.

## 3. Direct weapon left-click vs. right-click inspection
- Adding right-click (`button === 2` + `contextmenu` suppression) on `GroundPointerTracker` lets left-clicking an in-range hostile directly execute the equipped standard weapon attack (`is_weapon_attack` only; casters without a held weapon like the sandbox Wizard remain spell-first), while right-clicking any visible creature inspects it without attacking and right-clicking empty ground disarms active targeting.
- Showing rust threat brackets + hover ring only on the currently hovered standard-weapon target when unarmed preserves 9/9 byte-identical `?visualQA=1` static captures (where hover is `null`).

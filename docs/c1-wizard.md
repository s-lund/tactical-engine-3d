# C1 Wizard contract and acceptance

Scope: Wizard levels 1–4, including Spellcasting (spellbook, preparation, Long
Rest cantrip replacement), Arcane Recovery, Scholar, and Evoker (Evocation
Savant and Potent Cantrip). Source: Classes → Wizard / Wizard Subclass: Evoker
in `rules/SRD_CC_v5.2.pdf` (read via fresh extract on 25 November 2026).

## Contract

| Feature | Rules baseline (`pdf`) | Engine delivery and boundary |
| --- | --- | --- |
| Spellcasting | 3 cantrips (4 at L4), 6 L1 spellbook spells (+2/level), 4/5/6/7 prepared from spellbook, slots 2 / 3 / 4+2 / 4+3, INT spellcasting; replace 1 cantrip and change prepared spells after a Long Rest | Implemented in `srd/spell_access.py`, `adventure/progression.py`, and `SpellPicker.tsx`. Unwired spells remain C2; scroll transcription stays explicitly deferred. |
| Ritual Adept (L1) | Cast Ritual spells from spellbook without preparing them | Exploration ritual casting remains an explicit `W4` boundary. |
| Arcane Recovery (L1) | Once per Long Rest after a Short Rest, recover expended slots with combined level ≤ ceil(Wizard level / 2), none 6+ (L1–L2: 1 level; L3–L4: 2 levels) | Implemented in `adventure/resources.py` (`arcane_recovery_options`, `use_arcane_recovery`) and exposed in exploration/campaign Short Rest controls; `arcane_recovery_used` persists across checkpoints and resets on Long Rest. |
| Scholar (L2) | Expertise in one proficient skill from Arcana, History, Investigation, Medicine, Nature, or Religion | Implemented in `adventure/level_choices.py` and verified through saved-character advancement. |
| Evocation Savant (L3) | Add two Wizard Evocation spells (no higher than level 2) to spellbook free at L3; +1 free Evocation spell on gaining a new slot level (L5+ outside C1) | Implemented in `srd/spell_access.py` (`savant` pool of 2 distinct L1–L2 Evocation spells outside regular book, selectable for preparation, cannot be replaced). |
| Potent Cantrip (L3) | Damaging cantrip deals half damage on a miss or successful save, with no additional effect | Implemented in `srd/feature_rules.py`, `game.py`, and `game_status.py` across live spell-attack and save cantrips (no riders on miss/save; logs downed on lethal half damage; excludes `flame_blade_attack`, which is a level-2 spell melee attack). |

## Verification — 26 November 2026

- Unit/progression tests: `engine-backend/tests/test_c1_wizard.py`, `test_c1_subclass_passives.py`, and `test_spell_access.py` verify L1→L4 advancement, Scholar skill filtering, Evocation Savant spellbook/preparation, Arcane Recovery L1–L4 budgets and checkpoint persistence, Long Rest cantrip replacement, and Potent Cantrip attack/save/downed/no-rider paths.
- Live browser check: isolated Playwright run on ports `3046`/`8046` (`1440×900`, 0 console/network errors) visually verified Criminal Wizard **Lyra** advancing L2→L3 Evoker (`Evocation Savant`, `Potent Cantrip`, slot upgrades, no incomplete-subclass warning).
- Local root verification (`scripts/verify.py`) and exact-commit hosted Verify are reported in the push handoff.

This work includes material from the System Reference Document 5.2 (“SRD 5.2”) by Wizards of the Coast LLC, available at https://www.dndbeyond.com/srd. The SRD 5.2 is licensed under the Creative Commons Attribution 4.0 International License, available at https://creativecommons.org/licenses/by/4.0/legalcode.

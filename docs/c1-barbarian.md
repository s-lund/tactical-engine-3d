# C1 Barbarian contract and acceptance

Scope: Barbarian levels 1–4, including Rage, Unarmored Defense, Weapon Mastery,
Danger Sense, Reckless Attack, Primal Knowledge (skill grant and tactical combat
checks), and Path of the Berserker (Frenzy). Source: Classes → Barbarian /
Path of the Berserker in `rules/SRD_CC_v5.2.pdf` (read via fresh extract on
25 November 2026).

## Contract

| Feature | Rules baseline (`pdf`) | Engine delivery and boundary |
| --- | --- | --- |
| Rage (L1) | 2 uses (3 at L3); Bonus Action; +2 Strength attack damage (weapons or Unarmed Strike); Resistance to Bludgeoning/Piercing/Slashing; Advantage on STR checks and saves; no spells or Concentration; lasts until end of next turn (max 10 min), extended by attacking an enemy, forcing an enemy to make a saving throw, or Bonus Action; ends if Incapacitated or wearing Heavy armor; regain 1 on Short Rest, all on Long Rest | Implemented in `srd/barbarian.py`, `combat.py`, `srd/status.py`, `srd/saves.py`, `srd/checks.py`, `game.py`, `game_status.py` (Grapple enemy save extends Rage), `game_decisions.py` (Punch and Grab enemy save extends Rage), and `adventure/resources.py`. `petrified` included in incapacitating conditions. |
| Unarmored Defense (L1) | Base AC 10 + DEX + CON when unarmored; Shield allowed | Implemented in `srd/character.py`, `srd/barbarian.py`, and `srd/advancement_stats.py` (CON/DEX ASI updates AC). |
| Weapon Mastery (L1, L4) | 2 Melee weapon masteries at L1, 3 at L4; replace at most 1 after a Long Rest | Implemented in `srd/mastery.py`, `adventure/level_choices.py`, and `srd/character.py` (`weapon_properties(weapon)` derives `Unit.weapon_properties` directly from canonical `WeaponDef` flags, keeping all live weapons matched to `PROPERTIES` and weapon tags without touching frozen `srd/equipment.py`). |
| Danger Sense (L2) | Advantage on DEX saving throws unless Incapacitated | Implemented in `srd/saves.py`. |
| Reckless Attack (L2) | Decide on first attack roll of turn: Advantage on STR attacks and attacks against you until start of next turn | Implemented in `srd/barbarian.py`, `combat.py`, and `game.py`. |
| Primal Knowledge (L3) | Gain one Barbarian skill; while Raging may make Acrobatics/Intimidation/Perception/Stealth/Survival checks as STR checks | Skill choice (`level_choices.py`) and combat Search (`test_barbarian.py`) implemented; authored exploration story checks remain `W4`. |
| Path of the Berserker: Frenzy (L3) | While Raging and using Reckless Attack, extra 2d6 damage (doubled on crit) of the weapon/Unarmed Strike type on the first STR-based hit on your turn | Implemented in `srd/barbarian.py` and `game.py`. |

## Verification — 26 November 2026

- Unit/progression tests: `engine-backend/tests/test_barbarian.py`, `test_c1_barbarian.py`, and `test_c1_mastery.py` verify L1→L4 advancement, Rage capacity and spent-use preservation, Short/Long Rest recovery, CON ASI Unarmored Defense AC updates, Grapple enemy-save Rage extension, Petrified ending Rage, Reckless + Frenzy, and live weapon property/mastery alignment.
- Live browser check: isolated Playwright run on ports `3046`/`8046` (`1440×900`, 0 console/network errors) visually verified Soldier Barbarian **Bram** activating Rage in Drowned Mill combat (`RA` status badge, active condition panel, combat log, remaining uses, and `Extend Rage` control).
- Local root verification (`scripts/verify.py`) and exact-commit hosted Verify are reported in the push handoff.

This work includes material from the System Reference Document 5.2 (“SRD 5.2”) by Wizards of the Coast LLC, available at https://www.dndbeyond.com/srd. The SRD 5.2 is licensed under the Creative Commons Attribution 4.0 International License, available at https://creativecommons.org/licenses/by/4.0/legalcode.

# W4 Batch 2 — Barbarian Primal Knowledge exploration checks + 3 cantrip stubs

**Date:** 29 November 2026
**Branch:** `codex/blackmarsh-parallel`
**Image generations used:** 0

## User prompt
> please work on W4 — Barbarian Primal Knowledge exploration checks + 3 cantrip stubs (Smallest & cleanest)
> don't forget to test with playwrite, commit and push.
> No CI needed, I am out of github CI budget

A first agent implemented the slice and ran out of quota during the Playwright step; a second agent
(Claude Opus 5.5) finished the visual QA, the documentation and the commit from the same prompt.

## Scope shipped
- **Primal Knowledge (Barbarian L3):** exploration action `primal-knowledge:start|end:<id>` spends one Rage,
  sustained up to 10 minutes (100 rounds) while exploring; blocked by Heavy armor/incapacitation; ends
  Concentration; on combat entry the remaining duration hands off to turn-by-turn Rage. While Raging,
  party Acrobatics/Intimidation/Perception/Stealth/Survival checks and cache Perception use Strength with
  Advantage; raw Strength obstacles gain Rage Advantage.
- **Thaumaturgy:** Booming Voice — 1-minute `thaumaturgy` status (effect chip) granting Advantage on
  Charisma (Intimidation) checks, in combat and from the exploration Utility drawer.
- **Prestidigitation (10 ft) / Druidcraft (30 ft):** Fire Play lights or snuffs a held Torch without a
  tinderbox (exploration rows and a combat decision with a no-spend Skip; combat changes sync back to the
  record's `light_state`), harmless sensory trick, and Druidcraft 24-hour weather per adventure.

## Key files
`engine-backend/srd/barbarian.py`, `srd/checks.py`, `srd/effects.py`, `srd/abilities.py`, `game.py`,
`game_w4.py`, `tactical_checks.py`, `adventure/world.py`, `adventure/w4_spells.py`, `adventure/lighting.py`,
`adventure/equipment.py`, `map-visualizer/components/WorldHUD.tsx`,
`engine-backend/tests/test_w4_primal_and_cantrips.py`.

## Rules baseline
System Reference Document 5.2 (`rules/SRD_CC_v5.2.pdf`): Classes → Barbarian → Level 1: Rage, Level 3:
Primal Knowledge (pp. 28–29); Spell Descriptions → Druidcraft (p. 126), Prestidigitation (p. 154),
Thaumaturgy (p. 169). Attribution in `NOTICE`.

## Verification
- `uv run pytest tests/test_w4_primal_and_cantrips.py` (6 tests). The first full-suite run caught 90 Blackmarsh
  district failures from the shared light mixin (`learnings/2026-11-29-w4-light-sync-district-host.md`); after the
  fix all 22 affected files pass (449 tests) and the remaining 4,415 tests had already passed.
- All 10 authoring freeze checks, capability inventory and C2 spell inventory.
- Isolated Playwright QA (`scripts/qa.py --serve`, ports `3065`/`8065`) on a Drowned Mill save with an
  L3 Barbarian, Cleric and Wizard: Utility drawer rows, active Rage with remaining minutes, Booming Voice
  disabled-while-active reason and cantrip log lines; 0 console errors. Druidcraft is covered by pytest only.
- Hosted CI skipped at the user's request (no GitHub Actions budget).

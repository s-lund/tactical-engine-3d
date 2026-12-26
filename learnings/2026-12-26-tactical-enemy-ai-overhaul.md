# 2026-12-26 — Tactical Enemy AI Overhaul (`ai_tactical.py`)

## Summary
Implemented a standalone, deterministic, archetype-driven enemy planner in `engine-backend/ai_tactical.py` (`melee_brute`, `skirmisher`, `ranged_kiter`, `spellcaster`, `boss_flyer`) grounded in `rules/SRD_CC_v5.2.pdf` and wired it into live combat entry points (`ai_policy = "tactical"`) without adding any `GameSession.__mro__` mixin overrides or modifying any frozen files, golden trace fixtures, or frontend/Godot code.

## Non-Trivial Root Causes Caught & Fixed

1. **Incorporeal OA path-splitting onto `no_stand` corpse tiles (`test_bm20_creatures.py`)**
   - **Symptom:** In the seeded Undercastle L2 Ring fight (`into_ring(6)`), `specter_3` forfeited its entire Round 5 turn under `"tactical"`, shifting the RNG stream and flipping the fight outcome from win to defeat.
   - **Root Cause:** `specter_3` (incorporeal) chose a flanking path `[(7,5), (7,6), (6,7)]` passing through Ember's corpse `(7,6)` (`no_stand`). Leaving `dawn`'s reach on `(7,6) -> (6,7)` caused `_walk_events_with_oa` to split the route into `PendingMove([(7,5), (7,6)])`, which `_legal_walk_prefix` rejected because `path[-1]` was in `no_stand` — dropping the move, OA, and follow-up attack.
   - **Fix:** Added `_path_has_illegal_oa_split(...)` in `ai_tactical.py` to filter out melee/kiting paths whose Opportunity Attack split lands on any `no_stand` tile, plus a dedicated regression test (`test_incorporeal_specter_does_not_forfeit_turn_on_corpse_oa_split`).

2. **Boxed-in backline hero stalling melee enemies on Dodge (caught in live Playwright playtesting)**
   - **Symptom:** In live Sandbox combat (`?adventure=sandbox`), the default party deployment places the `Mage` at `(7,12)` completely surrounded by the `2×2` Oak tree (`(7,10)-(8,11)`) and the other three heroes (`Fighter (6,12)`, `Cleric (8,12)`, `Elf Rogue (7,13)`). Under initial scoring, melee Skeletons and Goblins picked the low-AC `Mage`, got an empty `_attack_goal_tiles_for_melee(...)` set, and fell through to taking `Dodge` while standing still on Rounds 1–2.
   - **Fix:** Penalized boxed-in melee targets with zero legal adjacent tiles (`-65.0`) inside `score_target(...)`, and added a fallback in `_plan_melee_turn` Case E to Dash/advance toward the union of accessible melee goal tiles across all visible heroes before declaring the unit bottlenecked and taking `Dodge`. Added regression test `test_melee_enemy_switches_off_boxed_in_mage_and_advances_on_frontline`.

3. **Combat log mislabeling Goblin Stealth `+6` offset as `· Guidance +4` (caught in live Playwright playtesting)**
   - **Symptom:** Frozen `srd/sheets.py` omits `skills=('stealth',)` on sandbox goblin sheets (giving `+2` instead of printed SRD 5.2 `Stealth +6`, p. 287). Passing the `+4` offset via `extra_bonus` caused `combat_log.format_check_line` to append `· Guidance +4` to every Goblin Nimble Escape Hide check.
   - **Fix:** In `game.py::_resolve_ai_nimble_hide`, applied `skills=["stealth"]` and `expertise_skills=["stealth"]` on the temporary check probe so `check_bonus` naturally produces `DEX(+2) + PB(+2) + Expertise(+2) = +6` with `extra_bonus=0` (keeping true `Pass without Trace` bonuses intact and eliminating bogus `Guidance` copy).

4. **Monster `block:*` per-day spell casting gaps (`game_c5_fireball.py`, `game_c5_l3.py`, `game_c5_l4_l6.py`)**
   - `MonsterMixin._block_ability` sets `paid_slot_level=0, resource=f'block:{spell}', resource_cost=1`.
   - `srd/c5_slots.py::SlotContext` strictly validates `paid_rank in {1..6}`, so `_resolve_fireball_core` raised a Pydantic `ValidationError` on monster `block:fireball` casts.
   - `game_c5_l4_l6.py::_spend_l4_l6_cast` lacked `block:*` handling and tried to spend PC L4–L6 spell slots for monster `block:cone_of_cold`.
   - `game_c5_l3.py::_resolve_spirit_guardians` called `feature_choices.choose(...)`, which always returns `'skip'` when `caster.controller != 'player'`, silently cancelling AI `Spirit Guardians`.
   - Fixed all three cleanly without editing frozen files.

5. **Duplicate settlement transport test assumption (`tests/test_session_runtime.py`)**
   - Once `/game/init` switched to `ai_policy="tactical"`, an enemy Goblin Dashed adjacent to `fighter-1` on Round 1, so `fighter-1`'s test walk in `test_duplicate_settlement_does_not_settle_next_walk` triggered an Opportunity Attack (`combat` playback) before the walk (`move` playback). Updated that test to have `fighter-1` Disengage first so the transport idempotency test cleanly isolates walk settlement.

6. **Pathfinding performance on high-speed units (`Specter` 50 ft / Dash 100 ft)**
   - Replaced per-edge path list copies in `hazard_aware_reachable` with parent-linked node indices plus a lazy `dijkstra_reachable` fast path when no hazard zones are active, and bounded cover-ray candidate scans in `score_target` / `_pick_best_kiting_tile`.

## Balance Evidence (Seeded Monte Carlo L1)
20-seed comparison (`seeds 100..119`) with a reasonable L1 hero policy (weapon focus fire, cantrips, Fighter Second Wind, Cleric healing):
- **`goblin_ambush`** (4 L1 heroes vs 4 Goblins incl. Shortbow archer + cover):
  - `chase`: `16/20` wins (`80.0%`), `4/20` TPK (`20.0%`), `55.8%` avg surviving HP, `0` tactical actions.
  - `tactical`: `16/20` wins (`80.0%`), `4/20` TPK (`20.0%`), `41.1%` avg surviving HP, `29` Dash / `129` Disengage / `43` Nimble Escape Hide, `0` timeouts.
- **`skeleton_patrol`** (4 L1 heroes vs 3 exact SRD 5.2 Skeletons):
  - `chase`: `19/20` wins (`95.0%`), `1/20` TPK (`5.0%`), `66.6%` avg surviving HP.
  - `tactical`: `18/20` wins (`90.0%`), `2/20` TPK (`10.0%`), `50.8%` avg surviving HP, `0` timeouts.

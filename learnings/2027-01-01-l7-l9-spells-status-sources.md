# Level 7–9 Spells: `status_sources` Clock Contract & Live Playtest Findings (1 January 2027)

Canonical rules baseline: **Spell Descriptions** (pp. 108–176) and **Spellcasting → Casting a Spell → Longer Casting Times** (p. 105) in `rules/SRD_CC_v5.2.pdf`.

## 1. `status_sources` Requires Explicit `"side"` and `"rounds"`

- **Symptom (caught during live Playwright playtesting, missed by unit tests):** Casting multiple L7–L9 spells in `?check=c5_l7_l9` and clicking **End Turn** returned HTTP 500 `KeyError: 'side'` inside `tick_actual_status_source_clock` (`game_status.py`).
- **Root cause:** `tick_actual_status_source_clock` iterates every `unit.status_sources` dictionary and indexes `entry["side"]` and `entry["rounds"]` directly to determine when an effect ticks down. Several L7–L9 spell resolvers had appended `status_sources` entries omitting `"side"` (and some omitting `"rounds"`).
- **Fix:** Normalized all 35 `status_sources.append(...)` call sites across `engine-backend/game_spells_l7_l9/{_common,l7_spells,l8_spells,l9_spells}.py` and `engine-backend/adventure/world_spells_l7_l9/exploration.py` to always set `"side": caster.side` (or `target.side` for self-ticked debuffs) and integer `"rounds"`. Added `test_l7_l9_demo_multi_zone_full_end_turn_cycle` in `engine-backend/tests/test_c5_l7_l9_spells.py` to exercise multi-zone casting through a full player-and-AI `EndTurnAction` cycle.
- **Takeaway:** Never rely solely on single-cast unit tests for status-producing spells — always advance at least one full `EndTurnAction` cycle (including enemy AI turns) across live sessions.

## 2. `SpellSlotTurn` Literal Bound & Prompt Icon Fallbacks

- **Spell slot rank literal:** `game_spell_slot_turn.py` originally constrained `SpellSlotTurn` to `Literal[1, 2, 3, 4, 5, 6]`, rejecting L7–L9 spell slot recording until expanded to `Literal[1, 2, 3, 4, 5, 6, 7, 8, 9]` (with `test_bm28_spell_slot_turn.py` updated to reject `10`).
- **Modal prompt icons:** Multi-step decision kinds (`wish_level`, `wish_spell`, `wish_target`, `wish_aim`, `dominate_monster_command`, `prismatic_wall_strike`, `antipathy_sympathy_type`) fell back to generic modal icons until mapped explicitly to their spell icon IDs in `engine-backend/tactical_checks.py`.

## 3. Blackmarsh `DistrictW5Bridge.currency` Type Difference

- **Root cause:** Standalone `WorldSession` stores party gold in a dict (`{"gp": ...}`), whereas Blackmarsh's `DistrictW5Bridge.currency` exposes gold as an `int` property backed by `devices.pay`.
- **Fix:** Updated `_has_gp` and `_charge_gp` in `engine-backend/adventure/world_spells_l7_l9/exploration.py` to handle both `dict` and `int` currency bridges transparently and route round elapsed time through `session._elapse(rounds)` when present, verified end-to-end by `test_all_11_l7_l9_exploration_spells_offer_cast_and_persist_in_blackmarsh`.

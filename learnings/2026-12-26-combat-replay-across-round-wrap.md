# Combat Replay Across Round Wraps & Sacred Weapon Preview (`B2`, 26 December 2026)

## Symptom

Once in roughly 15 long Blackmarsh campaigns during the Hall of oaths fight
(`loc.bmu2.hall`, `action.bmu2.attack_hall`), the server refused to advance
from an enemy's turn: every playback confirmation (`SettleMoveAction` /
`SettleCombatAction`) returned HTTP 400 with:

```text
native_elapsed_actual_same_interval_combat_replay_required
```

raised inside `rebind_native_combat_after_revival_restore`
(`engine-backend/game_botanical_scene_elapsed.py`), called from
`rebind_revival_after_restore` (`engine-backend/game_c5_revivify_inventory_delta.py`).
Because the district transaction rolled back on every retry, the exact same
deterministic RNG and round wrap repeated on every confirmation, leaving the
fight stuck until abandoned or rewound.

## Root Cause (Reproduced on Seed 36, Step 34)

Three interlocking defects caused both the Hall of oaths hang and a general
failure of any `@optional_checks` rollback across an initiative round wrap:

1. **Read-only weapon target preview triggered interactive `AwaitCheck`
   (`engine-backend/combat_preview.py`):**
   `weapon_target_preview()` called `srd.hunter_devotion.hit_damage_type(attacker)`,
   which invokes `feature_choices.choose(..., 'sacred_damage', ...)` (Paladin →
   Oath of Devotion → Level 3: Sacred Weapon, `rules/SRD_CC_v5.2.pdf`). That
   damage-type choice belongs only on an actual hit (`game.py`,
   `game_c5_rogue.py`). Outside `@optional_checks` (e.g., `GET /game/state`),
   `_checks.get()` is `None`, so `choose()` silently returned `('skip', {})`.
   Inside `@optional_checks`, however, `_checks` is set for every combat action.
   Whenever a Devotion Paladin had Sacred Weapon active and an adjacent enemy:
   - **Across a round wrap (seed 36, step 34):** The last enemy of Round 1
     (`actor.bmu2.zombie_4`) settled its move, wrapping initiative into Round 2
     via `advance_initiative()` (`engine-backend/game_turn_effects.py`), which
     ran `native_combat_round_wrap()` (`owner.combat_observed = 1`,
     `owner.interval = (clock, clock + 1)`) and then selected `hero-paladin` and
     called `callbacks.to_state()` → `weapon_target_preview()` →
     `hit_damage_type()` → raised `AwaitCheck('sacred_damage')`. Catching
     `AwaitCheck` triggered `_restore(host, baseline)` →
     `rebind_native_combat_after_revival_restore()`, which rejected
     `owner.combat_observed > 0` / `owner.interval is not None` with
     `native_elapsed_actual_same_interval_combat_replay_required`. Because
     `hero-paladin` rolling first in a 14-combatant encounter happens ~1 in 14
     times, this matched the observed ~1-in-15 frequency.
   - **On Paladin `SettleMoveAction` into melee range (seeds 3, 4, 8):**
     `to_state()` inside `_settle_move()` raised `AwaitCheck('sacred_damage')`,
     and `tactical_checks.py` called `host.to_state()` inside `except AwaitCheck:`
     while `_checks` was still set, raising a second uncaught `AwaitCheck`.
   - **On the prior hero's `EndTurnAction` in the same round (seed 4):**
     `to_state()` falsely offered `"Sacred Weapon damage"` before the Paladin
     had attacked.

2. **`to_state()` ran while `_checks` was active (`engine-backend/game.py`,
   `engine-backend/tactical_checks.py`):**
   `GameSession.to_state()` is a read-only state projection, yet ran under the
   active `_checks` ContextVar both during `method(host, action)` and during
   `except AwaitCheck:` before `finally: _checks.reset(token)`.

3. **Uncommitted round-wrap observations blocked `@optional_checks` rollback
   (`engine-backend/game_botanical_scene_elapsed.py`):**
   Even without the preview bug, any genuine SRD 5.2 optional check or reaction
   in Round `N + 1` triggered during an action that started in Round `N`
   (e.g., College of Lore Bard Cutting Words on a Round 2 enemy attack, or
   Bardic Inspiration on a Round 2 Death Saving Throw; Bard / Death Saving
   Throws / Combat, `rules/SRD_CC_v5.2.pdf`) runs *after*
   `native_combat_round_wrap()` has already incremented `owner.combat_observed`,
   populated `owner.combat_rounds` / `owner.timer_frames` / `owner.interval`,
   and reserved foreign-room `(round_end, unit.id)` entries in
   `owner._reaction_started`. Although `rebind_revival_after_restore()` already
   restores `work.state` (including foreign `native_scene_receipts`) and
   `work.rng` from the verified `RevivalReplayBaseline`,
   `rebind_native_combat_after_revival_restore()` unconditionally refused any
   non-zero `owner.combat_observed` or non-`None` `owner.interval`. This also
   masked unexpected exceptions raised after a round wrap inside
   `@optional_checks`.

## Fix

1. **`engine-backend/combat_preview.py`:** Replaced `hit_damage_type(attacker)`
   in `weapon_target_preview()` with pure read-only `sacred_active(attacker)` +
   `choose_preferred_damage_type(defender, "radiant", weapon_type)` (matching
   `shillelagh_on`), leaving the interactive on-hit choice intact in `game.py`
   and `game_c5_rogue.py`.
2. **`engine-backend/game.py` & `engine-backend/tactical_checks.py`:**
   Suspended `_checks` (`_checks.set(None)` in `GameSession.to_state()`) and
   reset `_checks` before calling `host.to_state()` in `except AwaitCheck:` so
   read-only state projection can never raise `AwaitCheck`.
3. **`engine-backend/game_botanical_scene_elapsed.py`:** In
   `rebind_native_combat_after_revival_restore()`, retained all fail-closed
   owner, binding, receipt pin, RNG, clock, `combat_debited == 0`,
   `not combat_complete`, `not processing`, and `round_number == combat_action[0]`
   checks, and allowed unwinding *only* exact, uncommitted wrap observations
   belonging to the active `combat_action` (`combat_rounds` matching the exact
   wrapped sequence from `max(1, combat_action[0])`, `interval == (clock, clock + combat_observed)`),
   resetting `combat_observed`, `combat_rounds`, `interval`, `timer_frames`, and
   `owner._reaction_started` entries with `round_end > owner.clock`. Foreign
   rooms are restored by `RevivalReplayBaseline` and ticked exactly once when
   the answered decision replays across the round boundary.

## Verification

- Added `engine-backend/tests/test_combat_replay_across_round.py` (7 tests):
  - Verified 6/6 regression tests fail before the fix with the exact
    `AwaitCheck` / `native_elapsed_actual_same_interval_combat_replay_required`
    errors, and all 7/7 pass after the fix (including fail-closed rejection of
    tampered wrap state, two-room measured foreign-room rollback/single-tick
    proof, Cutting Words across a round wrap, and exception non-masking).
- Re-ran all 9 previously-failing and Paladin-first Hall of oaths seeds
  (`3, 4, 8, 36, 43, 55, 67, 115, 117`): 9/9 completed cleanly to victory
  (`mode="explore"`).
- Verified live HTTP campaign playtest against an isolated `uvicorn` server on
  dedicated port `8094` with a temporary `ENGINE_DATA_DIR` (`seed=36` in Hall
  of oaths): 199 consecutive HTTP 200 actions across 10 rounds (`Sacred Weapon`,
  `Sacred Weapon damage`, `Weapon Mastery: Graze`), completing cleanly in
  `mode="explore"`.
- Ran `uv run --project engine-backend --locked python scripts/verify.py --changed`:
  - All 6 catalog, invariant, and deterministic fixture gates passed.
  - All B2-related suites (`test_combat_replay_across_round.py`,
    `test_bm29_native_scene_elapsed.py`, `test_bm28_revivify_production_hooks.py`,
    `test_bm29_quiet_movement.py`, `test_combat_dispatch.py`,
    `test_c1_sorcerer_paladin_ranger.py`, and >7,100 backend tests) passed.
  - The 3 worktree `node_modules`-dependent tests passed once linked against
    `map-visualizer/node_modules`.
  - Pre-existing unrelated `HEAD` (`132bf86`) failures in `test_c5_magic_jar.py`
    (5 tests broken since tactical AI commit `a86f539`) and
    `test_campaign_arc_migration.py` (2 tests needing pre-fork git tree
    `19d20985`) were verified to be unrelated and left untouched.

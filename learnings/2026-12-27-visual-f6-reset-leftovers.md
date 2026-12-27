# What `visual_f6` left behind in its session (27 December 2026)

Reported in [2026-12-26-godot-regions.md](2026-12-26-godot-regions.md): once the demonstration `visual_f6` had
been opened, every later demonstration and sandbox fight of that session answered HTTP 500.

## The 500: owners of the measured room

- Reproduced on `b311b29`. Since `d9e337a` the room of `visual_f6` is a real measured room, so
  `bind_scene_runtime` gives the game a `_botanical_scene_owner`. `reset` made new heroes but kept that owner. The
  next `to_state` therefore looked for the old party in the new fight and raised
  `object_support_exact_current_hero_required`.
- A second try failed as well because a refused request puts the session back as it was before it
  (`session_runtime.py`), and that session already had the owner.
- Repaired in `f9b2c0b`: `_clear_arena_hooks` in `game.py` drops the owner and the other attributes of measured
  rooms ([2026-12-26-diagnosed-server-browser-fixes.md](2026-12-26-diagnosed-server-browser-fixes.md)).

## Still left after that: the dice

- Every `visual_f*` demonstration put fixed dice in `session.rng`, and nothing gave the session its own back.
  After `visual_f6` the "random" sandbox fight was the same in every session. After `visual_f7` a scripted die stayed
  that rolls 3 for everybody and raises `LookupError` after its last roll.
- `reset(dice=...)` and `_lend_dice` now lend the dice, and `_clear_arena_hooks` returns them. The nine
  demonstrations themselves look and roll exactly as before.

## For the next demonstration

- Do not assign `self.rng` in a demonstration. Use `self.reset(..., dice=...)`, or `self._lend_dice(...)` after
  `self.reset_arena(...)`.
- A new attribute that a room hangs on the game belongs in `_clear_arena_hooks`.
- Status 200 does not show such leftovers. `test_fights_after_visual_f6_match_a_session_that_never_opened_it` in
  `engine-backend/tests/test_visual_fixtures.py` compares the next fight with one from a clean session. Seed the
  dice only after the reset, otherwise the borrowed ones are seeded.

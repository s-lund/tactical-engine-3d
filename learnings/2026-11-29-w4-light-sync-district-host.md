# W4 Fire Play: `_sync_lights` assumed every light host has a tactical `game`

**Date:** 29 November 2026
**Affected file:** `engine-backend/adventure/lighting.py` (`LightingWorld._sync_lights`)

## Symptom
After W4 Batch 2 added held-torch tracking for combat Fire Play, 90 Blackmarsh district/Undercastle/campaign
tests failed (and 8 errored) with `AttributeError: '_LightHost' object has no attribute 'game'` whenever a
district light control ran.

## Root cause
`LightingWorld` is mixed into `WorldSession` **and** reused by the Blackmarsh district `_LightHost`, which has
party slots but no tactical `GameSession`. The new tail of `_sync_lights` read `self.game.w4_held_torch_ids`
unconditionally; the existing `self.game.units` access only ran in combat mode, so the gap was never hit before.
The W4 tests and the Mill/Hollowbeck checks all use `WorldSession`, so they passed.

## Fix
Read the game with `getattr(self, 'game', None)` in `_sync_lights` and `_apply_combat_torch_events`; publish
held torches only when that game exposes `w4_held_torch_ids`.

## Lesson
Shared mixins (`LightingWorld`) have non-`WorldSession` hosts. Run the full backend suite, not only nearby
test files, before committing changes to them.

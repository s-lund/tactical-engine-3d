# District/Botanical Feather Fall measured Reaction and arena summon custody

Date: 2026-12-06  
Rules baseline: `rules/SRD_CC_v5.2.pdf` (attribution in `NOTICE`):
- Spell Descriptions → Feather Fall (p. 129), Find Familiar (p. 130), Find Steed (pp. 130–131), Unseen Servant (p. 171)
- Druid → Level 2: Wild Companion (p. 43)
- Animals → Owl (pp. 354–355); Rules Glossary → Falling (p. 366); Creature Size and Space (p. 16)

Supersedes the temporary restrictions recorded in
[learnings/2026-12-04-bm33-wave-d2-compatibility.md](2026-12-04-bm33-wave-d2-compatibility.md).

## Root causes & design fixes

1. **Feather Fall measured Reaction continuation (`game_c5_flight.py`, `game_wave_d2.py`, `game_botanical_scene_runtime.py`)**
   - *Prior limitation:* The flat `_trigger_fall` continuation ran after support mutation and bypassed measured floor Web entry/contact and `ForcedFallEvent` provenance on Use and Skip.
   - *Fix:* `_settle_or_offer_measured_falls()` now pauses **before** mutating `movement_mode`, `flight_altitude_feet`, or object-top support whenever `drop_feet >= 10` in active Botanical combat (never in quiet exploration) and at least one reactor is eligible within measured 3D range (`<= 60` ft) and sight (`observer_can_see(..., botanical_context=...)`).
   - On Use or Skip, `_decide_feather_fall` refreshes the fall plan against the current landing surface and calls `_run_fall_plan(..., feather_fall_protected=...)`, committing cabinet/floor support, falling damage/Prone (or 0 damage / no Prone on Use), `_web_enter(..., previous_height_feet=plan.start.height_feet)`, `refresh_monster_web_contacts()`, and exact `ForcedFallEvent` provenance together.
   - *Compatibility details caught during testing:*
     - Preserved the exact 2-argument `_settle_fall_plan(self, actor, plan)` signature via `_measured_fall_settlement_mode` so existing elapsed-time monkeypatches (`test_bm29_native_scene_elapsed.py`) remain unbroken.
     - Guarded `C5FlightMixin._feature_move_paths` to return `{}` while `actor.movement_mode != 'ground'` mid-fall in Botanical combat so `to_state()` does not call ground navigation on a paused airborne actor.
     - Fixed singular/plural combat log agreement (`"descends safely and takes"` for 1 target vs `"descend safely and take"` for multiple) caught during live visual inspection.

2. **Separate arena summon custody (`game_district_summons.py`, `game_botanical_scene_elapsed.py`, `adventure/botanical_runtime_bodies.py`, `adventure/district_combat.py`, `adventure/botanical_arena.py`, `game_deployment.py`, `game_initiative.py`, `game_measured_playback.py`)**
   - *Prior limitation:* `NativeElapsedOwner` and measured Botanical support/sight/scene readers enforced that every player unit in `game.units` was a durable hero in `State.party.units`, so spawning an Owl familiar, Unseen Servant, or Celestial Steed failed roster custody and risked leaking ephemeral summons into `State.party.units` or aftermath receipts.
   - *Fix:* Added strict owner-verified custody in `game_district_summons.py` (`validate_arena_summon` verifies exact ID prefix, `kind`, `controller='player'`, `summon_owner_id in party_ids`, `size`, `footprint_w`/`footprint_h`, and grounded sentinel; forged or corrupted summons still raise `ValueError`).
   - Kept frozen `adventure/botanical_flight.py` untouched and extended `adventure/botanical_runtime_bodies.py` to admit L1–L5 supported ten-class heroes and validated arena summons (5 ft for familiar/servant, 10 ft for Large 2×2 steed) while refusing object-top support for summons.
   - Filtered spawn/reappear/command/Fey Step tiles through measured 3D clearance (`filter_measured_summon_tiles`), added newly spawned `is_arena_summon` units to `freeze_measured_pending` origins in `game_measured_playback.py`, excluded steeds from independent Initiative rolls (attaching them immediately after their owner via `_attach_steeds_to_initiative()`), excluded summons from `resolved(game)` defeat counting, retired summons via `retire_arena_summons(game)` before aftermath/scene-position capture while preserving owner `familiar_state` and `steed_state`, and re-spawned surviving familiars/steeds after `begin_deployment` (0 RNG) in subsequent District combats.
   - No save-schema bump needed (stays on Schema 11): exploration autosaves capture precombat checkpoints, and manual combat saves replay deterministic `CombatEvent`s cleanly.

3. **NativeSceneReceipt conditional field compatibility (`adventure/botanical_scene_positions.py`)**
   - *Caught during live playtest after commit `7176d0b`:* `Unit.wild_shape_forms` uses Pydantic `exclude_if=lambda value: value is None`, causing `unit.model_dump()` to omit `wild_shape_forms` on native monsters while `Unit.model_fields` still contains it (`native_scene_incomplete_unit_snapshot`).
   - *Fix:* Explicitly tracked `_NATIVE_UNIT_CONDITIONAL_FIELDS = frozenset({'wild_shape_forms'})` in `_complete_native_unit` so complete native snapshots preserve exact field completeness and still reject unknown excluded or conditionally excluded fields.

## Verification

- Backend suites: `tests/test_district_feather_fall_and_summons.py` (12 tests), `tests/test_bm33_wave_d2_admission.py`, `tests/test_bm28_support_flight.py`, `tests/test_bm29_runtime_lower_level_bodies.py`, `tests/test_bm29_measured_scene_runtime.py`, `tests/test_bm29_authored_object_measured.py`, `tests/test_bm29_solid_object_support.py`, `tests/test_bm29_support_actions.py`, `tests/test_bm29_native_web_measured.py`, `tests/test_bm29a_measured_playback.py`, `tests/test_district_combat.py`, `tests/test_campaign_manual_saves.py`, `tests/test_c1_druid_and_wave_d2.py`, and `tests/test_c5_level_five.py`.
- Root static/asset/frontend verification: `uv run --project engine-backend python scripts/verify.py --without-backend`.
- Live visual playtest: isolated Chromium/Playwright run on dedicated ports `3086`/`8086` capturing and visually inspecting 5 PNGs (Feather Fall modal, post-Use safe landing on floor Web with DEX save at yaw 0/1, and simultaneous Fey Owl + Unseen Servant + Large 2×2 Celestial Steed active in the Botanical room at yaw 0/1), with 0 console, page, or HTTP errors.

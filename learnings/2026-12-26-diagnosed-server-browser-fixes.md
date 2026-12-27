# Diagnosed server, browser, and cross-client fixes (26 December 2026)

Fixes the five groups of defects documented in [2026-12-26-godot-regions.md](2026-12-26-godot-regions.md) and [2026-12-26-godot-campaign.md](2026-12-26-godot-campaign.md), plus non-trivial root causes discovered while closing them out.

## Non-trivial root causes

1. **`visual_f6` session poisoning across `reset()` (`game.py`)**:
   - `_clear_arena_hooks()` did not clear `_botanical_scene_owner` or the other botanical/native arena hooks (`_botanical_fall_ledger`, `_botanical_object_supports`, `_authored_object_owner`, `_object_noise`, `_monster_web_context`, `_revival_*`, `_native_*`, `_tactical_resume`).
   - Subsequent demos or sandbox fights in the same session hit `_has_support` with a stale `_botanical_scene_owner` and returned HTTP 500 (`object_support_exact_current_hero_required`).

2. **Herbarium measured spider combat + Live Combat Autosave (`game_botanical_scene_elapsed.py`, `adventure/district.py`, `combat_rules_version.py`, `adventure/campaign.py`)**:
   - Live combat autosave builds a mechanical combat digest inside `DistrictSession._transaction`'s `_before_publish` hook, while `work` is still being published and before `self._work = work`.
   - `mechanical_combat_snapshot_for_work()` constructed a read-only `GameSession` clone that called `NativeElapsedOwner(session, work)`, which strictly asserted `work is session._work` and raised `native_elapsed_actual_speculative_district_owner_required`.
   - Fix: added a fail-closed read-only `native_elapsed_projection()` guarded by `_PROJECTION_TOKEN` that accepts `session._work` or `session._publishing_work` (set only during `_before_publish`), keeping mutating `NativeElapsedOwner` strict against `session._work`.
   - Secondary replay defect caught during restore testing: hero `Unit` fields `unlit_cells`, `obscured_cells`, `lightly_obscured_cells`, and `terrain_cover` are `exclude=True` in Pydantic JSON serialization, so in-memory `ReplayStore` hero snapshots differed from SQLite-deserialized snapshots under `replayed_record == record`. Clearing those four `exclude=True` caches on `copied.party.units` in `adventure/campaign.py::capture()` aligns Python equality with JSON serialization. Crucially, `copied.native_scene_receipts` must **not** be cleared there because `NativeSceneReceipt` explicitly serializes complete unit caches via `_complete_native_unit`.

3. **Legacy RNG re-seeding & strict `LegacyArcSnapshot` schema (`campaign_arcs_legacy.py`, `adventure/legacy_operations.py`)**:
   - `LegacySlice1Session` seeded its RNG to `918` on every load, causing every sun-shutter check to roll `15` and never trigger short-rest cooldowns.
   - `LegacyArcSnapshot` rejects unknown fields, so RNG persistence must use the campaign `Work.rng` via `lsess.rng = resources.rng` and `rng_state=lsess.rng.getstate()` on adapter outcomes (matching Raven).
   - Also added shutter roll/outcome feedback, removed pre-fight warnings / living-coven prose after victory, hid defeated portraits (Elder Maren, Wraith, Darkheart), offered interior `observe_location` scouts so fighting the coven does not lock out the partial report, hid room shutters after room victory, exposed all 3 `collect_cache` rewards, and marked `rumor.bm.13` as `rumor_heard` when Mara offers the commission.

4. **Measured room-map eligibility & dark-room speaker names (`adventure/botanical_runtime_bodies.py`, `adventure/district_presentation.py`)**:
   - `Unit.species_id` is `exclude=True` (arena-only, populated from `CharacterRecord.species_id` when opening a quiet room), so `measured_room_party_supported(state)` must accept `unit.species_id in ('', record.species_id)` and match `_hero_body_height` / `_runtime_hero_body_height` (rejecting L6+ or unsupported builds so `room_map_available` is not advertised only to reject).
   - `SceneView.portrait_names` is contractually scoped to *visible* portraits when a room is lit (`test_district_presentation.py`), whereas dark rooms or actors without portrait art (e.g. Castellan Voryn Thale in `loc.bmu2.castellan`, which has `lighting='dark'`) still need a speaker name for `"Talk to ..."`. Added `SceneView.speaker_names` populated for every offered speaker in `district.speakers` and consumed by both `CampaignHUD.tsx` and `game-godot/scripts/district.gd`.

5. **Regional UI rules & filtering (`LegacyArcWorkspace.tsx`, `BordersArcWorkspace.tsx`, `campaign_arcs_borders.py`)**:
   - `LegacyArcWorkspace.tsx`: check `active_ward_encounter` before `coven_ward_consumed`; remove Rumor 13 spoiler until `refuted_false`; state the `"Spell Scroll"` class-list rule accurately per `rules/SRD_CC_v5.2.pdf` pp. 241–242 (must be on caster's class spell list; DC `10 + spell level` check applies only when the spell is higher level than the caster can normally cast).
   - `BordersArcWorkspace.tsx` + `campaign_arcs_borders.py`: filter `large_forces` to `BLACKMARSH_BORDERS_LARGE_FORCES` (`force.bm.0107.sigrun`), exclude `unheard` rumors from projected `borders.knowledge`, defensively hide dormant raw-ID clocks, and render witness reports with resolved names instead of raw IDs.

# Verify Speedup (<5 min Full Suite) & Cross-Client Debt Sweep (26 December 2026)

## Context

Full local verification (`uv run --project engine-backend --locked python scripts/verify.py`) stood at `10m 47s` (`647s`) after the 19 December follow-up (`docs/restructuring/results.md` §6.1), and several cross-client bugs, browser UI layout defects (§5.3), unverified Raven continuity variant scenes (`docs/adventures/blackmarsh/raven/PLAN.md` L153), and an L1→L12 earned continuity replay gap remained open.

Final full verification achieved **`275.41s` (`4m 35s`)** across `444` test files (`7,638 passed, 3 POSIX skipped, 0 failed`), `17/17` freezes, `8/8` C1 golden combat traces, and all static/frontend scopes (`0` dropped tests).

## Root Causes & Fixes

### 1. Performance Hotspots (All Fail-Closed)

1. **`_compose_session_packages` nested-tuple cache key (`engine-backend/adventure/district.py:148`):**
   - **Root cause:** Multi-district `DistrictSession.create`/`resume` nested district `(ir, catalog, bindings)` tuples inside the outer cache key in a shape that never matched on lookup, causing a `0%` hit rate and cascading misses into `fingerprint()`, `_PROGRAM_GUARD_CACHE`, `botanical_scene_positions`, and `botanical_navigation`.
   - **Fix:** Flattened the key (`inputs = (ir, catalog, bindings, *(item for p in districts for item in (p.ir, p.catalog, p.bindings)))`) with 2-hit admission, raising multi-district cache hit rate to `~99%`.
2. **Coin-by-coin capacity loop in `_cargo_loads_with_disk` (`engine-backend/adventure/equipment.py:365-413`):**
   - **Root cause:** Distributing coins across heroes and floating disk called `gear.capacity()` once per coin (`9.33M` calls in `test_spell_closeout_l5.py`).
   - **Fix:** Replaced with an exact $O(k^2)$ water-fill algorithm (verified against the original coin-by-coin loop across 500 randomized trials).
3. **Pure-Python YAML `SafeLoader` in `load_ir` & contract tests (`engine-backend/adventure/loader.py`, `legacy_operations.py`, `raven_operations.py`):**
   - **Root cause:** Repeated `yaml.safe_load` / `load_ir` calls spent tens of seconds in pure-Python YAML parsing.
   - **Fix:** Added `CSafeLoader` fast paths (`read_yaml_fast`, `load_catalog_fast`, `load_supplemented_fast`, `_resolve_text_assets_fast`) with mtime/size stat guards.
4. **Measured quiet-room raycast, visibility, & scene-elapsed overhead (`botanical_navigation.py`, `botanical_flight.py`, `botanical_volume_navigation.py`, `botanical_sight.py`, `botanical_runtime_bodies.py`, `botanical_scene_positions.py`, `botanical_spell_volumes.py`, `game_botanical_quiet_movement.py`, `game_botanical_support_actions.py`, `game_botanical_object_support.py`, `game_botanical_scene_elapsed.py`, `game.py`):**
   - **Root cause:** Redundant full-arena `ArenaGeometry` comparisons, per-call `_actual_frame_observation` rebuilds inside `_build_projected_game_state()`, JSON-tree construction in `_pin()`, unpruned perimeter-wall ray checks, and $O(\text{reactions}^2)$ tuple rebuilds over multi-day elapsed turns.
   - **Fix:** Guarded `_GEOM_CACHE`/`_arena_geometry_equal` (`_b_verified=True`), AABB wall pruning in `_actual_scene_visibility`, direct SHA-256 byte streaming (`_pin_encode`), single outer frame observation around read-only state projection, scoped mid-txn `_program_pin`, and $O(\text{units})$ `_ReactionStartedSet`.
5. **Campaign store JSON re-validation, `runtime_bindings` lookups, & `/campaigns*` session deep copies (`campaign_store.py`, `campaign_state.py`, `campaign.py`, `campaign_player.py`, `campaign_packages.py`, `campaign_arcs.py`, `campaign_regions.py`, `district_presentation.py`, `district_services.py`, `district_w5_spells.py`, `district_temple_supply.py`, `program_identity.py`, `game_c5_revivify_inventory_delta.py`, `session_runtime.py`):**
   - **Root cause:** Every SQLite read re-validated unchanged JSON bytes and deep-copied records twice across `PlayerCampaignSession._before_publish` → `CampaignSession._before_publish`; `self.runtime_bindings` was re-evaluated `~36k` times inside presentation loops; `has_light`, `district_w5_spells`, and `withdrawal_route` deep-copied state before trivial negative checks; `/campaigns*` HTTP routes deep-copied idle `GameSession` instances on every POST.
   - **Fix:** Byte-exact validated payload LRU cache with Rust `model_validate_json(..., context={"_verified_complete_json": True})`, `get_revision_verified` / `get_revision_and_region`, `_prepare_ordinary_region_with_record`, direct `validate_presentation`, loop-hoisted `runtime_bindings`, early negative exits, `verified_pins` fast path (guarded for monkeypatched test stubs), and preserved idle session references on `/campaigns*` routes.
6. **Single-file critical-path bottlenecks & static tail serialization (`scripts/verify.py`, `scripts/backend_test_timings.json`):**
   - **Root cause:** Four huge test files (`test_bm29_quiet_movement.py`, `test_bm28_support_flight.py`, `test_bm29_native_scene_elapsed.py`, `test_campaign_arc_migration.py`) dominated wall makespan, and static/frontend scopes waited until every backend worker exited.
   - **Fix:** Split those 4 files with `0` dropped tests, overlapped read-only static/frontend scopes onto freed backend tail cores (`0.9s` net wall overhead), raised `resolve_backend_workers("auto")` cap from `16` to `min(cpu_count, 24)`, and refreshed timing weights for all `444` files.

### 2. Cross-Client Bugs & Live Playtest Findings

1. **`visual_f6` End Turn (`botanical_flight_encounter_mismatch`, `engine-backend/game_visual_fixtures.py`):**
   - **Root cause:** The visual fixture created a mismatched encounter identifier/measured room pairing that failed `botanical_flight.py` encounter invariants on End Turn.
   - **Fix:** Built a self-contained 12×12 measured botanical fixture (`encounter.visual_f6`) with genuine `candidate_v8` / `DistrictSession` / `MeasuredObjectProjection` / `MonsterWebObject` records (`tests/test_visual_fixtures.py` `5/5` pass; live Playwright End Turn verified `HTTP 200`).
2. **Fresh-clone git dependency in `test_campaign_arc_migration.py`:**
   - **Root cause:** Tests shelled out to `git archive 19d20985`, failing on shallow or repackaged clones without commit `19d20985`.
   - **Fix:** Checked in the verified extracted contract fixture (`engine-backend/tests/fixtures/restructuring/baseline_19d20985_contract.json`) while keeping `BASELINE_19D20985_COMMIT` exported and all `22` immutable SQLite fixtures untouched.
3. **Raven live playtest bug 1 — `sabotage_1905_camp` oil flask (`adventure/raven_operations.py`, `campaign_arcs_raven.py`):**
   - **Root cause:** Camp sabotage checked only individual character gear rather than Wessex shared party fire-gear stores and had a mismatched cooldown key.
   - **Fix:** Draw `oil_flask` from party stores with `shared_consumables` sync and unified rogue cooldown key (`test_raven_1905_sabotage_button_uses_party_oil_stores`).
4. **Raven live playtest bug 2 — `rv:seal_hydra` infinite retry soft-lock (`campaign_arcs_raven.py`):**
   - **Root cause:** `_create_fresh_session` / `_load_session` did not bind `rsess.rng = resources.rng` or persist `rng_state=rsess.rng.getstate()`, so failing the DC 15 Athletics check re-rolled the exact same failing roll forever.
   - **Fix:** Bound and persisted `rsess.rng` state across calls (`test_raven_1701_fire_seal_advances_rng_and_seals_hydra_cave`).
5. **`ai_tactical.py` `magic_jar_soul` `KeyError` (`test_c5_magic_jar.py`):**
   - **Root cause:** Tactical AI assumed every combatant's body unit ID existed in active enemy targeting lookup during Magic Jar soul projection.
   - **Fix:** Guarded body lookup when soul-projected (`test_c5_magic_jar.py` `5/5` pass).
6. **Pre-existing OA playback flake (`tests/test_campaign_district_live_checkpoint.py:175`):**
   - **Root cause:** Unseeded enemy Opportunity Attack during `reachable_tiles[0]` move produced `playback["kind"] == "combat"` instead of `"move"`, causing hardcoded `settle_move` to raise `ValueError: No move to settle`.
   - **Fix:** Select `settle_move` vs `settle_combat` from `at_move["combat"]["playback"]["kind"]`.
7. **Browser UI layout bugs (`map-visualizer/`):**
   - Shifted `quiet_cast` / `object_round` top-right overlays clear of `BattleHUD`'s `LOG` box, converted `SmokingBayArcWorkspace` to an above-the-fold responsive grid at `1366×768`, fixed 3rd+ L5+ hub hook clipping in `CampaignHUD.tsx`, and updated `useSessionRestoration.ts` `handleStartGame` to use `navigateScreen("parties")`. Verified live across `1280×720`, `1366×768`, `1920×1080`, and `3440×1440` (`0` errors, `overlaps: false`).

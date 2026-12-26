# R6 Engine & Test Restructuring — Final Verification & Closeout (`FINAL`)

Recorded on **19 December 2026** on branch `ticket/TKT-25` (integrating Waves 0–11, `TKT-1`–`TKT-25`, on top of `master` @ `84489419`).

---

## 1. Integrated Provenance & Scope

| Item | Verified value |
| --- | --- |
| Integrated code revision (pre-closeout merge head) | `84489419` (`merge: integrate TKT-24 (V3b wire app/page.tsx onto hooks & live browser QA) [skip ci]`) |
| Baseline comparison commit (`BASE`) | `19d20985bc20fab1172a63313df64621e35ce6df` (`130f809d` Smoking Bay merge verified ancestor) |
| Active `engine_fingerprint()` | `77489056d96705c17d9a12b1a9d52015bafbd189d098dd8224c04708725f2c42` |
| Campaign / SQLite / Manual Save schemas | `CURRENT_SCHEMA = 13`, SQLite `PRAGMA user_version = 2` (lazy upgrade from `v1`, read-only `v1` preserved), `ManualSave` `format_version = 2` (read-only `v1` preserved) |
| Authoring & procedure freezes | **17/17 PASS** (`127` unique files hashed in `0.19s`; zero unreleased frozen files modified) |
| Immutable baseline SQLite fixtures | **22/22 PASS** (exact byte sizes & SHA-256 digests verified before and after all drills against `engine-backend/tests/fixtures/restructuring/manifest.json`) |
| C1 golden combat traces | **8/8 PASS** (`engine-backend/tests/combat_trace.py --compare`) |
| OpenAPI → TypeScript schema parity | **PASS** (`scripts/export_api_types.py --check`, `80,976` bytes LF, `222` schemas + `5` supplemental models, `43` routes) |
| Host environment | `Windows-11-10.0.26300-SP0`, `32` logical CPUs, Python `3.12.12` (locked `uv`), Node `v24.16.0` / npm `11.13.0` |
| Hosted CI / Git push | **Not triggered** (local verification only per pre-2027-01-01 no-Actions guardrail; `[skip ci]` local commits only) |

### Summary of Delivered Tracks (Gate + Waves 5–11)

- **Gate (`SUB-1` / `TKT-1`):** Independent `campaign_safety` GO sign-off on `a56d53ea` (`f80176b09c17...`), authorizing Waves 5–11 ([campaign-safety-checkpoint.md](campaign-safety-checkpoint.md)).
- **Runtime Performance (`SUB-2` / `H2` — `TKT-2`, `TKT-3`):** Extracted `engine-backend/adventure/program_identity.py` separating verified immutable `Program` structural pinning (`ProgramStorageGuard`) from uncached mutable work/factory graphs (`mutable_graph_digest`), wired into `game_botanical_scene_elapsed.py`, `adventure/district_quiet_cast.py`, and `game_c5_revivify_inventory_delta.py` ([benchmark.md](benchmark.md) §8).
- **Regional Arc Adapters (`SUB-3` / `A1`–`A4` — `TKT-4`–`TKT-9`):** Defined typed `RegionalArcAdapter` contract (`campaign_arc_contract.py`), migrated all five arcs (`campaign_arcs_borders.py`, `campaign_arcs_legacy.py`, `campaign_arcs_raven.py`, `campaign_arcs_vasan.py`, `campaign_arcs_smoking_bay.py`) behind a single registry, retired duplicated coordinator branching in `campaign_arcs.py`, and exposed additive backend-owned `ArcOptionView.launch_intent` (`ArcLaunchIntentSpec`).
- **Combat & World Modularization (`SUB-4` / `C1`–`C5`, `W1` — `TKT-10`–`TKT-19`):**
  - `C1`: Recorded MRO audit + 8 deterministic golden traces (`tests/combat_trace.py`, `tests/fixtures/combat_traces/`, [combat-boundaries.md](combat-boundaries.md)).
  - `W1`: Extracted `adventure/world_projection.py` behind `WorldSession`'s public API with re-entrant `_projection_guard`.
  - `C2`–`C5`: Extracted `game_action_dispatch.py` (retiring all 5 outer `apply` overrides onto `INTERCEPTOR_HOOKS`), `game_targeting.py`, `game_visibility.py`, `game_movement.py`, `game_damage.py`, `game_reactions.py`, `game_turn_effects.py`, `game_initiative.py`, and `game_ability_dispatch.py` (migrating 116 explicit catalog-backed C5 ability IDs and publishing the complete 51-method `GameSession.__mro__` residual override inventory).
- **Visualizer Cleanup (`SUB-5` / `V1`–`V3` — `TKT-20`–`TKT-24`):**
  - `V1`: Built deterministic one-way generator `scripts/export_api_types.py` emitting LF-pinned `map-visualizer/lib/generated-api.ts`, wired `--check` drift detection into `scripts/verify.py` (`contracts` & `frontend`), migrated `lib/{types,campaign,api}.ts` onto generated types, and added `test_api_schema_parity.py` + `lib/api-contract.test.ts`.
  - `V2`: Split `RegionalArcPanels.tsx` into five per-arc workspaces + shared controls under `map-visualizer/components/regions/`, consumed backend `launch_intent` in `lib/regional-launch.ts` / `CampaignHUD.tsx`, and verified all 5 arcs + Borders resume regression in Playwright.
  - `V3`: Extracted pure single displayed-arena selector (`lib/arena-selection.ts` + `lib/arena-selection.test.ts`) and four focused hooks (`app/hooks/{useSessionRestoration,useCampaignOrchestration,usePlaybackAck,useArenaInput}.ts`), wired `app/page.tsx` cleanly onto them, and closed the `StartupCredits` reload-restore race (`restoreGenerationRef` + `nextScreenAfterCreditsDismiss`).

### Monolith Decomposition Deltas (`19d20985` → Final)

| File | `BASE` (`19d20985`) | Final | Delta |
| --- | ---: | ---: | ---: |
| `engine-backend/campaign_arcs.py` | `3,390` | `1,705` | **`-1,685`** |
| `engine-backend/game.py` | `5,626` | `4,466` | **`-1,160`** |
| `engine-backend/adventure/world.py` | `3,731` | `2,833` | **`-898`** |
| `map-visualizer/components/RegionalArcPanels.tsx` | `2,104` | `22` | **`-2,082`** |
| `map-visualizer/app/page.tsx` | `1,607` | `1,293` | **`-314`** |
| `map-visualizer/lib/types.ts` | `744` | `220` | **`-524`** |
| `map-visualizer/lib/campaign.ts` | `449` | `262` | **`-187`** |

---

## 2. Full Test Inventory Reconciliation (`BASE` → Final)

Every pre-existing test file and test definition collected at `BASE` (`19d20985`) remains present and executed; **zero test files were removed and zero test definitions were dropped (`DROPPED_TEST_DEFS = []`)**.

| Metric | `BASE` (`19d20985`) | Gate (`a56d53ea`) | **Final (`ticket/TKT-25`)** | Delta vs. `BASE` |
| --- | ---: | ---: | ---: | --- |
| Backend test files | `327` | `335` | **`348`** | **`+21`** (`0` removed) |
| Backend collected & recorded node IDs | `5,807` | `6,107` | **`6,286`** | **`+479`** (`0` dropped) |
| Backend passed | `5,804` | `6,104` | **`6,283`** | **`+479`** |
| Backend failed / errors / xfailed | `0 / 0 / 0` | `0 / 0 / 0` | **`0 / 0 / 0`** | `0` |
| Backend skipped (Windows POSIX-only) | `3` | `3` | **`3`** | `0` (exact same 3 IDs) |
| Frontend assertion suites (`lib/*.test.ts`) | `15` | `15` | **`18`** | **`+3`** (`api-contract`, `regional-launch`, `arena-selection`) |
| Isolated browser QA cases (`--scope browser`) | `8` | `8` | **`8`** | **`8/8 PASS`** |

- **Exact 3 historical Windows skips preserved unchanged:**
  - `tests/test_qa_isolation.py::test_stopped_server_port_can_be_checked_after_active_close`
  - `tests/test_qa_process_cleanup.py::test_cleanup_stops_workers_even_after_launcher_exits[False]`
  - `tests/test_qa_process_cleanup.py::test_cleanup_stops_workers_even_after_launcher_exits[True]`
- **Final reconciliation test fixes applied on `ticket/TKT-25` (caught by full `scripts/verify.py`):**
  1. `engine-backend/tests/test_campaign_borders_resume.py::test_safe_launcher_options_fresh_vs_slice1_vs_slice2`: updated `expected_option_fields` to include the additive `TKT-9` (`A4b`) `"launch_intent"` field and added explicit `o.launch_intent.type == "regional_arc"` assertions.
  2. `engine-backend/tests/test_raven_integrated_api_and_combat.py::_make_l6_campaign`: wired deterministic `rng=random.Random(seed)` (`seed=616`) into `PlayerCampaignSession.create(...)` so `test_raven_slice2_three_lever_hq_bounded_forces_and_save_reload` cannot be randomly disrupted by unseeded CR-10 Autarch Elana initiative rolls.

---

## 3. Measured Verification Timings & Honest Budget Accounting

### 3.1 Full Non-Browser & Tiered Verification

- **Full verification command:** `uv run --project engine-backend --locked python scripts/verify.py --workers 16 --timings-out <scratch>/final-full.json`
- **Run ID:** `20261219T011752Z-p22404-554e809a` — **Verification PASSED** (`exit 0`).
- **All 7 non-browser scopes PASSED:** `backend` (`6,283` passed, `3` skipped, `0` failed across `348` files), `text`, `contracts` (incl. `export_api_types.py --check`, strict AdventureIR & candidate schemas, extension surfaces), `freezes` (`17/17` / `127` unique files hashed in `0.19s`), `assets` (`1,810/1,810` decodes, `25` directional identities), `catalogs` (`151` demo aliases, `59` named cases, `scripts/check_invariants.py`), and `frontend` (Next route typegen `1.0s`, strict `tsc` `14.8s`, zero-warning ESLint `30.9s`, `18/18` assertion suites).

| Check | `BASE` (`19d20985`) | Gate (`a56d53ea`, 16w) | **Final (`ticket/TKT-25`)** | Target Budget | Status |
| --- | ---: | ---: | ---: | --- | --- |
| `--tier quick` (`12` files, `120` tests, 7/7 domains) | N/A | `7.7s` | **`7.4s`** (`7.9s` proc) | `5–15 s` | **Within budget** |
| `pytest --collect-only -q` (`348` files) | `13.83s` (`5,807`) | — | **`9.01s`** (`6,286`) | Fast local collection | **Improved (`-34.9%`)** |
| Full `scripts/verify.py` (non-browser, `16` workers) | `2,219s` (`36m 59s`, 8w) | `1,475s` (`24m 35s`, 16w) | **`1,439.0s` (`23m 59s`, 16w)** | `10–15 min` (aspirational) | **PASS (`-35.2%` vs BASE; over target budget)** |
| Backend pytest wall (`16` workers) | `2,200.4s` (8w) | `1,445.3s` (16w) | **`1,418.84s`** (16w) | — | `6,283` passed, `3` skipped, `0` failed |
| Isolated browser QA (`--scope browser`, `8` cases) | — | `372.8s` | **`395.5s`** (`8/8 PASS`) | Separate release check | **PASS (`23/23` PNGs inspected)** |

#### Top Bottleneck Files (Final 16-Worker Run `20261219T011752Z-p22404-554e809a`)

| File | Tests | Worker | Wall Time |
| --- | ---: | --- | ---: |
| `tests/test_bm29_quiet_movement.py` | `32` | `worker-1` | **`1,413.89s`** (single-file critical path) |
| `tests/test_bm28_support_flight.py` | `54` | `worker-2` | **`1,055.91s`** |
| `tests/test_bm29_native_scene_elapsed.py` | `123` | `worker-3` | `728.83s` |
| `tests/test_campaign_arc_migration.py` | `118` | `worker-13` | `600.23s` |
| `tests/test_bm29_foreign_fog_readers.py` | `17` | `worker-4` | `488.87s` |

> [!NOTE]
> **Honest budget-miss accounting (`Full` tier target `10–15 min`):**
> `H2` delivered **`2.91×–3.52×`** warm-median speedups on `harbor-temple`, **`3.17×`** on `regional`, and **`1.49×`** on `measured` (`docs/restructuring/benchmark.md` §8), and full `scripts/verify.py` dropped **`35.2%`** (`36m 59s → 23m 59s`) despite adding **`+479`** tests. However, `tests/test_bm29_quiet_movement.py` (`1,413.89s` solo) and `tests/test_bm28_support_flight.py` (`1,055.91s` solo) remain file-atomic critical paths because measured quiet-room pathfinding, sight/fog raycasting, and multi-round simulation dominate (`82.5%` of measured-scene runtime). No tests were suppressed or skipped to chase the budget; cutting full wall time below `15 min` requires either splitting those monolithic measured test files or optimizing measured room-map/raycast construction itself.

### 3.2 Browser QA & Live Visual Verification

- **Isolated browser batch (`scripts/verify.py --scope browser`, ports `3031`/`8031`, `395.5s`):** **8/8 PASS** in a single batch (`f4-lighting` `88.9s`, `smoke` `7.4s`, `move-and-settle` `57.3s`, `initiative-ties` `67.2s`, `reliability-supplies` `41.3s`, `f2-rewards` `41.7s`, `f3-spells` `77.7s`, `reliability-capacity` `6.0s`). All **`23/23` freshly captured PNGs** (`f2-bearer`, `f2-wand-actions`, `f3-alter-active`, `f3-alter-choice`, `f3-command-choice`, `f4-dark`, `f4-extinguished`, `f4-map-yaw0/1`, `f4-supplies`, `qa-3031-f2-rewards`, `qa-3031-f3-spells`, `qa-3031-f4-lighting`, `qa-3031-initiative-ties`, `qa-3031-initiative-ties-yaw0`, `qa-3031-move-and-settle`, `qa-3031-move-and-settle-yaw0..3`, `qa-3031-reliability-capacity`, `qa-3031-reliability-supplies`, `qa-3031-smoke`) were directly inspected via `read_file`: crisp sprites, portraits, world-XZ isolines, lighting/PitShaft, all 4 isometric yaws, and zero HUD/layout regressions.
- **Regional & V3 live Playwright journeys (verified on integrated branches `TKT-22` & `TKT-24`):**
  - All 5 regional workspaces (`Borders`, `Legacy`, `Raven`, `Vasan`, `Smoking Bay`) at `1366×768` & `900×768`, Borders progression across hub return + `Resume this arc`, Legacy disabled action, Smoking Bay `0909` Maelstrom underwater combat + tie prompt + withdraw.
  - `StartupCredits` reload-restore Timing A (delayed `/game/state` + fast `Continue`) and Timing B (post-restore `Continue`), `returnToMenu`, sub-screen nav cancellation, and live measured `QuietRoom` (`quiet_movement`, `quiet_cast` `Fly`, `object_round` cabinet strike) with `0` console/page/network errors.

---

## 4. Repeated Disposable Migration, Failure-Injection & Rollback Drills

Executed on isolated disposable copies (zero touches to live `engine-backend/data/` or baseline fixtures; `22/22` fixture SHA-256 hashes verified identical before and after):

1. **Legacy-to-v2 Migration (Idempotency & Read-Only Sidecar Preservation):**
   - Copied `regional_borders`, `regional_smoking_bay`, and `regional_vasan` from `engine-backend/tests/fixtures/restructuring/` into disposable directories and ran `migrate_all_legacy_arc_sidecars` twice.
   - Result: all three reported `imported` → `already_imported`, upgraded `campaigns.sqlite3` to `PRAGMA user_version = 2` with `campaign_regions` populated, and left every `campaign_arcs.sqlite3` sidecar **SHA-256 byte-identical**.
2. **Failure-Injection & Fresh-Subprocess Restart Parity (`PYTHONHASHSEED=714`):**
   - Injected `OSError("TKT-25 injected _write_region disk fault")` on `CampaignStore._write_region` during a live Borders regional travel (`leg.bm.0913_to_0912`) after entering Borders (`rev=1`, `loc.bm.harbor`).
   - Result: live session stayed at `rev=1`; reopening in a fresh Python subprocess read exact pre-fault state `{"rev": 1, "elapsed": 0, "loc": "loc.bm.harbor"}`. Removing the fault and retrying succeeded cleanly, and a second fresh subprocess read exact post-commit state `{"rev": 2, "elapsed": 1200, "loc": "loc.bmb1.fishing_dock"}`.
3. **Post-Cutover Rollback Reverse Export & Damaged-Source Refusal:**
   - Exported the post-cutover v2 root (containing the progressed Borders campaign + format-v2 manual save) via `campaign_manual_saves.export_to_legacy_v1_layout(source_root, target_root, dispatch=campaign_api.dispatch)`.
   - Result: source `campaigns.sqlite3` and `campaign_manual_saves.sqlite3` stayed **SHA-256 byte-identical**; target produced `campaigns.sqlite3` at `PRAGMA user_version = 1` (`{"campaigns"}` only), `campaign_arcs.sqlite3` with `2` `arc_states` rows (campaign + manual save), and strict legacy 6-key format-v1 manual save (`digest`, `engine_fingerprint`, `events`, `origin`, `summary`, `version`).
   - Corrupting adjacent `campaign_manual_saves.sqlite3` in a separate disposable copy caused `export_campaigns_to_legacy_v1` to raise `RecordUnavailable` **before staging** with zero target directory created.

### Rollback Procedure (Operational Reference)

- **Pre-cutover (before any v2 writes):** Check out `19d20985`; untouched `user_version = 1` `campaigns.sqlite3`, `campaign_arcs.sqlite3`, and format-v1 `campaign_manual_saves.sqlite3` continue reading/writing unchanged.
- **Post-cutover (after v2 writes exist):** Keep the post-cutover `ENGINE_DATA_DIR` intact as backup and run `campaign_manual_saves.export_to_legacy_v1_layout(source_root, target_root, dispatch=campaign_api.dispatch)` (or `adventure.campaign_store.export_campaigns_to_legacy_v1` for campaign-only export) into a **fresh empty** `target_root`, then point the rolled-back build at `target_root`. Never downgrade a Borders Slice 2 campaign containing non-empty promoted `slice1_*` carry-over fields — the exporter fails closed before staging to prevent silent quest loss; recover forward on the current engine instead ([save-compatibility.md](save-compatibility.md) §4.3).

---

## 5. Residual Coupling, Known UI Notes & Unverified Paths

1. **Combat MRO residual overrides (`docs/restructuring/combat-boundaries.md` §5):** `51` multi-class methods remain on `GameSession.__mro__` (mostly thin measured-scene/support-top/quiet-movement wrappers delegating via `super()` to extracted core helpers), plus `6` non-`TKT-19` coarse dispatch batch entries (`c5_l6_12`, `c5_species`, `c5_monk`, `c5_warlock`, `c5_caster`, `l2_ability`, and `selection_status_area` fallback). All `apply` overrides and all `TKT-19` C5 batch catch-alls are retired.
2. **Remaining runtime hashing/simulation costs (`docs/restructuring/benchmark.md` §8):** `ProgramStorageGuard.unchanged()` walks `23,509` reachable nodes (`~27 ms/call`) to guarantee nested-mutation/alias/callback safety without ID-only caching; `194` direct mutable `_replay_fingerprint` calls in measured scenes remain intentionally uncached; `other_request_work` (`82.5%` in `measured:herbarium_quiet`) is dominated by quiet room-map/raycast simulation.
3. **Pre-existing non-R6 visualizer layout notes (observed during `TKT-22`/`TKT-24` Playwright checks, out of R6 scope):**
   - `quiet_cast` and `object_round` top-right action overlays (`right-3 top-3 z-30`) overlap `BattleHUD`'s top-right `LOG` box.
   - `SmokingBayArcWorkspace` uses stacked `campaign-scene-workspace` layout (actions below the fold at `1366×768`), and a 3rd L5+ hub hook clips slightly in the right sidebar at `1366×768`.
   - `useSessionRestoration.ts` `handleStartGame` uses `setScreen("parties")` rather than `navigateScreen("parties")` (benign, unreachable as a reload-restore race).
4. **Honest unverified paths:**
   - **Hosted GitHub Actions CI:** Not triggered (waived/paused until `2027-01-01` per workspace policy; all verification is local).
   - **Linux / POSIX-only tests:** The `3` POSIX-only tests (`test_qa_isolation.py`, `test_qa_process_cleanup.py`) remain skipped on Windows.
   - **Smoking Bay live combat banner + post-combat retreat in `V2`:** `ArcCombatOverlayBanner` was verified verbatim in `components/regions/shared.tsx` and live Smoking Bay `0909` Maelstrom underwater combat + withdrawal was exercised in `TKT-24`, though a full post-victory settlement banner in `SmokingBayArcWorkspace` was verified by backend/unit tests rather than a live browser victory kill.

---

## 6. Post-R6 Follow-Up: Test Speed & Residual Engine Coupling

Completed as a focused follow-up addressing both optional items from §3.1 and §5.1 while preserving `17/17` freezes, `8/8` C1 golden combat traces (`tests/fixtures/combat_traces/`, never regenerated), `0` dropped tests, and fail-closed runtime validation.

### 6.1 Measured-Scene Runtime Optimizations & Full-Suite Timing (Now Within `10–15 min` Target)

- **Fail-closed runtime optimizations (zero skipped validation, zero ID-only caching):**
  - `engine-backend/adventure/program_identity.py`: vectorized `ProgramStorageGuard.unchanged()` and added `GraphStorageGuard` / `compile_graph_storage_guard(..., reuse_program_guard=True)` using C-level `itertools.chain.from_iterable` + `map(operator.is_, ...)` + cached class descriptor checks.
  - `engine-backend/game_botanical_support_actions.py`: replaced per-node `_StorageGuard` / `inspect.getattr_static` walks in `_capture_storage_guards` with `compile_graph_storage_guard(..., max_node_limit=100_000, reuse_program_guard=True)` and eliminated the redundant duplicate entry `_replay_fingerprint` when storage guards are active (outer entry/exit proofs preserved).
  - `engine-backend/adventure/botanical_scene_positions.py` & `engine-backend/adventure/botanical_navigation.py`: added fail-closed guarded `_SOURCE_CACHE`, `_GEOM_CACHE`, and `_arena_geometry_equal` (eliminating repeated `ArenaGeometry.model_validate(model_dump())` and `pydantic.__eq__` across separate copied `ArenaGeometry` instances), plus 1×1 body lookup fast paths.
  - `engine-backend/adventure/botanical_volume_navigation.py`, `engine-backend/adventure/botanical_flight.py`, `engine-backend/game_authored_object_measured.py`, `engine-backend/adventure/botanical_runtime_bodies.py`, `engine-backend/game_botanical_object_support.py`, `engine-backend/game_botanical_support_flight.py`: bounding-box overlap checks, fail-closed guarded `placement_fingerprint()` cache, single `_facts()` evaluation per frame in `validate_measured_object_records()` / `runtime_body_facts()` / `_snapshot()`.
  - `engine-backend/game_movement.py` & `engine-backend/game_botanical_quiet_movement.py`: wrapped `plan_quiet_destinations` ground probing in one `_actual_frame_observation` and memoized pure `edge_fn`/`legal_standing_fn` calls per frame.
  - `scripts/verify.py`: raised `resolve_backend_workers("auto")` cap from `min(cpu_count, 8)` to `min(cpu_count, 16)` (maintaining strict file atomicity) and refreshed `scripts/backend_test_timings.json` (`348/348` complete files).

- **Full verification run (`uv run --project engine-backend --locked python scripts/verify.py`, `16` auto workers, run ID `20261219T070544Z-p47648-2ae5bb44`):**
  - **Result:** **Verification PASSED** (`exit 0`, all `7/7` non-browser scopes: `backend`, `text`, `contracts`, `freezes` `17/17`, `assets`, `catalogs`, `frontend`).
  - **Backend tests:** **`6,287` passed, `0` failed, `3` skipped** (`6,290/6,290` recorded across `348` files; `+4` new fail-closed/MRO/harness tests vs. R6 Final).
  - **Active `engine_fingerprint()`:** `7aa611ecd675d8fdc6c8d04dc5cfd74eec5d2d03f4d7903f9bbc2b30e43ef3ed`.

| Metric | `BASE` (`19d20985`, 8w) | R6 Final (`TKT-25`, 16w) | **Post-Follow-Up (16w auto)** | Speedup vs. R6 Final | Target |
| --- | ---: | ---: | ---: | ---: | --- |
| Full `scripts/verify.py` (non-browser) | `2,219s` (`36m 59s`) | `1,439.0s` (`23m 59s`) | **`647s` (`10m 47s`)** | **`2.22×` (`-55.0%`)** | **`10–15 min` (MET)** |
| Backend pytest wall (`348` files) | `2,200.4s` | `1,418.84s` | **`618.72s` (`10m 19s`)** | **`2.29×`** | Worker idle `17.4%` |
| `tests/test_bm29_quiet_movement.py` (`32` tests) | — | `1,413.89s` | **`606.52s`** | **`2.33×`** | Solo critical path |
| `tests/test_bm28_support_flight.py` (`54` tests) | — | `1,055.91s` | **`377.74s`** | **`2.80×`** | — |
| `tests/test_bm29_native_scene_elapsed.py` (`123` tests) | — | `728.83s` | **`248.23s`** | **`2.94×`** | — |
| `tests/test_bm29_foreign_fog_readers.py` (`17` tests) | — | `488.87s` | **`117.01s`** | **`4.18×`** | — |
| `benchmark_campaign.py --non-http-smoke measured` | `46.442s` (H1 warm) | `31.238s` (H2b warm) | **`10.929s`** (`digest=bc1fdf5cec97`) | **`2.86×` vs. H2b** | Exact state/RNG parity |

### 6.2 Residual Engine Coupling Retired

- **Coarse ability-dispatch batch entries (`6 + 1` → `0`):** Retired `c5_l6_12`, `c5_species`, `c5_monk`, `c5_warlock`, `c5_caster`, `l2_ability` in `DEFAULT_ABILITY_REGISTRY` and `selection_status_area` in `DEFAULT_AREA_REGISTRY` onto explicit catalog-backed `ResolverEntry` items in `engine-backend/game_ability_dispatch.py` (`tests/test_combat_ability_parity.py` enforces `ability_batches == []` and `area_batches == []`).
- **`GameSession.__mro__` multi-class overrides (`51` → `0`):** Retired `50` multi-class overrides across `to_state`, `_require_supported_action_consumer`, `_enqueue`, `_advance_queue`, `_validate_queued_walk`, `_validate_queued_flight`, `_attack`, `_hurt`, `_remove_dead`, `_resolve_block_event`, all `29` targeting/visibility/movement/flight overrides, `_ability_enablement`, `_cast_status_area`, `_area_*`, `_fireball_*`, `_resolve_fireball`, `_ignite_webs`, and dead shadowed `L2AbilityMixin._resolve_aid` onto explicit ordered hook tuples in `game_action_dispatch.py` and single-owner base methods ([combat-boundaries.md](combat-boundaries.md) §5). In `TKT-131`, the final shadowed override (`C5AidMixin._resolve_ability`) was retired after migrating the sole standalone non-`GameSession` composition (`tests/test_combat_ability_parity.py`) onto `game_ability_dispatch.dispatch_aid_early` and `game_c5_aid.StandaloneAidResolverAdapter` (outside `GameSession.__mro__`), leaving `_GameSessionBase._resolve_ability` as the sole owner (`tests/test_combat_dispatch.py::test_gamesession_mro_overrides_retired_to_zero`).
- **Golden traces & non-verified scope:** `8/8` C1 golden combat traces pass verbatim (`engine-backend/tests/combat_trace.py --compare`). Browser QA (`--scope browser`) was not re-run in this follow-up because no `map-visualizer/` code or UI assets were modified.

---

## 7. MS-3 Integrated Check (24 December 2026)

Recorded by `TKT-132`. Sections 1 to 6 are the results of 19 December 2026 and are unchanged.

| Item | Verified value |
| --- | --- |
| Verified revision | `2c297712` on `ms3-closeout`; only this section was edited afterwards. An earlier run on `d66ece62` also passed (`7,517` tests); QA then asked for the spell limits below |
| Command | `uv run --project engine-backend --locked python scripts/verify.py -j 12` |
| Result | **Verification PASSED**; `17/17` freeze checks passed |
| Backend tests | `7,518` passed, `0` failed, `3` skipped (`415` files) |
| Backend time | `1,066.8s`, on a machine shared with other work; not comparable with §6 |
| Skipped | The 3 POSIX-only tests of §5.4 |
| `engine_fingerprint()` | `84b536d0692dbf5463209effb9b0f81fd8debb67e14ae66347767c0d66bddbc2` |
| Golden combat traces | `8/8` match (`engine-backend/tests/combat_trace.py --compare`); files unchanged since `9b2bf3cb` (18 December) |
| Baseline SQLite fixtures | Unchanged; digests rechecked by `test_campaign_replay_compat.py` |
| Spell and feat coverage | 286 spells of levels 0–6 and 10 feats below level 19, compared with the PDF; none missing from the catalog. Three [spell limits](../c5-l4-l6-spell-matrix.md#remaining-limitations) remain open (`TKT-145`..`TKT-147`) |

- **Restart comparisons:** [method and findings](../../learnings/2026-12-23-interrupted-combat.md),
  [district](../visual/live-restart/district_report.json) and
  [regional](../visual/live-restart/regional_report.json) browser reports.
- **Integrated browser journey:** [report and images](../visual/ms3-integrated/report.json).
- **Spell and keyboard evidence:** [level 4](../visual/l4-spells), [level 5](../visual/l5-spells),
  [level 6](../visual/l6-spells/closeout/report.json), [keyboard](../visual/keyboard/report.json).
- **Resolved on the way:** parallel test workers shared one pytest cache (`eb28edee`), and the
  restart tests made their folders inside threads (`7bed88f0`).
- **Limits:** the three spell limits above, and those [listed here](../../learnings/2026-12-24-ms3-integration.md). Hosted CI and Linux were
  not run for this revision.

---

## 8. Verify Speedup (<5 min) & Cross-Client Debt Sweep (26 December 2026)

Completed to cut full `scripts/verify.py` wall time from `10m 47s` (`647s`) to `<5 min` (`<300s`), close every cross-client bug and browser UI layout issue tracked in §5.3 and `game-godot/PROGRESS.md`, live-verify Raven's 4 continuity variant scenes, and add an automated earned L1→L12 multi-arc continuity replay test — with **0 dropped tests**, **`17/17` freezes intact**, **`8/8` C1 golden combat traces intact**, and fail-closed validation preserved throughout.

### 8.1 Full-Suite Performance & Suite Splits (`647s` → `275.41s`, `2.35×` Faster)

- **Measured-scene, campaign, & loader optimizations (fail-closed, zero skipped validation):**
  - `engine-backend/adventure/district.py`: fixed the nested-tuple cache key in `_compose_session_packages` (raising multi-district `create`/`resume` cache hit rate from `0%` to `~99%`) and hoisted `runtime_bindings` outside scene/action/quest loops.
  - `engine-backend/adventure/equipment.py`: replaced the coin-by-coin `gear.capacity()` loop in `_cargo_loads_with_disk` with exact $O(k^2)$ water-fill (eliminating `9.33M` redundant capacity recomputations in `test_spell_closeout_l5.py`).
  - `engine-backend/adventure/loader.py`, `adventure/legacy_operations.py`, `adventure/raven_operations.py`: added `CSafeLoader` fast paths (`read_yaml_fast`, `load_catalog_fast`, `load_supplemented_fast`, `_resolve_text_assets_fast`).
  - `engine-backend/adventure/botanical_navigation.py`, `botanical_flight.py`, `botanical_volume_navigation.py`, `botanical_sight.py`, `botanical_runtime_bodies.py`, `botanical_scene_positions.py`, `botanical_spell_volumes.py`, `game_botanical_quiet_movement.py`, `game_botanical_support_actions.py`, `game_botanical_object_support.py`, `game_botanical_scene_elapsed.py`, `game.py`: guarded `_GEOM_CACHE`/`_arena_geometry_equal` (`_b_verified=True`), AABB perimeter-wall visibility pruning, direct byte-streaming SHA-256 `_pin_encode`, single outer `_actual_frame_observation` in `_build_projected_game_state()`, scoped mid-txn `_program_pin`, and $O(\text{units})$ `_ReactionStartedSet`.
  - `engine-backend/adventure/campaign_store.py`, `campaign_state.py`, `campaign.py`, `campaign_player.py`, `campaign_packages.py`, `campaign_arcs.py`, `campaign_regions.py`, `district_presentation.py`, `district_services.py`, `district_w5_spells.py`, `district_temple_supply.py`, `program_identity.py`, `game_c5_revivify_inventory_delta.py`, `session_runtime.py`: byte-exact validated payload LRU cache with Rust JSON roundtrip, `get_revision_verified` / `get_revision_and_region`, direct `validate_presentation`, `_prepare_ordinary_region_with_record`, `has_light` / `district_w5_spells` / `withdrawal_route` early exits, `verified_pins` fast path (preserving monkeypatched test hooks), and non-deepcopying idle session references on `/campaigns*` routes.
- **Single-file critical-path splits (`0` dropped tests) & verifier scheduling:**
  - Split `test_bm29_quiet_movement.py` (`606.52s` → `5` files), `test_bm28_support_flight.py` (`377.74s` → `3` files), `test_bm29_native_scene_elapsed.py` (`248.23s` → `2` files, `123/123` tests preserved), and `test_campaign_arc_migration.py` (`5` files).
  - `scripts/verify.py` & `scripts/backend_test_timings.json`: overlapped independent read-only static/frontend scopes onto freed backend tail cores (`0.9s` net wall overhead), raised `resolve_backend_workers("auto")` cap from `16` to `min(cpu_count, 24)` (`<=16`-thread hosts unchanged), and refreshed timing weights for all `444` test files.

| Metric | §6.1 Follow-Up (16w, `348` files) | **Current (24w auto, `444` files)** | Change | Target |
| --- | ---: | ---: | ---: | --- |
| Full `scripts/verify.py` (non-browser) | `647s` (`10m 47s`) | **`275.41s` (`4m 35s`)** | **`2.35×` (`-57.4%`)** | **`<5 min` (MET)** |
| Backend pytest wall | `618.72s` (`6,290` tests) | **`274.5s` (`7,641` tests)** | **`2.25×` (`+1,351` tests)** | Worker idle `5.8%` |
| Static + frontend wall overhead | `~28s` | **`0.9s` (tail-overlapped)** | **`-96.8%`** | All `7/7` scopes PASS |
| 16-worker pure CPU sum (`-j 16` ref) | `7,829s` (pre-sweep 444w baseline) | **`4,836.2s` (`327.13s` wall)** | **`-38.2%` CPU** | Zero skipped checks |
| Freeze checks / C1 golden traces | `17/17` / `8/8` | **`17/17` (`127` files) / `8/8`** | **Intact** | Fail-closed preserved |

### 8.2 Cross-Client Bugs & Browser UI Layout Debt Closed

1. **`visual_f6` "End Turn" failure (`botanical_flight_encounter_mismatch`):** Fixed in `engine-backend/game_visual_fixtures.py` by constructing a self-contained 12×12 measured botanical fixture (`encounter.visual_f6`) with genuine `candidate_v8` / `DistrictSession` / `MeasuredObjectProjection` / `MonsterWebObject` records; added `5` regression tests in `engine-backend/tests/test_visual_fixtures.py` and verified End Turn live via Playwright (`HTTP 200`, `0` errors, screenshots inspected).
2. **Fresh-clone failure in `test_campaign_arc_migration.py` (missing git commit `19d20985`):** Replaced live `git archive 19d20985` lookup with checked-in verified baseline fixture `engine-backend/tests/fixtures/restructuring/baseline_19d20985_contract.json` while preserving `BASELINE_19D20985_COMMIT` and all `22` immutable SQLite baseline fixtures.
3. **Additional server/test defects closed:** Fixed `ai_tactical.py` `magic_jar_soul` body lookup (`test_c5_magic_jar.py` `5/5` passing) and `test_campaign_district_live_checkpoint.py` unseeded Opportunity Attack playback settle flake.
4. **All 3 §5.3 browser UI layout bugs + `useSessionRestoration.ts`:**
   - Resolved `quiet_cast` / `object_round` top-right overlay collision with `BattleHUD`'s `LOG` box (`map-visualizer/app/page.tsx`, `app/globals.css`, `lib/arena-selection.ts`).
   - Replaced stacked `SmokingBayArcWorkspace` layout with above-the-fold responsive grid (`components/regions/SmokingBayArcWorkspace.tsx`, `components/regions/shared.tsx`).
   - Fixed 3rd+ L5+ hub hook clipping at `1366×768` (`components/CampaignHUD.tsx`) and updated `useSessionRestoration.ts` `handleStartGame` to call `navigateScreen("parties")`.
   - Verified via `frontend` scope (`tsc`, `eslint --max-warnings 0`, `23/23` TS tests) and live Playwright screenshots across `1280×720`, `1366×768`, `1920×1080`, and `3440×1440` (`0` console/HTTP/image/overflow errors, `overlaps: false` on both measured overlays, `6/6` harbor hooks visible, `4` Smoking Bay actions above fold).

### 8.3 Live Raven Continuity Scenes & Earned L1→L12 Multi-Arc Replay

- **Raven 4 continuity variant scenes live-verified (`1366×768` & `1920×1080`, `8` PNGs inspected, `0` errors):** Triggered `rinisar_camp_split-v1.png`, `rinisar_camp_cleared-v1.png`, `hydra_cave_sealed-v1.png`, and `hydra_cave_cleared-v1.png` via live browser clicks on isolated non-default ports (`:3097`/`:8097`). Live playtesting uncovered and closed 2 Raven gameplay bugs: `sabotage_1905_camp` now draws `oil_flask` from shared party stores (`adventure/raven_operations.py`, `campaign_arcs_raven.py`), and `rv:seal_hydra` now binds & persists `rsess.rng` across retries (`campaign_arcs_raven.py`), both covered by new regression tests in `engine-backend/tests/test_raven_integrated_api_and_combat.py`.
- **Automated full earned L1→L12 multi-arc continuity replay:** Added `engine-backend/tests/test_campaign_l1_to_l12_continuity_replay.py` playing a fresh L1 quartet (`0 XP`, `seed=2027`, zero synthetic XP/fact seeding) through Opening → Undercastle → Undercastle L2 → Botanical → Borders S1+S2 → Raven S1+S2 → Vasan S1 → Ostrobard S1+S2 → Smoking Bay S1+S2 → Dragon Mountain S1+S2 → L12 (`>=100,000 XP`), verifying all 4 organic K1 cross-arc ties, all 4 rumor verdicts, K3 clocks, shared gold/items, and mid-campaign + final SQLite `resume` & `manual.load_branch` parity.
- **Honest verification scope:** Full local `scripts/verify.py` (`7,638 passed, 3 POSIX skipped, 0 failed`), `8/8` golden combat traces, and live Playwright visual checks (`visual_f6`, all 3 UI layout fixes, all 4 Raven continuity scenes) all passed. Hosted GitHub Actions CI remains paused until `2027-01-01`; the `3` POSIX-only tests remain skipped on Windows; Godot client tests were not re-run in this sweep (concurrent Godot work in `game-godot/` left untouched).
- **Root-cause record:** [learnings/2026-12-26-verify-speedup-and-debt-sweep.md](../../learnings/2026-12-26-verify-speedup-and-debt-sweep.md).

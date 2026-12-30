# R6 Campaign Request Benchmark & Profiling Contract (`H1`)

Established for **Task H1** at integrated base revision `19d20985bc20fab1172a63313df64621e35ce6df` (after accepted `S1` and `T1`), under [docs/restructuring/PLAN.md](PLAN.md) and [docs/restructuring/tasks.yaml](tasks.yaml).

All benchmark executions run exclusively against disposable `tempfile.TemporaryDirectory` data roots, exercise unmodified SRD 5.2 campaign rules (see repository [NOTICE](../../NOTICE)), and never read or modify `engine-backend/data/` or the captured baseline fixtures under `engine-backend/tests/fixtures/restructuring/`.

---

## 1. Repeatable CLI Commands

Run from the repository root using locked `uv` on an **idle machine** (never concurrently with sibling workers or parallel test suites) with working Windows loopback access for FastAPI `TestClient`:

### Full Serialized Baseline Command (Coordinator Run)

```powershell
uv run --project engine-backend --locked python scripts/benchmark_campaign.py --mode all --repeats 3 --seed 20261214 --json-out tmp/h1-benchmark.json
```

### Targeted Workload & Verification Commands

```powershell
# Single-workload runs
uv run --project engine-backend --locked python scripts/benchmark_campaign.py --mode harbor-temple --repeats 3 --seed 20261214 --json-out tmp/h1-harbor-temple.json
uv run --project engine-backend --locked python scripts/benchmark_campaign.py --mode regional --repeats 3 --seed 20261214 --json-out tmp/h1-regional.json
uv run --project engine-backend --locked python scripts/benchmark_campaign.py --mode measured --repeats 3 --seed 20261214 --json-out tmp/h1-measured.json

# Live campaign fights: 40 combat requests each, with live autosave off or on (not part of `all`)
uv run --project engine-backend --locked python scripts/benchmark_campaign.py --mode combat-regional --repeats 1
uv run --project engine-backend --locked python scripts/benchmark_campaign.py --mode combat-district-autosave --repeats 1

# Optional multi-sample uninstrumented overhead measurement (3 uninstrumented warm repeats)
uv run --project engine-backend --locked python scripts/benchmark_campaign.py --mode all --repeats 3 --uninstrumented-repeats 3 --seed 20261214 --json-out tmp/h1-benchmark-3x.json

# Non-HTTP target-symbol, monkeypatch-lifecycle, and isolation verification (safe in restricted sandboxes)
uv run --project engine-backend --locked python scripts/benchmark_campaign.py --self-check

# Non-HTTP in-process functional smoke (verifies workload paths & profiler without loopback; NOT a benchmark baseline)
uv run --project engine-backend --locked python scripts/benchmark_campaign.py --non-http-smoke --mode all --seed 20261214
```

### Repeat & Fairness Protocol

- **Cold vs. warm separation:** Every workload/variant executes **1 cold sample** (run 1, recorded separately as `cold_sample`) followed by **`--repeats N` warm instrumented repeats** (default `N = 3`, aggregated via median as `warm_median`).
- **Instrumentation overhead:** Every workload/variant also executes **`--uninstrumented-repeats M` warm uninstrumented repeats** (default `M = 1`) with zero monkeypatches installed, recording `uninstrumented_warm_median_seconds`, `instrumentation_overhead_seconds = warm_median.total_seconds - uninstrumented_warm_median_seconds`, and `instrumentation_overhead_pct`.
- **Alternating pair order (`harbor-temple`):** Warm and uninstrumented repeats alternate execution order (`helper_reads -> direct_posts` on even repeats, `direct_posts -> helper_reads` on odd repeats) to cancel thermal and garbage-collection drift.
- **Per-trial isolation:** Each trial copies a read-only setup template into a fresh `tempfile.TemporaryDirectory`, mounts a fresh `JsonStore(trial_dir)` and fresh `SessionMiddleware(main.app)` inside `TestClient`, and uses a fresh `BenchTab` (`X-Game-Session`, `X-Game-Incarnation`, `If-Match`, `X-Request-Id`). Setup (party creation, expedition creation, district arrival, and initial `POST /campaigns/{id}/resume`) is strictly excluded from the timed action loop.

---

## 2. Input Sets & Workload Definitions

Default deterministic seed: `--seed 20261214` (injected into `PlayerCampaignSession.create(..., rng=random.Random(seed))` during setup only).

| Workload (`--mode`) | Setup (Excluded from Timer) | Measured HTTP Action Loop (`Tab` Protocol) | Expected Final Checkpoint |
| --- | --- | --- | --- |
| **`harbor-temple`** (`helper_reads` vs. `direct_posts`) | Exact `test_campaign_api.py` HTTP setup: create 4 heroes from `docs/focused-party-builds.json` via `POST /characters`, create `"Lanis expedition"` via `POST /parties`, start expedition via `POST /campaigns` with `rng=random.Random(seed)`. Per trial: copy template & `POST /campaigns/{id}/resume` (`{}`). | **8 alternating travel actions** (4 round trips): `temple -> harbor -> temple -> harbor -> temple -> harbor -> temple -> harbor`.<br>• **`helper_reads`** (exact `19d20985` `test_campaign_api.py` helper style): `GET /campaigns/active` (exit lookup) + `GET /campaigns/active` (revision lookup) + `POST /campaigns/{id}/intent` per move (**`16 GET + 8 POST = 24` HTTP requests**).<br>• **`direct_posts`**: take `revision` and exit route ID directly from the last successful `POST` response (**`0 GET + 8 POST = 8` HTTP requests**). | `location = "loc.bm.harbor"`, `revision = 8`, `elapsed_rounds = 80`. `helper_reads` and `direct_posts` must produce **bit-for-bit identical** final state and RNG tuple. |
| **`regional`** (`borders_slice1`) | Disposable Level-5 4-hero party (`hero-fighter` Champion, `hero-cleric` Life Domain, `hero-wizard` Evoker, `hero-rogue` Thief; `6,500 XP`, `600 gp`, matching `test_campaign_regional_arcs.py` and `S1`) created via `PlayerCampaignSession.create(..., rng=random.Random(seed), districts=registered_districts())`. Per trial: copy template & `POST /campaigns/{id}/resume` (`{}`). | **6 `direct_posts` HTTP `RegionalArcIntent` actions** (`0 GET + 6 POST = 6` HTTP requests):<br>1. `hub / enter_borders (slice="slice1")`<br>2. `borders / travel_regional (leg.bm.0913_to_0912)`<br>3. `borders / accept_signal_watch`<br>4. `borders / move_local (loc.bmb1.signal_tower)`<br>5. `borders / move_local (loc.bmb1.fishing_dock)`<br>6. `borders / travel_regional (leg.bm.0913_to_0912, reverse=True)` | `location = "loc.bm.harbor"`, `regional_arcs.active_arc = "borders"`, `borders.location_id = "loc.bm.harbor"`, `revision = 6`, `elapsed_rounds = 2400`. |
| **`measured`** (`herbarium_quiet`) | Disposable 4-hero expedition from `docs/focused-party-builds.json` walked through the production district route (`loc.bm.harbor` → `loc.bmu.gate` → Ilvaren talk → `action.bmb.survey.accept` → `loc.bmb.apron` → `loc.bmb.fork` → `loc.bmb.herbarium`, verifying `room_map_available == True` and populated `scene_positions` + `native_scene_receipts`). Per trial: copy template & `POST /campaigns/{id}/resume` (`{}`). | **1 room-map read + 1 complete quiet-movement settlement** (`1 GET + 2 POST = 3` HTTP requests for `hero-fighter`):<br>1. `GET /campaigns/{id}/quiet-movement?hero=hero-fighter`<br>2. `POST /campaigns/{id}/intent` (`quiet_move_begin` to nearest 1-round ground tile) + `POST /campaigns/{id}/intent` (`quiet_move_continue` `settle_move`) until committed | `location = "loc.bmb.herbarium"`, `room_map_available = True`, `revision = start_rev + 1`, `elapsed_rounds = start_elapsed + 1`, fighter settled at exact nearest 1-round destination `(x, y, absolute_feet)`. |

---

## 3. Instrumentation Points & Non-Interference Guarantee

`scripts/benchmark_campaign.py::CampaignProfiler` wraps four exact runtime symbols with `time.perf_counter()` monotonic timers. Every wrapper **always invokes the original function unmodified**, returns its exact return object, propagates its exact exceptions, and restores every original attribute in `finally:` (both on normal exit and exception). **Zero validation is skipped, cached, or altered.**

| Metric Domain | Module & Symbol | Source Citation | Why Both Bindings / Call Sites Matter |
| --- | --- | --- | --- |
| **Program check** (`program_check_*`) | `game_botanical_scene_elapsed._program_pin(program)` | [game_botanical_scene_elapsed.py](../../engine-backend/game_botanical_scene_elapsed.py#L129-L132) | Called on `NativeElapsedOwner.__init__`, `NativeElapsedOwner._identity`, `_adopt_source_births`, `_freeze_factory_graph`, `_factory_graph_unchanged`, and lazily imported inside `game_botanical_quiet_movement.py` (`lines 1025, 1120, 1170`). Records `program_check_count`, `unique_program_identities` (`id(program)`), `unique_program_digests` (returned SHA-256), `program_check_seconds`, and per-argument-type breakdown. |
| **Recursive graph walk** (`graph_traversal_*`) | `game_c5_revivify_inventory_delta._replay_fingerprint(snapshot)` | [game_c5_revivify_inventory_delta.py](../../engine-backend/game_c5_revivify_inventory_delta.py#L268-L455) | Delegated to by `_program_pin` AND called directly (via lazy import) by `game_botanical_ground_forecast.py`, `game_botanical_support_actions.py`, `game_c5_revivify_quiet_scene.py`, `adventure/district_object_round.py`, `adventure/district_quiet_cast.py`, and revival snapshot hooks. |
| **Campaign projection** (`projection_*`) | `campaign_player.project(session, *, notice=None, presentation=None)` | [campaign_player.py](../../engine-backend/campaign_player.py#L212) *(line `212` at `19d20985`; resolved dynamically via `inspect.getsourcelines` after `P2` edits)* | Called internally inside `PlayerCampaignSession._validate_create` and `PlayerCampaignSession._before_publish` on speculative `probe` copies prior to disk commit. |
| **API projection alias** (synced with `projection_*`) | `campaign_api.project` | [campaign_api.py](../../engine-backend/campaign_api.py#L8) | Module-level `from campaign_player import ..., project` binding used by `GET /campaigns/active`, `POST /campaigns/{id}/intent`, `POST /campaigns/{id}/resume`, and `POST /campaigns/{id}/combat`. Patched in lockstep with `campaign_player.project` so outer endpoint projections are measured accurately. |

### Nesting & Non-Overlapping Attribution

Because `_program_pin` delegates directly to `_replay_fingerprint` and `campaign_player.project` may invoke `_program_pin` / `_replay_fingerprint` (via `quiet_movement_view` and `quiet_cast_reason`), the profiler tracks call depth cleanly:

- **Headline inclusive timers (required top-level metrics):**
  - `program_check_seconds`: inclusive time in `_program_pin(...)`
  - `graph_traversal_seconds`: inclusive time in ALL `_replay_fingerprint(...)` calls (both via `_program_pin` and direct)
  - `projection_seconds`: inclusive time in top-level `campaign_player.project(...)` / `campaign_api.project(...)`
  - `total_seconds`: total wall-clock seconds across the measured action loop
- **Disjoint decomposition (`breakdown.non_overlapping_seconds`):**
  - `program_check_outside_projection`
  - `direct_graph_traversal_outside_projection` (`_replay_fingerprint` calls outside `_program_pin` and outside `project`)
  - `projection_total` (further split into `program_check_inside_projection_seconds`, `direct_graph_traversal_inside_projection_seconds`, and `projection_exclusive_seconds`)
  - `other_request_work` (FastAPI routing, Pydantic validation, SQLite transactions, domain mutations, JSON serialization)

---

## 4. Equal-Final-State Verification Contract

Every trial extracts a canonical post-run state from **both** the final HTTP `CampaignView` response and a fresh durable `CampaignStore(trial_dir).get(campaign_id)` read (`_extract_final_state`), asserting:

1. **Live-vs-durable parity:** `final_view["revision"] == record.revision`, `final_view["view"]["location"] == record.snapshot.state.location`, and `final_view["view"]["elapsed_rounds"] == record.snapshot.state.elapsed_rounds`.
2. **Complete state & resource parity:** Exact equality of `location`, `revision`, `elapsed_rounds`, `currency_gp`, every hero's `record` (`hp`, `hp_max`, `hp_max_reduction`, `xp`, `gold_gp`, `light_state`, `carried`) and `unit` (`hp`, `hp_max`, `hit_dice_spent`, `spell_slots_1..6`, `feature_uses`, `conditions`) plus projected `api_resources`, `regional_arcs` (`active_arc`, `borders.slice`, `borders.location_id`, `borders.quests`, `borders.signals`), `scene_positions`, `native_scene_receipts`, and `room_map_available`.
3. **Exact RNG parity:** Exact Python tuple equality of `record.snapshot.rng.as_tuple()` (plus SHA-256 `rng_state_sha256` recorded in the JSON report).

Comparisons enforced unconditionally (failing the run with `AssertionError` on any divergence):
- In **`harbor-temple`**: `helper_reads` vs. `direct_posts` on the cold pair, every warm repeat, and every uninstrumented repeat.
- In **`regional`** and **`measured`**: cold sample vs. every warm instrumented repeat and every warm uninstrumented repeat.

---

## 5. Measured Results (Serialized HTTP Loopback Baseline)

Executed serially on the idle host with loopback access after Wave 3 (`T5`, `P2`, `H1`) completed, using:

```powershell
uv run --project engine-backend --locked python scripts/benchmark_campaign.py --mode all --repeats 3 --seed 20261214 --json-out tmp/h1-benchmark.json
```

### Serialized HTTP Benchmark Table (`--seed 20261214`, `1` Cold + `3` Warm Repeats)

| Workload / Mode | HTTP (`GET`/`POST`) | Cold (s) | Warm Median (s) | Uninst Warm (s) | Inst Overhead (s / %) | `program_check_count` | `unique_id / digest` | `program_check_seconds` | `graph_traversal_seconds` | `projection_seconds` | Equal Final State |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | --- |
| `harbor-temple` · `helper_reads` | `16 / 8` (`24`) | `22.719` | `22.015` | `20.222` | `+1.793` (`+8.87%`) | `80` | `1 / 1` | `16.207` | `16.206` | `4.518` (`32` calls) | `True` (`0eb44f392e078c6f`) |
| `harbor-temple` · `direct_posts` | `0 / 8` (`8`) | `21.003` | `18.728` | `17.874` | `+0.854` (`+4.78%`) | `80` | `1 / 1` | `15.580` | `15.578` | `2.149` (`16` calls) | `True` (`0eb44f392e078c6f`) |
| `regional` · `borders_slice1` | `0 / 6` (`6`) | `10.250` | `10.589` | `10.349` | `+0.240` (`+2.31%`) | `40` | `1 / 1` | `7.796` | `7.796` | `4.100` (`12` calls) | `True` (`744ca2ce0f8c6172`) |
| `measured` · `herbarium_quiet` | `1 / 2` (`3`) | `47.358` | `46.442` | `46.569` | `-0.127` (`-0.27%`) | `90` | `3 / 2` | `15.773` | `18.314` (`194` direct = `2.537s`) | `0.743` (`3` calls) | `True` (`bc1fdf5cec97d829`) |

**Key findings from serialized baseline:**
- Eliminating helper `GET /campaigns/active` reads (`helper_reads` → `direct_posts`) saves **`3.287s` (`1.176×` faster, `-16` HTTP GETs and `-16` `project()` calls)** while producing bit-for-bit identical final state and durable RNG (`rng_state_sha256 = 6b538bbe...`).
- Inside `harbor-temple:direct_posts`, **`15.580s` of `18.728s` (`83.2%`)** is spent inside `80` identical `_program_pin` calls (`1` object identity, `1` digest).
- Inside `regional:borders_slice1`, **`7.796s` of `10.589s` (`73.6%`)** is spent inside `40` identical `_program_pin` calls (`1` identity, `1` digest).
- Inside `measured:herbarium_quiet`, `90` `_program_pin` calls (`15.773s`, `86` on 1 `Program` + `4` on mutable `dict` factory inputs) and `194` direct `_replay_fingerprint` calls (`2.537s`) combine for `18.314s` of graph traversal out of `46.442s` warm median.

### Environment Metadata (Recorded in `tmp/h1-benchmark.json`)

- **Integrated base revision:** `19d20985bc20fab1172a63313df64621e35ce6df` (post-Wave-3 dirty checkout including accepted `T1`–`T5`, `S1`, `P1`–`P2`)
- **Engine fingerprint:** `ba0602c48ce250416e2991b5f416aef1f9db6e1e169927f2b4cf23236681149d`
- **Platform / Python / CPUs:** `Windows-11-10.0.26300-SP0`, Python `3.12.12`, `32` logical CPUs
- **Seed / Repeats:** `seed = 20261214`, `repeats = 3` (`1` cold + `3` warm instrumented + `1` warm uninstrumented; total run wall `9m 03s`)

### Pre-Run Verification Evidence (Non-HTTP Sandbox Checks — NOT a Benchmark Baseline)

- **`--self-check`:** `PASS` — verified all 4 instrumentation targets (`game_botanical_scene_elapsed.py:129`, `game_c5_revivify_inventory_delta.py:268`, `campaign_player.py::project` dynamically resolved, and `campaign_api.py:8` synced alias), pass-through digest exactness, nested call accounting (`program_check_count=1`, `graph_traversal_count=2` split `1` via `_program_pin` + `1` direct), restoration on normal exit and exception, `_seeded_campaign_creation` clean descriptor restoration, `SessionMiddleware` importability, and disposable `JsonStore` isolation away from `engine-backend/data/`.
- **`--non-http-smoke` (functional verification under concurrent Wave 3 CPU load — NOT a wall-clock baseline):**
  - `harbor-temple` (2 in-process moves): `PASS` — `program_check_count = 20` (exact `10` checks per travel matching `learnings/2026-12-14-restructuring-review.md`), `unique_program_identities = 1`, `unique_program_digests = 1`, `digest = 1faa39162522`.
  - `regional` (`borders_slice1`, 6 in-process actions): `PASS` — `program_check_count = 40`, `unique_program_identities = 1`, `unique_program_digests = 1`, `digest = 744ca2ce0f8c`.
  - `measured` (`loc.bmb.herbarium`, 1 room-map read + 1 quiet movement step): `PASS` — `program_check_count = 90`, `unique_program_identities = 3`, `unique_program_digests = 2` (`Program-only = 86` calls with `1` identity / `1` digest; remaining `4` calls are mutable `dict` `inputs` from `_freeze_factory_graph` / `_factory_graph_unchanged` at `game_botanical_scene_elapsed.py:176, 180, 1020, 1031`), plus `194` direct `_replay_fingerprint` calls outside `_program_pin`, `digest = bc1fdf5cec97`.
- **`scripts/check_invariants.py`:** `PASS: project, legal, and repo-hygiene invariants`.

---

## 6. JSON Output Schema (`schema_version: 1`)

`--json-out PATH` writes a versioned atomic JSON document (`format: "tactical-engine.campaign-benchmark"`, `schema_version: 1`) containing:

- `environment`: `git_revision`, `git_dirty`, `engine_fingerprint`, `platform`, `python_version`, `cpu_count`, `seed`, `repeats`, `uninstrumented_repeats`, `mode`.
- `instrumentation_targets`: resolved file, line, module, symbol, signature, and `campaign_api.project is campaign_player.project` parity check.
- `workloads`:
  - `harbor-temple`: `modes.helper_reads`, `modes.direct_posts`, `comparison` (`warm_median_saved_seconds`, `direct_posts_speedup_x`, `extra_http_gets_eliminated`, `extra_projections_eliminated`), `equal_final_state`, `final_state_digest`, `final_state_summary`.
  - `regional`: `cold_sample`, `warm_median`, `warm_samples`, `uninstrumented_warm_median_seconds`, `instrumentation_overhead_seconds`, `instrumentation_overhead_pct`, `uninstrumented_samples`, `equal_final_state`, `final_state_digest`, `final_state_summary`.
  - `measured`: same structure as `regional`.
- Each individual sample includes headline metrics (`total_seconds`, `program_check_count`, `unique_program_identities`, `unique_program_digests`, `program_check_seconds`, `graph_traversal_seconds`, `projection_seconds`, `http_request_count`, `http_get_count`, `http_post_count`), `breakdown` (including `program_check_digests`, `graph_traversal_via_program_check_*`, `graph_traversal_direct_*`, `program_check_inside_projection_*`, `projection_exclusive_seconds`, and `non_overlapping_seconds`), and `per_action` per-step timings.

---

## 7. Handoff Instructions for `H2` (Runtime Performance)

1. **Re-profile after `campaign_safety` cutover (`P3`–`P5`, `T5`):** Before editing any runtime code in `H2`, run the exact command from Section 1 on the post-cutover revision into `tmp/h2-before.json` so `H2` compares against the exact post-`P2`/`P3`/`P4`/`P5` baseline on the same idle machine.
2. **Post-optimization comparison:** After `H2` changes land, re-run the exact same command with `--seed 20261214` into `tmp/h2-after.json` and append the before/after comparison table to this document (`docs/restructuring/benchmark.md` is in `H2`'s write set):
   - Compare `program_check_count`, `unique_program_identities`, `unique_program_digests`, `program_check_seconds`, `graph_traversal_seconds`, `breakdown.graph_traversal_direct_seconds`, `projection_seconds`, `total_seconds`, and `instrumentation_overhead_pct`.
   - Verify **identical** `final_state_digest` and `final_state_summary.rng_state_sha256` across `tmp/h2-before.json` and `tmp/h2-after.json` for all three workloads (and verify `helper_reads` == `direct_posts` final states remain equal).
3. **Diagnostic focus for `H2`:**
   - **Critical correctness finding from `H1`:** `_program_pin(value)` (`game_botanical_scene_elapsed.py:129`) is **not** called exclusively on immutable `Program` objects! In measured scenes (`loc.bmb.herbarium`), `_freeze_factory_graph(inputs)` (`line 176`, called at `line 1020`) and `_factory_graph_unchanged(original, inputs)` (`line 180`, called at `line 1031`) also invoke `_program_pin` on mutable `dict` `inputs` containing live `Unit` objects (4 of 90 calls in the `measured` smoke run; the other 86 calls were on the single `Program` instance). `H2` MUST separate immutable `Program` checks from mutable factory-graph/work checks and NEVER assume every `_program_pin` argument is an immutable `Program`.
   - Check `breakdown.program_check_by_arg_type` and `breakdown.program_only_*` vs. `breakdown.graph_traversal_direct_count`: in `harbor-temple` and `regional`, repeated `_program_pin(self.program)` calls on an unchanged `Program` dominate (`unique_program_identities == 1`, `unique_program_digests == 1`); in `measured`, also inspect `graph_traversal_direct_count` / `graph_traversal_direct_seconds` (`194` direct `_replay_fingerprint` calls outside `_program_pin` in the smoke run).
   - Check `breakdown.program_check_inside_projection_count` vs. `projection_exclusive_seconds`: separates `project()`'s own projection overhead from program checks triggered inside `project()`.
4. **Safety boundaries (`docs/restructuring/PLAN.md` & `tasks.yaml`):**
   - Separate immutable `Program` definition checks from mutable `Work`/`State` checks.
   - Prove nested immutability or reliable invalidation before reusing any digest — **never** cache solely by `id(program)` or `revision`.
   - Retain callback, alias, in-place nested mutation, replaced-child, stale-receipt, and invalid-replay-owner rejection tests in `engine-backend/tests/test_campaign_program_identity.py`.
   - Note that `engine-backend/campaign_manual_saves.py::engine_fingerprint()` is the save-replay compatibility hash and is completely distinct from per-action `_program_pin` / `_replay_fingerprint` runtime checks; do not relax replay compatibility refusal.

---

## 8. H2b Post-Cutover Runtime Results & Comparison vs. `H1` (`ticket/TKT-3`)

Executed serially on the idle host (`0` competing `pytest`/`verify.py` processes) after wiring `adventure/program_identity.py` into `game_botanical_scene_elapsed.py::_program_pin` (`program_or_work_pin`), `adventure/district_quiet_cast.py::QuietCastRound._pin` (`mutable_graph_digest`), and `game_c5_revivify_inventory_delta.py::_mutable_replay_pin` (`mutable_graph_digest`), using:

```powershell
uv run --project engine-backend --locked python scripts/benchmark_campaign.py --mode all --repeats 3 --seed 20261214 --json-out tmp/h2-after.json
```

### H2b vs. H1 Serialized HTTP Comparison (`--seed 20261214`, `1` Cold + `3` Warm Repeats)

| Workload / Mode | Run | Cold (s) | Warm Median (s) | Uninst Warm (s) | Inst Overhead (s / %) | `program_check_count` | `graph_traversal_count` (via pin / direct) | `program_check_seconds` | `graph_traversal_seconds` | `projection_seconds` | Equal Final State |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | --- |
| `harbor-temple` · `helper_reads` (`24` HTTP) | **H1** | `22.719` | `22.015` | `20.222` | `+1.793` (`+8.87%`) | `80` (`1/1`) | `80` (`80 / 0`) | `16.207` | `16.206` | `4.518` (`32` calls) | `True` (`0eb44f392e078c6f`) |
| `harbor-temple` · `helper_reads` (`24` HTTP) | **H2b** | `9.403` | `7.570` | `7.131` | `+0.439` (`+6.16%`) | `80` (`1/1`) | `1` (`1 / 0`) | `1.962` | `0.154` | `4.039` (`32` calls) | `True` (`b6fa61d98ad0614c`) |
| `harbor-temple` · `direct_posts` (`8` HTTP) | **H1** | `21.003` | `18.728` | `17.874` | `+0.854` (`+4.78%`) | `80` (`1/1`) | `80` (`80 / 0`) | `15.580` | `15.578` | `2.149` (`16` calls) | `True` (`0eb44f392e078c6f`) |
| `harbor-temple` · `direct_posts` (`8` HTTP) | **H2b** | `5.232` | `5.317` | `5.879` | `-0.562` (`-9.55%`) | `80` (`1/1`) | `1` (`1 / 0`) | `2.088` | `0.304` | `1.839` (`16` calls) | `True` (`b6fa61d98ad0614c`) |
| `regional` · `borders_slice1` (`6` HTTP) | **H1** | `10.250` | `10.589` | `10.349` | `+0.240` (`+2.31%`) | `40` (`1/1`) | `40` (`40 / 0`) | `7.796` | `7.796` | `4.100` (`12` calls) | `True` (`744ca2ce0f8c6172`) |
| `regional` · `borders_slice1` (`6` HTTP) | **H2b** | `3.225` | `3.342` | `3.350` | `-0.009` (`-0.26%`) | `40` (`1/1`) | `0` (`0 / 0`) | `0.763` | `0.000` | `1.820` (`12` calls) | `True` (`744ca2ce0f8c6172`) |
| `measured` · `herbarium_quiet` (`3` HTTP) | **H1** | `47.358` | `46.442` | `46.569` | `-0.127` (`-0.27%`) | `90` (`3/2`) | `284` (`90 / 194`) | `15.773` | `18.314` (`2.537` direct) | `0.743` (`3` calls) | `True` (`bc1fdf5cec97d829`) |
| `measured` · `herbarium_quiet` (`3` HTTP) | **H2b** | `31.059` | `31.238` | `31.524` | `-0.286` (`-0.91%`) | `90` (`3/2`) | `199` (`5 / 194`) | `2.253` | `2.773` (`2.545` direct) | `0.595` (`3` calls) | `True` (`bc1fdf5cec97d829`) |

**Key findings from H2b vs. H1:**
- **Digest & traversal reduction:** In `harbor-temple`, full `_replay_fingerprint` graph walks drop from `80` per trial to **`1`** (`-98.75%`), cutting `graph_traversal_seconds` from `16.206s` -> `0.154s` (`helper_reads`) and `15.578s` -> `0.304s` (`direct_posts`), and cutting `program_check_seconds` by **`8.26x`** / **`7.46x`**. Total warm median improves **`2.91x`** (`22.015s` -> `7.570s`) on `helper_reads` and **`3.52x`** (`18.728s` -> `5.317s`) on `direct_posts`.
- **Regional speedup:** `regional:borders_slice1` warm median improves **`3.17x`** (`10.589s` -> `3.342s`), with `program_check_seconds` dropping **`10.22x`** (`7.796s` -> `0.763s`) and `projection_seconds` dropping from `4.100s` -> `1.820s` (`projection_exclusive_seconds = 1.578s`) because the `12` `_program_pin` calls inside `project()` hit the verified `ProgramStorageGuard` instead of re-walking the `Program` graph.
- **Measured-scene safety & speedup:** `measured:herbarium_quiet` warm median drops by **`15.204s`** (`46.442s` -> `31.238s`, `1.49x` faster). Crucially, all mutable inputs stay uncached: the `86` immutable `Program` checks drop to **`1`** full graph walk + `85` guard checks, while the `4` mutable `dict` factory inputs (`_freeze_factory_graph` / `_factory_graph_unchanged`) and all **`194`** direct mutable `tuple` `_replay_fingerprint` calls execute fresh every time (`graph_traversal_direct_count = 194`, `2.545s`).
- **State & RNG parity:** `regional` (`744ca2ce0f8c6172`) and `measured` (`bc1fdf5cec97d829`) match H1's `final_state_digest` bit-for-bit, and `rng_state_sha256` (`6b538bbe030d94811910e37a52e9292bf55c2ceb64d358c9be366d054afe0d6f`) matches H1 across all three workloads. In `harbor-temple`, `helper_reads` and `direct_posts` remain bit-for-bit identical (`b6fa61d98ad0614c`, `direct_posts` saves `2.252s` / `1.424x` faster; the `0eb44f392e078c6f` -> `b6fa61d98ad0614c` digest shift reflects intervening Wave 4 / M1-M6 commits between `19d20985` and `df274b87`). Post-cutover `--non-http-smoke` before vs. after H2b on `df274b87` confirmed bit-for-bit identical `final_state_digest` across all three workloads (`harbor-temple`: `1faa39162522a08e`, `regional`: `744ca2ce0f8c6172`, `measured`: `bc1fdf5cec97d829`).

### Remaining Bottlenecks Documented Honestly

1. **Full-graph `ProgramStorageGuard.unchanged()` verification (`~27ms/call` on Blackmarsh `Program`):** Because H2 forbids caching solely by `id(program)` or `revision`, each cached hit verifies all `23,509` reachable nodes (`7,063` Pydantic models, `7,125` dicts, `2,253` lists, `7,063` sets, `188` classes) via object-identity and storage checks. This accounts for the remaining `0.763s–2.253s` across `40–90` `_program_pin` calls per workload (`~8x` faster than the `~221ms` full SHA-256 graph walk, with zero relaxation of nested mutation, alias, or callback detection).
2. **Direct mutable `_replay_fingerprint` calls in `measured` (`194` calls, `2.545s`):** `game_botanical_ground_forecast.py` and `game_botanical_support_actions.py` pass mutable `(state, tuple(units.values()), ...)` tuples directly to `_replay_fingerprint`; these represent live mutable state and remain uncached.
3. **Domain simulation and view projection (`other_request_work` & `projection_exclusive_seconds`):** In `measured:herbarium_quiet`, `other_request_work` (`25.780s` of `31.238s`, `82.5%`) — quiet room-map construction, pathfinding, sight/fog raycasting, and `GameSession` setup — is now the dominant cost. In `harbor-temple:helper_reads` (`4.039s`) and `regional` (`1.578s`), `project()` view serialization/building dominates remaining request latency.

### H2b Environment Metadata (Recorded in `tmp/h2-after.json`)

- **Base revision:** `df274b8739ef1a23f76629e68534f106b20bd0c2` (`ticket/TKT-3` pre-commit workspace; post-cutover `TKT-1`/`TKT-2`/`TKT-4` on top of Waves 0–4 + M1–M6)
- **Engine fingerprint (benchmarked working tree):** `08555e84393544c845938a0afeee913e3c715214d5f0e30e31853bdea75ff511`
- **Platform / Python / CPUs:** `Windows-11-10.0.26300-SP0`, Python `3.12.12`, `32` logical CPUs
- **Seed / Repeats:** `seed = 20261214`, `repeats = 3` (`1` cold + `3` warm instrumented + `1` warm uninstrumented; total run wall `4m 51s`, `0` competing heavy processes)

---

## 9. Post-R6 Follow-Up: Vectorized Guards & Measured-Scene Hotspots

After R6 closeout, the remaining measured-scene bottlenecks documented in §8 (`ProgramStorageGuard.unchanged()` ~`27 ms/call`, repeated `ArenaGeometry.model_validate` / `pydantic.__eq__` on copied geometry, per-node `_StorageGuard` compilation in `_actual_frame_observation`, repeated `_source()` / `_facts()` / `placement_fingerprint()` walks, and per-tile observation re-entry in `plan_quiet_destinations`) were optimized with fail-closed storage guards (`adventure/program_identity.py`, `adventure/botanical_scene_positions.py`, `adventure/botanical_navigation.py`, `game_botanical_support_actions.py`, `game_botanical_object_support.py`, `game_authored_object_measured.py`, `game_movement.py`).

### Idle `--non-http-smoke` Verification (`--mode all --seed 20261214`, non-HTTP in-process functional check)

```powershell
uv run --project engine-backend --locked python scripts/benchmark_campaign.py --non-http-smoke --mode all --seed 20261214
```

| Workload (`--non-http-smoke`) | Actions | Total (s) | `program_check_count` | `program_check_seconds` | `graph_traversal_seconds` (`direct`) | `projection_seconds` | Final State Digest |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | --- |
| `harbor-temple` | `2` | `1.341` | `20` (`1/1`) | `0.456` | `0.131` (`0 / 0.000s`) | `0.584` (`4` calls) | `1faa39162522` (exact match) |
| `regional` (`borders_slice1`) | `6` | `2.902` | `40` (`1/1`) | `0.463` (`~11.6 ms/call`) | `0.000` (`0 / 0.000s`) | `1.547` (`12` calls) | `744ca2ce0f8c` (exact match) |
| `measured` (`herbarium_quiet`) | `2` | **`10.929`** | `90` (`3/2`, `86` Program) | **`1.116`** | `2.120` (`164 / 1.980s`) | `0.550` (`3` calls) | `bc1fdf5cec97` (exact match) |

- Compared against H2b (`31.238s` warm HTTP) and H1 (`46.442s` warm HTTP), `measured:herbarium_quiet` drops to **`10.929s`** in-process with identical `final_state_digest = bc1fdf5cec97`; `ProgramStorageGuard.unchanged()` drops from `~27 ms/call` to **`~11.6 ms/call`** (`2.3×` faster) while retaining full nested-mutation, alias, signed-zero, extra-storage, and callback rejection (`tests/test_campaign_program_identity.py`).
- Full non-browser `scripts/verify.py` (`348` backend files, `16` auto workers, run `20261219T070544Z-p47648-2ae5bb44`) drops from **`23m 59s`** (`1,439.0s`) to **`10m 47s`** (`647s`, `2.22×` faster), meeting the `10–15 min` full-tier budget ([results.md](results.md) §6). Note: `--non-http-smoke` is an in-process functional check rather than a 3-repeat serialized HTTP loopback table.

---

## 10. Campaign Fights and the Room Map (30 December 2026)

Four new modes play a real fight over HTTP: `combat-regional`, `combat-regional-autosave`, `combat-district` and `combat-district-autosave`. They print the time of a single request and a digest over every reply. Generated UUIDs are numbered by first appearance, and the heroes have fixed ids, so equal games give equal digests in any process.

Old (`08cd200`) and new code ran alternately, one process at a time, on a machine that was in use. Each figure is the warm time of the better of two runs.

| Workload | Old warm (s) | New warm (s) | Old median / p90 per request | New median / p90 per request | Reply digest, old and new |
| --- | ---: | ---: | ---: | ---: | --- |
| `measured` (3 requests) | 5.013 | 2.904 | | | same final state |
| `combat-regional` (40) | 4.033 | 2.519 | 91 / 131 ms | 52 / 73 ms | `c343442b31ab20d6` |
| `combat-district` (40) | 7.091 | 4.984 | 140 / 270 ms | 103 / 173 ms | `144d794cb1fd7d5f` |

The replies are also the same with autosave on, and `regional` and `measured` reach the same final states.

What changed:

- **Room map:** the storage guard for a frame allowed 20,000 nodes, but the composed Program has 23,509. Every observation fell back to full fingerprints and threw away the valid cached guard. Frames now get 100,000, and a caller with a smaller allowance no longer evicts the guard.
- **Copies:** `engine-backend/fast_copy.py` copies plain containers, ordinary models and plain objects itself and leaves the rest to `copy.deepcopy`.
- **Regional fights:** the live checkpoint is only built when autosave is on. It used to be built and then refused.
- **District fights:** the reply is the view that was validated before the commit, as long as the fight goes on and nothing is pending.
- **Routes:** the previews of one search share their steps, and copies of a fight share the finished previews.

The largest cost left is `ProgramStorageGuard.unchanged()`, about a third of a district request. It compares identities, not values. A plain list comparison would be faster but would accept an equal replacement, so it stays as it is.

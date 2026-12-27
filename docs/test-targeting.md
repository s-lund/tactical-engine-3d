# Targeted Verification & Test Suites

The backend test suite (`engine-backend/tests/`) contains 348+ files and 6,280+ tests (up from 327 files / 5,807 tests at R6 `BASE`, with 18 frontend assertion suites in `map-visualizer/lib/*.test.ts`). Rather than moving files (which would break flat cross-imports and hash-frozen Blackmarsh procedure tests) or editing frozen `pyproject.toml`/`uv.lock`, `engine-backend/tests/conftest.py` and `engine-backend/tests/suite_registry.py` dynamically register and apply a **domain suite** marker, **execution-layer** marker(s), and additive **verification-tier** marker(s) to every collected test.

## Verification Tiers (`scripts/verify.py --tier`)

Use `--tier` for time-based local iteration and milestone checks. All tiers preselect matching backend files **before** `pytest` collection (avoiding the ~14–17s full-suite collection overhead on focused runs), keep all existing domain/layer/scope CLI flags compatible, and report browser QA separately rather than silently omitting it.

| Tier | Selection policy | Target local budget | Browser QA |
|---|---|---|---|
| `quick` | Preselects the curated, deterministic 12-file pure-unit manifest (`QUICK_TIER_FILES`) before pytest collection. Covers all 7 domain suites (`combat`, `rules`, `adventures`, `contracts`, `blackmarsh_campaign`, `blackmarsh_measured`, `infra`) with focused routing and state-invariant checks; excludes HTTP `TestClient` suites, subprocess suites, long journeys, and Monte Carlo balance simulations. | 5–15 s | Separate release check |
| `affected` | Runs the git changed-file planner (`plan_changed_targets`, same detection as `--changed`, optionally accepting `--changed [BASE_REF]`). Always includes changed tests and helper/fixture consumers plus runtime-affected domains and static/frontend scopes; unions cross-domain explicit tests without deselecting them via `-m`; prints per-file reasons and unknown-path full fallback. | 30–90 s (typical scoped edit) | Separate release check |
| `integration` | Preselects all `api` and `subprocess` test files plus curated SQLite/JSON storage, failure-preservation, and multi-step regional journey suites (`INTEGRATION_CURATED_FILES`) and runs `-m integration`. On Windows, HTTP `TestClient` tests require loopback access. | 2–5 min | Separate release check |
| `full` | All backend tests across all 348+ files and all current non-browser verification scopes (`ALL_SCOPES`: `backend`, `text`, `contracts`, `freezes`, `assets`, `catalogs`, `frontend`, including `scripts/export_api_types.py --check` wire-schema drift enforcement). Identical backend collection to default `scripts/verify.py`. | 10–15 min target (measured `10m 47s` on `16` auto workers; see [docs/restructuring/results.md](restructuring/results.md) §6) | Separate release check |

> **Legacy `fast` alias note:** `--backend-suite fast` retains its legacy meaning as an alias for the `unit` execution-layer marker (`SUITE_ALIASES["fast"] == "unit"`). Because ~96% of backend tests are in-memory `unit` tests (including long multi-step journeys and Monte Carlo balance checks), `--backend-suite fast` is an execution-layer filter rather than a short runtime guarantee. Use `--tier quick` for fast 5–15 s local iteration.

> **Budget discipline:** Budgets are operational targets. When a tier exceeds its local target budget, `scripts/verify.py` prints a budget-miss notice directing you to investigate with `--timings`; a missed budget never suppresses or skips tests.

> **Browser QA is separate:** None of the four tiers include isolated browser journeys by default. Pass `--browser` or run the dedicated browser release check explicitly:
> ```bash
> uv run --project engine-backend --locked --group qa python scripts/verify.py --scope browser
> ```

### Quick Manifest Coverage (`QUICK_TIER_FILES`)

| Domain suite | Curated quick files |
|---|---|
| `combat` | `tests/test_cover.py`, `tests/test_terrain_routing.py` |
| `rules` | `tests/test_c1_alert.py`, `tests/test_guidance.py` |
| `adventures` | `tests/test_party_roster.py`, `tests/test_site_map_travel.py` |
| `contracts` | `tests/test_bm26a_types.py`, `tests/test_source_review.py` |
| `blackmarsh_campaign` | `tests/test_district_checks.py` |
| `blackmarsh_measured` | `tests/test_bm29a_geometry.py` |
| `infra` | `tests/test_storage_resilience.py`, `tests/test_suite_targeting.py` |

## Pytest Markers

### Domain Suites (1 per test file)
| Marker | Scope |
|---|---|
| `combat` | Core tactical grid, pathfinding, cover, visibility, initiative, dying, grapple, mastery, deployment |
| `rules` | SRD 5.2 classes, spells, cantrips, feats, progression (`c1`–`c5`, `w4`, `bm27`–`bm28`, status spells) |
| `adventures` | Standalone adventures (Drowned Mill, Hollowbeck), exploration, equipment, rest, world runtime |
| `contracts` | AdventureIR & candidate v1–v8 schemas, text assets, source intake/review |
| `blackmarsh_campaign` | Blackmarsh campaign saves, upgrades, districts, undercastle routes & devices |
| `blackmarsh_measured` | BM29/BM31–BM33 measured 3D geometry, flight, authored objects, elapsed scenes |
| `infra` | QA isolation/reporting, asset validation, session runtime, reliability catalog |

### Execution Layers (per test item)
- `unit` — Pure in-memory tests (no FastAPI `TestClient` or external subprocess). Legacy alias in `verify.py`: `fast`.
- `api` — FastAPI HTTP endpoint tests using `TestClient` / `client` / `api` fixtures.
- `subprocess` — Tests spawning external Python or Node subprocesses.

### Additive Tier Markers (per test item)
- `quick` — Applied to pure-unit items in `QUICK_TIER_FILES`. Prefer `scripts/verify.py --tier quick` over `pytest -m quick` so only the 12 manifest files are collected.
- `integration` — Applied to all `api` and `subprocess` items plus all items in `INTEGRATION_CURATED_FILES`. Prefer `scripts/verify.py --tier integration` over `pytest -m integration` to preselect matching files before collection.

## Common Commands

### Verification Tiers (recommended — pre-filters files & runs parallel workers)
```bash
# Fast curated smoke across all 7 domains (5-15s local target)
uv run --project engine-backend --locked python scripts/verify.py --tier quick

# Preview any tier without running checks
uv run --project engine-backend --locked python scripts/verify.py --tier quick --dry-run
uv run --project engine-backend --locked python scripts/verify.py --tier affected --dry-run
uv run --project engine-backend --locked python scripts/verify.py --tier integration --dry-run
uv run --project engine-backend --locked python scripts/verify.py --tier full --dry-run

# Affected checks for uncommitted git changes (or against a base ref + uncommitted edits)
uv run --project engine-backend --locked python scripts/verify.py --tier affected
uv run --project engine-backend --locked python scripts/verify.py --tier affected --changed origin/master

# Integration tier (real storage, HTTP sessions, replay, subprocess restarts & regional journeys)
uv run --project engine-backend --locked python scripts/verify.py --tier integration

# Narrow a tier to one domain suite (e.g. Blackmarsh campaign integration checks)
uv run --project engine-backend --locked python scripts/verify.py --tier integration --backend-suite blackmarsh_campaign

# Full non-browser verification (equivalent to running scripts/verify.py with no flags)
uv run --project engine-backend --locked python scripts/verify.py --tier full

# Separate browser QA release check (requires --group qa; includes qa_blackmarsh_b6_live.py)
uv run --project engine-backend --locked --group qa python scripts/verify.py --scope browser

# Optional Godot 4.7.2 client test suite (headless default; supports --godot-tier parity|core|visual|packed|all and --godot-only)
uv run --project engine-backend --locked python scripts/verify.py --scope godot
uv run --project engine-backend --locked python scripts/verify.py --scope godot --godot-tier core
python game-godot/tests/run_all.py --list
```

### Legacy & Fine-Grained `scripts/verify.py` Filters (all preserved)
```bash
# Auto-detect only the scopes & tests affected by uncommitted git changes
uv run --project engine-backend --locked python scripts/verify.py --changed
uv run --project engine-backend --locked python scripts/verify.py --changed --dry-run
uv run --project engine-backend --locked python scripts/verify.py --changed origin/master

# Run a single backend domain suite (pre-selects matching files, skips frontend/assets/freezes)
uv run --project engine-backend --locked python scripts/verify.py --backend-suite combat

# Combine domain + legacy `fast` (`unit`) layer + custom worker count
uv run --project engine-backend --locked python scripts/verify.py --backend-suite combat,rules,fast -j 6

# Run explicit backend test files directly
uv run --project engine-backend --locked python scripts/verify.py --backend-paths tests/test_suite_targeting.py tests/test_qa_and_verify_harness.py

# Run only frontend checks (typegen, generated-api drift check, tsc, eslint, isolated `next build`, lib/*.test.ts)
uv run --project engine-backend --locked python scripts/verify.py --scope frontend

# Regenerate or verify deterministic FastAPI/Pydantic-to-TypeScript wire types (`map-visualizer/lib/generated-api.ts`)
uv run --project engine-backend --locked python scripts/export_api_types.py --check
uv run --project engine-backend --locked python scripts/export_api_types.py --write

# Run C1 deterministic combat golden-trace comparison (8 recorded scenarios)
uv run --project engine-backend --locked python engine-backend/tests/combat_trace.py --compare

# Run only contracts + freezes + text assets (includes generated-api drift check and 17/17 freezes)
uv run --project engine-backend --locked python scripts/verify.py --scope text,contracts,freezes

# Full non-browser verification (parallel backend pytest by default; pass -j 1 for serial)
uv run --project engine-backend --locked python scripts/verify.py
```

### Opt-In Timing Reports (`--timings` & `scripts/test_timings.py`)
`scripts/verify.py` supports opt-in schema-v1 timing reports (`tactical-engine.test-timings`) recording per-test setup/call/teardown durations, status, worker wall time, idle ratio, and collection overhead into isolated per-run directories under ignored `tmp/timings/<run-id>/`:

```bash
# Record timings for any tier or targeted run (writes tmp/timings/<run-id>/timings.json)
uv run --project engine-backend --locked python scripts/verify.py --tier quick --timings

# Write the merged timing JSON to an explicit path with a custom staging directory / run ID
uv run --project engine-backend --locked python scripts/verify.py --tier quick --timings-out tmp/timings/quick-run.json --timings-dir tmp/timings --timings-run-id quick-check

# Record timings for one CI shard (can be combined later with `scripts/test_timings.py merge`)
uv run --project engine-backend --locked python scripts/verify.py --backend-shard 1 8 --timings-out tmp/timings/shard-01.json

# Print a compact slowest-files / slowest-tests summary from any saved report
uv run --project engine-backend --locked python scripts/test_timings.py summary tmp/timings/quick-run.json

# Merge shard timing JSON files into one report (fails under --strict-complete if any shard is missing/partial)
uv run --project engine-backend --locked python scripts/test_timings.py merge tmp/timings/shard-*.json --output tmp/timings/merged.json --expected-workers 8 --mode shard --strict-complete

# Refresh checked-in versioned scheduling weights from a full timed run or CI shard reports
uv run --project engine-backend --locked python scripts/test_timings.py export-weights tmp/timings/full-run.json --output scripts/backend_test_timings.json --prune-missing
uv run --project engine-backend --locked python scripts/test_timings.py export-weights tmp/timings/shard-*.json --output scripts/backend_test_timings.json --prune-missing

# Incrementally update existing weights with a targeted timing report
uv run --project engine-backend --locked python scripts/test_timings.py export-weights tmp/timings/targeted.json --base scripts/backend_test_timings.json --output scripts/backend_test_timings.json

# Inspect the checked-in weights snapshot
uv run --project engine-backend --locked python scripts/test_timings.py summary scripts/backend_test_timings.json

# Override or disable scheduling weights for local or shard runs
uv run --project engine-backend --locked python scripts/verify.py --tier integration --timings-weights tmp/timings/full-run.json
uv run --project engine-backend --locked python scripts/verify.py --tier quick --timings-weights none
```

### Duration-Based Scheduling (`scripts/backend_test_timings.json`)
Both local parallel workers (`partition_backend_files` in `engine-backend/tests/suite_registry.py`) and CI shards (`BackendFileShard` in `scripts/verify.py`) use observed file durations from the checked-in versioned weights file `scripts/backend_test_timings.json` (`schema_version: 1`, `format: "tactical-engine.test-timings"`, `kind: "weights"`, deterministically sorted keys) via `scripts/test_timings.py`'s `load_timing_report_safe` + `resolve_file_weights`:

- **File atomicity:** All tests (including parametrized cases) sharing a file always remain in the same worker bucket or CI shard.
- **Deterministic fallback hierarchy (independent of worker-local caches, file byte sizes, or collection order):**
  1. Complete observed file duration (`total_seconds`, floored at `10 ms`).
  2. Partial observed file duration floored at the deterministic fallback weight so crashed slow files are never under-weighted.
  3. Unmeasured/new files in CI shard mode (`BackendFileShard`): `item_count * observed_median_item_seconds + subprocess_count * 1.5s` (or `0.25s/item` when no complete timing data exists).
  4. Unmeasured/new files in pre-collection local mode: `observed_median_file_seconds` from the weights file (or `1.0s` when no complete timing data exists).
- **Resilience:** Missing, stale (extra deleted files), or malformed weight files emit a visible warning and degrade cleanly to deterministic fallback weights without dropping or duplicating any test.
- **Worker balance reporting:** Parallel runs always print worker max/min wall time, idle worker-seconds/ratio, and slowest files; pass `--timings` for exact per-test setup/call/teardown durations.

### Direct `pytest` (from `engine-backend/`)
```bash
# Single domain
uv run --locked pytest -m combat

# Fast in-memory rules + combat tests only
uv run --locked pytest -m "(combat or rules) and unit"

# Skip slow subprocess tests inside Blackmarsh campaign suite
uv run --locked pytest -m "blackmarsh_campaign and not subprocess"

# Tier markers work directly too (collects all files before filtering; prefer verify.py --tier for speed)
uv run --locked pytest -m quick
uv run --locked pytest -m integration
```

## Parallel Execution, Static Checks & Batched Browser QA
- **Zero-dependency local parallelism & fast collection:** `scripts/verify.py` pre-selects only the files belonging to the requested tier or domain suite(s) (avoiding importing 280+ irrelevant test modules), bin-packs them in LPT order using observed runtimes from `scripts/backend_test_timings.json`, and runs up to `min(cpu_count, 16)` parallel `pytest` subprocesses — each with its own isolated `ENGINE_DATA_DIR`. To avoid pytest 9.x's per-CLI-argument collection overhead on Windows, single-worker full-suite runs omit explicit file paths (bare `pytest` directory scan), and worker buckets with more than 8 files collect via bare directory scan + `BackendFileFilter` (`pytest_ignore_collect`) so unassigned test modules are never imported or parsed. Pass `-j 1` (or `-j 0`) to run serially.
- **Parallel static & frontend verification:** Independent read-only static scopes (`text`, `contracts`, `assets`, `catalogs`, `freezes`) and frontend lanes (`next typegen` + `tsc`, content-cached ESLint keyed on config + lockfile, isolated production `next build` using disposable `NEXT_DIST_DIR` and `NEXT_TSCONFIG_PATH` cleaned up after each run, and `lib/*.test.ts` assertions) run concurrently in Longest-Processing-Time order. All 17 authoring/procedure freezes run in-process with a memoized `sha256_lf` file-hash cache, and `scripts/decode_assets.cjs` decodes assets concurrently while skipping duplicate libvips decodes when source and public bytes are identical.
- **Unified Godot client test suite (`game-godot/tests/run_all.py` & `--scope godot`):** Runs Godot 4.7.2 client checks across `headless` (7 checks: `connection`, `playback`, `movements`, `demos`, `equipment`, `menus`, `metric`), `parity` (7 browser-parity suites), `core` (`headless` + `parity`), `visual` (Vulkan window renders), `packed` (standalone `pack.py` + `packed.py` outside the repo), and `all` tiers on dedicated non-default ports and disposable data directories. Opt-in via `scripts/verify.py --scope godot` so non-Godot environments stay unaffected.
- **Batched isolated browser QA (`scripts/qa.py --cases`):** Pass `--cases f4-lighting,smoke,move-and-settle,...` to run multiple QA cases against one shared disposable Next.js + uvicorn + Chromium pair. Each case still gets its own fresh `BrowserContext`, cleared tab sessions, fresh `ENGINE_DATA_DIR` subdirectory via `POST /_qa/batch/prepare`, and per-case JSON report + PNG screenshots, while linking `public/assets` read-only instead of copying 350 MB per run.
- **CI sharding & split jobs (`.github/workflows/verify.yml`):** Every `backend` shard job runs against the exact same checked-in `scripts/backend_test_timings.json` (`--timings-weights scripts/backend_test_timings.json`) using deterministic LPT bin-packing in `BackendFileShard` (with item-count + subprocess fallback for unmeasured/new files) and uploads its per-shard `--timings-out` JSON artifact (even on failure) for weight refreshes via `scripts/test_timings.py export-weights`, while `static` (no Chromium install) and `browser` (batched `--cases` journeys) run concurrently and `verify` strictly requires all three to pass.

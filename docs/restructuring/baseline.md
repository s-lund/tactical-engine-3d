# R6 Baseline Record (`BASE`)

Recorded on **14 December 2026** by the integration coordinator before dispatching Wave 1 (`T1`, `T2`, `S1`).

## Revision and Tree State

- **Integrated base revision:** `19d20985bc20fab1172a63313df64621e35ce6df` (`Merge R6 testing and engine restructuring plan`)
- **Smoking Bay merge verified:** `130f809d` (`merge(blackmarsh): integrate Smoking Bay Exploration & Viz (L8-12)...`) is an ancestor of `HEAD` (`git merge-base --is-ancestor 130f809d HEAD` → exit `0`).
- **Initial working tree:** Clean (`git status --short` empty; zero unresolved merge or conflict entries).
- **BASE edit:** Only `docs/qa-fixtures.md` (regenerated via `scripts/qa_fixtures.py --write`), `docs/restructuring/baseline.md`, and `docs/restructuring/tasks.yaml`. No commits, merges, or pushes performed.

## Environment and Hardware

- **OS / Platform:** `Windows-11-10.0.26300-SP0`
- **Logical CPUs:** `32`
- **Python (locked `uv`):** `3.12.12 (main, Oct 28 2025, 14:15:42) [MSC v.1944 64 bit (AMD64)]`
- **Node / npm:** `v24.16.0` / `11.13.0`
- **Windows loopback environment note:** Inside a restricted Windows AppContainer sandbox without loopback access, `socket.socketpair()` and `asyncio.run()` hang, which stalls FastAPI `TestClient` suites (`test_campaign_api.py`, `test_session_runtime.py`, etc.). Pure non-HTTP backend unit suites and `scripts/verify.py --without-backend` pass inside the sandbox; HTTP `TestClient` runs and full `scripts/verify.py` runs require loopback access.

## Active Freezes and Recorded Releases

All **17/17 freeze checks** (`127` unique files hashed in `0.23s`–`0.31s`) passed:

- **Authoring freezes with recorded releases:**
  - `blackmarsh/candidate-contract-freeze.json` — 3 released (`adventure/loader.py`, `gear.py`, `srd/checks.py`)
  - `blackmarsh/candidate-contract-v2-freeze.json` — 4 released (`adventure/loader.py`, `gear.py`, `srd/checks.py`, `srd/prices.py`)
  - `blackmarsh/candidate-contract-v3-freeze.json` — 15 released (`adventure/campaign.py`, `adventure/campaign_state.py`, `adventure/composition_current.py`, `adventure/district.py`, `adventure/district_devices.py`, `adventure/district_services.py`, `adventure/district_state.py`, `adventure/loader.py`, `campaign_api.py`, `campaign_api_models.py`, `campaign_packages.py`, `campaign_player.py`, `gear.py`, `srd/checks.py`, `srd/prices.py`)
- **Procedure freezes with recorded releases:**
  - `docs/adventures/blackmarsh/imports/undercastle-l2/procedure-freeze.json` — 1 released (`tests/test_district_combat_session.py`)
  - `docs/adventures/blackmarsh/imports/undercastle-l2-v2/procedure-freeze.json` — 1 released (`tests/test_district_combat_session.py`)
  - `docs/adventures/blackmarsh/imports/v2/procedure-freeze.json` — 3 released (`adventure/loader.py`, `gear.py`, `srd/checks.py`)
- **Strict unreleased freezes (11 manifests):** `opening-freeze.json`, `undercastle-freeze.json`, `undercastle-v2-freeze.json`, `candidate-contract-v4-freeze.json`, `undercastle-r3-freeze.json`, `undercastle-l2-freeze.json`, `candidate-contract-v5-freeze.json`, and procedure freezes for `undercastle`, `undercastle-l2-v2-erratum`, `undercastle-v2`, `undercastle-v3`.
- **Protected unreleased code/script/test paths (31 files):** `candidate.py`–`candidate_v5.py`, `candidate_validation.py`–`candidate_v5_validation.py`, `composition.py`, `srd_ref.py`, `text_assets.py`, `text_supplements.py`, `deployment.py`, `pyproject.toml`, `uv.lock`, `srd/equipment.py`, `srd/monsters.py`, `srd/monsters_v5.py`, `srd/sheets.py`, `tests/test_undercastle_v3.py`, `tests/undercastle_l2_support.py`, `tests/undercastle_v3_support.py`, `adventure/fixtures/blackmarsh_undercastle.bindings.json`, `scripts/adventure_candidates*.py`, and `scripts/undercastle_extension_surface.py`. None of the Wave 1–4 `campaign_safety` write paths overlap unreleased frozen files.

## Catalog Drift Reproduction and Repair

1. **Before fix:** `uv run --project engine-backend --locked python scripts/verify.py --scope catalogs,contracts,freezes` failed **only** on:
   - `FAIL: Deterministic fixture catalog (1.9s)` — `Stale fixture catalog; run scripts/qa_fixtures.py --write`
2. **Repair:** Ran `uv run --project engine-backend --locked python scripts/qa_fixtures.py --write` (`PASS: 143 demo aliases and 59 named cases`).
3. **Reviewed diff (`docs/qa-fixtures.md`):** Exactly two Smoking Bay demo aliases added:
   - `?check=dragon_turtle` → `place_dragon_turtle_demo`
   - `?check=water_elemental` → `place_water_elemental_demo`
4. **Non-backend verification after fix:** `uv run --project engine-backend --locked python scripts/verify.py --without-backend` → **PASS** in `22s` (`1,648/1,648` image decodes, `25` directional identities, `17/17` freezes / `127` unique files, `143` demo aliases & `59` named cases, `139` C2 spell rows, `386` capability entries, `143` source coverage rows, strict AdventureIR & candidate v1–v8 schemas, Next route typegen, strict `tsc --noEmit`, zero-warning ESLint, and all `15/15` frontend assertion suites).

## Test Collection Inventory

- **Command:** `uv run --project engine-backend --locked python -m pytest --collect-only -q` (cwd `engine-backend`)
- **Result:** **`5,807` test cases across `327` files** collected in **`13.83s`** (`15.61s` process wall time).
- **Pre-existing failures:** None after regenerating `docs/qa-fixtures.md`.
- **Pre-existing skips on Windows:** `3` skipped (historical skips matching `PLAN.md`, including POSIX-only tests in `test_qa_isolation.py` and `test_qa_process_cleanup.py`).

## Timed Benchmarks on Clean Base (`19d20985` + `docs/qa-fixtures.md`)

### 1. Eight-File Four-Worker Benchmark

Command:
```powershell
uv run --project engine-backend --locked python scripts/verify.py --scope backend -j 4 --backend-paths tests/test_campaign_store.py tests/test_campaign_api.py tests/test_campaign_manual_saves.py tests/test_campaign_regional_arcs.py tests/test_session_runtime.py tests/test_vasan_campaign_integration.py tests/test_smoking_bay_campaign_integration.py tests/test_player_deployment.py
```

- **Result:** **PASS** — `105 passed, 0 failed, 0 skipped` in **`211.2s`** backend wall (`3m 32s` total process).
- **Per-worker breakdown (current byte-size partitioning):**

| Worker | Files | Cases | Pytest time | Worker wall |
| --- | --- | --- | --- | --- |
| 1/4 | `tests/test_campaign_api.py` | 22 passed | 193.25s | 195.4s |
| 2/4 | `tests/test_campaign_regional_arcs.py` | 6 passed | 131.04s | 132.3s |
| 3/4 | `tests/test_campaign_manual_saves.py`, `tests/test_session_runtime.py`, `tests/test_vasan_campaign_integration.py` | 19 passed | 209.51s | 211.2s |
| 4/4 | `tests/test_campaign_store.py`, `tests/test_player_deployment.py`, `tests/test_smoking_bay_campaign_integration.py` | 58 passed | 37.47s | 38.7s |

- **Sum of worker walls:** `577.6s` (ideal 4-worker makespan `144.4s`; idle waste `267.2` worker-seconds / `31.6%`).

### 2. Full Non-Browser Verification Baseline

Command:
```powershell
uv run --project engine-backend --locked python scripts/verify.py
```

- **Result:** **Verification PASSED** in **`36m 59s`** (`2,219s` total wall; `2,200.4s` backend pytest across 8 workers + `~18.6s` parallel non-backend static/frontend checks).
- **Backend totals:** **`5,804 passed, 3 skipped, 0 failed`** (`5,807` total, exact 1:1 match with `--collect-only` inventory).
- **Per-worker breakdown (8 workers, current byte-size partitioning):**

| Worker | Files | Result | Pytest time | Worker wall |
| --- | --- | --- | --- | --- |
| 2/8 | 40 | 878 passed, 3 skipped | 706.56s | 708.8s |
| 6/8 | 41 | 1,115 passed | 826.47s | 828.3s |
| 7/8 | 41 | 807 passed, 1 warning | 844.64s | 848.0s |
| 3/8 | 41 | 634 passed | 898.33s | 902.2s |
| 5/8 | 41 | 593 passed | 1,053.99s | 1,057.2s |
| 1/8 | 40 | 709 passed | 1,459.85s | 1,461.8s |
| 8/8 | 41 | 550 passed | 1,560.01s | 1,563.5s |
| 4/8 | 42 | 518 passed, 1 warning | 2,198.62s | 2,200.4s |

- **Worker skew analysis:** Sum of worker walls = `9,570.2s` (ideal 8-worker makespan `1,196.3s` ≈ `19.9 min`). Actual makespan `2,200.4s` (`36.7 min`) represents `8,033.0` worker-seconds of idle waste (`45.6%`) driven by byte-size partitioning placing slow integration files onto worker 4.
- **Browser QA:** Not part of default non-browser `scripts/verify.py`; will be run at the `campaign_safety` release checkpoint per `docs/restructuring/PLAN.md`.

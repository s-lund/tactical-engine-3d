# R6 First Release Checkpoint (`campaign_safety`)

## Independent Gate Sign-off (`GO`) · 18 December 2026

**Gate cleared (`gates.campaign_safety.passed: true`). Independent verdict: GO.** Wave 5 (`H2`, `A1`, `C1`) is authorized to branch from the verified `master` commit below.

### Provenance

| Item | Verified value |
| --- | --- |
| Verified `master` commit SHA | `a56d53ea8c052617450fa1b7baaf30f89890b7ff` (`2d14f64c` Waves 0–4 + Recheck-4 fixes, plus M1–M6 art commits up to `a56d53ea`; `19d20985` and `130f809d` ancestors) |
| Active `engine_fingerprint()` | `f80176b09c170ba16856d4c210c6796301678ef6b61b5524a07177922a4e4f89` |
| Baseline comparison commit (`BASE`) | `19d20985bc20fab1172a63313df64621e35ce6df` |
| Authoring & procedure freezes | **17/17 PASS** (`127` unique files hashed, `0.42s`) |
| Immutable baseline SQLite fixtures | **22/22 PASS** (exact manifest file set, byte sizes, and SHA-256 hashes verified before and after all runs) |
| Browser QA provenance (`scripts/verify.py --scope browser`) | `revision = a56d53ea8c052617450fa1b7baaf30f89890b7ff`, clean working tree (`diff_sha256 = e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855`, `0` untracked files) |
| Hosted CI / Git push | None performed (local verification only per no-push / no-Actions guardrail through 2026-12-31) |

### Independent Recheck-4 Invariant Verification (Isolated Disposable Roots)

All four Recheck-3/4 defect classes were independently reproduced and verified on `a56d53ea8c052617450fa1b7baaf30f89890b7ff` using isolated `ENGINE_DATA_DIR`, `TEMP`, `TMP`, and `TMPDIR` roots (`197/197` independent probe assertions passed with `0` silent resets and `0` source-file mutations; original Review-4 reproducer `tmp/q4/minimal.py` also reported **`0 breaches []`** on `f80176b09c17...`):

1. **Witnessed Borders fact preservation (`46/46` checks PASS):** Disk deletion, null/empty `evidence_note`, `unheard`/`rumored` status drift, `0`/`1239` round downgrade, and whole-entry reset on v1 and v2; in-memory live-session corruption across `enter_borders(slice="slice1")`, `return_to_castle`, and quiet manual save; plus parked Borders positive control (`1,250` hub rounds vs parked `1,240`) and parked witness corruption refusal. Every damaged path returned unavailable listings, HTTP `409`, and pre-staging refusal from both exporters with byte-identical sources and the surviving regional witness intact (`status="witnessed"`, round `1240`, original evidence note).
2. **Unreadable committed pair refusal (`21/21` checks PASS):** All four store operations (`create_with_region`, `import_region`, `put_with_region`, `migrate_with_region`) on both v1 and v2 rejected active Legacy clock contradictions (`clock.bm.0912.raider_watch` active vs dormant), erased travel + null regional ledgers, and active Borders witness drift with `CampaignConflict` and `0` calls to `_upgrade_v1_to_v2`, `_write`, `_write_region`, or `_commit`, keeping DB bytes, `user_version`, prior records, and RNG unchanged while valid retries succeeded and reopened cleanly. Parked clock rewinds (`1,250 → 1,249` and `1,250 → 1,239`) also raised `CampaignConflict` unchanged on v1 and v2.
3. **Initialized active, parked, and embedded regional ledgers (`34/34` checks PASS):** Owner-only travel wipes across Borders, Legacy, Raven, Vasan, and Smoking Bay (active and parked, v1 and v2), combined initialization-marker erasures in Legacy (local Borders subset + missing regional `rumor.bm.17`, all travel cleared + missing rumor, and owner travel cleared + null regional ledgers), and damaged format-v2 embedded quiet manual saves all failed closed with unavailable listings, `RecordUnavailable`, HTTP `409`, pre-staging exporter refusal, and byte-identical sources while healthy sibling campaigns and manual saves remained usable. Standalone and sparse controls (`LegacySlice1Session`, `VasanSlice2Session.create_standalone`, Borders Slice 1/2) round-tripped cleanly.
4. **Adjacent damaged manual DB rejection in exporters (`96/96` checks PASS):** Both `export_campaigns_to_legacy_v1` and `export_to_legacy_v1_layout` rejected all 15 malformed manual DB classes (0-byte, empty `VACUUM` table-free v0, 137-byte truncated, 1-byte tail-truncated, `user_version=1`, extra column, nullable `payload`, wrong PK, invalid JSON, duplicate JSON key, mismatched `summary.id`, missing `origin`, missing `digest`, `summary.id`-only payload, and directory at DB path) across v1 campaigns, v2 campaigns, and absent campaigns layouts with `RecordUnavailable`, `0` staging (`mkdtemp`) calls, `0` target files, and byte-identical sources, while healthy v1/v2 campaign-only and solo format-2 manual-only controls succeeded.

### Full Verification Parity, Freezes, Fixtures & Visual Browser QA (`a56d53ea`)

- **Full non-browser verification (`scripts/verify.py --workers 16`, `run_id = 20261218T135218Z-p17832-3daa29bb`, exit `0`):**
  - **Backend pytest (`335` files, `16` workers, `1,445.34s` backend wall / `24m 35s` total):** **`6,107/6,107` recorded (`6,104` passed, `3` exact historical Windows POSIX-only skips, `0` failed, `0` errors)**, including both mandatory `19d20985` baseline archive reader tests in `test_campaign_arc_migration.py`. *(Note: an initial attempt using a deep 111-char scratch `TEMP` hit Windows `MAX_PATH` on 4 migration tests; re-running with a standard short isolated `TEMP` under `tmp/tkt1-v/t` passed all `6,107/6,107` tests cleanly with exit `0`.)*
  - **Test inventory & AST parity:** Fresh `pytest --collect-only -q` matched all `6,107/6,107` merged and raw-worker test IDs (`phase_outcomes` all `passed` on every passing test). **Zero dropped test IDs vs `BASE` (`19d20985`: `5,807 → 6,107`, `+300`)** and **zero dropped IDs vs `z5` (`6,094 → 6,107`, `+13` M1–M6 art-integration tests)**; AST audit across all 6 modified pre-existing `test_*.py` files confirmed zero weakened assertions and zero added skips/xfails.
  - **All static, freeze, asset, catalog, invariant, and frontend scopes PASSED:** `17/17` authoring/procedure freezes (`127` unique files), `1,810/1,810` full image decodes, `25` directional presentation identities, `151` demo aliases & `59` named cases, `386` capability catalog entries, `139` C2 spell rows, fresh Next route types, strict `tsc --noEmit`, ESLint (`0` warnings), all `15` frontend assertion suites, and `scripts/check_invariants.py`.
- **Isolated browser QA (`scripts/verify.py --scope browser`, ports `3031`/`8031`, `372.8s`):** **8/8 PASS** (`f4-lighting`, `smoke`, `move-and-settle`, `initiative-ties`, `reliability-supplies`, `f2-rewards`, `f3-spells`, `reliability-capacity`) with `0` console, artifact, or provenance errors; all **`23/23` freshly captured PNGs** directly inspected via `read_file`.
- **Isolated regional browser journeys (`tmp/r6-fix4/regional.py`, ports `3039`/`8039`, `186s`, `engine_fingerprint = f80176b09c17...`):** **3/3 PASS** (Borders v1 read-only resume → Slice 2 promotion → Sigrun March → launcher omitting Slice 1 → parked hub travel; format-v2 manual save branching restoring Temple + active Sigrun March with byte-identical legacy sidecar; Smoking Bay underwater battle with live HTTP `409` stale revision `4` vs `5` leaving formation pending, followed by confirmation and clean `Withdraw & Regroup`) with `0` console errors, `0` page errors, `0` broken images, and all **`8/8` freshly captured PNGs** directly inspected via `read_file`.
- **Honest budget note retained:** The `10–15 min` full non-browser target remains exceeded (`1,445.34s` backend wall; `test_bm29_quiet_movement.py` at `1,438.47s`), tracked for Wave 5 `H2` optimization rather than test suppression.

---

## Recheck-4 repairs · 16 December 2026 (Historical pre-commit handoff)

**Historical status (superseded by 18 December 2026 GO above).** The [fourth independent review](../../tmp/r6-recheck-4/REVIEW.md) rejected `2b8736e6…`. The follow-up repair uses the presence of campaign-owned arc state to require the complete initialized registries. It compares synchronized values before a read, write, migration, quiet save or live re-entry can propagate damage. The database and save formats are unchanged. The [repair notes](../../learnings/2026-12-16-r6-campaign-pairs.md) explain the boundary with standalone sessions and parked clocks.

The [implementation checks](../../tmp/z5/RESULTS.md) cover the new engine and distinguish them from the earlier measurements below. They do not authorize a gate change. The queue retains its prior reason and revision until the coordinator acts.

## Recheck-3 repairs · 16 December 2026

**Pending independent re-review.** The [last decision](../../tmp/r6-recheck-3/REVIEW.md) was NO-GO. The [queue](tasks.yaml) is unchanged and `gates.campaign_safety.passed` remains `false`. Wave 5 remains blocked. These are local implementation checks on the uncommitted `master` tree at `19d20985bc20fab1172a63313df64621e35ce6df`.

The repaired engine fingerprint is `2b8736e67c7f949c49c44b7bb15c15b1b19cf3cf8a4ce3b298ca3f9c5c283653`. The [initial code inventory](../../tmp/r6-fix4/initial.log) and [final inventory](../../tmp/r6-fix4/inventory.log) compare files with the reviewed snapshot, including untracked files. Only the four runtime modules and [migration tests](../../engine-backend/tests/test_campaign_arc_migration.py#L3116) changed in the backend. The tracked diff SHA-256 after updating `PLAN.md` is `a45baad275d8bcc019d4d32f2c3427fa4a7a46f81a8be07f8667b17c6ae7971c`.

### What changed

| Finding | Required behavior and evidence |
| --- | --- |
| Witnessed Borders fact overwritten | Check both copies before initialization or synchronization. On damage, the v1 and v2 tests reject resume, hub return, re-entry and manual save. The surviving fact keeps its status, round 1240 and evidence note. The live-session test also removes the fact from memory. |
| Unreadable committed pairs | `put_with_region`, `migrate_with_region`, `create_with_region` and `import_region` validate the pair before writing or upgrading. Each rejection preserves the database bytes, version and previous records. Valid retries reopen successfully. |
| Active, parked and embedded ledger damage | Require initialized keys even when one side has been emptied or set to null. Parked clocks may lag. Both [campaigns](../../tmp/r6-fix4/ledgers.log) and [embedded quiet saves](../../tmp/r6-fix4/embedded.log) report damage as unavailable with HTTP 409. Healthy siblings remain usable. |
| Unreadable adjacent manual rows | Both exporters use the manual reader's version-aware structural checks in a read-only transaction. [72 damaged cases](../../tmp/r6-fix4/adjacent.log) were refused before staging, including missing origin, missing digest and ID-only summaries. Five healthy controls passed. |

The repair preserves evidence when a save is damaged. It cannot reconstruct facts previously overwritten. The [compatibility contract](save-compatibility.md) and [repair notes](../../learnings/2026-12-16-r6-shared-ledgers.md) describe the unchanged formats and the distinction between structural validation and replay eligibility.

### Verification on this tree

- The [original reproducer](../../tmp/r6-fix4/before.log) reproduced all four failures on `fbd183fc…`. Of the 40 new cases, [34 failed on that engine](../../tmp/r6-fix4/red.log) and six checks for previously rejected inputs passed. All 40 passed on this tree. The comparison uses the prior test IDs because an older test also uses the `recheck3` name.
- [Quick](../../tmp/r6-fix4/quick.log) passed 120 tests in 8.8 s. [Focused](../../tmp/r6-fix4/focused.log) passed 243 tests in six files in 671.4 s.
- [Full verification](../../tmp/r6-fix4/full.log) passed. The [backend run](../../tmp/r6-fix4/full.json) took 1,615.5 s across 334 files and 16 workers. All 6,045 prior IDs were retained and [40 were added](../../tmp/r6-fix4/new-tests.txt). Of 6,085 tests, 6,082 passed and the same three POSIX-only tests were skipped on Windows. The verifier also passed all 17 freeze checks, catalogs, contracts, project invariants, TypeScript, lint and frontend assertions.
- [Recheck-3 probes](../../tmp/r6-fix4/rerun.log) passed all 21 runs. The [case comparison](../../tmp/r6-fix4/proof.log) covers 107 campaign cases, 44 regional map deletions, 62 field omissions, embedded saves and adjacent databases. Across three hash seeds, 171 damaged or stale saves and 84 invalid clock rewinds were refused. Nine clean branches, six valid restores and 18 branches across seeds preserved the expected state.
- The [baseline reader](../../tmp/r6-fix4/reader.log) matched 2,164 archived files at `19d20985`. It resumed and branched seven compatible layouts. Both exporters refused a lossy Slice 2 downgrade before staging, and forward recovery retained three quests. The [local shallow checkout](../../tmp/r6-fix4/shallow.log) lacked the baseline until the pinned fetch. [Both mandatory compatibility tests](../../tmp/r6-fix4/ci-tests.log) then passed. No hosted CI ran.
- [Regional browser checks](../../tmp/visual-checks/r6-regional-journeys-report.json) passed all three journeys. The branch restored the [Temple](../../tmp/visual-checks/r6-regional-04a-restored-temple.png) and resumed [active Sigrun March](../../tmp/visual-checks/r6-regional-04b-restored-sigrun.png). A stale deployment request returned 409, formation stayed pending and withdrawal returned to exploration.
- The [first browser batch](../../tmp/r6-fix4/browser.log) passed seven cases and timed out waiting five seconds for the spells canvas. The [complete rerun](../../tmp/r6-fix4/browser-retry.log) passed all eight in 432.0 s with unchanged timeouts. All 20 first-run captures and [31 final captures](../../tmp/r6-fix4/visual.log) were inspected. The known Hall exit label and clipped text in compact panels remain outside the persistence repair. No visualizer files changed.

All saves used isolated disposable roots. The 22 immutable fixture files still match their manifest. Runs overlapped, so these times describe verification only. The historical performance measurements below apply to the prior candidate.

### Reproduce locally

From the repository root, use a fresh scratch directory for the new outputs. The additional scripts in [the evidence directory](../../tmp/r6-fix4/) depend on the preserved local review artifacts. Copy `audit.py`, `jobs.py`, `ci.py` and `regional.py` there as shown for a fresh run. The browser scripts write to `tmp/visual-checks/`.

```powershell
$check = Join-Path (Get-Location) ("tmp\check-" + [guid]::NewGuid().ToString('N').Substring(0,6))
New-Item -ItemType Directory -Path "$check\t","$check\d"
$env:TEMP = $env:TMP = $env:TMPDIR = "$check\t"
$env:ENGINE_DATA_DIR = "$check\d"
$env:PYTHONDONTWRITEBYTECODE = '1'
$env:GIT_OPTIONAL_LOCKS = '0'
$files = 'arc_atomicity','arc_migration','atomic_store','borders_resume','regional_combat_api','replay_compat' |
    ForEach-Object { "tests/test_campaign_$_.py" }
uv run --project engine-backend --locked python scripts/verify.py --tier quick --timings-out "$check\quick.json"
uv run --project engine-backend --locked python scripts/verify.py --scope backend --workers 6 --backend-paths $files --timings-out "$check\focused.json"
uv run --project engine-backend --locked python scripts/verify.py --workers 16 --timings-out "$check\full.json"
uv run --project engine-backend --locked --group qa python scripts/verify.py --scope browser
'audit.py','jobs.py','ci.py','regional.py' | ForEach-Object { Copy-Item -LiteralPath "tmp\r6-fix4\$_" -Destination $check }
uv run --project engine-backend --locked --group qa python "$check\regional.py"
uv run --project engine-backend --locked python "$check\audit.py"
uv run --project engine-backend --locked python "$check\ci.py"
```

---

## Historical Recheck-2 evidence · 15 December 2026

The remainder is archived evidence for `fbd183fc…`. Its readiness assessment predates the Recheck-3 NO-GO. Shared browser output paths now refer to the current run. The prior screenshots and reports were copied to [previous-visuals](../../tmp/r6-fix4/previous-visuals/).

Updated on **15 December 2026** following repair of all four remaining blockers identified in the third authoritative independent NO-GO re-review (`tmp/r6-recheck-2/REVIEW.md`), on top of the prior five findings (`tmp/r6-recheck-1215/REVIEW.md`), the original five release blockers (`tmp/independent-r6/REVIEW.md`), five secondary corrections, and the Legacy tactical combat settlement clock-sync fix.

All release checks in this document were refreshed cleanly and sequentially against **one single final candidate engine fingerprint**:
- **`fbd183fc4cdf7a5a53baf7ddf5f199a5388bfa10f0ac4acecc0ba04dd00f7281`**

Per [docs/restructuring/PLAN.md](PLAN.md), **`gates.campaign_safety.passed` remains `false` awaiting fresh independent review**. Wave 5 (`H2`, `A1`, `C1`) has not started, and no commits, merges, pushes, or hosted GitHub Actions runs have been performed.

---

## 1. Checkpoint Provenance & Scope

- **Integrated base revision:** `19d20985bc20fab1172a63313df64621e35ce6df` (`Merge R6 testing and engine restructuring plan`; `130f809d` Smoking Bay merge verified ancestor).
- **Checkpoint state:** Uncommitted working tree on `master` integrating Waves 0–4 (`BASE`, `T1`–`T5`, `S1`, `P1`–`P5`, `H1`) plus all three R6 `campaign_safety` repair passes.
- **Active engine fingerprint (`campaign_manual_saves.engine_fingerprint()`):**
  - Baseline (`19d20985`): `871ce1e5f30363feb4a6f93284bec0f6d08c043f724bd051cea9eed0872e9288`
  - Pre-repair checkpoint: `c6a2b6dae5b805bf556a8c28a6bae65efd50b95ed92c4e6b3afad18d4f9bb4fb`
  - Recheck-1 candidate (`tmp/r6-recheck-1215/REVIEW.md`): `9106f5f039295b678f3a2455439b6c5758ba3a30915dd4b73dd8eda2c03254ba`
  - Recheck-2 candidate (`tmp/r6-recheck-2/REVIEW.md`): `cd1fc4ae45aa64047b5c61f3efe464bacb7e5e51d110510daa363ab5ab0ce32f`
  - **Final unified candidate (this checkpoint):** `fbd183fc4cdf7a5a53baf7ddf5f199a5388bfa10f0ac4acecc0ba04dd00f7281`
- **Tracked diff provenance for browser QA batch:** All 8 `tmp/visual-checks/qa-3031-*.json` reports were captured against the exact code candidate `fbd183fc4cdf7a5a...` (`diff_sha256 = 06a31f79fa64bc26cb27221c533e0fe618de85dec1e651bb775cc9e8794977a8` prior to this doc-only closeout update; zero backend, test, script, workflow, or frontend code changed after capture).
- **Campaign schema version:** `CURRENT_SCHEMA = 13` (unchanged); SQLite `campaigns.sqlite3` supports read-only `user_version = 1` without rewriting bytes and lazily upgrades `v1 → v2` (adding `campaign_regions` and `campaigns.region_required`) inside `BEGIN IMMEDIATE` on first write; `ManualSave` supports read-only `format_version = 1` and writes atomic `format_version = 2`.
- **Host environment:** `Windows-11-10.0.26300-SP0`, `32` logical CPUs, Python `3.12.12` (locked `uv`), Node `v24.16.0` / npm `11.13.0`.
- **Authoring & procedure freezes:** **`17/17` PASS** (`127` unique files hashed; zero unreleased frozen files modified).
- **Immutable baseline SQLite fixtures:** **`22/22` SHA-256 hashes and byte sizes verified unchanged** against `engine-backend/tests/fixtures/restructuring/manifest.json`.
- **Frontend / visualizer code:** Untouched (`map-visualizer/` has zero edits).

---

## 2. Full Test Inventory Reconciliation (`inventory`)

Every test collected at `BASE` (`19d20985`, `5,807` node IDs), at the pre-repair checkpoint (`6,010` node IDs), at the Recheck-1 candidate (`6,027` node IDs), and at the Recheck-2 candidate (`6,036` node IDs) remains collected and executed with identical skip behavior; **zero tests were dropped, weakened, or newly skipped**.

| Metric | `BASE` (`19d20985`) | Pre-Repair | Recheck-1 (`9106f5f0...`) | Recheck-2 (`cd1fc4ae...`) | **Final Candidate (`fbd183fc...`)** | Delta vs. `BASE` / Pre / R1 / R2 |
| --- | ---: | ---: | ---: | ---: | ---: | --- |
| Backend test files | `327` | `334` | `334` | `334` | **`334`** | `+7` / `0` / `0` / `0` |
| Collected test node IDs | `5,807` | `6,010` | `6,027` | `6,036` | **`6,045`** | **`+238`** / **`+35`** / **`+18`** / **`+9`** (`0` missing from any) |
| Passed | `5,804` | `6,007` | `6,024` | `6,033` | **`6,042`** | `+238` / `+35` / `+18` / `+9` |
| Failed / Errors / Xfailed | `0 / 0 / 0` | `0 / 0 / 0` | `0 / 0 / 0` | `0 / 0 / 0` | **`0 / 0 / 0`** | `0` |
| Skipped (Windows) | `3` | `3` | `3` | `3` | **`3`** | `0` (exact same 3 historical POSIX-only skips) |

### Breakdown of `+9` New Recheck-2 Blocker Regression Test Node IDs (on top of `+26` prior repair tests = `+35` total)

| File | Added Node IDs | Recheck-2 Blocker Covered |
| --- | ---: | --- |
| `tests/test_campaign_arc_atomicity.py` | `+3` | **Blocker 1:** `test_recheck2_blocker1_quiet_named_save_rejects_live_record_combined_and_rng_drift[v1_borders|v2_borders|non_regional]` — verifies quiet `manual.write` rejects live-only, record-only, combined, and RNG-only drift before persistence with `RecordUnavailable`, preserving DB bytes, revision, RNG, and existing saves, and proves every accepted quiet save branches cleanly. |
| `tests/test_campaign_arc_atomicity.py` | `+4` | **Blocker 2:** `test_recheck2_blocker2_parked_campaign_rejects_partial_and_full_clock_rewinds_across_put_and_migrate[{put,migrate}-{1,2}]` — reproduces real Borders rev `5` → `return_to_castle` → Harbor→Temple rev `7` (`1,250` rounds, parked Borders `1,240`), verifies `1,250 → 1,249` (partial rewind above parked arc) and `1,250 → 1,239` (below parked arc) raise `CampaignConflict` with zero file mutation across both v1 & v2 `put` and `migrate`, while preserving zero-clock updates, forward travel, quiet save branching, and exact `restore_precombat` defeat recovery (rejecting forged defeat rewinds). |
| `tests/test_campaign_arc_migration.py` | `+1` | **Blocker 3:** `test_recheck2_blocker3_all_44_regional_ledger_deletions_and_additional_fixed_maps_fail_closed` — exercises all 44 independent single-entry deletion cases (including all 14 previously accepted K1/K3 deletions across Legacy, Borders, and Vasan outer & nested) on both v1 sidecars and authoritative v2 records, plus fixed initialized knowledge maps across Borders/Vasan/Smoking Bay, full integrated Legacy K3 wipes, damaged format-v2 manual save branching, and Vasan outer/nested mismatch — asserting `RecordUnavailable`, HTTP `409` (never `200`/`404`), explicit unavailable listings, healthy sibling preservation, byte-identical source files, and preserved standalone/sparse shapes. |
| `tests/test_campaign_arc_migration.py` | `+1` | **Blocker 4:** `test_recheck2_blocker4_both_exporters_reject_damaged_manual_db_readonly_and_preserve_valid_layouts` — exercises both `export_campaigns_to_legacy_v1` and `export_to_legacy_v1_layout` against v1, v2, and manual-only layouts with adjacent damaged `campaign_manual_saves.sqlite3` (0-byte, `VACUUM` table-free `user_version=0`, 137-byte truncated, 1-byte tail-truncated, and corrupt JSON row) — asserting `RecordUnavailable`, byte-identical sources, zero target/staging remnants, plus preserved healthy campaign-only export, healthy manual-only export, and fresh `CampaignStore` initialization. |

- **Historical Windows skips preserved identically (`3`):**
  - `tests/test_qa_isolation.py::test_stopped_server_port_can_be_checked_after_active_close`
  - `tests/test_qa_process_cleanup.py::test_cleanup_stops_workers_even_after_launcher_exits[False]`
  - `tests/test_qa_process_cleanup.py::test_cleanup_stops_workers_even_after_launcher_exits[True]`

---

## 3. Measured Verification & Performance (`benchmark`)

### 3.1 Full Non-Browser `scripts/verify.py` Comparison

- **Command:** `uv run --project engine-backend --locked python scripts/verify.py --timings-out tmp/coord-review/campaign-safety-repaired-v2.json`
- **Run ID:** `20261215T144342Z-p61620-d1a2f755` (`generated_at = 2026-12-15T15:15:24.974564+00:00`) — **Verification PASSED** (`exit 0`, candidate `fbd183fc4cdf7a5a...`).
- **All 6 non-backend scopes PASSED:** `text`, `contracts`, `freezes` (`17/17`, `127` unique files), `assets` (manifest + generation + directional identities), `catalogs` (`143` aliases, `59` named cases, `scripts/check_invariants.py`), and `frontend` (`next typegen`, strict `tsc --noEmit`, ESLint zero warnings, all 4 frontend assertion suites).

| Metric | `BASE` (`19d20985`) | Pre-Repair Run | Recheck-2 Run (`cd1fc4ae...`) | **Final Candidate Run (`fbd183fc...`)** | Delta vs. `BASE` |
| --- | ---: | ---: | ---: | ---: | --- |
| Total non-browser wall time | `36m 59s` (`2,219s`) | `29m 12s` (`1,752s`) | `27m 49s` (`1,669s`) | **`32m 03s`** (`1,923s`) | **`-4m 56s` (`-13.3%`)** despite `+238` new tests |
| Backend wall time (`-j 8`) | `2,200.4s` | `1,734.1s` | `1,650.5s` | **`1,902.4s`** | **`-298.0s` (`-13.5%`)** |
| Worker min / max wall | `708.8s` / `2,200.4s` | `1,491.5s` / `1,733.9s` | `1,498.9s` / `1,650.3s` | **`1,657.7s` / `1,902.2s`** | Spread `244.5s` |
| Worker skew (`max / min`) | `3.10×` | `1.16×` | `1.10×` | **`1.15×`** | Observed-runtime LPT balanced |
| Worker idle waste | `8,033.0s` (`45.6%`) | `1,444.5s` (`10.4%`) | `829.6s` (`6.3%`) | **`1,105.8s` (`7.3%`)** | **`-6,927.2` worker-seconds** |
| Max per-worker collection | `~14s` / `75–122s` | `5.47s` | `5.23s` | **`5.41s`** | `BackendFileFilter` active |

#### Per-Worker Breakdown (`campaign-safety-repaired-v2.json`, 8 workers)

| Worker | Files | Recorded | Passed | Skipped | Collection | Wall Time |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| `worker-1` | 34 | 510 | 510 | 0 | 4.45s | 1,772.0s |
| `worker-2` | 41 | 1,029 | 1,029 | 0 | 5.41s | 1,826.9s |
| `worker-3` | 42 | 951 | 951 | 0 | 5.29s | 1,773.6s |
| `worker-4` | 43 | 879 | 877 | 2 | 5.19s | 1,902.2s |
| `worker-5` | 43 | 694 | 693 | 1 | 4.74s | 1,657.7s |
| `worker-6` | 44 | 634 | 634 | 0 | 4.97s | 1,713.5s |
| `worker-7` | 44 | 615 | 615 | 0 | 5.16s | 1,753.3s |
| `worker-8` | 43 | 733 | 733 | 0 | 4.84s | 1,712.5s |

> [!NOTE]
> **Honest budget-miss accounting (`Full` tier proposed goal: `10–15 min`):**
> Even with `1.15×` worker skew and `7.3%` idle time, single measured-scene files remain on the critical path (`tests/test_bm29_quiet_movement.py` = `1,641.1s`, `tests/test_bm28_support_flight.py` = `938.8s`, `tests/test_bm29_native_scene_elapsed.py` = `695.0s`). The `10–15 min` full-run target remains aspirational until `H2` (Wave 5) addresses repeated `_program_pin` / `_replay_fingerprint` hashing against a fresh post-cutover baseline.

### 3.2 Focused Verification Commands (Final Candidate `fbd183fc...`)

- **`git diff --check` & `scripts/check_invariants.py`:** **PASS** (`0` whitespace/conflict errors, project/legal/hygiene invariants green).
- **Immutable Baseline SQLite Fixtures:** **PASS** (`22/22` files matched exact manifest byte size and SHA-256).
- **`--scope catalogs,contracts,freezes`:** **PASS** (`17/17` freeze manifests / `127` unique files hashed, `143` demo aliases, `59` named cases).
- **`--tier quick`:** **PASS** (`120/120` across 7/7 domains in **`12.2s`** — within `5–15s` local budget).
- **6 Focused Campaign Safety Suites (`--backend-paths`, 6 workers):** **PASS — `203/203` in `456.4s`** (`test_campaign_atomic_store.py`: `56`, `test_campaign_borders_resume.py`: `8`, `test_campaign_replay_compat.py`: `16`, `test_campaign_regional_combat_api.py`: `12`, `test_campaign_arc_atomicity.py`: `42`, `test_campaign_arc_migration.py`: `69`).
- **Independent Recheck-2 Probes (`tmp/r6-recheck-2/` on isolated copies, logs under `tmp/r6-repair-repro/final-v2/`):**
  - `drift.py`: **28/28** active-arc drift cases `CampaignConflict` (`identical True`), **2/2** partial parked rewinds above arc `CampaignConflict`, **8/8** quiet named save drift cases (`both`, `live`, `record`, `rng` × v1/v2) `RecordUnavailable` (`unchanged True`).
  - `maps.py`: **44/44** single-entry deletions `RecordUnavailable`, HTTP `409`, `unavailable True`, healthy sibling `200`/`listed`, export `RecordUnavailable`, migrate `RecordUnavailable`, `bytes_same True`.
  - `export.py`: **16/16** DB damage cases `RecordUnavailable` (`unchanged True`, `target False`), atomic directory publication, fault-injection rollback, existing-target refusal, manual-only export, and fresh `CampaignStore` all **PASS**.
  - `sources.py`: **12/12** damaged-manual × layout × exporter cases `RecordUnavailable`, `published False`, `source same True`.
  - `cold.py`: **PASS** (`events 1 identities 1`, rejects 0 and 2, accepts 1).
  - `slices.py`: **PASS** (genuine `19d20985` writer `871ce1e5...` normalized `18 → 23` keys; **62/62** v2 Slice 2 subset deletions refused with `RecordUnavailable` / HTTP `409` / `same True` plus healthy branch `200`).
  - Post-fix `confirm.py` scenarios: **PASS** (parked `1,250 → 1,249` rewind refused with `CampaignConflict` on v1/v2 `put` & `migrate`; Legacy clock deletion refused with `RecordUnavailable` / HTTP `409` / `same True`).
- **CI-Equivalent Shallow Checkout Proof:** On a disposable depth-1 single-branch clone whose `HEAD` (`81941dd893b126eb384ac47696b5a7f94f471292`) sat ahead of `19d20985bc20fab1172a63313df64621e35ce6df`, confirmed `git cat-file -e 19d20985...^{commit}` failed initially (`rc = 128`), executed the exact `.github/workflows/verify.yml` fetch (`git fetch --no-tags --depth=1 origin 19d20985bc20fab1172a63313df64621e35ce6df`), confirmed `git cat-file -e` succeeded (`rc = 0`), verified shallow candidate fingerprint `fbd183fc4cdf...` and extracted baseline reader fingerprint `871ce1e5...`, and ran both mandatory `blocker2` tests (**`2 passed` in `77.25s`**).

### 3.3 `H1` Campaign Request Benchmark Summary (Reconciled with `tmp/h1-benchmark.json` & `benchmark.md`)

Full protocol, overhead measurements, and `H2` handoff live in [docs/restructuring/benchmark.md](benchmark.md) (`--mode all --repeats 3 --seed 20261214`, `tmp/h1-benchmark.json`):

| Workload | HTTP Reqs | Cold | Warm Median | Uninstrumented (Ovhd) | `_program_pin` Calls (`IDs/Digests`) | `_program_pin` Time (% Total) | Direct `_replay_fingerprint` | `project()` Time |
| --- | ---: | ---: | ---: | --- | --- | ---: | --- | ---: |
| `harbor-temple:helper_reads` | `24` | `22.719s` | `22.015s` | `20.222s` (`+8.87%`) | `80` (`1/1`) | `16.207s` (`73.6%`) | `0` (`0.000s`) | `4.518s` (`32` calls) |
| `harbor-temple:direct_posts` | `8` | `21.003s` | `18.728s` | `17.874s` (`+4.78%`) | `80` (`1/1`) | `15.580s` (`83.2%`) | `0` (`0.000s`) | `2.149s` (`16` calls) |
| `regional:borders_slice1` | `6` | `10.250s` | `10.589s` | `10.349s` (`+2.31%`) | `40` (`1/1`) | `7.796s` (`73.6%`) | `0` (`0.000s`) | `4.100s` (`12` calls) |
| `measured:herbarium_quiet` | `3` | `47.358s` | `46.442s` | `46.569s` (`-0.27%`) | `90` (`3/2`: `86` `Program` + `4` mutable `dict`) | `15.773s` (`34.0%`) | `194` (`2.537s`) | `0.743s` (`3` calls) |

- **Equal final state verified:** `harbor-temple:helper_reads` and `direct_posts` reach identical final-state digest (`0eb44f392e078c6f...`) and identical post-run RNG digest (`rng_state_sha256 = 6b538bbe030d9481...`), with `direct_posts` saving `3.287s` (`1.176×`). (`regional:borders_slice1` final-state digest `744ca2ce0f8c6172...`, `measured:herbarium_quiet` final-state digest `bc1fdf5cec97d829...`, each with RNG digest `6b538bbe030d9481...`.)
- **Critical `H2` safety finding:** `_program_pin` is invoked on `86` `Program` calls and `4` mutable `dict` factory inputs in `loc.bmb.herbarium`, alongside `194` direct `_replay_fingerprint` calls. `H2` acceptance criteria in [tasks.yaml](tasks.yaml) explicitly require covering mutable `dict` factory inputs, nested mutations, alias changes, callbacks, and direct `_replay_fingerprint` calls without caching solely by identity or revision.

---

## 4. Repaired Blockers & Genuine `19d20985` Rehearsal Matrix

Detailed contracts live in [docs/restructuring/save-compatibility.md](save-compatibility.md) Section 8 and [learnings/2026-12-14-r6-campaign-safety-repair.md](../../learnings/2026-12-14-r6-campaign-safety-repair.md):

- **Original 5 Blockers (`tmp/independent-r6/REVIEW.md`) & Recheck-1 Findings 1–5 (`tmp/r6-recheck-1215/REVIEW.md`):** All preserved without regression.
- **Recheck-2 Blockers 1–4 (`tmp/r6-recheck-2/REVIEW.md`, repaired & verified on `fbd183fc...`):**
  1. **Blocker 1 — Unloadable quiet named saves:** `campaign_manual_saves.write` now validates quiet saves via `_validate_quiet_session_against_origin` (checking live state, live RNG, `origin`, durable committed record, active combat/pending states, and regional consistency using hash-seed-independent `_canonical_json`) and verifies the round-tripped `_validate_manual_save_json` digest against `_exploration_origin_digest(..., regional=...)` before calling `ManualStore.create`. Live-only, record-only, combined, and RNG-only drift all fail closed with `RecordUnavailable` while preserving DB bytes, revision, RNG, and existing saves.
  2. **Blocker 2 — Parked campaign clock rewind:** `CampaignStore._validate_ordinary_carryover_region` now enforces monotonic `record.snapshot.state.elapsed_rounds >= previous.snapshot.state.elapsed_rounds` for ordinary `put` and `migrate` carrying parked regional progress (`active_arc == "none"`) across both v1 and v2, rejecting both partial rewinds above the parked arc timestamp (`1,250 → 1,249` with Borders at `1,240`) and full rewinds below it (`1,250 → 1,239`) with `CampaignConflict` before any write, while permitting genuine forward travel, zero-clock management, valid migrations, and exact `restore_precombat` defeat recovery (`_is_valid_precombat_defeat_restore` using hash-seed-independent `_canonicalize`).
  3. **Blocker 3 — Incomplete initialized regional ledgers:** Added required K1/K3 ledger entry checks to `k1_factions.validate_faction_ledger`, `k3_travel.validate_travel_ledger` (with canonical `BLACKMARSH_*_LARGE_FORCES` constants reused by `campaign_arcs.py`), and `campaign_regions.py` across all five arcs (`Borders`, `Legacy`, `Raven`, `Vasan` outer & nested, `Smoking Bay`) plus `validate_owner_region_ledger_completeness` inside `CampaignStore._decode_region` and `validate_legacy_sidecar_consistency`. All 44 independent deletion cases plus additional fixed knowledge maps, full integrated Legacy K3 wipes, damaged format-v2 manual saves, and Vasan outer/nested mismatches fail closed with `RecordUnavailable` / HTTP `409`, while legitimately sparse maps and standalone empty shapes (`LegacySlice1Session()`, `VasanSlice2Session.create_standalone()`) stay intact.
  4. **Blocker 4 — Campaign-only exporter ignores damaged manual databases:** Added `_validate_present_manual_saves_db_readonly` (`?mode=ro`, checking non-empty file, `user_version == 0`, strict `saves` schema, `PRAGMA quick_check == "ok"`, and valid JSON payload rows with matching `summary.id`) and called it in both `export_campaigns_to_legacy_v1` and `export_to_legacy_v1_layout` before staging/publication (alongside `PRAGMA quick_check` in `CampaignStore(..., read_only=True)`). Both exporters refuse 0-byte, `VACUUM` table-free `user_version=0`, 137-byte truncated, and 1-byte tail-truncated manual DBs with `RecordUnavailable` leaving source files byte-identical and zero target/staging remnants, while preserving campaign-only layouts (no manual DB), manual-only full-layout exports, and fresh `CampaignStore` initialization.

### Genuine `19d20985` (`871ce1e5f30363fe...`) Migration & Rollback Rehearsal Matrix (Candidate `fbd183fc...`)

| Case (Disposable Copy) | Legacy → v2 Migration | Reverse Export → `19d20985` (`871ce1e5...`) | Campaign + Named Save Verification |
| --- | --- | --- | --- |
| `regional_borders` (Slice 1) | `imported` → `already_imported`; sidecar unchanged | **PASS** (lossless) | Both owners read `loc.bmb1.signal_tower`; branch loads rev `5` |
| `regional_smoking_bay` (Slice 1) | `imported` → `already_imported`; sidecar unchanged | **PASS** (lossless) | Both owners read `loc.bmsb.maelstrom_0909`; branch loads rev `4` |
| `regional_vasan` (Slice 1) | `imported` → `already_imported`; sidecar unchanged | **PASS** (lossless) | Both owners read `loc.bmv.crab_shoals`; branch loads rev `3` |
| Borders Fresh Slice 2 | v2 native | **PASS** (lossless, empty P5 keys omitted) | Both owners read `loc.bmb1.blackoak_gate`, `sigrun_accepted=False`; branch loads rev `1` |
| Borders Progressed Slice 2 | v2 native | **PASS** (lossless, empty P5 keys omitted) | Both owners read `loc.bmb1.blackoak_hall`, `sigrun_accepted=True`; branch loads rev `3` |
| Borders Promoted Slice 2 | v2 native (non-empty `slice1_*`) | **REFUSED BEFORE OUTPUT** (`zero partial files`) | Forward recovery on candidate `fbd183fc...` preserves `slice1_quests` on resume & manual-save branch |
| Atacyl's Legacy (Slice 1) | v2 native | **PASS** (lossless) | Both owners read `loc.bm.temple`; branch loads rev `1` |
| Raven Pressure (Slice 1) | v2 native | **PASS** (lossless) | Both owners read `loc.bmr.wessex_keep`; branch loads rev `1` |

---

## 5. Isolated Browser QA & Regional Browser Journeys (`release`, Candidate `fbd183fc...`)

### 5.1 Full `scripts/verify.py --scope browser` Batch (`8/8 PASS`)

Executed via `uv run --project engine-backend --locked --group qa python scripts/verify.py --scope browser` on isolated ports `3031` / `8031` (`424.3s`, exit `0`, unified working-tree `diff_sha256 = 06a31f79fa64bc26cb27221c533e0fe618de85dec1e651bb775cc9e8794977a8` across all 8 `tmp/visual-checks/qa-3031-*.json` reports). All **23 newly captured PNGs** were visually inspected via `read_file` with zero console errors, zero artifact/provenance errors, zero broken artwork, and zero HUD clipping.

| Case | Status | Duration | Console / Artifact / Provenance Errors | Visually Inspected Fresh PNGs (`read_file`) |
| --- | --- | ---: | --- | --- |
| `f4-lighting` | **PASS** | `97.3s` | `0 / 0 / 0` | `qa-3031-f4-lighting.png`, `f4-dark.png`, `f4-extinguished.png`, `f4-map-yaw0.png`, `f4-map-yaw1.png`, `f4-supplies.png` (`6` PNGs) |
| `smoke` | **PASS** | `7.5s` | `0 / 0 / 0` | `qa-3031-smoke.png` (`1` PNG) |
| `move-and-settle` | **PASS** | `59.2s` | `0 / 0 / 0` | `qa-3031-move-and-settle.png`, `qa-3031-move-and-settle-yaw0..3.png` (`5` PNGs) |
| `initiative-ties` | **PASS** | `72.3s` | `0 / 0 / 0` | `qa-3031-initiative-ties.png`, `qa-3031-initiative-ties-yaw0.png` (`2` PNGs) |
| `reliability-supplies` | **PASS** | `42.5s` | `0 / 0 / 0` | `qa-3031-reliability-supplies.png` (`1` PNG) |
| `f2-rewards` | **PASS** | `45.8s` | `0 / 0 / 0` | `qa-3031-f2-rewards.png`, `f2-bearer.png`, `f2-wand-actions.png` (`3` PNGs) |
| `f3-spells` | **PASS** | `81.2s` | `0 / 0 / 0` | `qa-3031-f3-spells.png`, `f3-alter-active.png`, `f3-alter-choice.png`, `f3-command-choice.png` (`4` PNGs) |
| `reliability-capacity` | **PASS** | `6.5s` | `0 / 0 / 0` | `qa-3031-reliability-capacity.png` (`1` PNG) |

### 5.2 Isolated Regional Browser Journeys (`3/3 PASS`, ports `3039` / `8039`)

Executed in Chromium Playwright (`1440×1000`, `0` console errors, `0` page errors, `0` broken images) against disposable copies with `engine_fingerprint: "fbd183fc4cdf7a5a53baf7ddf5f199a5388bfa10f0ac4acecc0ba04dd00f7281"` recorded in `tmp/visual-checks/r6-regional-journeys-report.json`, and all **`6/6` newly captured PNGs** visually inspected via `read_file`:

1. **Borders progression (`r6-regional-01-borders-resume.png`, `r6-regional-02-borders-slice2.png`, `r6-regional-03-borders-launcher.png`):** Resumed disposable legacy v1 `regional_borders` (`user_version = 1`, `campaigns.sqlite3` and `campaign_arcs.sqlite3` byte-identical on resume) → promoted Slice 1 → Slice 2 → moved to `High Captain's Hall` and accepted `Sigrun's March` dispatch (`v1 → v2` atomic upgrade, `campaign_arcs.sqlite3` still byte-identical) → returned to Castle Blackmarsh hub, confirmed `Regional arcs` launcher omits `blackmarsh_borders_slice1`, and traveled Harbor → Temple of Thor cleanly.
2. **Format-v2 manual-save branching (`r6-regional-04-manual-save-branch.png`):** Saved `"R6 Borders Slice 2 Checkpoint"` (`format_version = 2`, embedded `borders.slice = "slice2"`) → diverged original expedition back to Harbor → loaded named save branch via `Menu → Load game` → verified branch restored Temple of Thor + Borders Slice 2 (`Sigrun March`) while leaving `campaign_arcs.sqlite3` byte-identical.
3. **Regional tactical combat & recovery (`r6-regional-05-regional-combat.png`, `r6-regional-06-regional-recovery.png`):** Resumed Level-8 Smoking Bay quartet at `0909 — Western Bay Maelstrom` → launched 3D underwater tactical battle (`16-HD Water Elemental`, `Underwater Combat (50 ft)` badge and `Withdraw & Regroup` visible, 0 asset errors) → live HTTP `POST /campaigns/{id}/combat` with tab session headers and stale `revision = 4` against `5` returned HTTP `409` leaving `deployment_pending = True` → confirmed formation, resolved decisions, and withdrew cleanly via `Withdraw & Regroup` back to Smoking Bay exploration.

---

## 6. Readiness & Next Step

- **`gates.campaign_safety`:** **`passed: true`** in [docs/restructuring/tasks.yaml](tasks.yaml) following the independent **GO** sign-off on **18 December 2026** for clean `master` commit `a56d53ea8c052617450fa1b7baaf30f89890b7ff` (`engine_fingerprint = f80176b09c170ba16856d4c210c6796301678ef6b61b5524a07177922a4e4f89`). Wave 5 (`H2`, `A1`, `C1`) is now unlocked to branch from this verified base revision.
- **Known pre-existing UI note observed during visual inspection (explicitly outside this repair's scope):** When standing in `High Captain's Hall` (`loc.bmb1.blackoak_hall`) during Borders Slice 2, the local-exit button label displays `"Move to Blackmarsh Borders — Bright Ruins, Brigand March & Jorvik Court"` instead of `"Move to Blackoak Castle Courtyard"` (pre-existing label mapping in `campaign_arcs.py`, tracked for Wave 8–10 `A1`/`V1` cleanup).

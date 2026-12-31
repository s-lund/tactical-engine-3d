# R6 Save Compatibility, Baseline Fixtures, and Persistence Contract (`S1`)

> **16 December 2026 · Recheck-4 repair.** The rules below supplement the prior checkpoint. Campaign schema 13, database versions 1 and 2, and manual formats 1 and 2 are unchanged.
>
> - Any campaign with an active or parked arc must retain the complete initialized faction, knowledge and travel registries. Standalone arc decoding and sparse flags and caches keep their local rules. An empty set of travel maps cannot turn a campaign into a standalone session.
> - Active arcs must agree with the campaign clock and gold. Borders and Legacy copy both shared ledgers in full. Other arcs synchronize their own clocks. A parked copy may lag, but the campaign must retain its witnessed facts, supporting evidence and at least the recorded round. Validate before copying, seeding or writing.
> - An unreadable stored pair or structurally damaged quiet embedded save is unavailable on listing and returns HTTP 409 on resume or branch. Inconsistent proposed pairs fail before a regional insert or schema upgrade. The engine preserves the surviving evidence for recovery and never infers a missing fact's status.
> - Both reverse exporters read all adjacent manual rows through the version-aware manual decoder before staging. An absent database is allowed. A present database must have the supported schema including a non-null text payload, pass SQLite integrity checks and contain structurally valid rows with matching identities. Full export additionally verifies replay and digest eligibility. Campaign-only export does not replay manual saves.

Recorded on **14 December 2026** before any production runtime edits under R6 (`docs/restructuring/PLAN.md`).
All captured saves are strictly synthetic (generated in isolated disposable `ENGINE_DATA_DIR` roots, never reading or modifying `engine-backend/data/`) and exercise existing SRD 5.2 consumers unchanged (see repository [NOTICE](../../NOTICE)).

## 1. Baseline Capture Provenance

- **Base revision:** `19d20985bc20fab1172a63313df64621e35ce6df` (`Merge R6 testing and engine restructuring plan`)
- **Python runtime (locked `uv`):** `3.12.12`
- **Campaign record schema (`CURRENT_SCHEMA`):** `13`
- **Engine source fingerprint (`campaign_manual_saves.engine_fingerprint()`):**
  - `871ce1e5f30363feb4a6f93284bec0f6d08c043f724bd051cea9eed0872e9288`
  - Computed as SHA-256 over sorted relative POSIX paths + LF-normalized bytes of `engine-backend/*.py`, `engine-backend/adventure/**/*.py`, and `engine-backend/srd/**/*.py`.
- **Fixture directory & manifest:**
  - [manifest.json](../../engine-backend/tests/fixtures/restructuring/manifest.json)
  - [record_baseline_saves.py](../../engine-backend/tests/fixtures/restructuring/record_baseline_saves.py)
  - [test_campaign_replay_compat.py](../../engine-backend/tests/test_campaign_replay_compat.py)

### Pinned Package Matrix at Baseline `19d20985`

| Role | Package ID | Version | SHA-256 Package Fingerprint |
| --- | --- | --- | --- |
| Primary | `blackmarsh_opening` | `1` | `1020bfba221677ff1d5b917548e04fb9f6e5ff0de95958276a0a8cce2e12a9c8` |
| Registered district 1 | `blackmarsh_undercastle` | `3` | `165e7fe53ffe9f8d2c44f7d3a34083dd8b790b4f3dfa5280a5ba3771a055b996` |
| Registered district 2 | `blackmarsh_undercastle_l2` | `1` | `74b2f35853a4b9b4f92c2ae72e67baa4fd0a36f675472759f07f06f89f19ce75` |
| Registered district 3 | `blackmarsh_botanical` | `1` | `a64b7a1ce379db96cc5fa578c1a5598beb7e11b08018a5bd85c9820ae50e40f4` |
| Retired readable district | `blackmarsh_undercastle` | `2` | `0d085cdeadedb924e1c5fc278a4836fa04c08edc40201e24aaaced6b6262ade2` |

> [!IMPORTANT]
> **Fixture immutability rule:** Never hand-edit captured SQLite files under `engine-backend/tests/fixtures/restructuring/` or regenerate them with a post-edit engine. `test_baseline_manifest_digests_and_package_pins_match` enforces every byte length and SHA-256 digest in `manifest.json`.

---

## 2. Captured Synthetic Fixture Matrix

All 10 fixture bundles (22 VACUUMed SQLite artifacts) live under `engine-backend/tests/fixtures/restructuring/`.

| Fixture bundle | Schema / Manual ver | Artifact file (relative to `fixtures/restructuring/`) | Bytes | SHA-256 | Expected state / compatibility rule |
| --- | --- | --- | ---: | --- | --- |
| `exploration` | 13 / 13 | `exploration/campaigns.sqlite3` | 53,248 | `123bf2d51ba29468b468da1eee6a9a18d1ca898cfd6d73f08d4d5c9fd301c9fa` | Autosave `8d067179-...` at `loc.bm.landing`, rev `5`, `elapsed_rounds=7220`, `47 gp`, `quest.bm.survey=active`, 4 pinned packages. |
| `exploration` | 13 / 13 | `exploration/campaign_manual_saves.sqlite3` | 49,152 | `94f6c3b85c55b7cbbc0f98f59bac48037976e46182bbedfbbe709de46cac1e5d` | Manual save `5ca6e933-...` (`R6 Baseline Exploration`), `events=0`, `loc.bm.harbor`, rev `4`, `elapsed_rounds=20`, `47 gp`. Branches cleanly across engine changes; file stays byte-identical. |
| `combat_deployment` | 13 / 13 | `combat_deployment/campaigns.sqlite3` | 90,112 | `9f4bb8ddf2257801eb5b33ce9fd33692e8b4f2b1ef241ebdf6259ce41a4a9152` | Interrupted combat autosave `ef1857c9-...`, rev `6`, `interrupted_combat=True`, `precombat` at `loc.bm.landing` (`7220` rounds). |
| `combat_deployment` | 13 / 13 | `combat_deployment/campaign_manual_saves.sqlite3` | 49,152 | `2a9338ef1e4fc6060d3f50abccb3851612ccd05321ea9477882060ac655c3889` | Manual save `0a02ae4d-...` (`R6 Baseline Deployment`), `events=1` (`intent`), `mode=combat`, `deployment_pending=True`, 6 units. Replays identically on `871ce1e5...`; refused & byte-identical on later engines. |
| `pending_exploration_check` | 13 / 13 | `pending_exploration_check/campaigns.sqlite3` | 53,248 | `6d27b7db70ae4c0f5b528c8c795b395c71eb07da633395389512f9735e61dbf3` | Baseline autosave `8758df54-...` at `loc.bm.lower`, rev `8`, `mode=explore`. |
| `pending_exploration_check` | 13 / 13 | `pending_exploration_check/campaign_manual_saves.sqlite3` | 49,152 | `a4e2b72d89e2b558c5930de4455a0309b8e3e87cf4e4c84966fa311bb85e3c6d` | Manual save `e4f244a4-...` (`R6 Baseline Pending Check`), `events=1` (`intent`), active `pending_check` (`kind=tactical_mind`, `options=['use', 'skip']`); resolves via `decide_check(skip)`. Same-engine replay; earlier-engine refusal. |
| `pending_combat_decision` | 13 / 13 | `pending_combat_decision/campaigns.sqlite3` | 90,112 | `950aa429ee1e6c29a97442842251ab4fd54f33c92afd1e16a077155ef7277ec8` | Interrupted combat autosave `e2cefe07-...`. |
| `pending_combat_decision` | 13 / 13 | `pending_combat_decision/campaign_manual_saves.sqlite3` | 49,152 | `7e17d52971c013e4e2a146146651cf4370ef638930d7a0339e23925f38262440` | Manual save `fce88007-...` (`R6 Baseline Combat Decision`), `events=2` (`intent`, `combat`), `deployment_pending=False`, active `pending_decision` (`Alert: Initiative Swap`, 4 options). Same-engine replay; earlier-engine refusal. |
| `combat_movement` | 13 / 13 | `combat_movement/campaigns.sqlite3` | 90,112 | `fc0f27896c058c96ed33be187a6a5746633421f983feb960cfe903805786b67a` | Interrupted combat autosave `297692be-...`. |
| `combat_movement` | 13 / 13 | `combat_movement/campaign_manual_saves.sqlite3` | 49,152 | `65d800a62589e7e5f7b46131a5170f31726010e28a9f74a80d6f415e898fafce` | Manual save `492e7f1b-...` (`R6 Baseline Combat Movement`), `events=6` (`1 intent + 5 combat`), active `playback` (`kind=move`, `id=1`), settles hero `ffcd19d1-...` to `{x:1, y:13, z:0}`. Same-engine replay; earlier-engine refusal. |
| `regional_borders` | 13 / 13 | `regional_borders/campaigns.sqlite3` | 65,536 | `aa323fe306c0b7375232130baddf2c7a6c5c0c1602b2d39afb38a49eaff35f41` | L5 Borders Slice 1 campaign `74c075bf-...`, rev `5`, `elapsed_rounds=1240`, K1/K3 ledgers populated. |
| `regional_borders` | 13 / 13 | `regional_borders/campaign_arcs.sqlite3` | 45,056 | `0207c28e62e1368c0d1dfa91f056ef43967130831f5450e70cb863fe91097536` | Legacy `ArcStore` sidecar (`campaign_id` + `manual_save_id` rows): `active_arc=borders`, `slice1`, `loc.bmb1.signal_tower`, south tower signal `relayed`. |
| `regional_borders` | 13 / 13 | `regional_borders/campaign_manual_saves.sqlite3` | 61,440 | `8f0dd438add5433bd81702b19e4ac38b013361966be80d055ed9327bf9255d6f` | Manual save `cc14ae03-...` (`events=0`); branches cleanly with Borders sidecar intact. |
| `regional_smoking_bay` | 13 / 13 | `regional_smoking_bay/campaigns.sqlite3` | 65,536 | `0c9883fc32cc7d6ec74376d77f15e6dbd8e2dcd6ae46d5000410df63692ccc8b` | L8 Smoking Bay Slice 1 campaign `6df3b18b-...`, rev `4`, `elapsed_rounds=6000`. |
| `regional_smoking_bay` | 13 / 13 | `regional_smoking_bay/campaign_arcs.sqlite3` | 20,480 | `7515d1b2cd94984cfd7dccbe80e936545444c79b8e06226ddd09918c91e05126` | Legacy `ArcStore` sidecar (`campaign_id` + `manual_save_id` rows): `active_arc=smoking_bay`, `slice1`, `loc.bmsb.maelstrom_0909`, `viz_total=3`, `water_breathing_active=True`. |
| `regional_smoking_bay` | 13 / 13 | `regional_smoking_bay/campaign_manual_saves.sqlite3` | 61,440 | `23e3da3b32b1fa122778e29191ed8af776f5e416f99d1029408cd694dfde0e11` | Manual save `eebfcdf3-...` (`events=0`); branches cleanly with Smoking Bay sidecar intact. |
| `regional_vasan` | 13 / 13 | `regional_vasan/campaigns.sqlite3` | 65,536 | `b3ddaa3183f90e7c837078ec58016aa37d67b670fd59da7d575ea53ce0c855ca` | L6 Vasan Slice 1 campaign `a2a25c62-...`, rev `3`, `elapsed_rounds=9600`, `rumor.bm.08=rumor_heard`. |
| `regional_vasan` | 13 / 13 | `regional_vasan/campaign_arcs.sqlite3` | 36,864 | `62da9f26653d30e9e60d584aea43320c4aefcc604bef3ff035aefaf197c77841` | Legacy `ArcStore` sidecar (`campaign_id` + `manual_save_id` rows): `active_arc=vasan`, `slice1`, `loc.bmv.crab_shoals`. |
| `regional_vasan` | 13 / 13 | `regional_vasan/campaign_manual_saves.sqlite3` | 61,440 | `001d9a2e15d94fcca648ec694648c4c4ae4d73f21aad929c6b966a03670432c7` | Manual save `273af28f-...` (`events=0`); branches cleanly with Vasan sidecar intact. |
| `legacy_schema12_exploration` | 12 / 12 | `legacy_schema12_exploration/campaigns.sqlite3` | 53,248 | `f3f3424fe2a601ad2a02f27460edeb26c0dd11f25f31fde2a1ce19b22357707e` | Faithful Schema-12 autosave `406c7952-...` (omits `k1_factions` and `k3_travel`); upgrades in memory to Schema 13 (`record-v12-to-v13`) without altering file bytes on read. |
| `legacy_schema12_exploration` | 12 / 12 | `legacy_schema12_exploration/campaign_manual_saves.sqlite3` | 49,152 | `06145a663317a8cb685acc8dba2f98f31a0ccec22a94f9348c964195fe257909` | Schema-12 manual exploration save `3ff821f2-...` (`events=0`, historical fingerprint `6ab5b809...`); branches cleanly to Schema 13 while file stays SHA-256 byte-identical. |
| `mismatched_engine_combat` | 13 / 13 | `mismatched_engine_combat/campaign_manual_saves.sqlite3` | 49,152 | `e6852c3a58f5ac9219d1ac60a85d4e7963cd2b03c9378218f66b245931a6ad41` | Combat event manual save `983fcfb3-...` (`events=1`, mismatched fingerprint `6b6f11ec...`); refused with HTTP 400 (`needs the engine version that created it. The original save was preserved.`), zero branches created, file stays SHA-256 byte-identical. |

---

## 3. Replay & Engine Fingerprint Policy

1. **Same-version event replay (`events != []`):**
   - `campaign_manual_saves.load_branch` verifies `save.engine_fingerprint == engine_fingerprint()`, replays `save.events` with recorded `identities` inside an isolated in-memory `ReplayStore`, and asserts `digest(session, save.version) == save.digest` before publishing a new campaign branch.
   - `test_campaign_replay_compat.py` proves this in a fresh Python subprocess (`sys.executable`, `PYTHONHASHSEED=714`):
     - While `engine_fingerprint() == 871ce1e5...` (baseline `19d20985`), all 4 captured event-bearing baseline bundles (`combat_deployment`, `pending_exploration_check`, `pending_combat_decision`, `combat_movement`) replay identically to `manifest.json`.
     - After Wave 2+ runtime edits alter `engine_fingerprint()`, those 4 pre-change event bundles automatically assert **refusal + byte-identical preservation**, while `test_same_version_combat_movement_replays_identically_in_fresh_subprocess` continues verifying same-build subprocess replay and post-replay RNG parity on the active build.
2. **Supported older exploration saves (`events == []`):**
   - Exploration saves (Schema 1–13, including `legacy_schema12_exploration` and historical BM10/BM15 fixtures) bypass the `engine_fingerprint` event gate, upgrade `origin` via explicit `migrate_record_payload` steps (`_v1_to_v2` … `_v12_to_v13`), verify `digest(session, save.version)` using `_legacy_shape`, fork a fresh branch (`new_id`, `new_party_id`), and leave original SQLite files byte-identical.
3. **Mismatched-fingerprint event saves (`events != []`):**
   - Always refused with `ValueError('This combat or pending-decision save needs the engine version that created it. The original save was preserved.')` (HTTP `400`), zero writes to `campaigns.sqlite3`, and SHA-256 byte-identical preservation of `campaign_manual_saves.sqlite3`.
4. **Fingerprinting coverage for new runtime modules:**
   - Every new production module added in R6 (`adventure/campaign_regions.py`, `campaign_arc_contract.py`, `campaign_arcs_*.py`, `game_*.py`, `adventure/world_projection.py`, etc.) lives under `engine-backend/*.py`, `engine-backend/adventure/**/*.py`, or `engine-backend/srd/**/*.py`, so `engine_fingerprint()` automatically hashes its path and bytes. If any future runtime code is placed outside those trees, P3/C2 must extend `engine_fingerprint()` accordingly.

---

## 4. Owner & Transaction Contract (`P1`, `P2`, `P3`)

### 4.1 Single-Owner Atomic Storage (`P1`: `campaign_store.py`, `campaign_regions.py`)

- **Database ownership:** Regional arc state belongs to the same SQLite database (`campaigns.sqlite3`) and transaction as its owning `CampaignRecord`. Do **not** maintain two independently writable authoritative databases (`campaigns.sqlite3` + `campaign_arcs.sqlite3`).
- **Typed regional snapshot (`campaign_regions.py`):**
  - Define a strict Pydantic snapshot model (`ConfigDict(extra="forbid")`) representing the campaign's regional state (active arc, per-arc slice & typed/validated state payloads, shared arc consumables, and display messages), bound to `campaign_id` and `revision` (matching `campaigns.revision`).
  - Bump or extend `campaigns.sqlite3` schema cleanly under `PRAGMA user_version` (supporting clean read/upgrade from `user_version = 1` without rewriting existing files on read-only operations and preserving strict `_check_schema` validation on both `campaigns` and the regional table).
- **Atomic commit semantics:**
  - Every write operation (`create`, `put`, `migrate`, and the new atomic campaign+region write) runs inside one `BEGIN IMMEDIATE` ... `COMMIT` SQLite transaction.
  - Validate the complete candidate `CampaignRecord`, the typed regional snapshot, owner identity (`id`, `party_id`, `campaign_id`, `packages`, `migrations`), and `expected_revision` CAS **before** committing.
  - Any failure between SQL statements or before `COMMIT` rolls back **both** `campaigns` and the regional table; a fresh `sqlite3.connect` sees either the complete old revision or the complete new revision, never a split state.
  - Concurrent writers racing on the same `expected_revision` produce at most one winner; the loser raises `CampaignConflict` (HTTP `409`).
- **Non-regional operations & absence of regional rows:**
  - Ordinary non-regional `CampaignStore.put` and `CampaignStore.migrate` commits MUST preserve any existing regional snapshot unchanged (keeping its revision aligned with the campaign row) — never drop or reset regional progress.
  - Older or newly created campaigns that have never entered a regional arc have no regional row (equivalent to `active_arc = "none"`); creation, resume, ordinary updates, and district joins/upgrades must work seamlessly without fabricating regional state.
- **Activation boundary:** P1 delivers and unit-tests the atomic storage API without switching live callers until P2 and P3 integrate it.

### 4.2 Stage-Before-Commit Campaign Integration (`P2`: `campaign.py`, `campaign_arcs.py`, `campaign_player.py`)

- **Target execution flow** for every regional intent (`execute_regional_arc_intent`), combat settlement (`settle_active_arc_combat_if_done`), defeat concession (`concede_active_arc_combat`), and tactical withdrawal (`retreat_active_arc_combat`):
  1. **Validate** owner revision, live combat locks, and typed regional command parameters.
  2. **Stage** campaign `Work` (party HP/XP/gold, `elapsed_rounds`, K1/K3 ledgers), `RNG`, and the candidate typed regional snapshot together on disposable copies (never mutating live state or writing disk during staging).
  3. **Validate outgoing view** (`project(probe)`) on the staged pair before committing.
  4. **Commit once** through P1's atomic `CampaignStore` operation with `expected_revision` CAS.
  5. **Publish live state** (`_work`, `_record`, `_arc_combat`, staged notes) only after SQLite `COMMIT` succeeds.
- **Retired post-transaction writes:** Replace all four post-transaction `ArcStore.put(...)` calls currently in `engine-backend/campaign_arcs.py` (lines `1394`, `1431`, `1495`, `2055`).
- **Interfaces exported by P2:**
  - To **P3**: atomic branch creation (`create` campaign record + regional snapshot in one transaction) and staged regional snapshot projection.
  - To **P4**: revision-aware arena staging & commit interface so regional combat never mutates live `GameSession` before validating `body.revision` and durable owner revision.

### 4.3 Manual Saves & Legacy Sidecar Migration Contract (`P3`: `campaign_manual_saves.py`, `campaign_store.py`, `campaign_regions.py`)

- **Atomic named save write:**
  - Embed the typed regional snapshot (when present) inside the `ManualSave` payload (versioned schema) and cover it in the save's integrity `digest` so `ManualStore.create` is a single atomic write (retiring the split `ManualStore.create` + `ArcStore.copy` in `campaign_manual_saves.py:304-306`).
- **Atomic named save branch load:**
  - Replay/validate the save, resolve any legacy sidecar row (read-only), run `join_registered` on `ReplayStore`, validate outgoing `project(session)`, and publish the new campaign branch + its regional snapshot in **one** atomic `CampaignStore` transaction (retiring the split `ArcStore.copy(save_id, new_id)` + `campaign_store.create(record)` in `campaign_manual_saves.py:371-375`).
  - Any failure during validation, migration, join, or projection leaves zero half-created rows in `campaigns.sqlite3`, zero writes to `campaign_manual_saves.sqlite3`, and zero writes to `campaign_arcs.sqlite3`.

#### Required Behavior for Absent, Mismatched, or Corrupt Legacy `campaign_arcs.sqlite3` Rows

| Legacy sidecar condition | Required behavior | Original files modified? | Error / status |
| --- | --- | --- | --- |
| `campaign_arcs.sqlite3` file absent | Treat campaign/save as having no regional progress (`active_arc="none"`). Normal create/resume/load succeeds. | No | None (HTTP `200`) |
| `campaign_arcs.sqlite3` present, no row for `owner_id` | Treat campaign/save as non-regional (`active_arc="none"`). Normal resume/load succeeds. | No | None (HTTP `200`) |
| Healthy legacy row present (not yet imported into `campaigns.sqlite3`) | Read-only import: parse `StoredArcRecord` and strictly validate every populated inner arc JSON (`borders_json`, `legacy_json`, `raven_json`, `vasan_json`, `smoking_bay_json`); check owner/ledger consistency; record migration provenance and commit into `campaigns.sqlite3` (or the new branch) in one atomic transaction. Never delete or overwrite `campaign_arcs.sqlite3`. | `campaign_arcs.sqlite3`: **No** (read-only backup). `campaigns.sqlite3`: atomic commit on write/import. | None (HTTP `200`) |
| Re-entry after legacy row was already imported | Idempotent: `campaigns.sqlite3` is authoritative; ignore legacy `campaign_arcs.sqlite3` row so newer post-import progress can never be clobbered by stale sidecar bytes. | No | None (HTTP `200`) |
| Mismatched / previously split sidecar row (e.g., pre-P2 crash where `campaigns.sqlite3` committed elapsed rounds/location/K3 state that disagrees with `campaign_arcs.sqlite3`, or invalid slice/arc mismatch) | **Fail closed.** Do not guess missing quest progress, do not silently reset either store, and do not publish a half-migrated row. Preserve both `campaigns.sqlite3` and `campaign_arcs.sqlite3` byte-identical for review. | **No** (both files byte-identical) | `RecordUnavailable` (HTTP `409`) |
| Corrupt legacy sidecar DB or row (truncated/non-SQLite bytes, missing `arc_states` table, invalid JSON, extra/unknown fields under `extra="forbid"`, malformed inner arc JSON, unsupported future schema version) | **Fail closed.** Preserve `campaign_arcs.sqlite3`, `campaigns.sqlite3`, and `campaign_manual_saves.sqlite3` byte-identical. Listing endpoints (`list_entries`, `summaries`) remain available and surface an explicit `unavailable_reason` rather than crashing or resetting. | **No** (all files byte-identical) | `RecordUnavailable` (HTTP `409` on resume; HTTP `400`/`409` on manual load) |
| Crash / interruption before import commit | `campaigns.sqlite3` has no partial regional row; retrying the import succeeds cleanly. | `campaign_arcs.sqlite3`: **No** | Transient `503`; clean retry |
| Crash / interruption after import commit | `campaigns.sqlite3` already holds the complete committed revision; retrying is idempotent and never duplicates rewards or resets state. | `campaign_arcs.sqlite3`: **No** | Idempotent retry |

#### Rollback & Cutover Recovery (Implemented in `P3`)

- **Before accepting new-format writes:** Roll back the build to `19d20985`; untouched `campaigns.sqlite3` (`PRAGMA user_version = 1`), `campaign_arcs.sqlite3`, and `campaign_manual_saves.sqlite3` continue operating unchanged (rehearsed in `test_campaign_arc_migration.py::test_rollback_rehearsal_pre_cutover_and_post_write_reverse_export`).
- **After accepting new-format writes:** Never roll back by restoring a pre-cutover backup alone (that discards player progress made after cutover). Keep the post-cutover `campaigns.sqlite3` and `campaign_manual_saves.sqlite3` intact and run the verified reverse exporter into a fresh target directory:
  - Campaign-only reverse export: `adventure.campaign_store.export_campaigns_to_legacy_v1(source_root, target_root)` — strictly validates every campaign and regional snapshot before writing, exports `campaigns.sqlite3` at `PRAGMA user_version = 1` (`{"campaigns"}` only) + `campaign_arcs.sqlite3` (`arc_states` rows), verifies lossless round-trip on the target, and leaves `source_root` SHA-256 byte-identical.
  - Full data-root reverse export (campaigns + manual saves + sidecars): `campaign_manual_saves.export_to_legacy_v1_layout(source_root, target_root, dispatch=...)` — runs `export_campaigns_to_legacy_v1` and downgrades every format-v2 `ManualSave` back to the strict legacy 6-key format-v1 payload (`version`, `summary`, `origin`, `events`, `digest`, `engine_fingerprint`) with its regional snapshot exported to `campaign_arcs.sqlite3` under `owner_id = save.summary.id`, verifies the target strictly, refuses overwriting existing files or `source_root == target_root`, and fails closed before writing if any source row is corrupt.

#### Implemented P3 Schema, Migration, and Store Interfaces

- **`campaign_manual_saves.py`:**
  - `LEGACY_MANUAL_SAVE_FORMAT = 1`, `CURRENT_MANUAL_SAVE_FORMAT = 2`.
  - `ManualSave`: keeps `version: Literal[1..13] = CURRENT_SCHEMA` (`13`) for 100% compatibility with all historical v1–v13 saves and existing schema assertions (`test_bm20_persistence.py`, `test_bm29_*`), and adds `format_version: Literal[1, 2] = 1` (default `1` when omitted from legacy JSON) plus `regional_snapshot: RegionalSnapshot | None = None`. Format-v1 saves reject embedded `regional_snapshot`; format-v2 saves strictly validate all top-level keys, inner arc payloads, `campaign_id`, and `revision` bounds.
  - `digest(session, version=CURRENT_SCHEMA, *, c2_shape='feature_latch', regional=None)`: unchanged 4-element canonical SHA-256 when `regional is None` (preserving all historical v1–v13 and non-regional digest contracts); appends `{'regional_snapshot_v1': validate_regional_snapshot(regional).canonical_json()}` when `regional` is present so any tampering, stripping, or injection of regional state fails digest verification.
  - `ManualStore`: strictly read-only `?mode=ro` opens for `get()` and `summaries()` (never mutating bytes on open/read), atomic `BEGIN IMMEDIATE` `create()` with `_write` and `_commit` seams, and resilient `summaries()` surfacing `unavailable_reason` for damaged saves or damaged legacy v1 sidecars without crashing.
  - `write()`: reads authoritative regional state via `campaign_arcs.read_authoritative_region(...)`, embeds it in format-v2 `ManualSave`, hashes it in `digest`, and writes once via `ManualStore(root).create(save)`. Retired `ArcStore(root).copy(session.instance_id, summary.id)`.
  - `load_branch()`: preserves all engine-fingerprint and legacy schema 1–13 replay gates; resolves format-v2 saves strictly from embedded `regional_snapshot` (never consulting `campaign_arcs.sqlite3`) and format-v1 saves strictly read-only from `campaign_arcs.sqlite3` with inner-arc & split-store consistency validation; rebinds `RegionalSnapshot` to `(new_id, record.revision)` with `RegionMigrationProvenance(source="manual_save_branch", ...)`; preserves/realigns regional state across `join_registered` on `ReplayStore`; and publishes via `campaign_player.publish_campaign_branch` (validating outgoing `CampaignView` before one atomic `CampaignStore.create_with_region` commit). Retired `ArcStore(root).copy(save_id, new_id)`.
  - `export_to_legacy_v1_layout(source_root, target_root, *, dispatch=None) -> LegacyLayoutExportResult`.
- **`adventure/campaign_regions.py`:**
  - `decode_regional_snapshot_dict(data)`
  - `read_legacy_arc_sidecar_raw(root, owner_id) -> tuple[str | None, str | None]` (strict `?mode=ro`, checks `PRAGMA user_version == 0`, `arc_states` presence and column schema)
  - `read_legacy_arc_sidecar_snapshot(root, owner_id, *, campaign_id, revision, source=...) -> RegionalSnapshot | None`
  - `validate_legacy_sidecar_consistency(record, region) -> None` (fails closed with `RecordUnavailable` on split-store elapsed-rounds, gold, K1/K3 initialization, signal, clock, or travel-log drift while cleanly accepting legitimately parked `active_arc == "none"` sidecars after Castle Blackmarsh exploration)
- **`adventure/campaign_store.py`:**
  - `CampaignStore._validate_unimported_legacy_sidecar(record)`: fail-closed read-only check when no `campaign_regions` row exists yet; completely bypassed once a campaign has an authoritative `campaign_regions` row (`campaigns.sqlite3` authoritative). `list_entries()` catches `RecordUnavailable` per row and surfaces `unavailable_reason` while preserving healthy sibling entries.
  - `import_legacy_sidecar_if_present(root, campaign_store, campaign_id) -> RegionalSnapshot | None`
  - `migrate_legacy_arc_sidecar(root, campaign_id, *, campaign_store=None) -> LegacySidecarMigrationResult`
  - `migrate_all_legacy_arc_sidecars(root, *, campaign_store=None) -> list[LegacySidecarMigrationResult]`
  - `export_campaigns_to_legacy_v1(source_root, target_root) -> LegacyCampaignExportResult`

---

## 5. Exact Failure Reproductions (`P2`, `P4`, `P5`)

All three failures from [learnings/2026-12-14-restructuring-review.md](../../learnings/2026-12-14-restructuring-review.md) were originally captured in S1 as `@pytest.mark.xfail(strict=True, raises=AssertionError, ...)` tests in [test_campaign_replay_compat.py](../../engine-backend/tests/test_campaign_replay_compat.py) to prove genuine failure on baseline `19d20985`. As of Wave 4 (`P2`, `P3`, `P4`, `P5`), the pre-fix `xfail` markers have been removed (keeping exact node IDs intact): `test_p2_...` injects `OSError` on `CampaignStore._write_region` and asserts atomic rollback on `CampaignStore.get_with_region`, `test_p4_...` asserts HTTP `409` for stale Smoking Bay Maelstrom `revision=4` against `5`, and `test_p5_...` asserts `CampaignStore.get_region` preserves `sigrun_dispatch_accepted is True`, quest `"active"`, and `clock.bm.0107.sigrun_march` `"active"` across Slice 2 → Slice 1 → Slice 2.

### P2 — Non-Atomic Campaign Commit + `ArcStore.put` Failure

- **Test ID:** `tests/test_campaign_replay_compat.py::test_p2_reproducer_arc_store_oserror_preserves_both_stores_and_live_view`
- **Root cause:** `campaign.py:288` (`CampaignStore.put`) commits inside `session._transaction` **before** `campaign_arcs.py:2055` (`ArcStore.put`). Same split exists at lines `1394`, `1431`, and `1495` (settlement, concession, retreat).
- **Exact input sequence (disposable `ENGINE_DATA_DIR`, seed `502`):**
  1. Create a Level-5 party (`hero-fighter`, `hero-cleric`, `hero-wizard`, `hero-rogue`, `6,500 XP`, `600 gp`) in `CampaignStore(tmp_path)` and resume via HTTP `POST /campaigns/{id}/resume` (`{}`).
  2. `POST /campaigns/{id}/intent`: `revision=0`, `RegionalArcIntent(arc="hub", method="enter_borders", params={"slice": "slice1"})` → HTTP `200` (`revision=1`, `elapsed_rounds=0`, `borders.location_id="loc.bm.harbor"`).
  3. Inject `OSError("Injected ArcStore.put failure during leg.bm.0913_to_0912")` on `campaign_arcs.ArcStore.put`.
  4. `POST /campaigns/{id}/intent`: `revision=1`, `RegionalArcIntent(arc="borders", method="travel_regional", params={"leg_id": "leg.bm.0913_to_0912"})` → returns HTTP `503`.
  5. Undo fault, reopen `CampaignStore(tmp_path)` and `ArcStore(tmp_path)` independently, inspect `GET /campaigns/active`, and resume from a second independent `Tab`.
- **Observed baseline failure (`--runxfail`):**
  - `AssertionError: P2 split-store corruption: campaign committed revision 2 (elapsed=1200) while Borders stayed at loc.bm.harbor` (`assert 2 == 1`).
- **Required post-fix assertion (for `P2`):** Both durable stores, live `GET /campaigns/active`, and independent resume retain `revision == 1`, `elapsed_rounds == 0`, and `location == "loc.bm.harbor"`. Once P2 retires `ArcStore.put`, P2 adds its own passing tests injecting failures at projection, SQL write, and pre-commit seams.

### P4 — Regional Combat Bypasses Campaign Revision Validation

- **Test ID:** `tests/test_campaign_replay_compat.py::test_p4_reproducer_regional_combat_rejects_stale_campaign_revision`
- **Root cause:** `campaign_api.py:201-211` checks `_arc_combat is not None` and calls `game.apply(body.action)` directly without checking `body.revision == session.state.revision` or the durable owner revision in `CampaignStore`.
- **Exact input sequence (disposable `ENGINE_DATA_DIR`, seed `504`):**
  1. Create a Level-8 party (`h1..h4`, `34,000 XP`, `1,500 gp`) in `CampaignStore(tmp_path)` and resume via HTTP `POST /campaigns/{id}/resume` (`{}`) → campaign rev `0`, tab rev `1`.
  2. `enter_smoking_bay(slice="slice1")` → campaign rev `1`, tab rev `2`.
  3. `travel_to(destination="loc.bmsb.neptar_grotto")` → campaign rev `2`, tab rev `3`.
  4. `attend_neptar_funeral(pledge_vengeance=True)` → campaign rev `3`, tab rev `4`.
  5. `travel_to(destination="loc.bmsb.maelstrom_0909")` → campaign rev `4`, tab rev `5`.
  6. `start_tactical_combat(encounter_id="encounter.bmsb.0909_maelstrom")` → campaign rev `5`, tab rev `6`, `combat.deployment_pending == True`.
  7. Send `POST /campaigns/{id}/combat` with **fresh valid tab headers** (`If-Match: 6`, fresh `X-Request-Id`, valid `X-Game-Incarnation`) and stale body `{"revision": 4, "action": {"type": "confirm_deployment"}}`.
- **Observed baseline failure (`--runxfail`):**
  - `AssertionError: P4 stale regional combat mutation: expected HTTP 409 for stale campaign revision 4 against 5 (tab rev 6), got HTTP 200 with deployment_pending=False` (`assert 200 == 409`).
- **Required post-fix assertion (for `P4`):** HTTP `409`, `deployment_pending` stays `True`, campaign revision stays `5`, tab revision stays `6`, arena/RNG/pending state untouched; a subsequent request with `revision=5` succeeds once.

### P5 — Borders Slice 2 → Slice 1 → Slice 2 Destroys Progressed Snapshot

- **Test ID:** `tests/test_campaign_replay_compat.py::test_p5_reproducer_borders_slice_switch_preserves_sigrun_dispatch`
- **Root cause:** `campaign_arcs.py:1532-1555` (`enter_borders`) falls into `else: bsess = _create_fresh_borders_session(st, req_slice)` when `stored.borders_slice == "slice2"` and `req_slice == "slice1"`, overwriting `stored.borders_json` with a brand-new Slice 1 snapshot; subsequent `enter_borders(slice="slice2")` then promotes that fresh Slice 1 snapshot into a reset Slice 2 state.
- **Exact input sequence (disposable `ENGINE_DATA_DIR`, seed `505`):**
  1. Create a Level-5 party (`6,500 XP`, `600 gp`) and resume via HTTP `POST /campaigns/{id}/resume` (`{}`).
  2. `enter_borders(slice="slice2")` → starts at `loc.bmb1.blackoak_gate`.
  3. `move_local(destination="loc.bmb1.blackoak_hall")`.
  4. `accept_sigrun_dispatch` → precondition confirmed: `sigrun_dispatch_accepted == True`, `quest.bmb2.sigrun_march == "active"`, `clock.bm.0107.sigrun_march` status `"active"`.
  5. Request `enter_borders(slice="slice1")`.
  6. Request `enter_borders(slice="slice2")`.
- **Observed baseline failure (`--runxfail`):**
  - `AssertionError: P5 Borders progression loss: sigrun_dispatch_accepted flipped to False (quest='offered')` (`assert False is True`).
- **Required post-fix assertion (for `P5`):** `sigrun_dispatch_accepted` remains `True`, `quest.bmb2.sigrun_march` remains `"active"`, and `clock.bm.0107.sigrun_march` remains `"active"` (whether requesting Slice 1 preserves the progressed Slice 2 state with HTTP `200` or refuses the destructive downgrade with HTTP `400`/`409`).

---

## 6. Downstream Handoff Notes (`P1`–`P5`, `T4`, `H1`)

- **`P1` (storage contract):** Implement atomic campaign + regional table writes in `campaigns.sqlite3` satisfying Section 4.1. Preserve `user_version = 1` read compatibility and strict schema/constraint checks in `test_campaign_store.py`.
- **`P2` (campaign transaction integration):** Replace post-transaction `ArcStore.put` calls per Section 4.2 and update/remove the P2 `xfail` once fixed (note: `test_p2_reproducer_...` will XPASS loudly once fixed if `ArcStore.put` is no longer called; P2 should add its own passing pre-commit fault tests in `test_campaign_arc_atomicity.py`).
- **`P3` (migration & manual saves):** Use the three captured sidecar bundles (`regional_borders`, `regional_smoking_bay`, `regional_vasan`), `exploration`, `legacy_schema12_exploration`, `mismatched_engine_combat`, and the 4 pre-change event bundles in `engine-backend/tests/fixtures/restructuring/` as the migration rehearsal corpus. Update `test_campaign_replay_compat.py` only when extending compatibility tests or removing retired pre-fix `xfail` markers after P2/P4/P5 land.
- **`P4` (regional combat consistency):** Use the exact Smoking Bay `0909_maelstrom` sequence in Section 5 (`P4`); fixing it will cause `test_p4_reproducer_...` to XPASS immediately, signaling the fix is wired.
- **`P5` (Borders progression):** Use the exact Slice 2 → Slice 1 → Slice 2 sequence in Section 5 (`P5`); note the reproducer accepts HTTP `200`, `400`, or `409` on the Slice 1 request so both "prefer current Slice 2" and "reject downgrade" implementations satisfy the contract, and checks both stored snapshot and projected quest/clock state.
- **`T4` (isolated fixtures):** Reuse immutable fixture copies cleanly per test case; never mutate files under `engine-backend/tests/fixtures/restructuring/` in place (all tests copy into `tmp_path` and verify SHA-256).
- **`H1` (runtime measurement):** Captured baseline fixtures provide deterministic starting checkpoints (e.g., `exploration/campaigns.sqlite3` at `loc.bm.landing` and `regional_borders/campaigns.sqlite3`) if cross-referencing regional move timings alongside the 8-move harbor/temple protocol in `learnings/2026-12-14-restructuring-review.md`.

---

## 7. P3 Implementation & Rollback Verification Evidence

Verified at base revision `19d20985bc20fab1172a63313df64621e35ce6df` (after accepted S1, P1, P2; concurrent with P4 and P5 in Wave 4) using locked `uv` (`Python 3.12.12`) and isolated per-run temporary directories (`tmp/p3-saves/`):

| Suite / Check | Selection / Scope | Result | Timing | Notes |
| --- | --- | --- | ---: | --- |
| `tests/test_campaign_arc_migration.py` | `-m "not api"` (56 unit + subprocess cases; 1 `api` deselected) | **56 passed, 0 failed** | 207.49s | Covers atomic v2 write/load, 11 tamper/unknown-version cases, self-containment, 12 write/load fault-injection cases, `join_registered` revision alignment, absent/missing/healthy/idempotent migration across all 3 S1 regional bundles, 12 corrupt DB/row cases, 8 split-store mismatch cases, parked-arc import, pre-/post-commit crash recovery, multi-process subprocess reload, and pre-/post-cutover rollback reverse export (`export_to_legacy_v1_layout`). |
| `tests/test_campaign_replay_compat.py` | `-m "not api"` (9 manifest + fresh-subprocess cases; 6 `api` deselected) | **9 passed, 0 failed** | 35.21s | All 10 S1 baseline fixture bundles pass SHA-256 integrity; all 4 pre-change event bundles refuse & preserve originals byte-identical; all 3 regional sidecar bundles resume & branch atomically with `campaign_arcs.sqlite3` 100% SHA-256 byte-identical and `manual_save_branch` provenance persisted in `campaigns.sqlite3`. |
| `tests/test_campaign_atomic_store.py`, `tests/test_campaign_store.py`, `tests/test_campaign.py` | All tests (130 cases) | **130 passed, 0 failed** | 105.51s | Preserves full P1 atomic store, CAS, v1 read-only, and campaign ownership contracts. |
| `tests/test_bm17_upgrade.py`, `tests/test_schema13_persistence.py`, `tests/test_campaign_arc_atomicity.py` | `-m "not api"` (51 cases; 10 `api` deselected) | **51 passed, 0 failed** | 269.43s | Preserves BM17 upgrades, Schema-13 persistence, and P2 stage-before-commit atomicity. |
| `tests/test_campaign_regional_arcs.py`, `tests/test_vasan_campaign_integration.py`, `tests/test_smoking_bay_campaign_integration.py` | `-m "not api"` (14 cases) | **14 passed, 0 failed** | 305.27s | End-to-end Borders, Legacy, Vasan, and Smoking Bay journeys including `manual.write` / `manual.load_branch` round-trips. |
| `scripts/check_invariants.py` | Full repository invariants | **PASS** | 11s | Project, legal, and repo-hygiene invariants green. |
| `scripts/verify.py --scope freezes,contracts` | Freezes + authoring contracts | **PASS** | 13s | 17/17 freezes (127 unique files hashed) and all candidate/IR contracts green. |

### Coordinator Wave-4 Loopback Verification Commands (HTTP `TestClient`)

Run outside the worker sandbox loopback restriction once Wave 4 (P3, P4, P5) completes:

```powershell
uv run --project engine-backend --locked pytest engine-backend/tests/test_campaign_arc_migration.py engine-backend/tests/test_campaign_replay_compat.py engine-backend/tests/test_campaign_manual_saves.py -v
uv run --project engine-backend --locked pytest engine-backend/tests/test_bm17_upgrade.py engine-backend/tests/test_bm20_persistence.py engine-backend/tests/test_campaign_district_saves.py -v
```

---

## 8. R6 Checkpoint Repair Hardening & Verified `19d20985` Rollback / Forward-Recovery Contract

Added following the independent NO-GO reviews (`tmp/independent-r6/REVIEW.md`, `tmp/r6-recheck-1215/REVIEW.md`, and `tmp/r6-recheck-2/REVIEW.md`) on base `19d20985bc20fab1172a63313df64621e35ce6df` (active unified candidate engine fingerprint `fbd183fc4cdf7a5a53baf7ddf5f199a5388bfa10f0ac4acecc0ba04dd00f7281`):

1. **Legacy & v2 ordinary-intent/update safety, quiet manual saves & parked monotonic time (Blocker 1, Recheck-1 Finding 1 & Recheck-2 Blockers 1–2):**
   - `CampaignSession` rejects incompatible ordinary exploration intents while any regional arc is active (`active_arc != "none"`) before any durable or live mutation, permitting only zero-clock hero/gear management (`level_up`, `choose_spells`, `equip`, `transfer_gear`, `light`, `switch_weapons`, `player_light`) whose location, clock, gold, mode, and K1/K3 ledgers stay unchanged.
   - `CampaignStore._update_with_region` enforces `_validate_ordinary_carryover_region` uniformly whether the carried regional snapshot comes from an authoritative v2 `campaign_regions` row or an un-imported legacy `campaign_arcs.sqlite3` sidecar, rejecting clock, location, gold, mode, `interrupted_combat`, `k1_factions`, and `k3_travel` drift while an arc is active, and enforcing monotonic campaign `elapsed_rounds >= previous.snapshot.state.elapsed_rounds` on ordinary `put` and `migrate` carrying parked regional progress (`active_arc == "none"`) across both v1 and v2 (rejecting partial rewinds above the parked arc clock and full rewinds below it with `CampaignConflict` before any write, while preserving zero-clock management, forward travel, valid migrations, and exact `restore_precombat` defeat restoration checked via hash-seed-independent `_canonicalize`).
   - `campaign_manual_saves.write` validates quiet named saves (`not events`) before `ManualStore.create` via `_validate_quiet_session_against_origin` (comparing live state, live RNG, `origin`, committed durable store record via hash-seed-independent `_canonical_json`, active combat/pending states, and regional consistency) and confirms exact `_exploration_origin_digest(..., regional=...)` parity on the round-tripped `_validate_manual_save_json` payload. Live-only, record-only, combined, and RNG-only drift all fail closed with `RecordUnavailable` leaving database bytes, revision, RNG, and existing saves untouched. Read-only v1 files remain byte-identical.
   - `campaign_api.failure` maps storage/legacy `RecordUnavailable` errors to HTTP `409` while preserving HTTP `400` for package/join compatibility prefixes (`campaign_package_*`, `campaign_state_incompatible:`, `district_join_refused:`, `district_upgrade_refused:`).
2. **Genuine `19d20985` (`871ce1e5...`) reverse-export compatibility, forward recovery & CI history (Blocker 2 & Recheck Finding 5):**
   - `borders_operations.slice2_lossless_baseline_19d20985_dict` strips the five P5 Slice 1 carry-over keys (`slice1_quests`, `slice1_flags`, `slice1_cache_attempted`, `slice1_cache_revealed`, `slice1_cache_collected`) **only** when all five are empty `{}` — providing lossless compatible export for fresh and progressed non-promoted Slice 2 snapshots.
   - When any of those five carry-over fields is non-empty (promoted Slice 1 → Slice 2 campaign or named save), `export_campaigns_to_legacy_v1` and `export_to_legacy_v1_layout` **refuse conversion before creating output** (`RecordUnavailable: reverse_export_incompatible_with_baseline_19d20985...`), leaving zero partial files and source databases untouched.
   - **Tested forward-recovery path for promoted Borders Slice 2:** Preserve the v2 `campaigns.sqlite3` and `campaign_manual_saves.sqlite3` unmodified and resume/branch on the post-R6 engine build; all Slice 1 carry-over fields (`slice1_quests`, `slice1_flags`, `slice1_cache_*`) remain intact across campaign resume and manual-save branch loading.
   - The baseline is checked in as `engine-backend/tests/fixtures/restructuring/baseline_19d20985_contract.json`, cross-checked against the SQLite bundles beside it. The commit itself belongs to the older repository and is not in this one, so `.github/workflows/verify.yml` no longer fetches it ([note](../../learnings/2026-12-31-hosted-verify-repair.md)).
3. **Source integrity verification, read-only exporters & atomic directory publication (Blocker 3, Recheck-1 Findings 3–4 & Recheck-2 Blocker 4):**
   - Shared `_verify_manual_save_source` in `campaign_manual_saves.py` enforces identical integrity validation for both `load_branch` and `export_to_legacy_v1_layout`: strict JSON/schema checks, engine-fingerprint refusal on event-bearing saves, event replay, exact digest + historical `c2_shape` verification, and regional consistency (`validate_legacy_sidecar_consistency`).
   - Both `export_campaigns_to_legacy_v1` and `export_to_legacy_v1_layout` open source databases strictly read-only (`CampaignStore.open_readonly` with `PRAGMA quick_check`, `ManualStore.open_readonly`, and `_validate_present_manual_saves_db_readonly` validating any present `campaign_manual_saves.sqlite3` on `?mode=ro` for non-zero size, `user_version == 0`, strict `saves` schema, `PRAGMA quick_check == "ok"`, and well-formed JSON rows with matching `summary.id`). Both exporters reject 0-byte, table-free `VACUUM`ed `user_version=0`, and truncated campaign or adjacent manual databases with `RecordUnavailable` before staging/publishing, with zero source mutation and zero target/staging remnants, while preserving healthy campaign-only layouts (absent manual DB), supported manual-only full-layout exports, and normal fresh `CampaignStore` initialization.
   - Both exporters build and verify target v1 databases, legacy sidecars, digests, and state/RNG equivalence inside a sibling staging directory on the same filesystem as `target_root`, publish in one atomic `os.rename(staging_root, dst)` into an unused target (refusing any pre-existing target untouched), and report exact SHA-256 digests of the final published files across both `report.arcs_sha256` and `report.campaigns.arcs_sha256`.
4. **Fail-closed persisted-field/map completeness & atomic regional ownership tracking (Blocker 4, Recheck-1 Finding 2 & Recheck-2 Blocker 3):**
   - `_strict_json_loads` rejects duplicate JSON keys and non-finite constants across both campaign and regional payloads; `_validate_persisted_tree` enforces exact required persisted field sets (and strict non-bool scalar types) before Pydantic defaults can synthesize missing progress.
   - Arc snapshot validators (`Borders`, `Legacy`, `Raven`, `Vasan` outer & nested, `Smoking Bay`), `k1_factions.validate_faction_ledger`, `k3_travel.validate_travel_ledger`, and `validate_owner_region_ledger_completeness` (invoked in both `CampaignStore._decode_region` and `validate_legacy_sidecar_consistency`) enforce completeness of required initialized fixed maps (quests, encounters, scroll/shop stocks, K1 standings & fixed knowledge sets, K3 clocks, signals, and canonical `large_forces`, plus Vasan outer/nested K1/K3 parity) before defaults or resynchronization can conceal damage, while preserving legitimately sparse maps and standalone empty shapes (`LegacySlice1Session()`, `VasanSlice2Session.create_standalone()`).
   - Historical shorter key-set exceptions (`_BORDERS_SLICE2_BASELINE_KEYS`, `_LEGACY_PAYLOAD_MIN_KEYS`, `_RAVEN_PAYLOAD_MIN_KEYS`) are scoped strictly to legacy sidecar imports (`context={"allow_historical_sidecar": True}`). Authoritative v2 `campaign_regions.payload` and format-v2 `ManualSave.regional_snapshot` require all 23 `Slice2State` fields (including empty `{}` for all five `slice1_*` keys).
   - `campaigns` in `user_version = 2` includes `region_required INTEGER NOT NULL DEFAULT 0 CHECK (region_required IN (0, 1))`, set atomically inside `BEGIN IMMEDIATE` whenever a `campaign_regions` row is written. If `region_required == 1` and its `campaign_regions` row is missing (or `region_required == 0` with an unexpected regional row), reads and writes fail closed with `RecordUnavailable` and never fall back to a stale `campaign_arcs.sqlite3` sidecar.
5. **Single-snapshot reads & session revision-bound regional views (Blocker 5):**
   - `CampaignStore.get_with_region`, `list_records`, and `list_entries` execute `_check_schema`, `LEFT JOIN campaign_regions`, and orphan detection inside one read-only SQLite snapshot (`BEGIN DEFERRED` + `SELECT 1 FROM sqlite_master LIMIT 1`), releasing the read transaction before Python decoding so concurrent writers never cause split-revision reads or false `RecordUnavailable`.
   - `CampaignSession` binds `_region_snapshot` to `_region_snapshot_revision` across create, resume, commit, and branch publish. When another session advances the durable revision, `read_authoritative_region` and `saved_region` return a coherent historical view at the owning session's revision (or raise `CampaignConflict` → HTTP `409` on `GET /campaigns/active` and `GET /campaigns/{id}/state` if uncached), never mixing revisions across tabs.
6. **Legacy tactical combat settlement clock sync & cold standalone event recording:**
   - `_settle_arc_combat_ctx` for Atacyl's Legacy (`engine-backend/campaign_arcs.py`) calls `services.elapse(st, res.clock_delta, ...)` after `lsess.resolve_encounter(...)`, keeping `legacy_state.clock_rounds` aligned with `campaign.elapsed_rounds`.
   - `campaign_manual_saves.record_event` initializes `current_runtime()` before entering `with identities() as generated:` (matching `_verify_manual_save_source`), eliminating spurious lazy `main.py` initialization identities in cold standalone Python processes while preserving strict identity counts.

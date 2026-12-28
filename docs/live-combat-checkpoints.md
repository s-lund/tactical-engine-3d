# Opt-In Live Combat Checkpoints and Recovery Contract (TKT-124)

Canonical architecture and persistence contract for **SUB-19** (`TKT-124`..`TKT-130`). Executable models and helpers live in `engine-backend/adventure/campaign_live_storage.py`, `engine-backend/campaign_live_checkpoint.py`, and `engine-backend/campaign_api_models.py`.

## 1. Goals, Boundaries, and Non-Goals

- **Opt-in per-campaign preference (`live_combat_autosave`):** Defaults to `False` whenever the optional table or row is absent or damaged. Legacy campaigns open with autosaving off and unchanged behavior.
- **Independent precombat recovery (`CampaignRecord.precombat`):** Entering district combat still writes `interrupted_combat=True` and the durable `precombat` exploration snapshot. Live combat checkpoints are an **optional companion**, never a replacement: corrupt, stale, disabled, or build-mismatched live data cannot invalidate `CampaignRecord` or hide `precombat` recovery.
- **Manual saves remain independent (`campaign_manual_saves.sqlite3`):** Named manual saves keep their format, exact `engine_fingerprint()` + `digest` checks, and branch-on-load semantics. Loading a manual save creates a fresh campaign (`live_combat_autosave=False`, no live checkpoint row) without modifying the source campaign or its recovery rows. Since **B6**, `GET /campaign-saves` surfaces upfront `can_load`, `can_load_precombat`, `rules_version`, and `unavailable_reason`; superseded mid-fight or pending-decision manual saves remain refused on default load (`{}` → HTTP 400) while offering explicit `POST /campaign-saves/{save_id}/load` with `{"recovery": "precombat"}` to open a quiet branch from `ManualSave.origin` (with any parked `regional_snapshot` re-aligned to `origin.revision`) without modifying the original save.
- **Fail-closed rules-version pin (`combat_rules_version.py`, B6):** Live combat checkpoints and event-bearing manual saves require exact `engine_fingerprint == campaign_manual_saves.engine_fingerprint()` (now `combat_rules_fingerprint(COMBAT_RULES_VERSION)`, a compiled constant that survives cosmetic/UI/packaging updates and bytecode-only `.pyc` builds) and exact ordered `PackagePin` equality. Raising `COMBAT_RULES_VERSION` cleanly supersedes older combat replays with upfront UI status and `precombat` fallback; unbumped mechanical drift is caught both by the replay check of the current frozen bundle (`combat_rules_v2` since 28 December 2026; `combat_rules_v1` stays to prove a clean refusal of older fights) (`scripts/check_combat_rules_replay.py` in `scripts/verify.py`) and fail-closed digest verification on restore. There is **no** cross-rules-version event replay and **no** automatic conversion of incompatible manual saves or live checkpoints.

## 2. Versioned Storage and Corrupt-Payload Isolation (`TKT-125`)

`CampaignRecord` remains at `CURRENT_SCHEMA = 13` and `campaigns.sqlite3` keeps `PRAGMA user_version = 2` (`REQUIRED_DB_VERSION = 2` in `adventure/campaign_live_storage.py`). Keeping `user_version = 2` and `CampaignRecord` unchanged preserves existing SHA-256 fixtures, manual-save origins, rolled-back builds, and `export_campaigns_to_legacy_v1` / `export_to_legacy_v1_layout`.

Two optional tables live beside `campaigns` and `campaign_regions` in `campaigns.sqlite3`:

1. **`campaign_preferences`** (`format = "campaign-preferences"`, `schema_version = 1`):
   ```sql
   CREATE TABLE campaign_preferences (
       campaign_id TEXT PRIMARY KEY NOT NULL REFERENCES campaigns(id),
       payload TEXT NOT NULL
   )
   ```
   - `decode_preferences(raw, campaign_id)` returns `PreferenceRead` (`source: "absent" | "stored" | "damaged"`). Missing or damaged rows/tables always resolve to `live_combat_autosave=False` without raising.

2. **`campaign_live_checkpoints`** (`format = "campaign-live-combat-checkpoint"`, `schema_version = 1`):
   ```sql
   CREATE TABLE campaign_live_checkpoints (
       campaign_id TEXT PRIMARY KEY NOT NULL REFERENCES campaigns(id),
       party_id TEXT NOT NULL,
       revision INTEGER NOT NULL CHECK (revision >= 0),
       event_count INTEGER NOT NULL CHECK (event_count >= 1),
       checkpoint_id TEXT NOT NULL,
       owner TEXT NOT NULL CHECK (owner IN ('district', 'regional')),
       engine_fingerprint TEXT NOT NULL,
       payload_sha256 TEXT NOT NULL,
       payload TEXT NOT NULL
   )
   ```
   - Indexed columns (`LiveCheckpointIndex`) classify foreign owners, stale revisions, and engine-build mismatches **before** decoding `payload`, and `payload_sha256` catches truncated or altered JSON.
   - `check_optional_table(connection, table)` returns `"absent" | "ok" | "damaged"`. Read-only operations (`open_readonly`, `get`, `get_with_region`, `list_entries`, preference reads, checkpoint assessments) **never** create tables or mutate a `user_version = 1` database. On any write that creates an optional table on a `user_version = 1` database, `CampaignStore` upgrades `1 -> 2` inside the same `BEGIN IMMEDIATE` transaction first.

## 3. Atomic Publication, Rollback, Replacement, and Retention (`TKT-125`..`TKT-127`)

- **Retention:** At most **one** row per `campaign_id` in `campaign_live_checkpoints`, scoped strictly to the active encounter.
- **Single-transaction atomicity (`BEGIN IMMEDIATE`):**
  - **District combat launch & actions (`owner="district"`):** Each accepted combat transition increments `CampaignRecord.revision`. Inside the same `BEGIN IMMEDIATE` transaction that commits `campaigns` (and `campaign_regions` when present), `CampaignStore` reads the stored preference: if enabled, it validates `may_replace(...)` and upserts `campaign_live_checkpoints` bound to the new `record.revision`; if disabled, it deletes any row for `campaign_id`. Any SQL or pre-commit error rolls back all tables and leaves live in-memory state unmutated.
  - **Regional combat launch & actions (`owner="regional"`):** Launching a regional battle commits `campaigns` + `campaign_regions` at `launch_revision = origin.revision + 1` (and upserts `campaign_live_checkpoints` with `event_count = 1` when enabled). Mid-fight regional actions keep `CampaignRecord.revision == launch_revision`: when disabled, zero disk writes occur; when enabled, `CampaignStore` opens `BEGIN IMMEDIATE`, verifies durable `(campaigns.revision == launch_revision, campaigns.party_id)` and `may_replace(...)`, and updates `campaign_live_checkpoints` (`revision = launch_revision`, `event_count = k + 1`) **before** `session._arc_combat = staged_ctx` is published in memory.
  - **Preference toggles:**
    - `enabled = False`: one `BEGIN IMMEDIATE` transaction writes `live_combat_autosave=False` to `campaign_preferences` and deletes any `campaign_live_checkpoints` row for `campaign_id` (`campaigns.revision` unchanged).
    - `enabled = True`: writes `live_combat_autosave=True` to `campaign_preferences` (`campaigns.revision` unchanged). Both combat owners record their in-memory encounter stream from encounter start regardless of toggle state, so enabling mid-fight allows the next accepted combat action to publish a complete replayable checkpoint.
  - **Retirement on combat exit:** Victory, regional settlement, withdrawal, concession (`accept_defeat` / `concede_active_arc_combat`), district defeat (`mode="defeated"`), explicit `precombat` recovery, and any non-combat commit delete the campaign's `campaign_live_checkpoints` row in the same transaction. On district defeat, `CampaignRecord.precombat` remains intact for in-session `recover` (`restore_precombat`), while the live row is retired so a finished defeat cannot reopen the arena.
- **Who may replace (`campaign_live_storage.may_replace`):**
  - The proposal must match `(durable_revision_after, durable_party_id)` of the enclosing transaction with `durable_revision_after >= durable_revision_before`.
  - `"none"` (no row stored), damaged rows, and rows that are not `"available"` (`stale`, `incompatible_build` via `engine_fingerprint` mismatch, `disabled`, `owner_mismatch`, `incompatible_packages`, or `existing_available=False`) are replaceable by **`any_owner_commit`**.
  - An `"available"` regional row (`owner == "regional"`) is bound to its staged battle at `durable_revision_before`: same-revision (`N -> N`) regional updates require **`owner_successor`**, whereas any revision-advancing commit (`durable_revision_after > durable_revision_before`, such as starting a new combat after a read-only `default` resume) supersedes and replaces the abandoned regional row.
  - Otherwise, a valid `"available"` row is replaceable **only** by **`owner_successor`**: `parent_checkpoint_id == existing.checkpoint_id` and `(existing.revision, existing.event_count) < (proposed.revision, proposed.event_count)`.

## 4. Separate Streams, Save Boundaries, and Verified Replay (`TKT-126`, `TKT-127`)

### 4.1 District Combat Stream (`owner = "district"`, `digest_kind = "district-mechanical-v1"`)

- Captured by `build_district_checkpoint(session, parent_checkpoint_id=...)`.
- Reuses `session._manual_origin` (quiet exploration `CampaignRecord` at `origin.revision < record.revision`), `origin_region = region.with_revision(origin.revision)` when regional progress exists, and `session._manual_events` (`IntentEvent` + `CombatEvent` list with captured `runtime_ids` `identities`).
- Binds `rng = RandomState.capture(session._work.rng.getstate())` (`work.rng is work.game.rng`) and `digest = campaign_manual_saves.digest(session, regional=region, digest_kind="district-mechanical-v1")` (also retaining read/verify compatibility for legacy `"district-manual-v1"` / `"legacy-view-v1"` rows).
- `district-mechanical-v1` (`combat_rules_version.mechanical_combat_snapshot_for_work`) hashes authoritative mechanical combat state — all `game.units` including unseen enemies, full initiative, grid/terrain/visibility, turn latches, `_pending` + `_playback_queue`, `pending_decision` option IDs/targets + `_decision_data` + `_decision_queue` + `_tactical_resume`, and measured areas — while excluding cosmetic UI copy, labels, icons, `combat_log`, `combat_actions`, and `playback_epoch`.
- Save boundaries include deployment (`deployment_pending=True`), post-action turns, pending combat decisions (`pending_decision`), and pending animations (`playback` before settlement).

### 4.2 Regional Staged Combat Stream (`owner = "regional"`, `digest_kind = "regional-mechanical-v1"`)

- Captured by `build_regional_checkpoint(session, origin=..., origin_region=..., events=..., parent_checkpoint_id=...)`.
- **Never** injects regional `CombatEvent`s into `session._manual_events`. Instead, the regional combat owner tracks:
  - `origin` and `origin_region`: durable `(CampaignRecord, RegionalSnapshot)` captured at `launch_revision - 1` **before** the launch command mutates regional arc state.
  - `events[0]`: the `IntentEvent` (`RegionalArcIntent` with `arc == ctx.arc` and `revision == origin.revision`) plus its `identities`.
  - `events[1:]`: each accepted regional `CombatEvent` plus `identities()` captured around `staged_ctx.game.apply(action)`.
- Because `stage_and_commit_arc_combat_action` deep-copies `ArcCombatContext` on each staged action, `ctx.game.rng` advances independently of `session._work.rng`. `LiveCombatCheckpoint.rng` captures `ctx.game.rng`, and `regional_combat_digest(session, region=region, digest_kind="regional-mechanical-v1")` hashes `[session.state, session._work.rng, mechanical_regional_snapshot(ctx) + arena_rng, regional_snapshot_v1]` (excluding `ArcCombatContext.title`, cosmetic prose/icons, and `playback_epoch`; legacy `"regional-arena-v1"` rows remain verifiable via `checkpoint.digest_kind`).
- **Projection is part of each event:** `GameSession.to_state()` refreshes sight and discovered terrain. The launch and every staged action therefore project the arena once before publication, so later view reads add nothing and replay reaches the same digest.
- **Active regional battle boundary:** While `session._arc_combat is not None`, non-combat exploration intents (other than `Concede` and `RegionalArcIntent(method="retreat_active_combat")`) must be refused (`finish_active_arc_combat_first`), matching `execute_regional_arc_intent` and `manual.write`, so `state.party` cannot drift underneath the staged arena.

### 4.3 Verified Replay Before Activation

1. Run `assess_live_checkpoint(...)` against the durable `(record, region)` and verify `status == "available"`, `body.revision == record.revision`, and `body.checkpoint_id == checkpoint.checkpoint_id`.
2. Reconstruct in an isolated `ReplayStore(checkpoint.origin, region=checkpoint.origin_region)` — **zero** writes to `campaigns.sqlite3` or `campaign_live_checkpoints` during replay (`record.revision` does not increment).
3. Replay `checkpoint.events` in order under `with identities(event.identities):`:
   - For regional `CombatEvent`s, verify `playback_id == replay._arc_combat.game._pending.id` on playback acknowledgments (`settle_move`, `settle_combat`, `cancel_move`) and call `execute_regional_combat_action(replay, event.request, validate_playback=False)` so a `playback_epoch` rotated during a previous live resume does not break subsequent restarts.
4. Verify post-replay invariants **before** activating the session:
   - `replay.saved_record() == record` and `replay.saved_region() == region`;
   - active combat RNG equals `checkpoint.rng`;
   - post-replay digest (`manual.digest` or `regional_combat_digest`) equals `checkpoint.digest`.
   Any mismatch fails closed (`RecordUnavailable` / HTTP 409) without mutating live runtime state or disk, keeping `precombat` recovery available.
5. On verified activation: rotate `_playback_epoch = str(uuid4())` on the reconstructed `GameSession` (so pre-restart tabs cannot double-settle a pending animation), restore the encounter's in-memory event stream, and set the session's `parent_checkpoint_id = checkpoint.checkpoint_id`.

## 5. Classification Precedence and State Transition Table (AC1)

`classify(...)` and `assess_live_checkpoint(...)` apply one deterministic precedence order without mutating storage:

`absent (None)` → `damaged` (corrupt index columns) → `owner_mismatch` (`campaign_id`/`party_id`) → `stale` (`index.revision != record.revision`) → `incompatible_build` (`engine_fingerprint`) → `damaged` (`payload_sha256` or strict JSON/schema decode) → `stale` (phase / `record_sha256` / `region_sha256`) → `incompatible_packages` (`packages` pins) → `disabled` (`live_combat_autosave=False`) → `available`.

Executable transitions (`campaign_live_checkpoint.CheckpointModel` / `apply_event`, tested in `tests/test_campaign_live_checkpoint_contract.py`). `tests/test_campaign_combat_restart.py` proves the same rows with killed processes against an uninterrupted control:

| Scenario / Transition | Setting | Live Status | Recoverable Live `(rev, events)` | Recoverable Precombat Rev | Who May Replace Live Row |
| --- | --- | --- | --- | --- | --- |
| **Off** (`start_district_combat` → `district_action` → `restart`) | off / absent | `None` | `None` | `0` (district `precombat`) | `none` |
| **On** (`enable` → `start_district_combat` → `district_action` → `restart`) | on | `available` | `(2, 2)` | `0` | `owner_successor` |
| **Live resume + next action** (`live_resume` → `district_action`) | on | `available` | `(2, 2)` then `(3, 3)` | `0` | `owner_successor` |
| **Toggled off mid-fight** (`disable`) | off | `None` (retired) | `None` | `0` | `none` |
| **Toggled back on + next action** (`enable` → `district_action`) | on | `available` | `(3, 3)` | `0` | `owner_successor` |
| **Interrupted / failed write** (`failed_write` → `restart`) | on | `available` | previous `(2, 2)` preserved | `0` | `owner_successor` |
| **Pending choice** (`pending_decision` → `restart` → `live_resume`) | on | `available` | `(2, 2)` (prompt restored) | `0` | `owner_successor` |
| **Pending playback** (`playback` → `restart` → `live_resume` → `playback_ack`) | on | `available` | `(2, 2)` (fresh epoch) → `(3, 3)` | `0` | `owner_successor` |
| **District defeat** (`defeat` → `restart` → `default_resume` → `recover_defeat`) | on | `None` (retired) | `None` | `0` until `recover_defeat`, then `None` | `none` |
| **Combat exit** (`victory`, `withdraw`, `concede`, or `precombat_recover`) | on | `None` (retired) | `None` | `None` | `none` |
| **Regional combat on** (`start_regional_combat` → `regional_action`×2 → `restart`) | on | `available` | `(1, 3)` | launch rev (`1`) via `precombat` / default | `owner_successor` |
| **Regional combat off** (`start_regional_combat` → `regional_action` → `restart`) | off / absent | `None` | `None` | launch rev (`1`) via default resume | `none` |
| **Regional default resume + new combat** (`start_regional_combat` → `regional_action` → `restart` → `default_resume` → `start_district_combat`) | on | `available` then superseded (`available`) | `(1, 2)` until commit, then `(2, 1)` | `None` then `1` | `owner_successor` (`N -> N`), superseded on `N -> N+1` |
| **Stale checkpoint** (rolled-back build advances rev via `old_build_write`) | on | `stale` | `None` (refused) | `None` (already in `explore`) | `any_owner_commit` |
| **Incompatible build** (`build_change` after engine edit) | on | `incompatible_build` | `None` (refused) | `0` (district `precombat` still valid) | `any_owner_commit` |
| **Manual save branch** (`manual_branch`) | source unchanged; branch `None` (off) | source `available`; branch `None` | source unchanged; branch `None` | source `0`; branch independent | source `owner_successor`; branch `none` |

## 6. Strict Player API Models (`campaign_api_models.py`, AC3, `TKT-128`, `TKT-129`)

- **`ResumeRequest`** (`extra="forbid"`, `resume_path() -> "default" | "precombat" | "live_checkpoint"`):
  - `{}` or `{"recover_interrupted": false}` → `"default"` (existing behavior; interrupted district combat refuses with HTTP 409; `revision` and `checkpoint_id` forbidden).
  - `{"recover_interrupted": true}` or `{"recovery": "precombat", "revision"?: Nat}` → `"precombat"` (`checkpoint_id` forbidden; when `revision` is supplied, mismatches against `CampaignStore` reject with HTTP 409 before any join, upgrade, or recovery write).
  - `{"recovery": "live_checkpoint", "revision": Nat, "checkpoint_id": UUID}` → `"live_checkpoint"` (`recover_interrupted=True` forbidden; both `revision` and `checkpoint_id` required).
  - Re-resuming an expedition that already holds an unchanged live in-memory arena in the active session remains refused with HTTP 409 so in-memory `Continue` stays distinct from restarting or rewinding a fight. An arena another tab has moved past may be rejoined: the durable revision differs, or (regional fights keep their launch revision) the stored `checkpoint_id` was not published by this arena.
  - The live path never joins or upgrades districts and writes nothing. An explicit `"precombat"` request on a regional fight reopens the launch revision and retires the live row.
  - HTTP 409 carries the assessed `reason` for unavailable data. Internal replay codes are reported as one failed-verification message.
- **`PUT /campaigns/{instance_id}/live-combat-autosave`** takes `LiveCombatAutosaveRequest` and returns the refreshed `CampaignSummary`. It does not need the expedition to be active and does not advance its revision.
- **`LiveCombatAutosaveRequest`**: `{"enabled": StrictBool}` (`extra="forbid"`).
- **`RecoveryOption`** and **`CampaignSummary`**:
  - `CampaignSummary` adds `live_combat_autosave: bool = False` and `recovery_options: list[RecoveryOption] = []`.
  - `recovery_options(record, assessment)` lists `live_checkpoint` (`available=True` only when `status == "available"`, `rewinds_combat=False`, plus `status` and `reason`) alongside `precombat` (`available=True`, `rewinds_combat=True`) without preselecting a destructive rewind.
- **`POST /campaign-saves/{save_id}/load` (`LoadRequest`, B6):** Accepts an optional body (`{}` / `{"recovery": "default"}` or `{"recovery": "precombat"}`, `extra="forbid"`). Default load refuses superseded older-rules event-bearing saves with HTTP 400 while preserving bytes; `"precombat"` verifies `ManualSave.origin` (plus parked `regional_snapshot` aligned to `origin.revision`) and opens a fresh quiet exploration branch without modifying the original save.
- **`Summary` (`GET /campaign-saves`, B6):** Adds `can_load: bool = True`, `can_load_precombat: bool = False`, and `rules_version: int | None = None` so both browser (`CampaignManualSaves.tsx`) and Godot (`menus.gd`) display older-rules status and offer `"Load before this fight"` upfront.
- **Generated TypeScript wire types:** Regenerated via `uv run --project engine-backend --locked python scripts/export_api_types.py --write` into `map-visualizer/lib/generated-api.ts` and verified with `--check`.

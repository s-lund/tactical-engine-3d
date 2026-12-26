# B6 — Saves That Survive an Update (26 December 2026)

## Architecture Summary

Previously, `campaign_manual_saves.engine_fingerprint()` hashed every `.py` source file under `engine-backend/`. Any edit — even fixing a typo in combat log text, adjusting UI copy, updating Godot scripts, or removing `.py` source files in a packed bytecode-only build — invalidated all active mid-fight manual saves, pending-decision manual saves, and live combat checkpoints.

B6 implements a versioned rules pin + mechanical-only replay digest + upfront precombat fallback without altering SQLite `PRAGMA user_version = 2` or `CampaignRecord` `CURRENT_SCHEMA = 13`:

1. **Compiled hand-bumped combat rules version (`engine-backend/combat_rules_version.py`):**
   - `COMBAT_RULES_VERSION = 1` produces `combat_rules_fingerprint(version)` (`sha256("combat-rules-v<N>")`).
   - `campaign_manual_saves.engine_fingerprint()` returns `combat_rules_fingerprint()` with zero filesystem scanning, so it works identically in `.pyc`-only packed builds.
   - Bump `COMBAT_RULES_VERSION` only when deterministic combat or pending-decision replay semantics change (AI policy, RNG order, spell/status/movement/decision rules, or replay event schemas). Never bump for UI, copy, art, or unrelated content edits.
2. **Mechanical-only replay digests (`district-mechanical-v1`, `regional-mechanical-v1`):**
   - `mechanical_combat_snapshot_for_work` and `mechanical_regional_snapshot` hash authoritative mechanical state: all `game.units` (including unseen enemies and summons), full initiative (`order`, `counts`, `rolls`, `ties`, `surprised`), grid/terrain/visibility, turn latches, `_pending` + `_playback_queue`, `pending_decision` option IDs/targets + `_decision_data` + `_decision_queue` + `_tactical_resume`, and measured areas.
   - Excludes purely presentational fields: `Unit.effects`, `projectile_asset`, `projectile_style`, `hover_z`, `combat_log`, `combat_actions`, `PendingDecisionView.label`/`detail`/`icon`, `DecisionOption.label`, `HealingAllocation.name`, `ArcCombatContext.title`, and `playback_epoch`.
   - Backward-compatible read/verify is preserved for historical `legacy-view-v1` / `district-manual-v1` / `regional-arena-v1` rows, and quiet exploration saves remain completely unaffected.
3. **Upfront incompatibility listing + safe `precombat` fallback on manual saves:**
   - `GET /campaign-saves` exposes additive fields `can_load`, `can_load_precombat`, `rules_version`, and `unavailable_reason`.
   - `POST /campaign-saves/{save_id}/load` accepts optional `LoadRequest(recovery="default" | "precombat")`.
   - Default load (`{}` / `{"recovery": "default"}`) preserves strict HTTP `400` refusal and byte-identical SQLite preservation on older-rules or pre-B6 mid-fight saves.
   - Explicit `{"recovery": "precombat"}` verifies `ManualSave.origin` (re-aligning any parked `regional_snapshot` to `origin.revision`), forks a fresh quiet exploration branch with notice `"Loaded from before this fight. The original save was preserved."`, and leaves the original manual save untouched.
   - Wired identically in both Browser (`map-visualizer/components/CampaignManualSaves.tsx`, `lib/generated-api.ts`) and Godot (`game-godot/scripts/menus.gd`).
4. **Frozen replay guardrail in verification (`scripts/check_combat_rules_replay.py`):**
   - 5 frozen v1 SQLite bundles under `engine-backend/tests/fixtures/combat_rules_v1/` (`district_deployment`, `district_combat_decision`, `district_combat_movement`, `pending_exploration_check`, `regional_combat`) recorded via `engine-backend/tests/fixtures/record_combat_rules_fixtures.py`.
   - Wired into `scripts/verify.py` (`contracts` scope) so any unbumped mechanical drift fails verification immediately.

## Defects Caught & Closed During Implementation

1. **Migrated `_manual_origin` on legacy `precombat` branch loads (`campaign_manual_saves.py`):**
   - Auditing `load_branch(..., recovery="precombat")` caught that `origin = save.origin.model_copy(deep=True)` would leave an unmigrated pre-schema-13 `origin` on `session._manual_origin` if the player saved again immediately after branching from a legacy pre-B6 combat save. Fixed to bind `origin = record.model_copy(deep=True)` whenever `recovery == "precombat"` or `branch_events` is empty, and added an immediate resave + reload regression assertion in `tests/test_b6_save_update_survival.py::test_legacy_pre_b6_mismatched_combat_fixture_offers_precombat_fallback_and_preserves_bytes`.
2. **GDScript `bool(null)` runtime error in `game-godot/tests/menus.gd` (`_old`):**
   - Extending `--old` in `game-godot/tests/menus.gd` to test Blackmarsh manual saves alongside standalone saves initially wrote `bool(s.get("unavailable_reason"))`, which throws `Invalid call. Nonexistent 'bool' constructor.` in Godot 4.7.2 when the JSON field is `null`. Fixed with explicit ternary truthiness and verified live against a real server.
3. **Playwright test-harness timing & multi-tab combat lock (`browser_07`):**
   - Visual inspection of every PNG caught `browser_07` initially matching `"Lighthouse landing"` from the Load Game card's own metadata before the restored exploration view mounted, and switching between two active combat expeditions in the same tab hitting the intended HTTP 409 combat-switch guard (`campaign_api.py:61`). Fixed to use fresh browser tabs per combat expedition and wait for the mounted exploration `Commissions` control, then re-ran and re-inspected all screenshots.

## Verification Scope

- **B6 unit/integration/subprocess suite (`tests/test_b6_save_update_survival.py`):** `7/7` PASS — zero-`.py` `.pyc` bytecode-only subprocess, hidden-enemy + queue mechanical digest sensitivity, cosmetic-edit fresh subprocess survival (district manual, district live, regional live), `COMBAT_RULES_VERSION` bump upfront listing + HTTP 400 refusal + `precombat` fallback, legacy pre-B6 `mismatched_engine_combat` fixture `precombat` fallback + immediate resave + byte preservation, unbumped mechanical drift fail-closed (HTTP 400 manual / HTTP 409 live), and `scripts/check_combat_rules_replay.py` (`5/5` frozen v1 cases).
- **Targeted existing save/checkpoint/migration/restart/harness suites:** `313/313` PASS across 18 test files (`188/188` core save/live-checkpoint/upgrade suites, `74/74` `test_suite_targeting.py` + `test_qa_and_verify_harness.py` + `test_campaign_combat_restart.py`, `44/44` `test_campaign_arc_migration.py` + `test_bm29_object_round_integrated_api.py`, `7/7` B6 suite).
- **Full repository `scripts/verify.py`:**
  - All non-backend scopes PASSED: `Combat rules replay fixtures` (`5/5`), `17/17` freezes (`127` files), `2,064/2,064` image decodes, asset validation/sync/directional presentation, reviewed text assets, OpenAPI ↔ `generated-api.ts` parity, strict TypeScript, 0-warning ESLint, `21/21` frontend `lib/*.test.ts` suites, and project/legal invariants.
  - Backend pytest (`443` files, `16` workers): `7,687` passed, `3` skipped, `1` unrelated failure in untracked `tests/test_campaign_l1_to_l12_continuity_replay.py::test_full_earned_l1_to_l12_multi_arc_continuity_replay` (`action.bmu.chart_study` `IntentError: action_unavailable`, belonging to separate uncommitted workspace work).
- **Godot parity & real visible-window playtest:**
  - `WAYS=2 node game-godot/tests/same_campaign.mjs <Godot 4.7.2> 15`: `compared: buttons 2661, states 22, texts 6595, saves 164; all the same` (covering `save-older-fight` with `can_load_precombat: true` across normal, busy, error, and active states).
  - Real visible Vulkan window (`res://tests/menus.tscn -- --old <seeded_data> --size 1366x768`): inspected `01_old_saves.jpg` (`read_file`) and verified real server round-trips for `"Load before this fight"` (`loc.bm.landing, explore, "Loaded from before this fight. The original save was preserved."`), current v1 combat load (`loc.bm.landing, combat`), and quiet load (`loc.bm.landing, explore`).
- **Browser Playwright isolated live playtest (`:3098`/`:8098`, disposable `ENGINE_DATA_DIR`):**
  - Inspected all `7/7` captured PNGs (`1366×768` & `1920×1080` Load Game screens, `"Load before this fight"` quiet exploration + notice, preserved original older-rules save, v1 mid-fight manual save restore + `Alert: Initiative Swap` + AI Dash turns + `End Turn`, v1 live checkpoint `"Resume saved fight"`, and incompatible older-rules live checkpoint `"Restore precombat checkpoint"`): `0` console errors, `0` page errors, `0` unexpected HTTP ≥400 responses, `0` horizontal overflow.
- **Not run:** Hosted GitHub Actions (prohibited until 2027-01-01 per user rule) and full packed Windows installer export (`game-godot/tools/pack.py`, unchanged per approved scope; `.pyc`-only behavior verified directly via `test_rules_version_fingerprint_works_in_bytecode_only_environment`).

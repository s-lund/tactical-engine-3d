# Blackmarsh — Southern Frontier & Swamp Monolith Integration Learnings (27 December 2026)

Delivery notes and non-trivial root causes solved while implementing **Blackmarsh — Southern Frontier & Swamp Monolith (L6–10, 6 Hexes: `1518`, `1217`, `1306`, `1014`, `1609`, `1709`)** and its 30 bespoke 2D assets.

## 1. Per-Arc Lazy K3 Seeding Must Never Mix `BLACKMARSH_ALL_CLOCKS` Without `BLACKMARSH_ALL_LARGE_FORCES`

- **Symptom:** Adding `BLACKMARSH_SOUTHERN_FRONTIER_CLOCKS` and `BLACKMARSH_SOUTHERN_FRONTIER_LARGE_FORCES` into `BLACKMARSH_ALL_CLOCKS` / `BLACKMARSH_ALL_LARGE_FORCES` caused `CampaignConflict: k3_southern_frontier_large_forces_incomplete` whenever an expedition entered **Western Wilds** after another region had already populated `k3_travel.clocks`.
- **Root cause:** `campaign_arcs_western_wilds.py:_merged_western_wilds_ledgers` iterated `BLACKMARSH_ALL_CLOCKS.items()` in its non-empty `else:` branch while only adding `WESTERN_WILDS_LARGE_FORCES`, injecting Southern Frontier clocks without their paired large forces. `_validate_campaign_k3_group_completeness` then correctly failed closed.
- **Fix:** Narrowed the non-empty `else:` branch in `campaign_arcs_western_wilds.py` to seed only `WESTERN_WILDS_K3_CLOCKS` alongside `WESTERN_WILDS_LARGE_FORCES`. Each arc's non-empty merge branch now adds strictly its own K3 clock + large-force pair, preserving complete group invariants across all 9 regional arcs.

## 2. Preserving `work.state` Object & Interned String Identity Under `GraphStorageGuard`

- **Symptom:** Full `scripts/verify.py` surfaced `ValueError: support_actions_projection_observation_changed` and `quiet_revival_actual_pending_and_spatial_owners_required` across 10 botanical/quiet-revival test files (`bm28`/`bm29`/`botanical_polish`).
- **Root cause:** An uncommitted edit in `adventure/campaign.py` (`create_with_region` and `_before_publish`) replaced `work.state` in-memory with `record.snapshot.state.model_copy(deep=True)` after `CampaignStore._validated(record)` (`model_validate_json`). That broke two strict invariants simultaneously:
  1. Quiet-scene revival owners check `work.state` identity directly.
  2. `model_validate_json` created fresh non-interned string instances (e.g. `Equipped.weapon == 'greatsword'`), which later compared `is not` when read-only projection touched interned Python literals, triggering `GraphStorageGuard.unchanged() == False`.
- **Fix:** Kept `record = CampaignStore._validated(record)` so `self._record` stays JSON-canonical with `self._store.get(...)`, and normalized any `int` `movement_max` / `movement_remaining` fields in-place to `float` on `work.state.party.units.values()` without replacing `work.state` or string object identities. All `121/121` manual-save and botanical/quiet-revival tests passed cleanly.

## 3. Clean Player-Facing Copy Across All 17 Regional Arc Slices (B3 Audit)

- **Symptom:** `test_b3_region_services_and_names.py` flagged raw 4-digit hex numbers (`1309`, `1518`, `1217`, `1306`, `1014`, `1609`, `1709`), planning jargon (`Slice 1`, `Slice 2`, `CR 5`, `Live 3D`), and `1 hexes` (for the 1-hex `1609 ↔ 1709` estuary crossing) inside projected option subtitles, button details, and travel leg labels.
- **Fix:** Stripped all raw hex numbers and meta labels from player-facing copy in `campaign_packages.py`, `campaign_arcs_southern_frontier.py`, and `adventure/southern_frontier_operations.py`, and pluralized `"1 hex"` vs `"{n} hexes"`.

## 4. Quadruped & Wide-Weapon Cell Geometry (`check_sheet.py` + `--void-seeds`)

- **Findings:**
  - Wide quadruped silhouettes (`chimera` wings + tail) hit `FRAME_SIZE - 4 = 252` width at `--target-height 210`, clamping `_foot_aligned_paste` off `foot_x = 128.0`. Building & checking `chimera` and `shelleater_chief` at `--target-height 168` (matching `kobold_warrior`) eliminated width clamping and passed `check_sheet.py` across all 4 poses.
  - Wide split-stride combat poses (`hill_giant` attack/hit, `weretiger` defend NW/NE, `shelleater_chief` attack W/NE) place only one foot inside the bottom 8px `foot_contact_x` band, pushing the torso off-center. Regenerating compact level-foot stances and running reviewed enclosed-void cleanup (`--void-seeds` for gaps enclosed by spear shafts, slung bowstrings, and folded wings) brought all **16/16** sheets to `check_sheet.py` PASS with zero enclosed black patches over battle tiles.
- **Dual-arc upgrade:** Rebinding `chimera`'s `IDLE` and `POSES` entries in `assets_index.json` off `griffon` onto `sprites/enemies/chimera/` (`query: "v=2"`) automatically upgraded both `1014` Chimera Nesting Island (Southern Frontier) and `1309` The Mountain That Fell (Dragon Mountain) without duplicating files.

## 5. Verification Scope

- **Full local `scripts/verify.py`:** `7,732 passed, 3 POSIX skipped, 0 failed` across `456` backend test files, `17/17` freeze checks, `5/5` `combat_rules_v1` replay fixtures, `177` demo aliases / `60` named cases, reviewed text assets, `assets_index.json` sync & validation, OpenAPI TypeScript schema sync, `139` C2 spells, project/legal invariants, strict TypeScript, zero-warning ESLint, all `22` frontend assertion suites, and production Next.js build.
- **Live isolated Playwright QA (`scripts/qa_southern_frontier_live.py`, `:3096`/`:8096` + disposable `ENGINE_DATA_DIR`):** `37/37` PNGs captured and visually inspected via `read_file` (`0` console errors, `0` HTTP errors, `0` broken images, `0` layout overflows), covering all 4 bespoke `?check=<kind>` 4-pose demos (`hill_giant`, `weretiger`, upgraded `chimera`, `shelleater_chief`), all 6 Southern Frontier hexes, live 3D battles with real status icons (`Giant Bane Footing`, `Fire Ward`, `Silver Moon Edge`), the live 28-day Lunar Calendar daylight → Full-Moon monolith scene swap, K1/K3 dossier tabs, `page.reload()` SQLite persistence at `1280×720`, and the sealed `200,000 XP` / `3 Shared Viz` final chronicle.

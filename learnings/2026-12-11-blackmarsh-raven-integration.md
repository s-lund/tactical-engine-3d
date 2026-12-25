# Learning: Blackmarsh Raven Pressure & Resistance Integration, Hydra 3×3 Art & Live Playtest

Date: 2026-12-11  
Scope: Blackmarsh — Raven Pressure & Resistance (L6–10, Slice 1 + Slice 2: `1602`, `1905`, `1701`, `1911`, `2109`, `2207`, `2306`, `1807`), live SRD 5.2 Hydra & Fire Gear combat wiring, Schema-13 K1/K3 & `campaign_arcs.py` integration, native Huge `3×3` Hydra 4-pose sprites + bespoke Raven paintings, and isolated Playwright visual/playtest verification on `:8097`/`:3097`.

All rules mechanics cited below follow `rules/SRD_CC_v5.2.pdf` exclusively (see `NOTICE`).

## Non-Trivial Root Causes Caught & Fixed

### 1. Hydra Multiple Heads & Turn-Start/Damage-Window Mechanics (`srd/creatures_raven.py`, `game.py`, `game_monsters.py`, `srd/abilities.py`, `srd/opportunity.py`, `ai.py`)
- **Mechanics grounded in SRD 5.2 (`Hydra`, p. 297):** Huge (`3×3`) Monstrosity, `10 ft` reach, `5` starting heads, severing 1 head when taking `25+` damage on a single turn, regrowing `2` heads (`+20 HP`) at start of turn per head that died since its last turn unless suppressed by Fire damage since last turn, dying if HP drops to `0` OR living heads drop to `0`, and `Reactive Heads` granting `living_heads - 1` extra Opportunity Attack reactions per round.
- **Root cause for Huge `3×3` distance/chase:** Existing `_in_range`, `leaves_reach`, and AI `chase_unit` helpers treated units as `1×1` points when computing foot-to-target distance, causing a `3×3` Hydra on `(7, 7)` or an attacker approaching its northern/eastern squares to misread `5–10 ft` melee reach. Updated `_in_range`, `leaves_reach`, and `chase_unit` to compute minimum Chebyshev distance over `unit.occupied_cells()`, enabling exact Huge `3×3` targeting, `10 ft` reach OAs, and AI movement without shrinking footprint.

### 2. Sandboxed `CharacterRecord.stash(max_length=4)` vs Bulk Wessex Fire Gear (`campaign_arcs.py`)
- **Symptom:** Purchasing Wessex Fire bundles (`oil_bundle_10`, `torch_bundle_10`, `alchemists_fire`, `potion_of_healing`) directly into a hero's personal `CharacterRecord.stash` would overflow `max_length=4`.
- **Fix:** Stored party-level expedition requisition counts in `StoredArcRecord.raven_shared_consumables` and projected them directly into `ConsumableStock(shared_bag, records)` inside `_build_arc_arena` (plus automatic carried torch lighting when `shared_bag["item.torch"] > 0` and a hero lacks carried light), reconciling remaining charges cleanly back into `StoredArcRecord` upon combat settlement or retreat.

### 3. `place_hydra_demo` Grid Collision in Sandbox & Multi-Loop `void_seeds.json` (`game_demos.py`, `assets/sprites/enemies/hydra/`)
- **Symptom 1 (`?check=hydra`):** Inspected `hydra_checkB_idle_yaw0.png` and discovered the first sandbox render lacked the Hydra entirely because the 7 hardcoded offsets around `mage-1` (`7, 12`) intersected sandbox rocks, the central oak tree, or allied party members. Replaced with a Manhattan-distance sorted scan across all walkable `3×3` clearings, placing `hydra-1` cleanly on `(7, 7)` directly in front of the party.
- **Symptom 2 (Trapped interior black voids):** Five curling serpent necks and arched tails enclosed opaque `#000000` islands unreachable from image borders (`build_sheet.py` only flood-fills border-connected black). Filtered 4-connected interior components `max(r, g, b) <= 8` (`>= 400 px` to never puncture deep scale crevices or eye sockets) into `assets/sprites/enemies/hydra/void_seeds.json`, rebuilt all 4 pose sheets, and verified crisp checkerboard alpha on every contact sheet and raw frame.

### 4. Windows Junction Drive-Letter Casing Crash in Next.js QA (`OuterLayoutRouter invariant`)
- **Symptom:** Running `scripts/qa.py` inside a `git worktree` whose `map-visualizer/node_modules` Windows NTFS junction target used lowercase `c:\...` while Python `Path.resolve()` used uppercase `C:\...` caused Webpack to bundle two distinct copies of Next.js internals, raising `Uncaught Error: invariant expected layout router to be mounted` on hydration.
- **Fix:** Aligned the worktree junction target cleanly to uppercase `C:\Users\big10\projects\tactical-engine\map-visualizer\node_modules`, clearing every duplicate-module warning and runtime hydration error.

### 5. Deployment + `Alert: Initiative Swap` Decision Drainage Before Settlement & Playwright Actions (`test_raven_integrated_api_and_combat.py`, `raven_playwright_qa.py`)
- **Symptom:** `resolved(game)` (`adventure/district_combat.py`) requires `not game.deployment_pending`, `game.pending_decision is None`, and `game._pending is None`. Newly started `_arc_combat` fights enter deployment first and then surface `hero-rogue`'s **Alert: Initiative Swap** decision, during whose brief POST transition React temporarily disables `Skip`. Waiting for `canvas[data-playback="idle"]` and button `is_enabled()` resolved decision drainage cleanly without hangs or detached-DOM errors.

### 6. Shared K3 Clock Validation Across Borders + Raven (`k3_travel.py`, `campaign_state.py`, `borders_operations.py`, `legacy_operations.py`, `district_services.py`, `district_w4.py`)
- **Fix:** Unified all `k3_travel` clock schema checks onto `BLACKMARSH_ALL_CLOCKS = {**BLACKMARSH_BORDERS_CLOCKS, **BLACKMARSH_RAVEN_CLOCKS}` so shared `State9` campaigns seamlessly store and advance `clock.bmr.hydra_drive` alongside Borders clocks without bumping `CURRENT_SCHEMA = 13`.

### 7. Reconciling `test_bm29_shared_hooks.py` With Commit `5800427c`'s Generalization of `can_attack_target`
- **Symptom:** Running the full 315-file backend pytest suite via `scripts/verify.py` surfaced 2 failures in `engine-backend/tests/test_bm29_shared_hooks.py::test_native_attack_range_uses_complete_footprints_and_printed_reach[False/True]`.
- **Root cause:** Master commit `5800427c` generalized `combat.can_attack_target(..., botanical_context=None)` so all multi-cell footprints (`footprint_w > 1 or footprint_h > 1`) and `range_feet > 5` melee attacks use `occupied_cells()` and printed `reach_steps` even outside Botanical arenas, leaving `test_bm29_shared_hooks.py`'s older W4 negative assertion (`assert not can_attack_target(*args)`) out of date.
- **Fix:** Updated `test_bm29_shared_hooks.py` to assert parity between measured (`botanical_context`) and flat `can_attack_target` footprint/reach checks (`True` in reach, `False` once out of reach).

### 8. Compact Level-Boot Stances for `_foot_aligned_paste` in `2×2` Combat Strike Quads
- **Symptom:** Initial `autarch_elana` `attack` quad pass used deep asymmetrical forward lunges where one boot sat noticeably lower on the Y-axis than the rear boot, causing `build_sheet.py`'s `_foot_aligned_paste()` to anchor ONLY the single lowest-Y boot to `x=128`, pushing the overall body off-center (`center x = 174..175`, failing `check_sheet.py`) and clipping the extended sword tip at `2_W` (`raw_x = 0`).
- **Fix:** Regenerated compact combat strike quads keeping both boots planted at roughly equal horizontal foot-plane Y (expressing the strike through forward torso twist, bent knees, and steep downward sword cleave inside silhouette width), passing `check_sheet.py` cleanly (`PASS`). Remaining `defend`/`hit` poses for `autarch_elana` paused on HTTP 429 and stay cleanly isolated under `assets/sprites/enemies/autarch_elana/proposed-bindings.json` until quota resets.

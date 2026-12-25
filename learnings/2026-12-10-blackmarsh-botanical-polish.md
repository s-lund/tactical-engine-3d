# Blackmarsh Botanical Dwellings (`0814`) polish: bugs, visual fixes, and measured-room latency

Date: 2026-12-10  
Rules baseline: `rules/SRD_CC_v5.2.pdf` (attribution in `NOTICE`):
- Spell Descriptions → Revivify (p. 159)
- Rules Glossary → Dead (p. 365), Death Saving Throws / Damage at 0 Hit Points (p. 28), Vision and Light (pp. 19–20)
- Monsters → Giant Spider (p. 342), Awakened Tree (p. 262)

## Non-obvious bugs & root causes found during testing and live playtesting

1. **Dark measured-room quiet `Revivify` clobbered `unlit_cells` (`engine-backend/game_status.py`)**
   - *Symptom:* Offering `Revivify` in a quiet measured room (`loc.bmb.herbarium`) failed with `quiet_revival_genuine_offer_birth_required`.
   - *Root cause:* `_refresh_area_projection()` ran on the revival projection game and recalculated/overwrote `unlit_cells` during the quiet revival birth/frame handshake, violating the strict quiet-revival birth frame comparison.
   - *Fix:* Guarded `_refresh_area_projection()` to return early whenever `_quiet_revival_birth` or `_quiet_revival_frame` is active on the game, and hoisted `local_source_areas(self)` and `self._web_areas()` outside the per-unit loop. Verified by `test_botanical_polish.py` and `test_bm28_revivify_quiet_scene.py`.

2. **Non-measured post-combat quiet `Revivify` falsely failed touch reach (`engine-backend/game_c5_revivify.py`)**
   - *Symptom (caught in live Playwright Reserve Annex playtest):* After defeating the Reserve Annex guardians with Shade dead (1 round old) and returning to exploration at `loc.bmb.annex`, `Supplies & rest` enabled `Revivify — Dawn offers Shade a return to life`, but clicking it failed with HTTP 400 `"No eligible recently dead body is within touch reach."`
   - *Root cause:* After non-measured combat ends, `district_combat.collect_aftermath()` persists heroes via `durable_copy()`, which resets every hero's `Unit.position` to `Vec3(0, 0, 0)`. Non-measured `quiet_revivify()` copied those `(0, 0, 0)` positions into `services._simulation()` and called `_has_path()` → `los.has_los((0, 0), (0, 0), set())`, which unconditionally returns `False` for `origin == target`. Prior unit tests missed this because synthetic party fixtures manually placed heroes on distinct coordinates `(5, 5)` and `(6, 5)`.
   - *Fix:* In `_revivify_target_reason()` (`engine-backend/game_c5_revivify.py`), after measured-scene and botanical/flight touch checks run and `distance(caster, target) <= 1` passes, same-cell `(x, y)` pairs check `cover_between(...) != 'total'` directly instead of calling `los.has_los(p, p, ...)`. Added `test_non_measured_post_combat_same_cell_quiet_revivify` in `engine-backend/tests/test_botanical_polish.py` and re-verified live in Playwright.

3. **Stale `Room map` panel reopening after noise-triggered Herbarium combat ended (`map-visualizer/app/page.tsx`, `map-visualizer/lib/campaign.ts`)**
   - *Symptom (caught in live Playwright Herbarium playtest):* Striking the locked Herbarium cabinet from `Room map` triggered the Giant Spider noise encounter; after defeating both spiders and returning to exploration, `page.tsx` kept the pre-combat `roomMap` React state set, dumping the player back onto a `Loading destinations…` `Room map` screen instead of `CampaignHUD`.
   - *Root cause:* `applyCampaign()` updated campaign state without clearing `roomMap` when transitioning into `combat` or out of `explore`.
   - *Fix:* Added `nextRoomMapSelection(current, next)` in `map-visualizer/lib/campaign.ts` and wired it into `applyCampaign()` in `map-visualizer/app/page.tsx` so leaving `explore` clears `roomMap` cleanly, with regression assertions in `map-visualizer/lib/campaign-api.test.ts`. Verified live in the subsequent Herbarium playtest.

4. **Frontend API timeout omissions on quiet movement & manual save loads (`map-visualizer/lib/api.ts`)**
   - *Symptom:* Measured-room `GET /campaigns/{id}/quiet-movement`, `POST /campaigns/{id}/resume`, `POST /campaigns/{id}/saves`, and `POST /campaign-saves/{id}/load` fell back to the default `15_000 ms` `fetchJson` timeout instead of `CAMPAIGN_ACTION_TIMEOUT_MS`, aborting legitimately slow measured-room calls under software WebGL.
   - *Fix:* Passed `CAMPAIGN_ACTION_TIMEOUT_MS` (raised from `60_000` to `120_000` ms) to all campaign lifecycle/quiet-movement/manual-save API helpers in `map-visualizer/lib/api.ts`, with unit assertions in `map-visualizer/lib/campaign-api.test.ts`.

5. **Measured Herbarium / Botanical combat turn latency (`game_botanical_scene_runtime.py`, `game_botanical_scene_elapsed.py`, `game_botanical_support_actions.py`, `game_c5_revivify_inventory_delta.py`, `adventure/botanical_scene_positions.py`, `adventure/botanical_scene_declarations.py`, `game_visibility.py`)**
   - *Symptoms:* Herbarium Giant Spider turns exceeded 60s (and post-`MonsterWeb` chase turns took 92.5s), causing HTTP timeouts during live playtesting.
   - *Root causes & fixes (all custody, source, and replay invariants preserved):*
     - `game_botanical_scene_elapsed.py:_identity(source=False)` still called `_owner(game, self.program, self.state)` which re-hashed `source_fingerprints()` on every inner storage-guarded fog read. Added `check_source=True` to `_owner()` in `game_botanical_scene_runtime.py` and forwarded `check_source=check_source` when `source=False` (full boundary checks remain fresh at entry and exit). Dropped normal Herbarium spider turns from >60s to 6–21s.
     - `_botanical_opportunity_hits`, `_botanical_chase`, and `_split_web_moves` in `game_botanical_support_actions.py` evaluated 154 candidate cells without entering `_actual_frame_observation(...)`, triggering 395 full `_fresh_actual_frame` + `validate_measured_native_records` passes per AI turn. Wrapping all three in `_actual_frame_observation(...)` collapsed 395 calls to 2 boundary calls and cut post-`MonsterWeb` chase latency from **92.5s → 36.9s**.
     - Streaming `hashlib.sha256()` directly in `game_c5_revivify_inventory_delta.py:_replay_fingerprint` (preserving exact traversal, memo reference IDs, `bool`/`int` distinction, `BaseModel` storage guards, and `Work` exclusion) reduced per-call `Program` pin cost from 187 ms → 141 ms; removed a redundant `type(encounter).model_validate(encounter.model_dump())` in `adventure/botanical_scene_positions.py`.
   - *Remaining measured-combat replay observation:* Profiling a 105-event, 11-round Reserve Annex mid-combat manual save (`Post-Revivify 0814`) showed `load_branch` replays deterministically with an exact SHA-256 digest match (`647.1s` in Python, ~5.5–6.2s per measured combat event because `_targeting_lists` calls `_fresh_context_fog_ray_tests` → `_program_pin(program)` repeatedly per `to_state()`). That makes long mid-combat measured-room manual saves exceed the browser's 120s HTTP timeout even though settled exploration manual saves and autosave `Resume` reload in `<2s`. Recorded here for any future measured-room `Program`-pinning optimization work.

6. **Sprite & art polish observations**
   - *Spider `downed` leg silhouette:* Initial curled-upright spider frames read too close to a crouching idle spider on the 256×256 tile; switching to a distinct **belly-up collapsed** silhouette with explicit `downed_void_seeds.json` alpha cleanup made defeated spiders immediately legible beside living spiders on the Herbarium grid.
   - *Large-board camera zoom (`BattleScene` vs `qa_canvas.py`):* On 20×20 Awakened Tree arenas (`Glasshouse`, `Root Court`, `Reserve Annex`), `BattleScene` intentionally scales orthographic `data-zoom` below `data-default-zoom` to preserve vertical sprite clearance for 15-ft trees across all four Q/E camera yaws (confirming the BM33 camera fix holds across both standing and `downed` 3×3 tree poses).
   - *Presentation-only supplemental art:* Extending `campaign_presentation_botanical.py` to merge `supplemental_assets` alongside `assets` and `maps` allowed adding `loc.bmb.fork` (unrepaired + repaired) and `loc.bmb.east_walk` paintings plus binding `loc.bmb.annex`'s map thumbnail while keeping `botanical-authored-v1/candidate.yaml` and the `blackmarsh_botanical@1` fingerprint byte-identical.

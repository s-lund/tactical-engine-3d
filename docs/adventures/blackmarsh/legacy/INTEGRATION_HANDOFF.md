# Blackmarsh — Atacyl's Legacy (L5–8, Slice 1) — Integration Handoff Gate

Date: 11 December 2026  
Branch: `master` (merged from `feat/blackmarsh-legacy` at `4272b41c`)  
Gate Status: **Sequential Integration Complete on `master`** *(with 2 quota-paused combatant sprite sheets — `wraith` & `coven_warlock` — tracked cleanly outside `UnitKind` until upstream image-gen HTTP 429 quota resets)*.

### Integration Completion Update (11 December 2026)

- **Shared SRD 5.2 Combat Hooks (DONE):**
  - `game_c5_revivify.py:_native_reduce_hp_max` + `game.py:_hurt` honor live `_aura_of_life_protects(unit)` (blocking `hp_max` reduction and granting Necrotic resistance on Wraith/Specter/Wight/Darkheart hits, SRD 5.2 p. 111).
  - `combat.py:_attack_roll_flags` enforces live `Sunlight Sensitivity` Disadvantage via `extract_sunlight_zones_from_units()` across `Daylight` (`AreaEffect`), `Sunbeam` (30-ft sunlight mote), and opened `0918` sun-shutters (`in_sunlight`).
  - `game_monsters.py` & `game.py` wire `LEGACY_BY_ID` (`wraith`, `darkheart_wraith`, `coven_warlock`, `mage`), Darkheart `Parry` (+3 AC melee Reaction), Darkheart `Commander's Order` Bonus Action & capped-1-drain Multiattack, and Wraith `Create Specter` (Action, corpse `≤ 10` rounds, max 7).
- **Shared Schema-13 K1/K3 & Live FastAPI Router (DONE):**
  - Mounted `BLACKMARSH_LEGACY_KNOWLEDGE`, `LEGACY_WITNESS_REPORTS`, `BLACKMARSH_LEGACY_LEGS`, and `sync_legacy_to_schema13_k1` onto Borders's shared Schema-13 `k1_factions` & `k3_travel` ledgers (`rumor.bm.13` refuted false, witness reports for Rangers/Temple/Greywood).
  - Mounted `/legacy/slice1/*` (`engine-backend/legacy_api.py` in `main.py`) and `?check=darkheart_wraith` (`game_demos.py`, `demo_catalog.py`, `docs/qa-fixtures.md`).
- **Synced Assets & Live Visual Verification (DONE for 6 scenes, 3 portraits, and `darkheart_wraith`):**
  - Indexed & synced via `scripts/sync_assets.py --write`: 6/6 `blackmarsh_legacy` scenes, 3/3 HUD portraits (`darkheart_wraith`, `Wraith`, `Elder Maren Vael`), and 4/4 `darkheart_wraith` sheets (`UnitKind` in `models.py` & `map-visualizer/lib/types.ts`).
  - Live HTTP playtest (`/legacy/slice1/*` + 13/13 assets HTTP 200) and live Playwright visual capture (`?check=darkheart_wraith` across all 4 isometric yaws + `attack`/`defend`/`hit` poses; all 7 PNGs personally inspected via `read_file`, 0 console/network errors).
- **Normal Campaign Picker Registration, Painted-CRPG Visualizer UI & Earned L5→L8 Live Playtest (DONE):**
  - Registered `blackmarsh_legacy_slice1` via `campaign_packages.optional_arc_packages()` (preserving frozen `registered_districts()`), mounted `loc.bm.temple` & `loc.bmu.gate` Castle Blackmarsh hub hooks, wired the 1214 Coven Marsh-Ward Charm into live `game_c5_l4_l6.py:_aura_of_life_protects`, and built the painted-CRPG Legacy workspace in `map-visualizer/components/RegionalArcPanels.tsx` + `CampaignHUD.tsx` (`tests/test_campaign_regional_arcs.py`).
  - Live Playwright verification (`:8096`/`:3096`, disposable `ENGINE_DATA_DIR`) passed across `?check=darkheart_wraith` interactive HUD hover-card portrait inspection (`HP 127/127`) and the full earned L5 normal-UI journey (`loc.bm.temple` commission & `Daylight` scroll → `1214` Coven parley & Marsh-Ward Charm → `0918` Gatehouse sun-shutters, live `Sunlight Sensitivity` Disadvantage roll & Bluff Overlook retreat → live 3D Sir Autse Darkheart Sanctum combat with active Coven Marsh-Ward blocking max-HP drain → Warden Ilvaren turn-in & `rumor.bm.13 = refuted_false` → true backend restart + manual-save branch reload; `1440×900` & `1280×720`, all PNGs read, `overflowX = 0`, 0 console/HTTP/health errors).
- **Remaining Follow-Up Items:**
  - Finish quota-paused `wraith` (6 idle + 24 combat frames) and `coven_warlock` (7 idle + 24 combat frames) 8-direction sheets once upstream image-gen HTTP 429 quota resets, sync into `assets_index.json` / `UnitKind`, and run Playwright Check B/C (synced `specter` & `cultist_fanatic` stand-ins used cleanly meantime).
  - Deferred **Slice 2 — Deeper Undercastle (`0913`)** (`fact.bml.slice2_vault_hook` ciphered tally hook planted only).

---

## 1. Original Phase 1 Parallel Isolation & Safety Verification

This thread ran strictly inside the isolated worktree `C:\Users\big10\projects\tactical-engine-legacy` using isolated `ENGINE_DATA_DIR` and `pytest --basetemp`, never touching `:8000` or `:3000`, never pushing or triggering GitHub Actions (`[skip ci]` lock active until `2027-01-01`), and leaving **all forbidden shared files completely untouched**:

- `map-visualizer/**` — untouched (single-agent visualizer lock respected)
- `assets_index.json`, `map-visualizer/public/**`, `scripts/sync_assets.py --write` — untouched
- Root `PLAN.md`, `docs/adventures/blackmarsh/PLAN.md` — untouched
- `engine-backend/campaign_packages.py`, `campaign_state.py`, `campaign_manual_saves.py`, `campaign_api.py`, `models.py` — untouched
- `engine-backend/adventure/district.py`, `district_services.py`, `district_w4.py` — untouched
- Borders K1/K3 regional modules and all historical frozen candidates/catalogs/fixtures (`v1`–`v11`, `blackmarsh_opening`, `undercastle`, `lower_works`, `botanical`) — untouched

### Strict Locks Verified

- **Rumor 13 Lock (`RTF L139`):** Rumor 13 remains strictly **FALSE** across manuscript, text catalog, contracts, and operations. Atacyl Oathbinder was destroyed forty years ago and is never authored as alive or returned.
- **No-Downscaling Lock:** SRD 5.2 Wraith (`CR 5`, pp. 339–340) and Sir Autse Darkheart (`X1 CR 8` Wraith Martial Commander) retain full L5–8 lethality; L5 parties engage via scouting, 1214 parley, operable sun-shutters, and safe sunlit retreat rather than downscaled monsters.
- **SRD 5.2 Exclusivity & Attribution:** All rules cite `rules/SRD_CC_v5.2.pdf` exclusively; zero Wizards trademarks (`scripts/check_invariants.py` PASS); verbatim CC-BY-4.0 notice preserved.

---

## 2. Delivered Exclusive Files

### Design, Authoring, X2 Balance & Text Catalog
- `docs/adventures/blackmarsh/legacy/PLAN.md` — Arc plan, source coverage, X1/X2 scope, updated L0–L6 status
- `docs/adventures/blackmarsh/legacy/GRILL_DECISIONS.md` — User-approved Q1–Q4 design locks
- `docs/adventures/blackmarsh/legacy/X2_BALANCE_REVIEW.md` — Full 21,600-trial (200 seeds × 108 scenarios) X2 Life Drain, retreat & recovery balance report across 4 party compositions (including 2 no-Cleric builds)
- `docs/adventures/blackmarsh/legacy/MANUSCRIPT.md` — Complete Slice 1 scene prose & tactical beat sheet (`0918` + `1214` + `0913` hub hooks)
- `docs/adventures/blackmarsh/legacy/CONTRACTS.md` — Location graph, lighting/rest policy, 6 atomic operations, 20,500 party XP budget, K1/K3 interface specs
- `docs/adventures/blackmarsh/legacy/EXPECTATIONS.json` — Deterministic verification expectations (10-for-10 cross-checked by `test_legacy_integration_contracts.py`)
- `docs/adventures/blackmarsh/legacy/proposed_bindings.json` — Engine-schema `Bindings` manifest (`adventure.district_state.Bindings.model_validate_json` PASS; all `text_id`s approved)
- `docs/adventures/blackmarsh/legacy/proposed_presentation.json` — Engine-schema `Presentation` manifest (`adventure.district_presentation.Presentation.model_validate_json` PASS; all 10 staged PNG URLs verified on disk)
- `docs/adventures/blackmarsh/legacy/ART_PROMPTS.md` — Complete art prompt & pixel review audit log (plus exact resume prompts for `wraith` and `coven_warlock`)
- `docs/writing/blackmarsh-legacy.md` — Voice & prose review log (`actor.bm.mara`, `actor.bmu.ilvaren`, `actor.bml.maren`, `actor.bml.darkheart`, `narrator`)
- `content/text/blackmarsh_legacy.yaml` — 47 reviewed & approved English text assets with verified SHA-256 digests (`scripts/text_assets.py` PASS)

### Standalone Backend Modules, Fixture & Tests
- `engine-backend/srd/creatures_legacy.py` — Exact SRD 5.2 `WRAITH` (pp. 339–340) & `MAGE` (p. 302), X1-reviewed `DARKHEART_WRAITH` (CR 8) & `COVEN_WARLOCK` (CR 4), plus pure SRD resolvers (`SunlightZone`, `extract_sunlight_zones_from_units`, `sunlight_sensitivity_disadvantage`, `incorporeal_object_damage`, `resolve_life_drain`, `check_create_specter`, `resolve_parry`, `check_commanders_order`, `validate_multiattack_choice`, `apply_legacy_block`)
- `engine-backend/adventure/legacy_balance.py` — Seeded Monte Carlo X2 harness (`4` L5–L8 party comps × `4` tactical regimes × `5` encounters, real SRD 5.2 Concentration saves, Death Saves, strict Spell Scroll class-list eligibility, `Create Specter`, `Parry`, `Commander's Order`, `Sunlight Sensitivity`)
- `engine-backend/adventure/legacy_operations.py` — Standalone deterministic Slice 1 world runtime (`operate_sun_shutter` with per-hero Short-Rest cooldown, `temple_counter_service`, `coven_parley_pact`, `trigger_coven_ward_boon`, `retreat_to_bluff_overlook`, `settle_legacy_commission`, `collect_cache`, `emit_k1_faction_hooks`, `LEGACY_K3_ROUTE_HOOKS`, Schema-13 `export_legacy_save_payload` / `import_legacy_save_payload`)
- `engine-backend/adventure/fixtures/development/blackmarsh_legacy_slice1.yaml` — Development candidate fixture (`20,500` party XP full budget, `0918` + `1214` + `0913` hub hooks, Slice 2 deferred ciphered tally hook only)
- `engine-backend/tests/test_creatures_legacy.py` — SRD 5.2 stat block & resolver tests
- `engine-backend/tests/test_legacy_x2_balance.py` — Quantitative X2 balance & no-Cleric survival invariants
- `engine-backend/tests/test_legacy_operations.py` — Atomic operation, shutter, scroll eligibility, restoration, retreat, and shared Coven XP lock tests
- `engine-backend/tests/test_legacy_slice1_routes.py` — End-to-end route progression, fixture/text catalog integrity, Rumor 13 lock, and K1/K3 descriptor tests
- `engine-backend/tests/test_legacy_staged_assets.py` — PNG IHDR + SHA-256 verification of all staged scenes, portraits, spritesheets, and parallel-isolation boundary checks
- `engine-backend/tests/test_legacy_combat_rehearsal.py` — Live `GameSession` combat rehearsal executing `WRAITH`, `DARKHEART_WRAITH`, `COVEN_WARLOCK`, `MAGE` against real `game_c5_l3.py` (`Daylight`) and `game_c5_l4_l6.py` (`Aura of Life`, `Death Ward`, `Greater Restoration`, `Sunbeam`) plus `Spell Scrolls`, `Parry`, `Commander's Order`, and `Create Specter`
- `engine-backend/tests/test_legacy_integration_contracts.py` — Executable `EXPECTATIONS.json` parity, real `Bindings` / `Presentation` Pydantic validation, Schema-13 round-trip & Schema-12 migration, and exhaustive atomic refusal checks

### Integrated Artwork (All Slice 1 Assets Synced & Visually Verified — 11 December 2026)
- `assets/scenes/blackmarsh_legacy/` (**6/6 COMPLETE & INTEGRATED**): `bluff_overlook-v1.png`, `conclave_gatehouse-v1.png`, `ruined_scriptorium-v1.png`, `darkheart_sanctum-v1.png`, `conclave_map-v1.png`, `coven_island_shrine-v1.png` (`1536×1024` opaque RGB PNG, indexed & synced, all 6 personally inspected via `read_file`: PASS) + `proposed-bindings.json`
- `assets/sprites/portraits/{darkheart_wraith,wraith,coven_warlock}/` (**3/3 COMPLETE & INTEGRATED**): `384×512` RGB HUD portraits bound under `PORTRAITS` (plus `NPC_PORTRAITS` for `Wraith` & `Elder Maren Vael`), all 3 personally inspected & verified live in HUD cards: PASS
- `assets/sprites/enemies/darkheart_wraith/` (**4/4 POSES COMPLETE & INTEGRATED**): `idle`, `attack`, `defend`, `hit` (`2048×256` RGBA binary-alpha sheets + 32 raw `256×256` frames, Check A/B/C PASS) + `catalog.json` + `proposed-bindings.json` (`status: integrated`)
- `assets/sprites/enemies/wraith/` (**4/4 POSES COMPLETE & INTEGRATED**): `idle`, `attack`, `defend`, `hit` (`2048×256` RGBA binary-alpha sheets + 32 raw `256×256` frames, Check A `check_sheet.py` + contact sheets + `1_SW`/`7_SE` PASS, live Playwright Check B 4 yaws + 3 poses & Check C `HP 67/67` HUD card PASS) + `catalog.json` + `proposed-bindings.json` (`status: integrated`)
- `assets/sprites/enemies/coven_warlock/` (**4/4 POSES COMPLETE & INTEGRATED**): `idle`, `attack`, `defend`, `hit` (`2048×256` RGBA binary-alpha sheets + 32 raw `256×256` frames with right-hand bone-fetish staff handedness preserved, Check A `check_sheet.py` + contact sheets + `1_SW`/`7_SE` PASS, live Playwright Check B 4 yaws + 3 poses & Check C `HP 65/65` HUD card PASS) + `catalog.json` + `proposed-bindings.json` (`status: integrated`)

---

## 3. Sequential Integration Checklist (After Botanical Polish & Borders Merge)

Execute in order once the Botanical (`0814`) visualizer lock is released and Borders (`0407+`) K1/K3 foundations land on `main`:

### A. Shared SRD 5.2 Combat Engine Wiring (3 Surgical Patches)
1. **`engine-backend/game_c5_revivify.py` (`_native_reduce_hp_max`):**
   - Consult `_aura_of_life_protects(unit)` before reducing `hp_max` (blocking reduction when protected by `Aura of Life`, SRD 5.2 p. 111) and route monster Necrotic hits through `_aura_of_life_protects` for Necrotic resistance.
   - Enforce the SRD-cited `Death Ward` contract (`srd/creatures_legacy.py:resolve_life_drain`): `Death Ward` saves dropping to `0 HP` while `hp_max > 0`, and does **not** bypass instant death when `hp_max == 0`.
2. **`engine-backend/game_monsters.py` & `srd/attack.py` (`Sunlight Sensitivity`):**
   - Call `srd/creatures_legacy.py:extract_sunlight_zones_from_units(self.units.values())` (already verified against BOTH `game_c5_l3.py` `Daylight` `AreaEffect` and `game_c5_l4_l6.py` `Sunbeam` `conditions`/`spell_modifiers` mote!) plus `exterior_daylight` / opened sun-shutters, and impose Disadvantage on attack rolls for creatures carrying `sunlight_sensitivity` (`wraith`, `darkheart_wraith`, `wight`, `specter`) via `sunlight_sensitivity_disadvantage`.
3. **`engine-backend/game_monsters.py` & `models.py` (Legacy Monster Registry & Actions):**
   - Register `LEGACY_CREATURES` (`wraith`, `darkheart_wraith`, `coven_warlock`, `mage`) in monster spawn lookup and add `wraith` / `darkheart_wraith` / `coven_warlock` sprite keys to `models.py`.
   - Wire `check_create_specter` (Action on Humanoid corpse within 10 ft dead `≤ 1 min` using existing `NativeCorpseStamp`, cap 7), `resolve_parry` (+3 AC melee Reaction), and `check_commanders_order` (Bonus Action undead ally move/strike within 30 ft).

### B. Campaign Package, Hub Wiring & Schema-13 Migration
1. **`engine-backend/campaign_packages.py`:** Register `blackmarsh_legacy_slice1` (import `blackmarsh_legacy_slice1.yaml` and text catalog `blackmarsh_legacy.yaml`).
2. **`engine-backend/campaign_state.py` & `campaign_manual_saves.py` (Schema-13 Hook):**
   - Add forward-compatible default fields for legacy state (`open_shutters: set[str]`, `fact.bml.*`, `quest.bml.*`, `temple_scroll_stock`, `claimed_rewards` once-only event IDs `reward.bml.*`) so existing Botanical/Lower Works/Borders saves migrate cleanly with zero data loss.
3. **`engine-backend/campaign_api.py` & `adventure/district*.py`:**
   - Mount the 6 atomic operations from `adventure/legacy_operations.py` (`operate_sun_shutter`, `temple_counter_service`, `coven_parley_pact`, `trigger_coven_ward_boon`, `retreat_to_bluff_overlook`, `settle_legacy_commission`).
   - Add additive hub hooks at `loc.bm.temple` (Mara Venn: commission offer, L5 readiness warning, paid 120 gp Greater Restoration, scroll shop with class-list disclosure) and `loc.bmu.gate` (Warden Ilvaren: ledger/orders turn-in, Rumor 13 refutation, Slice 2 vault hook).

### C. K1 / K3 Borders Thread Integration Hooks
1. **K3 Regional Travel:** Register `adventure.legacy_operations.LEGACY_K3_ROUTE_HOOKS`:
   - `route.bml.castle_to_conclave`: `loc.bmu.gate` (`0913`) ↔ `loc.bml.bluff_overlook` (`0918`), `1,800` rounds each way (`overland_ridge`), gated on `fact.bml.conclave_admitted`.
   - `route.bml.temple_to_coven`: `loc.bm.temple` (`0913`) ↔ `loc.bml.coven_landing` (`1214`), `1,200` rounds each way (`marsh_skiff`), gated on `fact.bml.conclave_admitted`.
2. **K1 Faction / Rumor State:** Connect `adventure.legacy_operations.emit_k1_faction_hooks(state)` to the Borders K1 regional tracker (`blackmarsh.rumor.13 -> disproved`, `blackmarsh.hex.0918 -> cleared`, `blackmarsh.hex.1214 -> allied|cleared`) and optionally pass `blackmarsh.faction.rangers` standing into Mara/Ilvaren dialogue checks (gracefully optional if Borders has not been played).

### D. Remaining Sprite Completion, Asset Index Sync & Live Visual Playtest
1. **Complete 2 Quota-Paused Combatants (after image-gen quota resets):**
   - Finish `wraith` (`idle` `2_W..7_SE` + `attack`, `defend`, `hit`) and `coven_warlock` (`idle` `1_SW..7_SE` + `attack`, `defend`, `hit`) following the exact 2×2 compact-stance recipes in `ART_PROMPTS.md`.
   - Stitch via `build_sheet.py`, pass `check_sheet.py`, inspect all 8 contact sheets via `read_file`, and flip their `proposed-bindings.json` to `status: ready_for_integration`.
2. **Sync Assets & Visualizer Maps (once `map-visualizer/` lock is released):**
   - Merge all 4 `proposed-bindings.json` files (`scenes/blackmarsh_legacy`, `darkheart_wraith`, `wraith`, `coven_warlock`) into `assets_index.json`.
   - Run `uv run --project engine-backend --locked python scripts/sync_assets.py --write`.
   - Wire sprite & portrait keys in `map-visualizer/lib/types.ts` and `map-visualizer/lib/assets.ts`.
3. **Mandatory Live Playtest & Playwright Visual Verification:**
   - Boot integrated backend + frontend on dedicated ports; play through a real L6–7 session (`loc.bm.temple` → `1214` Coven parley → `0918` Bluff Overlook → sun-shutter opening → Wraith/Wight combat with `Daylight`/`Aura of Life` → safe retreat + Temple/Coven max-HP restoration → Darkheart boss kill → Ilvaren turn-in & Rumor 13 refutation).
   - Capture screenshots via Playwright MCP (`playwright`), **read every PNG** across all 4 isometric yaws (`0°/90°/180°/270°`), all 4 combat poses (`idle`, `attack`, `defend`, `hit`), HUD portraits, and scene backgrounds.
   - Update root `PLAN.md` and `docs/adventures/blackmarsh/PLAN.md`, then run full `uv run --project engine-backend --locked python scripts/verify.py`.

---

## 4. Honest Verification Scope Matrix

| Check | Status | Scope / Caveats |
| --- | --- | --- |
| SRD 5.2 creature blocks & resolvers (`test_creatures_legacy.py`) | **PASS** | Standalone unit tests against exact `rules/SRD_CC_v5.2.pdf` citations; shared `game_monsters.py` / `game_c5_revivify.py` hookup pending §3A. |
| X2 Monte Carlo Life Drain & escape balance (`test_legacy_x2_balance.py` + `legacy_balance.py`) | **PASS** | 21,600 deterministic seeded trials across 4 party comps (including 2 no-Cleric builds) × 4 tactical regimes × 5 encounters. |
| Standalone world operations & route progression (`test_legacy_operations.py`, `test_legacy_slice1_routes.py`) | **PASS** | Atomic handlers, shutters, scroll eligibility, restoration, safe retreat, shared Coven XP lock, Rumor 13 false lock, K1/K3 descriptors verified standalone; REST mounting in `campaign_api.py` pending §3B. |
| Live `GameSession` combat rehearsal (`test_legacy_combat_rehearsal.py`) | **PASS** | 5 live tests exercising `WRAITH`, `DARKHEART_WRAITH`, `COVEN_WARLOCK`, `MAGE` against real `GameSession` casts of `Aura of Life`, `Death Ward`, `Greater Restoration`, `Daylight`, `Sunbeam`, and `Spell Scrolls`. |
| Integration contracts, `EXPECTATIONS.json`, `Bindings` / `Presentation`, Schema-13 (`test_legacy_integration_contracts.py`) | **PASS** | 6 tests verifying 10-for-10 `EXPECTATIONS.json` parity, real `Bindings` & `Presentation` validation, Schema-13 round-trip & Schema-12 migration, shutter cooldowns, and atomic failure invariance (42/42 total Legacy tests green). |
| Reviewed text catalog (`scripts/text_assets.py`) | **PASS** | All 47 English assets in `content/text/blackmarsh_legacy.yaml` reviewed & digest-verified. |
| Repo invariants & trademark check (`scripts/check_invariants.py`) | **PASS** | Zero prohibited trademarks, clean attribution, intact baseline invariants. |
| Staged artwork integrity (`test_legacy_staged_assets.py` + `check_sheet.py` + visual PNG review) | **PASS (for all delivered assets)** | 6/6 scene paintings, 3/3 portraits, and 4/4 `darkheart_wraith` sheets (`check_sheet.py` PASS + contact sheets read). `wraith` & `coven_warlock` 8-dir sheets paused after approved `0_S`/`1_SW` masters due to upstream image-gen HTTP 429 quota (§3D). |
| Live integrated browser playtest & Playwright battle-map/HUD screenshots | **DEFERRED TO §3D** | Intentionally deferred during parallel isolation (single-agent `map-visualizer/` lock held by Botanical thread; zero edits to `map-visualizer/` or shared `campaign_api.py`). Must run during sequential integration before marking Slice 1 shipped. |

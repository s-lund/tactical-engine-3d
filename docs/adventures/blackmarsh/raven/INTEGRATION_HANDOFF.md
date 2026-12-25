# Blackmarsh — Raven Pressure & Resistance (L6–10): Sequential Integration Handoff Gate

Date: 11 December 2026  
Source Branch / Worktree: `feat/blackmarsh-raven` inside `c:\Users\big10\projects\tactical-engine-raven` (branched cleanly from `master` at `674a4fb4`)  
Phase 1 Deliverables Status: **Complete & Verified in Strict Isolation (R0–R6)**  
Next Owner Gate: **Sequential Integration Team** (runs **only** after parallel Borders + Legacy merge concludes and single-agent visualizer lock clears).

---

## 1. Delivered Exclusive Phase 1 Artifacts & Isolation Verification

Every file created or modified during Phase 1 lies strictly inside exclusive Raven ownership:

| Layer | Delivered Files (Exclusive Ownership) |
| --- | --- |
| **Design, Contracts & Specs** | `docs/adventures/blackmarsh/raven/{PLAN.md, GRILL_DECISIONS.md, X2_BALANCE_REVIEW.md, MANUSCRIPT.md, CONTRACTS.md, EXPECTATIONS.json, proposed_bindings.json, proposed_presentation.json, ART_SPECS.md, INTEGRATION_HANDOFF.md}` |
| **Editorial Record & Text Catalog** | `docs/writing/blackmarsh-raven.md`, `content/text/blackmarsh_raven.yaml` (`118` SHA-256 approved entries) |
| **SRD 5.2 Creatures & Resolvers** | `engine-backend/srd/creatures_raven.py` |
| **Deterministic Balance & Runtime** | `engine-backend/adventure/{raven_balance.py, raven_operations.py}` |
| **Development Fixtures** | `engine-backend/adventure/fixtures/development/{blackmarsh_raven_slice1.yaml, blackmarsh_raven_slice2.yaml}` |
| **Isolated Verification Suites** | `engine-backend/tests/{test_creatures_raven.py, test_raven_x2_balance.py, test_raven_operations.py, test_raven_routes.py, test_raven_integration_contracts.py}` |

**Zero-Overlap Isolation Guarantee:**
- **Zero** modifications to `map-visualizer/**`, `assets_index.json`, `map-visualizer/public/**`, root `PLAN.md`, `CAPABILITIES.md`, `docs/adventures/blackmarsh/{PLAN.md, coverage.json, SOURCE_COVERAGE.md}`, `engine-backend/{main.py, models.py, game*.py, combat*.py, demo_catalog.py, campaign_*.py, borders_api.py, legacy_api.py}`, `adventure/{district*.py, k1_factions.py, k3_travel.py}`, or any Borders/Legacy/frozen files.
- **Zero** PNGs staged or indexed (`ART_SPECS.md` holds complete visual/manifest briefs pending sequential art generation).
- Verified via `git status -s` & `git diff --name-only master` before local `[skip ci]` commit.

---

## 2. Exact Surgical Merge Patches Required in Sequential Phase 2

Apply these surgical seams when merging `feat/blackmarsh-raven` into `master`:

### 2.1 Shared Combat & Creature Hooks (`game.py`, `game_monsters.py`, `models.py`, `consumables.py`)
1. **Register New `UnitKind` Identifiers (`models.py` + `srd/creatures_raven.py`):**
   - Replace temporary Phase 1 `RAVEN_PHASE1_KINDS` stand-in tokens once sequential `asset-creation` lands dedicated sprites for `hydra` (`3×3` Huge), `orc_warrior`, `kinkaris`, `king_suduk`, and `autarch_elana`.
2. **Wire Exact SRD 5.2 Hydra `Multiple Heads` & `Reactive Heads` (`game.py` / `game_monsters.py`):**
   - Route per-turn damage taken on units with `block.multiple_heads` into `apply_hydra_damage_event()` (`25` damage/turn threshold -> sever 1 head), reset turn damage threshold cleanly via `reset_hydra_turn_damage_window()` at end of every combatant's turn, call `resolve_hydra_start_of_turn()` for `Reactive Heads` opportunity reaction capacity + `Burning` damage, and invoke `resolve_hydra_end_of_turn()` (`+2` heads & `+20 HP` regrowth **suppressed strictly when `took_fire_since_last_turn == True`**).
3. **Wire Non-Spell SRD 5.2 Fire Gear (`consumables.py` / `game.py` / `district_combat.py`):**
   - Surface `Alchemist's Fire` (`p. 94` + `Burning` hazard `p. 178`), `Oil` flask throws (`p. 98`, `+5` next Fire damage), and `Torch` (`p. 100`) as standard Attack-replacement / Utilize combat actions via `resolve_alchemists_fire_throw()` and `resolve_oil_flask_throw()` so parties without arcane Fire magic remain equally viable (`X2_BALANCE_REVIEW.md` Finding #2: `93.0%–96.5%` L6 win).
4. **Mount Parry & Orc `Relentless Endurance` (`game.py` / `combat_reactions.py`):**
   - Wire `resolve_parry()` for `Kinkaris`, `King Suduk`, `Autarch Elana`, and `Raven Elven Blade` / `Orc Guard Veteran`, and `apply_orc_relentless_endurance()` for `species_overlay == "orc"` combatants.

### 2.2 Schema-13 K1 Factions, K3 Clocks & Campaign Composition (`k1_factions.py`, `k3_travel.py`, `campaign_packages.py`)
1. **K1 Registry Merge (`engine-backend/adventure/k1_factions.py`):**
   - Append `RAVEN_K1_FACTIONS` (`faction.bm.raven`, `faction.bm.ostrobards`), `RAVEN_K1_KNOWLEDGE` (`rumor.bm.12` canonical truth + `1905`/`2109`/`1807` facts), and `RAVEN_K1_WITNESS_REPORTS` (`report.bmr.hydra_plot_bedewald`, `report.bmr.raven_hq_broken`), verifying `rumor.bm.13` remains `false` and `faction.bm.greywood_court` stays declared `distinct_from` `faction.bm.raven`.
2. **K3 Travel, Clocks & Large Force Stages (`engine-backend/adventure/k3_travel.py`):**
   - Register Raven coastal/hill travel legs from `CONTRACTS.md` §2, `RAVEN_K3_CLOCKS` (`clock.bmr.hydra_drive`, `mode="hook_triggered"`, `57,600` rounds), and `RAVEN_K3_LARGE_FORCES` (`1911`, `2207`, `1807` slaves, `1807` elves — never spawning `105–243` units into one combat grid).
3. **API & Package Conversion (`campaign_packages.py`, `campaign_api*.py`, `campaign_state.py`):**
   - Compile `blackmarsh_raven_slice1.yaml` and `blackmarsh_raven_slice2.yaml` into pinned Campaign packages (`Bindings` + `Presentation` + `State`), integrate Schema-13 `export_raven_save_payload` / `import_raven_save_payload` into unified `CampaignState` (migrating Schema `<= 12` cleanly), and expose a dedicated optional REST bridge (`raven_api.py` or unified adventure router) requiring zero hard prerequisite gate on Borders or Legacy.

### 2.3 Art Generation, Sync & Map-Visualizer Hooks (`assets/`, `assets_index.json`, `map-visualizer/`)
1. Generate spritesheets (`hydra` `3×3`, `orc_warrior`, `kinkaris`, `king_suduk`, `autarch_elana`), HUD portraits, and scene paintings per [`ART_SPECS.md`](ART_SPECS.md), ensuring **strictly unique URLs** for `revealed_interior` locations (`hydra_cave`, `tribute_hall`, `raven_stockade`, `elana_sanctum`).
2. Add generated entries to `assets_index.json` and run `uv run --project engine-backend --locked python scripts/sync_assets.py --write`.
3. Register regional hex anchors (`1602`, `1905`, `1701`, `1911`, `2109`, `2207`, `2306`, `1807`), Huge `3×3` Hydra billboard footprint scale, and `Wessex Quartermaster` shop UI hooks inside `map-visualizer/`.
4. Update generated docs/checklists (`PLAN.md`, `docs/adventures/blackmarsh/PLAN.md`, `coverage.json`, `SOURCE_COVERAGE.md`) only **after** integration passes.

### 2.4 Mandatory Live Visual & Playtest Gate (After Visualizer Lock Clears)
1. Boot integrated backend (`:8000`) + frontend (`:3000`) cleanly and execute Playwright **Check B / Check C** visual verification (`visualizer-playwright` skill):
   - Capture PNGs across Wessex Keep shop, `1701` Hydra `3×3` Huge combat + Fire suppression indicator, `1905` camp sabotage, `2109` Kinkaris dual-ledger confrontation, `2207` Suduk war-ledge, `1807` Stockade Revolt Tier 3, and Autarch Elana's Sanctum (`read_file` inspect every PNG).
2. Complete an **earned L6–L10 normal-UI playtest** verifying:
   - Non-Fire-caster party buys `Oil` / `Alchemist's Fire` at `1602` Wessex Keep and defeats/seals `1701` Hydra via live tactical UI without soft-locks.
   - Reaching `1807` via 3 levers plays through smoothly without spawning 100+ tokens.
3. Run full repo verification suite (`uv run --project engine-backend --locked python scripts/verify.py`) before any commit to `master`.

---

## 3. Honest Verification Scope Matrix

| Check / Surface | Scope & Evidence Verified in Phase 1 (`feat/blackmarsh-raven`) | Explicitly Deferred to Sequential Integration |
| --- | --- | --- |
| **SRD 5.2 Creatures & Hydra Mechanics** | **VERIFIED** (`test_creatures_raven.py` — 6/6 PASS): exact CR 8 `Hydra` p. 297 (`Multiple Heads`, `Reactive Heads`, Fire suppression), `Alchemist's Fire` p. 94, `Oil` p. 98, Orc/Raven blocks. | Live turn-loop & opportunity reaction triggers inside unpatched shared `game.py` / `game_monsters.py`. |
| **X2 Quantitative Balance Harness** | **VERIFIED** (`test_raven_x2_balance.py` — 6/6 PASS; `12,800` seeded Monte Carlo trials across `64` cells × `4` L6–10 compositions): proves non-spell Fire gear viability (`93.0%–96.5%` L6 win), 100% safe retreat, and 3-lever HQ (`94.0%–100.0%` vs `0.0%` unweakened). | Live AI pathfinding & UI player-turn pacing balance inside shared `map-visualizer/` browser session. |
| **Standalone Operations, Clocks, Rests, Loot & Atomic Refusals** | **VERIFIED** (`test_raven_operations.py` — 5/5 PASS): development YAMLs, Wessex shop stock/gp/capacity/scroll rules, hook-triggered 4-day clock, rest boundaries, cooldowns, zero monster loot, non-hidden documents, & atomic failure invariance. | Integrated FastAPI endpoints (`main.py`), multi-package `campaign_packages.py` composition, and cross-arc shared coin/stash persistence. |
| **End-to-End Paper Routes (Combat & Noncombat Parity)** | **VERIFIED** (`test_raven_routes.py` — 3/3 PASS): exact `48,000` XP / `1,400 gp` full L6→L10 combat route, exact `45,500` XP (`94.8%` parity) full noncombat route, standalone L8+ Slice 2 entry, & 3-lever encounter scaling. | Earned manual playtest in live browser UI from Castle Blackmarsh (`0913`) harbor dock through `1807` ending screen. |
| **Contracts, Text Catalog, Invariants, Schema-13 & Headless `GameSession` Combat** | **VERIFIED** (`test_raven_integration_contracts.py` — 4/4 PASS + `scripts/text_assets.py` PASS + `scripts/check_invariants.py` PASS): `EXPECTATIONS.json` 10-for-10 parity, `Bindings` & `Presentation` Pydantic validation, `118` SHA-256 approved text assets, Schema-13 save roundtrip & K1/K3 Pydantic compatibility, and live headless `GameSession` casting real `Fireball` + `Wall of Fire` onto the `184`-HP `3×3` `Hydra`. | On-disk PNG generation for remaining secondary interior variants / non-Hydra sprites. |

---

## 4. Phase 2 Sequential Integration Completion Snapshot (11 Dec 2026)

- **Branch & Worktree State:** Integrated cleanly on `feat/blackmarsh-raven` inside `c:\Users\big10\projects\tactical-engine-raven` (leaving `c:\Users\big10\projects\tactical-engine` `master` undisturbed while uncommitted four-combatant sprite work resides there).
- **Shared Engine Combat Wiring:** Wired `Hydra` Huge `3×3` (`occupied_cells`, `10 ft` reach, `25+` turn damage head severance, 2-for-1 `+20 HP` regrowth suppressed by Fire, `0`-HP or `0`-head death, `Reactive Heads` extra OAs), `Alchemist's Fire` (p. 94) + `Burning` hazard (p. 178) + `Flask of Oil` (pp. 98–99, `+5 Fire`) Extra Attack replacements + `Extinguish Flames`, `Parry`, Orc `Relentless Endurance` (p. 86), `Pack Tactics`, and `Warchief's Roar` into `game.py`, `game_monsters.py`, `game_initiative.py`, `game_status.py`, `combat.py`, `ai.py`, `srd/abilities.py`, `srd/effects.py`, `srd/opportunity.py`, `srd/creatures_legacy.py`, and `srd/creatures_raven.py` (`test_raven_live_combat_traits.py`).
- **Schema-13 & Normal Campaign UI:** Registered `faction.bm.raven`, `faction.bm.ostrobards` (`allied_factions=("faction.bm.greywood_court", "faction.bm.rangers")`), `BLACKMARSH_RAVEN_KNOWLEDGE`, `RAVEN_WITNESS_REPORTS`, `BLACKMARSH_RAVEN_CLOCKS`, `BLACKMARSH_RAVEN_LEGS`, `blackmarsh_raven_slice1`, and `blackmarsh_raven_slice2` across `k1_factions.py`, `k3_travel.py`, `campaign_packages.py`, `campaign_api_models.py`, `campaign_arcs.py`, `lib/campaign.ts`, `RegionalArcPanels.tsx`, and `CampaignHUD.tsx` (`test_raven_integrated_api_and_combat.py`, `test_campaign_regional_arcs.py`).
- **Art & Visual/Playwright Gate:** Built native Huge `3×3` `hydra` 4-pose sheets + `hydra_portrait.png`, **all 19/19** bespoke `1536×1024` Raven maps/scenes/state variants (`assets/scenes/blackmarsh_raven/`, zero Borders/Legacy stand-in backgrounds remaining), and **all 9/9** `384×512` Raven HUD/dialogue portraits (`bedewald_atheling`, `rinisar_anothil`, `hydra`, `bateater_elder`, `kinkaris`, `king_suduk`, `shaman_gmung`, `tarn`, `autarch_elana`). Staged `autarch_elana` `idle` + compact `attack` sheets source-only in `assets/sprites/enemies/autarch_elana/proposed-bindings.json` (`partial_quota_paused` on HTTP 429 before `defend`/`hit`, keeping `RAVEN_PHASE1_KINDS` humanoid stand-ins active for incomplete sprites). Verified `scripts/sync_assets.py`, `scripts/validate_assets.py`, `node scripts/decode_assets.cjs` (`1466/1466`), and live Playwright QA (`:8097`/`:3097` `?check=hydra` 4 yaws × 4 poses + `1701` combat, plus `:8098`/`:3098` `12`-screen showcase across all new `1602`–`1807` paintings, portraits, and `raven_hq_map-v1.png`, with `0` console/HTTP/image errors).
- **Merge-Back Checklist for Primary Checkout:** Once merging `feat/blackmarsh-raven` into `C:\Users\big10\projects\tactical-engine` `master` (now committed cleanly at `147bb91f`), merge locally with `[skip ci]`, reconcile additive union entries (`models.py`, `types.ts`, `campaign_arcs.py`, `assets_index.json`, `PLAN.md`, `test_campaign_regional_arcs.py`), re-run `scripts/sync_assets.py --write`, `scripts/qa_fixtures.py --write`, `scripts/import_capabilities.py --write`, `scripts/capabilities.py --write`, and full `scripts/verify.py`.

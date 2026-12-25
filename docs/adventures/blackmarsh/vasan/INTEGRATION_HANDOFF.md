# Blackmarsh — Vasan Succession & Coastal Conflict (L6–10): Integration Handoff Gate

Date: 13 December 2026 (Phase 1 handoff 11 Dec 2026; Phase 2 sequential integration completed 13 Dec 2026)

Worktree / Branch: Merged `feat/blackmarsh-vasan` (`6ac4203c`) onto `master` (`09b7687b`), then completed Phase 2 sequential integration directly on `master` in `c:\Users\big10\projects\tactical-engine`.

Gate Status: **Phase 2 Sequential Integration Complete on `master` (Optional `reef_crab_matriarch` Partial Source-Only)**

---

## 1. Parallel Isolation & Hard-Lock Verification

All Phase 1 design, authoring, implementation, balance sweeps, and tests ran **100% strictly inside `c:\Users\big10\projects\tactical-engine-vasan`** using isolated `ENGINE_DATA_DIR`, `--basetemp`, and `-o cache_dir` (`%TEMP%\vasan-pytest\...`), never starting `:3000` or `:8000` servers and never pushing or triggering GitHub Actions (`[skip ci]` pre-2027-01-01 lock honored).

### Forbidden Shared Files Verified Untouched (`git diff --name-only master`)
- `map-visualizer/**` — untouched (single-agent visualizer lock respected)
- `assets_index.json`, `map-visualizer/public/**`, `scripts/sync_assets.py` — untouched
- Root `PLAN.md`, `CAPABILITIES.md`, `docs/adventures/blackmarsh/PLAN.md`, `coverage.json`, `SOURCE_COVERAGE.md` — untouched
- Shared backend engine/campaign modules (`main.py`, `models.py`, `game*.py`, `combat*.py`, `demo_catalog.py`, `campaign_*.py`, `borders_api.py`, `legacy_api.py`, `adventure/district*.py`, `adventure/k1_factions.py`, `adventure/k3_travel.py`) — untouched
- Any Borders, Atacyl's Legacy, Raven, `0913` Castle Blackmarsh, or frozen historical files (`v1`–`v11`, `blackmarsh_opening`, `undercastle`, `lower_works`, `botanical`) — untouched

### Lore & Rules Locks Verified
- **Canonical Names & Keys (`SOURCE_REVIEW.md`):** `Castle Taldane` (`2505`, alias `Castle Taldene`) and `blackmarsh.hex.2509` (`Gamla`, alias `2508`); `rumor.bm.08` registered as `canonical_truth = "true"`.
- **No Forced Succession Winner:** All 4 outcomes (`ragnar_retained`, `yngvar_ascendant`, `daretop_accord`, `contested_standoff`) persist deterministically alongside `ragnar_alive`, `ragnar_sober`, `yngvar_alive`, `kalfvald_alive`, `hamdir_alive`, `egil_alive`, `egil_truced`, and `grain_pledge`.
- **No Ship-to-Ship Combat Engine / No Giant-Army Spawns:** Uses `k3_travel` coastal charter legs, `2015` supply sabotage, bounded 3-stage `LargeForceState` (`force.bm.1406.egil_fleet`), and Honor Holmgang yield (`<= 25%` HP) rather than spawning 150 or 200 units.
- **Explicit Trigger-on-Hook Clocks:** `clock.bm.1406.sunrise_raid` and `clock.bm.2704.daretop_succession` stay `dormant` across arbitrary rounds until discovered via authored hooks, advancing strictly on committed rounds.
- **Exact SRD 5.2 Stats (No Downscaling):** `Chief Yngvar` (`Ftr12` -> X1 CR 9), `King Ragnar` (`Ftr9` -> X1 CR 7), `Egil Longhair` (`Ftr8` -> X1 CR 6), and exact `Giant Crab` (`3d8`, p. 347) retain full rules lethality (`8,800` seeded balance trials).

---

## 2. Delivered Exclusive Files

### Planning, Grill, X2 Balance, Contracts & Writing Review
- `docs/adventures/blackmarsh/vasan/PLAN.md` — Phase V0–V6 arc plan, source coverage, reuse vs gaps, A/B/C labor, acceptance matrix
- `docs/adventures/blackmarsh/vasan/GRILL_DECISIONS.md` — User-approved Q1–Q4 design locks
- `docs/adventures/blackmarsh/vasan/X2_BALANCE_REVIEW.md` — 8,800-trial Monte Carlo lethality, sabotage, grapple, and holmgang yield review
- `docs/adventures/blackmarsh/vasan/MANUSCRIPT.md` — Source-anchored Slice 1 (`2411`/`1515`/`2707`/`2706`/`2015`/`1406`) & Slice 2 (`2505`/`2509`/`2704`/`0913` hook) narrative
- `docs/adventures/blackmarsh/vasan/CONTRACTS.md` — K3 travel legs, clocks, 10 atomic operations, `200,000` party XP budget (`80k + 120k`), and equipment/cache review
- `docs/adventures/blackmarsh/vasan/EXPECTATIONS.json` — 8 executable expectations & exact XP/lock oracle
- `docs/adventures/blackmarsh/vasan/proposed_bindings.json` — Engine-validated `Bindings` JSON (`adventure.district_state.Bindings`)
- `docs/adventures/blackmarsh/vasan/proposed_presentation.json` — Engine-validated `Presentation` JSON (`adventure.district_presentation.Presentation`)
- `docs/adventures/blackmarsh/vasan/ART_SPECS.md` — Asset reuse audit, `10` scene specs, `giant_crab` Check A status, and `8` leader portrait digests
- `assets/scenes/blackmarsh_vasan/*-v1.png` & `proposed-bindings.json` — Staged `10/10` exploration/coast-map PNGs (`1536×1024` map + `1344×756` stills, visually inspected; zero edits to `assets_index.json` or `map-visualizer/public/`)
- `assets/sprites/enemies/giant_crab/**` & `assets/sprites/portraits/giant_crab/giant_crab_portrait.png` — Complete source package for `giant_crab` across all 4 poses (`idle`, `attack`, `defend`, `hit` — `32/32` frames passing `check_sheet.py --target-height 148` + contact-sheet / SW-SE review), `384×512` HUD portrait, `catalog.json`, and `proposed-bindings.json` (Check B & C live map/HUD inspection pending sequential integration)
- `assets/sprites/portraits/{king_ragnar,chief_yngvar,egil_longhair,chief_kalfvald,hamdir,chief_bjarni,tavis_mannann,kostbera_seeress}/` — `8/8` Vasan leader `384×512` RGB HUD portraits staged & visually inspected via `read_file`
- `docs/adventures/blackmarsh/vasan/INTEGRATION_HANDOFF.md` — This handoff gate
- `docs/writing/blackmarsh-vasan.md` — Scene briefs, speaker voice profiles, continuity locks & editorial audit log
- `content/text/blackmarsh_vasan_slice1.yaml` — 42 reviewed & SHA-256-approved English assets (`scripts/text_assets.py` PASS)
- `content/text/blackmarsh_vasan_slice2.yaml` — 40 reviewed & SHA-256-approved English assets (`scripts/text_assets.py` PASS)

### Standalone Backend Modules, Development Fixtures & Tests
- `engine-backend/srd/creatures_vasan.py` — Exact SRD 5.2 blocks (`GIANT_CRAB` p. 347, `BERSERKER` p. 260, `WARRIOR_INFANTRY` pp. 333–334, `PRIEST` p. 313, `DRUID` p. 279, `PIRATE`/`PIRATE_CAPTAIN` p. 311) + X1 Vasan leaders (`EGIL_LONGHAIR`, `KING_RAGNAR`, `CHIEF_YNGVAR`, `CHIEF_KALFVALD`, `HAMDIR`, `CHIEF_BJARNI`, `TAVIS_MANNANN`, `KOSTBERA_SEERESS`, `VASAN_HUSCARL`, `REEF_CRAB_MATRIARCH`) + pure trait/grapple/frenzy/holmgang/sabotage resolvers
- `engine-backend/adventure/vasan_balance.py` — Deterministic seeded Monte Carlo harness across 4 L6–L10 builds × 6 encounters × 3–4 regimes
- `engine-backend/adventure/vasan_operations.py` — Schema-13 K1/K3 hooks, `CASTLE_BLACKMARSH_SIGNET_HOOK`, `VasanSlice1Session`, `VasanSlice2Session` (`from_slice1_snapshot()`), sabotage clock stall/resume, fail-forward raid expiry, persisted caches, and 4 succession endings
- `engine-backend/adventure/fixtures/development/blackmarsh_vasan_slice1.yaml` & `blackmarsh_vasan_slice2.yaml` — Development YAML packages (`80k` + `120k` = `200k` party XP)
- `engine-backend/tests/test_creatures_vasan.py`, `test_vasan_x2_balance.py`, `test_vasan_operations.py`, `test_vasan_routes.py`, `test_vasan_integration_contracts.py`

---

## 3. Exact Surgical Merge Patches (Sequential Integration Only)

Execute in order once the integration thread releases the `map-visualizer/` and shared-file lock:

1. **Register Vasan K1/K3 Declarations (`engine-backend/adventure/k1_factions.py` & `k3_travel.py`):**
   - Append `VASAN_FACTIONS["faction.bm.vasans"]`, `VASAN_KNOWLEDGE`, and `VASAN_WITNESS_REPORTS` into `BLACKMARSH_FACTIONS` / `BLACKMARSH_ALL_KNOWLEDGE` / witness registries (`k1_factions.py`).
   - Append `VASAN_K3_LEGS` and `VASAN_K3_CLOCKS` (`clock.bm.1406.sunrise_raid`, `clock.bm.2704.daretop_succession`) into `BLACKMARSH_ALL_LEGS` / regional clock maps (`k3_travel.py`) and call `validate_faction_ledger` / `validate_travel_ledger` cleanly under Schema-13 (`State9`).
2. **Wire Live Combat Traits & Creature Lookup (`engine-backend/game_monsters.py`, `game.py`, `models.py`):**
   - Register `VASAN_BY_ID` alongside Borders/Legacy in `block_for_any`, wire `Giant Crab` Claw Grapple (`resolve_giant_crab_claw_grapple`) into grapple state, `Berserker` `Bloodied Frenzy`, `Warrior Infantry` `Pack Tactics`, `Vasan` `Parry` / `Riposte`, and formal `Holmgang` yield checks (`check_holmgang_yield`).
3. **Mount Additive `0913` Signet-Ring Hub Hook & Vasan API (`engine-backend/campaign_api.py` / `vasan_api.py` / `main.py`):**
   - Add `CASTLE_BLACKMARSH_SIGNET_HOOK` (`loc.bm.market`: `250 gp` or Persuasion DC 15 `125 gp`) onto Castle Blackmarsh market interactions as a strictly optional additive hook (preserving existing `0913` saves).
   - Mount `/vasan/slice1/*` and `/vasan/slice2/*` routes (mirroring `borders_api.py` / `legacy_api.py`) and register `blackmarsh_vasan_slice1` & `blackmarsh_vasan_slice2` in `engine-backend/campaign_packages.py` as optional L6–L10 coastal packages alongside Borders/Legacy/Raven.
4. **Sync Staged Art, Wire UI & Mandatory Live Visual / Normal-UI Playtest (`map-visualizer/`):**
   - Register the staged `10/10` `assets/scenes/blackmarsh_vasan/` PNGs, `giant_crab` 4-pose 8-dir sheets + portrait, and `8/8` Vasan leader HUD portraits in `assets_index.json` (plus optional `reef_crab_matriarch` if desired), wire `giant_crab` into `UnitKind` / `portraitForKind`, and run `uv run --project engine-backend --locked python scripts/sync_assets.py --write`.
   - Build Vasan coastal charter, clock warning, and Thingstead settlement panels inside `map-visualizer/`.
   - Run mandatory live **Playwright MCP (`playwright`)** checks on `:3000`/`:8000`: inspect all 4 isometric yaws & 4 poses for `giant_crab`, HUD portraits, scene backgrounds, and complete an **earned L6→L10 normal-UI playthrough** covering `2015` sabotage, `1406` raid resolution, `0913` signet delivery, Daretop crisis, Gamla holmgang/parley, and Thingstead settlement across save/reload and true backend restart.
   - Update root `PLAN.md`, `CAPABILITIES.md`, and `docs/adventures/blackmarsh/PLAN.md`, and run full `scripts/verify.py`.

---

## 4. Honest Verification Scope Matrix (Updated 13 December 2026)

| Check | Status | Scope / Caveats |
| --- | --- | --- |
| SRD 5.2 exact stats & live combat traits (`test_creatures_vasan.py`, `test_vasan_live_combat_traits.py`) | **PASS** | Verified `rules/SRD_CC_v5.2.pdf` page citations, shared `block_for_any` lookup, Giant Crab / Matriarch Claw Grapple (2-claw cap, escape DC 11/14), Bloodied Frenzy live attack + save Advantage, Pack Tactics, Vasan Parry, Holmgang `<= 25%` HP yield, King Ragnar stupor state, and `?check=` demo setups (`giant_crab`, `vasan_berserker`, `vasan_huscarl`). |
| X2 Monte Carlo balance (`test_vasan_x2_balance.py` + `vasan_balance.py`) | **PASS (4/4; 8,800 trials)** | Deterministic seeded simulations across 4 L6–L10 builds × 6 encounters × 3–4 tactical regimes. |
| Atomic operations, refusals, clocks, Schema-13 & end-to-end routes (`test_vasan_operations.py`, `test_vasan_routes.py`, `test_vasan_integration_contracts.py`) | **PASS (14/14)** | Verified dormant `hook_triggered` clocks, sabotage stall/resume, atomic refusals, caches, camp spells, Schema-13 round-trip, all 4 succession outcomes, `200,000` XP budget, and `EXPECTATIONS.json` parity. |
| Normal Blackmarsh campaign integration (`test_vasan_campaign_integration.py`, `test_campaign_regional_arcs.py`) | **PASS** | Verified Slice 1→2 normal-campaign flow, `loc.bm.harbor` additive signet hook, Tavis `1515` restoration (`40 gp`) + class-legal scrolls, live 3D battles, holmgang yield, manual save/branch reload, lethal Hamdir + contested standoff, and 7 registered optional arc packages. |
| Full repo non-backend & static verification (`scripts/verify.py --without-backend`) | **PASS** | `784` indexed assets synced & decoded, `136` QA demo aliases (`docs/qa-fixtures.md`), `82/82` Vasan reviewed text assets, `17/17` freezes, strict TypeScript, 0-warning ESLint, frontend tests, and `scripts/check_invariants.py`. |
| Full backend sweep (`scripts/verify.py --changed`) + post-final-edit targeted backend suites | **PASS** | Full 228-file / `3,576`-test sweep passed mid-integration; targeted post-final-edit suites (all Vasan, regional arcs, demos, K1/K3, Schema-13) re-run cleanly after final Tavis/sprite/doc edits. |
| Live isolated Playwright Check B/C & Slice 1 + Slice 2 normal-UI playtest (`scripts/qa_vasan_live.py`, ports `3093`/`8093`) | **PASS (68 shots, 0 errors)** | Inspected all `4` yaws × `4` poses for `giant_crab`, `vasan_berserker`, and `vasan_huscarl`, 3:4 Initiative HUD portraits (`giant_crab` ×5, `vasan_berserker` ×1, `vasan_huscarl` ×4 + Hamdir), all `8/8` leader HUD portraits, all `10/10` scenes/map, Tavis restoration/scrolls, `0913` harbor signet hook, and Daretop Accord settlement at `1440×900` & `1280×720` via `read_file`. |
| Optional `reef_crab_matriarch` Large `2×2` sprite package | **PARTIAL (source-only)** | `idle` `8/8` PASS (`--target-height 190`) + `attack` `0_S`–`6_E` staged under `assets/sprites/enemies/giant_crab/reef_crab_matriarch/` before HTTP 429 quota pause; `attack_7_SE`, `defend` (`8`), `hit` (`8`), and `384×512` portrait remain queued behind the live `2×2`-scaled `giant_crab` stand-in. |

---

## 5. Phase 2 Sequential Integration Completion Snapshot (13 December 2026)

Executed all §3 sequential steps directly on `master` after merging `feat/blackmarsh-vasan` (`09b7687b`):
1. **Shared K1/K3 registries (`k1_factions.py`, `k3_travel.py`, `vasan_operations.py`):** Folded `faction.bm.vasans`, `BLACKMARSH_VASAN_KNOWLEDGE`, `VASAN_WITNESS_REPORTS`, `BLACKMARSH_VASAN_CLOCKS`, and `BLACKMARSH_VASAN_LEGS` into the shared Schema-13 modules (preserving `CURRENT_SCHEMA = 13`) and aliased them back in `vasan_operations.py` to avoid circular imports.
2. **Live SRD 5.2 / X1 combat wiring (`creatures_legacy.py`, `creatures_vasan.py`, `combat.py`, `srd/saves.py`, `game.py`, `game_monsters.py`):** Registered `VASAN_BY_ID` in `block_for_any()`, wired Claw Grapple (2-claw cap), Bloodied Frenzy (live attack & save Advantage), Vasan Parry, multiattack planning, and Honor Holmgang `<= 25%` HP yield.
3. **Normal campaign mount & `0913` harbor signet hook (`campaign_arcs_vasan.py`, `campaign_arcs.py`, `campaign_packages.py`, `campaign_api_models.py`):** Mounted `"vasan"` (`blackmarsh_vasan_slice1` & `blackmarsh_vasan_slice2`), retargeted `CASTLE_BLACKMARSH_SIGNET_HOOK` from nonexistent `loc.bm.market` to real `loc.bm.harbor`, and wired Tavis's `1515` restoration (`40 gp`) + class-legal scroll stock (`lesser_restoration`/`daylight`/`revivify`).
4. **Art sync, combatant sprites, UI & live Playwright QA (`assets_index.json`, `scripts/sync_assets.py --write`, `models.py`, `demo_catalog.py`, `game_demos.py`, `docs/qa-fixtures.md`, `map-visualizer/`, `scripts/qa_vasan_live.py`):** Completed `vasan_berserker` & `vasan_huscarl` `4×8` sprite packages + portraits alongside `giant_crab`, `8/8` leader portraits (including bareheaded medieval `chief_bjarni_portrait.png`), and `10/10` scenes/map; wired `VasanArcWorkspace` & `VasanSuccessionCard`; fixed 3 visual QA findings (Taldane armory copy, Tavis `1515` UI services, `en-US` Party XP formatting); verified `68` live screenshots with `0` console/HTTP/broken-image errors. Hosted GitHub Actions CI remains intentionally un-triggered until 2027-01-01 (`[skip ci]` commits).

---

Blackmarsh text and cartography: Robert S. Conley, copyright 2011, Bat in the Attic Games; CC BY 4.0 ([SOURCE_REVIEW.md](../SOURCE_REVIEW.md)).

Rules attribution: [NOTICE](../../../../NOTICE).

This work includes material from the System Reference Document 5.2 (“SRD 5.2”) by Wizards of the Coast LLC, available at https://www.dndbeyond.com/srd. The SRD 5.2 is licensed under the Creative Commons Attribution 4.0 International License, available at https://creativecommons.org/licenses/by/4.0/legalcode.

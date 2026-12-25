# Blackmarsh — Rangers & Disputed Borders (L5–7): Phase 1 Integration Handoff

**Branch / Worktree:** `feat/blackmarsh-borders` (`c:\Users\big10\projects\tactical-engine-borders`, branched cleanly from `82e53080`)  
**Scope Completed:** Full isolated 7-locale backend & narrative core (`K1` Factions + `K3` Overland/Coastal Travel & Clocks + 15 exact SRD 5.2 Border Creatures + **Slice 1** `0407`/`0702`/`0912`/`1113` + **Slice 2** `0309`/`0107`/`1316` = 52,000 party XP / 1,100 gp L5–7 arc) + staged Slice 1 artwork + ready-to-run Slice 2 / NPC art specs  
**Isolation Compliance:** Zero edits to `map-visualizer/**`, `assets_index.json`, `map-visualizer/public/**`, `PLAN.md`, `docs/adventures/blackmarsh/PLAN.md`, `campaign_packages.py`, `campaign_state.py`, `campaign_manual_saves.py`, `campaign_api.py`, `models.py`, `district.py`, `district_services.py`, `district_w4.py`, or any frozen historical files.

---

## 1. Deliverables Included in This Branch

### Reusable Campaign Primitives (K1 / K3 & Schema-13)
- `engine-backend/adventure/k1_factions.py` — strict Pydantic `FactionLedgerState`, standing tiers (`hostile` / `wary` / `neutral` / `cordial` / `allied`), 6 non-conflated Blackmarsh factions (`BLACKMARSH_FACTIONS`), epistemic `KnowledgeEntry` rejecting false-rumor promotion (`rumor.bm.10`, `rumor.bm.13`), atomic once-only `WitnessReport`, and non-blocking faction price multipliers (`0.80x`–`1.30x`).
- `engine-backend/adventure/k3_travel.py` — strict Pydantic `TravelLedgerState`, overland/coastal travel legs (`BLACKMARSH_BORDERS_SLICE1_LEGS`), explicit trigger-on-hook away-time clocks (`BLACKMARSH_BORDERS_CLOCKS`, never wall-clock), `0912` signal-tower relay (`BLACKMARSH_BORDERS_SIGNALS`), 3-stage bounded large-force abstraction (`SIGRUN_THREE_STAGE_FORCE`), strict SRD 5.2 camp spell inspection (`Tiny Hut`, `Rope Trick`, `Alarm`, `Goodberry`, `Create Food and Water`), and distant-smoke `TravelApproachContext`.
- `docs/adventures/blackmarsh/borders/SCHEMA_13_INTEGRATION_SPEC.md` — exact Schema-13 payload shape, `Schema 12 -> 13` lossless upgrade rules, and minimal consumer hooks designed for both **Rangers & Disputed Borders** and **Atacyl's Legacy (`0918`/`1214`)**.

### SRD 5.2 Creatures & Border Mechanics
- `engine-backend/srd/creatures_borders.py` — 15 exact SRD 5.2 stat blocks cited verbatim from `rules/SRD_CC_v5.2.pdf`:
  - `Troll` (p. 330: CR 5, 1,800 XP, AC 15, HP 94, Regeneration 15 HP/turn suppressed by Acid/Fire, Loathsome Limbs 4/Day on Bloodied + 15+ Slashing) & `Troll Limb` (p. 330: CR 1/2, HP 14, Regen 5 HP/turn).
  - `Ochre Jelly` (p. 309: Amorphous, Spider Climb, Split on Bloodied or Lightning/Slashing while Large/Medium & 10+ HP) & `Black Pudding` (pp. 262–263: Amorphous, Spider Climb, Corrosive Form, Dissolving Pseudopod, Split, `Mending` repair for non-destroyed gear).
  - Humanoid border templates: `Bandit` (p. 258), `Bandit Captain` (pp. 258–259, Parry +2), `Scout` (p. 319), `Guard` & `Guard Captain` (p. 293), `Noble` (p. 309, Parry +2), `Warrior Veteran` (p. 334, Parry +2), `Knight` (p. 299, errant PDF heading noted, Parry +2), `Tough` & `Tough Boss` (p. 329, Pack Tactics), `Gladiator` (p. 286, Shield Bash DC 15 STR, Parry +3).
  - Pure trait resolvers + `apply_borders_block()` helper for direct `Unit` construction.

### Slice 1 (`0407`, `0702`, `0912`, `1113`) & Slice 2 (`0309`, `0107`, `1316`) Narrative, Fixtures & Standalone Runtime
- `docs/adventures/blackmarsh/borders/PLAN.md` — full 7-locale arc plan with locked Grill decisions (Q1–Q4).
- **Slice 1 (`20,000 party XP / 400 gp`, L5→L6):** `SLICE1_MANUSCRIPT.md`, `SLICE1_CONTRACTS.md`, `slice1-expectations.json`, `docs/writing/blackmarsh-borders-slice1.md`, `content/text/blackmarsh_borders.yaml` (39 approved assets), `engine-backend/adventure/fixtures/development/blackmarsh_borders_slice1.yaml`, `BordersSlice1Session` in `borders_operations.py`, and `test_borders_slice1.py`.
- **Slice 2 (`32,000 party XP / 700 gp`, L6→L7; 52,000 XP / 1,100 gp combined):** `SLICE2_MANUSCRIPT.md`, `SLICE2_CONTRACTS.md`, `slice2-expectations.json`, `docs/writing/blackmarsh-borders-slice2.md`, `content/text/blackmarsh_borders_slice2.yaml` (36 approved assets — **75 reviewed text assets total**), `engine-backend/adventure/fixtures/development/blackmarsh_borders_slice2.yaml`, `BordersSlice2Session` (including `from_slice1_snapshot()` continuity, `0309` Ochre Jelly Split & Black Pudding Corrosive Form/`Mending`, `0107` 3-stage bounded skirmishes/sabotage/parley/clock-expiry fail-forward palisade defense, and `1316` Jorvik counter-briefing/accord/confrontation + non-blocking Market), and `test_borders_slice2.py`.

### Staged Artwork & Pending Quota-Blocked Commissions (Zero `assets_index.json` Edits)
- **5 Slice 1 Scene Paintings** (`1344×756` opaque RGB PNG, all 5 visually inspected via `read_file`) in `assets/scenes/blackmarsh_borders/` + `proposed-bindings.json`:
  - `blackoak_castle-v1.png`, `muncaester_caravan-v1.png`, `fishing_island_tower-v1.png`, `inuacus_keep-v1.png`, `borders_region_map-v1.png`
- **Troll Complete 8-Direction Combatant Package** (`2048×256` RGBA binary-alpha sheets for `idle`, `attack`, `defend`, `hit` + `384×512` 3:4 portrait) in `assets/sprites/enemies/troll/troll/` and `assets/sprites/portraits/troll/troll_portrait.png`, with `catalog.json`, `idle_void_seeds.json`, and `proposed-bindings.json`.
  - All 4 sheets pass `check_sheet.py`; all 4 gray/checker contact sheets (`tmp/visual-checks/troll*_contact.png`), all 8 diagonal `raw_frames/*_1_SW.png` & `7_SE.png`, and `troll_portrait.png` were visually inspected via `read_file`.
- **Pending Art Commissions (Quota-Blocked Only — Exact Specs Ready in `SLICE2_ART_SPECS.md`):** On 10 December 2026 `image-generator` returned `HTTP 429 RESOURCE_EXHAUSTED` (~4h quota reset window). Ready-to-run visual briefs and `check_sheet.py` contracts are staged in `docs/adventures/blackmarsh/borders/SLICE2_ART_SPECS.md` for:
  - `ochre_jelly` 4-pose 8-dir sheets + portrait (`target_height = 180`)
  - `black_pudding` 4-pose 8-dir sheets + portrait (`target_height = 180`, glossy rim highlights for `BG_LUMA = 8` safety)
  - 5 NPC portraits (`high_captain_sinerian` [Elf], `sir_causari`, `harbormaster_halvor`, `sigrun_the_boneless`, `lord_maracan`)
  - 3 Slice 2 scene paintings (`wizards_ooze_keep-v1.png`, `sigrun_march_road-v1.png`, `jorvik_manor-v1.png`)

---

## 2. Verification Summary (Honest Scope Breakdown)

### Verified Locally in Isolated Worktree (`c:\Users\big10\projects\tactical-engine-borders`)
- **Backend Unit & Integration Tests:** `20 passed` across `test_k1_k3_primitives.py` (7), `test_creatures_borders.py` (6), `test_borders_slice1.py` (3), and `test_borders_slice2.py` (4) with isolated `ENGINE_DATA_DIR`, `--basetemp`, and `-o cache_dir`.
- **Text Asset Gate:** `scripts/text_assets.py` — PASS across all 75 approved assets (`blackmarsh_borders.yaml` + `blackmarsh_borders_slice2.yaml`) and cross-catalog speaker consistency.
- **Repo / Legal / Hygiene Invariants:** `scripts/check_invariants.py` — PASS (SRD 5.2 CC-BY-4.0 notice preserved, zero banned trademarks, zero forbidden cross-layer imports/strings).
- **Sprite Sheet Pixel & Visual QA (Check A):** `check_sheet.py` PASS across all 4 Troll poses (`idle`, `attack`, `defend`, `hit`) + direct visual inspection of every contact sheet, diagonal raw frame, portrait, and scene painting.
- **Worktree & Isolation Check:** `git status` confirms zero edits outside exclusive Borders paths; local `[skip ci]` commit recorded on `feat/blackmarsh-borders` with zero remote pushes.

### Explicitly NOT Yet Executed (Blocked by Parallel Visualizer Lock & Shared-File Freeze)
1. **Live FastAPI / Campaign Schema-13 Save-Load Integration:** `campaign_state.py`, `campaign_packages.py`, `campaign_api.py`, `district.py`, and `district_combat.py` were intentionally left untouched during the parallel phase.
2. **Full `scripts/verify.py` Suite & Frontend Typecheck/Build:** Deferred until the sequential integration merge combines Botanical Dwellings (`0814`), Atacyl's Legacy (`0918`/`1214`), and Borders (`feat/blackmarsh-borders`).
3. **Check B (Live Battle-Map 4-Yaw Visual Inspection via Playwright MCP) & Check C (HUD Portrait Inspection):** Deferred until the single-agent `map-visualizer/` lock releases and `troll` is bound into `assets_index.json` / `map-visualizer/public/`.

---

## 3. Sequential Integration Checklist (After Botanical Lock Releases)

Execute in order once Botanical Dwellings (`0814`) polish merges to `main`:

1. **Merge Schema-13 + K1/K3 Core (`docs/adventures/blackmarsh/borders/SCHEMA_13_INTEGRATION_SPEC.md`):**
   - Bump `CAMPAIGN_SCHEMA_VERSION` `12 -> 13` in `engine-backend/campaign_state.py` (with lossless upgrade defaulting `factions = default_blackmarsh_faction_ledger()` and `travel = default_blackmarsh_travel_ledger()`).
   - Add `factions: FactionLedgerState` and `travel: TravelLedgerState` optional/defaulted fields on `DistrictWorldState` (`district_state.py`) and mirror on `CampaignEnvelope`.
   - Connect `district_services.py` price lookups to `faction_price_multiplier(...)` when a vendor declares `faction_id`.
   - Connect `district_w4.py` wilderness rests to `k3_travel.resolve_wilderness_rest(...)` (reading existing `district_shelter`, `district_alarm`, `goodberries` spell modifiers).
   - Wire `creatures_borders.py` resolvers (`resolve_troll_regeneration_tick`, `resolve_troll_loathsome_limbs`, `resolve_ooze_split`, `resolve_corrosive_form_hit`, `resolve_dissolving_pseudopod_hit`) into `district_combat.py` / combat turn loop.
   - Coordinate with **Atacyl's Legacy (`0918`/`1214`)** so both arcs share the single Schema-13 `factions` + `travel` envelopes without a second schema bump.
2. **Register Optional Slice 1 Package (`blackmarsh_borders_slice1@1`):**
   - Promote `blackmarsh_borders_slice1.yaml` (or register package entry in `engine-backend/campaign_packages.py`) as an optional L5–7 fork from Castle Blackmarsh (`0913`) alongside `0814` and `0918`.
   - Wire `borders_operations.py` handlers into `district.py` / `campaign_api.py` and expose travel-leg / signal / faction readouts in `models.py`.
3. **Sync Staged Art & Run Check B / Check C (`map-visualizer/` lock held by integrator):**
   - Merge entries from `assets/sprites/enemies/troll/proposed-bindings.json` and `assets/scenes/blackmarsh_borders/proposed-bindings.json` into `assets_index.json`.
   - Run `uv run --project engine-backend --locked python scripts/sync_assets.py --write` to copy assets into `map-visualizer/public/` and update `map-visualizer/src/lib/sprites.ts`.
   - Add `"troll"` to `UnitKind` / portrait resolver as needed, then run Playwright MCP visual checks on a dedicated dev server:
     - **Check B:** Place a Large (2×2) `troll` on the tactical map, capture all 4 camera yaws (`0°`, `90°`, `180°`, `270°`) + `attack`/`defend`/`hit` poses, and read every PNG.
     - **Check C:** Inspect `troll_portrait.png` in the turn-order strip / unit card HUD and read the PNG.
     - **Explore View:** Inspect all 5 `blackmarsh_borders` scene/map stills in the explore panel.
4. **Update Master Plans & Run Full Verification Gate:**
   - Check off Borders Phase 1 / Schema-13 milestones in root `PLAN.md` and `docs/adventures/blackmarsh/PLAN.md`.
   - Run full `uv run --project engine-backend --locked python scripts/verify.py` (locally — do **not** push or trigger GitHub Actions before 2027-01-01 without explicit `[skip ci]` authorization).
   - Proceed to **Slice 2** (`0309` Ruined Wizard's Keep + Ochre Jelly/Black Pudding art, `0107` Sigrun's 3-stage Brigand March climax, `1316` Jorvik & Lord Maracan).

---

## 4. Phase 2 Sequential Integration Status on `master` (11 December 2026)

Botanical Dwellings (`0814`, commit `9f5f1d1b`) released the shared-file and `map-visualizer/` locks; `feat/blackmarsh-borders` (`0f9ce8b1`) merged cleanly onto `master` (`29c69232`, zero conflicts) and sequential integration completed:

### Completed & Verified on `master` (Updated 11 December 2026)
- **Schema-13 & K1/K3 Core Hooks:** `State9` (`district_state.py`), `CURRENT_SCHEMA = 13` & `record-v12-to-v13` (`campaign_state.py`), manual-save digest v13 (`campaign_manual_saves.py`), active K3 clock advancement (`district_services.py`), `Create Food and Water` L3 supply spell (`district_w4.py`), travel-derived combat approach + `Alarm` surprise override (`district_combat.py`), and `tests/test_schema13_persistence.py` (all passing alongside legacy persistence suites). Compatible with sibling Atacyl's Legacy (`0918`/`1214`, incl. `rumor.bm.13` false-rumor guard).
- **Live Tactical Combat Turn-Loop & District Services Wiring:** Wired exact SRD 5.2 Troll/Troll Limb Regeneration + Acid/Fire suppression + Loathsome Limbs and Ochre Jelly/Black Pudding Split + Corrosive Form + Dissolving Pseudopod + `Mending` repair directly into `game.py`, `game_monsters.py`, `game_initiative.py`, `combat.py`, `srd/abilities.py`, and `adventure/district_combat.py` (`tests/test_borders_live_combat_traits.py`). Wired faction-tagged vendor pricing (`district_services.py`) and wilderness campsite rests with SRD 5.2 camp spells (`district_w4.py`, `tests/test_borders_services_and_camp_rest.py`).
- **Normal Campaign Picker Registration & Painted-CRPG Visualizer UI:** Registered Borders Slice 1 & Slice 2 via `campaign_packages.optional_arc_packages()` (preserving frozen `registered_districts()`), backed by SQLite sidecar `ArcStore` + bidirectional Schema-13 sync + live 3D combat launch/settle/withdraw/concede (`campaign_arcs.py`, `campaign_api.py`, `campaign_player.py`, `session_runtime.py`, `tests/test_campaign_regional_arcs.py`) and painted-CRPG workspace (`map-visualizer/components/RegionalArcPanels.tsx`, `CampaignHUD.tsx`).
- **Borders X2 Quantitative Balance Proof:** Completed 13,200-trial deterministic harness (`engine-backend/adventure/borders_balance.py`, `tests/test_borders_x2_balance.py`, `docs/adventures/blackmarsh/borders/X2_BALANCE_REVIEW.md`) without downscaling SRD 5.2 stats.
- **Live Borders API & Troll Combat Demo:** Mounted `borders_api.py` (`/borders/slice1/*` & `/borders/slice2/*` with snapshot handoff) in `main.py`; wired `"troll"` `UnitKind` (`models.py`, `map-visualizer/lib/types.ts`) and `place_troll_demo` (`demo_catalog.py`, `game_demos.py`).
- **Indexed, Synced & Visually Verified Art (`assets_index.json` + `map-visualizer/public/assets/`):**
  - **Troll** (`idle`/`attack`/`defend`/`hit` 8-dir sheets + 3:4 portrait): passed live Playwright Check B (4 camera yaws + 3 combat poses on 3D battle map) & Check C (HUD inspect card showing `HP 94/94` and `troll_portrait.png`) with 0 console/HTTP errors.
  - **Ochre Jelly (`ochre_jelly`)** (`idle`/`attack`/`defend`/`hit` 8-dir sheets at `--target-height 164` + 3:4 portrait, wired into `UnitKind`, `?check=ochre_jelly`, and live `0309` campaign spawns): passed Check A (`check_sheet.py` + contact sheets) and live isolated Playwright Check B (4 yaws + 3 poses) & Check C (`Inspecting Ochre Jelly — HP 52/52` with `384×512` portrait, 0 console/HTTP/broken-image errors).
  - **Black Pudding (`black_pudding`)** (`idle`/`attack`/`defend`/`hit` 8-dir sheets at `--target-height 180` + 3:4 portrait, wired into `UnitKind`, `?check=black_pudding`, and live `0309` campaign spawns): passed Check A (`check_sheet.py` + contact sheets) and live isolated Playwright Check B (4 yaws + 3 poses) & Check C (`Inspecting Black Pudding — HP 68/68` with `384×512` portrait, 0 console/HTTP/broken-image errors).
  - **5 Borders NPC Portraits** (`384×512`, `role: "portrait"`, bound under `NPC_PORTRAITS`): `High Captain Sinerian` (Elf), `Sir Causari`, `Harbormaster Halvor`, `Sigrun the Boneless`, `Lord Maracan` — all 5 visually inspected via `read_file`.
  - **8 Borders Scene/Map Paintings** (`1344×756` RGB): all 5 Slice 1 + all 3 Slice 2 (`wizards_ooze_keep-v1.png`, `sigrun_march_road-v1.png`, `jorvik_manor-v1.png`) — all 8 visually inspected via `read_file` and rendered live in normal campaign play (`1440×900` & `1280×720`, 0 console/HTTP/layout errors).
- **Earned L5→L7 Normal-UI Live Playwright Playtest:** Verified full Slice 1 (`0912`/`1113`/`0407`/`0702` live 3D Troll combat + camp rest + Wizard L5 Memorize Spell) → Slice 2 (`0309` Ooze corrosion & live `Mending`, `0107` 3-stage Sigrun resolution, `1316` Jorvik) → true backend restart + manual-save branch reload on isolated ports `:8096`/`:3096`.

### Explicitly Remaining (Honest Open Items)
1. **Hosted CI:** Local verification only (no GitHub Actions runs triggered per pre-2027-01-01 policy). All Borders Slice 1 + Slice 2 engineering, balance, sprite/portrait/scene art, and live visual QA deliverables are complete.

---

Blackmarsh source: Robert S. Conley, CC BY 4.0; [source credit and decisions](../SOURCE_REVIEW.md).  
Rules attribution: [NOTICE](../../../../NOTICE).

This work includes material from the System Reference Document 5.2 (“SRD 5.2”) by Wizards of the Coast LLC, available at https://www.dndbeyond.com/srd. The SRD 5.2 is licensed under the Creative Commons Attribution 4.0 International License, available at https://creativecommons.org/licenses/by/4.0/legalcode.

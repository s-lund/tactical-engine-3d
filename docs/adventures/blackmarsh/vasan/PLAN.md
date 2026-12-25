# Blackmarsh — Vasan Succession & Coastal Conflict (L6–10) — Arc Plan & Delivery Record

Status: **Phase 2 Sequential Integration Complete on `master` (13 December 2026)** — Live SRD 5.2/X1 Combat, Schema-13 Campaign Play, `3/3` Core Combatant Sprites, `8/8` Leader Portraits, `10/10` Scenes, and Isolated Playwright Visual QA Passed (Optional `reef_crab_matriarch` Partial Source-Only)

Branch History: Phase 1 isolated core built on `feat/blackmarsh-vasan` (`6ac4203c`), merged onto `master` (`09b7687b`), followed by Phase 2 sequential integration on `master`.

Author / Reviewer: Primary agent (same-agent reconnaissance, planning, authoring, and verification disclosed; independent review pending)

*(Grill Q1–Q4 user-approved and locked in [`GRILL_DECISIONS.md`](GRILL_DECISIONS.md): Both Slice 1 Coastal Raider Crisis & Omens + Slice 2 Vasan Succession Crisis in Phase 1; Ragnar's Signet Ring true optional lead via additive `0913` hub hook; Multi-path deterministic succession with Honor Holmgang yield & bounded clashes; Full L6→L10 200,000 party XP budget [80k + 120k] with noncombat parity and optional entry.)*

---

## 1. Scope and Baseline

- **Source authority & license:**
  - Setting text & maps: *Blackmarsh* by **Robert S. Conley** (copyright 2011, Bat in the Attic Games, CC BY 4.0), anchored to [`docs/adventures/blackmarsh/intake/extracted/Blackmarsh_Ver_11.rtf.txt`](../intake/extracted/Blackmarsh_Ver_11.rtf.txt) (`story/Blackmarsh/Blackmarsh_Ver_11.rtf`, SHA-256 `852316ea8141f6f935ea3fba168fcffb3d544ee7b229874a3afb9c3e84274d5b`), [`SOURCE_REVIEW.md`](../SOURCE_REVIEW.md), [`SOURCE_COVERAGE.md`](../SOURCE_COVERAGE.md), and [`BM24_RECONCILIATION.md`](../BM24_RECONCILIATION.md). Originals under `story/Blackmarsh/` are untouched.
  - Rules authority: **only** `rules/SRD_CC_v5.2.pdf` (CC BY 4.0; verbatim attribution preserved in [`NOTICE`](../../../../NOTICE)). No SRD 5.1, SRD 5.2.1, unlicensed books, or Wizards trademarks.
- **Integration mode & save compatibility:**
  - Phase 1 builds a **100% isolated Vertical Core & Authoring Package** on branch `feat/blackmarsh-vasan` inside `c:\Users\big10\projects\tactical-engine-vasan` while sequential integration (`master`) and Raven (`../tactical-engine-raven`) run concurrently.
  - Zero edits to `map-visualizer/**`, `assets_index.json`, `map-visualizer/public/**`, root/campaign `PLAN.md`, `CAPABILITIES.md`, `coverage.json`, `SOURCE_COVERAGE.md`, shared `main.py`, `models.py`, `game*.py`, `combat*.py`, `campaign_*.py`, `borders_api.py`, `legacy_api.py`, `adventure/district*.py`, `adventure/k1_factions.py`, `adventure/k3_travel.py`, or any Borders/Legacy/Raven/historical frozen files.
  - Designed to plug seamlessly into **Schema-13** (`State9`, `k1_factions`, `k3_travel`) during later sequential integration with zero breaking save changes.
- **Intended party, entry levels & progression:**
  - Target arc band: **Levels 6–10** (provisional target in `BM24_RECONCILIATION.md`; optional entry alongside Borders `0407+`, Atacyl's Legacy `0918`/`1214`, and Raven `1807` without prerequisite gates).
  - Exact SRD 5.2 XP thresholds (`rules/SRD_CC_v5.2.pdf` p. 23, already implemented in `engine-backend/adventure/progression.py`):
    - **L6:** `14,000 XP/hero` (`56,000` party XP for 4 heroes)
    - **L7:** `23,000 XP/hero` (`+9,000/hero` = `+36,000` party XP from L6)
    - **L8:** `34,000 XP/hero` (`+11,000/hero` = `+44,000` party XP; **80,000 party XP** for L6→L8)
    - **L9:** `48,000 XP/hero` (`+14,000/hero` = `+56,000` party XP)
    - **L10:** `64,000 XP/hero` (`+16,000/hero` = `+64,000` party XP; **120,000 party XP** for L8→L10; **200,000 party XP** total L6→L10)
  - Supports arbitrary legal 1–4 hero parties across all 12 SRD classes; noncombat diplomacy, scouting, sabotage, and yield-duels maintain XP parity with combat.
- **Canonical Names, Provenance & Hard Design Locks:**
  - **Castle Taldane (`2505`):** Canonical spelling `Castle Taldane` (`SOURCE_REVIEW.md` L72); retain PDF alias `Castle Taldene` in provenance metadata.
  - **Gamla (`blackmarsh.hex.2509`):** Canonical key `blackmarsh.hex.2509` (`SOURCE_REVIEW.md` L66); retain PDF alias `2508` in provenance metadata.
  - **No Invented Mandatory Succession Winner:** Never force one scripted ruler on Castle Taldane. Persist NPC identities, allegiances, deaths, and political resolutions (`Ragnar`, `Yngvar`, `Kalfvald`, `Hamdir`, `Egil`, `Bjarni`) so backing Ragnar, backing Yngvar, brokering a Daretop accord, or leaving succession contested all resolve deterministically and durably.
  - **Authored Water Travel — No Ship-to-Ship Naval Combat Engine & No Giant-Army Spawns:** Never invent a ship-combat system and never spawn 150 raiders (`1406`) or 200 garrison troops (`2505`) into one tactical battle. Model large forces via authored coastal charter legs, `2015` supply sabotage, warning/interception, parley/holmgang duels, and bounded 3-stage skirmishes matching `k3_travel.LargeForceState`.
  - **Explicit Trigger-on-Hook Clocks:** `"plans to raid at sunrise"` (`1406`) and Daretop's aging-chief succession crisis (`2704`) stay `dormant` until discovered/triggered (`hook_triggered`) and advance strictly on committed rounds (never wall-clock time).
  - **Exact SRD 5.2 Stats (No Downscaling):** `Chief Yngvar` (`Ftr12`) and `King Ragnar the Ringless` (`Ftr9`) keep formidable high-tier martial profiles; diplomacy, reconnaissance, holmgang duels, faction leverage, and withdrawal are real paths alongside combat.
  - **Cross-Arc Exclusions:** Zero edits to `0913` Castle Blackmarsh files (any jeweler signet-ring lead uses an additive hub-hook descriptor in `vasan_operations.py` + `INTEGRATION_HANDOFF.md`). Leave Smoking Bay / Viz (`0909`/`1112`/`2416`/`2114`/`2410`/`2714`), Raven/Bloodcrusher (`2306`/`2207`), and `0912` Fishing Island (owned by Borders) out of Vasan runtime scope.

---

## 2. Source Coverage: Core & Adjacent Vasan Locales

| Hex / Source Key | RTF Anchor | Locked Source Facts | Authored Additions (Labeled Adaptation) | Scope Role |
| --- | --- | --- | --- | --- |
| **`1406` Egil Longhair's Raiding Fleet** (`blackmarsh.hex.1406`) | L324–325 | Two Vasan longships drift in current resting after hard sailing; 75 warriors per ship; chief **Egil Longhair** (`Ftr8`); **plans to raid at sunrise**. | Coastal charter/skiff leg (`leg.bm.*`), dormant `clock.bm.1406.sunrise_raid` (`hook_triggered`), 3-stage bounded `LargeForceState` (`2015` supply sabotage → anchorage vanguard landing/skiff intercept → command-galley parley / duel / flagship strike). Never spawns 150 units or ship combat. | Core (Slice 1) |
| **`2015` Vasan Supply Guards** (`blackmarsh.hex.2015`) | L365–366 | **10 Vasan Vikings** (`HD 1`) stand guard over supplies for the return voyage of Egil Longhair's fleet (`1406`). | Hidden shingle supply cove; scouting approach (`k3_travel.TravelApproachContext`), quiet theft/sabotage or bounded guard skirmish (`Warrior Infantry` + `Berserker` lookout, max 6–8 tactical actors, living survivors can yield/flee), cutting Egil's raid morale & delaying dawn strike. | Core (Slice 1) |
| **`2411` Ysby** (`blackmarsh.hex.2411`) | L388–391 | Fishing hamlet; Pop 80, Man (Vasan), Align N; Ruler **Chief Bjarni** (`Ftr5, N`); Resource: Fish. Founded 200 yr ago by impoverished clan; served as Vasa refugee waystation before Castle Taldane. | Coastal entry harbor & resupply pier, Bjarni's non-partisan clan briefing, harbor boat charter hub, rumor/fact gathering (`rumor.bm.08`), and witness reporting. | Adjacent Hub (Slice 1) |
| **`1515` Tavis's Shrine to Mannann** (`blackmarsh.hex.1515`) | L332–333 | Island shrine to sea god **Mannann** maintained by **Tavis** (`Clr8`). Holy duty to aid shipwreck survivors; keeps small single-mast sailing boat to search waters. | Safe coastal sanctuary/healing/restoration counter (non-Cleric parity), rescue-sailor intel on Egil's drift (`1406`) and Sheltered Bay caches (`2015`), and Mannann's sea-ward blessing/scroll stock. | Adjacent Context (Slice 1) |
| **`2707` Kostbera's Seeress Hut** (`blackmarsh.hex.2707`) | L412–413 | Deserted island except single driftwood hut; **Kostbera**, Vasan seeress; trades driftwood-and-seaweed fire omen readings for food and supplies. | Supply-ledger trade (`rations_days` or gp provision pack) yielding deterministic omen readings that unlock hooks (`1406` dawn clock warning, `2704` Kalfvald's failing heart, `2505` lost royal seal) without fabricating false facts. | Adjacent Context (Slice 1) |
| **`2706` Giant-Crab Hunting Island** (`blackmarsh.hex.2706`) | L410–411 | Island crawling with **giant crabs** (`3 HD`); longships from Daretop (`2704`), Castle Taldane (`2505`), Gamla (`2509`), and Ysby (`2411`) hunt them for dangerous sport. | Tidal reef hunting grounds; exact SRD 5.2 **Giant Crab** (`3d8` = 3 HD, CR 1/8, `Amphibious`, `Claw` + `Grappled` DC 11) tidal swarms & clan hunting trial earning Vasan martial renown across all four settlements. | Adjacent Sport / Trial (Slice 1 or 2 — Grill Q1) |
| **`2505` Castle Taldane & King Ragnar** (`blackmarsh.hex.2505`) | L394–399; Rumor 8 (L134, T) | **King Ragnar the Ringless** (`Ftr9, N`), 200 Vasan men. Grandfather fled Grand Kingdom conquest of Vasa; dreams of reconquest while struggling to survive. Lost royal signet ring when finger cut off in Castle Blackmarsh raid; spends days in drunken stupor beating his dogs; rumor places ring in Castle Blackmarsh jeweler's shop. | Outer Sea-Gate, Mead-Hall, and Kennel Yard; bounded huscarl guard + optional signet-ring restoration arc (additive `0913` hub hook descriptor — Grill Q2); holmgang duel, loyalty rally, or deposition paths without spawning 200 troops. | Core (Slice 2) |
| **`2509` Gamla & Chief Yngvar** (`blackmarsh.hex.2509`; PDF alias `2508`) | L400–403 | Pop 405, Man (Vasan), Align N; Ruler **Chief Yngvar** (`Ftr12, N`); Resource: Farm. Protected by west swamp; fertile prosperous land. Yngvar criticizes Ragnar at every turn; considering whether to challenge him or raise a rebellion. | Gamla Thingstead & Palisade Approach; parley/debate with Yngvar, backing challenge vs rebellion vs mediation, bounded Thingstead holmgang duel & huscarl clash, and persistent outcome tracking (`yngvar_stance`, `rebellion_committed`). | Core (Slice 2) |
| **`2704` Daretop Succession** (`blackmarsh.hex.2704`) | L406–409 | Pop 415, Man (Vasan), Align N; Ruler **Chief Kalfvald** (`Ftr8, N`); Resource: Farm. Supplies much food for Castle Taldane. Kalfvald is aging past prime, fiercely loyal to Ragnar, will aid him vs Yngvar. Son **Hamdir** (`Ftr7`) does not share father's loyalties; Kalfvald's death drastically alters Ragnar's power balance. | Granary Wharf & Aging Chief's Hall; dormant `clock.bm.2704.daretop_succession` (`hook_triggered`), Kalfvald medical/honor support vs natural/combat death state, Hamdir parley/bribe/duel/accord routes, and grain-supply pledge to Taldane, Gamla, or neutrality. | Core (Slice 2) |
| **`blackmarsh.rumor.08`** | L134 | *"King Ragnar's grip on the throne of Castle Taldane is weak. Civil war is about to ensue (T)."* | Registered in K1 knowledge ledger (`canonical_truth="true"`) distinguishing heard tavern/dock rumor from witnessed political crisis & filed reports. | Knowledge Lock |

---

## 3. Existing Engine Reuse vs. Phase 1 Deliverables

### Already Shipped in Codebase (Reused Read-Only)
- **L1–L12 Advancement & Class/Spell Rules (`adventure/progression.py`, `srd/c5_l6_12_classes.py`, `srd/c5_l4_l6_spells.py`):** Exact L6–L10 XP table, +3/+4 PB, all 12 SRD classes, L3–L6 spells, Extra Attack, Indomitable, Heroic Warrior, Blessed Strikes, Evasion, Reliable Talent, Sculpt Spells, etc.
- **K1 & K3 Schema-13 Foundation (`adventure/k1_factions.py`, `adventure/k3_travel.py`):** `FactionLedgerState`, `KnowledgeDeclaration`, `WitnessReportSpec`, `adjusted_service_cost_gp`, `TravelLedgerState`, `TravelLegSpec`, `AwayClockSpec` (`hook_triggered`), `LargeForceState` / `LargeForceStageSpec`, `CampRestOutcome` (`Tiny Hut`, `Rope Trick`, `Alarm`, `Goodberry`, `Create Food and Water`), `SupplyLedger`.
- **Existing SRD 5.2 Blocks (`srd/creatures_borders.py`):** `WARRIOR_VETERAN` (p. 334), `GLADIATOR` (p. 286), `KNIGHT` (p. 299), `SCOUT` (p. 319), `GUARD` / `GUARD_CAPTAIN` (p. 293), `NOBLE` (p. 309), `TOUGH` / `TOUGH_BOSS` (p. 329), `BANDIT` / `BANDIT_CAPTAIN` (pp. 258–259).
- **Text Validation & Equipment Contracts:** `adventure/text_assets.py`, `scripts/text_assets.py`, `adventure/rewards.py`, `gear.py`, `srd/w7_equipment.py`, `adventure/district_state.py` (`Bindings`), `adventure/district_presentation.py` (`Presentation`).

### Phase 1 Exclusive Deliverables (Zero Shared Edits)
1. **SRD 5.2 Creatures & Trait Resolvers (`engine-backend/srd/creatures_vasan.py` + `tests/test_creatures_vasan.py`):**
   - Exact unmodified SRD 5.2 blocks (`rules/SRD_CC_v5.2.pdf`): `GIANT_CRAB` (p. 347), `BERSERKER` (p. 260), `WARRIOR_INFANTRY` (pp. 333–334), `PRIEST` (p. 313), `DRUID` (p. 279), `PIRATE` & `PIRATE_CAPTAIN` (p. 311), plus read-only reuse of Borders humanoid blocks.
   - X1-documented named Vasan leaders (transparently built on SRD 5.2 Humanoid/Champion-tier martial templates — never downscaled): `EGIL_LONGHAIR` (`Ftr8`, CR 6), `KING_RAGNAR` (`Ftr9`, CR 7, drunken-stupor vs rallied-signet state modifiers), `CHIEF_YNGVAR` (`Ftr12`, CR 9, formidable duel/warlord profile), `CHIEF_KALFVALD` (`Ftr8`, CR 5/6 aging veteran), `HAMDIR` (`Ftr7`, CR 5), `CHIEF_BJARNI` (`Ftr5`, CR 3), and `TAVIS_MANNANN` (`Clr8`, CR 5 clerical ally/warden).
   - Pure resolvers: `GiantCrab` Claw Grapple (escape DC 11), `Berserker` `Bloodied Frenzy` (Advantage on attacks & saves while Bloodied), `Warrior Infantry` `Pack Tactics`, `Holmgang` honor-duel yield thresholds, and `Supply Sabotage` raid-strength disruption.
2. **X2 Balance Review (`engine-backend/adventure/vasan_balance.py` + `tests/test_vasan_x2_balance.py` + `docs/adventures/blackmarsh/vasan/X2_BALANCE_REVIEW.md`):**
   - Deterministic seeded Monte Carlo harness across 4+ distinct L6–L10 party compositions (Canonical Quartet, No-Cleric Martial/Arcane, Paladin/Bard/Druid/Warlock, Heavy-Frontline/Skirmisher) and tactical regimes (`2015` sabotaged vs unweakened `1406` sunrise raid, `2706` Giant Crab tidal pack, `2505`/`2509`/`2704` holmgang duel vs bounded skirmish vs safe withdrawal/parley).
3. **Narrative, Contracts, Reviewed Catalogs & Standalone Runtime:**
   - `GRILL_DECISIONS.md`, `MANUSCRIPT.md`, `CONTRACTS.md`, `EXPECTATIONS.json`, `proposed_bindings.json`, `proposed_presentation.json`
   - `docs/writing/blackmarsh-vasan*.md` + `content/text/blackmarsh_vasan*.yaml` (passing `scripts/text_assets.py`)
   - `engine-backend/adventure/vasan_operations.py` + `engine-backend/adventure/fixtures/development/blackmarsh_vasan*.yaml`
   - `tests/test_vasan_operations.py`, `tests/test_vasan_routes.py`, `tests/test_vasan_integration_contracts.py`
4. **Art Audit & Sequential Integration Handoff Gate:**
   - `docs/adventures/blackmarsh/vasan/ART_SPECS.md` (auditing indexed reusable sprites vs needed `giant_crab`, Vasan leader portraits, and coastal scenes — zero `assets_index.json` edits)
   - `docs/adventures/blackmarsh/vasan/INTEGRATION_HANDOFF.md` (exact surgical merge patches for Schema-13 K1/K3 registration, `0913` signet-ring hub hook, `campaign_packages.py` + `map-visualizer/`, art sync, live Playwright verification, and Honest Verification Scope Matrix).

---

## 4. Asset Reuse Audit (Read-Only Against `assets_index.json`)

- **Reusable Indexed Sprites/Scenes (Zero New Commissions Needed):**
  - Humanoid raiders, infantry, berserkers, guards, and NPC stand-ins during standalone testing can reuse `fighter`, `human_male_fighter_two_handed_sword`, `river_bandit`, `bandit_short_sword`, `cleric`, `human_female_cleric`, and `ranger`.
  - Coastal hub backdrop baseline: `blackmarsh/harbor.png` (`0913` departure reference only).
- **Missing Art Specified in `ART_SPECS.md` (Source-Only Staging Optional Post-Tests):**
  - **Combatant Sprite (`asset-creation`):** `giant_crab` (`idle`/`attack`/`defend`/`hit` 8-dir `2048×256` RGBA + `384×512` portrait) and optional `vasan_berserker` / `vasan_huscarl`.
  - **NPC Portraits (`384×512`):** `King Ragnar the Ringless`, `Chief Yngvar`, `Egil Longhair`, `Chief Kalfvald`, `Hamdir`, `Chief Bjarni`, `Seeress Kostbera`, `Tavis of Mannann`.
  - **Scene/Map Paintings (`1536×1024` RGB):** Vasan coastal arc map, Ysby harbor, Tavis's shrine, Kostbera's driftwood hut, Giant-Crab shoals, `2015` supply cove, `1406` Egil's longships anchorage, Castle Taldane mead-hall, Gamla Thingstead, Daretop steading.

---

## 5. Division of Labor (A / B / C) & Dependencies

| Task ID | Status | Deliverable & Exclusive Files | Role | Depends On | Acceptance Evidence | Reviewer |
| --- | --- | --- | --- | --- | --- | --- |
| **V0** | **Done** | Reconnaissance & `docs/adventures/blackmarsh/vasan/PLAN.md` | A | Grounding sources & SRD 5.2 PDF | Source facts/locks verified; exact SRD pages read; isolated worktree active. | A (same-agent) |
| **V1** | **Done** | Focused Grill & `docs/adventures/blackmarsh/vasan/GRILL_DECISIONS.md` | A + User | V0 | User answers to Q1–Q4 locked before any authoring or runtime coding. | User + A |
| **V2** | **Done** | `engine-backend/srd/creatures_vasan.py` + `tests/test_creatures_vasan.py` | A | V1 | Exact SRD 5.2 stats/citations & trait/duel resolvers passing isolated pytest (7/7). | A (same-agent) |
| **V3** | **Done** | `engine-backend/adventure/vasan_balance.py`, `tests/test_vasan_x2_balance.py`, `X2_BALANCE_REVIEW.md` | A / B | V2 | 8,800 deterministic Monte Carlo trials across 4 L6–10 builds & tactical/diplomatic regimes passing pytest (4/4). | A (same-agent) |
| **V4** | **Done** | `MANUSCRIPT.md`, `CONTRACTS.md`, `EXPECTATIONS.json`, `proposed_bindings.json`, `proposed_presentation.json`, `docs/writing/blackmarsh-vasan.md`, `content/text/blackmarsh_vasan_slice1.yaml` + `slice2.yaml`, `vasan_operations.py`, dev YAML, operation/route/contract tests | A writing + A review + B tests | V1, V2, V3 | `scripts/text_assets.py` PASS (82 approved assets); atomic ops, all 4 succession outcomes, trigger-on-hook clocks, Schema-13 round-trip, live `GameSession` combat rehearsal, and `EXPECTATIONS.json` parity passing pytest (14/14). | A (same-agent) |
| **V5** | **Done** | `ART_SPECS.md`, `INTEGRATION_HANDOFF.md` | A | V4 | Asset audit complete; surgical merge checklist & Verification Scope Matrix verified; zero edits to `assets_index.json`. | A (same-agent) |
| **V6** | **Done** | Final isolated verification & local `[skip ci]` commit on `feat/blackmarsh-vasan` | A / B | V2–V5 | All 25 Vasan pytest tests (isolated `ENGINE_DATA_DIR`/`--basetemp`/`cache_dir`), `text_assets.py` (82 assets), `check_invariants.py`, and `git diff --name-only master` exclusivity clean. | A (same-agent) |
| **V7** | **Done** | Phase 2 sequential integration on `master`: shared Schema-13 K1/K3 registries (`k1_factions.py`, `k3_travel.py`), live combat trait wiring (`creatures_legacy.py`, `combat.py`, `srd/saves.py`, `game.py`, `game_monsters.py`), `campaign_arcs_vasan.py` + `loc.bm.harbor` signet hook + Tavis `1515` services, `VasanArcWorkspace` UI (`RegionalArcPanels.tsx`, `CampaignHUD.tsx`), native `giant_crab` + `vasan_berserker` + `vasan_huscarl` `4×8` sprites + portraits + `8/8` leader portraits + `10/10` scenes synced in `assets_index.json` (`784` keys), `?check=` demos, and isolated Playwright Check B/C + Slice 1/2 normal-UI playtest (`scripts/qa_vasan_live.py`). | A / B / C | V6 | `scripts/verify.py --changed` (`3,576` passed, `3` skipped), post-final-edit targeted backend suites + `scripts/verify.py --without-backend`, and `68` live Playwright shots (`0` console/HTTP/broken-image errors, every PNG inspected via `read_file`). | A (same-agent) |

**Critical path:** `V0 -> V1 -> V2 -> V3 -> V4 -> V5 -> V6 (Phase 1 merged 09b7687b) -> V7 (Phase 2 sequential integration, sprites, & live QA done)`.

---

## 6. Acceptance Matrix (Phase 1 Isolated & Phase 2 Integrated Gate)

| Scope / Check | Planned Method | Status |
| --- | --- | --- |
| SRD 5.2 exact stats (`Giant Crab`, `Berserker`, `Warrior Infantry`, `Priest`, `Druid`, `Pirate`, `Pirate Captain`) & X1 Vasan leaders | `tests/test_creatures_vasan.py` + `tests/test_vasan_live_combat_traits.py` verifying PDF page numbers, `block_for_any`, Claw Grapple 2-claw cap, Bloodied Frenzy (attacks + saves), Pack Tactics, Parry, Holmgang yield, Ragnar stupor, and `?check=` demos | **PASS** |
| X2 L6–L10 lethality, duel, crab pack, and supply-sabotage balance | `tests/test_vasan_x2_balance.py` running 8,800 deterministic seeded trials across 4 builds | **PASS (4/4)** |
| Succession branches (Ragnar, Yngvar, Daretop accord, Contested), trigger-on-hook clocks, fail-forward raid, Schema-13 round-trip, live `campaign_arcs_vasan` integration, Tavis services, `0913` harbor signet hook, manual save/branch reload | `tests/test_vasan_operations.py`, `tests/test_vasan_routes.py`, `tests/test_vasan_integration_contracts.py`, `tests/test_vasan_campaign_integration.py`, `tests/test_campaign_regional_arcs.py` | **PASS** |
| Text catalog digests & editorial review | `scripts/text_assets.py` + documented writing/continuity review in `docs/writing/blackmarsh-vasan.md` | **PASS (82/82)** |
| Art packages, asset sync, frontend build/lint & invariants | `scripts/sync_assets.py --write` (`784` indexed assets), `scripts/qa_fixtures.py --write` (`136` demo aliases), `scripts/verify.py --without-backend` | **PASS** |
| Live isolated Playwright Check B/C & normal-UI Slice 1 + Slice 2 playtest (`scripts/qa_vasan_live.py`, ports `3093`/`8093`, disposable `ENGINE_DATA_DIR`) | `4` yaws × `4` poses for `giant_crab`, `vasan_berserker`, `vasan_huscarl`; 3:4 Initiative HUD portraits; all `8/8` leader portraits & `10/10` scenes; `2706`/`2015`/`2704` live 3D battles & holmgang; `1515` Tavis services; `0913` harbor signet hook; Thingstead settlement (`1440×900` & `1280×720`) | **PASS (0 errors; all PNGs read)** |

---

## 7. Current Status Snapshot (13 December 2026 — Done vs. Missing)

### Done (Verified on `master`)
- **Backend mechanics & campaign integration:** Shared Schema-13 K1/K3 registries (`k1_factions.py`, `k3_travel.py`), live SRD 5.2 / X1 combat trait resolution (`creatures_vasan.py`, `creatures_legacy.py`, `combat.py`, `srd/saves.py`, `game.py`, `game_monsters.py`), `campaign_arcs_vasan.py` mounted in `campaign_packages.optional_arc_packages()` & `campaign_arcs.py` (with `loc.bm.harbor` additive signet hook and `1515` Tavis restoration + class-legal scrolls), `8,800`-trial X2 balance harness (`vasan_balance.py`), and `82/82` reviewed text assets.
- **Visualizer UI & art packages:** `VasanArcWorkspace` & `VasanSuccessionCard` (`RegionalArcPanels.tsx`, `CampaignHUD.tsx`), synced `assets_index.json` (`784` keys) + `map-visualizer/public/assets/`, native `giant_crab`, `vasan_berserker`, and `vasan_huscarl` `4×8` `2048×256` pose sheets + `384×512` portraits wired into `UnitKind` / `SPECIAL_DEMOS` / live spawns, all `8/8` leader `384×512` portraits (including medieval bareheaded redo of `chief_bjarni_portrait.png`), and all `10/10` Vasan scenes/coast-map paintings.
- **Live visual & interactive verification:** Isolated Playwright QA (`scripts/qa_vasan_live.py`) covering Check B (4 yaws × 4 poses for all 3 combatant sprites), Check C (3:4 portraits in Initiative HUD + all 8 leader portraits), and Slice 1 + Slice 2 normal-UI journeys at `1440×900` & `1280×720` with `0` console/HTTP/broken-image errors and every captured PNG inspected via `read_file`.

### Still Missing / Deferred
- **Vasan artwork:** **Complete (`4/4` combatant sprite packages including Large `2×2` `reef_crab_matriarch`, `8/8` leader portraits, `10/10` scenes/map).** On 13 December 2026, `reef_crab_matriarch` (`--target-height 190`, `4×8` `2048×256` RGBA binary-alpha pose sheets + `384×512` portrait) passed Check A, was indexed in `assets_index.json` (`798` keys) and wired into `UnitKind` / `?check=reef_crab_matriarch` / `VASAN_STANDIN_KINDS`, and passed live isolated Playwright Check B (4 yaws + 3 poses) and Check C (3:4 HUD inspect portrait, `0` errors).
- **Independent non-author semantic review & hosted CI:** Same-agent authoring/verification disclosed; hosted GitHub Actions CI remains intentionally un-triggered until 2027-01-01 (`[skip ci]` local commits only).

---

Blackmarsh text and cartography: Robert S. Conley, copyright 2011, Bat in the Attic Games; CC BY 4.0 ([SOURCE_REVIEW.md](../SOURCE_REVIEW.md)).

Rules attribution: [NOTICE](../../../../NOTICE).

This work includes material from the System Reference Document 5.2 (“SRD 5.2”) by Wizards of the Coast LLC, available at https://www.dndbeyond.com/srd. The SRD 5.2 is licensed under the Creative Commons Attribution 4.0 International License, available at https://creativecommons.org/licenses/by/4.0/legalcode.

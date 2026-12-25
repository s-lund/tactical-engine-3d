# Blackmarsh — Smoking Bay Exploration & Viz (L8–12) — Arc Plan & Delivery Record

Status: **Core Arc & Bespoke Art Waves 1–3 Complete & Live-Verified (18 December 2026)** — Integrated on `master`

Author / Reviewer: Primary agent (same-agent reconnaissance, planning, authoring, implementation, and verification disclosed; independent non-author review pending). User authorized proceeding autonomously with recommended defaults (`2026-12-13`).

---

## 1. Scope and Baseline

- **Source authority & license:**
  - Setting text & maps: *Blackmarsh* by **Robert S. Conley** (copyright 2011, Bat in the Attic Games, CC BY 4.0), anchored to [`docs/adventures/blackmarsh/intake/extracted/Blackmarsh_Ver_11.rtf.txt`](../intake/extracted/Blackmarsh_Ver_11.rtf.txt), [`SOURCE_REVIEW.md`](../SOURCE_REVIEW.md), [`SOURCE_COVERAGE.md`](../SOURCE_COVERAGE.md), and [`BM24_RECONCILIATION.md`](../BM24_RECONCILIATION.md). Originals under `story/Blackmarsh/` are untouched.
  - Rules authority: **only** `rules/SRD_CC_v5.2.pdf` (CC BY 4.0; verbatim attribution preserved in [`NOTICE`](../../../../NOTICE)). No SRD 5.1, SRD 5.2.1, unlicensed books, or Wizards trademarks.
- **Intended party, entry levels & XP budget:**
  - Target arc band: **Levels 8–12** (provisional target in `BM24_RECONCILIATION.md`; optional entry alongside Borders, Legacy, Raven, and Vasan without prerequisite locks).
  - Exact SRD 5.2 XP thresholds (`rules/SRD_CC_v5.2.pdf` p. 23, `engine-backend/adventure/progression.py`):
    - **L8:** `34,000 XP/hero` (`136,000` party XP for 4 heroes)
    - **L9:** `48,000 XP/hero` (`+14,000/hero` = `+56,000` party XP)
    - **L10:** `64,000 XP/hero` (`+16,000/hero` = `+64,000` party XP; **`120,000` party XP for L8→L10**)
    - **L11:** `85,000 XP/hero` (`+21,000/hero` = `+84,000` party XP)
    - **L12:** `100,000 XP/hero` (`+15,000/hero` = `+60,000` party XP; **`144,000` party XP for L10→L12**; **`264,000` party XP total L8→L12**)
  - Supports arbitrary legal 1–4 hero parties across all 12 SRD classes; noncombat diplomacy, underwater salvage, ritual resonance, lunar escort, and stealth survey maintain XP parity with combat.
- **Hard Design Locks (`GRILL_DECISIONS.md`):**
  1. **Both Slices Delivered Together (10 Hexes):**
     - **Slice 1 — Western Bay & Sunken Wrecks (L8→L10, `120,000` party XP):** `1107` King Neptar's Funeral, `0909` Maelstrom & Water Elemental, `1112` Sunken Imperial Treasure Fleet, `1816` Sunken Ochre Empire Expedition, `2618` Ochre Empire Search Ship (plus `0913` Castle Blackmarsh Harbor / Viz Club departure & trade hooks).
     - **Slice 2 — Azure Court, Lunar Viz & Abyssal Mysteries (L10→L12, `144,000` party XP):** `2114` Mermaids & Moonlit Viz, `2410` Six Submerged Viz Pillars, `2416` Azure King's Grottos, `2714` Rebuilding Crystalline Skeleton, `1914` Sleeping Dragon Turtle.
  2. **Zero Downscaling of Exact SRD 5.2 Creatures:**
     - `Dragon Turtle` (`1914`, CR 17, 356 HP, AC 20, Steam Breath DC 19 `16d6` Fire bypassing underwater Resistance, p. 278) is **never downscaled**. Because the source states it is *sleeping*, stealth survey, barnacle-viz harvest, peaceful Draconic/Aquan tribute parley, and safe withdrawal are first-class routes alongside the lethal unmodified CR 17 battle.
     - `Water Elemental` (CR 5, p. 334), `Giant Shark` (CR 5, p. 350), `Hunter Shark` (CR 2, p. 353), `Reef Shark` (CR 1/2, p. 356), `Giant Octopus` (CR 1, p. 349), `Merfolk Skirmisher` (CR 1/8, p. 305), `Merrow` (CR 2, p. 305), `Chuul` (CR 4, p. 270), `Plesiosaurus` (CR 2, p. 355), `Harpy` (CR 1, p. 294), `Archmage` (CR 12, p. 302), and `Stone Golem` (CR 10, p. 327) remain exact unmodified SRD 5.2 blocks.
     - Source-specific high-HD / named figures (`0909` 16 HD Maelstrom Water Elemental, `1112` 12 HD Giant Sea Serpent, `2416` Azure King Ftr12 & Sapphire Enchantress Mu12, `1107` King Neptar Ftr4, `2114` Mermaids HD 1 charm, `2618` Lord Travvarn Ftr7 & Archon Devers Clr5, `2714` Rebuilding Crystalline Skeleton) are explicitly tagged `is_x1_adaptation=True` with transparent SRD 5.2 templates.
  3. **No Ship-to-Ship Naval Combat Engine & No 300-Merman Army Spawns:**
     - Maritime travel uses `k3_travel` coastal charter legs (`TravelMode = "coastal_charter"`), diving-depth preparation (`Water Breathing`, `Water Walk`, `Freedom of Movement`, diving bells / breath-holding), and bounded tactical arenas (<= 8 combatants).
  4. **Explicit Source vs. Adaptation Separation (`SOURCE_REVIEW.md` L78):**
     - `2410` Six Submerged Viz Pillars and `2714` Rebuilding Crystalline Skeleton have open functions in the RTF; their mechanical resonance tiers and lunar/clock reconstruction stages are explicitly labeled adaptations in contracts, text, and code.
  5. **Epistemic Truth Locks:**
     - `rumor.bm.07` (*Lord Mazardan offers 1,000 gp for viz*): **`partial`** — he actually offers **200 gp per Viz** (`RTF L133`).
     - `rumor.bm.14` (*Strange maelstrom in western Smoking Bay with treasure at bottom*): **`true`** (`RTF L140`).
     - `rumor.bm.17` (*Myrmidons of Sarrath leading an invasion force into Blackmarsh*): **`false`** — `2618` is a single search vessel looking for the lost `1816` expedition (`RTF L143, L355, L404`).
  6. **Schema-13 Persistence Lock:**
     - Preserves `CURRENT_SCHEMA = 13` and all frozen historical package pins (`opening`, `undercastle@3`, `lower_works`, `blackmarsh_botanical@1`), persisting Smoking Bay state, Viz ledger, and Lunar calendar via `ArcStore` sidecar + Schema-13 `State9` sync without breaking any legacy saves.

---

## 2. Source Coverage: All 10 Smoking Bay Locales & Rumors

| Hex / Source Key | RTF Anchor | Locked Source Facts | Authored Additions (Labeled Adaptation) | Slice |
| --- | --- | --- | --- | --- |
| **`0909` Maelstrom & Water Elemental** (`blackmarsh.hex.0909`) | L216; Rumor 14 (L140, T) | Large water elemental (`16 HD`) preys on unwary ships sucking them into a giant maelstrom; half-mile shallow seabed basin littered with wrecked ships and treasures. Slew King Neptar's son (`1107`). | Rough-water vortex crossing (DC 15 Athletics or `Water Walk`/`Freedom of Movement` or `2410` pillar calming); live underwater 3D battle with X1 Maelstrom Elder Elemental (16 HD, CR 9) + Water Elementals using real SRD 5.2 **Whelm**, **Freeze**, **Water Form**, and **Underwater Combat**; once-only seabed treasure & Viz crate salvage. | Core (Slice 1) |
| **`1107` King Neptar's Funeral** (`blackmarsh.hex.1107`) | L284 | Underwater grotto home to 86 mermen (`HD 1`) ruled by **King Neptar** (`Ftr4`), holding funeral for Neptar's son slain by the `0909` water elemental. | Diplomatic funeral observance / condolence offering (respecting Aquan/Tongues/Persuasion); reveals `0909` maelstrom eye currents & grants Neptar's reef-lance/trident aid (`+1` Piercing maritime spears) + Azure Court letter of introduction (`2416`). Never spawns 86 units. | Related (Slice 1) |
| **`1112` Sunken Imperial Treasure Fleet** (`blackmarsh.hex.1112`) | L286 | Seabed holds sunken remains of last Bright Empire treasure galleys; gold, adamant, and sealed crates of Viz; guarded by school of sharks (`2 HD`) and giant sea serpent (`12 HD`). | Deep-water wreck dive (60 ft depth; breath/Water Breathing gate); stealth salvage from outer hulls vs live underwater 3D battle against Reef/Hunter/Giant Sharks + X1 Giant Sea Serpent (12 HD, CR 8, Constrict); yields sealed Imperial Viz crates, adamant ingots, and Imperial manifest. | Core (Slice 1) |
| **`1816` Sunken Ochre Empire Expedition** (`blackmarsh.hex.1816`) | L355 | Bottom of lagoon holds remains of ship sent 5 years ago by Grand Kingdom's rival, the **Ochre Empire**, to scout Blackmarsh; chests of bribery gold and valuable expedition supplies. | Lagoon dive (40 ft); Chuul / Giant Octopus wreck scavengers or quiet salvage; recovers bribery chests, expedition supplies, and sealed Ochre scouting ledger tying directly to `2618` and refuting `rumor.bm.17`. | Related (Slice 1) |
| **`2618` Ochre Empire Search Ship** (`blackmarsh.hex.2618`) | L404; Rumor 17 (L143, F) | Ochre Empire ship sailing toward Blackmarsh searching for the lost `1816` expedition; commanded by **Lord Travvarn** (`Ftr7, L`, myrmidon of Church of Sarrath, Dragon God) & **Archon Devers** (`Clr5, L`). | Maritime parley/hailing leg; present `1816` logs/evidence (peaceful treaty, gold/supply exchange, or diplomatic warning), bluff/misdirect, or bounded boarding skirmish (Travvarn + Devers + 4 marine infantry). Refutes `rumor.bm.17` in K1 knowledge ledger. | Related (Slice 1) |
| **`2114` Mermaids & Moonlit Viz** (`blackmarsh.hex.2114`) | L374 | Idyllic island; 5 mermaids (`HD 1, charm`) place seashells in crystal pool; on night of **full moon** they collect shells turned into Viz (`4d6`) and journey to Azure Lord's hall (`2416`). | Driven by deterministic **28-day Lunar Calendar** (`elapsed_rounds`); Luring Song Charm save (DC 11 WIS) on careless approach; wait-for-full-moon camp option; peaceful observation & escort of full-moon pilgrimage to `2416` earns Azure Court standing + Viz tithe, or hostile raid incurs court enmity. | Related (Slice 2) |
| **`2410` Six Submerged Viz Pillars** (`blackmarsh.hex.2410`) | L386; `SOURCE_REVIEW.md` L78 | Six 20-ft carved black pillars on top of a shallow bank with compartments on the ends where Viz can be inserted. | Explicitly labeled adaptation: progressive Viz insertion (`2` / `4` / `6` Viz) activates Bright Empire harmonic array — Tier 1 (`2` Viz): calms bay currents + grants 24-hr `Water Breathing` & Swim blessing; Tier 2 (`4` Viz): disrupts `0909` vortex surge & maps `2714` faultline; Tier 3 (`6` Viz): destabilizes `2714` Crystalline Skeleton's reconstruction lattice. | Related (Slice 2) |
| **`2416` Azure King's Grottos** (`blackmarsh.hex.2416`) | L392 | Seamount rising to 15 ft below surface; grottos down 80 ft of **Azure King** (`Ftr12`, 300 mermen) and advisor **Sapphire Enchantress** (`Mu12, Merman`, current lover of Wizard of the Isle `1309`). | Bounded underwater court (never 300 mermen); diplomatic audience weighted by `1107` funeral aid, `0909` maelstrom slaying, and `2114` pilgrimage escort; Viz-trade & Wizard-of-the-Isle (`1309`) intel treaty, underwater martial champion trial, or full high-tier royal confrontation. | Core (Slice 2) |
| **`2714` Rebuilding Crystalline Skeleton** (`blackmarsh.hex.2714`) | L414; `SOURCE_REVIEW.md` L78 | Strange bubbles foam the surface; 100 ft down, giant crystalline skeleton pieces grow more complete in recent reports. | Explicitly labeled adaptation: `hook_triggered` + lunar-surge reconstruction clock (`partial` → `coalescing` → `complete`); deep dive (100 ft); survey & shatter early (partial CR 8) or attenuate via `2410` 6-Viz harmonic, or face fully rebuilt CR 11 Crystalline Colossus (Bludgeoning vulnerability + Force/Slow). | Related (Slice 2) |
| **`1914` Sleeping Dragon Turtle** (`blackmarsh.hex.1914`) | L363 | A sleeping dragon turtle (`11 HD`) has drifted into the Sheltered Bay. | Exact unmodified SRD 5.2 **Dragon Turtle** (CR 17, 356 HP, p. 278) — NEVER downscaled! Quiet stealth survey & shell-barnacle Viz harvest while asleep, Draconic/Aquan tribute parley (offer gold/Viz to steer it away from shipping or deter Ochre/raiders), safe withdrawal, or true unmodified CR 17 boss battle. | Related (Slice 2) |
| **Viz Economy & `0913` Trade Hooks** | L43–46, L133, L250–259 | Viz casts spells without slot loss (`N` Viz for level `N`), worth `100 gp` toward magic item creation; Mazardan offers `200 gp` (Rumor 7 partially false); Viz Club (`1,000 gp` non-member fee) & Emporium trade magic items. | Deterministic `VizLedger` + Viz-powered slotless casting in exploration & combat + Mazardan `200 gp/Viz` exchange (with Rumor 7 partial-truth discovery) + Viz Club auction/crafting commission bench (underwater gear, piercing weapons, diving potions, L3–L5 scrolls). | Core Engine |

---

## 3. New Engine Mechanics Required First (Delivered Before Arc Wiring)

1. **Underwater Exploration & Combat Rules (`engine-backend/srd/underwater.py`, wired live into `combat.py`, `combat_preview.py`, `game.py`, `game_monsters.py`, `pathfinding.py`, `models.py`):**
   - Exact SRD 5.2 **Underwater Combat** (p. 16): Impeded melee weapons (Disadvantage unless Swim Speed, Freedom of Movement, or Piercing), Impeded ranged weapons (auto-miss beyond normal range; Disadvantage within normal range), universal underwater **Fire Resistance** (with explicit bypass flag for `Dragon Turtle` Bite/Steam Breath p. 278 and `Steam Mephit` Steam Breath p. 305).
   - Exact SRD 5.2 **Swimming** (p. 189): +1 extra foot per foot moved (+2 in Difficult Terrain) unless creature has a Swim Speed or `Freedom of Movement`; rough-water DC 15 Athletics helper.
   - Exact SRD 5.2 **Suffocation [Hazard]** (p. 189): Hold breath `1 + CON_mod` minutes (min 30 sec = 5 rounds); choking/out-of-breath adds `+1` Exhaustion level at end of each turn (death at 6); regaining breath removes all suffocation Exhaustion.
2. **Viz Economy & Item Powers (`engine-backend/adventure/viz_economy.py`):**
   - Typed `VizLedger` tracking physical Viz units by form/source with idempotent once-only claim IDs.
   - Slotless Viz spellcasting (`spend_viz_for_spell(level)` — `N` Viz for spell level `N`, `1..6`, RTF L46) and magic-item crafting credit (`100 gp/Viz`, RTF L46), Mazardan `200 gp/Viz` sale (Rumor 7, L133), Viz Club membership/auction entry (`1,000 gp` or discovery invite, L250/259), and `2410` Pillar resonance power tiers.
3. **Lunar & Calendar Triggers (`engine-backend/adventure/lunar_calendar.py`):**
   - Deterministic 28-day lunar cycle computed strictly from committed `elapsed_rounds` (`14,400` rounds/day) + configurable campaign lunar offset.
   - Exact phase names, illumination %, Full Moon detection (days 14–15), rounds-until-next-Full-Moon calculator, and `2114` / `2714` / `2410` lunar event hooks.
4. **Exact SRD 5.2 Aquatic & Elemental Creatures (`engine-backend/srd/creatures_smoking_bay.py`):**
   - All exact SRD 5.2 blocks (`Water Elemental`, `Dragon Turtle`, `Merfolk Skirmisher`, `Merrow`, `Reef Shark`, `Hunter Shark`, `Giant Shark`, `Giant Octopus`, `Plesiosaurus`, `Chuul`, `Harpy`, `Archmage`, `Stone Golem`) + X1-documented Smoking Bay bosses/leaders + live combat trait resolvers (`Whelm`, `Freeze`, `Water Form`, `Steam Breath`, `Blood Frenzy`, `Tentacles/Ink Cloud`, `Harpoon Pull`, `Luring Song`, `Crystalline Reconstruction`).

---

## 4. Division of Labor (A / B / C) & Dependencies

| Task | Status | Deliverable | Role | Depends On | Acceptance Evidence |
| --- | --- | --- | --- | --- | --- |
| **SB0** | **Done** | Source intake check, SRD 5.2 PDF verification, `PLAN.md`, `GRILL_DECISIONS.md` | A | Grounding sources & SRD 5.2 PDF | All 10 hexes & exact SRD pages verified; isolated worktree active. |
| **SB1** | **Done** | `srd/underwater.py`, `adventure/viz_economy.py`, `adventure/lunar_calendar.py` + live combat wiring + unit tests | A | SB0 | Exact SRD 5.2 underwater rules (`test_underwater_rules.py` 6/6), Viz slotless cast/trade/craft & 28-day lunar cycle (`test_viz_and_lunar.py` 4/4) PASS. |
| **SB2** | **Done** | `srd/creatures_smoking_bay.py` + `game_smoking_bay.py` live `game.py`/`game_initiative.py`/`combat.py` trait wiring + tests | A | SB1 | 13 exact SRD 5.2 blocks + 10 X1 adaptations + live Whelm/Freeze/Steam Breath/Blood Frenzy/Parry (`test_creatures_smoking_bay.py` 3/3) PASS. |
| **SB3** | **Done** | `adventure/smoking_bay_balance.py` + `tests/test_smoking_bay_x2_balance.py` + `X2_BALANCE_REVIEW.md` | A / B | SB2 | 4,400 deterministic Monte Carlo trials across 4 L8–L12 party builds × 11 encounter/regime cells verifying underwater prep deltas and unmodified CR 17 Dragon Turtle lethality (`test_smoking_bay_x2_balance.py` 2/2) PASS. |
| **SB4** | **Done** | `docs/writing/blackmarsh-smoking-bay.md`, `content/text/blackmarsh_smoking_bay_slice1.yaml` (16 approved) + `slice2.yaml` (13 approved), `adventure/smoking_bay_operations.py`, dev YAML fixtures + tests | A | SB1–SB3 | `scripts/text_assets.py` PASS (29/29 approved); all 10 hexes, lunar full-moon trigger, Viz pillars, Azure Court, Crystalline Skeleton, Dragon Turtle, exact L8→L12 XP parity (`264,000` party XP) PASS. |
| **SB5** | **Done** | Campaign & UI integration: `k1_factions.py`, `k3_travel.py`, `campaign_arcs_smoking_bay.py`, `campaign_arcs.py`, `campaign_packages.py`, `campaign_api_models.py`, `RegionalArcPanels.tsx`, `CampaignHUD.tsx`, `lib/campaign.ts`, `app/page.tsx`, `ART_SPECS.md`, `INTEGRATION_HANDOFF.md` | A / B | SB4 | `test_smoking_bay_campaign_integration.py` (2/2) & `test_campaign_regional_arcs.py` (5/5) PASS; live 3D underwater combat arena + withdrawal + settlement verified. |
| **SB6** | **Done** | Static/lint/tsc/invariant checks, live isolated Playwright visual playtest (ports `3097`/`8097`, disposable `ENGINE_DATA_DIR`), screenshot inspection (`read_file`), closeout docs (`PLAN.md`, `learnings/`), local `[skip ci]` commit | A | SB5 | All 7 live Playwright screenshots inspected via `read_file` with 0 console/HTTP/image/overflow errors; `scripts/text_assets.py`, `scripts/check_invariants.py`, `tsc --noEmit`, ESLint, and 29/29 backend tests PASS. |
| **SB7a** | **Done** | Bespoke Art Waves 1–2: 6/6 bespoke 16:9 scene plates, `water_elemental` (`32/32` PASS + portrait + `?check=water_elemental`), `dragon_turtle` (`32/32` PASS + portrait + `?check=dragon_turtle` + live `1914` 3D combat), `giant_sea_serpent` & `crystalline_skeleton` portraits wired | A | SB6 | `scripts/sync_assets.py`, `scripts/check_invariants.py`, `tsc --noEmit`, `pytest`, and isolated Playwright visual QA (`19` PNGs inspected via `read_file`, 0 console/HTTP/broken-image/overflow errors) PASS. |
| **SB7b** | **Done** | Bespoke Art Wave 3 (M1–M3): completed 4-pose 8-dir sheets (`32/32` PASS) for `giant_sea_serpent`, `crystalline_skeleton`, `azure_king`, and `sapphire_enchantress` + portraits + `?check=` demos; 6/6 remaining scene plates & regional chart (`smoking_bay_chart-v1.png`, `0913`, `1107`, `1816`, `2618`, `2714`); bespoke portraits for `thil_cowled`, `king_neptar`, `lord_travvarn`, `archon_devers`, and `smoking_bay_mermaid` | A | SB7a | `scripts/verify.py --without-backend` PASS (`1,810/1,810` image decodes, `17/17` freezes), backend pytest PASS, and isolated Playwright Check B/C + Slice 1/2 campaign & live 3D `1112`/`2714` boss combats inspected via `read_file` with 0 console/HTTP/image/overflow errors. |

---

## 5. Current Status Snapshot (18 December 2026 — Done vs. Not Done)

### Done (Shipped & Verified)
- **Engine Mechanics (SRD 5.2 Grounded & Live-Wired):**
  - Reusable **Underwater Combat** (p. 16), **Swimming**, and **Suffocation** (p. 189) in `engine-backend/srd/underwater.py` and `engine-backend/game_smoking_bay.py`, wired into live combat resolution (`combat.py`, `combat_preview.py`, `game.py`, `game_initiative.py`, `game_monsters.py`, `pathfinding.py`).
  - Deterministic **Viz Economy** (`engine-backend/adventure/viz_economy.py`): idempotent Viz ledger, slotless casting (`N` Viz = level `N`), `100 gp/Viz` crafting, Mazardan `200 gp/Viz` exchange, Viz Club entry, and `2410` Six Submerged Pillars resonance tiers.
  - Deterministic **28-day Lunar Calendar** (`engine-backend/adventure/lunar_calendar.py`) derived purely from committed `elapsed_rounds`.
  - **13 exact unmodified SRD 5.2 aquatic/elemental stat blocks** (`Water Elemental` p. 334, unmodified CR 17 `Dragon Turtle` p. 278, Sharks, Merfolk, Merrow, Giant Octopus, Plesiosaurus, Chuul, Harpy, Archmage, Stone Golem) + **10 X1 adaptations** in `engine-backend/srd/creatures_smoking_bay.py`.
- **Full 10-Hex Arc Content, Campaign Persistence & Visualizer:**
  - All 10 Smoking Bay hexes (`0909`, `1107`, `1112`, `1816`, `2618`, `2114`, `2410`, `2416`, `2714`, `1914`) plus `0913` Castle Blackmarsh Harbor / Viz Club trade hooks delivered across Slice 1 & Slice 2 (`adventure/smoking_bay_operations.py`, `campaign_arcs_smoking_bay.py`, `optional_arc_packages()`), with exact L8→L12 XP parity (`264,000` party XP) for combat and noncombat routes.
  - Schema-13 `k1_factions` & `k3_travel` integration (`faction.bm.azure_court`, `faction.bm.ochre_empire`, `faction.bm.viz_club`, Rumors 7/14/17 truth locks, hook-triggered clocks), preserving `CURRENT_SCHEMA = 13` and all frozen historical pins.
  - **29/29** approved player-facing text assets (`content/text/blackmarsh_smoking_bay_slice1.yaml` & `slice2.yaml`).
  - Painted-CRPG visualizer workspace (`SmokingBayArcWorkspace` in `RegionalArcPanels.tsx`, `CampaignHUD.tsx`) + live underwater combat HUD badge (`GameState.underwater` / `underwater_depth_feet`).
- **X2 Quantitative Balance Proof:**
  - **4,400** deterministic seeded Monte Carlo combat trials (`adventure/smoking_bay_balance.py`, [`X2_BALANCE_REVIEW.md`](X2_BALANCE_REVIEW.md)) across 4 L8–L12 party builds confirming underwater prep gains, `2410` pillar scaling, and unmodified CR 17 `Dragon Turtle` lethality.
- **Bespoke Art Waves 1–3 (Indexed, Synced & Visually Verified Live):**
  - **11/11** bespoke 16:9 site scene plates + **1/1** bespoke Smoking Bay regional chart (`smoking_bay_chart-v1.png`, `harbor_viz_club_0913-v1.png`, `neptar_grotto_1107-v1.png`, `maelstrom_0909-v1.png`, `imperial_fleet_1112-v1.png`, `ochre_lagoon_1816-v1.png`, `ochre_ship_2618-v1.png`, `mermaid_lagoon_2114-v1.png`, `viz_pillars_2410-v1.png`, `azure_grottos_2416-v1.png`, `crystalline_trench_2714-v1.png`, `dragon_turtle_1914-v1.png`).
  - **6/6** bespoke 4-pose 8-direction boss/named combatant sprite packages + `384×512` 3:4 HUD portraits + `?check=` demos + Check B/C live visual verification: **`water_elemental`**, **`dragon_turtle`**, **`giant_sea_serpent`**, **`crystalline_skeleton`**, **`azure_king`**, and **`sapphire_enchantress`** (with live 3D campaign combat verified at `0909`, `1112`, `1914`, and `2714`).
  - **11/11** bespoke `384×512` 3:4 Smoking Bay NPC/boss portraits wired in `campaign_arcs_smoking_bay.py` (including `thil_cowled`, `king_neptar`, `lord_travvarn`, `archon_devers`, `smoking_bay_mermaid`, `azure_king`, `sapphire_enchantress`, `giant_sea_serpent`, `crystalline_skeleton`, `water_elemental`, `dragon_turtle`).

### Not Done (Remaining / Optional)
- **Minor aquatic/supporting combatant sprites (currently using verified stand-ins in `SMOKING_BAY_STANDIN_KINDS`):** sharks (`reef_shark`, `hunter_shark`, `giant_shark`), `chuul`, `plesiosaurus`, `giant_octopus`, `merfolk_skirmisher`, `merrow`, `harpy`, `stone_golem`, plus combat sprites for `king_neptar`, `lord_travvarn`, `archon_devers`, and `smoking_bay_mermaid` (all have bespoke portraits wired).
- **Independent non-author review & earned L8→L12 continuity replay:** current live Playwright QA exercised a seeded L8 quartet across all 10 hexes, lunar transitions, Viz trade, and live 3D combat (`0909`, `1112`, `1914`, `2714`); full earned L1→L8→L12 carry-over playtest and independent non-author review remain open.

---

Blackmarsh text and cartography: Robert S. Conley, copyright 2011, Bat in the Attic Games; CC BY 4.0 ([SOURCE_REVIEW.md](../SOURCE_REVIEW.md)).

Rules attribution: [NOTICE](../../../../NOTICE).

This work includes material from the System Reference Document 5.2 (“SRD 5.2”) by Wizards of the Coast LLC, available at https://www.dndbeyond.com/srd. The SRD 5.2 is licensed under the Creative Commons Attribution 4.0 International License, available at https://creativecommons.org/licenses/by/4.0/legalcode.

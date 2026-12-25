# Blackmarsh — Ostrobard Heartland & Dragonbane (L5–10) — Arc Plan & Delivery Record

Status: **Shipped & Verified (25 December 2026)** — Integrated optional Blackmarsh campaign arc spanning all 7 Ostrobard Heartland & Dragonbane hexes (`1305`, `1002`, `1103`, `1503`, `1302`, `1506`, `1706`), complete with 4-pose 8-direction combatant sprite maps as foundations for 3D modelling, full `scripts/verify.py --without-backend` pass, 101 passing Ostrobard/regional/contract backend tests, and isolated live Playwright visual playtesting.

Author / Reviewer: Primary agent (same-agent reconnaissance, planning, authoring, implementation, art QA, and live verification disclosed; user authorized proceeding autonomously with reasonable defaults on `2026-12-25`).

---

## 1. Scope and Baseline

- **Source authority & license:**
  - Setting text & maps: *Blackmarsh* by **Robert S. Conley** (copyright 2011, Bat in the Attic Games, CC BY 4.0), anchored to [`docs/adventures/blackmarsh/intake/extracted/Blackmarsh_Ver_11.rtf.txt`](../intake/extracted/Blackmarsh_Ver_11.rtf.txt), [`SOURCE_REVIEW.md`](../SOURCE_REVIEW.md), and [`SOURCE_COVERAGE.md`](../SOURCE_COVERAGE.md). Originals under `story/Blackmarsh/` remain untouched.
  - Rules authority: **only** `rules/SRD_CC_v5.2.pdf` (CC BY 4.0; verbatim attribution preserved in [`NOTICE`](../../../../NOTICE)). No SRD 5.1, SRD 5.2.1, unlicensed books, or Wizards trademarks.
- **Intended party, entry levels & XP budget:**
  - Target arc band: **Levels 5–10** (optional entry from Castle Blackmarsh `0913` alongside Borders, Legacy, Raven, Vasan, and Smoking Bay without prerequisite locks).
  - Exact SRD 5.2 XP thresholds (`rules/SRD_CC_v5.2.pdf` p. 23, `engine-backend/adventure/progression.py`):
    - **Slice 1 — River & Heartland Defense (L5→L7, 4 hexes: `1305`, `1002`, `1103`, `1503`):** budgets `40,000` party XP across full combat, Rednut-lure, Centaur parley/recovery, banquet storytelling, and witness debriefing routes.
    - **Slice 2 — Camden Iron, Ethanfeld & the Dragonbone Peaks (L7→L10, 3 hexes: `1302`, `1506`, `1706`):** budgets `80,000` party XP across iron-mine defense, Dragonbane expedition outfitting, charred-roc reconnaissance, and staged/tactical Roc resolution.
    - Supports arbitrary legal 1–4 hero parties across all 12 shipped SRD 5.2 classes (L1–L12 progression & L0–L6 spells already shipped); noncombat diplomacy, herding, Rednut lure, and Dragonbane reconnaissance maintain XP parity with combat.
- **Hard Design Locks ([`GRILL_DECISIONS.md`](GRILL_DECISIONS.md)):**
  1. **Both Slices Delivered Together (7 Hexes):**
     - **Slice 1 (`blackmarsh_ostrobard_slice1`, L5–L7):** `1305` Muncaester & Duke Caedwine, `1002` Wedmor Cattle Settlement (Lord Octa), `1103` Centaur Cattle Rustlers, `1503` Hippogriffs at Egbert's Farm.
     - **Slice 2 (`blackmarsh_ostrobard_slice2`, L7–L10):** `1302` Camden Iron Mines (Lord Varxis), `1506` Ethanfeld & the Dragonbane Company (Lord Ingwold), `1706` Rocs & the Dead Young Dragon.
  2. **Zero Downscaling of Unmodified SRD 5.2 Creatures:**
     - `Centaur Trooper` (CR 2, p. 269), `Hippogriff` (CR 1, p. 295), `Griffon` (CR 2, p. 292), and `Roc` (CR 11, 248 HP, Gargantuan `4×4`, p. 317) keep exact verbatim SRD 5.2 stats and signature traits (`Trampling Charge`, `Flyby`, `Rend` Claw Grapple, `Talons` Grapple/Restrained DC 19, `Swoop` drop).
     - Large source groups (16 Centaurs at `1103`, 9 Hippogriffs at `1503`, 20 Dragonbane men at `1506`, 4 feeding Rocs at `1706`) are **never** dumped into a single instant-TPK mob: bounded tactical vanguards (`<= 5` foes), peaceful parley/lure routes, and Ethanfeld ridge-flare distraction isolating a single territorial CR 11 Roc preserve true danger alongside fair player agency.
  3. **Canonical Names & Epistemic Truth Locks:**
     - **Duke Caedwine (`1305`):** Canonical spelling `Duke Caedwine` per `SOURCE_REVIEW.md` L72 (retaining RTF/PDF alias `Caedwin` in metadata).
     - **`rumor.bm.05`** (*"The Duke of the Ostrobards is noted for his wild parties (T)"*): **`true`**.
     - **`rumor.bm.15`** (*"The Ostrobards are having trouble with attacks by hippogriffs (T)"*): **`true`**.
     - **`rumor.bm.20`** (*"The Duke of the Ostrobards is going to hold a grand tourney the first in the Blackmarsh region (F)"*): **`false`** — strictly guarded against promotion to `verified_true`; explicitly refutable at Muncaester (`1305`).
     - **`2105` Scytheback & `1309` Mountain That Fell:** Referenced strictly as verified field lore (`fact.bm.1706.dragon_carcass`) preparing hooks for the future *Dragon Alliances & the Mountain* arc — never spawns Scytheback or Wizard of the Isle here.
  4. **Schema-13 & Baseline Save Compatibility Lock:**
     - Preserves `CURRENT_SCHEMA = 13`, all frozen historical packages (`17/17` freezes), and 100% backward compatibility with all existing baseline SQLite fixtures (`regional_borders`, `regional_vasan`, `regional_smoking_bay`), reusing canonical `faction.bm.ostrobards` (`BLACKMARSH_FACTIONS` stays at 12) and gating new Ostrobard K1/K3 group completeness cleanly so pre-Ostrobard saves load and upgrade losslessly.
  5. **Full 8-Direction Sprite Maps as 3D Modelling Foundations:**
     - Commissions complete 4-pose (`idle`, `attack`, `defend`, `hit`) 8-direction `2048×256` RGBA binary-alpha sprite sheets + `384×512` 3:4 HUD portraits for all four signature Ostrobard creatures (`centaur_trooper`, `hippogriff`, `griffon`, `roc`), plus `5` Ostrobard lord/NPC portraits and `8` bespoke `1536×1024` scene/map paintings.

---

## 2. Source Coverage: All 7 Ostrobard Locales & Rumors

| Hex / Source Key | RTF Anchor | Locked Source Facts | Authored Additions (Labeled Adaptation) | Slice |
| --- | --- | --- | --- | --- |
| **`1305` Muncaester & Duke Caedwine** (`blackmarsh.hex.1305`) | L302–307; Rumors 5 (T), 20 (F) | Pop 895, Man (Ostrobard), Lawful, Market; Duke Caedwine (`Ftr4, L`); island at confluence of Rednut River & River Eamont; market in farm produce, furs, exotic herbs; great girth & wild banquets; agents recruit new arrivals to tell tales ("will not take no for an answer"). | Island wharf & Duke's Banquet Hall; compulsory warm-spirited Banquet summons (storytelling earns Ostrobard standing, banquet Long Rest, and verifies `rumor.bm.05`); recognizes Borders `0702` Muncaester caravan ledger (`fact.bm.0702.muncaester_ledger`) for bonus reward; Steward refutes `rumor.bm.20` (no grand tourney); K1-discounted Market outfitter (Pyrocantha armor salve, Rednut baskets, rations, potions). | Slice 1 (Hub) |
| **`1002` Wedmor Cattle Settlement** (`blackmarsh.hex.1002`) | L276–279 | Pop 255, Man (Ostrobard), Lawful, Ruler Lord Octa (`Ftr5, L`), Resource: Cattle. Autumn roundup slaughters bulls & old stock; salted meat shipped down Rednut River to Muncaester. Lord Octa seeks extra hands to aid roundup and guard against raiders and monsters. | Stockyard palisade & salting wharf; two galloping herders (`Ftr1`) arrive from `1103` activating `clock.bm.1103.centaur_rustlers`; roundup aid, salted ration restock, and `1103` debrief/settlement. | Slice 1 |
| **`1103` Centaur Cattle Rustlers** (`blackmarsh.hex.1103`) | L282–283 | Sixteen centaurs (`HD 4`) running down a herd of cattle they plan to rustle; a mile away two herders (`Ftr1`) ride at full gallop back to Wedmor (`1002`) for help. | Upland Rednut pastures; bounded engagement (never 16 at once): (a) **Sylvan/Elvish Parley & Grazing Accord** with Neutral Good Fey Centaur Captain (peaceful split of autumn pasture), (b) **Flank & Scatter Stampede** recovery, or (c) **Live 3D Vanguard Intercept** (Centaur Captain + 2 Centaur Troopers with live `Trampling Charge`!). | Slice 1 |
| **`1503` Hippogriffs at Egbert's Farm** (`blackmarsh.hex.1503`) | L326–327; Rumor 15 (T); Rednut River L89 | Flock of 9 hippogriffs (`HD 3`) landed on Egbert's farm two miles from the river; locals gathered to watch; Egbert weeps as pigs and chickens are devoured. Autumn floating rednuts along Rednut River attract hippogriffs & griffons (L89). | Farmyard & orchard two miles off Rednut; verifies `rumor.bm.15`; (a) **Rednut Basket River-Lure** (peacefully draws the flock back to the riverbanks using Rednut River lore L89), or (b) **Live 3D Farmyard Defense** (4 Hippogriffs with live `Flyby` trait, bounded flock — never 9 at once). | Slice 1 |
| **`1302` Camden Iron Mines** (`blackmarsh.hex.1302`) | L298–301 | Pop 214, Man (Ostrobard), Lawful, Ruler Lord Varxis (`Ftr8, L`), Resource: Iron. Several iron mines dot the hills to the west; Lord Varxis has his hands full keeping enough forces in the field to protect the mines. | Hill-fort & western mine adits; Varxis briefs on iron-convoy raids & highland Griffons nesting above the spoil heaps; (a) **Secure Western Mine Adit** (live 3D battle vs Griffon pair + Ironhills Raiders), (b) **Coordinate Wedmor/Ethanfeld Picket Accord** (noncombat patrol rotation), and (c) **Camden Iron Forge** (weighted iron anti-flyer bolts & +1 Dragonbane cold-iron javelins). | Slice 2 |
| **`1506` Ethanfeld & Dragonbane Company** (`blackmarsh.hex.1506`) | L328–331 | Pop 145, Man (Ostrobard), Lawful, Ruler Lord Ingwold (`Ftr6, L`), Resource: Fish. Fishing village outfitting adventurers heading east to the Dragonbone Peaks. Lord Ingwold leads 20 men known as the Dragonbane Company keeping the valley upriver clear of monsters. | Upriver outfitter hall & Dragonbone trailhead; expedition outfitting (weighted net-anchors, signal flares, fire-resistance draughts, Dragonbane rations), intelligence on `1706` five Rocs & Scytheback's missing young (`2105`), and optional Dragonbane Ridge-Volley support (abstracted signal aid that drives 3 of 4 feeding Rocs aloft — never spawning 20 allied soldiers!). | Slice 2 |
| **`1706` Rocs & the Dead Young Dragon** (`blackmarsh.hex.1706`) | L347–348; `1309` L312; `2105` L369 | Four rocs (`6 HD`) from The Mountain That Fell (`1309`) landed and feast on the remains of a sub-adult red dragon (`2105`). Three hundred yards to the east is the charred remains of a fifth Roc. | Two-zone foothill basin: (a) **300-Yard East Charred Roc Perimeter** (guaranteed safe recon verifying `fact.bm.1706.dragon_carcass` + quiet plume/scale salvage), (b) **Dragonbane Flare / Decoy Drive** scattering 3 Rocs to isolate **1 exact unmodified CR 11 Roc** (`248 HP`, live `Talons` DC 19 Grapple/Restrained + `Swoop` drop!) in live 3D combat, or (c) **Unprepared Rush** (explicitly warned lethal). Safe retreat back to the eastern ridge always available. | Slice 2 |

---

## 3. Division of Labor (A / B / C) & Dependencies

| Task | Status | Deliverable | Role | Depends On | Acceptance Evidence |
| --- | --- | --- | --- | --- | --- |
| **O0** | **Done** | Source/SRD reconnaissance, `PLAN.md`, `GRILL_DECISIONS.md` | A | Grounding docs & SRD 5.2 PDF | All 7 hexes, 3 rumors (`05`/`15`/`20`), and exact SRD pages (`269`/`292`/`295`/`317`) verified. |
| **O1** | **Done** | `srd/creatures_ostrobard.py` + `adventure/ostrobard_balance.py` + `X2_BALANCE_REVIEW.md` + live `game_monsters.py`/`srd/opportunity.py` trait wiring + tests | A | O0 | Verbatim SRD stats, live `Flyby`/`Trampling Charge`/`Rend` Grapple/`Talons`+`Swoop`, 4-comp X2 Monte Carlo balance proof passing pytest (`12/12` Ostrobard suites). |
| **O2** | **Done** | `docs/writing/blackmarsh-ostrobard.md`, `content/text/blackmarsh_ostrobard_slice1.yaml` & `slice2.yaml`, `adventure/ostrobard_operations.py`, dev YAML fixtures | A | O1 | `scripts/text_assets.py` PASS on all approved text assets; full route/clock/rumor/XP parity tests passing. |
| **O3** | **Done** | Campaign & UI integration: `k1_factions.py`, `k3_travel.py`, `campaign_regions.py`, `campaign_arc_contract.py`, `campaign_arcs_ostrobard.py`, `campaign_arcs.py`, `campaign_packages.py`, `campaign_api_models.py`, `campaign_live_checkpoint.py`, `models.py`, `game_demos.py`, `demo_catalog.py`, `OstrobardArcWorkspace.tsx`, `CampaignHUD.tsx`, `export_api_types.py --write` | A / B | O2 | All baseline SQLite fixtures + regional adapter contract (`27/27`) + Ostrobard/regional/atomic-store (`74/74`) tests PASS; TypeScript & ESLint 0 warnings. |
| **O4** | **Done** | Bespoke sprite maps & art: `4` combatant 4-pose 8-dir `2048×256` sprite packages + portraits (`centaur_trooper`, `hippogriff`, `griffon`, `roc`), `5` NPC portraits (`duke_caedwine`, `lord_octa`, `farmer_egbert`, `lord_varxis`, `lord_ingwold`), `8` `1536×1024` scenes/map, `assets_index.json` + `scripts/sync_assets.py --write` | C + A | O0, O3 | `check_sheet.py` PASS on all `16/16` sheets (`128` frames), all contact sheets visually inspected via `read_file`, `sync_assets.py --write` & `assets.test.ts` PASS. |
| **O5** | **Done** | Full verification (`scripts/verify.py --without-backend`, targeted + regional + contract backend suites) & isolated live Playwright QA (`:8094`/`:3094`) covering Check B/C for all 4 new `UnitKind`s AND normal-UI Slice 1 + Slice 2 journeys + screenshot inspection via `read_file` | A | O3, O4 | `scripts/verify.py --without-backend` PASS (`17/17` freezes); live Playwright `0` console/HTTP/broken-image/overflow errors across `1440×900` & `1280×720`, all 7 hexes, live 3D Centaur & Gargantuan CR 11 Roc combat, and `page.reload()` persistence; `PLAN.md` & `learnings/` updated. |

---

## Attribution

Blackmarsh setting and cartography: Robert S. Conley, copyright 2011, Bat in the Attic Games; CC BY 4.0 ([SOURCE_REVIEW.md](../SOURCE_REVIEW.md)).

Rules attribution: [NOTICE](../../../../NOTICE).

This work includes material from the System Reference Document 5.2 (“SRD 5.2”) by Wizards of the Coast LLC, available at https://www.dndbeyond.com/srd. The SRD 5.2 is licensed under the Creative Commons Attribution 4.0 International License, available at https://creativecommons.org/licenses/by/4.0/legalcode.

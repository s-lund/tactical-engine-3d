# Blackmarsh — Greywoods, Stardell Falls & the Halfling Shire (L5–9) — Arc Plan & Delivery Record

Status: **Complete (27 December 2026)** — Covers the Greywoods elven forest, Stardell Falls, the Planar Fire Breach (closing `rumor.bm.03`), retired-Ranger Ashdown, the Newcombe Halfling Shire (Greenton & Sack Market, Strangeholms tied to `0309`), and the Rednut River Snake Dens across all 6 locales (`0804`, `0605`, `0608`, `0610`, `0409`, `0302`), closing both `rumor.bm.03` (TRUE) and `rumor.bm.04` (FALSE), linking Strangeholms (`0409`) directly to Borders' ruined ooze keep (`0309`) and Western Wilds' `rumor.bm.01`, linking Ashdown (`0608`) to Blackoak Castle (`0407`), linking Greenton (`0610`) to Pendar's raids (`0211`), syncing Stardell Falls waterfall & Grey Ash-seed Viz directly into the campaign's shared `VizLedger`, and shipping all **29/29 bespoke 2D art assets** (`8` `1536×1024` standout architectural/landscape paintings & regional parchment map, `9` `384×512` portraits, and `3` 4-pose 8-direction `2048×256` monster sprite suites = `12` sheets / `96` frames passing `check_sheet.py` `12/12`).

Author / Reviewer: Primary agent (same-agent reconnaissance, planning, authoring, implementation, art QA, and live verification disclosed).

---

## 1. Scope and Baseline

- **Source authority & license:**
  - Setting text & maps: *Blackmarsh* by **Robert S. Conley** (copyright 2011, Bat in the Attic Games, CC BY 4.0), anchored to [`docs/adventures/blackmarsh/intake/extracted/Blackmarsh_Ver_11.rtf.txt`](../intake/extracted/Blackmarsh_Ver_11.rtf.txt), [`SOURCE_REVIEW.md`](../SOURCE_REVIEW.md), and [`SOURCE_COVERAGE.md`](../SOURCE_COVERAGE.md). Original files under `story/Blackmarsh/` remain untouched.
  - Rules authority: **only** `rules/SRD_CC_v5.2.pdf` (CC BY 4.0; verbatim attribution preserved in [`NOTICE`](../../../../NOTICE)). No SRD 5.1, SRD 5.2.1, unlicensed books, or Wizards trademarks.
- **Intended party, entry levels & XP budget:**
  - Target arc band: **Levels 5–9** inside the shipped `MAX_ADVANCEMENT_LEVEL = 12` engine cap (optional entry from Castle Blackmarsh `0913` via `optional_arc_packages()`, zero prerequisite lock).
  - Exact SRD 5.2 XP thresholds (`rules/SRD_CC_v5.2.pdf` p. 23, `engine-backend/adventure/progression.py`):
    - **L5:** `6,500 XP/hero` (`26,000` party XP)
    - **L7:** `23,000 XP/hero` (`+16,500/hero` = **`66,000` party XP for Slice 1 L5→L7**)
    - **L9:** `48,000 XP/hero` (`+25,000/hero` = **`100,000` party XP for Slice 2 L7→L9**; **`166,000` party XP total L5→L9**)
  - Supports any legal 1–4 hero SRD 5.2 party across all 12 shipped classes (L1–L12 progression, L0–L6 spells, Spell Scrolls, and Viz slotless casting). Noncombat mediation at Greenton & Sack Market, Holms Water seepage containment, Ashdown retired-Ranger boundary muster, Stardell Falls zenith diplomacy, elven sluice-rune rift sealing at the Planar Fire Breach, and Rednut River burrow-smoke convoy guidance maintain **100% XP parity** with direct combat.
- **Hard Design & Compatibility Locks ([`GRILL_DECISIONS.md`](GRILL_DECISIONS.md)):**
  1. **Zero Downscaling of Verbatim SRD 5.2 Stat Blocks:**
     - `Fire Elemental` (CR 5, Large `2×2` Elemental, AC 13, 93 HP `11d10+33`, Speed 50, Resist B/P/S, Immune Fire/Poison & Exhaustion/Grappled/Paralyzed/Petrified/Poisoned/Prone/Restrained/Unconscious, `Fire Aura` 10-ft end-of-turn `1d10` Fire + **burning**, `Fire Form`, `Water Susceptibility` `1d6` Cold per 5 ft in water / gallon splashed, Multiattack 2× `Burn` +6 `2d6+3` Fire + **burning**, pp. 281–282).
     - `Salamander` (CR 5, Large `2×2` Elemental, AC 15, 90 HP `12d10+24`, Speed 30 / Climb 30, Cold Vulnerability, Fire Immunity, `Fire Aura` 5-ft end-of-turn `2d6` Fire, Multiattack 2× `Flame Spear` +7 melee/20–60 ft `2d8+4` Piercing + `2d6` Fire or replace one with `Constrict` DC 15 STR `2d6+4` Bludgeoning + `2d6` Fire + **Grappled** escape DC 14 + **Restrained**, p. 318).
     - `Giant Constrictor Snake` (CR 2, Huge `3×3` Beast, AC 12, 60 HP `8d12+8`, Speed 30 / Swim 30, Blindsight 10, Multiattack `Bite` +6 reach 10 ft `2d6+4` Piercing + `Constrict` DC 14 STR within 10 ft `2d8+4` Bludgeoning + **Grappled** escape DC 14, p. 347).
     - `Giant Venomous Snake` (CR 1/4, Medium `1×1` Beast, AC 14, 11 HP `2d8+2`, Speed 40 / Swim 40, `Bite` +6 reach 10 ft `1d4+4` Piercing + `1d8` Poison, p. 351).
     - `Swarm of Venomous Snakes` (CR 2, Medium `1×1` Swarm, AC 14, 36 HP `8d8`, Speed 30 / Swim 30, Resist B/P/S, Swarm Immunities, `Bites` +6 `1d8+4` [or `1d4+4` Bloodied] Piercing + `3d6` Poison, p. 359).
     - Reused verbatim unmodified blocks (zero duplication): `Ochre Jelly` (CR 2, p. 309) & `Black Pudding` (CR 4, pp. 262–263) from `srd/creatures_borders.py`; `Griffon` (CR 2, p. 292) & `Hippogriff` (CR 1, p. 295) from `srd/creatures_ostrobard.py`; `Bandit Captain` (CR 2, pp. 258–259) & `Pirate` (CR 1, p. 311) from `srd/creatures_southern_frontier.py`.
  2. **Cross-Arc Continuity, Rumors & Shared VizLedger Locks:**
     - **Closes `rumor.bm.03` (TRUE)** at `0605` Planar Fire Breach: *"Be careful wandering the Greywoods, the boundary between worlds is weak there (T)"* (RTF L129, L192–193).
     - **Closes `rumor.bm.04` (FALSE)** at `0804` Stardell Falls: *"The elves have wild parties of debauchery in Castle Blackmarsh (F)"* (RTF L130, L208–213) — explicitly refuted at King Nilal & Lady Aerindel's solemn court.
     - **`0409` Strangeholms ↔ `0309` Ruined Wizard's Keep (`Borders` Slice 2) & `rumor.bm.01` (`Western Wilds`):** Recognizes `fact.bm.0309.ooze_spillover` and `fact.bm.0309.bright_empire_containment` if the party already investigated or scoured the wizard's keep, streamlines Holms Water seepage containment, and lets Mayor Holbein wryly confirm Strangeholms has no Sword of Law (`rumor.bm.01 = false`). Also supports **Mayor Holbein's Stardell Falls Painting Commission** tying `0409` directly to `0804`.
     - **`0608` Ashdown ↔ `0407` Blackoak Castle (`Borders`):** Recognizes `fact.bm.0407.rangers_multiracial_accord` and `faction.bm.rangers` standing; Councilor Neera Dane (Ftr6, retired Ranger Captain) operates under High Captain Sinerian and gladly aids Ranger friends & allies.
     - **`0610` Greenton & Sack Market ↔ `0211` King Graptar (`Western Wilds`):** Recognizes `fact.bmww.0211_graptar_base` if the party already learned of or broke King Graptar's Pendar raids targeting the Newcombe Halflings.
     - **`0804` Stardell Falls & `0605` Planar Fire Breach ↔ Shared `VizLedger`:** Syncs Stardell Falls 40-ft waterfall & Grey Ash-seed Viz (`+3` Viz at `0804` + `+2` Viz upon containing `0605`, up to `+5` Shared Viz) bidirectionally into the campaign's shared `VizLedger`.
  3. **Schema-13, Baseline SQLite Fixture & `combat_rules_v1` Compatibility Lock:**
     - Preserves `CURRENT_SCHEMA = 13`, `COMBAT_RULES_VERSION = 1`, all `17/17` historical package freezes (never touching frozen `srd/monsters.py`), `10/10` immutable restructuring SQLite baselines, and `5/5` frozen `combat_rules_v1` mid-fight replay fixtures.
     - Adds lazily-seeded `faction.bm.newcombe_shire` ("Newcombe Halfling Shire — Greenton & Strangeholms") alongside reused `faction.bm.greywood_court`, `faction.bm.rangers`, `faction.bm.ostrobards`, and `faction.bm.viz_club`; lazily seeds Greywoods & Shire K1/K3 entries only when entering or acting inside `greywoods_shire`, and extends `RegionalSnapshot` cleanly to shape `v6` with lossless `v5`/`v4`/`v3`/`v2`/`v1` historical digest verification.

---

## 2. Source Coverage: All 6 Greywoods, Stardell Falls & Halfling Shire Locales

| Hex / Source Key | RTF Anchor | Locked Source Facts | Authored Additions (Labeled Adaptation) | Slice |
| --- | --- | --- | --- | --- |
| **`0610` Greenton & Sack Market** (`blackmarsh.hex.0610`) | L198–201; `0211` L154; Town 10 L264–266 | Pop 642 Halfling, Align L, Ruler Ealdorman Paddock Ryburn, Resource Farm; chief settlement of Newcombe Halflings and major grain/produce export market; visiting merchants stay outside town in hamlet of **Sack** (named for stuffed woolsacks sat on while bidding); 20 constables led by Sheriff Barris Ironoak keep merchants in place. | Slice 1 Hub & safe fortified Long Rest; Ealdorman Paddock & Sheriff Barris briefing (recognizes cross-arc `0211` Graptar warning); **Sack Market Woolsack Dispute** (mediate fair weights/bids noncombat OR break up rogue extortionists in live 3D combat — 100% XP parity); Shire & Sack Quartermaster selling `stardell_viz_flask`, `ashdown_antivenom`, `grey_ash_ward`, `holbein_alkali_lime`, `shire_provisions`; Slice 1 Passage Warrant & optional final chronicle seal. | Slice 1 (Hub) |
| **`0409` Strangeholms** (`blackmarsh.hex.0409`) | L180–185; `0309` L166–167; `0407` L170; Rumor 01 L127 | Pop 292 Halfling, Align L, Ruler Mayor Holbein Redleaf (0-lvl, L), Resource Farm; village circling a large hill south of Holms Water; supplies food to Castle Blackoak (`0407`); Mayor Holbein & constable struggle with monsters emerging from ruined wizard keep (`0309`) to the northwest; Holbein is a skilled painter commissioned by wealthy & noble patrons. | Hill-village studio & fields: (a) **Consult Mayor Holbein** (cross-arc check on `0309` ooze keep & wry dismissal of the Strangeholms Sword-of-Law slander), (b) **Holms Water Seepage Containment** (noncombat quicklime/ditch sealing protecting Blackoak grain barns — streamlined if `0309` already studied in Borders — 100% XP parity), OR (c) **Purge Escaped Keep Oozes on Holms Ridge** (live 3D battle vs. `2×` verbatim `Ochre Jelly` + `1×` `Black Pudding` straggler from `0309`), plus (d) **Holbein's Stardell Falls Landscape Commission** linking `0409` → `0804` → `0409` for patron gold & Greywood Court favor! | Slice 1 |
| **`0608` Ashdown** (`blackmarsh.hex.0608`) | L194–197; `0407` L170–179; Rumor 09 L135 | Pop 121 Mixed (halflings, humans, dwarves, elves), Align L, Ruler Councilor Neera Dane (Ftr6, L), Resource Market; home to retired Rangers and spouses/children of active Rangers; Neera Dane leads the village council under High Captain Sinerian (`0407`) and gladly aids friends & allies of the Rangers. | Safe fortified Long Rest among Ranger kin; (a) **Meet Councilor Neera Dane** (recognizes cross-arc `0407` Ranger accord & `faction.bm.rangers` standing; briefs on Rednut snake dens & `rumor.bm.03` Greywoods planar weakness), (b) **Lead Retired-Ranger Boundary Muster** (noncombat watch coordination earning free `ashdown_antivenom` & `+16,000` XP — 100% XP parity), OR (c) **Clear the Creek-Bank Serpent Ambush** (live 3D battle vs. `1×` Huge `3×3` `Giant Constrictor Snake` + `2×` `Giant Venomous Snake` stalking the Ashdown timber ford). | Slice 1 |
| **`0804` Stardell Falls** (`blackmarsh.hex.0804`) | L208–213; Greywoods L109–111; Rumor 04 L130 | Pop 503 Elf, Align L, Ruler King Nilal (Ftr4/Mu8, L) & Queen Lady Aerindel (Ftr4/Mu8), Resource Magic; heart of the Greywoods; steadings in semi-circles around a **40-foot waterfall** rich in **Viz**; **twin shimmering grey-stone towers** (West King's Tower, East Queen's Tower) linked by a bridge; **rock-carved Temple of Silvanus behind the falls** backlit by sun/moon at zenith; Grey Ash tree seeds are a potent Viz source jealously guarded by the elves. | Slice 2 Sovereign Hub & safe fortified Long Rest + **two bespoke showpiece paintings** (Exterior Twin Towers & 40-ft Falls ↔ Interior Rock-Carved Temple of Silvanus Behind the Falls via live view toggle!): (a) **Audience on the Twin-Tower Bridge with King Nilal & Lady Aerindel** (explicitly refutes **`rumor.bm.04` FALSE**), (b) **Enter the Rock-Carved Temple of Silvanus Behind the Falls** (swaps scene art to the vaulted sanctuary behind the waterfall curtain, offers Zenith Water-Ward blessing refilling `stardell_viz_flask` & sketching study for Mayor Holbein), (c) **Seal the Waterfall & Grey Ash-Seed Viz Pact** (`+24,000` XP, `+3` Shared Viz into `VizLedger`), and (d) **Seal Greywoods & Halfling Shire Chronicle** final debrief! | Slice 2 |
| **`0605` Planar Fire Breach** (`blackmarsh.hex.0605`) | L192–193; Rumor 03 L129; Greywoods L109–111 | Weak planar wall in the elven forest; fabric of reality torn open; 48 elves fighting 12 flame demons (treat as 8 HD Fire Elementals) while several dozen more elves ring the fight to contain the wildfire. **Closes Rumor 03 (T).** | K3 large force (`force.bm.0605.planar_flame_host`: 12 flame demons) & hook-triggered clock (`clock.bm.0605.greywood_wildfire`): (a) **Scout the Torn Planar Wall & Firebreak** (verifies **`rumor.bm.03 = verified_true`**, warns of `Fire Aura`, `Burn` burning, `Water Susceptibility`, and Salamander `Cold Vulnerability`/`Constrict`), (b) **Channel Stardell Sluice-Runes & Seal the Rift** (noncombat coordination with the elven containment ring — `+34,000` XP, `+400` gp, `+2` Shared Viz — 100% XP parity), OR (c) **Break the Planar Breach Vanguard** (live 3D battle vs. `2×` verbatim Large `2×2` `Fire Elemental` CR 5 pp. 281–282 + `1×` verbatim Large `2×2` `Salamander` CR 5 p. 318 — `+34,000` XP, `+500` gp, `+2` Shared Viz!). | Slice 2 |
| **`0302` Rednut River Snake Dens** (`blackmarsh.hex.0302`) | L164–165; Rednut River L88–90 | Inside bend of the Rednut River riddled with giant snake dens (3-in-6 per 100 yds for den hole 1–4 or giant snake 5–6); floating fall rednuts attract swooping hippogriffs and griffons who also snap at unwary river travelers. | K3 clock (`clock.bm.0302.rednut_harvest_swoop`): (a) **Survey the Honeycombed Rednut River Bend** (maps burrow openings and circling nut-diving griffons), (b) **Smoke the Burrows & Guide the Rednut Raft Convoy** (noncombat Ranger rivercraft clearing barge traffic safely — `+26,000` XP, `+350` gp — 100% XP parity), OR (c) **Clear the Great River-Bend Constrictor Brood** (live 3D battle vs. `2×` verbatim Huge `3×3` `Giant Constrictor Snake` CR 2 p. 347 + `2×` verbatim `Swarm of Venomous Snakes` CR 2 p. 359 + `1×` verbatim `Griffon` CR 2 p. 292 swooping above the rednut current — `+26,000` XP, `+450` gp!). | Slice 2 |

---

## 3. New Reusable Engine Mechanics (SRD 5.2 Grounded)

1. **`Fire Elemental` `Fire Aura`, `Burn` Burning & `Water Susceptibility` (`srd/creatures_greywoods_shire.py` + `game_monsters.py` + `game_turn_effects.py`, pp. 281–282):**
   - `Burn` hit automatically applies the live `burning` condition (reusing SRD 5.2 p. 178 `burning` ticks & `Extinguish Flames` action).
   - End-of-turn `Fire Aura` deals `1d10` Fire damage + applies `burning` to every creature within 10 feet of the Fire Elemental (and `2d6` Fire damage to enemies within 5 feet of a `Salamander`, p. 318).
   - `Water Susceptibility`: when `stardell_viz_flask` prep is armed (or Cold/water splash hits), Fire Elementals take `+1d6` bonus Cold damage from water dousing per SRD 5.2 p. 282!
2. **`Giant Constrictor Snake` & `Salamander` `Constrict` Save-Grapple (`srd/creatures_greywoods_shire.py` + `game_monsters.py`, pp. 318, 347):**
   - `Giant Constrictor Snake` (`Huge 3×3`, reach 10 ft): Multiattack pairs `Bite` with `Constrict` (DC 14 STR save; failure deals `2d8+4` Bludgeoning and applies `grappled`, escape DC 14).
   - `Salamander` (`Large 2×2`): Multiattack pairs `Flame Spear` (melee 5 ft or thrown 20/60 ft returning) with `Constrict` (DC 15 STR save within 10 ft; failure deals `2d6+4` Bludgeoning + `2d6` Fire and applies `grappled` + `restrained`, escape DC 14).
3. **`Swarm of Venomous Snakes` Bloodied Bite Scaling (`srd/creatures_greywoods_shire.py` + `game_monsters.py`, p. 359):**
   - Uses `1d8+4` Piercing + `3d6` Poison while above half HP and automatically scales down to `1d4+4` Piercing + `3d6` Poison while Bloodied, with full Swarm condition immunities and B/P/S Resistances.

---

## 4. Bespoke 2D Art Roster (`29` Brand-New Assets — `~24+` Target Exceeded)

- **3 Monster 4-Pose 8-Direction `2048×256` Sprite Suites (`12` sheets = `96` frames):**
  1. `fire_elemental` (Large `2×2`, idle/attack/defend/hit + `384×512` portrait)
  2. `giant_constrictor_snake` (Huge `3×3`, idle/attack/defend/hit + `384×512` portrait)
  3. `salamander` (Large `2×2`, idle/attack/defend/hit + `384×512` portrait)
- **8 Standout `1536×1024` Architectural/Landscape Scene Paintings & Regional Map:**
  1. `greywoods_shire_map-v1.png` — Hand-painted parchment regional map (all 6 hexes + Rednut River & Greywoods)
  2. `stardell_falls_0804-v1.png` — 40-ft shimmering Viz waterfall, twin grey-stone towers connected by stone bridge, semicircular elven steadings & Grey Ash trees
  3. `silvanus_temple_falls_0804-v1.png` — Rock-carved Temple of Silvanus behind the translucent roaring cataract bathed in zenith light
  4. `planar_fire_breach_0605-v1.png` — Torn planar rift in the pale Grey Ash forest with elven archers/wardens ringing flame elementals & wildfire
  5. `ashdown_0608-v1.png` — Mixed-race retired-Ranger village green, bowyers, green cloaks & woodland cottages
  6. `greenton_sack_0610-v1.png` — Newcombe Halfling town opening onto Sack hamlet with merchants bargaining atop stuffed woolsacks & halfling constables
  7. `strangeholms_0409-v1.png` — Halfling hill-village south of Holms Water with Mayor Holbein's sunlit painter's easel & distant ruined wizard keep (`0309`)
  8. `rednut_snake_dens_0302-v1.png` — Crimson-leaved Rednut river bend honeycombed with giant snake burrows & rednuts floating on the current
- **6 Standout `384×512` (3:4) Named NPC Portraits (+ 3 Monster Portraits = `9` Portraits Total):**
  1. `king_nilal_portrait.png` (`0804` Stardell Falls)
  2. `lady_aerindel_portrait.png` (`0804` Stardell Falls)
  3. `councilor_neera_dane_portrait.png` (`0608` Ashdown)
  4. `ealdorman_paddock_portrait.png` (`0610` Greenton)
  5. `sheriff_barris_ironoak_portrait.png` (`0610` Greenton & Sack Market)
  6. `mayor_holbein_redleaf_portrait.png` (`0409` Strangeholms)
  7. `fire_elemental_portrait.png`, `giant_constrictor_snake_portrait.png`, `salamander_portrait.png`

---

## 5. Division of Labor (A / B / C) & Dependencies

| Task | Status | Deliverable | Role | Depends On | Acceptance Evidence |
| --- | --- | --- | --- | --- | --- |
| **GW0** | **Done** | Source/SRD PDF verification, `PLAN.md`, `GRILL_DECISIONS.md` | A | Grounding docs & SRD 5.2 PDF | All 6 hexes, Rumors 03 & 04, `0409↔0309`, `0608↔0407`, `0610↔0211`, VizLedger, and SRD pp. 281–282/318/347/351/359 locked. |
| **GW1** | **Done** | `srd/creatures_greywoods_shire.py`, live combat wiring (`creatures_legacy.py`, `game_monsters.py`, `srd/effects.py`, `srd/saves.py`), `adventure/greywoods_shire_balance.py`, `X2_BALANCE_REVIEW.md` + tests | A | GW0 | Verbatim SRD blocks (`Fire Elemental`, `Salamander`, `Giant Constrictor Snake`, `Giant Venomous Snake`, `Swarm of Venomous Snakes`) + live Fire Aura / Burn / Water Susceptibility / Constrict Grapple-Restrained + 3,200-trial X2 Monte Carlo proof (`100%` prepared survival across all 4 party archetypes). |
| **GW2** | **Done** | `docs/writing/blackmarsh-greywoods-shire.md`, `content/text/blackmarsh_greywoods_shire_slice1.yaml` & `slice2.yaml` (`24` approved assets), `adventure/greywoods_shire_operations.py`, dev YAML fixtures + tests | A | GW1 | `scripts/text_assets.py` PASS; all 6 hexes, Rumor 03 & 04 closure, Holbein painting chain, Stardell Falls ↔ Temple Behind the Falls toggle, and exact L5→L9 (`166,000` XP) combat/noncombat parity verified. |
| **GW3** | **Done** | Campaign & UI integration (`k1_factions.py`, `k3_travel.py`, `campaign_regions.py` v6, `campaign_arc_contract.py`, `campaign_arcs_greywoods_shire.py`, `campaign_arcs.py`, `campaign_packages.py`, `campaign_api_models.py`, `campaign_live_checkpoint.py`, `campaign_combat.py`, `campaign_manual_saves.py`, `models.py`, `game_demos.py`, `demo_catalog.py`, `GreywoodsShireArcWorkspace.tsx`, `CampaignHUD.tsx`, `export_api_types.py --write`, `qa_fixtures.py --write`) + tests | A / B | GW2 | Adapter compliance + regional arcs + B3 all `19` slices + v6 save-compat (`v5`–`v1` fallback) + Greywoods integration suites PASS; strict TS & ESLint 0 warnings. |
| **GW4** | **Done** | All **29/29** bespoke 2D assets generated, built, checked, indexed in `assets_index.json`, and synced via `scripts/sync_assets.py --write`: `3` 4-pose 8-dir `2048×256` monster sprite suites (`fire_elemental`, `giant_constrictor_snake`, `salamander` = `12` sheets / `96` frames), `9` `384×512` portraits (6 named NPCs + 3 monsters), and `8` `1536×1024` architectural/landscape paintings & regional parchment map (zero temporary stand-ins remaining) | C + A | GW0, GW3 | `12/12` `check_sheet.py` PASS + all gray/checker contact sheets inspected; `scripts/sync_assets.py --write`, `validate_assets.py`, `2,274/2,274` image decodes, and `assets.test.ts` PASS. |
| **GW5** | **Done** | Full local verification (`scripts/verify.py`: `7,748 passed, 3 POSIX skipped, 0 failed` across all `460` backend test files + `17/17` freezes, `5/5` `combat_rules_v1`, `180` demos / `60` cases, `2,274/2,274` image decodes, frontend TS/ESLint/build) & isolated live Playwright QA (`scripts/qa_greywoods_shire_live.py`, ports `:3095`/`:8095`, all `32/32` bespoke-art PNGs inspected via `read_file`); roadmap & `learnings/` closeout | A | GW3, GW4 | Full `scripts/verify.py` PASS + clean `--scope assets,frontend` PASS + live Playwright QA with all `32/32` bespoke-art PNGs inspected via `read_file` (`0` console/HTTP/broken-image/overflow errors). |

---

## Attribution

Blackmarsh setting and cartography: Robert S. Conley, copyright 2011, Bat in the Attic Games; CC BY 4.0 ([SOURCE_REVIEW.md](../SOURCE_REVIEW.md)).

Rules attribution: [NOTICE](../../../../NOTICE).

This work includes material from the System Reference Document 5.2 (“SRD 5.2”) by Wizards of the Coast LLC, available at https://www.dndbeyond.com/srd. The SRD 5.2 is licensed under the Creative Commons Attribution 4.0 International License, available at https://creativecommons.org/licenses/by/4.0/legalcode.

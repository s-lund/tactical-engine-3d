# Blackmarsh — Northeast Wilds & Crimson Hills (L7–11) — Arc Plan & Delivery Record

Status: **Complete (28 December 2026)** — Completes the four remaining original-content keyed hexes of Robert S. Conley's *Blackmarsh* (`2306`, `2203`, `2201`, `2401`) and closes the final unwired source rumor (`rumor.bm.18`, FALSE), bringing original-content Blackmarsh coverage to **74/74 original keyed hexes** (leaving only external-module dependency `1213` Witch Hill & Ramat locked per `SOURCE_REVIEW.md` L77) and **20/20 rumors**. Bridges Vasan (`2505` Castle Taldane) and Raven (`2207` Bloodcrusher Orcs, `1807` Brotherhood of the Raven), directly reuses `adventure/lunar_calendar.py` at `2201`, plugs `2401`'s 1-in-20 Viz ant eggs and star-fallen buried 10'×10'×10' cube into the **5-way bidirectional `VizLedger`** and `1309`/`1709` artifact lore, and ships **37/37 brand-new bespoke 2D assets** (`8` `1536×1024` scene paintings & regional parchment map with three live scene-variant swaps, `9` `384×512` portraits, and `5` 4-pose 8-direction `2048×256` monster sprite suites = `20` sheets / `160` frames passing `check_sheet.py` `20/20`).

Author / Reviewer: Primary agent (same-agent reconnaissance, planning, authoring, implementation, art QA, and live verification disclosed).

---

## 1. Scope and Baseline

- **Source authority & license:**
  - Setting text & maps: *Blackmarsh* by **Robert S. Conley** (copyright 2011, Bat in the Attic Games, CC BY 4.0), anchored to [`docs/adventures/blackmarsh/intake/extracted/Blackmarsh_Ver_11.rtf.txt`](../intake/extracted/Blackmarsh_Ver_11.rtf.txt), [`SOURCE_REVIEW.md`](../SOURCE_REVIEW.md), and [`SOURCE_COVERAGE.md`](../SOURCE_COVERAGE.md). Original files under `story/Blackmarsh/` remain untouched.
  - External dependency boundary (`SOURCE_REVIEW.md` L77): **`1213` Witch Hill & Ramat** remains strictly untouched (`external_dependency`, *The Ruins of Ramat* absent from supplied sources — never reconstructed).
  - Rules authority: **only** `rules/SRD_CC_v5.2.pdf` (CC BY 4.0; verbatim attribution preserved in [`NOTICE`](../../../../NOTICE)). No SRD 5.1, SRD 5.2.1, unlicensed books, or Wizards trademarks.
- **Intended party, entry levels & XP budget:**
  - Target arc band: **Levels 7–11** inside the shipped `MAX_ADVANCEMENT_LEVEL = 12` engine cap (optional entry from Castle Blackmarsh `0913` via `optional_arc_packages()`, zero prerequisite lock).
  - Exact SRD 5.2 XP thresholds (`rules/SRD_CC_v5.2.pdf` p. 23, `engine-backend/adventure/progression.py`):
    - **L7:** `23,000 XP/hero` (`92,000` party XP)
    - **L9:** `48,000 XP/hero` (`+25,000/hero` = **`100,000` party XP for Slice 1 L7→L9**)
    - **L11:** `85,000 XP/hero` (`+37,000/hero` = **`148,000` party XP for Slice 2 L9→L11**; **`248,000` party XP total L7→L11**)
  - Supports any legal 1–4 hero SRD 5.2 party across all 12 shipped classes (L1–L12 progression, L0–L6 spells, Spell Scrolls, and Viz slotless casting). Every site supports both live 3D tactical combat and noncombat/social/ritual/stealth resolution with **100% XP parity**.
- **Hard Design & Compatibility Locks ([`GRILL_DECISIONS.md`](GRILL_DECISIONS.md)):**
  1. **Zero Downscaling of Verbatim SRD 5.2 Stat Blocks:**
     - `Sprite` (CR 1/4, Tiny `1×1` Fey, AC 15, 10 HP `4d4`, Speed 10 / Fly 40, Stealth +8, `Needle Sword` +6 `1d4+4` Piercing, `Enchanting Bow` +6 40/160 ft 1 Piercing + **Charmed** until start of sprite's next turn, `Heart Sight`, `Invisibility`, p. 326) — `2203` Pixie Village canopy archers (SRD 5.2 prints `Sprite`, not `Pixie`).
     - `Treant` (CR 9, Huge `3×3` Plant, AC 16, 138 HP `12d12+60`, Speed 30, Fire Vulnerability, B/P Resistance, `Siege Monster`, Multiattack 2× `Slam` +10 `3d6+6` Bludgeoning, `Hail of Bark` +10 180 ft `4d10+6` Piercing, p. 330) — `2203` Pixie Village ancient canopy guardian.
     - `Ghost` (CR 4, Medium `1×1` Undead, AC 11, 45 HP `10d8`, Speed 5 / Fly 40 hover, Resist Acid/B/Cold/Fire/Lightning/P/S/Thunder, Immune Necrotic/Poison & Charmed/Exhaustion/Frightened/Grappled/Paralyzed/Petrified/Poisoned/Prone/Restrained, `Incorporeal Movement`, Multiattack 2× `Withering Touch` +5 `3d10+3` Necrotic, `Horrific Visage` 60-ft cone DC 13 WIS `2d6+3` Psychic + **Frightened** + 24h immunity on save, pp. 284–285) — `2201` Cursed Black-Stone Castle full-moon curse haunts.
     - `Ankheg` (CR 2, Large `2×2` Monstrosity, AC 14, 45 HP `6d10+12`, Speed 30 / Burrow 10, Darkvision 60 / Tremorsense 60, `Tunneler`, `Bite` +5 [Advantage vs Grappled] `2d6+3` Slashing + `1d6` Acid + **Grappled** escape DC 13, `Acid Spray` Recharge 6 30×5-ft Line DC 12 DEX `4d6` Acid, p. 256) — `2401` Giant Ant Warrens acid-spraying giant ant soldiers.
     - `Giant Scorpion` (CR 3, Large `2×2` Beast, AC 15, 52 HP `7d10+14`, Speed 40, Blindsight 60, Multiattack 2× `Claw` +5 `1d6+3` Bludgeoning + **Grappled** escape DC 13 + `Sting` +5 `1d8+3` Piercing + `2d10` Poison, p. 350) — `2401` Giant Ant Warrens mandible brood guards.
     - `Stone Golem` (CR 10, Large `2×2` Construct, AC 18, 220 HP `21d10+105`, Speed 30, Immune Poison/Psychic & Charmed/Exhaustion/Frightened/Paralyzed/Petrified/Poisoned, Darkvision 120, `Immutable Form`, `Magic Resistance`, Multiattack 2× `Slam` +10 `2d8+6` Bludgeoning + `2d8` Force or `Force Bolt` +9 120 ft `4d10` Force, Bonus `Slow` Recharge 5–6 DC 17 WIS, p. 327) — `2401` Buried 10'×10'×10' Cube star-fallen threshold sentinel.
     - Reused verbatim unmodified blocks (zero duplication): `ORC_BRUISER` (Tough Boss CR 4, p. 329), `ORC_BERSERKER` (Berserker CR 2, p. 260), `ORC_GUARD_VETERAN` (Warrior Veteran CR 3, p. 334), and `GLADIATOR` (CR 5, p. 286 + Orc species p. 86) from `srd/creatures_raven.py`; `WRAITH` (CR 5, pp. 339–340) from `srd/creatures_legacy.py`; `WIGHT` (CR 3, p. 338) from `srd/monsters_v5.py`.
     - One transparent X1 adaptation (`is_x1_adaptation=True`): `giant_ant_queen` (CR 6, Huge `3×3` Monstrosity strictly grounded on `Ankheg` p. 256 + `Giant Scorpion` p. 350 + `Bulette` p. 269: AC 16, 133 HP `14d10+56`, Burrow 20, Tremorsense 60, Multiattack 2× `Mandible Crush` +8 `2d8+5` Slashing + `1d8` Acid + **Grappled** escape DC 15, `Formic Acid Spray` Recharge 5–6 30×5-ft Line DC 15 DEX `6d6` Acid) — `2401` Giant Ant Queen guarding the buried cube.
  2. **Final Rumor Closure, Lunar Reuse, Cross-Arc Continuity & 5-Way `VizLedger` Locks:**
     - **Closes `rumor.bm.18` (FALSE)** at `2306` Crimson Hills Ravine: *"So many orcs have died in the Crimson Hills that the hills are haunted by their spectres (F)"* (RTF L144, L103–105, L382–383) — explicitly refuted (`refuted_false`, never `verified_true`), completing **20/20 Blackmarsh rumors**!
     - **`2306` ↔ Vasan (`2505` Castle Taldane) & Raven (`2207` Bloodcrusher Orcs):** Reads `faction.bm.vasans`, `force.bmr.bloodcrushers_2207`, and `fact.bm.2109.kinkaris_skimming` without mutating foreign K1 knowledge group ownership; honors King Suduk's Raven alliance during noncombat parley and rewards Vasan standing for rescuing Halvdan's 15 Castle Taldane berserkers. Preserves Raven's existing `rv:obs_2306` lookout untouched for 100% Raven backward compatibility.
     - **`2201` ↔ `adventure/lunar_calendar.py`, Raven (`1807`), `1309` & `1709`:** Directly reuses the committed-round 28-day Lunar Calendar (`offset_days = 11`) with live daylight ↔ Full-Moon scene/narration/portrait swapping, century-old Brotherhood of the Raven expedition log recovery, and star-fallen black-stone mineral comparison against `1309` The Mountain That Fell and `1709` Tave Marshes Monolith.
     - **`2401` ↔ 5-Way Shared `VizLedger` & `1309`/`1709` Star-Fallen Artifact Thread:** Exact 1-in-20 ant-egg Viz ratio (60 harvested clutch eggs → `+3` Shared Viz) plus `+2` Viz at `2201` Full-Moon Curse hearth and `+2` Viz at `2401` Buried 10'×10'×10' Cube threshold (`+7` Shared Viz total synced bidirectionally across `smoking_bay` ↔ `western_wilds` ↔ `southern_frontier` ↔ `greywoods_shire` ↔ `northeast_wilds`). Respects `SOURCE_REVIEW.md` L78: every cube and curse interaction has real deterministic state/mechanics, with deeper pre-Shattering cosmic function explicitly labeled as reviewed adaptation / open mystery.
  3. **Schema-13, Baseline SQLite Fixture & `combat_rules_v1` Compatibility Lock:**
     - Preserves `CURRENT_SCHEMA = 13`, `COMBAT_RULES_VERSION = 1`, all `17/17` historical package freezes (never touching frozen `srd/monsters.py`), `10/10` immutable restructuring SQLite baselines, and `5/5` frozen `combat_rules_v1` mid-fight replay fixtures.
     - Reuses existing canonical Blackmarsh factions (`faction.bm.vasans`, `faction.bm.ostrobards`, `faction.bm.raven`, `faction.bm.rangers`, `faction.bm.greywood_court`, `faction.bm.viz_club`), lazily seeds Northeast Wilds K1/K3 entries only when entering or acting inside `northeast_wilds`, and extends `RegionalSnapshot` cleanly to canonical shape `v7` with lossless `v6`/`v5`/`v4`/`v3`/`v2`/`v1` historical digest verification.

---

## 2. Source Coverage: All 4 Northeast Wilds & Crimson Hills Locales

| Hex / Source Key | RTF Anchor | Locked Source Facts | Authored Additions (Labeled Adaptation) | Slice |
| --- | --- | --- | --- | --- |
| **`2306` Berserkers Surrounded by Orcs (Crimson Hills)** (`blackmarsh.hex.2306`) | L382–383; Crimson Hills L103–105; Rumor 18 L144; `2505` L394; `2207` L380 | 15 berserkers (Ftr 1) from Castle Taldane (`2505`) surrounded on a ridge between two ravines by 30 orcs (HD 1) of the Bloodcrusher Tribe (`2207`); battle echoes through the hills. **Rumor 18 (F):** orc spectres haunting the Crimson Hills. | Slice 1 Hub, Outfitter & live **Besieged ↔ Relieved Ridge** scene swap: (a) **Scout the Crimson Ravines & Refute Rumor 18** (`+14,000` XP, proves echoes are living horns & iron-red wind, **refutes `rumor.bm.18` FALSE**), (b) **Break the Bloodcrusher Encirclement** (live 3D battle vs. `Orc Ravine Warchief` Gladiator CR 5 + `1× Orc Tough Boss` CR 4 + `2× Orc Berserker` CR 2 — `+36,000` XP, `+450` gp), OR (c) **Horn-Feint & Ravine Safe-Passage Parley** (noncombat rescue, recognizes Suduk Raven alliance if active — `+36,000` XP, `+350` gp), plus Field Outfitter (`silvered_moon_salts`, `pixie_honey_bells`, `alkali_ant_balm`, `cold_iron_pitch`, `wild_north_rations`), Fortified Camp Long Rest, Slice 1 March Warrant (`+14,000` XP), and Chronicle Debrief (`+14,000` XP). | Slice 1 (Hub) |
| **`2203` Pixie Village** (`blackmarsh.hex.2203`) | L378–379 | 85 pixies dwell in a miniature village built on small wooden platforms spread among the forest trees; they gleefully torment anyone who intrudes. | K3 large force (`force.bm.2203.pixie_canopy_village`: 85) & hook-triggered clock (`clock.bm.2203.pixie_mischief_escalation`): (a) **Observe the Miniature Tree-Platform Village** (`+8,000` XP, maps platforms & slumbering Treant roots), (b) **Play Thistlewink's Riddle-Game & Trade Honey-Cakes** (Fey social/trickery noncombat route earning **Pixie Pollen-Musk** for `2401` & oral lore on `2201`'s Raven massacre — `+28,000` XP, `+300` gp), OR (c) **Weather the Canopy Torment & Ancient Treant** (live 3D battle vs. `1×` Huge `3×3` verbatim `Treant` CR 9 p. 330 + `4×` Tiny verbatim `Sprite` CR 1/4 p. 326 — `+28,000` XP, `+375` gp + Pollen-Musk). | Slice 1 |
| **`2201` Cursed Black-Stone Castle** (`blackmarsh.hex.2201`) | L376–377; `1807` L351–354; `1309` L312; `1709` L349 | Ruined castle of black stone strewn with twisted skeletal remains of horrific deaths; every reoccupation attempt over centuries—most recently the Brotherhood of the Raven a century ago—dies in the same manner after the Full Moon. | Direct `lunar_calendar.py` reuse & live **Daylight Ruins ↔ Full-Moon Curse** scene swap: (a) **Inspect the Twisted Skeletal Remains & Raven Banners** (`+12,000` XP, recovers century-old Raven Expedition Log & compares black stone to `1309`/`1709`), (b) **Wait Out of Bounds Until the Full Moon** (advances committed rounds to cycle day 14), (c) **Full-Moon Consecration & Counter-Rune Banishment** (noncombat midnight ritual laying the twisted dead to rest — `+46,000` XP, `+500` gp, `+2` Shared Viz), OR (d) **Stand Vigil & Banish the Full-Moon Curse Host** (live 3D battle vs. `1× Wraith` CR 5 + `2× Ghost` CR 4 + `2× Wight` CR 3 — `+46,000` XP, `+600` gp, `+2` Shared Viz). | Slice 2 |
| **`2401` Giant Ant Warrens & Buried 10'×10'×10' Cube** (`blackmarsh.hex.2401`) | L384–385; `1309` L312; `1709` L349; Viz L43–47; `SOURCE_REVIEW.md` L78 | Half-mile stretch of river valley housing warrens for 300 giant ants (2 HD); Queen's Chamber built around a long-buried 10'×10'×10' cubical artifact with an unopened door on one side; 1-in-20 ant eggs yields 1 Viz. | K3 large force (`force.bm.2401.giant_ant_colony`: 300), clock (`clock.bm.2401.ant_colony_swarm_tide`), & live **River-Valley Warrens ↔ Queen's Chamber & Buried Cube** view swap: (a) **Survey the Half-Mile River-Valley Warrens** (`+12,000` XP, confirms 1-in-20 luminescent Viz-egg ratio), (b) **Mask Scent with Pixie Pollen-Musk & Cull 60 Eggs** (noncombat infiltration yielding exact **60 ÷ 20 = `+3` Shared Viz** — `+38,000` XP, `+450` gp), OR (c) **Storm the Queen's Chamber** (live 3D battle vs. `1× Huge Giant Ant Queen` CR 6 + `2× Ankheg` CR 2 + `2× Giant Scorpion` CR 3 — `+38,000` XP, `+550` gp, `+3` Shared Viz), then **The Unopened 10'×10'×10' Buried Cube Door** (`+26,000` XP, `+2` Shared Viz): either **Assay & Attune Outer Seam Without Breaking Seal** (noncombat scholarly record for Viz Club/Wizard of the Isle) OR **Unlatch Seam Door & Defeat the Threshold Sentinel** (live 3D climax vs. verbatim Large `2×2` `Stone Golem` CR 10 p. 327!). | Slice 2 |

---

## 3. New Reusable Engine Mechanics (SRD 5.2 Grounded)

1. **`Sprite` `Enchanting Bow` Charmed On-Hit & `Invisibility` (`srd/creatures_northeast_wilds.py` + `game_monsters.py`, p. 326):**
   - `Enchanting Bow` hit deals `1` Piercing damage and automatically applies `charmed` until the start of the sprite's next turn (respecting `charmed` condition immunities and `nw_pixie_bells` Advantage/protection).
2. **`Ghost` `Horrific Visage` 60-ft Cone & `Incorporeal Movement` (`srd/creatures_northeast_wilds.py` + `game_monsters.py`, pp. 284–285):**
   - `Horrific Visage` triggers a DC 13 WIS save in a 60-ft cone (`2d6+3` Psychic + `frightened` until the start of the ghost's next turn; targets that succeed gain 24-hour immunity per SRD 5.2 p. 285; `nw_moon_salts` grants Advantage on the save & Necrotic Resistance).
3. **`Ankheg` / `Giant Ant Queen` `Acid Spray` Recharge Line & Mandible `Grapple` (`srd/creatures_northeast_wilds.py` + `game_monsters.py`, p. 256):**
   - `Bite` / `Mandible Crush` hits grapple Large or smaller targets (`escape DC 13` / `15`) and grant Advantage on subsequent bites against Grappled targets per SRD 5.2 p. 256.
   - `Acid Spray` (Recharge 6 for Ankheg DC 12 `4d6` Acid; Recharge 5–6 for Ant Queen DC 15 `6d6` Acid) fires a 30×5-ft DEX-save Line (`nw_ant_balm` grants Acid Resistance).
4. **`Stone Golem` `Magic Resistance`, `Force Bolt`, & Bonus Action `Slow` (Recharge 5–6) (`srd/creatures_northeast_wilds.py` + `srd/saves.py` + `game_monsters.py`, p. 327):**
   - Wired `magic_resistance` into `srd/saves.py` for Advantage vs spells/magical saves; Multiattack mixes `Slam` (`2d8+6` Bludgeoning + `2d8` Force) and `Force Bolt` (120 ft `4d10` Force); Bonus Action `Slow` (Recharge 5–6, DC 17 WIS) applies `slowed` (-2 AC, halved speed, suppressed reactions).

---

## 4. Bespoke 2D Art Roster (`37` Brand-New Assets — Zero Stand-Ins)

- **5 Monster 4-Pose 8-Direction `2048×256` Sprite Suites (`20` sheets = `160` frames):**
  1. `pixie_sprite` (Tiny/Small winged forest pixie archer, `2203`)
  2. `treant` (Huge `3×3` ancient oak canopy Treant, `2203`)
  3. `cursed_ghost` (Medium `1×1` twisted black-stone spectral haunt, `2201`)
  4. `giant_ant` (Large `2×2` & Huge `3×3` Queen crimson-black giant ant, `2401`)
  5. `stone_golem` (Large `2×2` star-fallen black-stone cube sentinel, `2401`)
- **8 Standout `1536×1024` Scene Paintings & Regional Parchment Map (3 Live Scene-Variant Swaps!):**
  1. `northeast_wilds_map-v1.png` — Hand-painted parchment regional map (`2306`, `2203`, `2201`, `2401`, Crimson Hills & Northeast River Valley)
  2. `crimson_hills_2306-v1.png` — Iron-red hills & twin ravines with 15 Castle Taldane berserkers surrounded on a rocky ridge by 30 Bloodcrusher orcs
  3. `crimson_hills_relieved_2306-v1.png` — Crimson Hills spur after relief: Taldane war-banners, watch-fires, and clear ravine trails
  4. `pixie_village_2203-v1.png` — Sunlit forest canopy hung with miniature wooden tree platforms, rope bridges, acorn lanterns & 85 mischievous pixies
  5. `black_stone_castle_2201-v1.png` — Ruined black-stone frontier castle in cold northern daylight with twisted skeletal remains & century-rotted Raven banners
  6. `black_stone_castle_fullmoon_2201-v1.png` — Black-stone castle battlements under a blazing Full Moon as spectral curse-light erupts around twisted bones
  7. `ant_warrens_2401-v1.png` — Half-mile river valley riddled with giant excavated earthen warren mounds and marching crimson-black giant ants
  8. `buried_cube_chamber_2401-v1.png` — Subterranean Queen's Chamber built around the towering buried 10'×10'×10' black-stone cube with its unopened seam door & glowing Viz ant eggs
- **9 Standout `384×512` (3:4) CRPG Portraits (`4` Named NPCs + `5` Monsters):**
  1. `skald_captain_halvdan_portrait.png` (`2306` Castle Taldane Berserkers leader)
  2. `warchief_grokk_portrait.png` (`2306` Bloodcrusher Orc siege warchief)
  3. `thistlewink_portrait.png` (`2203` Pixie Village arch-prankster & spokesperson)
  4. `raven_castellan_shade_portrait.png` (`2201` Century-dead Brotherhood of the Raven castellan shade)
  5. `pixie_sprite_portrait.png`, `treant_portrait.png`, `cursed_ghost_portrait.png`, `giant_ant_portrait.png`, `stone_golem_portrait.png`

---

## 5. Division of Labor (A / B / C) & Dependencies

| Task | Status | Deliverable | Role | Depends On | Acceptance Evidence |
| --- | --- | --- | --- | --- | --- |
| **NW0** | **Done** | Source/SRD PDF verification, `PLAN.md`, `GRILL_DECISIONS.md` | A | Grounding docs & SRD 5.2 PDF | All 4 hexes (`2306`, `2203`, `2201`, `2401`), `rumor.bm.18` FALSE, `1213` external-dep lock, lunar reuse, 5-way VizLedger, and SRD pp. 256/260/284–286/326–330/338–340/350 locked. |
| **NW1** | **Done** | `srd/creatures_northeast_wilds.py`, live combat wiring (`creatures_legacy.py`, `game_monsters.py`, `srd/effects.py`, `srd/saves.py`), `adventure/northeast_wilds_balance.py`, `X2_BALANCE_REVIEW.md` + tests | A | NW0 | Verbatim SRD 5.2 blocks (`Sprite` p. 326, `Treant` p. 330, `Ghost` pp. 284–285, `Ankheg` p. 256, `Giant Scorpion` p. 350, `Stone Golem` `cube_stone_golem` p. 327) + X1 `Giant Ant Queen` + live Horrific Visage / Acid Spray / Enchanting Bow / Slow / Magic Resistance + 3,200-trial X2 Monte Carlo proof (`100.0%` win rate across all 4 party archetypes). |
| **NW2** | **Done** | `docs/writing/blackmarsh-northeast-wilds.md`, `content/text/blackmarsh_northeast_wilds_slice1.yaml` & `slice2.yaml`, `adventure/northeast_wilds_operations.py`, dev YAML fixtures + tests | A | NW1 | `scripts/text_assets.py` PASS (`24` approved assets); all 4 hexes, `rumor.bm.18` FALSE refutation, `lunar_calendar.py` full-moon cycle at `2201`, 1-in-20 Viz egg math (`60 → 3 Viz`) + cube door at `2401`, and exact L7→L11 (`248,000` XP) combat/noncombat parity verified. |
| **NW3** | **Done** | Campaign & UI integration (`k1_factions.py`, `k3_travel.py`, `campaign_regions.py` v7, `campaign_arc_contract.py`, `campaign_arcs_northeast_wilds.py`, `campaign_arcs.py`, `campaign_packages.py`, `campaign_api_models.py`, `campaign_live_checkpoint.py`, `campaign_combat.py`, `campaign_manual_saves.py`, `models.py`, `game_demos.py`, `demo_catalog.py`, `NortheastWildsArcWorkspace.tsx`, `CampaignHUD.tsx`, `export_api_types.py --write`, `qa_fixtures.py --write`) + tests | A / B | NW2 | Adapter compliance + regional arcs + B3 all `21` slices + v7 save-compat (`v6`–`v1` fallback) + 5-way bidirectional `VizLedger` + Northeast Wilds integration suites PASS; strict TS & ESLint 0 warnings. |
| **NW4** | **Done** | All **37/37** bespoke 2D assets generated, built, checked, indexed in `assets_index.json`, and synced via `scripts/sync_assets.py --write` | C + A | NW0, NW3 | `20/20` `check_sheet.py` PASS + all gray/checker contact sheets inspected; `scripts/sync_assets.py --write`, `validate_assets.py`, `2,380/2,380` full image decodes, and `assets.test.ts` PASS. |
| **NW5** | **Done** | Full local verification (`scripts/verify.py`) & isolated live Playwright QA (`scripts/qa_northeast_wilds_live.py`, ports `:3094`/`:8094`, all `43/43` PNGs inspected via `read_file`); roadmap & `learnings/` closeout | A | NW3, NW4 | `7,764 passed, 3 POSIX skipped, 0 failed` across all `464` backend files + `17/17` freezes + `5/5` `combat_rules_v1` + `185` demo aliases / `60` named cases + `2,380/2,380` image decodes + `25` directional identities + zero-warning ESLint + strict TS + Next.js build; live Playwright QA `43/43` PNGs inspected (`0` console/HTTP/broken-image/overflow errors). |

---

## Attribution

Blackmarsh setting and cartography: Robert S. Conley, copyright 2011, Bat in the Attic Games; CC BY 4.0 ([SOURCE_REVIEW.md](../SOURCE_REVIEW.md)).

Rules attribution: [NOTICE](../../../../NOTICE).

This work includes material from the System Reference Document 5.2 (“SRD 5.2”) by Wizards of the Coast LLC, available at https://www.dndbeyond.com/srd. The SRD 5.2 is licensed under the Creative Commons Attribution 4.0 International License, available at https://creativecommons.org/licenses/by/4.0/legalcode.

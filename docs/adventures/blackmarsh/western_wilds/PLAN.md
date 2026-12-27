# Blackmarsh — Western Wilds & Oldan Hold (L6–11) — Arc Plan & Delivery Record

Status: **Shipped & Verified (27 December 2026)** — Completes the western third of the Blackmarsh hex map across all 9 locales (`0217`, `0318`, `0211`, `0413`, `0415`, `0515`, `0105`, `0616`, `0214`), introduces the `faction.bm.northern_company` faction, closes 5 unwired source rumors (`01`, `02`, `11`, `16`, `19`), and connects Lord Mazardan's Oldan Hold directly to the shared Blackmarsh Viz economy.

Author / Reviewer: Primary agent (same-agent reconnaissance, planning, authoring, implementation, art QA, and live verification disclosed; user authorized proceeding with reasonable assumptions on `2026-12-27`).

---

## 1. Scope and Baseline

- **Source authority & license:**
  - Setting text & maps: *Blackmarsh* by **Robert S. Conley** (copyright 2011, Bat in the Attic Games, CC BY 4.0), anchored to [`docs/adventures/blackmarsh/intake/extracted/Blackmarsh_Ver_11.rtf.txt`](../intake/extracted/Blackmarsh_Ver_11.rtf.txt), [`SOURCE_REVIEW.md`](../SOURCE_REVIEW.md), and [`SOURCE_COVERAGE.md`](../SOURCE_COVERAGE.md). Original files under `story/Blackmarsh/` remain untouched.
  - Rules authority: **only** `rules/SRD_CC_v5.2.pdf` (CC BY 4.0; verbatim attribution preserved in [`NOTICE`](../../../../NOTICE)). No SRD 5.1, SRD 5.2.1, unlicensed books, or Wizards trademarks.
- **Intended party, entry levels & XP budget:**
  - Target arc band: **Levels 6–11** inside the shipped `MAX_ADVANCEMENT_LEVEL = 12` engine cap (optional entry from Castle Blackmarsh `0913` via `optional_arc_packages()`, zero prerequisite lock).
  - Exact SRD 5.2 XP thresholds (`rules/SRD_CC_v5.2.pdf` p. 23, `engine-backend/adventure/progression.py`):
    - **L6:** `14,000 XP/hero` (`56,000` party XP)
    - **L8:** `34,000 XP/hero` (`+20,000/hero` = **`80,000` party XP for Slice 1 L6→L8**)
    - **L11:** `85,000 XP/hero` (`+51,000/hero` = **`204,000` party XP for Slice 2 L8→L11**; **`284,000` party XP total L6→L11**)
  - Supports any legal 1–4 hero SRD 5.2 party across all 12 shipped classes (L1–L12 progression, L0–L6 spells, Spell Scrolls, and Viz slotless casting). Noncombat hunting-trail clearance, Pendar usurper subterfuge, Kobold grove parley, Nixie sisters diplomacy/escort, Terran Ironmaster accord, Ruchill Burn bridge traversal/stealth vaulting, and Black Dragon fen tribute maintain 100% XP parity with direct combat.
- **Hard Design & Compatibility Locks ([`GRILL_DECISIONS.md`](GRILL_DECISIONS.md)):**
  1. **Zero Downscaling of Verbatim SRD 5.2 Stat Blocks:**
     - `Young Black Dragon` (CR 7, Large `2×2`, AC 18, 127 HP, Acid Breath 30×5 ft Line DC 14 `14d6` Acid, p. 261) and `Adult Black Dragon` (CR 14, Huge `3×3`, AC 19, 195 HP, Legendary Resistance 3/4, Acid Breath 60×5 ft Line DC 18 `12d8` Acid, Legendary Actions 3/4, p. 261).
     - `Earth Elemental` (CR 5, Large `2×2`, AC 17, 147 HP, Thunder Vulnerability, Earth Glide, Slam +8 `2d8+5`, Rock Launch 60 ft `1d6+5` + Prone, pp. 279–280).
     - `Hobgoblin Warrior` (CR 1/2, AC 18, 11 HP, Pack Tactics, pp. 295–296) and `Hobgoblin Captain` (CR 3, AC 17, 58 HP, Aura of Authority 10 ft, p. 296).
     - `Goblin Warrior` (CR 1/4, p. 287) and `Goblin Boss` (CR 1, AC 17, 21 HP, Nimble Escape, Redirect Attack, p. 287).
     - `Kobold Warrior` (CR 1/8, Small Dragon, AC 14, 7 HP, Pack Tactics, Sunlight Sensitivity, p. 299).
     - `Giant Boar` (CR 2, Large `2×2`, AC 13, 42 HP, Bloodied Fury, Charge Gore +2d6 + Prone, p. 346).
     - Named X1 adaptations (explicitly marked `is_x1_adaptation=True` with transparent SRD basis): `king_graptar` (CR 5 Hobgoblin Warlord on `Hobgoblin Captain` p. 296 wielding `+1 Warhammer`), `high_chief_cruk` (CR 3 on `Goblin Boss` p. 287 + `Kobold Warrior` p. 299), `nixie` (CR 2 Aquatic Fey on `Dryad` p. 279 + `Sea Hag` p. 319), `lake_king` (CR 6 Aquatic Fey Ruler on `Dryad` p. 279 + `Green Hag` p. 292 + `Mage` p. 302), `daur_anthar_earth_guardian` (CR 8 Viz-veined 12 HD guardian on `Earth Elemental` p. 279 preserving Thunder Vulnerability), and `white_mountain_tusker_alpha` (CR 4 elder boar on `Giant Boar` p. 346).
  2. **Epistemic Truth & Source Discrepancy Locks:**
     - `rumor.bm.01` (*"In Strangeholm, the halflings have uncovered a powerful sword of law (F)"*, RTF L127): **`false`** — strictly guarded against `verified_true`; refuted at `0413` where the real Sword of Law stands in Cruk's forest grove.
     - `rumor.bm.02` (*"Goblins roam the Pendar Mountains (T)"*, RTF L128): **`true`** — verified at `0211`.
     - `rumor.bm.11` (*"Three beautiful maidens dwell in the westernmost lake of the Blackmarshes, they will bestow their treasure on those who please them (F)"*, RTF L137): **`false`** — strictly guarded against `verified_true`; refuted at `0415` when the Three Nixie Sisters' charm-captive rivalry is unmasked.
     - `rumor.bm.16` (*"Lord Mazardan hosts a lavish banquet at Olden Hold every year. Only the most successful of explorers are invited. (T)"*, RTF L142): **`true`** — verified at `0217` upon earning invitation to the Explorers' Banquet.
     - `rumor.bm.19` (*"Most of the magic-users from the time of the Bright Empire lived in conclaves south of the Black Marshes. Their ruined homes are dangerous but many are remain untouched (T)"*, RTF L145): **`true`** — verified at `0616` Ruchill Burn Conclave.
     - `rumor.bm.07` (partial truth, RTF L133): Lord Mazardan pays **200 gp/Viz** (`adventure/viz_economy.py:MAZARDAN_OFFER_GP`), never 1,000 gp/Viz.
     - `0515` self-reference fix (`SOURCE_REVIEW.md` L73): Lake King's quarreling daughters live at **`0415`** (Three Sisters), not `0515`.
     - `0217` canonical spelling (`SOURCE_REVIEW.md` L69): **`Oldan Hold`** (retaining `Olden Hold` in source provenance).
  3. **Schema-13, Baseline SQLite Fixture & `combat_rules_v1` Compatibility Lock:**
     - Preserves `CURRENT_SCHEMA = 13`, `COMBAT_RULES_VERSION = 1`, all `17/17` historical package freezes (never touching frozen `srd/monsters.py`), `10/10` immutable restructuring SQLite baselines, and `5/5` frozen `combat_rules_v1` mid-fight replay fixtures.
     - Adds `faction.bm.northern_company` cleanly via `BLACKMARSH_WESTERN_WILDS_FACTIONS` / `BLACKMARSH_ALL_FACTIONS` (with lazy K1/K3 seeding so non-Western-Wilds saves and `combat_rules_v1` regional replays stay byte-identical), and extends `RegionalSnapshot` to shape `v4` with backward-compatible `v3`/`v2`/`v1` historical digest verification.

---

## 2. Source Coverage: All 9 Western Wilds Locales & 5 Rumors

| Hex / Source Key | RTF Anchor | Locked Source Facts | Authored Additions (Labeled Adaptation) | Slice |
| --- | --- | --- | --- | --- |
| **`0217` Oldan Hold** (`blackmarsh.hex.0217`) | L158–163; Rumors 7 (P), 16 (T) | Pop 342, Dwarf, Lawful, Market; northernmost Bolzak outpost founded for Viz search; `5d10` foreign merchants with guards; Lord Mazardan (`Ftr6, L`), High Captain of Northern Company of Adventurers; annual lavish Explorers' Banquet; buys Viz at 200 gp (`Rumor 7`). | Regional trade hub & fortified Long Rest; live shared Viz market (`sell_viz_to_mazardan` 200 gp/Viz + Dwarven Viz-alloy commissioning at 100 gp/Viz); stocks `acid_ward_elixir`, `thunder_chime_bomb`, `silvered_rope_pitons`, `fey_iron_bell`, `bolzak_trail_rations`; invitation-gated Annual Explorers' Banquet verifying `rumor.bm.16` and debriefing Slice 1/Slice 2. | Slice 1 (Hub) |
| **`0318` Boar Hunting Valley** (`blackmarsh.hex.0318`) | L168–169; White Mountains L115–119 | Herd of mean-tempered wild boars (`HD 3`) on White Mountain slopes; even Oldan Hold hunters avoid the valley (`1 in 4` chance of `4d4` boars/hr). | Steep timbered draws: (a) **Chart Safe Timber Bypass & Tusker Spoor** (noncombat ranger/survival clearance), OR (b) **Cull the White Mountain Tusker Herd** (live 3D battle vs. `White Mountain Alpha Tusker` + `2× Giant Boar` with live `Bloodied Fury` & 20-ft Charge `Gore` Prone), earning Oldan Hold hunter bounty (`+200 gp`, `+10` Northern Company standing). | Slice 1 |
| **`0211` King Graptar's Pendar Base** (`blackmarsh.hex.0211`) | L154–155; Pendar Mountains L85–87; Rumor 2 (T) | King Graptar the Stupendous (hobgoblin, `+1 warhammer`) moved 150 goblins into Pendar Mountains to raid Newcombe halflings; 12 hobgoblin guards protect him against usurpers. | Crag fortress (K3 large-force `force.bm.0211.graptar_horde`, clock `clock.bm.0211.newcombe_raid`): (a) **Scout Pendar Approaches** (verifies `rumor.bm.02`), (b) **Exploit Usurper Paranoia / Sabotage Crag Stores** (noncombat disruption breaking the Newcombe raid), OR (c) **Storm Graptar's Command Crag** (live 3D battle vs. `King Graptar` + `2× Hobgoblin Warrior` + `2× Goblin Boss` with live `Aura of Authority` & `Nimble Escape`), yielding Graptar's **`+1 Warhammer`**. | Slice 1 |
| **`0413` Cruk's Kobolds & Sword of Law** (`blackmarsh.hex.0413`) | L186–187; Rumor 1 (F) | 190 kobolds in forest north of the lake ruled by High Chief Cruk + 6 sub-chiefs (treat as goblins); worship a strange glowing Sword of Law in open central grove that killed kobolds who touched it a century ago. | Forest grove (K3 large-force `force.bm.0413.cruk_kobolds`): (a) **Observe the Open Grove** (refutes `rumor.bm.01` as FALSE; confirms deadly lawful ward), (b) **Parley with High Chief Cruk & Swear Trail Truce** (noncombat accord + lawful reverence ritual granting Sword of Law's Radiant Blessing), OR (c) **Engage High Chief Cruk & Sub-Chiefs** (live 3D battle vs. `High Chief Cruk` + `2× Kobold Sub-Chief` + `3× Kobold Warrior` with `Pack Tactics` & `Sunlight Sensitivity`). | Slice 1 |
| **`0415` Three Nixie Sisters** (`blackmarsh.hex.0415`) | L188–189; Rumor 11 (F); `0515` L190–191 | Three lake islands ("the three sisters"); each home to a rival nixie (`HD 1, charm`) competing for handsome captives via Charm Person and willing to conspire with outsiders to deny a sister her prize. | Misty western-lake islets: (a) **Survey Islands & Unmask Rivalry** (refutes `rumor.bm.11` as FALSE), (b) **Play Rival Sisters & Escort Them Home to the Lake King** (uses rivalry + optional `fey_iron_bell` to break charm hold and escort sisters to `0515`), OR (c) **Break the Sisters' Glamour in Battle** (live 3D battle vs. `3× Nixie Sister` with `Amphibious`, `Magic Resistance`, `Charm Monster`). | Slice 1 |
| **`0515` Lake King's Court** (`blackmarsh.hex.0515`) | L190–191; `SOURCE_REVIEW.md` L73 | Dwelling of the Lake King (`HD 5, charm`) and court of 80 nixies; releases captives if outsiders retrieve his quarreling daughters (`0415`). | Reed-walled lake court: (a) **Audience at the Reed Court** (accepts commission to retrieve daughters from `0415`), (b) **Complete Reunion & Free Captives** (earns Marsh Safe-Passage Token + `+2` Spring-Water Viz + Northern Company rescue credit), OR (c) **Challenge the Lake King** (live 3D battle vs. `The Lake King` + `2× Nixie Sister`). | Slice 1 |
| **`0105` Daur Anthar (Viz Forge)** (`blackmarsh.hex.0105`) | L150–151 | Ruins of Daur Anthar, hold of famed Dwarven Ironmaster Gamli Norreshield, who found a Viz-rich metal vein and researched forging arms/armor; abandoned centuries ago with an Earth Elemental (`HD 12`) guarding the ruins. | Mountain forge ruins: (a) **Study Gamli Norreshield's Metallurgy Ledgers** (identifies Thunder vulnerability & `Earth Glide`), (b) **Bolzak Ironmaster Terran Accord** (respectful parley with Lord Mazardan's Bolzak charter recovers Viz-alloy ingots & `+4` Iridescent-Rock Viz), OR (c) **Battle the Earth Elemental Guardian** (live 3D battle vs. `Daur Anthar Earth Guardian` + verbatim `Earth Elemental` with live `Earth Glide`, `Rock Launch` Prone, and Thunder vulnerability!), yielding `+4` Viz & Gamli's Viz-Forged Ingot. | Slice 2 |
| **`0616` Ruchill Burn Conclave** (`blackmarsh.hex.0616`) | L202–203; Rumor 19 (T) | Ruchill Burn cuts a 50-ft deep gorge for half a mile; Bright Empire magic-users honeycombed multi-level cliff chambers with bridges spanning the gorge (not all safe) to harvest cliff Viz. | Bridged gorge ruins: (a) **Survey Gorge Rim** (verifies `rumor.bm.19` as TRUE), (b) **Cross the 50-ft Gorge Spans** (measured traversal using `silvered_rope_pitons`, `Fly`, or Athletics/Acrobatics; failure inflicts SRD 5.2 50-ft fall = `5d6` Bludgeoning via `srd/flight_rules.py` unless `Feather Fall` protects), (c) **Recover Cliff-Vein Viz Vault** (quiet lock/stealth extraction OR live 3D bridge battle vs. `Earth Elemental` + `2× Gargoyle`), yielding `+4` Viz & Bright Empire Codex. | Slice 2 |
| **`0214` Black Dragon Mother & Child** (`blackmarsh.hex.0214`) | L156–157 | Mother black dragon (old, HD 8) and child (young, HD 7) slaughtered a herd of deer and consume carcasses in a meadow. | Acid-scarred bog meadow (`clock.bm.0214.black_dragon_hunt`): (a) **Windward Reed Recon** (safe verification of both dragons & acid hazard), (b) **Deer-Kill Distraction / Marsh-Tribute Accord** (salvage Bright Empire hoard relics & steer dragons off Oldan roads — XP parity!), (c) **Engage Young Black Dragon** (verbatim CR 7, `30×5` ft Line Acid Breath `14d6`), (d) **Engage Adult Black Dragon Mother** (warned high-danger verbatim CR 14, `60×5` ft Line Acid Breath `12d8`, Legendary Resistance & Legendary Actions), (e) **Challenge Both Mother & Child Together** (explicitly warned apex voluntary challenge). | Slice 2 |

---

## 3. New Reusable Engine Mechanics (SRD 5.2 Grounded)

1. **Line Breath Weapon (`Acid Breath`, Recharge 5–6, `srd/creatures_western_wilds.py` + `game_monsters.py`):**
   - Exact SRD 5.2 `Young Black Dragon` (30-ft × 5-ft Line, DC 14 DEX, `14d6` Acid) and `Adult Black Dragon` (60-ft × 5-ft Line, DC 18 DEX, `12d8` Acid, p. 261), honoring Acid Resistance/Immunity (`Acid-Ward Elixir`, `Protection from Energy`, `Absorb Elements`).
   - Adult Black Dragon Legendary Resistance (3/Day, 4 in Lair) and Legendary Actions (3/Round: `Cloud of Insects` DC 17 DEX `4d10` Poison + Concentration Disadvantage, `Frightful Presence`, `Pounce`).
2. **Earth Elemental (`Earth Glide`, `Rock Launch` Prone, `Thunder` Vulnerability, pp. 279–280):**
   - Live `Rock Launch` ranged attack (60 ft, `+8`, `1d6+5` Bludgeoning + Large or smaller falls **Prone**), `Thunder` damage vulnerability, and `Earth Glide` terrain-ignoring movement across difficult earthen terrain.
3. **Giant Boar (`Bloodied Fury` & 20-ft Charge `Gore` Prone, p. 346):**
   - Advantage on melee attacks while Bloodied (`hp <= hp_max // 2`), plus `+2d6` Piercing + **Prone** when moving 20+ ft straight before hitting a Large or smaller creature with `Gore`.
4. **Hobgoblin Captain `Aura of Authority` (p. 296), Kobold `Pack Tactics` + `Sunlight Sensitivity` (p. 299), and Aquatic Fey `Magic Resistance` + `Charm Monster` (p. 279):**
   - All wired cleanly inside `srd/creatures_western_wilds.py`, `game_monsters.py`, `srd/saves.py`, and `game_turn_effects.py` strictly gated on `isinstance(block, WesternWildsBlock)` so `combat_rules_v1` and `17/17` historical freezes remain untouched.

---

## 4. Reward Pacing, Party Fit & Equipment Review (`docs/equipment-rewards.md`)

- **Intended entry & exit:** Any 1–4 hero SRD 5.2 party across all 12 classes entering at L6 (`14,000 XP/hero`) reaches L8 (`34,000 XP/hero`, `+80,000` party XP) in Slice 1 and L11 (`85,000 XP/hero`, `+204,000` party XP) in Slice 2 across combat or noncombat routes.
- **Regional pools, Viz economy & sinks:**
  - `0217` Oldan Hold buys Viz at `200 gp/Viz` and crafts/commissions Dwarven Viz-alloy arms & expedition gear at `100 gp/Viz` + gold top-up (`VizLedger` synced smoothly with Smoking Bay / Dragon Mountain).
  - Bounded consumables (`acid_ward_elixir`, `thunder_chime_bomb`, `silvered_rope_pitons`, `fey_iron_bell`, `bolzak_trail_rations`) benefit both martial and caster builds equally.
  - Recoverable enemy gear & regional stashes: King Graptar's **`+1 Warhammer`** (`0211`), Boar-hunter bounty (`+200 gp`, `0318`), Lake King's Spring-Water Viz (`+2` Viz, `0515`), Gamli Norreshield's Daur Anthar Viz-alloy & Iridescent Rock (`+4` Viz, `0105`), Ruchill Burn Cliff-Vein Vault (`+4` Viz, `0616`), and Black Dragon Fen Bright Empire hoard salvage (`+1,000 gp`, `0214`). Every reward uses an idempotent once-only claim ID persisted across saves/restarts.

---

## 5. Division of Labor (A / B / C) & Dependencies

| Task | Status | Deliverable | Role | Depends On | Acceptance Evidence |
| --- | --- | --- | --- | --- | --- |
| **WW0** | **Done** | Source/SRD PDF verification, `PLAN.md`, `GRILL_DECISIONS.md` | A | Grounding docs & SRD 5.2 PDF | All 9 hexes, 5 rumors (`01`/`02`/`11`/`16`/`19`) + `rumor.bm.07`, `0515→0415` fix, and SRD pp. 261/279–280/287/292/295–296/299/319/346 locked. |
| **WW1** | **Done** | `srd/creatures_western_wilds.py`, live combat wiring (`creatures_legacy.py`, `combat.py`, `game_monsters.py`, `game_movement.py`, `srd/saves.py`, `srd/flight_rules.py`, `srd/effects.py`), `adventure/western_wilds_balance.py`, `X2_BALANCE_REVIEW.md` + tests | A | WW0 | Exact verbatim SRD blocks, live Acid Breath Line / Earth Elemental Rock Launch + Earth Glide + Thunder Vulnerability / Giant Boar Bloodied Fury + Charge Gore / Hobgoblin Aura of Authority / Kobold Pack Tactics + Sunlight Sensitivity / Nixie & Lake King Charm + Magic Resistance, and X2 Monte Carlo balance proof passing pytest (`test_creatures_western_wilds.py`, `test_western_wilds_x2_balance.py`). |
| **WW2** | **Done** | `docs/writing/blackmarsh-western-wilds.md`, `content/text/blackmarsh_western_wilds_slice1.yaml` & `slice2.yaml`, `adventure/western_wilds_operations.py`, dev YAML fixtures + tests | A | WW1 | `scripts/text_assets.py` PASS on all 29 approved text assets; all 9 hexes, 5 rumors, shared Viz economy, 50-ft gorge traversal, and L6→L11 (`284,000` party XP) combat/noncombat parity passing pytest (`test_western_wilds_operations.py`). |
| **WW3** | **Done** | Campaign & UI integration (`k1_factions.py`, `k3_travel.py`, `campaign_regions.py`, `campaign_state.py`, `borders_operations.py`, `campaign_arc_contract.py`, `campaign_arcs_western_wilds.py`, `campaign_arcs.py`, `campaign_packages.py`, `campaign_api_models.py`, `campaign_live_checkpoint.py`, `campaign_combat.py`, `campaign_manual_saves.py`, `models.py`, `game_demos.py`, `demo_catalog.py`, `WesternWildsArcWorkspace.tsx`, `CampaignHUD.tsx`, `export_api_types.py --write`, `qa_fixtures.py --write`) + contract & integration tests | A / B | WW2 | Adapter compliance + regional arcs + B3 + save-compat + Western Wilds integration (`62/62` targeted + `206/206` migration/checkpoint/Dragon Mountain suites) PASS; strict TS & ESLint 0 warnings. |
| **WW4** | **Done** | Bespoke 2D art & synced manifest: **7/7** 4-pose 8-dir `2048×256` RGBA binary-alpha sprite suites (`black_dragon`, `earth_elemental`, `hobgoblin_warlord`, `kobold_warrior`, `nixie`, `lake_king`, `giant_boar` — 28 sheets / 224 frames), **8/8** bespoke `384×512` 3:4 HUD/NPC portraits, and **10/10** bespoke `1536×1024` scenes/map (**46/46** new assets), merged into `assets_index.json` + `scripts/sync_assets.py --write` | C + A | WW0, WW3 | `28/28` `check_sheet.py` PASS (`0` failures), every contact sheet & portrait/scene visually inspected via `read_file`, `scripts/sync_assets.py --write`, `validate_assets.py`, and `assets.test.ts` PASS. |
| **WW5** | **Done** | Full local verification (`scripts/verify.py`: `7,714 passed, 3 POSIX skipped, 0 failed` across all `452` backend test files + all static/freeze/replay/frontend scopes) & isolated live Playwright QA (`scripts/qa_western_wilds_live.py`, `:3097`/`:8097` + disposable `ENGINE_DATA_DIR`) covering all 7 `?check=<kind>` demos (`21` shots), Slice 1 + Slice 2 normal-UI journeys, 3 live 3D battles, `page.reload()` SQLite persistence at `1280×720`, and visual bug-fix re-check (`38/38` + `4` post-fix PNGs read via `read_file`); roadmap & `learnings/` closeout | A | WW3, WW4 | Full `scripts/verify.py` PASS (`452` backend files, `17/17` freezes, `5/5` `combat_rules_v1` fixtures, all image decodes, `174` demos, strict TS/lint, Next.js build), and live Playwright QA (`0` console/HTTP/broken-image/overflow errors) with visual defects closed & regression-tested. |

---

## Attribution

Blackmarsh setting and cartography: Robert S. Conley, copyright 2011, Bat in the Attic Games; CC BY 4.0 ([SOURCE_REVIEW.md](../SOURCE_REVIEW.md)).

Rules attribution: [NOTICE](../../../../NOTICE).

This work includes material from the System Reference Document 5.2 (“SRD 5.2”) by Wizards of the Coast LLC, available at https://www.dndbeyond.com/srd. The SRD 5.2 is licensed under the Creative Commons Attribution 4.0 International License, available at https://creativecommons.org/licenses/by/4.0/legalcode.

# Blackmarsh — staged campaign integration

## Post-BM33 import and encounter review

Use the published BM33 tree (`deadea1`) and the frozen Botanical Candidate8
packet. Review retained v10 initials against their public source and preserve
the private expectation set for independent evaluation. Separate schema,
composition, presentation requests, source fidelity and player outcomes.
Only a new all-five pass can reopen source-only admission. A bounded Botanical
trial cannot certify an unseen Markdown adventure or raw PDF import.
[Current audit and replay evidence](BM33_IMPORT_BALANCE_FOLLOWUP.md)

**Botanical v11 source-only acceptance (5 December 2026) — REJECTED.** Sealed
primary and fresh independent semantic reviews plus live backend route suites
(full core, L5/Annex, alternatives, save/reload, combat loss/recovery across
`botanical-authored-v1` and all five frozen initials) and isolated normal-UI
Playwright verification on `run-02` rejected the all-five gate. All five
initials share an unconditional `claim_reward(reward.bmb.safe_access)` defect
blocking repair-after-detour and detour-after-repair (`reward_already_claimed`),
and four carry additional run-specific defects (`run-01` presentation visibility,
`run-03`/`run-04` unguarded detour and `reward.bmb.annex` variant merge, `run-03`
neutral-base replacement, `run-04` dark-gated Herbarium attack, `run-05` missing
`bmb.fork.unrepaired`, unguarded cabinet damage, and Court speaker contradiction).
All five raw pairs remain retained unmodified, and `botanical-authored-v1` stays
the registered runtime baseline pending a fresh v12 public packet/preflight
cycle. [Local trial results](imports/botanical-v11/RESULTS.md) ·
[Reconciliation & v12 requirements](imports/botanical-v11/RECONCILIATION.md)

**Botanical v12 source-only acceptance (25 December 2026) — REJECTED (1/5 PASS; `run-03` first end-to-end untouched source-only pass).**
Implemented all seven locked v12 public preflight clarifications (`imports/botanical-v12/packet/AUTHORING_PREFLIGHT.md`)
and `scripts/audit_blackmarsh_botanical.py` checks (`14/14` passed across all five
fresh isolated runs `run-01`–`run-05` with `0` forbidden reads/tools/writes and
byte-identical retention in `imports/botanical-v12/retention.json`, leaving
`botanical-v1`–`botanical-v11` untouched). Sealed primary and fresh read-only
independent semantic reviews converged 100% (`run-03` PASS; `run-01`, `run-02`,
`run-04`, `run-05` REJECT). Untouched **`run-03`** passed strict Candidate8 CLI,
3-package composition, 14/14 public audit, strict `validate_presentation(..., require_complete=True)`,
all 5 live backend route suites on the preserved BM23 accepted checkpoint with
zero shims (`detour_after_repair`, `repair_after_detour`, earned L5, Annex `peaceful`,
restarts, interrupted combat `409`, passive defeat `400`/restore), and 13/13
isolated normal-UI Playwright checkpoints (`1440×900`, `1920×1080`, `1280×720`,
all 13 PNGs visually inspected, `0` errors). The all-five gate failed because
`run-01`, `run-02`, `run-04`, and `run-05` declared `visibility: revealed_interior`
on the Giant Spider `role: portrait` request (`district_presentation.py:242`
enforces `visibility: dialogue`, failing live `resume_campaign` with `400: presentation_portrait_visibility`),
`run-04` additionally crashed Ilvaren re-talk after refusal (`400: quest_transition_rejected`
on combined `[unavailable, offered]` `on_talk` scenes), `run-05` added a vacuous
cross-room `retained_web` predicate to `loc.bmb.apron.rest.requires`, `run-02`/`04`/`05`
hardcoded static cabinet-noise confirmation, and `run-01`/`02`/`05` omitted light
guards on resolved Herbarium ambient scenes. All five raw pairs stay untouched
and `botanical-authored-v1` stays the registered runtime baseline pending a fresh
v13 cycle. [Local trial results](imports/botanical-v12/RESULTS.md) ·
[Reconciliation & v13 requirements](imports/botanical-v12/RECONCILIATION.md) ·
[Learnings](../../../learnings/2026-12-25-botanical-v12-acceptance.md)

**Blackmarsh — Atacyl's Legacy (L5–8, Slice 1: `0918` + `1214`) full integration, sprite packages & live playtest (11 December 2026):**
Merged onto `master`, registered in normal Blackmarsh campaign play (`campaign_packages.optional_arc_packages()`, `campaign_arcs.py`, `loc.bm.temple` & `loc.bmu.gate` hub hooks, SQLite sidecar + Schema-13 `State9` sync), and built the painted-CRPG visualizer workspace (`RegionalArcPanels.tsx`, `CampaignHUD.tsx`) covering `0918`/`1214` travel, sun-shutter controls with Short-Rest cooldowns, `1214` Coven parley & Marsh-Ward Charm (wired into live `_aura_of_life_protects` for Necrotic resistance and max-HP drain immunity), Temple counter-undead scrolls/restoration, Bluff Overlook retreat, and Ilvaren's Rumor 13 refutation (`rumor.bm.13 = false`). All Slice 1 combatant sprite packages (`darkheart_wraith`, `wraith`, `coven_warlock` — 4 poses × 8 dirs + 3:4 HUD portraits) are synced in `assets_index.json`, wired into `UnitKind` / `?check=` demos / live campaign spawns, and visually verified via Check A (`check_sheet.py` + contact sheets) and live isolated Playwright Check B (4 camera yaws + 3 combat poses) & Check C (3:4 HUD portrait card, 0 console/HTTP/broken-image errors) alongside the full earned L5 normal-UI journey (`1440×900` and `1280×720`). **Still missing:** deferred Slice 2 deeper Undercastle (`0913`).
[Arc plan & Done/Missing checklist](legacy/PLAN.md#7-current-status-snapshot-11-december-2026-done-vs-missing) ·
[X2 Balance Review](legacy/X2_BALANCE_REVIEW.md) ·
[Integration Handoff](legacy/INTEGRATION_HANDOFF.md)

**Blackmarsh — Rangers & Disputed Borders (L5–7, Slice 1 + Slice 2) full integration, sprite packages, X2 balance & live playtest (11 December 2026):**
Merged onto `master`, wired Troll Regeneration / Acid-Fire suppression / Loathsome Limbs and Ooze Split / Corrosive Form / Dissolving Pseudopod / `Mending` directly into live tactical turn & damage resolution (`game.py`, `game_monsters.py`, `game_initiative.py`, `combat.py`, `srd/abilities.py`, `adventure/district_combat.py`), connected faction-tagged vendor pricing (`district_services.py`) and wilderness campsite rests with SRD 5.2 camp spells (`district_w4.py`), registered Slice 1 & Slice 2 in normal Blackmarsh campaign play (`campaign_packages.optional_arc_packages()`, `campaign_arcs.py`) with a painted-CRPG visualizer workspace (`RegionalArcPanels.tsx`, `CampaignHUD.tsx`), completed the 13,200-trial Borders X2 Quantitative Balance Review (`adventure/borders_balance.py`, [X2 Balance Review](borders/X2_BALANCE_REVIEW.md)) without downscaling SRD 5.2 stats, and completed & visually verified all three Borders monster sprite packages (`troll`, `ochre_jelly`, `black_pudding` — Large 2×2, 4 poses × 8 dirs + 3:4 portraits, wired into `UnitKind`, `?check=` demos, and live campaign spawns). Live Playwright verification passed across Check B/C for all three monsters (4 camera yaws, 3 poses, 3:4 HUD portraits) and the full earned L5 normal-UI journey (`0912` → `1113` → `0407`/`0702` → Slice 2 `0309`/`0107`/`1316` → restart/manual-save reload) at `1440×900` and `1280×720` with 0 console/HTTP/layout errors. **All Slice 1 & Slice 2 engineering, art, balance, and playtest milestones are complete.**
[Arc plan & Done/Missing checklist](borders/PLAN.md#10-current-status-snapshot-11-december-2026-done-vs-missing) ·
[X2 Balance Review](borders/X2_BALANCE_REVIEW.md) ·
[Schema-13 spec](borders/SCHEMA_13_INTEGRATION_SPEC.md) ·
[Integration handoff](borders/INTEGRATION_HANDOFF.md)

**Blackmarsh — Raven Pressure & Resistance (L6–10, Slice 1 + Slice 2) merged onto `master` (12 December 2026):**
Merged onto `master`, wired unmodified SRD 5.2 Huge `3×3` `Hydra` (**Multiple Heads**, **Reactive Heads**, Fire regrowth suppression, p. 297), `Alchemist's Fire` (p. 94) + `Burning` (p. 178), `Flask of Oil` (pp. 98–99), `Extinguish Flames`, `Parry`, Orc `Relentless Endurance` (p. 86), `Pack Tactics`, and `Warchief's Roar` into live tactical combat (`game.py`, `game_monsters.py`, `combat.py`, `ai.py`, `srd/abilities.py`, `srd/effects.py`, `srd/opportunity.py`, `srd/creatures_raven.py`), mounted Slice 1 & Slice 2 in `campaign_packages.optional_arc_packages()` and `campaign_arcs.py` with `k1_factions` / `k3_travel` separation (`faction.bm.greywood_court` kept separate; `rumor.bm.12` true, `rumor.bm.13` untouched, `2105` Scytheback scoped to background intel), Wessex shared Fire stores, `RavenArcWorkspace` UI (`RegionalArcPanels.tsx`, `CampaignHUD.tsx`), and the 12,800-trial Raven X2 Quantitative Balance Review (`adventure/raven_balance.py`). Native Huge `3×3` `hydra` 4-pose spritesheets + portrait, all **9/9** `384×512` Raven HUD/dialogue portraits, and all **19/19** `1536×1024` bespoke Raven maps, scenes, and continuity variants are indexed and live-Playwright verified (`?check=hydra` 4 yaws × 4 poses, `1701` live 3D combat, and `1602`–`1807` showcase with `0` console/HTTP/broken-image errors). All bespoke Raven §3 combatant sprite packages (**`autarch_elana`**, **`kinkaris`**, **`king_suduk`**, and **`orc_warrior`**) are complete, synced, wired into `RAVEN_PHASE1_KINDS` and `?check=` demos, and passed live Playwright Check B/C (`13–14 Dec 2026`). **Still missing:** individual browser click-through verification of the 4 continuity variant scenes (`_split`, `_cleared`, `_sealed`).
[Arc plan & Done/Missing checklist](raven/PLAN.md#7-current-status-snapshot-12-december-2026-done-vs-missing) ·
[X2 Balance Review](raven/X2_BALANCE_REVIEW.md) ·
[Integration handoff](raven/INTEGRATION_HANDOFF.md)

**Blackmarsh — Vasan Succession & Coastal Conflict (L6–10, Slice 1 + Slice 2) merged onto `master` (13 December 2026):**
Merged `feat/blackmarsh-vasan` (`6ac4203c`) onto `master` (`09b7687b`), wired unmodified SRD 5.2 / X1 combat mechanics (`Giant Crab` / `Reef Crab Matriarch` Claw Grapple with 2-claw cap p. 347, `Berserker` / `Egil` Bloodied Frenzy live attack & save Advantage p. 260, `Warrior Infantry` Pack Tactics pp. 333–334, Vasan Parry reactions, Honor Holmgang `<= 25%` HP non-lethal yield, King Ragnar stupor vs rallied-signet state) into live tactical combat (`game.py`, `game_monsters.py`, `combat.py`, `srd/saves.py`, `srd/creatures_legacy.py`, `srd/creatures_vasan.py`), mounted Slice 1 & Slice 2 in `campaign_packages.optional_arc_packages()` and `campaign_arcs.py` / `campaign_arcs_vasan.py` with shared Schema-13 `k1_factions` / `k3_travel` registries (`faction.bm.vasans`, `rumor.bm.08 = true`, `hook_triggered` clocks `clock.bm.1406.sunrise_raid` & `clock.bm.2704.daretop_succession`, coastal charters, additive `0913` Castle Blackmarsh Harbor signet hook, Tavis `1515` restoration + class-legal scrolls, all 4 persisted Thingstead outcomes), `VasanArcWorkspace` UI (`RegionalArcPanels.tsx`, `CampaignHUD.tsx`), and the `8,800`-trial Vasan X2 Quantitative Balance Review (`adventure/vasan_balance.py`). Native `giant_crab`, `vasan_berserker`, and `vasan_huscarl` `4×8` `2048×256` pose sheets + `384×512` portraits, all **8/8** Vasan leader HUD portraits (including medieval bareheaded redo of `chief_bjarni_portrait.png`), and all **10/10** bespoke Vasan scenes/coast-map paintings are synced in `assets_index.json` (`784` entries), wired into `UnitKind` / `?check=` demos / live campaign spawns, and visually verified via isolated Playwright Check B/C and normal-UI Slice 1 + Slice 2 journeys (`1440×900` & `1280×720`, `0` console/HTTP/broken-image errors). **Still missing:** none for Vasan artwork — **`reef_crab_matriarch`** (Large `2×2`, `--target-height 190`) completed on 13 Dec 2026 (`4×8` pose sheets + `384×512` portrait, synced in `assets_index.json` `798` keys, wired into `VASAN_STANDIN_KINDS` / `?check=reef_crab_matriarch`, and passed live Playwright Check B/C with `0` errors).
[Arc plan & Done/Missing checklist](vasan/PLAN.md#7-current-status-snapshot-13-december-2026-done-vs-missing) ·
[X2 Balance Review](vasan/X2_BALANCE_REVIEW.md) ·
[Art specs](vasan/ART_SPECS.md) ·
[Integration handoff](vasan/INTEGRATION_HANDOFF.md)

**Blackmarsh — Smoking Bay Exploration & Viz (L8–12, Slice 1 + Slice 2: all 10 hexes `0909`, `1107`, `1112`, `1816`, `2618`, `2114`, `2410`, `2416`, `2714`, `1914` + `0913` Harbor/Viz Club) merged onto `master` (14 December 2026):**
Delivered reusable SRD 5.2 **Underwater Combat** (p. 16), **Swimming** & **Suffocation** (p. 189) (`srd/underwater.py`, `game_smoking_bay.py`), deterministic **Viz Economy** (`adventure/viz_economy.py`: slotless casting `N` Viz = level `N`, `100 gp/Viz` crafting, Mazardan `200 gp/Viz`, Viz Club, `2410` Six Submerged Pillars), deterministic **28-day Lunar Calendar** (`adventure/lunar_calendar.py`), and **13 exact unmodified SRD 5.2 aquatic/elemental stat blocks** (`Water Elemental` p. 334, unmodified CR 17 `Dragon Turtle` p. 278, Sharks, Merfolk, Merrow, Giant Octopus, Plesiosaurus, Chuul, Harpy, Archmage, Stone Golem) + **10 X1 adaptations** (`srd/creatures_smoking_bay.py`). Mounted Slice 1 & Slice 2 in `campaign_packages.optional_arc_packages()` and `campaign_arcs_smoking_bay.py` with Schema-13 `k1_factions`/`k3_travel` hooks (`faction.bm.azure_court`, `faction.bm.ochre_empire`, `faction.bm.viz_club`, Rumors 7/14/17, hook-triggered lunar/reconstruction clocks, 29/29 approved text assets), `SmokingBayArcWorkspace` UI (`RegionalArcPanels.tsx`, `CampaignHUD.tsx`) + live underwater combat HUD badge, and the **4,400-trial** Smoking Bay X2 Quantitative Balance Review (`adventure/smoking_bay_balance.py`). **Bespoke art shipped & live-Playwright verified (Waves 1–2):** all **6/6** core 16:9 scene plates (`0909`, `1112`, `2114`, `2410`, `2416`, `1914`), native 4-pose 8-dir **`water_elemental`** (`32/32` PASS + portrait + `?check=water_elemental`), native 4-pose 8-dir **`dragon_turtle`** (`32/32` PASS + portrait + `?check=dragon_turtle` + live 3D `1914` underwater combat), and `384×512` portraits wired for **`giant_sea_serpent`** (`1112`) and **`crystalline_skeleton`** (`2714`). **Still missing (queued on HTTP 429 image quota):** `giant_sea_serpent` remaining **11 combat orbit frames** (`21/32` staged, `idle` 8/8 PASS; backed by `hydra` stand-in), `crystalline_skeleton` remaining **21 combat orbit frames** (`11/32` staged, `idle` 8/8 PASS; backed by `skeleton`/`wight` stand-in), Wave 3 bespoke NPCs (`azure_king`, `sapphire_enchantress`, `lord_travvarn`, `archon_devers`), optional secondary site plates (`1107`, `1816`, `2618`, `2714`, regional chart), and independent non-author review / earned L1→L8→L12 continuity replay.
[Arc plan & Done/Missing checklist](smoking_bay/PLAN.md#5-current-status-snapshot-14-december-2026--done-vs-not-done) ·
[X2 Balance Review](smoking_bay/X2_BALANCE_REVIEW.md) ·
[Art specs](smoking_bay/ART_SPECS.md) ·
[Integration handoff](smoking_bay/INTEGRATION_HANDOFF.md)

**Blackmarsh — Ostrobard Heartland & Dragonbane (L5–10, Slice 1 + Slice 2: all 7 hexes `1305`, `1002`, `1103`, `1503`, `1302`, `1506`, `1706`) completed & live-Playwright verified (25 December 2026):**
Delivered verbatim unmodified SRD 5.2 `Centaur Trooper` (p. 269, live `Trampling Charge` Recharge 5–6), `Hippogriff` (p. 295, live `Flyby` no-OA on departure), `Griffon` (p. 292, live `Rend` DC 14 Claw Grapple), and Gargantuan `4×4` `Roc` (CR 11, 248 HP, p. 317, live `Talons` DC 19 Grapple/Restrained + `Swoop` drop mitigated by `Feather Fall` / Ethanfeld Feather-Fall Charm) alongside X1 leaders in `srd/creatures_ostrobard.py`, wired into live combat (`game_monsters.py`, `srd/opportunity.py`, `srd/creatures_legacy.py`). Mounted Slice 1 (`1305` Muncaester & Duke Caedwine, `1002` Wedmor & Lord Octa, `1103` Centaur Rustlers, `1503` Hippogriffs at Egbert's Farm) and Slice 2 (`1302` Camden Iron Mines & Lord Varxis, `1506` Ethanfeld & Lord Ingwold's Dragonbane Company, `1706` Four Rocs & Fallen Young Red Dragon + 300 yd charred 5th roc) in `campaign_packages.optional_arc_packages()`, `campaign_arcs_ostrobard.py`, `campaign_arcs.py`, `campaign_regions.py` (Schema 13 & all `10/10` baseline SQLite fixtures preserved; `rumor.bm.05` & `rumor.bm.15` true, `rumor.bm.20` guarded false/refutable; cross-arc Borders `0702` Muncaester Caravan Ledger recognized at banquet; non-overlapping `4×4` multi-Roc arena placement; live Pyrocantha Salve +1 AC, Camden Cold Iron +1 Atk, Feather-Fall Charm, and Dragonbane Ridge Flare buffs), `OstrobardArcWorkspace.tsx`, and the Ostrobard X2 Quantitative Balance Review (`adventure/ostrobard_balance.py`). All bespoke sprite-map foundations for 3D modelling are shipped, synced in `assets_index.json`, and verified: **16/16** `2048×256` binary-alpha sprite sheets (`4` poses × `8` dirs for `centaur_trooper`, `hippogriff`, `griffon`, `roc` — all passing `check_sheet.py`), **4/4** creature 3:4 HUD portraits, **5/5** Ostrobard lord/NPC portraits (`duke_caedwine`, `lord_octa`, `farmer_egbert`, `lord_varxis`, `lord_ingwold`), and **8/8** `1536×1024` bespoke scenes and regional map. Passed `scripts/verify.py --without-backend` (`17/17` freezes, strict TS, ESLint 0 warnings, `158` demos / `60` named cases), `74` Ostrobard/regional/atomic-store + `27` adapter-contract/borders-resume backend tests, and isolated live Playwright visual playtesting (`:8094`/`:3094`) across all 4 `?check=` demos, all 7 hexes (`1440×900` & `1280×720`), live 3D Centaur and Gargantuan CR 11 Roc combat, and `page.reload()` persistence with `0` errors.
[Arc plan & delivery record](ostrobard/PLAN.md) ·
[Grill decisions](ostrobard/GRILL_DECISIONS.md) ·
[X2 Balance Review](ostrobard/X2_BALANCE_REVIEW.md) ·
[Learnings](../../../learnings/2026-12-25-blackmarsh-ostrobard-integration.md)

**Blackmarsh — Dragon Alliances and the Mountain (L10–12, Slice 1 + Slice 2: all 5 hexes / 6 sites `1506`, `1902`, `2105`, `1307`, `1309` Slopes & `1309` Wizard's Isle) completed & live-Playwright verified (25 December 2026):**
Completes the final remaining full campaign arc from [`BM24_RECONCILIATION.md`](BM24_RECONCILIATION.md). Delivered reusable SRD 5.2 tactical altitude, melee/OA vertical-reach, and non-hover aerial falling (`srd/flight_rules.py`, p. 182, mitigated by `Feather Fall` / `feather_fall_charm`), `12` exact unmodified SRD 5.2 stat blocks (`Red Dragon Wyrmling` CR 4, `Young Red Dragon` CR 10, `Adult Red Dragon` Dakack CR 17, Gargantuan `4×4` `Ancient Red Dragon` Scytheback CR 24, `Wyvern` CR 6, `Chimera` CR 6, `Manticore` CR 3, `Gargoyle` CR 2 Flyby, `Pegasus` CR 2, `Dryad` CR 1, `Mage` CR 6, `Archmage` CR 12, `Shield Guardian` CR 7) + `3` explicitly marked X1 named blocks (`Naomi`, `Wizard of the Isle`, `Cee-Three`) in `srd/creatures_dragon_mountain.py` with live cone **Fire Breath**, **Legendary Resistance**, **Legendary Actions**, **Magic Resistance**, and **Shield Guardian** `Bound`/`Regeneration`/`Protection` wired into `combat.py`, `srd/opportunity.py`, `srd/saves.py`, `game_monsters.py`, and `game_turn_effects.py` (preserving frozen `srd/monsters.py` untouched). Mounted Slice 1 (`1506` Ethanfeld Dragonbone Trailhead, `1902` Scytheback's Ruined Settlement & Abandoned Silver Mines canonically pointing to `2105`, `2105` Scytheback, Dakack & Brood) and Slice 2 (`1307` Naomi's Island, `1309` The Mountain That Fell Cliff Perimeter & Viz Slopes, `1309` Wizard's Southwest Isle & Cee-Three) in `campaign_packages.optional_arc_packages()` (`13` total options across `7` regional arcs), `campaign_arcs_dragon_mountain.py`, `campaign_arcs.py`, `campaign_regions.py` (Schema 13 & all `10/10` immutable baseline SQLite fixtures preserved; `rumor.bm.06` guarded **False** & refutable at `1309`; cross-arc K1 ties to `1807` Raven cipher, `1706` fallen young dragon, and `2416` Sapphire Enchantress; live Fire-Resistance Draught / Dragon-Scale Ward & Silvered Anchor-Bolts buffs; `144,000` party XP across L10→L12 with noncombat XP parity), `DragonMountainArcWorkspace.tsx`, `21/21` approved text assets, and the `3,200`-trial X2 Quantitative Balance Review (`adventure/dragon_mountain_balance.py`). Shipped & synced **6/6** bespoke `1536×1024` scenes/regional map, **9/9** bespoke `384×512` 3:4 HUD portraits, and **4/9** bespoke 4-pose 8-direction `2048×256` sprite suites (`16/16` `check_sheet.py` PASS: `red_dragon`, `gargoyle`, `wizard_of_the_isle`, `cee_three`); **still queued post-quota** (after `gemini-nano-banana-3` HTTP 429): bespoke 4-pose sprite suites for the remaining 5 kinds (`wyvern`, `chimera`, `manticore`, `naomi`, `dryad` — currently bound cleanly in `assets_index.json` onto synced stand-in sprite sheets with zero duplicated files while keeping bespoke portraits). Verified locally via `scripts/verify.py --without-backend` (`17/17` freezes, `2064/2064` full image decodes, `167` demos / `60` named cases, strict TS, ESLint 0 warnings), `110/110` backend pytest tests, and isolated live Playwright visual playtesting (`scripts/qa_dragon_mountain_live.py`, ports `:3095`/`:8095`) across all 9 `?check=` demos, all 6 sites, 3 live 3D battles, `page.reload()` SQLite persistence, and `1440×900` / `1280×720` viewports (`0` errors).
[Arc plan & delivery record](dragon_mountain/PLAN.md) ·
[Grill decisions](dragon_mountain/GRILL_DECISIONS.md) ·
[X2 Balance Review](dragon_mountain/X2_BALANCE_REVIEW.md) ·
[Learnings](../../../learnings/2026-12-25-blackmarsh-dragon-mountain-integration.md)

Use the preserved earned BM23 quartet at the Binding Room and the recorded
Castellan fight to measure Life Drain pressure at level three. Read the pinned
SRD 5.2 blocks and test the actual resolution and recovery paths. Evaluate
encounter pressure separately from stat fidelity. Any encounter or source
revision requires a recorded balance decision and a new compatible package.

The coordinator owns source interpretation and the X2 decision (A). Repeatable
candidate checks and quantitative encounter probes are bounded work (B), with a
separate review pass. No new artwork is required for these checks.

Accepted direction: 26 September 2026. The opening's bounded BM08 player
integration and local acceptance are complete; the full campaign remains a
staged build. BM09 reconciliation selected the Castle Blackmarsh undercastle
as the next district ([BM09 record](BM09_RECONCILIATION.md)). BM10 froze its
[manuscript](UNDERCASTLE.md), [contracts](UNDERCASTLE_CONTRACTS.md) and reviewed
catalog ([evidence](BM10_VERIFICATION.md)). BM11 made one campaign own an
ordered set of pinned packages, with explicit migration of existing saves
([delivery](BM11_OWNERSHIP.md)). BM12 implemented the district consumers and froze
candidate contract v2 and the BM13 procedure ([delivery](BM12_CONSUMERS.md)).
BM13's [original trial](imports/undercastle/RESULTS.md) and
[revision2](imports/undercastle-v2/RESULTS.md) remain failed historical trials.
The authorized [revision3 cycle](imports/undercastle-v3/RESULTS.md) passes all five
unchanged imports, 360 frozen behavior checks and 75 isolated negative probes,
with sealed primary and fresh independent source reviews. BM13's bounded
authoring/backend gate and BM14 presentation are complete. BM15 registered the
undercastle for players and completed its normal-UI journeys
([record](BM15_PLAYER_JOURNEYS.md)). BM16 [reconciled delivery](BM16_RECONCILIATION.md)
and selected the undercastle's second level (levels 3→4), preceded by a
versioned statue correction with a package upgrade migration (BM17) and
exploration healing (BM18). BM17 [shipped](BM17_UPGRADE.md) undercastle@3 (a
recorded study-side statue erratum under candidate contract v4) and the
`upgrade-district-v1` migration for existing saves. BM18 [shipped](BM18_EXPLORATION_HEALING.md)
exploration healing (Healing Word, Cure Wounds, Potion of Healing). BM19
[froze](BM19_VERIFICATION.md) the second level, "the lower works": seven rooms,
four fights, one new SRD creature (the Wight) and a reviewed catalog, with a
[asset brief](BM19_ASSET_BRIEF.md) as step BM19a. BM19a now has nine indexed
environment images; BM22 completed its Wight sheets/portrait prerequisite
([delivery](BM19A_ASSETS.md)). BM20 [implemented](BM20_CONSUMERS.md) the level-two
consumers under candidate contract v5 (exact Specter and Wight, persistent Hit
Point maximum reduction, Poisoned Darts, imported facts and descriptions,
conditional rests, a district extending a joined district) with a hand-authored
development fixture. BM21 [ran one fresh-context import](imports/undercastle-l2/RESULTS.md)
under a new frozen procedure and `@3` extension surface: the gate **failed** on
one field (the descent declared known; an interior-discovery validator rule the
packet never states). Both reviews find the content otherwise faithful, and a
labelled one-field diagnostic passes every check. Output retained unrepaired.
[Revision 2](imports/undercastle-l2-v2/RESULTS.md) added authoring guide revision 6
(every enforced validator rule) and one new fresh import: it validates, passes
6/6 fight checks and 20/20 isolated probes and both reviews accept it, but 6 of
45 frozen route checks fail on driver assumptions copied from the fixture (a
labelled diagnostic passes 45/45). A recorded, user-approved
[evaluator erratum](imports/undercastle-l2-v2-erratum/RESULTS.md) corrected those two
driver assumptions; the unchanged raw output then passed 45/45, so **BM21 is
complete** and revision 2's run-01 is the accepted level-two import.
BM22 [completed presentation](BM22_PRESENTATION.md): Wight art, composed lower-works
map/scenes, chapel art variant, Thale arrival challenge, independent objectives and
maximum-reduction display in a labelled development consumer. BM23 now registers
the unchanged accepted import for players: the user-authorized BM08 replay earned
2,775 XP each and four confirmed level-four choices, with real rests/spending,
restart/save/recovery and desktop/legacy checks. [Journeys](BM23_PLAYER_JOURNEYS.md).
BM23 commit `b778f1a34c0ca0c9ad9e8fbf5fca601e60549278`
[passed hosted Verify](https://github.com/s-lund/tactical-engine/actions/runs/36973304155).
Life Drain remains an X2 risk. [BM24 reconciliation](BM24_RECONCILIATION.md)
records the exact BM17–BM23 publication results and C5's level-five consumer
gaps. **BM24 is complete:** the user selected botanical dwellings 0814 for a
full route earning level five, level-five support for the Champion/Draconic/Life/
Thief quartet first, and connected optional arcs with planned level ranges.
The record includes the wider provisional arc outline. The user's parallel-work
request revises BM25–BM33 scheduling through the [parallel delivery plan](PARALLEL_PLAN.md),
which owns start gates, disjoint files and rolling integration.
**Ready together: BM25a mechanics/interfaces, BM25b botanical design and BM25q
acceptance preparation.** Reviewed contracts release independent implementation,
candidate and art tracks; all required C5 support still precedes player registration.

4 October execution: actual candidate7 dispatch and Fear/Rogue consumers passed
whole exact-commit Verify. The successor packet and independent withheld-source
review also passed, releasing five fresh source-only imports. Root's
[native Web integration](BM29_NATIVE_WEB_INTEGRATION.md) installs ordinary-grid
ownership/API/aftermath and inspected presentation; publication is pending its
new exact revision. Measured/quiet contact, other prepared consumers, botanical
registration and G3–G5/BM33 acceptance remain open.

Manual-save follow-up: [Menu → Save game](../../../prompts/2026-09-26-blackmarsh-manual-saves.md)
now creates player-named immutable exploration/combat checkpoints. Load game opens
a separate expedition branch; autosaves and the named save remain independent.
Combat/pending-decision replay is engine-version-bound. This extends BM06/BM08
without completing general save migration or automatic live-combat durability.

## Scope and baseline

- Build the whole Blackmarsh campaign in bounded, playable increments while
  improving the general story-to-game workflow through demonstrated shortcomings.
- First district: Castle Blackmarsh (0913) and the Lanis lighthouse (0712).
  Faithful expansion of unspecified interiors, dialogue and consequences is
  authorized; additions must remain distinguishable from source facts.
- Proving party: four freshly created level-one heroes, Fighter, Sorcerer,
  Cleric and Rogue; future subclass paths are Champion, Draconic, Life and Thief.
  **Levels 1–4 describe the opening scope and current engine support only.
  The campaign will progress beyond level 4.** Implement higher-level progression,
  features, spells and creatures before dependent later areas; do not downscale
  the campaign to avoid that work. No final campaign level is asserted by source.
- Initial regional presentation: illustrated routes, not free hex exploration.
  Generate maps from the originals in the existing painted art style; retain
  geography, independent backend routes, discovery and UI labels.
- Existing Mill/Hollowbeck packages and saves remain independent and compatible.
  Per [The Road to the Castle](road_to_the_castle/DESIGN.md) (29 December 2026),
  both stories share the Ash valley geography (`1118–1116`, `[new]`) south of
  Castle Blackmarsh (`0913`) and connect into the campaign through the optional
  castle-gate handover and arrival memory without altering frozen district packages.
- Original source-only intake: `story/Blackmarsh/`; no runtime YAML or golden existed.
  Primary text: `Blackmarsh_Ver_11.rtf`; older PDF and map conflicts require
  recorded decisions. Inventory, hashes and anchor coverage are delivered in BM01.

BM24 fixes the next increment at **botanical dwellings 0814, levels 4→5** for the
continuing BM23 quartet. The full route budgets at least 14,900 new party XP;
partial/alternative routes receive explicit BM25 rewards. The
[campaign arc outline](BM24_RECONCILIATION.md#campaign-arc-and-level-outline)
plans optional Rangers/border, Atacyl-legacy, Raven, Vasan/coastal, Smoking Bay/viz
and dragon/Mountain arcs. Later level ranges are provisional until exact rules
conversion and route/risk review. Other classes' higher levels remain later C5
work; the quartet is the first higher-level proving roster.

## Source and reusable foundation

Reconnaissance read all 24 PDF pages and inspected the regional and town maps.
The RTF contains 75 keyed locales, 20 rumors and 11 town establishments. It
expressly names its text and the two Blackmarsh maps in its CC BY 4.0 designation.
Keep source attribution separate from the unchanged SRD NOTICE. The combined
Southland image/notes have separate provenance and are background only for now.

Already available: tactical combat/deployment, portable party resources and XP
through level four, exploration checkpoints, dialogue/checks/loot, authored
location rests, text catalogs, illustrated site maps, indexed sprites/portraits,
and isolated browser QA. Existing F1–F6 evidence certifies its declared journeys,
not this new campaign.

Verified gaps requiring bounded work:

| Requirement | Observed consumer / gap | Roadmap |
| --- | --- | --- |
| Ordinary mixed source intake | `extract_part.py` requires fixture PART headings; no durable source inventory/anchors | I1/I4 |
| Sandbox completion | Source supplies hooks and history, not a fully executable adventure; separate faithful authoring from extraction | I/X |
| Typed executable operations | BM05a strict v1 models/validation and BM05b separate deterministic backend interpreter; permissive legacy IR and later player integration remain | W1/W2 |
| Independent quests/outcomes | `WorldSession._refresh_quest` reads the first quest; initialization and settlement contain fixture behavior | W3 |
| Campaign return visits | BM06 separate durable campaign/party owner and persistent site histories; legacy WorldSession stays independent | K1/K2/K3; broader multi-package lifecycle remains |
| Authored route travel | BM06 persists declared local/charter costs, return state and whole checkpoints; wider wilderness simulation remains | K3 |
| New illustrated maps | BM07 separate typed district manifest/projector, visit/light-filtered art, explicit URLs in shared SiteMap; BM08 uses these in normal play; legacy tables remain independent | W3/P; broader fixture migration remains |
| Exact rules mapping | Curated resolver includes only seven creature names; catalog presence is not conversion proof | X1/X2 |
| Beyond level four | Advancement and accepted class/spell journeys stop at level four | New bounded progression increments before later districts |

## Root-roadmap dependencies

The root [PLAN.md](../../../PLAN.md) owns reusable engine capabilities; this
plan owns their Blackmarsh applications and acceptance. A district ships only
the required slices: it does not automatically complete the broader root item.

| Root item | Blackmarsh application | Campaign task / timing |
| --- | --- | --- |
| W1 — strict executable IR | Typed conditions, effects, costs, independent quest states and explicit creature variants; reject unknown executable fields. | BM05a authoring foundation and BM05b backend consumers delivered; broader migration open. |
| W2 — semantic loading/registration | Validate references, supported operations, solvable essential gates, reviewed text and package identity before registration. | BM05a/BM05b admission; BM08/BM15/BM23 exact accepted imports registered with bounded player journeys. Generic solvability remains open. |
| W3 — generic runtime/presentation | Survey and supplies settle independently; correct gp/XP events, checks, light-gated discovery, conditional prose and data-owned map presentation. | BM05–BM23 bounded campaign slices; lower-works rewards/disclosure inspected in normal play. Exact broader gaps in ENGINE_GAPS.md. |
| I1 / I3 — traceable import and five independent runs | Five passing fresh-context candidates under procedure revision 2, reviewed against withheld expectations; BM05b adds backend route tests for all five. | BM08/BM15/BM23 normal UI covers each selected accepted import; BM21's one lower-works import is not five-run conversion proof. |
| I2 / I4 — unseen-source and PDF certification | This reviewed adaptation is a playable-adaptation proving case, not automatic certification of arbitrary unseen Markdown or raw PDF/map import. | Retained broader importer work; BM04 cannot close these by itself. |
| X1 / X2 — rules adaptation and balance | Declare the existing Shortsword Bandit difference from the exact SRD entry; verify intended quartet, rewards, alternative paths and resource pressure. | BM03/BM05 baseline; BM08/BM15/BM23 quartet routes. BM23 confirms severe Specter/Wight drain pressure; statistical/general balance remains open. |
| K1 — setting and stable identities | Castle/lighthouse source keys, geography, actors, knowledge boundaries and reviewed route anchors. Source inventory alone does not implement the world. | BM01/BM03 foundation; BM06/BM07 implementation. |
| K2 — campaign ownership | One portable party, durable campaign instance and site histories; quest/NPC/item/reward ownership; compatible versioned saves. | BM06/BM11/BM17/BM20 ownership/migrations; BM23 proves three exact player pins, upgrade-before-join, actual drains across restart/named loads and separate recovery. |
| K3 — travel/lifecycle | Charter passage, costs, entry/return, discovery, aftermath and checkpoint recovery. This opening uses authored routes and hub rests. | BM06 backend delivered; wilderness, camping, deadlines and faction simulation follow their later districts. |
| K4 — campaign proving cases | Connected-site persistence and consequences, plus Mill/Hollowbeck Ash-valley placement and castle-gate handover/memory ([Road to the Castle](road_to_the_castle/DESIGN.md)); standalone play remains unchanged. | BM08 opening, BM15 first level, BM23 lower works/earned L4, and Road to the Castle Steps 1–10 (incl. Castle Intrigue Matthew Thanes & High Archivist Kestrel payoffs); additional proving stories remain open. |
| R1/R2, W6, P1–P4 — existing foundations | Reuse resources/saves, inventory/salvage, deployment, text/art workflows; repeat affected regression and visual checks. Completed foundations are not scheduled as new systems. | BM05–BM08 integration; additional chapter art still needs creation and inspection. |
| C5 plus required C/E/W4/W7 slices | Higher advancement/classes/spells/creatures; source-required utility magic, movement, item powers and equipment rules. Only implement each before the district that depends on it. | Quartet level five: BM25a releases reviewed interfaces for concurrent BM26a foundation and BM27/BM28 modules; district contracts separately release BM26b/BM29/BM31a. Real integration and acceptance precede botanical registration; later levels/classes remain open. [Scheduling/ownership](PARALLEL_PLAN.md). |

BM09 turned the selected next district, the first undercastle level, into the
bounded BM10–BM16 task set below, including its required root slices (K2
multi-package ownership, W1/W3/W6 lock/trap/device consumers, K4 cross-district
consequence). Other locales stay in the source coverage and campaign backlog,
**not yet decomposed into implementation tasks for every one of the 75 locales**. No live
server-push work (T1), free-hex movement or complete class catalogue is needed to
start this opening. The campaign will continue beyond level four.

## First district contract

- Hub: harbor arrival, Temple of Thor contact and Scholar's Inn lodging. Other
  establishments stay in the campaign inventory, not fake functional shops.
- Authored opening: survey the abandoned lighthouse and report its condition.
  Preserve its history and uncertainty; do not establish Atacyl's return.
- Expedition: exterior, tower and a bounded accessible underground area;
  negotiable scavengers, optional combat, an environmental obstacle with an
  alternate solution, and optional recoverable supplies. Detailed scene and
  reward contracts are BM03 outputs, preceding runtime/art work.
- Routes: full survey, partial report, refusal, pre-combat withdrawal, defeat
  and checkpoint recovery. Settlement ends the commission, not the campaign.
- No essential progress depends on one class, spell or one-shot successful check.
- Rest at authored hub locations. Travel has declared routes, time and approach;
  no implied wilderness survival, ship combat or free swimming from map artwork.
- Retain discoveries, resolved encounters, NPC outcomes and collected rewards on
  return. No entry refill, duplicated loot or extra party-state owner.
- Generate regional, town and lighthouse maps; labels/hit areas remain UI data.
  Concealed interiors are not painted into an unrevealed player map.
- Reuse suitable indexed art. New consuming scenes receive backgrounds/portraits;
  new combatants require the full sprite workflow. No speculative asset batches.
- Text uses scene briefs, separate writing/continuity review, stable catalog IDs
  and current review fingerprints. Record actual writer/reviewer identities.

## Tasks and dependencies

A = strong reasoning/writing/review; B = bounded extraction/wiring; C = image tool.
These are capability responsibilities, not instructions to launch extra agents.
The current agent may fill A/B with explicitly recorded same-agent review.

| ID | Status | Deliverable / role | Depends on | Acceptance / reviewer |
| --- | --- | --- | --- | --- |
| BM01 | complete | Reproducible source intake, hashes/anchors, whole-setting coverage and contradictions; B extraction + A interpretation | source reconnaissance | eight files and 143 anchored requirements, including 75 locales/20 rumors/11 establishments; see SOURCE_REVIEW.md and VERIFICATION.md; A same-agent review |
| BM02 | complete | Reusable setting/staged-resume workflow and regression tests for intake; A/B | BM01 | ten focused tests, deterministic re-extraction/coverage checks, skill validation and root Verify pass; A same-agent review |
| BM03 | complete | [Opening manuscript](OPENING.md), [scene/reward/route contracts](CONTRACTS.md), 83 reviewed text assets and 22 frozen import expectations; A writing + separate same-agent A review | BM01 | facts/additions/adaptations separated; paper routes and quartet reward pacing reviewed; [evidence](BM03_VERIFICATION.md), [runtime gaps](ENGINE_GAPS.md); no independent model or playthrough claimed |
| BM04 | complete: bounded authoring | Five independent imports of the frozen adapted manuscript; inherited primary settings + A evaluation and separate fresh-context review | BM02/BM03/BM05a | [v1 trial](imports/v1/RESULTS.md) retained; [revision-2 results](imports/v2/RESULTS.md): 5/5 valid, 110 mapped cases, 30 negative probes, no raw-output corrections; runtime unproven |
| BM05 | complete: bounded backend | Typed required operations, semantic loading, per-quest and generic scene consumers; A | BM03 | negative validation, backend alternatives and existing-adventure regressions; A; full journeys BM08 |
| BM05a | complete | Minimum typed candidate operations and semantic loader; freeze schema/procedure for import evaluation; A | BM03 | 65 focused tests; strict v1 schema, semantic/reference checks and frozen procedure; [evidence and bounded solvability limit](BM05A_VERIFICATION.md); A same-agent review |
| BM05b | complete: bounded backend | Generic quest/scene/action consumers and independent once-only settlement; A; [runtime evidence](BM05B_RUNTIME.md) | BM05a/BM04 | all-five backend routes/combat, per-quest transactions, effects, optional decisions, legacy regressions and root Verify passed; normal UI integration follows BM08 |
| BM06 | complete: bounded backend | [Campaign identity, site persistence, routes, save compatibility and ownership](BM06_PERSISTENCE.md); A | BM04/BM05 | all-five disk routes, subprocess restart, CAS/storage faults, recovery and legacy saves; 75 new tests; root Verify passed; separate A audit |
| BM07 | complete: bounded presentation | [Package-driven maps/discovery and reviewed district assets/text](BM07_PRESENTATION.md); primary art/UI/review, inherited-primary subagent backend/tests | BM03/BM05/BM06; source anchors reviewed | 19 bindings / 12 new paintings + reused bandit portrait; 37 focused checks, filtered real-state preview and visual review; root Verify evidence in delivery |
| BM08 | complete: bounded player integration; desktop presentation follow-up | Picker registration and opening player integration; A; [journey evidence and retained limits](BM08_PLAYER_JOURNEYS.md) | BM04–BM07 | intended quartet peaceful/combat routes, earned L2, true restart, separate solo defeat/recovery, initial refusal, affected legacy journeys and root Verify passed; published `f748e1b` passed hosted Verify; later desktop layout checked separately |
| BM09 | complete: planning | [Reconcile delivery, workflow findings and next-district dependencies](BM09_RECONCILIATION.md); A/B | BM08 | Every claim checked against `bbde172`; hosted Verify recorded for the desktop and manual-save follow-ups; three skill corrections; undercastle selected and decomposed; grill questions and image needs recorded; same-agent review |
| BM10 | complete: authoring | [Manuscript](UNDERCASTLE.md), [contracts](UNDERCASTLE_CONTRACTS.md), 120-asset [catalog](../../../content/text/blackmarsh_undercastle.yaml), 27 withheld [expectations](undercastle-expectations.json) and [freeze](undercastle-freeze.json); A writing + separate same-agent A review | BM09; user grill answers | [Evidence](BM10_VERIFICATION.md): SRD stat/trap/price/XP review, seven editorial corrections, freeze in root Verify, [engine gaps](ENGINE_GAPS.md#undercastle-bm10); no runtime claim |
| BM11 | complete: backend | [Campaign ownership across districts](BM11_OWNERSHIP.md): pinned package set, versioned migration of BM06/BM08 saves and manual saves, typed cross-district extensions and facts; A same-agent review | BM10 fact identities | Genuine BM10-engine autosaves/manual saves resume; the development district joins an existing expedition; true restart; refused, stale, faulted and corrupt migrations leave the source intact; 44 new tests |
| BM12 | complete: backend + contract | [District consumers](BM12_CONSUMERS.md): typed traps/lock/noise, several encounters, exact SRD stat blocks with enemy spellcasting, shop/price table/Dax quality, temple potions, party-level condition, speaker-profile check, Accept defeat; [contract v2](../../adventure-candidates-v2.md) and [BM13 procedure](IMPORT_PROCEDURE_UNDERCASTLE.md) frozen; A same-agent review | BM10, BM11 | 85 new tests: every contract paper route, negative validation, atomicity/stale/cancelled intents, no loot duplication, real seeded fights, restart; legacy fights unchanged |
| BM13 | complete: bounded authoring/backend gate | [Revision3 five-import evidence](imports/undercastle-v3/RESULTS.md), sealed primary and fresh independent source review; 135 mapped cases; prior failed trials unchanged | BM12, unchanged v3 consumers and versioned procedure3 | Five CLI/composition passes, 360 frozen behavior checks, 75 isolated negative rejections; root Verify passes; art and normal-player acceptance remain BM14/BM15 |
| BM14 | complete: presentation | [Presentation delivery](BM14_PRESENTATION.md): 31 bindings across opening + unchanged revision-3 run-01, 11 new paintings, composed disclosure and development previews; A + C | BM10 contracts, BM12 projection, BM13 accepted import | 16 targeted checks; PC sizes, all rooms/portraits and three arenas/four yaws inspected; root Verify passes (1,640 tests, three skips, eight browser checks); exact-commit hosted result in publication handoff |
| BM15 | complete: player integration | [Journeys and fixes](BM15_PLAYER_JOURNEYS.md): run-01 registered with player bindings, composed art, one-room Withdraw, shop/document/container/trap/defeat controls, recorded player-layer freeze release; A same-agent review | BM11–BM14 | Genuine BM08 L2 quartet joined, refused/admitted, trap failure and success, ossuary pressure, full route to earned L3; true restart; manual save/load across districts; fresh L1 party Accept defeat; 1366/1920/3440; legacy loads; nine UI defects fixed; root Verify; hosted Verify in publication handoff |
| BM16 | complete: planning | [Reconcile delivery and select the next increment](BM16_RECONCILIATION.md); A/B | BM15 | BM10–BM15 claims checked against `4bcc54f`; six missing hosted results recorded; two skill corrections; grill answered; undercastle level two selected and decomposed; same-agent review |
| BM17 | complete: package revision + migration | [Undercastle @3 and district upgrades](BM17_UPGRADE.md): recorded study-side statue erratum (candidate contract v4, text supplement), `upgrade-district-v1` at quiet checkpoints, one-time notice, recorded BM17 release of the v3 freeze; A same-agent review | BM15 | Both-side statue routes; genuine BM15-engine autosaves and manual saves upgrade; refused/stale/faulted/corrupt upgrades leave the source intact; true restart; normal-UI Load/Resume journeys; 34 new tests; hosted Verify in publication handoff |
| BM18 | complete: exploration healing | [Exploration healing](BM18_EXPLORATION_HEALING.md): Healing Word, Cure Wounds and Potion of Healing in district exploration (one round each, 1st-level slots, any-stash potions, Healing Word sight), `heal` intent, Healing panel, recorded BM18 release of the v3 freeze; A same-agent review | BM15 | Real slot/potion spend, refusals before spend, stale replay and restart; normal UI in the dark, rest-less study with a downed hero; 16 new tests; legacy unchanged; hosted Verify in publication handoff |
| BM19 | complete: authoring | [Level-two contract checkpoint](BM19_VERIFICATION.md): [manuscript](UNDERCASTLE_L2.md), [contracts](UNDERCASTLE_L2_CONTRACTS.md), 107-asset reviewed catalog, 33 withheld expectations, [freeze](undercastle-l2-freeze.json), [engine gaps](ENGINE_GAPS.md#undercastle-level-two-bm19); A writing with a separate same-agent A review | BM17, BM18; grill answered 30 September | BM10 standard; paper routes incl. refusal, combat, trap both sides, withdrawal, defeat, partial/full; creature provenance and challenge review; text and freeze checks in root Verify |
| BM19a | complete: assets (Wight finished in BM22) | Seven room paintings, unsealed chapel and entrance-only schematic; BM22 adds five Wight sheets and matching portrait. Built-in ImageGen, directed/reviewed by primary; [delivery](BM19A_ASSETS.md). Earlier rejected attempts retained as history. | BM19 | Environment inspections; Wight pixel/gray/checker, four idle yaws, four held poses, live inspect; source/public indexes synchronized |
| BM20 | complete: backend + contract | [Level-two consumers](BM20_CONSUMERS.md): [contract v5](../../adventure-candidates-v5.md) and freeze, exact Specter/Wight, Hit Point maximum reduction (record schema 4), Poisoned Darts, imported facts/descriptions, conditional rest, chained district, hand-authored development fixture, recorded BM20 release of the v3 freeze; A same-agent review | BM19; grill answered 1 October | 90 new tests: negative validation and composition, every paper route, exact traits and real seeded fights, drain persistence (resume, true restart, rests, advancement), join after the @2 → @3 upgrade, manual saves across three pins; legacy fights unchanged; root Verify; hosted Verify in publication handoff |
| BM21 | complete: bounded authoring/backend gate (revision 2 + evaluator erratum 1) | [One fresh-context level-two import](imports/undercastle-l2/RESULTS.md) under a frozen [procedure](IMPORT_PROCEDURE_UNDERCASTLE_L2.md), generated `@3` surface and label-based drivers; generator and fresh independent reviewer are Claude Opus 5.5 subagents; primary A review sealed first | BM20 | CLI rejects `$.locations[0].initially_known` (rule absent from the packet): 0/45 routes, 0/6 fights, 0/20 isolated probes on the raw output; mapping complete; both reviews otherwise faithful; one-field diagnostic `run-91` passes 45 + 6 + 20. Revision 2 ([results](imports/undercastle-l2-v2/RESULTS.md), guide revision 6): CLI pass, 39/45 routes (6 fail on fixture-shaped driver assumptions; diagnostic 45/45), 6/6 fights, 20/20 isolated probes, both reviews accept. [Evaluator erratum 1](imports/undercastle-l2-v2-erratum/RESULTS.md) (user-approved; tier IDs resolved semantically, dark-room check matches the oracle): unchanged raw output 45/45 routes; gate passes. Root Verify validates the accepted import |
| BM22 | complete: development presentation | [Delivery](BM22_PRESENTATION.md): accepted BM21 raw import unchanged, 40 bindings/five composed maps, seven-room discovery/light filtering, chapel variant, Thale once-only arrival, independent objectives, max-HP reduction and completed Wight art; primary implementation/writing with separate same-agent review | BM19a, BM20, BM21 accepted revision 2 | 11 presentation checks; live withdrawal/revisit/HP controls; 1366/1920/3440, four castellan yaws and synchronized indexes; root Verify 1,820 passed/3 skipped, 894 decodes; isolated browser smoke; exact-commit hosted Verify recorded in the publication handoff |
| BM23 | complete: player integration and hosted verification | [Player integration and journeys](BM23_PLAYER_JOURNEYS.md); unchanged accepted import registered, user-authorized genuine BM08 replay to earned L4, potion healing under pressure, terminal defeat plus Accept defeat, two restarts and named save/load; primary A, same-agent review | BM17–BM22 | 79 focused tests; normal UI, three desktop sizes/four combat yaws and affected Mill/Hollowbeck loads; root Verify 1,827 passed/3 skipped, 894 decodes, eight browser cases. Life Drain risk retained; `b778f1a` [passed hosted Verify](https://github.com/s-lund/tactical-engine/actions/runs/36973304155) |
| BM24 | complete: planning | [Evidence reconciliation, accepted choices, arc outline and C5 scheduling](BM24_RECONCILIATION.md); A/B, same-agent review | BM23 | BM17–BM23 exact-commit evidence; user confirmed all four choices; botanical 4→5, quartet first, optional arcs and BM25–BM33 dependencies. Local documentation checks; no new gameplay claim |
| BM25 | complete | Mechanics/interfaces ([BM25a](BM25A_VERIFICATION.md)), botanical design ([BM25b](BM25B_VERIFICATION.md), [design](BOTANICAL_DESIGN.md)), district/asset contracts ([BM25c](BM25C_VERIFICATION.md), [contracts](BOTANICAL_CONTRACTS.md)), reviewed manuscript/catalog/oracle ([BM25d](BM25D_VERIFICATION.md), [manuscript](BOTANICAL.md)), and acceptance prep ([BM25q](BM25Q_VERIFICATION.md), [acceptance](BM25_ACCEPTANCE.md)). A writing + separate A review | BM24; c/d use only relevant reviewed contracts | 0814 facts/additions separated, exact creature/rule review, full-route XP budget for BM23 quartet L4→5, alternate/partial outcomes, measured paths/travel/rest, required C/E/W/K slices and asset briefs complete |
| BM26 | complete | C5 advancement/resources/persistence foundation ([BM26a](BM26A_VERIFICATION.md), later extended through L1–L12 across all 12 SRD classes and schema 12) and strict Candidate8 schema/semantic loader/guide ([BM26b](BM26B_CANDIDATE_V8_INTEGRATION.md), [verification](BM26B_VERIFICATION.md)). A | BM25; BM29a references | XP boundary/stale/duplicate checks; proficiency/HP/slots; genuine autosave/manual migrations and refusals; strict Candidate8 validation/negative checks and freeze |
| BM27 | complete | C5 quartet class-feature and cantrip consumers ([Fighter](BM27_F_VERIFICATION.md), [Rogue](BM27_R_VERIFICATION.md), [Cleric/Sorcerer](BM27_CS_VERIFICATION.md), [restoration](BM27_RESTORATION_CONSUMERS_VERIFICATION.md), [visual controls](BM27_RESTORATION_VISUAL_CONTROLS.md)). A; ability-creation | BM25a/BM26a | Extra Attack/Tactical Shift, Cunning Strike/Uncanny Dodge, Sear Undead, Sorcerous Restoration, cantrip scaling, and ordinary UI/visual checks complete |
| BM28 | complete | C5 required subclass and L3 spell consumers ([Aid/Revivify](BM28_AID_REVIVIFY_INTEGRATION.md), [quiet Revivify](BM28_QUIET_MAIN_INTEGRATION.md), [Mass Healing Word](BM28_MASS_WORD_CONSUMERS_VERIFICATION.md), [Fear](BM28_FEAR_CONSUMER_PREPARATION.md), [Fireball](BM28_FIREBALL_CONSUMER_PREPARATION.md)), plus 10 Dec Temple of Thor `diamond_300gp` clerical supply. A + C | BM25a/BM26a | Mass Healing Word, Revivify (real materials/consent/death timing/in-campaign supply/restart), Fear, Fly, Fireball, slots/Metamagic, and live UI verification complete |
| BM29 | complete | Exact creature admission ([Giant Spider & Awakened Tree](BM29A_CREATURE_VERIFICATION.md)), measured runtime/support/web/object/quiet movement/foreign fog/elapsed consumers ([Main](BM29_NATIVE_MAIN_INTEGRATION.md), [Support/Quiet](BM29_SUPPORT_CURRENT_MAIN_INTEGRATION.md), [Measured](BM29E_MEASURED_RUNTIME_INTEGRATION.md)), plus 6 Dec measured Feather Fall Reaction and arena summon custody. A | BM25/BM26b | Versioned consumers, alternatives/escape, both-side hazards, once-only rewards, ownership/restart, measured Feather Fall, and arena summons complete |
| BM30 | complete: authored package registered; v12 I3 open | Reviewed authored `blackmarsh_botanical@1` ([authored option](BM30A_AUTHORED_PACKAGE_OPTION.md), [changelog](imports/botanical-authored-v1/CHANGELOG.md), fingerprint `a64b7a1ce379db96cc5fa578c1a5598beb7e11b08018a5bd85c9820ae50e40f4`) admitted and registered; source-only trials through [v11](imports/botanical-v11/RESULTS.md) preserved as rejected history | BM26b/BM29 | Authored package passed Candidate8, composition, and runtime acceptance; five-run source-only `I3` gate remains open pending a fresh v12 cycle ([v11 reconciliation](imports/botanical-v11/RECONCILIATION.md)) |
| BM31 | complete | Environment paintings, dwellings map, ability icons, and creature sheets ([environments](BM31A_ENVIRONMENT_ASSETS.md), [creatures](BM31A_CREATURE_ASSETS.md), [icons](BM31A_ABILITY_ICONS.md), [preview](BM31_BOTANICAL_DEVELOPMENT_PREVIEW.md)), completed 10 Dec with supplemental `loc.bmb.fork` (unrepaired + repaired) & `loc.bmb.east_walk` art, `loc.bmb.annex` map thumbnail, and 8-direction `downed` sheets for Spider & Tree. A + C | BM25c/BM30 | All indexes synchronized, 1,340/1,340 image decodes, 25 directional identities, disclosure/light/span-state filtering, and desktop/4-yaw visual inspection complete |
| BM32 | complete: rehearsal + polish playtest | Production `blackmarsh_botanical@1` pin, earned BM23 L4→5 quartet journeys ([earned checkpoint](BM32_EARNED_DEVELOPMENT_CHECKPOINT.md), [C5 checks](BM32_C5_FEATURE_CHECKS.md), [legacy checks](BM32_LEGACY_CHECKS.md)), plus 10 Dec polish playtest covering Temple diamond → live `Revivify` → restart, loud Herbarium cabinet route, 4-yaw Glasshouse & Root Court downed trees, revealed Annex thumbnail, and non-quartet L4→5 entry. A | BM26–BM31 | Earned L4→5, alternatives, partial/refusal, recovery, Temple diamond + live `Revivify`, restart/named load, non-quartet entry, legacy checks, and visual inspections complete |
| BM33 | complete: authored release reconciled (v12 I3 & X2 open) | [Release rehearsal & reconciliation](BM33_INTEGRATION_REHEARSAL.md) (hosted Verify `06dcc39`), [balance follow-up](BM33_IMPORT_BALANCE_FOLLOWUP.md), 6 Dec Feather Fall/summon custody, and 10 Dec Botanical polish reconciliation. A/B | BM32 | Truthful scope recorded; hosted Verify `06dcc39` passed before 6 Dec/10 Dec local-only follow-ups (Actions waived until 2027-01-01). Open: v12 `I3` five-run source-only gate, X2 Life Drain/encounter balance, next district (`0918` or deeper undercastle) |

BM05a and BM05b are subdivisions of BM05, not additional campaign scope.
Critical path: BM01 → BM02/BM03 → BM05a → BM04 → BM05b → BM06/BM07 → BM08 → BM09
→ BM10 → BM11 → BM12 → BM13 → BM14 → BM15 → BM16 → BM17 (BM18 alongside) → BM19
→ BM20 → BM21 → BM22 → BM23 → BM24. BM19a (user art) runs alongside BM20/BM21
and must finish before BM22.
BM19a is complete, including its Wight prerequisite delivered during BM22.
BM04 generation agents' authorized scope was their own candidate directories;
they did not edit the engine/visualizer or inspect the evaluator's oracle.

The [parallel dependency graph and ownership plan](PARALLEL_PLAN.md#dependency-graph)
supersedes the next linear chain. G0 releases foundation/features/spells; G1
releases validator/creatures/world/art; G2 releases frozen candidate generation.
These tracks join for actual runtime/visual checks at G3, then earned journeys
at G4 and reconciliation at G5. Per-slice releases and rolling integration shorten
unnecessary waits; the longest prerequisite branch determines the delivery path.
This planning revision launches no workers. Only one worker edits/screenshots
the visualizer, and shared backend files have explicit owners.
BM04 tests whether generation faithfully produces the reviewed adventure in a
defined executable format. BM05a supplies that format and its validation; it
does not require building the whole runtime first. Exploratory imports against
today's permissive schema could identify gaps, but would not qualify as the
five acceptance runs. If a trial exposes a schema defect, retain its failure,
revise/version the schema and rerun the required independent set before acceptance.
Update affected root PLAN.md entries at each shipped substep; keep broader
unchecked requirements visible even when a Blackmarsh-specific slice passes.

Broader source-required work is retained, not silently removed: viz rules,
factions, multiple simultaneous hooks, wilderness rests/supplies, large forces,
water/air/subterranean travel and higher-level classes/spells/creatures. Introduce
these in bounded increments before their dependent districts. The absent Ruins
of Ramat is not reconstructed from memory. Full raw-PDF importer certification
remains separate from a curated, playable adaptation.

## Acceptance matrix

| Evidence | Required scenario | Status |
| --- | --- | --- |
| Source fidelity | all source files; anchor/hash traceability; conflicts and absent source | source review/traceability complete BM01; adapted-manuscript import fidelity passed BM04; arbitrary source conversion remains open |
| Intake behavior | ordinary Markdown/RTF/PDF; blank/image-only pages and malformed input; reproducible output | complete BM02; no OCR or automated map interpretation |
| Import fidelity | five independent adapted-manuscript imports; independent expectations | revision 2 passed all five, 22 mapped cases each and separate semantic review; first failed set retained; authoring only |
| Adapted manuscript | complete opening, independent quests, branch/revisit prose, source/addition boundaries and frozen oracle | complete BM03; 83 approved unbound text assets, 22 paper acceptance cases; no runtime acceptance |
| Executable content | invalid effects/IDs/requirements rejected; essential gates solvable | BM05a/BM05b authoring/backend evidence plus BM08 normal opening routes; no claim of general solvability |
| Normal journey | creator → saved quartet → picker → commission → travel → encounter → return/settlement/revisit | BM08 normal-created quartet completed full peaceful survey/supplies, earned L2 and return/revisit; separate fresh quartet completed combat/partial |
| Alternatives | peaceful/combat, partial/refused, failed checks, early withdrawal | BM08 peaceful/combat, partial, failed authored Intelligence (Investigation) check/manual clearance and early withdrawal/abandon observed; separate solo Dawn initial refusal preserved 7 gp and zero XP |
| Persistence | HP, conditions, uses/slots, ownership/XP, time, discovery, quests/NPCs/rewards; reload and real restart | BM08 true restart preserved full peaceful projection/fuel and combat resources; earned L2, Short Rest/revisit and combat-route Long Rest observed |
| Failure | defeat with existing checkpoint recovery; stale/duplicate requests | BM08 explicit interrupted-deployment recovery and separate solo Cleric terminal-defeat recovery preserve party/clock; API stale/duplicate guards tested; passive quartet stabilized, so is not defeat evidence |
| Visual | region/town/site discovery, HUD, art at four relevant combat yaws | BM08 normal picker/load/recovery/defeat, scene art, four combat yaws and log inspected; 390×844 had no overflow and travel worked; historical BM07 preview retained |
| Regression | affected Mill/Hollowbeck journeys, old saves, root Verify | BM08 root Verify passed 1,475 tests, 3 skipped plus asset/frontend checks; normal Mill food/first combat/save-load and Hollowbeck acceptance/street/save-load passed with separate ownership; affected paths, not a full F5 repeat |

## Delivery and resume record

- Baseline revision: `0fe4b44245a83f54cd3df5e60b3a794fb2cb6b42`.
- User-provided `story/Blackmarsh/` was untracked at start; preserve originals.
- Earlier checkpoint: **BM01/BM02 source foundation**, 26 September 2026.
  [Source review](SOURCE_REVIEW.md), [whole-setting coverage](SOURCE_COVERAGE.md),
  [machine-readable ledger](coverage.json), [verification](VERIFICATION.md).
  Source fidelity is not import/playability proof.
- Completed checkpoint: **BM03 reviewed opening**, 26 September 2026.
  [Manuscript](OPENING.md), [contracts](CONTRACTS.md),
  [canonical text](../../../content/text/blackmarsh_opening.yaml),
  [frozen inputs](opening-freeze.json), [expectations](import-expectations.json),
  [editorial review](../../writing/blackmarsh-opening.md),
  [gaps](ENGINE_GAPS.md), [verification](BM03_VERIFICATION.md).
  Eight locations, two independent quests, one optional two-scavenger encounter;
  full report earns the proving quartet level two. The whole campaign goes
  beyond level four. No picker entry, runtime package, generated artwork or
  playable Blackmarsh has been delivered yet.
- Completed checkpoint: **BM05a candidate foundation**, 26 September 2026.
  [Format/semantics](../../adventure-candidates.md), [contract freeze](candidate-contract-freeze.json),
  [import procedure](IMPORT_PROCEDURE.md), [verification](BM05A_VERIFICATION.md).
  Authoring validation only; no generated candidate, runtime consumer or new art.
  Local root Verify passed: **1,241 tests passed, 3 skipped**, plus all schema,
  freeze, source, text/asset/catalog and frontend checks. 65 focused tests passed.
- Completed checkpoint: **BM04 revised authoring gate.**
  The [first trial](imports/v1/RESULTS.md) remains failed and retained.
  [Guide revision 2](../../adventure-candidates/authoring-guide-v2.md) and the
  [frozen procedure](IMPORT_PROCEDURE_V2.md) clarified text kinds, reference
  domains, callback ownership and free reread paths. The [new trial](imports/v2/RESULTS.md)
  passed all five unchanged raw candidates, 110 mapped expectation cases and
  30 negative probes. Primary reviews and a separate fresh-context reviewer
  found no material authored-semantic deviation. BM03 inputs/oracle and v1
  schema/validator remain unchanged. This closes bounded adapted-manuscript
  authoring acceptance, not runtime or general source conversion.
  BM05b subsequently implements its backend consumers; persistence and visual
  acceptance follow BM06–BM08.
  No repeated preference questions are
  needed for the already accepted scope.
- BM04 local verification: [root Verify and retained-evidence checks](imports/v2/VERIFICATION.md)
  passed, including **1,241 backend tests, 3 skipped**. No gameplay/UI change or
  Blackmarsh browser journey is claimed. This records the BM04 local checkpoint.
- Completed checkpoint: **BM05b backend acceptance complete.**
  [Implementation, routes and limits](BM05B_RUNTIME.md): independent quests,
  atomic state/RNG/rewards, declared conditions/effects/checks, real owned light,
  capacity/cache/rest and combat/deployment. Typed navigation/document/progress
  bindings consume existing reviewed text. All five imports pass backend full,
  partial, supplies-order and seeded combat routes. Combined new/legacy targeted
  verification passed 162 tests; final root Verify passed **1,328 backend tests,
  3 skipped**, plus all source/schema/freeze/text/asset and frontend checks.
  At that checkpoint there was no public scenario/REST/UI registration or disk-save
  evidence. BM06 subsequently adds the backend persistence described below.
- **Completed checkpoint: BM06 backend acceptance complete.** [Delivery and boundaries](BM06_PERSISTENCE.md):
  durable campaign/party IDs, persistent site histories, one state/resource/RNG
  owner, atomic SQLite/CAS, version/package checks and complete nested saves.
  All-five disk routes, subprocess restart, independent settlement/items, spent
  resources, explicit precombat/defeat recovery, real combat aftermath and fault
  injection have retained tests. Separate persistence review findings were fixed.
  Combined campaign/district/legacy checks passed 159 tests before final nested
  corruption probes; final root Verify passed **1,403 backend tests, 3 skipped**,
  including all **75 new campaign/store tests**, plus source/freeze/text/assets
  and frontend checks. Published before BM07 as
  `652068a174862a22387817a6558e743e344dd349`; its
  [hosted Verify passed](https://github.com/s-lund/tactical-engine/actions/runs/36246627389).
- **Completed checkpoint: BM07 bounded presentation complete.**
  [Delivery, preview instructions and evidence](BM07_PRESENTATION.md): separate
  strict manifest, backend map/scene projection, existing durable discovery,
  reviewed art and approved prose in the shared consumer. 19 requests bind
  12 new paintings and one reused portrait file. Frozen inputs and BM06 save
  fingerprints remain unchanged. BM08 subsequently adds REST/picker/player controls and
  intended-party journeys. The local development preview is explicitly read-only
  recorded evidence, not a registered scenario. The publication handoff records
  the exact BM07 commit and hosted Verify result separately;
  final local root Verify passed **1,440 backend tests, 3 skipped**, including
  37 presentation tests, plus all source/freeze/text/assets/frontend checks.
- **Current checkpoint: BM08 bounded player integration and local acceptance complete.**
  [Primary journey record and retained limits](BM08_PLAYER_JOURNEYS.md),
  [recorded evidence](BM08_EVIDENCE.json).
  Separate campaign REST ownership, filtered projections, normal picker/load,
  owned-item/light/rest controls and transactional advancement/preparation are
  integrated without changing the frozen opening or cloning site resource bags.
  The normal-created Ada/Ember/Dawn/Shade quartet completed peaceful full survey
  and supplies: **47 → 95 gp, 350 XP each**, including a failed authored
  Intelligence (Investigation) check/manual
  clearance, dark-room owned light/cache, a true backend restart preserving the
  complete projection and fuel, all four earned L2, Short Rest and no-repeat revisit.
  A separate fresh quartet won normal combat in five player turns with Ember/Dawn
  slot spending, collected salvage, survived a true restart with exact resources,
  filed a partial report (**47 → 62 gp, 125 XP each**) and took a Long Rest.
  A third fresh quartet withdrew and abandoned with no reward; a real restart
  during deployment required explicit recovery and restored the whole party/clock.
  Terminal defeat/recovery was a separate **solo Dawn** UI case (eight passive
  End Turns; dead; revision 29 defeated → 30 restored). The passive quartet instead
  had a stable survivor: retain the existing [F5 recovery UX limit](../../f5-journeys.md),
  without claiming quartet defeat or changing death rules.
  Separate solo Dawn initial refusal left **7 gp and zero XP** unchanged.
  Root Verify passed **1,475 backend tests, 3 skipped**, **842/842 image decodes**,
  frozen inputs/source/inventories, TypeScript, zero-warning lint and frontend
  assertions; local log `tmp/bm08-verify-final.log`. Full TypeScript and changed-file
  lint passed after the final UI fixes. Normal Mill Wren food/first combat victory
  and save/load preserved spent slots; Hollowbeck acceptance/street/save-load
  preserved separate ownership. These are affected-path regressions, not a full
  F5 repeat. Picker/load/recovery/defeat, scene art, four combat yaws and the log
  were personally inspected; 390×844 had no overflow and travel was clickable.
  Initial publication `51c864e` passed main Verify/class-HUD checks but exposed a
  W7 stale-party departure race. The follow-up guards pending menu reads and
  pre-hydration Credits, with a held-response W7 regression; final publication
  `f748e1babb886d56f65a1169eb735745c4b74787` passed
  [hosted Verify](https://github.com/s-lund/tactical-engine/actions/runs/36259691542).
  The subsequent player screenshot exposed the narrow campaign page's poor use
  of a PC monitor. A desktop follow-up adds a viewport scene, party rail, bounded
  actions/map column and management dialogs; [checks and copy review](../../../prompts/2026-09-26-blackmarsh-desktop-layout.md).
  Short laptop and wide monitor composition are now explicit acceptance checks;
  narrow-screen overflow alone was insufficient. The previous green commit does
  not certify this later presentation work. Its own commit `1f66252` later
  [passed hosted Verify](https://github.com/s-lund/tactical-engine/actions/runs/36265443174),
  and the manual-save commit `bbde172` [passed](https://github.com/s-lund/tactical-engine/actions/runs/36268823670).
- **Completed checkpoint: BM09 reconciliation and next-district plan**, 27 September
  2026. [Record](BM09_RECONCILIATION.md). Checked all BM01–BM08 claims against
  `bbde172`, corrected two out-of-date CI statements, and applied three reusable
  skill corrections: desktop composition sizes, a UI/restart/manual-save gate for
  campaign districts, and early multi-package planning. Selected the Castle
  Blackmarsh undercastle (first level) because it is the source's own consequence of the
  Temple of Thor route, needs no new travel, fits levels 2→3, and reuses the seven
  curated SRD undead/cultist creatures and their art. A campaign record currently
  pins one package, so BM11 is required before a second district can join an
  expedition. Planning only: no tests rerun. Published as `5ea4d3d`;
  [hosted Verify passed](https://github.com/s-lund/tactical-engine/actions/runs/36297623495).
- **Completed checkpoint: BM10 undercastle contract**, 27 September 2026.
  [Evidence](BM10_VERIFICATION.md). The user answered the grill: any filed survey
  report earns the recommendation; admit level 1–2, tuned for 2; add Accept
  defeat; both a temple potion service and a Dax Brothers shop with +20% prices,
  a +1 quality bonus and buyback; five independent imports; 5–6 rooms. Six rooms,
  three fights (the loyalists can be let go), two SRD traps and exact SRD stat
  blocks. The intended quartet reaches level 3 on the full route. Local text and
  freeze checks passed. No runtime, art or import claims. **Next: BM11.**
  Broader W/I/X/K, migration, wilderness and progression beyond L4 remain open.
  Published as `3c55c11cf7bd573960baa2ba4a6527685f08f8be`; its
  [hosted Verify passed](https://github.com/s-lund/tactical-engine/actions/runs/36299254361)
  for that exact commit, which had also passed local root Verify (**1,482 backend
  tests, 3 skipped**).
- **Completed checkpoint: BM11 campaign ownership across districts**, 27 September
  2026. [Delivery](BM11_OWNERSHIP.md). Campaign record schema 2 pins an ordered
  package set; `record-v1-to-v2` and `join-district-v1` are explicit, append-only
  migrations committed by compare-and-swap. Draft candidate contract v2 adds typed
  extension imports, campaign-owned facts, extension scenes, greeting transitions
  and the `departed` resolution; composition proves imports against the pinned
  opening and rejects cross-package writes and divergent copied speaker profiles.
  Legacy evidence uses genuine BM10-engine payloads. The undercastle is a
  hand-authored development fixture registered only in tests; players get it in
  BM15. Local root Verify passed: **1,526 backend tests, 3 skipped** (44 new),
  842/842 image decodes, all source/freeze/text/asset checks and TypeScript/lint/frontend
  assertions (log `tmp/bm11-verify.log`). Published as
  `6f2d5750658d13a57860e4db4928911b56f602ae`; its
  [hosted Verify passed](https://github.com/s-lund/tactical-engine/actions/runs/36304613266)
  for that exact commit.
- **Completed checkpoint: BM12 district consumers and candidate contract v2**,
  27 September 2026. [Delivery](BM12_CONSUMERS.md). Typed traps (SRD Fire-Casting
  Statue and Poisoned Needle) with repeatable best-kept searches, no-roll and tool
  disarms; the Thieves' Tools strongbox with engine-previewed noise that starts
  the pens fight in the study after a checkpoint taken before forcing; exact SRD
  Skeleton, Zombie, Ghoul, Cultist and Cultist Fanatic (Undead Fortitude,
  Multiattack, Claw paralysis, necrotic riders, Command/Hold Person/Spiritual
  Weapon through the existing resolvers) in new modules used only by v2 fights,
  because the v1 freeze covers `srd/sheets.py`; the SRD price table, Dax shop,
  quality property and bundles; temple potions; `party_level_below`; Short-Rest-only
  stair; Accept defeat. Record schema 3 migrates trap/container state and item
  quality explicitly (genuine BM11-engine saves tested). Contract v2, the opening
  extension surface and the BM13 procedure are frozen and checked by root Verify.
  Local root Verify passed: **1,611 backend tests, 3 skipped** (85 new), 842/842 image
  decodes, all source/freeze (including the two new v2 freezes)/text/asset checks and
  TypeScript/lint/frontend assertions (log `tmp/bm12-verify.log`). The first
  publication `768a33e` [failed hosted Verify](https://github.com/s-lund/tactical-engine/actions/runs/36315499037)
  in the Mill lighting browser case: a latent read-before-response race in the QA
  script, not a BM12 behavior change ([learning](../../../learnings/2026-09-27-qa-read-before-response.md)).
  The follow-up waits for the backend; local Verify with all eight browser cases
  then passed (`tmp/bm12-verify-browser.log`). Follow-up commit
  `113353c6ce615a3dd2ee799d6b3dd38fb7dd2896`
  [passed hosted Verify](https://github.com/s-lund/tactical-engine/actions/runs/36317085161),
  confirmed during BM13.
- **Retained trial: BM13 undercastle imports**, 27 September 2026.
  [Results](imports/undercastle/RESULTS.md), [verification](imports/undercastle/VERIFICATION.md),
  [independent review](imports/undercastle/independent-review.md). Five fresh-context
  generations used only the nine-file frozen packet. No raw output or freeze was
  changed. Four pass the CLI/composition; run04 has an invalid empty scene.
  All five disagree with the oracle's entry identity and retain representation/
  scope gaps. Runs02/05 add a chart-active prerequisite that blocks first charting
  after partial/abandon. All 135 case reviews, 30 negative attempts (24 isolated),
  original route failures and evaluator corrections remain. BM12 routes total
  182 passes/18 assertion failures/50 setup errors; supplemental checks 28/4/8.
  Local root Verify passed **1,611 backend tests, 3 skipped**, 842 image decodes,
  source/text/schema/freeze/asset and frontend checks. No player registration or
  visual changes; no BM14/BM15 acceptance. **BM13 is not complete.** The user
  authorized a correction-and-retest cycle on 27 September; the separate
  [revision-2 integration plan](BM13_REVISION_2.md) records scope and decisions.
- **Correction cycle retained: BM13 revision 2**, 27 September 2026.
  [Results](imports/undercastle-v2/RESULTS.md) and
  [verification](imports/undercastle-v2/VERIFICATION.md) retain five fresh imports
  after the separately frozen v3 schema/runtime corrections. Four validate;
  run05 lacks its required Poisoned Needle adaptation. Frozen checks total
  275 pass and 75 fail/error. Four valid imports pass all 16 separately retained
  diagnostics for dark-disarm atomicity and zero-payout abandonment; the original
  error-word/ledger assertions remain failed. All-five acceptance is unmet.
  Local root Verify passes: 1,624 backend tests, three skips, 842 image checks and
  frontend checks. At that checkpoint BM13 remained open; no BM14 art or BM15 registration was claimed.
- **Bounded gate complete: BM13 revision3**, 27 September 2026.
  [Results](imports/undercastle-v3/RESULTS.md),
  [independent review](imports/undercastle-v3/independent-review.md) and
  [reconciliation](imports/undercastle-v3/RECONCILIATION.md) retain five fresh raw
  imports, all passing CLI/composition, 360 frozen behavior checks and 75 isolated
  negative probes. Sources/oracle/schema/validator/runtime are unchanged. Primary
  reviews were sealed before independent review; both reviews remain intact.
  The frozen guide's naming typo and reporting provenance corrections are explicit.
  Local root Verify: 1,624 passed, three skipped, 842 images and frontend checks.
  BM14 must supply actual map masking/art/bindings; BM15 retains controls, physical
  withdrawal and normal player/save/restart journeys. The subsequent BM14 delivery
  is recorded below; the frozen BM13 record retains its original checkpoint.

- Verification: 1,176 backend tests passed, 3 skipped; root Verify passed,
  including source checks, text/assets/catalogs, TypeScript/lint/assertions.
  Ten source-specific tests passed; skill validation and Git source-byte
  preservation checks passed. No browser journey was needed for offline tooling.
- Hosted CI: [Verify passed](https://github.com/s-lund/tactical-engine/actions/runs/36232968507)
  for the published BM01–BM03 foundation, commit
  `a5d1e32ac22148e22f11905f1b9c381e668ff0d6`. BM05a was committed/pushed as
  `dd15c96cf10db775b79b7a8c5057ee85dcf085c7`; its [Verify run](https://github.com/s-lund/tactical-engine/actions/runs/36236205303)
  passed, including the hosted browser/UI journeys. BM04/BM05b were subsequently
  published as `b5e138c3aa2ef2bd1b3076a08f80c45d3f1a2585` and its
  [Verify run passed](https://github.com/s-lund/tactical-engine/actions/runs/36243250440)
  before BM06 began. Later BM06 work is not certified by that historical run.
- BM03 local checks: reviewed text/legacy inventory, freeze hashes, 22 unique
  expectation IDs and graph endpoints, explicit text references/local links,
  unchanged source intake/143 anchors, skill validation and whitespace review.
  The full-suite count above is historical BM01/BM02 evidence; BM03 changed
  documentation and a catalog with no live consumer, not gameplay implementation.

### BM14 presentation, 28 September 2026

The [companion presentation](BM14_PRESENTATION.md) targets unchanged BM13
revision-3 run-01 beside the accepted opening. All 20 imported art requests plus
11 supplementary declarations are bound. Six room scenes, gate/shop scenes,
Ilvaren/Wenna portraits and an entrance-only parchment schematic are mirrored and
indexed. Sefton and all combatants reuse existing art. The projector validates
against the composed program/catalog while preserving gameplay/save fingerprints.
PC-size, darkness, expanded-map and three-arena/four-yaw screenshots were inspected.
Final root verification passed; the delivery records local totals and the
publication handoff supplies exact-commit hosted verification.
BM15 subsequently delivered player registration, controls and journeys (below).

### BM15 player integration, 28 September 2026

[Record](BM15_PLAYER_JOURNEYS.md), [evidence](BM15_EVIDENCE.json). The unchanged
revision-3 run-01 import is registered with reviewed player bindings; existing
expeditions join through the BM11 migration. The genuine BM08 level-2 quartet
joined (record v1→v2→v3 plus join), was refused without a letter, admitted with
it, traded at Dax, bought a potion, fought the ossuary under real pressure, took
the statue unsearched (two heroes to 0 HP), reloaded a named manual save across
districts, disarmed both traps, looted the box, won the pens, let the loyalists
leave, survived a true backend restart with an identical projection, and settled
the full route: 1,025 XP each and four normal level-3 advancements. A fresh
level-1 party earned a letter from a partial report, saw the novice warning,
lost the ossuary passively and used Accept defeat to restore its precombat
checkpoint. Nine UI defects found in play were fixed and re-inspected. Balance
findings (statue dead-end, easy pens) are recorded without retuning, as the
user decided. Local root Verify (`uv run --project engine-backend --locked --group qa
python scripts/verify.py --browser`, log `tmp/bm15-verify.log`) passed **1,653 backend
tests, 3 skipped** (13 new), 864/864 image decodes, every source/freeze check (the v3
freeze with its recorded player-layer release), text/asset/schema checks, agent
adapters, TypeScript, zero-warning lint, frontend assertions and all eight browser
regressions. The exact-commit hosted Verify result is reported in the publication
handoff. BM16 records it: `4bcc54f` [passed hosted Verify](https://github.com/s-lund/tactical-engine/actions/runs/36466252057)
on attempt 2. Attempt 1 failed only the legacy shared potion browser case, on a
30 s response timeout. BM14's `7c46eb7` [passed](https://github.com/s-lund/tactical-engine/actions/runs/36386910827).

### BM16 reconciliation, 28 September 2026

[Record](BM16_RECONCILIATION.md). BM10–BM15 claims were checked against `4bcc54f`.
The six hosted results missing from the BM13–BM15 records are now recorded. Two
reusable skill corrections were made: review hazards from both sides of a dead
end, and plan package upgrades. The user answered the grill: add a versioned
study-side statue response carried to existing saves by a new upgrade migration
(BM17); add bounded exploration healing (BM18); build the undercastle's second
level for levels 3→4 (BM19–BM23), from one reviewed candidate rather than five
imports. After that, C5 becomes the prerequisite for further progression.
Planning only. Root Verify without browser cases passed (1,653 tests, 3 skipped).

### BM17 undercastle revision 3, 29 September 2026

[Record](BM17_UPGRADE.md). The user answered the BM17 grill: a candidate contract
v4 plus a recorded release of the v3 freeze; upgrades on Resume/Load/restart at
a quiet checkpoint; a one-time notice; new study-side labels with reused results.
`blackmarsh_undercastle@3` is run-01 plus a checked patch. The statue can be
searched, defaced and wedged from the study with the same rules, and one trap
record is shared by both sides. Genuine BM15-engine saves upgrade with their trap
state intact. Deferred, refused, stale, faulted and corrupt cases leave the
source untouched. Normal-UI journeys covered Load game, Resume, relighting in
the dark study, both sides of the statue, the refused combat save and the
deferred interrupted record. run-01, its BM13 evidence and all earlier freezes
are unchanged.


### BM18 exploration healing, 30 September 2026

[Record](BM18_EXPLORATION_HEALING.md). The user answered the BM18 grill: one
round per heal, 1st-level slots only, potions from any party stash, and Healing
Word only with light or Darkvision; `campaign_api_models.py` changes under a
recorded BM18 release of the v3 freeze. Heals spend the real slot or potion,
apply Disciple of Life, wake a downed hero, refuse before any spend and commit
once per revision. Normal UI: the dark, rest-less study with Ember down. Follow-up:
upcasting ([gaps](ENGINE_GAPS.md)). Prone after waking outside combat was
resolved on 30 September 2026: conscious heroes stand at exploration boundaries.

### BM19 level-two contract checkpoint, 30 September 2026

[Record](BM19_VERIFICATION.md). The user answered the grill: the full route
reaches level 4; a filed level-one report plus a charted chapel opens the
warden's second commission, with a warning below level 3; only creatures the
source names, so the Wight is the one new creature (the Wraith is deferred);
seven rooms and four fights; documents only; one secured Short Rest room. The
[manuscript](UNDERCASTLE_L2.md), [contracts](UNDERCASTLE_L2_CONTRACTS.md),
107-asset catalog and 33 withheld expectations are frozen for BM21. The full
route pays 7,000 party XP (1,025 → 2,775 each). Poisoned Darts guard a dead-end
archive and are searchable and disarmable from both ends. The Specter and
Wight lower Hit Point maximums until a Long Rest. New engine needs (exact
Specter/Wight, maximum reduction, darts, flag imports, chapel override,
conditional rest) are in [ENGINE_GAPS](ENGINE_GAPS.md#undercastle-level-two-bm19).
Art is the user's step BM19a ([brief](BM19_ASSET_BRIEF.md)). Authoring only; no
code behaviour changed. Local root Verify without browser cases passed (1,717
backend tests, 3 skipped; 864/864 image decodes; every freeze, including the new
one). The exact-commit hosted Verify result is reported in the publication handoff.

### BM20 level-two consumers, 1 October 2026

[Record](BM20_CONSUMERS.md). The user answered the grill: a recorded BM20
release plus candidate contract v5; Life Drain lowers the maximum by the full
damage taken (after resistance, including Temporary HP, uncapped); the Wight
drains in melee and shoots otherwise, the Specter closes through creatures;
drains stay backend-only until BM22. Contract v5 validates through the frozen v4
validator on a weakened projection plus v5 checks. Two gaps beyond the BM19 list
were closed (the gate's transitively imported site; observations are facts), and
a latent BM12 crash when a Ghoul's Claw paralyzes a hero was fixed. Finding for
BM21/BM23: Life Drain kills a hero whose HP equals their reduced maximum when it
drops them, so the binding room is far deadlier than BM19's "Low" rating.
Local root Verify without browser cases passed (1,807 backend tests, 3 skipped; 882/882
image decodes; every freeze, including the new v5 freeze and the BM20 release). The
exact-commit hosted Verify result is reported in the publication handoff.

### BM22 lower-works presentation, 2 October 2026

[Record](BM22_PRESENTATION.md). The unchanged accepted BM21 revision-2 candidate
drives a labelled development consumer with 40 bindings and five composed maps.
Seven visited-room markers and only light-permitted illustrations reach the
client. Backend descriptions choose the unsealed chapel image. Thale's greeting
uses one ordinary talk intent and its authored flag; repeat visits do not replay
the challenge. Equivalent zero-time/message-free Leave dismissals paint once.
Charting, ledger and notes retain separate progress and visibility. The HUD
paints current reduced maxima and a Long Rest explanation. Five directional
Wight sheets and its matching portrait pass the complete asset workflow.
Frozen manuscripts/catalogs/imports/procedures remain unchanged under the recorded
BM22 presentation release. Local root Verify and isolated browser smoke pass;
publication was authorized on 2 October 2026. The publication handoff records
the exact commit and hosted Verify result separately. BM23 followed as recorded below.

### BM23 earned player journeys, 2 October 2026

[Record](BM23_PLAYER_JOURNEYS.md) and [compact evidence](evidence/bm23-journey.json).
The accepted BM21 revision-2 candidate joins after undercastle@3 and receives the
exact BM22 presentation companion. Six API checks use genuine BM15-engine
compatibility fixtures; the normal journey instead replays genuine BM08 earned
data, explicitly chosen by the user after BM15's temporary database was lost.
The quartet earned 1,025 XP at level 3, won all four lower fights, charted seven
rooms and delivered both writings: 2,775 XP each, four confirmed level-four
choices, 499 gp after actual purchases/sales and rests. Potions revived Dawn in
combat and Ada while exploring; drains survived restart, named load and
advancement, then cleared on a real Long Rest. Separate branches proved terminal
loss/recovery and all-down Accept defeat without rewards. Two true restarts,
cross-district manual load, three desktop widths, four yaws and affected legacy
loads passed. Root Verify passed 1,827 backend tests (three skips), 894 image
decodes and eight browser cases; no hosted result is claimed without a push.
The successful route does not certify arbitrary builds or low encounter risk:
Life Drain required defensive play/retreat, and the passive Specter branch killed
all four. BM24 must carry this X2 finding forward and schedule C5 before any
district depends on advancement beyond four.

### BM24 reconciliation complete, 2 October 2026

[Record](BM24_RECONCILIATION.md). Checked BM17–BM23 against `b778f1a`; BM23's
exact commit passed [hosted Verify](https://github.com/s-lund/tactical-engine/actions/runs/36973304155).
The record also preserves BM18/BM21 browser failures and BM22's fresh-checkout
scratch-parent failure with their passing corrections. Verified the current
level-four caps, tier-one/two-only slots and spell access, recovery loops and
candidate admission limit against code. Read pinned SRD level-five rules and
calculated 14,900 further party XP for the BM23 quartet. The user answered
**“all 4: yes”**: botanical dwellings 0814, quartet level five first, full route
earning level five, and connected optional arcs with planned ranges. The record
now owns those choices, the provisional regional arc outline and BM25–BM33.
Planning only, with documentation/link checks; no new gameplay or fresh root
verification is claimed. The next task is BM25's reviewed district/C5 contract
with those choices fixed; C5 and later campaign implementation remain open.

### Parallel schedule revised, 2 October 2026

The user requested more parallel work. [Delivery plan](PARALLEL_PLAN.md) splits
BM25–BM33 by start gate, names exclusive files and a four-slot capacity schedule,
and moves QA preparation/rolling integration earlier. BM25a/b/q are ready together.
Generation still needs a genuine frozen validator/resolver foundation; final
runtime, visual and earned-player acceptance remain required. Scope and BM24's
four choices are unchanged. Documentation-only revision; no workers or worktrees
launched and no gameplay implemented.

### BM29 native Main runtime slice, 6 October 2026

[Record](BM29_NATIVE_MAIN_INTEGRATION.md). Actual source-bound scene receipts,
retained measured positions, cabinet support and bounded support-egress
primitives are joined with current Aid and paid-spell-turn dependencies. The
27-module focus passes783; complete normal-source local verification passes
4,278 backend tests, three existing skips and all63 default/browser gates, with
7,029 unchanged inputs. Root personally inspected the existing paid Fly UI
regression. Missing top-action, quiet movement/elapsed, quiet revival/replay and
other required consumers remain refused or explicitly unjoined. The unchanged
all-five botanical v5 gate is rejected. G3–G5/BM33 and earned-player/persistence
acceptance remain open. Actions remains expressly waived/disabled.

### BM28 quiet Revivify combined Main slice, 6 October 2026

[Record](BM28_QUIET_MAIN_INTEGRATION.md). Original-owner quiet consent/replay,
inventory rebind and per-round settlement join the current native/Aid runtime.
Focus456 and combined normal-source4,309 tests/three skips/all63 gates pass with
7,038 unchanged inputs. Root inspected diagnostic Refuse/Accept controls at three
desktop sizes; no quiet/earned/restart claim follows. Current combat custody,
quiet movement/elapsed, top-action, burning/Fireball, source admission/assets/
registry and all real G3–G5/BM33 player/persistence gates remain open. Actions
remains expressly waived/disabled.

### BM30a v6 authoring release, 13 October 2026

[Release](BM30A_BOTANICAL_V6_RELEASE.md). Exact39 public source membership,
independent preservation review, private freeze and installed source/validator/
schema checks qualify five fresh no-history imports after release publication.
No new raw output or admitted candidate exists yet; original v5 remains rejected.
Actual runtime/visual/persistence/earned-player and G3–G5/BM33 gates remain open.

### Authored botanical delivery route approved, 19 November 2026

The user selected the [reviewed authored-package option](BM30A_AUTHORED_PACKAGE_OPTION.md)
after confirming that the full gameplay scope through BM33 remains, delivered
in smaller verified steps. One separately labelled authored revision will
receive complete independent source-fidelity review and the unchanged strict
type, composition, expectation-family and negative checks. Every correction is
tracked against source; no rejected initial or historical freeze is rewritten.
The [parallel plan amendment](PARALLEL_PLAN.md) records the revised BM30a/G3/G4
sequencing. Five-run source-only ingestion acceptance and I1–I4 are explicitly
deferred and cannot be certified by this delivery. All runtime, visual, save/
restart, genuine earned-level-five, alternative/loss and affected legacy gates
remain required. No candidate is admitted by this planning amendment alone.

### Botanical Dwellings (`0814`) polish and BM25–BM33 reconciliation, 10 December 2026

Registered `blackmarsh_botanical@1` (`imports/botanical-authored-v1/candidate.yaml`,
fingerprint `a64b7a1ce379db96cc5fa578c1a5598beb7e11b08018a5bd85c9820ae50e40f4`)
was polished without modifying any frozen package, pin, or save schema
(`CURRENT_SCHEMA = 12`):

- **Presentation-only supplemental location art & Annex map thumbnail:** Added
  `1536×1024` opaque RGB paintings for `loc.bmb.fork` (`path_fork-v1.png` and
  `path_fork-repaired-v1.png`, bound via `repaired_span: span.bmb.west`) and
  `loc.bmb.east_walk` (`east_walk-v1.png`) through `supplemental_assets` in
  `blackmarsh_botanical.presentation.json` (merged by
  `campaign_presentation_botanical.py`), and bound `asset.bmb.background.annex`
  onto the `loc.bmb.annex` map node while preserving hidden disclosure before
  the Reserve commission is offered.
- **Monster `downed` pose sheets:** Generated and wired 8-direction `2048×256`
  `downed` sprite sheets for `giant_spider_natural` and `awakened_tree_natural`
  into species `catalog.json`, both `assets_index.json` manifests,
  `generated-assets.ts`, and `scripts/audit_presentation.cjs` (25 directional
  identities; 1,340/1,340 image decodes).
- **Temple of Thor `Revivify` diamond supply:** Added
  `engine-backend/adventure/district_temple_supply.py` offering `diamond_300gp`
  (`0 lb`, `Diamond (300 gp)`, non-resellable at Wenna Dax, transferable via
  Equipment, CAS-persisted) at `loc.bm.temple` through **Scene controls** so an
  earned L5 Life Cleric has a normal in-campaign component source for `Revivify`
  without bumping save schemas or altering frozen packages. Same-agent copy and
  continuity review recorded in
  [prompts/2026-12-10-blackmarsh-botanical-polish.md](../../../prompts/2026-12-10-blackmarsh-botanical-polish.md).
- **Live Playwright playtest & defects fixed:** Isolated Chromium playtests on
  dedicated ports `3089`/`8089` using disposable copies of earned BM23 data
  visually verified `loc.bmb.fork` (unrepaired/repaired) and `loc.bmb.east_walk`
  at `1440×900` and `1366×768`, hidden-then-revealed `loc.bmb.annex` map
  thumbnails, the alternate loud cabinet-smashing Herbarium route (with
  `giant_spider_natural` `downed` pose), Glasshouse and Root Court combat across
  all four Q/E camera yaws (with `awakened_tree_natural` `downed` pose), buying
  `diamond_300gp` at Temple of Thor and casting `Revivify` in `0814` with
  persistence across save/reload/restart, and non-quartet L4→5 heroes (Paladin,
  Wizard, Monk, Warlock) entering `0814`. Defects caught and closed with
  regression tests are recorded in
  [learnings/2026-12-10-blackmarsh-botanical-polish.md](../../../learnings/2026-12-10-blackmarsh-botanical-polish.md).
- **Remaining open gates:** Five-run source-only import certification (`v12`
  `I3`; historical v1–v11 runs remain preserved unchanged), X2 encounter/Life
  Drain balance, and hosted GitHub Actions CI (not triggered per pre-2027-01-01
  waiver; local verification only).

Rules pin and required SRD attribution: [repository NOTICE](../../../NOTICE).

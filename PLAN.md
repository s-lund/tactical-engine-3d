# Tactical game and engine roadmap

- [x] **Winged regional creature 3D models — Batch 8 (6/6 delivered, Round 4 sprite-match and attack overhaul complete, 1 January 2027)** — Rebuilt all six from the sculpt up after a sprite-by-sprite gap audit, with every shared workshop kit read-only and all shared code in `workshop-3d/monsters/black_dragon/winged_kit.py`: new skulls, limbs, manes, plumage and rigs; each bat wing one sealed sheet on exact arm, finger and flank edges (`0` open edges); narrow slanted eyes under heavy brows; one painted atlas with relief per creature (JPEG, no wrap tiles); paint matched to the drawings in the dusk light of the game (`Model.tone`, median brightness within `8` of `255`); guards that wrap the wings forward around the chest; and `attack` / `attack_2` clips of `2.4–2.8 s` with `2–4` `hit` times each. Checked and delivered into `game-godot/models/<kind>/` (updating [game-godot/PARITY.md](game-godot/PARITY.md) from `95/24` to `101/18` when first shipped; subsequently superseded by Batches 5–7 reaching `124` / `0`); all six are `2×2`, `ground`, `islands=1`, `0` inside-out, `8` clips: **`black_dragon`** (`2.60 m`, `89,472` tris, `7.69 MiB` / `8.07 MB`, `43` joints, `151` closed components, `attack` Rend & Devour, `attack_2` Acid Breath w/ `points.shoot` on `head`, venom-green slit eyes), **`red_dragon`** (`2.60 m`, `91,820` tris, `8.27 MiB` / `8.67 MB`, `43` joints, `170` closed components, `attack` Rend, Bite & Wing Slam, `attack_2` Fire Breath w/ `points.shoot` on `head`, molten amber slit eyes), **`wyvern`** (`2.40 m`, `89,453` tris, `8.06 MiB` / `8.46 MB`, `43` joints, `148` closed components, `attack` Stinger Lash, `attack_2` Swooping Bite, amber slit eyes), **`chimera`** (`2.15 m`, `135,784` tris, `10.94 MiB` / `11.47 MB`, `53` joints, `935` closed components, `attack` Triple Maul, `attack_2` Fire Breath w/ `points.shoot` on `head_dragon`, lion amber / goat horizontal-bar / dragon slit eyes), **`manticore`** (`2.15 m`, `104,358` tris, `8.74 MiB` / `9.16 MB`, `45` joints, `689` closed components, `attack` Maul & Mace Smash, `attack_2` Tail Volley w/ `points.shoot` on `tail_7`, burnt-amber eyes), and **`hippogriff`** (`2.20 m`, `140,237` tris, `10.03 MiB` / `10.51 MB`, `53` joints, `1,451` closed components, `attack` Talon & Beak, new `attack_2` Pounce & Peck, eagle-gold raptor eyes). Registered in `workshop-3d/library/compare/build_viewer.py` (`Batch 8 — Winged Regional Creatures`, `-40..-35`). Verified via `check_creature.py --joins --max-islands 1` (`PASS`, `0.0 mm` floor across all clips), `scan_normals.py` (`0` inside-out, `doubleSided=0`), Godot 4.7.2 `--import` (workspace + `%TEMP%\tactical-godot-sandbox`), `tests/movements.gd -- black_dragon red_dragon wyvern chimera manticore hippogriff` (`lowest points in cm; all fine`), `tests/demos.gd` (`117 demonstrations, all good`), all 12 `qa_check.py` sheets and all 6 dusk-light `v1.png` sheets read by eye. Root causes: [learnings/2027-01-01-winged-creature-overhaul.md](learnings/2027-01-01-winged-creature-overhaul.md).
- [x] **3D asset skill and gargoyle rebuild (1 January 2027)** — New skill [.agents/skills/3d-assets/SKILL.md](.agents/skills/3d-assets/SKILL.md): one sentence ("create 3d assets for X, Y, Z and particularly improve C") runs gap audit, building, choreography, shrinking, checks, delivery into the Godot version, and presentation; tool `scripts/a3d.py`, pose search `scripts/poses.py`, general shrinker `scripts/slim_glb.py` (tried on 21 delivered models). Its test case replaces the Batch 5 `gargoyle`: rebuilt on `winged_kit.py` from the sprite (`1.85 m`, `1×1`, `42,686` tris, `2.33 MB` instead of `7.81 MB`, `0` open edges instead of `1,053`, `98` closed pieces, `8` clips, `attack` Rending Claws with `3` blows, `attack_2` Boulder Dive with `2`), covering `99 %` of the area of its drawing (before: `72 %`) with brightness within `5` of `255`. Movement test and all `117` demonstrations pass.
- [x] **Gear extraction in the 3D asset skill, `azure_king` and `naomi` rebuilt (1 January 2027)** — What a figure wears or carries is now built as gear from the start and goes into the shared store ([references/gear.md](.agents/skills/3d-assets/references/gear.md)). Body and gear no longer depend on each other: both are fitted to the shared skin (`13,380` numbered points, `53` bones, `27` bodies), and every layer has its own height above it. Kit and tools in `workshop-3d/gear/` (`gear_kit.py`, `store.py`, `try_on.py`, `dress.py`). New in the store: set `sea_king` (`11` pieces), set `shore_vine` (`6` pieces), and `trident_sea_barbed`, `shield_sea_wheel`, `staff_birch_orb` for the hands; `230` pieces, `200` items, `60` sets in all. Tried on `7` bodies, mixed across sets, and on `4` finished characters in motion, without changing those. `azure_king`: `4.96 MB` instead of `19.4 MB`, `127,143` tris, attack with `3` blows. `naomi`: `5.76 MB` instead of `9.38 MB`, `171,190` tris. `check` also finds floating parts, whirling weapons, and dips into the floor. Movement test and all `117` demonstrations pass. Open: no player outfit uses the new pieces yet.

- [x] **Hosted Verify repair (31 December 2026)** — The backend shards no longer ask GitHub for a commit from the older repository, the browser cases wait long enough for a slow runner, and the mouse can move heroes in the mill undercroft again. A hosted run on the pushed commit is still to come. [Causes](learnings/2026-12-31-hosted-verify-repair.md).

- [x] **Faster campaign server (30 December 2026)** — Campaign fights need about a third less time per request and the room map about 40% less, with the same replies, dice and saves. [Measurements](docs/restructuring/benchmark.md#10-campaign-fights-and-the-room-map-30-december-2026) · [Learnings](learnings/2026-12-30-campaign-server-speed.md) · [Prompt](prompts/2026-12-30-campaign-server-speed.md).

- [x] **Borders, Vasan and Northeast Wilds scenery** — [Maps 16–18](docs/scenery-placement-alignment.md#borders-vasan-and-northeast-wilds) use overturned wagons, screened stores and clay ridges in live battles. Ten server objects provide directional half cover. [Rebuild and compare](prompts/2026-12-31-scenery-16-18.md) the live openings with the previous floors.

- [x] **Greywoods Shire and Castle Intrigue scenery** — [Maps 13–15](docs/scenery-placement-alignment.md#greywoods-shire-and-castle-intrigue) use the approved river bend, boar trails and shuttered scriptorium in live battles. The server reserves nine obstacles before spawning enemies. [Rebuild and compare](prompts/2026-12-31-scenery-preview-checks.md) with the previous open floors.

- [x] **Smoking Bay scenery** — The Imperial Fleet, Azure Trial and Crystal Trench use [nine reusable models](prompts/2026-12-30-smoking-bay-scenery.md) and live tactical obstacles. [Maps 10–12](game-godot/placements.cmd) compare routes and cover with the previous open floor.

- [x] **Regional scenery** — Holms Ridge, Ashdown Creek and the Tave Marshes use [nine reusable models](prompts/2026-12-30-regional-scenery.md) in live battles. [Maps 7–9](game-godot/placements.cmd) show the same keep terrace, timber ford and moonlit tidal channels.

- [x] **The Road to the Castle — Ash Valley Road, Castle-Gate Handover, Arrival Memory & Campaign Wand (Steps 1–9, 29 December 2026)** —
  Connected *The Drowned Mill of Ashgate* (`1118–1117`) and *The Hollowbeck Digging* (`1116–1216`) along the river Ash into *Castle Blackmarsh* (`0913`) per [DESIGN.md](docs/adventures/blackmarsh/road_to_the_castle/DESIGN.md) without modifying frozen Blackmarsh district packages (`blackmarsh_opening`, `blackmarsh_undercastle*`) or breaking Schema-13 / `combat_rules_v1–v3` checkpoints (`ItemStack.charges`, `SavedParty.road_progress`, and `CampaignRecord.road_memory` serialize via `exclude_if=lambda value: value is None`, preserving byte-identical existing saves while failing closed on older binaries via `extra="forbid"`). Shipped: (1) strict **castle-gate handover** (`adventure/road_handover.py`, `POST /campaigns/handover/preview`, optional `CreateRequest.handover` on `POST /campaigns`) keeping plain `POST /campaigns` strict, blocking all-down 0-HP parties, sorting healing potions into hero `stash`, Hollowbeck's `item.holy_symbol` into `carried`, keepsakes (`item.ledger`, `item.foremans_seal`, `item.sphere`) into `RoadMemory`, rounding fractional coins up to whole gp, advancing +1 day with an SRD 5.2 **Long Rest** (p. 185, ≥1 HP guard + 16-hour interval preserved), and preserving the original saved party/saves untouched; (2) full SRD 5.2 **Wand of Magic Missiles** (p. 248) campaign runtime (`adventure/wand_campaign.py`) across district, botanical, and regional arc arenas (`district_combat.py`, `botanical_arena.py`, `campaign_arcs.py`) with charge reconciliation before `durable_copy()`, crumble removal on `d20 == 1`, dawn `1d6 + 1` recharge in `elapse_party_and_fuel` (zero RNG touched for non-wand parties), Rage/Wild Shape/Polymorph casting blocks, charge-preserving transfers, and mid-fight named-save persistence; (3) data-driven **Story Cards** and **Ash Valley Road API** (`adventure/road_story_cards.py`, `GET/POST /parties/{id}/road*`) enforcing once-per-party stops, any-order play, leave-midway warnings, and `< 2,700 XP/hero` road cap; (4) `22` approved reviewed text assets (`content/text/blackmarsh_road.yaml`, editorial record [docs/writing/road-to-the-castle.md](docs/writing/road-to-the-castle.md)), all `6` Mill/Hollowbeck continuity edits (wheel-stamped flour sacks in Mill Floor & Mine Adit, Day 4 flour deadline, `"The Southlander"` display name keeping internal `actor.hessian`, and `Commune with Nature` Ashgate/eastern-mine fixes), and `3` bespoke `1536×1024` paintings (`assets/scenes/blackmarsh_road/{ash_valley_map,track_north,barge_marsh}-v1.png`); (5) **Godot 4.7.2** road screen, Track North intro, Ash Valley map with river route/moving marker/pins, leave-midway confirmation, handover list, barge arrival sheet, Commissions keepsakes, Equipment charge display, harbor quay portraits (Wren & The Southlander), and stacked remarks (`scripts/road.gd`, `menus.gd`, `district.gd`, `camp.gd`, `gear.gd`, `storyplay.gd`, `server_files.json`); and (6) **Browser Step 9** parity (`CampaignHandoverModal.tsx`, `CampaignHUD.tsx`, `DistrictScene.tsx`, `useSessionRestoration.ts`, `generated-api.ts`). Step 10 (Thanes/Kestrel later-chapter reactions) remains deferred per design until the road itself proves itself. Verified locally via full `scripts/verify.py` (all `476` backend files green incl. `13/13` road/wand tests + `17/17` freezes + `combat_rules_v1–v3` + assets + reviewed text + strict TS/0-warning ESLint/Next.js build), Godot headless & browser-parity suites (`metric.py` `77/77`, `menus.tscn` `382/382`, `same_heroes.mjs`, `same_story.mjs` `236` states, `same_campaign.mjs` `WAYS=0,1,2,3` `149` states — all identical), isolated live Playwright visual QA (`:3091`/`:8091`, `12/12` PNGs inspected at `1920×1080` & `1280×720`, `0` errors), and real Vulkan Godot playthroughs (`menus.tscn --only road` `37/37` + `drowned_mill -> blackmarsh_opening` `0` faults + `hollowbeck -> drowned_mill -> blackmarsh_opening` `538` clicks, `0` faults, all screenshots inspected).
  [Design](docs/adventures/blackmarsh/road_to_the_castle/DESIGN.md) ·
  [Editorial record](docs/writing/road-to-the-castle.md) ·
  [Learnings](learnings/2026-12-29-road-to-the-castle.md).

- [x] **Hollowbeck scenery** — The dig floor, pen guard and old crypt use [nine reusable models](prompts/2026-12-29-hollowbeck-scenery.md) in live battles. [Maps 4–6](game-godot/placements.cmd) show the same layouts, including the raised ramp, the doorway set into the north wall and the vaulted shelves.

- [x] **Godot 4.7.2 Client — Step 9: Close the gaps (29 December 2026)** — Audited every component in `map-visualizer/components/` (`85/85`) and every export in `map-visualizer/lib/api.ts` (`35/35`) in [game-godot/PARITY.md](game-godot/PARITY.md) (**79 `done`, 4 `not needed`, 0 `partly`, 0 `open`**); re-verified all 6 overnight-repaired regional encounter groups live in Godot across mouse (`1920×1080`) and keyboard (`2560×1440`) with `0` faults and removed obsolete workarounds from `scripts/regionplay.gd` and `tests/same_campaign.mjs` (Western Wilds `0415`/`0515`, Southern Frontier `1709`, Greywoods `0302` Bloodied swarms, Northeast Wilds `2201` Ghost `Horrific Visage` save, Smoking Bay `2618` Slice 1 win, Castle Intrigue uncharmed `scriptorium`/`crucible` + mid-fight Shadow `Draining Swipe` live combat autosave); replayed all [F5 journeys](docs/f5-journeys.md) in Godot, catching and fixing a real exploration-mode `pending_decision` (`Tactical Mind`) parity bug in `scripts/part.gd`, `scripts/story.gd`, and `scripts/storyplay.gd` where `ExpandMap`/`OpenGear` stayed clickable over `Questions` and `LargeMap` built unblocked travel pins; ran the full Godot verification suite against clean `HEAD` (`connection`, `playback`, `movements`, `demos` `100/100`, `equipment` `277/277`, `live_gear` 5/5 PNGs, `menus` `297/297` single run + 4 legacy Aug–Sep 2026 saves via `--old`, `metric` `77/77`, `same_body --styles` `107` heroes, `same_look`, `same_heroes`, `same_levels`, `same_sounds` `2,400` cases, `same_choices` `115/115`, `same_story` `418` states, `same_campaign` `4,791` states + `WAYS=34` retry `83` states = `0` differences); measured clean `2560×1440` Vulkan Forward+ performance (`gpu 5.83 ms`, `cpu 1.13 ms`, `step 0.79 ms` with `--walk --heroes`, `546` draw calls); verified standalone packaging (`2,636.2 MB`, `4,643` files) from a foreign folder with Windows-only `PATH` (`tests/packed.py --limit 180` + packed Blackmarsh campaign save/resume, `0` project files opened, `0` path leaks, `0` lingering processes); updated `README.md`, `AGENTS.md`, `game-godot/RIGHTS.md`, `game-godot/PARITY.md`, and `game-godot/PROGRESS.md` (Step 9 = `done`, ready for Step 10 go-ahead).
  [Progress](game-godot/PROGRESS.md) ·
  [Parity](game-godot/PARITY.md) ·
  [Rights](game-godot/RIGHTS.md) ·
  [Learnings](learnings/2026-12-29-godot-step9-closeout.md).

- [x] **Scenery placement in three encounters (29 December 2026)** — Live battles use paired sack barricades at Drowned Mill and the **By guard** layout in the Hollowbeck mine. The graveyard keeps its five headstones. [Open the viewer](game-godot/placements.cmd) to orbit the [12 placements](docs/scenery-placement-alignment.md), compare layouts and inspect footprints. [Rebuild and checks](prompts/2026-12-29-scenery-placement.md).

- [x] **Regional server fixes (28 December 2026)** — All fifteen faults found by playing the Blackmarsh regions in Godot are repaired: three fights that crashed or could not start, saves refused after a fight or a Vasan spell, Fighter feats on monsters, preparations without their promised effect, conditions that outlasted a fight, rumors that gave away their truth, and portraits of beaten foes. Castle Intrigue, which came to `master` meanwhile, is repaired in the same way. Fallen heroes now wake at 1 HP after a victory. Hold Person no longer holds a target that saved. A hero's Concentration on foes or areas ends with the fight, four more conditions have an icon, and flyers rise from the ground in the browser. On 29 December the last three of Castle Intrigue followed: Thil's charm also stops Life Drain, the Solar-Prism Lantern shows in the fight banner, and the message after a defeat fits where the party is. A fight saved while Uncanny Dodge asked can be loaded now. `COMBAT_RULES_VERSION` is 3, so a fight saved midway before this change starts again from before the fight.
  [Prompt](prompts/2026-12-28-regional-server-fixes.md) ·
  [Learnings](learnings/2026-12-28-regional-server-fixes.md).
- [x] **Third scenery collection (28 December 2026)** — [22 new models](prompts/2026-12-28-scenery-round-3.md), one for each scenery kind. The Godot viewer now cycles through 86 pieces in three rounds at nine sites.

- [x] **Second scenery collection (28 December 2026)** — [22 new variants](prompts/2026-12-28-scenery-round-2.md) covering all scenery kinds. Tab switches collections on the same map. Both rounds together contain 64 models. Review edits removed the snow from the Greywoods pine and staggered the stonework on both sides of the keep corner.

- [x] **3D scenery review (28 December 2026)** — 42 new models in the workshop and Godot, with [nine orbitable maps](prompts/2026-12-28-scenery.md). Launch `game-godot/scenery.cmd` to inspect the set. Placement in live encounters is separate from this art review.

- [x] **Blackmarsh — Castle Blackmarsh Intrigue & Deeper Undercastle (L6–10, `0913` + 3 Grey Sea Isles, 28 December 2026)** —
  Completed the sole explicitly deferred Slice 2 from `docs/adventures/blackmarsh/legacy/PLAN.md` (`fact.bm.0913.deep_vault_tally`, deeper vaulted levels beneath Castle Blackmarsh beyond `loc.bmu2.workroom`), brought all six remaining unused Castle Blackmarsh establishments (`blackmarsh.town.02` Temple of Thoth with High Archivist Kestrel, `04` Merry Legs Banquet Hall with Brenna & sunset floor show, `08` Emporium of the Strange & Arcane with Thil the Cowled's authentic 80%/20% stock tiers & Viz Club auctions, `09` The Abrams Company with John Abrams's Grey Sea coasters, `10` Blackmarsh Company of Adventurers with Captain General Matthew Thanes's caravan yard, and `11` Company of Honorable Men cellar with syndicate boss Varek Vance) and the sole remaining source faction (**11/11 source factions**, lazily-seeded `faction.bm.honorable_men`) to life, and paired them with all three unkeyed Grey Sea geography hooks (`Driftwood Isle` shipwrecked Grand Kingdom high noble & gold Royal Seal Necklace, `Thornbrush Island` thorny wild-boar maze, and `Sandstone Island` Sheltered Bay smuggler chasms yielding `+2` Shared Viz & the wax deep-vault key). Slice 1 (`80,000` party XP, L6→L8) and Slice 2 (`120,000` party XP, L8→L10 across Construct Gallery, Sunken Blood-Scriptorium, Sealed Viz Crucible, and Governor Tyrilas's Civic Accord; **`200,000` total party XP** with 100% combat/noncombat XP parity) strictly preserve `rumor.bm.13` FALSE (Atacyl destroyed 40 years ago), keep the mind-control helmet an unconfirmed rumor (empty velvet plinth under a shattered glass bell), leave external module dependency `1213` Witch Hill & Ramat untouched, generalize bidirectional `VizLedger` sync across all **6** Viz-bearing arcs (`smoking_bay` ↔ `western_wilds` ↔ `southern_frontier` ↔ `greywoods_shire` ↔ `northeast_wilds` ↔ `castle_intrigue`, `+7` Shared Viz total), and preserve Schema-13 / `COMBAT_RULES_VERSION = 1` / frozen `LegacyArcPayload` / `17/17` freezes / `10/10` immutable SQLite baselines / `5/5` `combat_rules_v1` fixtures via `v8` (`v7`–`v1` backward-verified) regional checkpoints. Grounded every stat block verbatim in `rules/SRD_CC_v5.2.pdf` (`srd/creatures_castle_intrigue.py`: `Assassin` Poisoned blade & `Evasion` p. 257, `Spy` p. 326, `Tough Boss` `Pack Tactics` p. 329, `Boar` p. 343, `Flesh Golem` `Lightning Absorption` & `Aversion to Fire` p. 282, `Mimic` `Adhesive` Grapple pp. 305–306, `Vampire Spawn` `Vampire Weakness` Sunlight & `Bite` HP-max drain/heal pp. 331–332, `Shadow` `Draining Swipe` 1d4 Strength drain pp. 319–320, Large `2×2` `Clay Golem` `Acid Absorption` / Acid max-HP reduction / Bonus `Hasten` Recharge 5–6 p. 271, plus verbatim reused `Giant Boar`, `Pirate Captain`, `Specter`, `Wraith`; 3,840-trial X2 Monte Carlo balance proof), authored `36` approved reviewed text assets (`content/text/blackmarsh_castle_intrigue_slice1.yaml` & `slice2.yaml`), mounted `CastleIntrigueArcWorkspace.tsx`, and shipped **42/42** brand-new bespoke 2D assets (`5` 4-pose 8-dir `2048×256` monster sprite suites = `20` sheets / `160` frames passing `check_sheet.py` `20/20` for `honorable_assassin`, `flesh_golem`, `vault_mimic`, `vampire_spawn`, and Large `2×2` `clay_golem`, `11` `384×512` CRPG portraits for 6 named NPCs + 5 monsters, and `11` `1536×1024` scene paintings & Castle/Grey Sea/Undercastle parchment map). Verified locally via full `scripts/verify.py` (all `468` backend test files green after updating `test_campaign_adapter_contract.py` 19/19 for 12 arcs / 23 options, `17/17` freezes, `5/5` `combat_rules_v1`, `190` demo aliases / `60` named cases, reviewed text, asset manifest/validation, full image decodes, `25` directional identities, invariants, ESLint 0 warnings, strict TS, 21 frontend suites, and Next.js production build) plus isolated live Playwright visual playtesting (`scripts/qa_castle_intrigue_live.py`, `:3093`/`:8093`, all `45/45` live PNGs inspected via `read_file`, fixing redundant combat HUD buff-chip title prefixes in `srd/effects.py` with a regression test and re-verifying; `0` console/HTTP/broken-image/overflow errors).
  [Arc plan](docs/adventures/blackmarsh/castle_intrigue/PLAN.md) ·
  [X2 Balance Review](docs/adventures/blackmarsh/castle_intrigue/X2_BALANCE_REVIEW.md) ·
  [Learnings](learnings/2026-12-28-blackmarsh-castle-intrigue-integration.md).

- [x] **Blackmarsh — Northeast Wilds & Crimson Hills (L7–11, 4 Hexes, 28 December 2026)** —
  Completed the final four original-content keyed hexes of *Blackmarsh* (**74/74 original keyed hexes**, leaving only external-module dependency `1213` Witch Hill & Ramat locked per `SOURCE_REVIEW.md` L77) and closed the final unwired source rumor (**20/20 rumors**) across Slice 1 — Crimson Hills Ravine & Pixie Canopy (`2306` Berserkers Surrounded by Orcs with Skald-Captain Halvdan's 15 Castle Taldane berserkers pinned between two ravines by Ravine Warchief Grokk's 30 Bloodcrusher orcs, bridging Vasan `2505` & Raven `2207`, live Besieged ↔ Relieved scene swap, Field Outfitter, and explicit refutation of `rumor.bm.18` FALSE; `2203` Pixie Village with 85 forest pixies on miniature wooden tree platforms, Thistlewink's riddle truce yielding Pixie Pollen-Musk, and Old Bramblebough the ancient Treant; `100,000` party XP) and Slice 2 — Cursed Black-Stone Castle & Giant Ant Warrens (`2201` Cursed Black-Stone Castle reusing `adventure/lunar_calendar.py` with live Daylight ↔ Full-Moon scene/narration/portrait swapping, century-old Brotherhood of the Raven expedition dispatches tied to `1807`, and `1309`/`1709` star-fallen stone comparison; `2401` Giant Ant Warrens & Buried 10'×10'×10' Cube with 300 giant ants, live River-Valley ↔ Queen's Chamber view swap, exact 1-in-20 ant-egg Viz yield [`60 ÷ 20 = +3` Shared Viz], and the unopened cubical artifact guarded by a Star-Fallen Stone Golem; `148,000` party XP, `248,000` total with 100% combat/noncombat XP parity). Generalized bidirectional `VizLedger` sync across all 5 Viz-bearing arcs (`smoking_bay` ↔ `western_wilds` ↔ `southern_frontier` ↔ `greywoods_shire` ↔ `northeast_wilds`, `+7` Shared Viz total from `2201` & `2401`), and preserved Schema-13 / `COMBAT_RULES_VERSION = 1` / `5/5` `combat_rules_v1` / `17/17` freeze / `10/10` SQLite baseline compatibility via lazy K1/K3 seeding, strictly arc-scoped snapshot ledgers, and multi-shape `v7` (`v6`–`v1` backward-verified) regional checkpoints. Grounded every stat block verbatim in `rules/SRD_CC_v5.2.pdf` (`srd/creatures_northeast_wilds.py`: Tiny `Sprite` `Enchanting Bow` Charmed & `Invisibility` p. 326, Huge `3×3` `Treant` Fire Vulnerability / `Hail of Bark` p. 330, Medium `Ghost` `Horrific Visage` 60-ft cone + 24h save immunity pp. 284–285, Large `2×2` `Ankheg` mandible Grapple & `Acid Spray` Recharge 6 30-ft line p. 256, Large `2×2` `Giant Scorpion` p. 350, Large `2×2` `Stone Golem` [`cube_stone_golem`, 220 HP, `Magic Resistance`, `Force Bolt` `4d10`, Bonus `Slow` Recharge 5–6 DC 17 WIS] p. 327, verbatim reused Orcs/Wraith/Wight, plus transparent X1 `Giant Ant Queen` CR 6), authored `24` approved reviewed text assets (`content/text/blackmarsh_northeast_wilds_slice1.yaml` & `slice2.yaml`), mounted `NortheastWildsArcWorkspace.tsx`, and shipped **37/37** brand-new bespoke 2D assets (`5` 4-pose 8-dir `2048×256` monster sprite suites = `20` sheets / `160` frames passing `check_sheet.py` `20/20` for `pixie_sprite`, `treant`, `cursed_ghost`, `giant_ant`, and `stone_golem`, `9` `384×512` portraits for `skald_captain_halvdan`, `warchief_grokk`, `thistlewink`, `raven_castellan_shade`, `pixie_sprite`, `treant`, `cursed_ghost`, `giant_ant`, and `stone_golem`, and `8` `1536×1024` scene paintings & regional parchment map covering all three live scene swaps). Verified locally via full `scripts/verify.py` + `--scope contracts,assets,frontend` (`7,764 passed, 3 POSIX skipped, 0 failed` across all `464` backend test files + `17/17` freezes, `5/5` `combat_rules_v1`, `185` demo aliases / `60` named cases, reviewed text, asset manifest/validation, `2,380/2,380` image decodes, `25` directional identities, invariants, ESLint 0 warnings, strict TS, 22 frontend suites, Next.js build) and isolated live Playwright visual playtesting (`scripts/qa_northeast_wilds_live.py`, `:3094`/`:8094`, all `43/43` PNGs inspected via `read_file`, `0` console/HTTP/broken-image/overflow errors).
  [Arc plan](docs/adventures/blackmarsh/northeast_wilds/PLAN.md) ·
  [X2 Balance Review](docs/adventures/blackmarsh/northeast_wilds/X2_BALANCE_REVIEW.md) ·
  [Learnings](learnings/2026-12-28-blackmarsh-northeast-wilds-integration.md).

- [x] **Blackmarsh — Greywoods, Stardell Falls & the Halfling Shire (L5–9, 6 Hexes, 27 December 2026)** —
  Completed the Greywoods, Stardell Falls, retired-Ranger Ashdown, Newcombe Halfling Shire, and Rednut River arc across Slice 1 — Halfling Shire & Ashdown (`0610` Greenton & Sack Market with Ealdorman Paddock Ryburn & Sheriff Barris Ironoak's 20 constables, `0409` Strangeholms with Mayor Holbein Redleaf the painter tied to `0309` Ruined Wizard's Keep oozes & `rumor.bm.01`, `0608` Ashdown with Councilor Neera Dane & retired Rangers tied to `0407` Blackoak Castle; `66,000` party XP) and Slice 2 — Greywoods, Stardell Falls & Rednut River (`0804` Stardell Falls with King Nilal & Lady Aerindel, 40-ft Viz waterfall, twin grey-stone towers connected by a bridge, live view swap to the Rock-Carved Temple of Silvanus behind the falls, and explicit refutation of `rumor.bm.04` FALSE; `0605` Planar Fire Breach **closing `rumor.bm.03` TRUE**; `0302` Rednut River Snake Dens; `100,000` party XP, `166,000` total with 100% combat/noncombat XP parity). Added lazily-seeded `faction.bm.newcombe_shire`, Mayor Holbein's cross-hex Stardell Falls landscape commission (`0409` → `0804` → `0409`), 4-way bidirectional `VizLedger` sync across Smoking Bay ↔ Western Wilds ↔ Southern Frontier ↔ Greywoods & Shire (`+5` Shared Viz total from `0804` & `0605`), and preserved Schema-13 / `COMBAT_RULES_VERSION = 1` / `5/5` `combat_rules_v1` / `17/17` freeze / `10/10` SQLite baseline compatibility via lazy K1/K3 seeding and multi-shape `v6` (`v5`/`v4`/`v3`/`v2`/`v1` backward-verified) regional checkpoints. Grounded every stat block verbatim in `rules/SRD_CC_v5.2.pdf` (`srd/creatures_greywoods_shire.py`: Large `2×2` `Fire Elemental` `Fire Aura` / `Burn` burning / `Water Susceptibility` `+1d6` Cold splash pp. 281–282, Large `2×2` `Salamander` `Flame Spear` / `Fire Aura` / `Constrict` Grapple+Restrained p. 318, Huge `3×3` `Giant Constrictor Snake` `Bite` + `Constrict` p. 347, `Giant Venomous Snake` p. 351, `Swarm of Venomous Snakes` Bloodied scaling p. 359, plus verbatim reused `Ochre Jelly`, `Black Pudding`, `Griffon`, `Hippogriff`, `Bandit Captain`, `Pirate`), authored `24` approved reviewed text assets (`content/text/blackmarsh_greywoods_shire_slice1.yaml` & `slice2.yaml`), mounted `GreywoodsShireArcWorkspace.tsx`, and shipped **29/29** brand-new bespoke 2D assets (`3` 4-pose 8-dir `2048×256` monster sprite suites = `12` sheets / `96` frames passing `check_sheet.py` `12/12` for `fire_elemental`, `giant_constrictor_snake`, and `salamander`, `9` `384×512` portraits for `king_nilal`, `lady_aerindel`, `councilor_neera_dane`, `ealdorman_paddock`, `sheriff_barris_ironoak`, `mayor_holbein_redleaf`, `fire_elemental`, `giant_constrictor_snake`, and `salamander`, and `8` `1536×1024` architectural/landscape paintings & regional parchment map including both `0804` Twin Towers & Falls and behind-the-falls Rock-Carved Temple of Silvanus variants). Verified locally via full `scripts/verify.py` (`7,748 passed, 3 POSIX skipped, 0 failed` across all `460` backend test files + `17/17` freezes, `5/5` `combat_rules_v1`, `180` demo aliases / `60` named cases, reviewed text, asset manifest/validation, `2,274/2,274` image decodes, `25` directional identities, invariants, ESLint 0 warnings, strict TS, 22 frontend suites, Next.js build) and isolated live Playwright visual playtesting (`scripts/qa_greywoods_shire_live.py`, `:3095`/`:8095`, all `32/32` bespoke-art PNGs inspected via `read_file`, `0` console/HTTP/broken-image/overflow errors).
  [Arc plan](docs/adventures/blackmarsh/greywoods_shire/PLAN.md) ·
  [X2 Balance Review](docs/adventures/blackmarsh/greywoods_shire/X2_BALANCE_REVIEW.md) ·
  [Learnings](learnings/2026-12-27-blackmarsh-greywoods-shire-integration.md).

- [x] **Blackmarsh — Southern Frontier & Swamp Monolith (L6–10, 6 Hexes, 27 December 2026)** —
  Completed the Grand Kingdom southern frontier and Tave Marshes arc across Slice 1 — Norbury Frontier & Grey Sea Smugglers (`1518` Norbury Castle & Sir Dennis Langre suspecting Jorvik's Lord Maracan, `1217` Westwall Hill Giant Steading, `1306` Smuggler Fishing Isles; `80,000` party XP) and Slice 2 — Black Marshes, Shelleater Coast & Full-Moon Monolith (`1014` Chimera Nesting Island, `1609` six feuding Shelleater Kobold Clans, `1709` Full-Moon Weretiger Monolith; `120,000` party XP, `200,000` total with 100% combat/noncombat parity). Reused the 28-day Lunar Calendar (`adventure/lunar_calendar.py`) at `1709` with live daylight → Full-Moon scene/narration/portrait swapping, verified cross-arc links to `1316` Jorvik (`fact.bm.1316.maracan_propaganda`) and `1309` The Mountain That Fell (`fact.bmdm.1309_mountain_viz_and_ward`), generalized bidirectional `VizLedger` sync across Smoking Bay ↔ Western Wilds ↔ Southern Frontier (`+3` Lunar-Resonant Stone Viz at `1709`), and preserved Schema-13 / `COMBAT_RULES_VERSION = 1` / `5/5` `combat_rules_v1` / `17/17` freeze / `10/10` SQLite baseline compatibility via lazy K1/K3 seeding and multi-shape `v5` (`v4`/`v3`/`v2`/`v1` backward-verified) regional checkpoints. Grounded every stat block verbatim in `rules/SRD_CC_v5.2.pdf` (`srd/creatures_southern_frontier.py`: Huge `3×3` `Hill Giant` Tree Club Prone & Trash Lob Poisoned p. 295, Large `2×2` hybrid `Weretiger` Bite DC 13 CON Lycanthrope Curse + 24h immunity & Bonus `Prowl` p. 336, `Pirate Captain` Rapier next-attack Advantage / `Captain's Charm` / `Riposte` & `Pirate` p. 311, `Bandit Captain` pp. 258–259, plus verbatim reused `Chimera` p. 270 & `Kobold Warrior` p. 299 and X1 coastal/monolith bosses), authored `22` approved reviewed text assets (`content/text/blackmarsh_southern_frontier_slice1.yaml` & `slice2.yaml`), mounted `SouthernFrontierArcWorkspace.tsx`, and shipped **30/30** brand-new bespoke 2D assets (`4` 4-pose 8-dir `2048×256` combatant sprite suites = `16` sheets / `128` frames passing `check_sheet.py` `16/16` for `hill_giant`, `weretiger`, `shelleater_chief`, and `chimera` — **simultaneously replacing Dragon Mountain's queued `griffon` stand-in**, `6` `384×512` portraits, and `8` `1536×1024` scenes/map including both daylight and Full-Moon `1709` monolith variants). Verified locally via full `scripts/verify.py` (`7,732 passed, 3 POSIX skipped, 0 failed` across all `456` backend test files + `17/17` freezes, `5/5` `combat_rules_v1`, `177` demo aliases / `60` named cases, reviewed text, asset manifest/validation, invariants, ESLint 0 warnings, strict TS, Next.js build) and isolated live Playwright visual playtesting (`scripts/qa_southern_frontier_live.py`, `:3096`/`:8096`, `37/37` PNGs inspected via `read_file`, `0` console/HTTP/broken-image/overflow errors).
  [Arc plan](docs/adventures/blackmarsh/southern_frontier/PLAN.md) ·
  [X2 Balance Review](docs/adventures/blackmarsh/southern_frontier/X2_BALANCE_REVIEW.md) ·
  [Learnings](learnings/2026-12-27-blackmarsh-southern-frontier-integration.md).

- [x] **Blackmarsh — Western Wilds & Oldan Hold (L6–11, 9 Hexes, 27 December 2026)** —
  Completed the western third of Blackmarsh across Slice 1 — Pendar Rim & the Enchanted Lake (`0217` Oldan Hold & Annual Explorers' Banquet, `0318` White Mountain Boar Valley, `0211` King Graptar's Pendar Crags, `0413` Cruk's Kobolds & Glowing Sword of Law, `0415` Three Nixie Sisters, `0515` Lake King's Reed Court; `80,000` party XP) and Slice 2 — Viz Forges, Gorge Ruins & Black Dragon Fen (`0105` Daur Anthar Viz-Forge, `0616` 50-ft bridged Ruchill Burn Conclave, `0214` Black Dragon Mother & Child Fen; `204,000` party XP, `284,000` total with 100% combat/noncombat parity). Added `faction.bm.northern_company` (High Captain Lord Mazardan), closed 5 previously unwired source rumors (`rumor.bm.01` FALSE, `02` TRUE, `11` FALSE, `16` TRUE, `19` TRUE) plus `rumor.bm.07` (200 gp/Viz honest Oldan Hold rate), wired bidirectional Smoking Bay ↔ Oldan Hold `VizLedger` sync (`campaign_arcs.py`), and preserved Schema-13 / `COMBAT_RULES_VERSION = 1` / `5/5` `combat_rules_v1` / `17/17` freeze / `10/10` SQLite baseline compatibility via lazy Western Wilds K1/K3 seeding and multi-shape `v4` (`v3`/`v2`/`v1` backward-verified) regional checkpoints. Grounded every stat block verbatim in `rules/SRD_CC_v5.2.pdf` (`srd/creatures_western_wilds.py`, Young/Adult Black Dragon Acid Breath Lines & Legendary Resistance/Actions p. 261, Earth Elemental Earth Glide/Rock Launch Prone/Thunder Vulnerability pp. 279–280, Hobgoblin Captain Aura of Authority pp. 295–296, Goblin Boss p. 287, Kobold Warrior Pack Tactics/Sunlight Sensitivity p. 299, Giant Boar Bloodied Fury/Charge Gore Prone p. 346, Aquatic Fey Nixie & Lake King, plus `srd/flight_rules.py:resolve_falling_damage` for 50-ft gorge drops), authored 29 approved reviewed text assets (`content/text/blackmarsh_western_wilds_slice1.yaml` & `slice2.yaml`), mounted `WesternWildsArcWorkspace.tsx`, and shipped **46/46** brand-new bespoke 2D assets (`7` 4-pose 8-dir `2048×256` combatant sprite suites = `28` sheets / `224` frames passing `check_sheet.py` `28/28`, `8` `384×512` portraits, and `10` `1536×1024` scene plates + Western Wilds Region Map). Verified locally via full `scripts/verify.py` (`7,714 passed, 3 POSIX skipped, 0 failed` across all `452` backend test files + `17/17` freezes, `5/5` `combat_rules_v1` replays, `174` demos / `60` named cases, reviewed text, asset manifest/copies, `467` capability entries, invariants, ESLint 0 warnings, Next.js build) and isolated live Playwright visual playtesting (`scripts/qa_western_wilds_live.py`, `:3097`/`:8097`, `38/38` + `4` post-fix PNGs inspected via `read_file`, fixing raw `WW` status chips in `srd/effects.py` and Ruchill Burn portrait labeling with regression tests; `0` console/HTTP/image/overflow errors).
  [Arc plan](docs/adventures/blackmarsh/western_wilds/PLAN.md) ·
  [X2 Balance Review](docs/adventures/blackmarsh/western_wilds/X2_BALANCE_REVIEW.md) ·
  [Learnings](learnings/2026-12-27-blackmarsh-western-wilds-integration.md).

- [x] **Milestone Consolidation — Cross-Client Integration, 3D Delivery Sync & Full Verification (27 December 2026)** —
  Fast-forwarded `master` to `81297a0` (unifying `498d61e` Godot Step 8 3D equipment, `b311b29` Godot Legacy, `f9b2c0b` diagnosed server/district/regional/browser fixes, `1005754`/`ff656f4` all 57 3D models complete & Ned medieval artwork redo, and `81297a0` `visual_f*` dice restoration) and cleaned merged local branches (`feat/b6-save-update-survival`, `claude/compassionate-proskuriakova-3ee853`) plus in-workspace worktree metadata. Synced Godot asset handoffs: updated 4 model heights (`monk` `1.72 m`, `npc_sela` `1.48 m`, `miller_corpse` `0.64 m`, `rat_swarm` `0.46 m`) and registered all 13 Ostrobard & Dragon Mountain campaign creatures in `game-godot/tools/kinds.py`, re-imported Ned's redone portrait and all 18 sprite sheets into Godot, and verified `same_body.mjs` (`8/8` `all the same`). Fixed four consolidation defects with regression checks: `game-godot/tests/playback.gd` skipping non-attacking static/captive models (`arrow`, `crossbow_bolt`, `miller_corpse`, `npc_*`, `unseen_servant`), `game-godot/tests/menus.gd` + `scripts/link.gd` full-run isolation (`269` checks, `0` faults in one go), `game-godot/scripts/record.gd` metric translation (`Metric.of()`) on `RichTextLabel.add_text()` combat/story log lines (visually verified `"9-m Fire Breath cone"` in live Vulkan Godot while preserving `original_text` for browser parity), and `tests/test_suite_targeting.py` comparing LPT makespan against exact optimal 4-way makespan on live `scripts/backend_test_timings.json`. Refreshed `scripts/backend_test_timings.json` (`448/448` complete; parallel idle reduced `19.7%` → `11.2%`) and `game-godot/tools/server_files.json` (`354` entries). Verified end-to-end across all three stacks: full `scripts/verify.py --tier full` (`7,693 passed, 3 POSIX skipped, 0 failed` across 448 files + `17/17` freezes + `8/8` C1 golden traces + OpenAPI/capabilities/assets/frontend), isolated browser Playwright QA (`9/9`, `9/9` PNGs inspected), and full Godot headless + Browser-vs-Godot parity + real Vulkan window checks (`connection`, `playback`, `movements` 82 models, `demos` 77/77, `equipment` 277/277, `menus` 269/269, `metric` 68/68, `same_body` 8/8, `same_heroes`, `same_levels`, `same_sounds`, `same_choices` 92/92, `same_story`, `same_campaign`, `live_gear` 5/5 PNGs, `compare_npc_ned`, and post-fix `red_dragon` metric log).

- [x] **Verify Speedup (<5 min Full Suite) & Cross-Client Bug / UI Layout Debt Sweep (26 December 2026)** —
  Cut full `scripts/verify.py` non-browser wall time from `10m 47s` (`647s`) to **`4m 35s` (`275.41s`, `2.35×` / `-57.4%`)** across `444` backend files (`7,638 passed, 3 POSIX skipped, 0 failed`), `17/17` freezes, `8/8` C1 golden combat traces, and all static/frontend scopes (`0` dropped tests, fail-closed validation preserved) via fail-closed runtime optimizations (`_compose_session_packages` nested-tuple cache fix, `_cargo_loads_with_disk` exact $O(k^2)$ water-fill, `CSafeLoader` fast YAML paths, byte-exact validated `CampaignStore` decode cache, measured botanical geometry/visibility/elapsed fast paths, `runtime_bindings` loop hoisting, and `/campaigns*` session reference preservation), single-file critical-path splits (`test_bm29_quiet_movement*`, `test_bm28_support_flight*`, `test_bm29_native_scene_elapsed*`, `test_campaign_arc_migration*`), tail-overlapped static/frontend scopes (`0.9s` net wall overhead), and `24`-worker auto scaling (`scripts/verify.py`, `scripts/backend_test_timings.json`). Closed every tracked cross-client bug: `visual_f6` End Turn (`game_visual_fixtures.py`), fresh-clone `test_campaign_arc_migration.py` baseline (`baseline_19d20985_contract.json`), `ai_tactical.py` `magic_jar_soul` lookup (`test_c5_magic_jar.py`), `test_campaign_district_live_checkpoint.py` OA playback flake, and all 3 browser UI layout bugs (`quiet_cast`/`object_round` LOG overlap, `SmokingBayArcWorkspace` `1366×768` clipping, 3rd+ L5+ hub hook clipping) plus `useSessionRestoration.ts` `navigateScreen("parties")`. Live-Playwright verified all 4 Raven continuity variant scenes (`rinisar_camp_split`, `rinisar_camp_cleared`, `hydra_cave_sealed`, `hydra_cave_cleared` at `1366×768` & `1920×1080`, fixing 2 live Raven gameplay bugs: party oil-store draw on `sabotage_1905_camp` and `rv:seal_hydra` RNG persistence) and added the automated earned L1→L12 multi-arc continuity replay test (`engine-backend/tests/test_campaign_l1_to_l12_continuity_replay.py`).
  [Results §8](docs/restructuring/results.md#8-verify-speedup-5-min--cross-client-debt-sweep-26-december-2026) ·
  [Learnings](learnings/2026-12-26-verify-speedup-and-debt-sweep.md).

- [x] **B6 · Saves That Survive an Update (`engine-backend/combat_rules_version.py`, 26 December 2026)** —
  Replaced `campaign_manual_saves.engine_fingerprint()`'s full-source `*.py` file hash with a
  compiled, hand-bumped combat rules version (`COMBAT_RULES_VERSION = 1` →
  `combat_rules_fingerprint(COMBAT_RULES_VERSION)`) that works in bytecode-only (`.pyc`) builds
  and lets mid-fight manual saves, pending-decision saves, and live combat checkpoints survive
  UI, prose, art, Godot, packaging, and other non-rules updates without changing `PRAGMA
  user_version = 2` or `CURRENT_SCHEMA = 13`. Introduced mechanical-only replay digests
  (`district-mechanical-v1`, `regional-mechanical-v1`) covering unseen enemies, full initiative,
  queued playback/decisions, `_decision_data`, `_tactical_resume`, and measured areas while
  excluding cosmetic copy, action labels/icons, `combat_log`, `ArcCombatContext.title`, and
  `playback_epoch` (keeping backward-compatible read/verify for legacy `legacy-view-v1` /
  `district-manual-v1` / `regional-arena-v1` rows and byte-identical preservation of historical
  fixtures). Surfaced upfront `can_load`, `can_load_precombat`, `rules_version`, and
  `unavailable_reason` on `GET /campaign-saves` and added optional `{"recovery": "precombat"}`
  on `POST /campaign-saves/{save_id}/load` (default `{}` still refuses superseded event-bearing
  saves with HTTP 400 and preserves bytes) across both Browser (`CampaignManualSaves.tsx`,
  `lib/generated-api.ts`) and Godot (`game-godot/scripts/menus.gd`, `tests/same_campaign.*`).
  Added 5 frozen `combat_rules_v1` fixtures (`tests/fixtures/combat_rules_v1/`) and wired
  `scripts/check_combat_rules_replay.py` into `scripts/verify.py` (`contracts` scope). Verified
  locally via `7/7` B6 tests (`tests/test_b6_save_update_survival.py`, including zero-`.py` `.pyc`
  subprocess, cosmetic-update fresh subprocess, rules-bump fallback, legacy pre-B6 fallback +
  resave, and unbumped-drift fail-closed), `313/313` targeted save/checkpoint/restart/targeting
  tests, full `scripts/verify.py` (`7,687` backend tests passed across `443` files with 1
  unrelated failure in untracked `test_campaign_l1_to_l12_continuity_replay.py`; all static,
  `Combat rules replay fixtures`, `17/17` freezes, `2,064/2,064` image decodes, invariants, and
  frontend TS/lint/assertion scopes passed), Godot-vs-browser saves parity (`same_campaign.mjs`,
  `164/164` saves comparisons identical), and isolated live visual playtesting in both Godot
  4.7.2 (`menus.tscn --old`, real Vulkan window) and Playwright Chromium (`:3098`/`:8098`, `8/8`
  PNGs/JPGs inspected via `read_file`, `0` console/page/HTTP errors, `0` horizontal overflow).
  [Contract](docs/live-combat-checkpoints.md) ·
  [Learnings](learnings/2026-12-26-b6-save-update-survival.md).

- [x] **Tactical Enemy AI Overhaul (`engine-backend/ai_tactical.py`, 26 December 2026)** —
  Added a standalone archetype-driven deterministic planner (`melee_brute`, `skirmisher`,
  `ranged_kiter`, `spellcaster`, `boss_flyer`) in `engine-backend/ai_tactical.py` alongside
  `ai.py` with zero `GameSession.__mro__` overrides and zero frontend/Godot UI changes
  (both Browser and Godot clients inherit smarter fights automatically). Implemented
  Pareto-bounded hazard-aware pathfinding (routing around `Wall of Fire` + `hot_tiles`,
  hostile `Spirit Guardians`, `Spike Growth`, `Cloudkill`, `Web`, `Grease`, `Blade Barrier`,
  `Black Tentacles`, `Insect Plague`, `Wall of Thorns`, `Flaming Sphere`, `Moonbeam`,
  `Stinking Cloud`, `Sleet Storm`, `Entangle`, `Wall of Ice` frigid air, and `Daylight`/
  `Sunbeam` for `Sunlight Sensitivity`, respecting damage/condition immunities, resistances,
  ally-safe auras, `Web Walker`, and aerial altitude), Action `Dash` to close distance,
  `Disengage` + kiting + `los.cover_between` cover-seeking + Bonus `Misty Step` escape for
  ranged/casters, SRD 5.2 Goblin `Nimble Escape` (p. 287) Bonus Action `Disengage` / deferred
  post-move `Hide` at printed `Stealth +6` (plus `Cunning Action` for Assassin/Spy), `Dodge`
  when truly bottlenecked (respecting SRD 5.2 Speed > 0 guard and unseen-heroes guard),
  smart Concentration-breaker / wounded-target / boxed-in-accessibility scoring, friendly-fire-aware
  AoE spell placement (`Cone of Cold`, `Fireball`, `Lightning Bolt`, `Burning Hands`,
  `Thunderwave`, `Web`, `Entangle`, `Moonbeam`, `Spirit Guardians`) + directional Red Dragon /
  Chimera `Fire Breath` cones, `Flyby` swoop-and-retreat, and smart Legendary Action targeting.
  Activated `ai_policy = "tactical"` on live Sandbox (`/game/init`, `/game/start`), Hollowbeck /
  W3 arenas (`adventure/arena.py`), Blackmarsh districts & Botanical Dwellings
  (`adventure/district_combat.py`, `adventure/botanical_arena.py`), and all Regional Arcs
  (`campaign_arcs.py`) while keeping legacy `"chase"`, `"hold_and_shoot"`, `"stay_in_water"`
  policies and all 8 C1 golden combat traces (`tests/fixtures/combat_traces/*.json`) intact.
  Fixed `block:*` monster spell casting in `game_c5_fireball.py`, `game_c5_l3.py` (AI `Spirit
  Guardians`), and `game_c5_l4_l6.py` (`_spend_l4_l6_cast`). Verified locally via `8/8` C1
  golden traces, `28/28` tactical AI unit/integration tests (`tests/test_ai_tactical.py`),
  seeded Monte Carlo L1 balance checks (`tests/test_ai_tactical_balance.py` + 20-seed
  benchmark confirming balanced L1 win rates with rich Dash/Disengage/Hide/Dodge variety),
  `scripts/verify.py --without-backend` (`17/17` freezes, OpenAPI parity, invariants, TS/lint),
  and isolated live multi-turn Playwright playtesting (`:8097` proxied from `:3000`, `4/4`
  post-fix PNGs inspected via `read_file`, `0` console/page/HTTP errors).
  [Learnings](learnings/2026-12-26-tactical-enemy-ai-overhaul.md).

- [x] **Blackmarsh L4–L6 Exploration Spells & 1-Action Combat Divination / Secret Chest (`TKT-145` & `TKT-147`, 25 December 2026)** —
  Enabled all **52/52** Level 4–6 exploration spells in Blackmarsh districts via
  `engine-backend/adventure/district_w5_spells.py` alongside `district_w4.py` with
  Schema-13 SQLite persistence (`CURRENT_SCHEMA == 13`, zero schema bump), elapsed-time
  ticking, Long Rest resets, combat carryover, and a top `Active spell choices` section in
  `CampaignHUD.tsx` (`TKT-145`). Enabled 1-Action tactical combat casting for `Divination`
  (interactive 7-day omen choice menu + shared per-Long-Rest 25% repeat risk counter) and
  `Secret Chest` (with `Recall Secret Chest` unoccupied-tile area placement in
  `EMPTY_AREA_ABILITIES` and `Dismiss Secret Chest` touch follow-ups, `TKT-147`), closing
  both limits in `docs/c5-l4-l6-spell-matrix.md` and `tests/test_milestone_coverage.py`
  while leaving `TKT-146` (2 borrowed icons) open. Verified locally via
  `scripts/verify.py --without-backend`, `23/23` `TKT-145`/`TKT-147`/milestone tests,
  `53/53` district/campaign regression tests, and isolated live Playwright visual
  playtesting (`:3096`/`:8096`, `15/15` PNGs inspected, `0` errors).
  [Spell matrix](docs/c5-l4-l6-spell-matrix.md#remaining-limitations) ·
  [Learnings](learnings/2026-12-25-blackmarsh-l4-l6-spells-and-tkt147.md).

- [x] **Blackmarsh — Dragon Alliances and the Mountain (L10–12, 25 December 2026)** —
  Completed the final remaining full campaign arc from `BM24_RECONCILIATION.md` across
  Slice 1 (`1506` Ethanfeld Dragonbone Trailhead, `1902` Scytheback's Ruined Settlement
  & Silver Mines, `2105` Scytheback, Dakack & Brood) and Slice 2 (`1307` Naomi's Island,
  `1309` The Mountain That Fell Cliff Perimeter & Viz Slopes, `1309` Wizard's Southwest
  Isle & Cee-Three), with cross-arc K1 ties to `1807` Raven HQ, `1706` Fallen Young
  Dragon, and `2416` Sapphire Enchantress, strict `rumor.bm.06 = false` refutation,
  reusable SRD 5.2 tactical flight/altitude & aerial falling (`srd/flight_rules.py`),
  verbatim unmodified SRD 5.2 Red Dragons (Young CR 10 / Adult Dakack CR 17 / Ancient
  `4×4` Scytheback CR 24 with live Fire Breath, Legendary Resistance, and Legendary
  Actions), Wyvern, Chimera, Manticore, Flyby Gargoyle, Dryad, Archmage (`Wizard of the
  Isle`), and Bound Shield Guardian (`Cee-Three`), `3,200`-trial X2 balance proof,
  Schema-13 persistence (`10/10` immutable baseline SQLite fixtures preserved), `6/6`
  bespoke scenes/map, `9/9` bespoke 3:4 HUD portraits, and `9/9` bespoke 4-pose 8-direction
  sprite suites. The original four were `red_dragon`, `gargoyle`, `wizard_of_the_isle` and
  `cee_three`. Southern Frontier added `chimera` on 27 December. The
  [final four](prompts/2026-12-28-dragon-mountain-sprites.md) replaced all remaining
  temporary bindings on 28 December for `wyvern`, `manticore`, `naomi` and `dryad`
  (16 sheets, 128 frames). The original arc was verified locally via
  `scripts/verify.py --without-backend` (`17/17` freezes, `2064/2064` image decodes,
  `167` demos / `60` named cases), `110/110` backend pytest tests, and isolated live
  Playwright visual playtesting (`scripts/qa_dragon_mountain_live.py`, `:3095`/`:8095`,
  `30/30` + `13/13` PNGs inspected, `0` errors).
  [Arc plan](docs/adventures/blackmarsh/dragon_mountain/PLAN.md) ·
  [X2 Balance Review](docs/adventures/blackmarsh/dragon_mountain/X2_BALANCE_REVIEW.md) ·
  [Learnings](learnings/2026-12-25-blackmarsh-dragon-mountain-integration.md).

- [x] **Blackmarsh — Ostrobard Heartland & Dragonbane (L5–10, 25 December 2026)** —
  Shipped all 7 Ostrobard Heartland & Dragonbane hexes across Slice 1 (`1305` Muncaester
  & Duke Caedwine, `1002` Wedmor, `1103` Centaur Rustlers, `1503` Hippogriffs at Egbert's
  Farm) and Slice 2 (`1302` Camden Iron Mines, `1506` Ethanfeld & Dragonbane Company,
  `1706` Four Rocs & Dead Young Red Dragon) with verbatim SRD 5.2 `Centaur Trooper`,
  `Hippogriff` (`Flyby`), `Griffon` (`Rend` Grapple), and Gargantuan `4×4` CR 11 `Roc`
  (`Talons` Grapple/Restrained + `Swoop` drop), live Ostrobard prep buffs (`Pyrocantha Salve`,
  `Camden Cold Iron`, `Feather-Fall Charm`, `Dragonbane Ridge Flare`), Schema-13 persistence,
  and full 4-pose 8-direction `2048×256` sprite maps (`16/16` `check_sheet.py` passes) +
  `9` portraits + `8` scenes/map as 3D modelling foundations. Verified locally via
  `scripts/verify.py --without-backend`, `101` backend pytest tests, and isolated live
  Playwright visual playtesting across all 4 `?check=` demos and all 7 hexes (`0` errors).
  [Arc plan](docs/adventures/blackmarsh/ostrobard/PLAN.md) ·
  [X2 Balance Review](docs/adventures/blackmarsh/ostrobard/X2_BALANCE_REVIEW.md) ·
  [Learnings](learnings/2026-12-25-blackmarsh-ostrobard-integration.md).

- [ ] **Godot client (in work since 25 December 2026)** — The game is built anew in 3D with
  Godot 4.7.2 in `game-godot/`; Python stays the source of truth and the browser version the
  reference. Task: [prompts/1-game-to-godot.md](prompts/1-game-to-godot.md).
  - [x] Step 1: 23 kinds as 3D models, all 80 as drawings, showroom and comparison.
  - [x] Step 2: one whole sandbox fight with the mouse, played by a script too, and a packed trial.
  - [x] Step 3: the rest of the battle map: ground, light and sight, marks, figures, blows, lasting
    spells, weather and sound.
  - [x] Step 4: the rest of the controls in a fight, with mouse and with keyboard alone, compared
    with the browser's own components; all 64 demonstrations are played by a script.
  - [x] Step 5, part A: credits, main menu, parties, list of saves and the character creator in
    nine steps, with mouse and with keyboard alone; heroes of all 12 classes compared with the
    browser's own components.
  - [x] Step 5, part B: body, face, hair and colours of the hero's own for human, elf and dwarf, from
    the creator to the map, the same after reopening; the server keeps them in one optional field
    (`look`). The other six species keep the figure of their portrait.
  - [x] [Portrait hairstyles](prompts/2026-12-27-portrait-hairstyles.md) for the Appearance step.
    Ten cuts fit all three faces. Five more beards fit male and dwarf faces.
    `game-godot/hairstyles.cmd` opens the fifteen new choices together.
  - [x] [Fifteen more](prompts/2026-12-28-more-hair-and-beards.md): five men's cuts, five women's cuts
    and five beards that the portraits show and the creator lacked. Beards have a page of their own.
  - [x] Step 6, part A: story screens, saving, loading and importing, conceding a lost fight, and The
    Drowned Mill from beginning to end, with mouse and with keyboard alone; played by a script and
    compared with the browser's own components.
  - [x] Step 6, part B: Hollowbeck with its four endings, with mouse and with keyboard alone; new
    levels and choosing spells, compared with the browser's own components for all 12 classes; a
    party goes from one adventure to the other, in both orders, with everything it has.
  - [x] Step 7, part A: the districts of the Blackmarsh campaign from the harbor to the end of the
    lower works, trade, temple supplies, rest, healing, utility spells, the room map, rounds against
    objects, fights with services, and saves (automatic, with a name, in the middle of a fight), with
    mouse and with keyboard alone; compared with the browser's own components.
  - [x] Step 7, part B: the region Borders with both parts and all ten fights, leaving for the castle
    and coming back, saving in the middle of it and of a fight, with mouse and with keyboard alone;
    the common pieces of all regions; compared with the browser's own components.
  - [x] Step 7, part C: the region Legacy with its five fights, the way back to the castle and saving in
    the middle, with mouse and with keyboard alone; compared with the browser's own components.
  - [x] Step 7, part D: the region Ostrobard with both parts, all 7 hexes, all 5 encounters, tactical
    preparation buffs, Heartland Warrant ending, leaving for the castle and coming back, and saving in
    the middle of it and of a fight, with mouse and with keyboard alone; compared with the browser's own
    components.
  - [x] Step 7, part E: the region Raven (Raven Pressure & Resistance) with both parts, all 14
    locations and 4 continuity scene variants, all 6 encounters, shared fire stores, server-accurate
    1807 HQ levers, leaving for the castle and coming back, and saving in the middle of it and of a
    fight, with mouse and with keyboard alone; compared with the browser's own components.
  - [x] Step 7, part F: the region Vasan (Vasan Raiders & Thingstead) with both parts, all 10
    locations, all 7 encounters (including 2×2 Reef Crab Matriarch, Honor Holmgang yields, full-force
    clashes, and Vasan Parry reactions), Tavis's shrine restoration and scrolls, Kostbera's omens,
    Castle Blackmarsh `0913` harbor signet hook, leaving for the castle and coming back, and saving
    in the middle of it and of a fight, with mouse and with keyboard alone; compared with the
    browser's own components.
  - [x] Step 7, part G: the region Smoking Bay (Smoking Bay Exploration & Viz) with both parts, all 11
    locations, all 7 encounters (including live underwater 3D combat, 3×3 Maelstrom Water Elemental,
    3×3 Giant Sea Serpent, 3×3 Partial & CR 11 Crystalline Skeleton Colossus, unmodified CR 17 4×4
    Dragon Turtle, and dry-deck Ochre Empire Search Ship), Viz economy & 6/6 submerged pillars, 28-day
    lunar calendar, underwater readiness warnings and metric depth conversion, leaving for the castle
    and coming back, and saving in the middle of it and of an underwater fight, with mouse and with
    keyboard alone; compared with the browser's own components.
  - [x] Step 7, part H: the region Dragon Mountain (Dragon Alliances & The Mountain That Fell,
    finishing Step 7) with both parts, all 6 locations, all 7 encounters (9/9 bespoke 4-pose
    8-direction combatant sprites, multi-size 2×2 Young / 3×3 Dakack / 4×4 Scytheback red dragons
    with airborne elevation and metric Fire Breath cones, Wyvern & Manticore, Naomi & Dryads,
    Chimera & Gargoyles, and Archmage + 2×2 bound Shield Guardian Cee-Three), tactical buffs,
    cross-arc intel, noncombat stealth/truce/parley/escort routes, Dragonbone & Mountain Chronicle
    ending, leaving for the castle and coming back, and saving in the middle of it and of a fight,
    with mouse and with keyboard alone; compared with the browser's own components.
  - [x] Step 7, part I: the region Western Wilds (Western Wilds & Oldan Hold, L6–11) with both
    parts, all 9 locations, 7 newly registered and imported bespoke 4-pose 8-direction combatant
    sprite suites (`black_dragon` 2×2 Young / 3×3 Adult with `light` cutout mode, `earth_elemental`,
    `giant_boar`, `hobgoblin_warlord`, `kobold_warrior`, `lake_king`, `nixie`), 10 scenes/map and
    8 portraits, shared Viz market & Bolzak craft, all 5 tactical buff pills, Daur Anthar indoor
    forge-hall lighting, noncombat XP-parity routes across all 9 sites, all 6 server-launchable
    winnable encounters won live plus both lethal Black Dragon Mother / Pair fights (two nixie
    combats blocked by server `nixie_sister` ID mismatch; sprites verified via live Vulkan demos),
    leaving for the castle and coming back, named manual save/resume across restart, and mid-fight
    live combat autosave break/resume, with mouse and with keyboard alone; compared with the
    browser's own components (`38` players + `15` recorded live runs, `0` differences).
  - [x] Step 7, part J: the region Southern Frontier (Southern Frontier & Swamp Monolith, L6–10)
    with both parts, all 6 locations, 3 newly registered and imported bespoke 4-pose 8-direction
    combatant sprite suites (`hill_giant` 3×3 Huge, `weretiger` 2×2 Large, `shelleater_chief` 1×1
    Small), 8 scenes/map and 7 portraits, shared 28-day Lunar Calendar with live daylight →
    Full-Moon scene/narration/dual-portrait swapping at `1709`, all 9 wrapping picture pills, all
    4 server-settleable encounters won live (`1217` Hill Giants, `1306` Smuggler Cove, `1014`
    Chimera Pair with airborne drop-lines & metric Fire Breath cone, `1609` Shelleater Ambush) plus
    `1709` Weretiger Monolith fought/withdrawn/cleared live (blocked at post-save settlement by
    server `weretiger_curse_immune` `list`-vs-`dict` bug; settled via Full-Moon `1709:accord` for
    `+3` Stone Viz), noncombat XP-parity & excise routes across all 6 sites, Chronicle ending,
    leaving for the castle and coming back, named manual save/resume across restart, and mid-fight
    live combat autosave break/resume, with mouse and with keyboard alone; compared with the
    browser's own components (`42` players + `16` recorded live runs, `0` differences).
  - [x] Step 7, part K: the region Greywoods & Halfling Shire (Greywoods, Stardell Falls & the
    Halfling Shire, L5–9) with both parts, all 6 locations, 3 newly registered and imported
    bespoke 4-pose 8-direction combatant sprite suites (`fire_elemental` 2×2 Large and
    `salamander` 2×2 Large via new `"flame"` cutout mode, `giant_constrictor_snake` 3×3 Huge
    reused at `1×1` Medium scale for vipers and swarms), 8 scenes/map and 9 portraits, dynamic
    behind-the-falls Rock-Carved Temple of Silvanus view toggle at `0804` (`40-ft` → `12-m`),
    Mayor Holbein's cross-hex Stardell Falls painting commission (`0409 → 0804 → 0409`), Rumor
    03 TRUE / Rumor 04 FALSE, `+5` Shared Viz, all 10 wrapping picture pills, all 5 encounters
    won live (`0610` Sack Market Extortion, `0409` Strangeholms Oozes, `0608` Ashdown Creek,
    `0605` Planar Fire Breach won by both mouse & keyboard; `0302` Rednut Snake Dens won live by
    keyboard and fought/withdrawn by mouse where Bloodied swarms trigger server `game_monsters.py:480`
    `attack_die` crash, also settling via `convoy`), noncombat XP-parity routes across all 6 sites,
    Slice 1 Warrant & Slice 2 Chronicle endings, leaving for the castle and coming back, named
    manual save/resume across restart, and mid-fight live combat autosave break/resume, with mouse
    and with keyboard alone; compared with the browser's own components (`46` players + `13`
    recorded live runs, `0` differences).
  - [x] Step 7, part L: the region Northeast Wilds & Crimson Hills (Crimson Hills Ravine `2306`,
    Pixie Village `2203`, Cursed Black-Stone Castle `2201` & Giant Ant Warrens `2401`, L7–11) with
    both parts, all 4 locations, 5 newly registered and imported bespoke 4-pose 8-direction
    combatant sprite suites (`pixie_sprite` 1×1 Tiny, `treant` 3×3 Huge, `cursed_ghost` 1×1 Medium,
    `giant_ant` 2×2 Large scaling cleanly to 3×3 Huge for the Brood Queen, `stone_golem` 2×2 Large),
    8 scenes/map and 9 portraits, all 3 dynamic scene/portrait swaps (`2306` relieved ravine, `2201`
    Full-Moon curse with dual portraits, `2401` river-valley ↔ Queen's Chamber toggle with dual
    portraits), indoor stone flooring & room lighting for subterranean `2401`, prime-foot & half-mile
    metric conversion (`10'×10'×10'` → `3×3×3 m`, `10' Cube` → `3 m Cube`, `Half-Mile` → `750-meter`),
    Rumor 18 refuted (`20/20`), `Pixie Pollen-Musk`, `+7` Shared Viz, all 11 wrapping picture pills,
    all 4 server-settleable encounters won live by both mouse & keyboard (`2306` Crimson Hills
    Ravine, `2203` Pixie Canopy, `2401` Giant Ant Queen's Chamber, `2401` Buried Cube Sentinel),
    plus `2201` Full-Moon Cursed Castle fought live by both mouse & keyboard (reproducing server
    `game_monsters.py:2155` `hv_immune` crash on settlement/retreat; settling cleanly via Full-Moon
    `consecrate`), noncombat XP-parity routes across all 4 sites, Slice 1 Warrant & Slice 2 Chronicle
    endings, leaving for the castle and coming back, named manual save/resume across restart, and
    mid-fight live combat autosave break/resume, with mouse and with keyboard alone; compared with the
    browser's own components (`50` players + `17` recorded live runs on `a987ea6` plus `4` Northeast
    Wilds players on `c902743` with `castle_intrigue` locked, `0` differences).
  - [x] Step 7, part M: the region Castle Blackmarsh Intrigue & Deeper Undercastle (Castle
    Quarters `0913`, 3 Outer Grey Sea Isles & 3 Deeper Undercastle Vaults, L6–10 — completing
    all **12/12** regional arcs in `RegionalArcsLauncher`) with both parts, all 11 locations,
    5 newly registered and imported bespoke 4-pose 8-direction combatant sprite suites
    (`honorable_assassin` 1×1 Medium via new `"cloak"` cutout mode, `flesh_golem` 1×1 Medium,
    `vault_mimic` 1×1 Medium via new `"solid"` cutout mode, `vampire_spawn` 1×1 Medium in `"light"`
    mode, `clay_golem` 2×2 Large) plus verified `2×2`/`1×1` scaling on `giant_boar`, 11 scenes/map
    and 11 new portraits, indoor stone flooring & room lighting across all 4 subterranean/cellar
    combat locales, all 10 wrapping picture pills, Viz Club + Rare Signet, `Castle Blackmarsh Civic
    Accord` ending with dynamic boss-portrait drops and dual post-debrief portraits (`Brenna` +
    `Governor Tyrilas`), all **6/6** encounters won live by BOTH mouse (`1920×1080`) and keyboard
    (`2560×1440`) (`thornbrush_boars`, `sandstone_smugglers`, `honorable_men_cellar`,
    `deep_vault_constructs`, `deep_vault_scriptorium`, `deep_vault_crucible`), full 11-location
    noncombat XP-parity route (`200,000 XP`), leaving for the castle and coming back in both parts,
    named manual save/resume across restart, and mid-fight live combat autosave break/resume, with
    mouse and with keyboard alone; compared with the browser's own components (`54` players + `15`
    recorded live runs, `0` differences) and standalone packed trial (`2634.5 MB`, `0` project files).
  - [x] Step 8: hero equipment in 3D (`498d61e` — all 277 legal hand combinations across 18 holds,
    4 armors, 12 unarmored class outfits × 3 bodies, live set switching, lit torches, dropped weapon
    ground props, Wild Shape & portrait-species fallback; `equipment.tscn` + live Vulkan `live_gear.tscn`).
  - [ ] Steps 9–10: last gaps, installer.
  [State and tests](game-godot/PROGRESS.md) · [Gaps](game-godot/PARITY.md) ·
  Findings: [fight](learnings/2026-12-25-godot-battle.md),
  [battle map](learnings/2026-12-25-godot-battle-map.md),
  [controls](learnings/2026-12-25-godot-controls.md),
  [menus](learnings/2026-12-25-godot-menus.md),
  [heroes](learnings/2026-12-25-godot-heroes.md),
  [story](learnings/2026-12-25-godot-story.md),
  [campaign](learnings/2026-12-26-godot-campaign.md),
  [regions](learnings/2026-12-26-godot-regions.md).

- [x] **MS-3 · TKT-132 · Integrated milestone check (24 December 2026)** — Every
  spell of levels 0–6 and every feat below level 19 was compared with the rules PDF,
  with none missing from the catalog. Three spell limits were recorded at check time:
  44 of the 52 exploration spells of levels 4–6 could not be cast in Blackmarsh districts
  (`TKT-145`, closed 25 December 2026), Magic Jar and Wind Walk borrow icons (`TKT-146`,
  still open), and combat refused Divination and Secret Chest although both are Actions
  (`TKT-147`, closed 25 December 2026);
  [details](docs/c5-l4-l6-spell-matrix.md#remaining-limitations). One keyboard-only expedition heals and casts from higher slots,
  survives a killed backend and rewinds. The golden combat traces are unchanged.
  [Findings and limits](learnings/2026-12-24-ms3-integration.md) ·
  [Results](docs/restructuring/results.md#7-ms-3-integrated-check-24-december-2026) ·
  [Visual evidence](docs/visual/ms3-integrated/report.json).

- [x] **MS-3 · TKT-130 · Interrupted combat checks (23 December 2026)** — District
  and regional fights that are killed and resumed in new processes match a control
  fight that never stopped, up to a reward that is paid once. Damaged, switched-off
  and other-build saves fall back without touching manual saves.
  [Method, findings and limits](learnings/2026-12-23-interrupted-combat.md) ·
  [Visual evidence](docs/visual/live-restart/district_report.json).

- [x] **MS-3 · TKT-116 · Level 6 spell closeout (23 December 2026)** — All 31
  level 6 spells are selected, cast and reloaded through ordinary play, including
  Mystic Arcanum. Heroes' Feast takes 70 minutes and ends after a day, a Freezing
  Sphere can be held and thrown later, and previews match the damage dealt. The
  coverage gate now enforces zero gaps at levels 4, 5 and 6.
  [Root causes and limits](learnings/2026-12-23-level-6-spell-closeout.md) ·
  [Visual evidence](docs/visual/l6-spells/closeout/report.json).

- [x] **MS-3 · TKT-105 · Magic Jar (22 December 2026)** — Wizards store their
  soul in a 500 GP gem, then possess enemy Humanoids in a fight or while
  exploring. The host's body, Hit Points and weapon replace the Wizard's own. The
  empty body can be harmed. Breaking the gem, dispelling or a host's death sends
  each soul home if its body is alive and within 100 feet.
  [Contract](learnings/2026-12-22-magic-jar.md) ·
  [Coverage](engine-backend/srd/spell_matrix/rows/magic_jar.json).

- [ ] **MS-3 · Magic Jar icon (asset brief)** — Magic Jar borrows the
  `dominate_person` thumbnail. Paint `assets/sprites/abilities/icons/magic_jar.png`,
  256×256. A faceted violet gem held in a black iron claw, with a pale screaming
  face pressed against the inside. Hand-painted grimdark tabletop style, strong
  silhouette at 36 px, pure black background, no text, frame or glow. Then set
  `ICON` in `srd/spells_l4_l6/magic_jar.py` and the coverage row to `magic_jar`.

- [x] **MS-4 · TKT-36** — Sorcerer has a dedicated default appearance, four eight-direction poses and a HUD portrait. [Live review](docs/visual/ms4/sorcerer.png)

- [x] **MS-4 · TKT-35** — Bard has a dedicated default appearance, four eight-direction poses and a HUD portrait. [Live review](docs/visual/ms4/bard.png)

- [x] **MS-4 · TKT-34** — Monk has a dedicated default appearance, four eight-direction poses and a HUD portrait. [Live review](docs/visual/ms4/monk.png)

- [x] **MS-3 · TKT-112 · Wind Walk (22 December 2026)** — Druids turn
  themselves and willing companions into clouds for 8 hours. An all-cloud party
  covers overland routes at ten times walking speed. Clouds can hover, change
  form over a minute and land safely when the spell ends, unless they are too high.
  [Contract](learnings/2026-12-22-wind-walk.md) ·
  [Coverage](engine-backend/srd/spell_matrix/rows/wind_walk.json).

- [ ] **MS-3 · Wind Walk icon (asset brief)** — Wind Walk borrows the
  `gaseous_form` thumbnail. Paint `assets/sprites/abilities/icons/wind_walk.png`,
  256×256. Three pale cloud wisps with faint walking figures inside, streaming
  left to right over a dark ridge. Hand-painted grimdark tabletop style, strong
  silhouette at 36 px, pure black background, no text, frame or glow. Then set
  `ICON` in `srd/spells_l4_l6/wind_walk.py` and the coverage row to `wind_walk`.

- [x] **MS-3 · TKT-109** — Programmed Illusion saves the selected performance, trigger and each observer’s discovery. Combat offers Study while it plays and Dispel Magic against the image. [Evidence](docs/visual/l6-spells/programmed_illusion.png)

- [x] **MS-3 · TKT-108** — Planar Ally offers a paid Celestial escort for one local journey. [Evidence](docs/visual/l6-spells/planar_ally.png)

- [x] **MS-3 · TKT-111 · Wall of Ice (21 December 2026)** — Wizards can
  raise a wall, dome or globe and choose where each creature lands. Break a
  ground section to cross through frigid air. The map shows the ground
  footprint and the attack menu distinguishes stacked heights.
  [Grid decisions](learnings/2026-12-21-wall-of-ice.md) ·
  [Coverage](engine-backend/srd/spell_matrix/rows/wall_of_ice.json).

- [x] **MS-3 · TKT-115 · Level 5 spell closeout (21 December 2026)** — All 38
  level 5 spells are selected, cast and reloaded through ordinary play. Geas is
  now a 1-minute exploration cast with a command menu, and defying it costs 5d10
  Psychic damage. Contact Other Plane answers from adventure data, with patron,
  paid and Ritual modes and a real risk. Conjure Elemental and Arcane Hand ask
  for their options, and the coverage gate enforces zero gaps at level 5.
  [Root causes and limits](learnings/2026-12-21-level-5-spell-closeout.md) ·
  [Visual evidence](docs/visual/l5-spells/report.json).

- [x] **MS-3 · TKT-110 · Transport via Plants (21 December 2026)** — Druids
  open a one-minute path between trees. Each crossing costs 5 feet of movement.
  The whole party can leave Desecrated Row without claiming victory.
  [Contract](learnings/2026-12-21-transport-via-plants.md) ·
  [Coverage](engine-backend/srd/spell_matrix/rows/transport_via_plants.json).

- [x] **MS-3 · TKT-123 · Keyboard-only play and mouse parity (21 December 2026)** —
  A whole fight can be played without the pointer at all four camera yaws, with
  the same intents, targets, turn and costs as the mouse. Closing a combat dialog
  now returns focus to the map, and the keyboard cue no longer covers Initiative.
  [Root causes](learnings/2026-12-21-keyboard-arena-journey.md) ·
  [Visual evidence](docs/visual/keyboard/report.json).

- [x] **MS-3 · TKT-113 · Word of Recall (21 December 2026)** — Clerics can
  designate a sanctuary and return with up to five willing companions.
  Cross-location travel keeps the party together. Leaving a fight grants no victory.
  [Rules and scope](learnings/2026-12-21-word-of-recall.md) ·
  [Coverage and HUD evidence](engine-backend/srd/spell_matrix/rows/word_of_recall.json).

- [x] **MS-3 · TKT-114 · Level 4 spell closeout (21 December 2026)** — All 34
  level 4 spells are selected, cast and reloaded through ordinary play. Control
  Water now works in flooded fights and in exploration, higher slots reach extra
  creatures for Banishment, Charm Monster and Freedom of Movement, Giant Insect
  can be confirmed on open ground, and the
  coverage gate enforces zero gaps at level 4.
  [Root causes and limits](learnings/2026-12-21-level-4-spell-closeout.md) ·
  [Visual evidence](docs/visual/l4-spells/report.json).

- [x] **MS-3 · TKT-88 · Mislead (21 December 2026)** — A prepared caster can
  scout through the double. Attacking, dealing damage or casting ends the
  caster's invisibility while the double remains until Concentration ends.
  [Scope and regression notes](learnings/2026-12-21-mislead.md) ·
  [Coverage and visual evidence](engine-backend/srd/spell_matrix/rows/mislead.json).

- [x] **MS-3 · TKT-107 · Move Earth (21 December 2026)** — A prepared Druid,
  Sorcerer or Wizard can reshape earthen terrain on the shared 10-minute
  timeline, moving plants and structures while collapsing undermined unstable
  occluders and refreshing visibility immediately.
  [Scope and verification notes](learnings/2026-12-21-move-earth.md) ·
  [Coverage and visual evidence](engine-backend/srd/spell_matrix/rows/move_earth.json).

- [x] **MS-3 · TKT-129 · Live combat autosave controls (23 December 2026)** —
  Load game has a per-expedition autosave switch and separate Continue, resume
  saved fight and before-combat choices, with the backend's reasons for
  unavailable saves.
  [Contract](docs/live-combat-checkpoints.md) ·
  [Prompt and copy review](prompts/2026-12-23-live-recovery-ui.md).

- [x] **MS-3 · TKT-128 · Autosave preference and recovery options (21 December 2026)** —
  Campaign listings show the live-combat autosave preference and assessed restore
  choices. Resume requests reach the verified district and regional restore paths.
  The player interface follows in TKT-129.
  [Contract](docs/live-combat-checkpoints.md) ·
  [Regional replay fix](learnings/2026-12-21-live-recovery-api.md).

- [x] **MS-3 · L5 & L6 Spells Wrap-Up (21 December 2026)** — Integrated the 24
  `qa_passed` spell tickets from `swarm-wrapup-l6-9` (`TKT-79`–`87`, `89`–`95`,
  `97`–`104`, `106`), including all 18/18 Level 5 spells (with `TKT-88` above)
  and 9 wired Level 6 spells (with `TKT-107` above), icons, and repo-tracked
  Playwright evidence under `docs/visual/l5-spells/` and `docs/visual/l6-spells/`.
  MS-3 stands at **58/72 `qa_passed`** (`14` `ready` remaining).

Reconciled **2026-09-10** against the current working tree, delivery notes and capability generators. This replaces the chronological phase list with one dependency-aware backlog. R4's historical reconciliation is recorded in [the R4 audit](docs/r4-status-audit.md); current focused-release verification and retained limits are in [F6](docs/f6-release-evidence.md).

**Readiness update, 26 September 2026:** F1–F6 records bounded acceptance for both existing adventures with the declared Sorcerer/Draconic, Fighter/Champion, Cleric/Life and Rogue/Thief quartet. The release record preserves limitations and evidence scope; it does not certify arbitrary builds or cancel the broader backlog.

**Blackmarsh campaign work, 26 September 2026:** the user selected a staged build
beginning with Castle Blackmarsh and the Lanis lighthouse. The
[campaign integration record](docs/adventures/blackmarsh/PLAN.md) owns its tasks,
source coverage and evidence. Mixed-source intake and an anchored whole-setting
ledger are complete, followed by the [reviewed opening manuscript and contracts](docs/adventures/blackmarsh/OPENING.md)
(BM03: two independent quests, 83 text assets and 22 frozen expectations).
[BM05a](docs/adventures/blackmarsh/BM05A_VERIFICATION.md) now supplies strict v1
candidate types, semantic loading and a frozen generation/evaluation procedure.
BM04's [first trial](docs/adventures/blackmarsh/imports/v1/RESULTS.md) remains
retained with one valid candidate and four rejections. Revised generic guidance
produced [five passing independent imports](docs/adventures/blackmarsh/imports/v2/RESULTS.md):
110 mapped expectation cases, 30 rejected negative probes and a separate semantic
review. The original source, oracle, schema, validator and raw outputs are unchanged.
BM04's bounded adapted-manuscript authoring gate is complete; BM05b now adds
[deterministic backend runtime consumers](docs/adventures/blackmarsh/BM05B_RUNTIME.md)
for independent quests, atomic effects/rewards, scenes, checks, items, light and
combat. BM05b backend acceptance is complete; final root Verify passed with
**1,328 backend tests passed, 3 skipped**, plus all source/freeze, asset and frontend checks.
[BM06](docs/adventures/blackmarsh/BM06_PERSISTENCE.md) now adds a versioned campaign
owner and atomic disk persistence, site histories, restart-safe travel and whole
precombat recovery. BM06 backend acceptance is complete: fresh root Verify passed
**1,403 backend tests, 3 skipped**, including 75 new campaign/store tests, plus
source/freeze, asset and frontend checks. [BM07](docs/adventures/blackmarsh/BM07_PRESENTATION.md)
adds validated presentation manifests, visit/light-filtered maps and scene art,
all 19 opening asset bindings and reviewed illustrations in a development consumer.
It preserves BM06 save compatibility; BM08 subsequently adds normal player integration.
Final BM07 root Verify passed: **1,440 backend tests, 3 skipped**, including 37
new presentation checks, plus all source/freeze/assets/frontend checks. Shared
consumer visuals were inspected at desktop/narrow widths. The BM07 publication
handoff records its exact commit and hosted Verify result separately.
Broader source conversion and playable-route acceptance remain open.
BM04 [local verification](docs/adventures/blackmarsh/imports/v2/VERIFICATION.md)
passed with 1,241 backend tests and 3 skips at the BM04 checkpoint.
The BM04/BM05b publication gate passed before BM06: commit
`b5e138c3aa2ef2bd1b3076a08f80c45d3f1a2585`, hosted
[Verify](https://github.com/s-lund/tactical-engine/actions/runs/36243250440).
BM06 was then published as `652068a174862a22387817a6558e743e344dd349`, with
[hosted Verify passed](https://github.com/s-lund/tactical-engine/actions/runs/36246627389)
before BM07 began. That result does not certify the subsequent BM07 changes.
BM05a local root Verify passed: 1,241 backend tests passed, 3 skipped, with all
source/schema/freeze, asset/catalog and frontend checks passing. Published as
`dd15c96cf10db775b79b7a8c5057ee85dcf085c7`; hosted [Verify](https://github.com/s-lund/tactical-engine/actions/runs/36236205303)
passed for that exact revision, including the hosted browser/UI journeys.
**BM08 bounded player integration and local opening acceptance are complete:**
[journey evidence and retained limits](docs/adventures/blackmarsh/BM08_PLAYER_JOURNEYS.md).
The normal-created quartet completed peaceful full survey/supplies, earned level
two, and a separate fresh combat/partial route with actual spending and rest.
Real backend restarts preserved party resources, clock, outcomes and light fuel.
Terminal defeat/recovery was proved with a separate solo Cleric; the passive
quartet instead reached the already documented stable-survivor recovery limit.
Root Verify passed **1,475 backend tests, 3 skipped**, plus 842 image decodes,
source/freeze, inventory, TypeScript/lint and frontend assertions. Affected Mill
and Hollowbeck entry/save journeys passed, including Mill's first combat; these
are affected-path regressions, not a full F5 repeat. Picker/load/recovery, scene
art, four combat yaws and the log were visually inspected; 390×844 travel worked
without overflow. Final TypeScript and changed-file lint passed after the last UI
fixes. Published BM08 commit `f748e1babb886d56f65a1169eb735745c4b74787`
[passed hosted Verify](https://github.com/s-lund/tactical-engine/actions/runs/36259691542),
including browser journeys. [BM09 reconciliation](docs/adventures/blackmarsh/BM09_RECONCILIATION.md)
(27 September) checked these claims against `bbde172` and selected the Castle
Blackmarsh undercastle's first level as the next district, decomposed into
BM10–BM16. That work adds K2 multi-package campaign ownership, W1/W3/W6
lock/trap/device consumers and a K4 cross-district recommendation.
[BM10](docs/adventures/blackmarsh/BM10_VERIFICATION.md) then froze the undercastle
manuscript, contracts, a 120-asset reviewed catalog and 27 withheld expectations
from the user's grill answers ([hosted Verify passed](https://github.com/s-lund/tactical-engine/actions/runs/36299254361)
for `3c55c11`). [BM11](docs/adventures/blackmarsh/BM11_OWNERSHIP.md) made one
campaign own an ordered set of pinned packages, with explicit migrations for
existing autosaves and manual saves ([hosted Verify passed](https://github.com/s-lund/tactical-engine/actions/runs/36304613266)
for `6f2d575`). [BM12](docs/adventures/blackmarsh/BM12_CONSUMERS.md) added the
undercastle's backend consumers (traps, strongbox and noise fight, exact SRD
creatures with enemy spellcasting, Dax shop, temple potions, Accept defeat) and
froze candidate contract v2 with the BM13 procedure. The authorized
[revision-2 correction cycle](docs/adventures/blackmarsh/imports/undercastle-v2/RESULTS.md)
is retained; four imports validate and the fifth omits a required trap adaptation,
so that trial did not meet the all-five gate. The subsequent
[revision-3 cycle](docs/adventures/blackmarsh/imports/undercastle-v3/RESULTS.md)
passes all five unmodified imports, 360 frozen behavior checks and 75 isolated
negative probes, with sealed primary and fresh independent source reviews.
**BM13's bounded authoring/backend gate and BM14 presentation are complete:**
[delivery and verification](docs/adventures/blackmarsh/BM14_PRESENTATION.md) adds
eleven illustrations, town markers, entrance-only undercastle mapping, composed
package disclosure and an inspected development consumer. Root Verify passes
1,640 backend tests (three skips), 864 image decodes and eight browser checks;
`7c46eb7` [passed hosted Verify](https://github.com/s-lund/tactical-engine/actions/runs/36386910827).
**BM15 player integration is complete locally:** the unchanged run-01 import is
registered for players with reviewed bindings; a genuine BM08 level-2 quartet
joined, played the full route to earned level 3 through normal controls, survived
a true restart and a cross-district manual load; a fresh level-1 party used
Accept defeat ([journeys](docs/adventures/blackmarsh/BM15_PLAYER_JOURNEYS.md)).
`4bcc54f` [passed hosted Verify](https://github.com/s-lund/tactical-engine/actions/runs/36466252057)
on attempt 2 (attempt 1: shared potion browser case timed out).
[BM16 reconciliation](docs/adventures/blackmarsh/BM16_RECONCILIATION.md) selected
the undercastle's second level (levels 3→4). It is preceded by a versioned statue
correction with the first package upgrade migration (K2, BM17) and campaign
exploration healing (BM18); C5 follows. [BM17](docs/adventures/blackmarsh/BM17_UPGRADE.md)
shipped undercastle@3, a recorded study-side statue erratum under candidate
contract v4, and the `upgrade-district-v1` migration. Genuine BM15-engine saves
upgrade through Resume and Load game. [BM18](docs/adventures/blackmarsh/BM18_EXPLORATION_HEALING.md)
added Healing Word, Cure Wounds and Potion of Healing to district exploration (one
round each, real slot/potion spend, 1st-level slots only). [BM19](docs/adventures/blackmarsh/BM19_VERIFICATION.md)
froze the undercastle's second level (seven rooms, four fights, the exact SRD Wight
as its one new creature, a 7,000-XP full route to level 4) as authoring input;
its engine needs are recorded for BM20. BM19a delivers nine indexed environment
images; BM22 completed its Wight art prerequisite and composed presentation
bindings ([asset delivery](docs/adventures/blackmarsh/BM19A_ASSETS.md),
[brief](docs/adventures/blackmarsh/BM19_ASSET_BRIEF.md)). [BM20](docs/adventures/blackmarsh/BM20_CONSUMERS.md)
implemented those needs under [candidate contract v5](docs/adventure-candidates-v5.md):
exact Specter and Wight, persistent Hit Point maximum reduction (record schema 4),
Poisoned Darts, imported facts and descriptions, conditional rests, and a district
extending a joined district, proved with a hand-authored development fixture. It
also flags Life Drain as very lethal for BM21/BM23 balance review. [BM21](docs/adventures/blackmarsh/imports/undercastle-l2/RESULTS.md)
ran one fresh-context level-two import under a frozen procedure; its gate failed
on one field (an interior-discovery validator rule the packet never states), with
both reviews otherwise finding it faithful. It is retained unrepaired.
[Revision 2](docs/adventures/blackmarsh/imports/undercastle-l2-v2/RESULTS.md) added a guide
stating every enforced validator rule; its fresh import validates and both reviews
accept it, but 6 of 45 frozen route checks fail on driver assumptions copied from
the fixture. A recorded, user-approved [evaluator erratum](docs/adventures/blackmarsh/imports/undercastle-l2-v2-erratum/RESULTS.md)
corrected those assumptions and the unchanged raw output passed 45/45, so BM21's
bounded authoring/backend gate is complete. [BM22](docs/adventures/blackmarsh/BM22_PRESENTATION.md)
completed the lower-works development presentation: five Wight sheets and portrait,
seven-room discovery/light-filtered map, chapel art variant, once-only Thale arrival,
separate objective progress and Hit Point maximum-reduction display. Desktop,
four-yaw and local root checks pass. **BM23 player integration and earned
level-four journeys are complete locally:** [record](docs/adventures/blackmarsh/BM23_PLAYER_JOURNEYS.md).
The player registry now pins opening + undercastle@3 + the unchanged accepted
lower-works import. The user-authorized replay of the genuine BM08 quartet earned
2,775 XP each, confirmed four level-four choices, and ended with 499 gp and full
HP after real spending/rest. Two true restarts, a cross-district named load,
terminal loss/recovery, separate Accept defeat and affected legacy loads passed.
Local root Verify passed 1,827 tests (three skips), 894 image decodes and eight
browser cases; the authorized publication handoff records the exact pushed
commit and hosted Verify result separately. Life Drain
remains lethal and does not close X2. BM23 commit `b778f1a34c0ca0c9ad9e8fbf5fca601e60549278`
[passed hosted Verify](https://github.com/s-lund/tactical-engine/actions/runs/36973304155).
[BM24 reconciliation and C5 audit](docs/adventures/blackmarsh/BM24_RECONCILIATION.md)
is complete: BM17–BM23 exact-commit results, level-five gaps and a source-grounded
optional-arc outline are recorded. The user selected botanical dwellings **0814**,
the Champion/Draconic/Life/Thief quartet first, and a full route earning level
five. The [parallel delivery plan](docs/adventures/blackmarsh/PARALLEL_PLAN.md)
replaces the remaining linear schedule. **Ready together: BM25a mechanics
contracts, BM25b botanical design and BM25q acceptance preparation.** Reviewed
contracts then release independent level-five, district runtime, candidate and
asset tracks; all required consumers pass before player registration. Later arc
level bands are provisional; the campaign has no fixed final level or compulsory finale.
Broader I1/I3 source conversion remains pending.
**BM25–BM33 development update, 4 October 2026:** reviewed quartet foundations,
restoration, navigation and candidate-v7 validation have been integrated in
small verified revisions. The current [Fear/Rogue integration](docs/adventures/blackmarsh/BM29D_FEAR_ROGUE_INTEGRATION.md)
adds actual retained combat decisions, source-owned clocks and inspected controls;
its exact-commit whole Verify run passed. Actual v7 composition and runtime
dispatch now pass combined local verification (3,401 tests/three existing skips
and every remaining gate) and whole exact-commit hosted Verify37187129469.
The [successor source packet](docs/adventures/blackmarsh/BM30A_PROCEDURE_V3_FREEZE.md)
preserves the original sources and adds reviewed text/v7 authority. Its exact
packet CI and independent withheld-expectation review passed; five fresh
source-only imports are now scheduled with immutable raw preservation.
The [native Web integration](docs/adventures/blackmarsh/BM29_NATIVE_WEB_INTEGRATION.md)
and [object integration](docs/adventures/blackmarsh/BM29_OBJECT_ATTACK_INTEGRATION.md)
install actual ordinary-grid source/damage/aftermath and pending-round hooks with
inspected object presentation. GitHub Actions are disabled under the user's
explicit exhausted-minutes waiver; new revisions use complete local verification
and exact-commit push checks. Historical green CI results remain historical.
The [Candidate8 integration](docs/adventures/blackmarsh/BM26B_CANDIDATE_V8_INTEGRATION.md)
adds native validation, completed actions, actor/known-location predicates,
method-specific encounter claims, source-bound study and full-duration owned
light guards. Whole local verification passes3,599 tests/three existing skips,
all936 image decodes and every static/frontend/eight isolated browser gate.
The [additive geometry source](docs/adventures/blackmarsh/BOTANICAL_AUTHORING_V5.md)
records the approved cabinet body and genuine quiet approach/retention policy.
The [joined Aid/Revival integration](docs/adventures/blackmarsh/BM28_AID_REVIVIFY_INTEGRATION.md)
passes complete local verification: 4,059 backend tests/three existing skips,
all936 image decodes and every static/frontend/eight browser gate. Genuine paid
turns, Aid clocks and inspected consent/later-turn healing controls are joined.
Fireball and quiet-flight preparations still await combined integration.
Five preserved procedure-v3 imports failed their initial gates;
publishing their unchanged bytes does not admit a botanical adventure.
The [measured runtime](docs/adventures/blackmarsh/BM29E_MEASURED_RUNTIME_INTEGRATION.md)
joins paid Fly, actual height/body/volume/sight/contact consumers and typed own
Candidate8 declarations. Corrected210 focused checks and the complete local
3,959/three-skips/all936/eight-browser run pass; ordinary Fly/landing controls,
four desktop yaws, ultrawide and390px fallback were personally inspected.
Reviewed publication and combined-branch verification follow. Cabinet-top support,
actual quiet retained positions/approach, production spell/replay/save joins,
final source-only imports and G3–G5/BM33 remain open. Actions remain waived.
The [native Main runtime slice](docs/adventures/blackmarsh/BM29_NATIVE_MAIN_INTEGRATION.md)
now joins actual scene receipts, retained measured positions and bounded cabinet
support/egress primitives with current Aid/paid-spell dependencies. Its27-module
focus passes783 tests; combined normal-source verification passes4,278 tests,
three existing skips and all63 static/frontend/browser gates with7,029 unchanged
inputs. A paid Fly presentation regression was personally inspected. Actual top
actions, quiet movement/elapsed effects, quiet revival/replay, burning/Fireball,
botanical source admission and earned-player gates remain open.
The [quiet Revivify integration](docs/adventures/blackmarsh/BM28_QUIET_MAIN_INTEGRATION.md)
now joins checked original-owner consent/replay and per-round settlement with
that native/Aid runtime. Focus456 and combined4,309 tests/three skips/all63 gates
pass with7,038 unchanged inputs; Refuse/Accept controls were personally inspected
at three desktop sizes. Actual quiet movement/elapsed, combat custody, top-action,
burning/Fireball, source admission and earned-player gates remain open.
The [botanical v6 source-only release](docs/adventures/blackmarsh/BM30A_BOTANICAL_V6_RELEASE.md)
completes public/private freeze and installed authoring checks for five fresh
imports. No new candidate is admitted; all runtime and player gates remain open.
The [unchanged botanical v7 five-run set](docs/adventures/blackmarsh/imports/botanical-v7/RESULTS.md)
is rejected: four static/full-composition passes do not rescue run05's seven
forbidden HeroOperation mirrors. The originals and qualified source review are
retained; new guidance, a fresh freeze and five new initials remain required.
The [additive Guide8 clarification](docs/adventure-candidates/authoring-guide-candidate-v8-botanical-v8.md)
now explains separate owned endpoint HeroOperations under the unchanged no-mirror
rule. It changes no schema or gameplay. The [reviewed v8 packet](docs/adventures/blackmarsh/BM30A_BOTANICAL_V8_PACKET.md)
now preserves all40 prior Sources and adds only Guide8 as Source41. Independent
metadata preservation and installed source/contract/schema checks pass; actual
expectation freeze and the [v8 generation release](docs/adventures/blackmarsh/BM30A_BOTANICAL_V8_RELEASE.md)
are complete. The [five unchanged v8 initials](docs/adventures/blackmarsh/imports/botanical-v8/RESULTS.md)
are now evaluated and the all-five gate is rejected: schema passes, four static
and genuine full compositions pass, but run05 has six invalid uppercase language
IDs. Full semantic review is explicitly incomplete for all five. Originals are
preserved; no candidate is admitted and no further generation cycle has started.
The [current Support/Quiet integration](docs/adventures/blackmarsh/BM29_SUPPORT_CURRENT_MAIN_INTEGRATION.md)
joins actual cabinet-top action geometry, bounded adjacent egress and admitted
quiet Revivify touch. Its pre-integration immutable sources pass4,344 backend
tests/three existing skips/all55 default and8 browser gates; diagnostic Fly was
personally inspected at3 desktop sizes/four yaws. Fresh combined-tree verification
on25 October also passed4,344 backend tests/three existing skips/all55 gates,
with unchanged source/stage/environment pins. Native elapsed, cabinet-top Flight, normal quiet movement, foreign
Fog, measured Fireball, source admission and earned-player gates remain open.

The [9 November development checks](docs/adventures/blackmarsh/EXECUTION_LEDGER.md#9-november-measured-fireball-and-quiet-flight) cover paid quiet flight through save and reload, cabinet descent before departure, and Fireball preview, cancellation and casting through the browser. The measured room map uses server-provided destinations and playback. These checks cover disposable diagnostic campaigns. Botanical registration and earned-player acceptance are separate gates.

The [Blackmarsh BM33 release rehearsal](docs/adventures/blackmarsh/BM33_INTEGRATION_REHEARSAL.md)
registers the authored Botanical Dwellings packet in the normal player registry
on the integration branch. Earned level-five play covered paid Fear and Fly,
Fireball, Sorcerous Restoration, short and long rests, a named load after
restart, and recovery. K4, C5 and the affected legacy paths have scoped
player evidence. Publication uses the final candidate's exact hosted Verify result.
The December target reconciliation also checks the newer C4 and Wave D2
runtime. On 6 December 2026, District/Botanical measured combat added a
separate **Feather Fall** measured Reaction continuation (`game_c5_flight.py`,
`game_wave_d2.py`, `game_botanical_scene_runtime.py`) that pauses before
landing when an eligible reactor within measured 3D range/sight can cast
Feather Fall and settles cabinet/floor support, damage/Prone (or 0 damage / no
Prone on Use), measured floor Web entry/contact, and exact `ForcedFallEvent`
provenance together on Use and Skip while keeping quiet exploration synchronous.
District/Botanical combat also added separate owner-verified arena summon
custody (`game_district_summons.py`, `game_botanical_scene_elapsed.py`,
`adventure/botanical_runtime_bodies.py`, `adventure/district_combat.py`,
`adventure/botanical_arena.py`, `game_deployment.py`, `game_initiative.py`,
`game_measured_playback.py`) for `Find Familiar` / Druid `Wild Companion`,
`Unseen Servant`, and `Find Steed`: summons stay outside durable
`State.party.units`, use measured tile clearance and 3D body heights (5 ft for
familiar/servant, 10 ft for Large 2×2 steed), never claim object-top support,
integrate cleanly with Initiative (`Find Steed` shares its owner's Initiative
immediately after their turn), retire cleanly before scene/aftermath capture
while preserving durable `familiar_state` and `steed_state` for next-combat
re-spawning, and replay cleanly through manual combat saves without a save
schema bump. Verified locally with `tests/test_district_feather_fall_and_summons.py`
and related botanical/district/Wave D2/C5/manual-save backend suites,
`scripts/verify.py --without-backend`, and an isolated Playwright visual
playtest on ports `3086`/`8086` (5 inspected PNGs across Feather Fall modal,
safe landing on floor Web, and simultaneous Owl + Unseen Servant + 2×2
Celestial Steed in the Botanical room at yaw 0 and yaw 1, 0 console/page/HTTP
errors; hosted CI not triggered). See
[learnings/2026-12-06-district-feather-fall-and-summon-custody.md](learnings/2026-12-06-district-feather-fall-and-summon-custody.md).
The approved authored route leaves five-run source-only acceptance and I1–I4
unproven, and the existing X2 Life Drain balance concern remains open.
The [source and balance follow-up](docs/adventures/blackmarsh/BM33_IMPORT_BALANCE_FOLLOWUP.md)
adds clearer Lower Works fight warnings and Long Rest guidance after measuring
Life Drain pressure with the earned level-three quartet. Local root static and
eight browser checks passed. Ordinary browser play verified the warnings and a
paid Long Rest that restored the reduced maxima. Broader encounter/roster
balance stays under X2.

**Botanical v11 source-only acceptance (5 December 2026) — REJECTED.** Sealed
primary and fresh independent semantic reviews plus live backend route suites
(full core 15,000 XP / 360 gp, earned L5, Annex 900 XP / 40 gp, Annex decline,
alternatives, save/reload/restart, Herbarium interrupted-combat recovery, and
Glasshouse passive defeat/`accept_defeat` across `botanical-authored-v1` and all
five frozen initials) and isolated normal-UI Playwright verification on `run-02`
(13 checkpoints across 1440×900 and 1920×1080, 12 screenshots inspected) rejected
the all-five admission gate. All five initials share an unconditional
`claim_reward(reward.bmb.safe_access)` defect that blocks repair-after-detour and
detour-after-repair (`reward_already_claimed`, reproduced live in the normal UI
on `run-02`), alongside run-specific defects in `run-01`, `run-03`, `run-04`, and
`run-05`. All five frozen pairs remain intact without repair; the published
authored package (`botanical-authored-v1`) remains the campaign baseline pending
a fresh v12 public preflight and five-run cycle. I2's unseen Markdown and I4's
raw PDF proving cases follow separately.
[Trial results](docs/adventures/blackmarsh/imports/botanical-v11/RESULTS.md) ·
[Reconciliation & v12 gaps](docs/adventures/blackmarsh/imports/botanical-v11/RECONCILIATION.md)

**Botanical v12 source-only acceptance (25 December 2026) — REJECTED (1/5 PASS; `run-03` first end-to-end untouched source-only pass).**
Implemented all seven locked v12 public preflight clarifications and
`scripts/audit_blackmarsh_botanical.py` checks (`14/14` passed across all five
fresh isolated subagent runs `run-01`–`run-05`, `0` forbidden reads/tools/writes,
byte-identical retention in `retention.json`, historical `botanical-v1`–`v11`
untouched). Sealed primary (`SHA-256: 36aae6a2ae4ab4e846fc1ce5ff4b4fec175dc9edfbeeeaa85cbd940b97b9a2a9`)
and fresh read-only independent (`SHA-256: 2e33610f856eca13f2873dbd45013781cf39e6f564aa52b2d64ab3e306aa5baf`,
`176` reads, `0` forbidden accesses) semantic reviews converged 100% on `run-03`
PASS and `run-01`/`02`/`04`/`05` REJECT. Untouched **`run-03`** passed strict
Candidate8 CLI, 3-package composition, 14/14 audit, strict `validate_presentation(..., require_complete=True)`,
all 5 live backend route suites on the preserved BM23 accepted checkpoint with
zero shims (`6,525 XP` core / `+360 gp`, earned L5, `6,750 XP` Annex `peaceful` /
`+40 gp`, `detour_after_repair`, `repair_after_detour`, restarts, interrupted
combat `409`, passive defeat `400`/restore), and 13/13 isolated normal-UI
Playwright checkpoints (`:8042`/`:3042`, `1440×900`, `1920×1080`, `1280×720`, all
13 PNGs inspected, `0` errors). The all-five gate failed because `run-01`, `run-02`,
`run-04`, and `run-05` set `visibility: revealed_interior` on the Giant Spider
portrait request (failing `validate_presentation` and live `resume_campaign` with
`400: presentation_portrait_visibility`), plus `run-04` Ilvaren re-talk lockout
(`400: quest_transition_rejected` reproduced live), `run-05` vacuous cross-room
`retained_web` in `loc.bmb.apron.rest.requires`, static cabinet-noise confirmation
in `run-02`/`04`/`05`, and unlit resolved Herbarium scenes in `run-01`/`02`/`05`.
All five raw pairs remain untouched and `botanical-authored-v1` stays the
campaign baseline pending a fresh v13 cycle.
[Trial results](docs/adventures/blackmarsh/imports/botanical-v12/RESULTS.md) ·
[Reconciliation & v13 gaps](docs/adventures/blackmarsh/imports/botanical-v12/RECONCILIATION.md) ·
[Learnings](learnings/2026-12-25-botanical-v12-acceptance.md) ·
[Prompt](prompts/2026-12-25-botanical-v12-acceptance.md)

**Botanical Dwellings (`0814`, `blackmarsh_botanical@1`) polish (10 December 2026):**
Added presentation-only supplemental `1536×1024` scene paintings for `loc.bmb.fork`
(unrepaired + repaired-span variants) and `loc.bmb.east_walk`, bound
`asset.bmb.background.annex` onto the `loc.bmb.annex` map node while preserving
hidden disclosure, generated and wired 8-direction `2048×256` `downed` pose sheets
for `giant_spider_natural` and `awakened_tree_natural`, and added a campaign-scoped
**Temple of Thor** clerical supply service (`adventure/district_temple_supply.py`,
`300 gp` for personal `0 lb` `diamond_300gp`, non-resellable at Wenna Dax,
CAS-persisted, zero save-schema bump and byte-identical `blackmarsh_botanical@1`
fingerprint `a64b7a1ce379db96cc5fa578c1a5598beb7e11b08018a5bd85c9820ae50e40f4`).
Reconciled the stale `BM25–BM33` status table in
[docs/adventures/blackmarsh/PLAN.md](docs/adventures/blackmarsh/PLAN.md), fixed
playtest-caught defects (dark measured-room quiet `Revivify` `unlit_cells` guard,
stale `Room map` state after noise-triggered combat, campaign API timeout omissions,
and Herbarium measured-turn latency), and verified locally with targeted backend
pytest suites, `scripts/verify.py --without-backend`, and isolated Playwright
Chromium playtests (ports `3089`/`8089`, all captured PNGs visually inspected across
Temple diamond purchase, Fork/East Walk/Annex thumbnails at `1440×900` & `1366×768`,
loud cabinet-smashing Herbarium route + downed spider, 4-yaw Glasshouse & Root Court
combat + downed tree, live `Revivify` + restart persistence, and non-quartet L4→5
hero entry; hosted GitHub Actions CI not triggered per pre-2027-01-01 policy; v12
`I3` five-run source-only gate and X2 encounter balance remain open). See
[learnings/2026-12-10-blackmarsh-botanical-polish.md](learnings/2026-12-10-blackmarsh-botanical-polish.md)
and [prompts/2026-12-10-blackmarsh-botanical-polish.md](prompts/2026-12-10-blackmarsh-botanical-polish.md).

**Blackmarsh — Rangers & Disputed Borders (L5–7, Slice 1 + Slice 2) & Atacyl's Legacy (L5–8, Slice 1: `0918` + `1214`) full non-asset integration & live playtest (11 December 2026):**
Completed all remaining non-asset engineering, normal-campaign integration, X2 balance proof, and isolated live Playwright playtesting on `master` without modifying any frozen files, bumping past `CURRENT_SCHEMA = 13`, downscaling SRD 5.2 creatures, or editing `assets_index.json`:
- **Live combat turn-loop & district service wiring (Borders):** Wired exact SRD 5.2 `Troll` / `Troll Limb` **Regeneration** (+15/+5 HP start-of-turn, Acid/Fire suppression, 0-HP survival while still hostile-targetable) and **Loathsome Limbs** (Bloodied + 15+ Slashing → spawns `Troll Limb` + Exhaustion until next HP regain), plus `Ochre Jelly` / `Black Pudding` **Split** (Bloodied or Lightning/Slashing reaction spawning two half-HP smaller oozes on parent Initiative), **Corrosive Form** (1d8 Acid melee recoil, nonmagical ammo destruction, cumulative -1 weapon hit penalty destroyed at -5), **Dissolving Pseudopod** (-1 nonmagical armor AC destroyed at AC 10), and `Mending` repair directly into `game.py`, `game_monsters.py`, `game_initiative.py`, `combat.py`, `srd/abilities.py`, `adventure/district_combat.py`, and `adventure/district_w4.py` (`tests/test_borders_live_combat_traits.py`). Connected faction-tagged vendor pricing in `adventure/district_services.py` to `k1_factions.faction_price_multiplier(...)` (preserving untagged Dax/Temple prices) and non-authored wilderness campsite rests in `adventure/district_w4.py` to `k3_travel.resolve_wilderness_rest(...)` honoring SRD 5.2 `Tiny Hut`, `Rope Trick`, `Alarm`, `Goodberry`, and `Create Food and Water` (`tests/test_borders_services_and_camp_rest.py`).
- **Normal Blackmarsh campaign registration & painted-CRPG visualizer UI (Borders + Legacy):** Registered `blackmarsh_borders_slice1`, `blackmarsh_borders_slice2`, and `blackmarsh_legacy_slice1` via `campaign_packages.optional_arc_packages()` (preserving the exact frozen `registered_districts()` list), backed by SQLite sidecar `ArcStore` + bidirectional Schema-13 `State9` sync + live 3D arena launch/settle/concede/withdraw/retreat (`campaign_arcs.py`, `campaign_api.py`, `campaign_player.py`, `campaign_manual_saves.py`, `session_runtime.py`, `tests/test_campaign_regional_arcs.py`), mounting context-aware `loc.bm.temple` & `loc.bmu.gate` hub hooks cleanly into Castle Blackmarsh. Built dumb painted-CRPG campaign workspaces (`map-visualizer/components/RegionalArcPanels.tsx`, `CampaignHUD.tsx`, `app/page.tsx`) rendering all 8 Borders + 6 Legacy scenes and 5 Borders + 3 Legacy portraits with Borders K1 standings/witness reports, K3 travel/clocks/signals, wilderness rest, `0309` corrosion/`Mending`, `0107` 3-stage skirmishes, and Legacy `0918` sun-shutters, `1214` Coven parley/Marsh-Ward Charm, Temple scrolls/restoration, and Bluff Overlook retreat (originally using documented synced stand-ins before the dedicated monster sprite packages below landed).
- **Borders X2 quantitative balance proof:** Built deterministic seeded combat harness `engine-backend/adventure/borders_balance.py` (13,200 trials across 4 L5–L7 party compositions including no-Fire/Acid and no-Cleric builds, `tests/test_borders_x2_balance.py`, [docs/adventures/blackmarsh/borders/X2_BALANCE_REVIEW.md](docs/adventures/blackmarsh/borders/X2_BALANCE_REVIEW.md)) verifying staged `0702` Trolls (torches/oil/Alchemist's Fire counterplay), `0309` Ochre Jelly Split & Black Pudding gear-corrosion mitigation (`Mending`/ranged/magical weapons), and `0107` 3-stage skirmishes without downscaling SRD 5.2 stats.
- **Local verification & isolated live Playwright playtest:** `218/218` targeted post-fix backend tests across 22 suites (including Borders, Legacy, Regional Arcs, live combat traits, faction pricing/camp rest, X2 balance, Schema-13 persistence, manual saves, BM23, BM33 Botanical, C5 L4–L6 spells, Hollowbeck, and Drowned Mill), `scripts/verify.py --without-backend` PASS (`1,402/1,402` image decodes, `17/17` freezes / `127` files, `15/15` frontend tests, strict TypeScript, 0-warning ESLint, reviewed text assets, invariants), and isolated Playwright playtests on ports `8096`/`3096` with disposable `ENGINE_DATA_DIR` covering `?check=darkheart_wraith` HUD hover-card portrait, full earned L5 Borders Slice 1 → live 3D Troll combat → Slice 2 (`0309`/`0107`/`1316`) → true restart + manual-save branch reload, and full earned L5 Atacyl's Legacy (`loc.bm.temple` → `1214` Coven → `0918` sun-shutters & live Gatehouse/Darkheart Sanctum combat with Coven Marsh-Ward → Bluff Overlook retreat → Ilvaren Rumor 13 refutation → true restart + manual-save branch reload), with all 20 captured PNGs (`1440×900` & `1280×720`) visually inspected (`overflowX = 0`, 0 console/HTTP/health errors; hosted CI not triggered per pre-2027-01-01 policy). See [learnings/2026-12-11-blackmarsh-borders-legacy-integration.md](learnings/2026-12-11-blackmarsh-borders-legacy-integration.md).
- **All four Blackmarsh L5+ combatant sprite packages completed & visually verified (11 December 2026):** Completed and integrated `ochre_jelly` (Large 2×2, height 164), `black_pudding` (Large 2×2, height 180), `wraith` (Medium 1×1, height 210), and `coven_warlock` (Elder Maren Vael, Medium 1×1, height 210) — all 16 `2048×256` RGBA binary-alpha pose sheets (`idle`/`attack`/`defend`/`hit`, 128 frames) + 4 `384×512` 3:4 HUD portraits synced via `assets_index.json` (`719` keys) & `scripts/sync_assets.py --write`, wired into `UnitKind`, `SPECIAL_DEMOS` (`?check=ochre_jelly|black_pudding|wraith|coven_warlock`), and live Borders/Legacy campaign spawns (`creatures_borders.py`, `creatures_legacy.py`, `campaign_arcs.py`, replacing temporary stand-ins). Verified via Check A (`check_sheet.py` + contact sheets & `1_SW`/`7_SE` frames), live isolated Playwright Check B (4 isometric camera yaws + 3 combat poses on `:8099`/`:3099`) and Check C (3:4 HUD portrait inspection card, `naturalWidth=384, naturalHeight=512`, 0 broken images / 0 console / 0 HTTP errors, all PNGs inspected via `read_file`), `scripts/verify.py --without-backend` (`1,438/1,438` image decodes, `132` demo aliases, `17/17` freezes), and targeted backend suites. See [prompts/2026-12-11-blackmarsh-l5-four-combatant-sprites.md](prompts/2026-12-11-blackmarsh-l5-four-combatant-sprites.md) and [learnings/2026-12-11-blackmarsh-four-combatant-sprites.md](learnings/2026-12-11-blackmarsh-four-combatant-sprites.md).
- **Remaining open follow-ups:** Deferred **Atacyl's Legacy Slice 2** deeper Undercastle (`0913` ciphered tally vault hook planted only); full 300+ file backend pytest sweep not re-run after this 4-sprite commit (43/43 targeted backend tests + full non-backend `scripts/verify.py --without-backend` passed); hosted GitHub Actions CI remains paused until 2027-01-01 (`[skip ci]` commits).
See [docs/adventures/blackmarsh/borders/PLAN.md](docs/adventures/blackmarsh/borders/PLAN.md#10-current-status-snapshot-11-december-2026-done-vs-missing) and [docs/adventures/blackmarsh/legacy/PLAN.md](docs/adventures/blackmarsh/legacy/PLAN.md#7-current-status-snapshot-11-december-2026-done-vs-missing).

**Blackmarsh — Raven Pressure & Resistance (L6–10, Slice 1 + Slice 2) merged onto `master` (12 December 2026):**
Completed backend combat wiring, Schema-13 K1/K3 & normal-campaign integration, X2 quantitative balance proof, painted-CRPG visualizer workspace, native Huge `3×3` `hydra` 4-pose sprites, all `9/9` bespoke Raven HUD/dialogue portraits, and all `19/19` bespoke scene/variant/map paintings without bumping past `CURRENT_SCHEMA = 13` or downscaling SRD 5.2 stats:
- **Live SRD 5.2 Hydra, Fire Gear & Commander trait wiring (`engine-backend/`):** Wired unmodified CR 8 Huge (`3×3`, `10 ft` reach) `Hydra` (p. 297: **Multiple Heads** `25+` turn dmg head severance, **+2 heads / +20 HP** turn-start regrowth suppressed strictly by Fire since previous turn, death at `0 HP` or `0` living heads, **Reactive Heads** extra OAs), `Alchemist's Fire` (p. 94) + `Burning` (p. 178) + `Flask of Oil` (pp. 98–99, `+5 Fire`) Extra Attack replacements + `Extinguish Flames`, `Parry`, Orc `Relentless Endurance` (p. 86), `Pack Tactics`, and `Warchief's Roar`, plus multi-cell `occupied_cells` targeting/OA reach & AI chase (`srd/creatures_raven.py`, `srd/abilities.py`, `srd/effects.py`, `srd/opportunity.py`, `game.py`, `game_monsters.py`, `game_initiative.py`, `game_status.py`, `combat.py`, `ai.py`, `tests/test_creatures_raven.py`, `tests/test_raven_live_combat_traits.py`).
- **Normal campaign integration, Schema-13 & painted UI (`campaign_arcs.py`, `map-visualizer/`):** Registered `faction.bm.raven` & `faction.bm.ostrobards` (keeping `faction.bm.greywood_court` strictly separate), `BLACKMARSH_RAVEN_KNOWLEDGE` (`rumor.bm.12` true, `rumor.bm.13` untouched), `clock.bmr.hydra_drive`, coastal/hill travel legs, bounded large-force stages (`1911`/`2207`/`1807`), `blackmarsh_raven_slice1`, and `blackmarsh_raven_slice2`, reconciling Wessex Fire supplies seamlessly through `StoredArcRecord.raven_shared_consumables` into `GameSession.consumable_stock`, plus `RavenArcWorkspace` in `RegionalArcPanels.tsx` and `?check=hydra` demo placement (`tests/test_raven_integrated_api_and_combat.py`, `tests/test_campaign_regional_arcs.py`).
- **Raven X2 balance, bespoke scenes/portraits & Playwright visual QA:** `12,800` seeded Monte Carlo trials across 4 L6–L10 builds including non-Fire-caster parties (`engine-backend/adventure/raven_balance.py`, `tests/test_raven_x2_balance.py`, [docs/adventures/blackmarsh/raven/X2_BALANCE_REVIEW.md](docs/adventures/blackmarsh/raven/X2_BALANCE_REVIEW.md)). Built & synced `hydra` `2048×256` 4-pose sheets (`void_seeds.json` clean), **`autarch_elana`**, **`kinkaris`**, **`king_suduk`**, and **`orc_warrior`** `4×8` `2048×256` pose sheets + portraits (all 5 missing Blackmarsh Raven/Vasan combatant packages completed & live-Playwright Check B/C verified 13–14 Dec 2026), all **9/9** `384×512` Raven HUD/dialogue portraits (`bedewald_atheling`, `rinisar_anothil`, `hydra`, `bateater_elder`, `kinkaris`, `king_suduk`, `shaman_gmung`, `tarn`, `autarch_elana`), and all **19/19** `1536×1024` bespoke Raven maps, scenes, and state variants (`raven_region_map`, `raven_hq_map`, `rinisar_camp_split`/`_cleared`, `hydra_cave_cleared`/`_sealed`, `1602`–`1807` locations). **Still missing:** individual browser click-through checks of the 4 continuity variant scenes. See [docs/adventures/blackmarsh/raven/PLAN.md](docs/adventures/blackmarsh/raven/PLAN.md#7-current-status-snapshot-12-december-2026-done-vs-missing), [INTEGRATION_HANDOFF.md](docs/adventures/blackmarsh/raven/INTEGRATION_HANDOFF.md#4-phase-2-sequential-integration-completion-snapshot-11-dec-2026), [prompts/2026-12-13-blackmarsh-missing-sprites.md](prompts/2026-12-13-blackmarsh-missing-sprites.md), and [learnings/2026-12-11-blackmarsh-raven-integration.md](learnings/2026-12-11-blackmarsh-raven-integration.md).

**Blackmarsh — Vasan Succession & Coastal Conflict (L6–10, Slice 1 + Slice 2) merged onto `master` (13 December 2026):**
Merged `feat/blackmarsh-vasan` (`6ac4203c`) onto `master` (`09b7687b`) and completed Phase 2 sequential integration — live SRD 5.2 / X1 combat traits, Schema-13 K1/K3 registration, normal-campaign `VasanArcWorkspace`, `0913` Castle Blackmarsh Harbor signet-ring hook, X2 balance proof, `3/3` core combatant sprite packages (`giant_crab`, `vasan_berserker`, `vasan_huscarl`), all `8/8` leader HUD portraits, all `10/10` scenes/coast-map paintings, and live isolated Playwright visual QA without bumping past `CURRENT_SCHEMA = 13` or downscaling SRD 5.2 stats:
- **Live SRD 5.2 & X1 combat trait wiring (`engine-backend/`):** Registered `VASAN_BY_ID` in `srd/creatures_legacy.py::block_for_any` and wired exact SRD 5.2 `Giant Crab` / `Reef Crab Matriarch` **Claw Grapple** (p. 347, `srd/grapple.py` 2-claw cap, escape DC 11/14), `Berserker` / `Egil` **Bloodied Frenzy** (p. 260, live Advantage on attack rolls in `combat.py` and saving throws in `srd/saves.py`), `Warrior Infantry` **Pack Tactics** (pp. 333–334), Vasan **Parry** reactions (`resolve_vasan_parry`), formal **Honor Holmgang** `<= 25%` HP non-lethal yield (`surrender_trigger = "holmgang_yield"`), and King Ragnar's drunken-stupor vs rallied-signet state (`game.py`, `game_monsters.py`, `srd/creatures_vasan.py`, `tests/test_vasan_live_combat_traits.py`, `tests/test_creatures_vasan.py`).
- **Normal campaign integration, Schema-13 & painted UI (`campaign_arcs_vasan.py`, `map-visualizer/`):** Mounted `blackmarsh_vasan_slice1` & `blackmarsh_vasan_slice2` in `campaign_packages.optional_arc_packages()` and `campaign_arcs.py`, folded `faction.bm.vasans`, `BLACKMARSH_VASAN_KNOWLEDGE` (`rumor.bm.08` true), `VASAN_WITNESS_REPORTS`, `BLACKMARSH_VASAN_CLOCKS` (`clock.bm.1406.sunrise_raid`, `clock.bm.2704.daretop_succession`, both `hook_triggered`), and coastal charter `BLACKMARSH_VASAN_LEGS` into shared `k1_factions.py` / `k3_travel.py`, mounted the additive `0913` jeweler signet-ring hook onto real `loc.bm.harbor`, wired Tavis's `1515` Mannann restoration (`40 gp`) + class-legal scroll stock (`Lesser Restoration`/`Daylight`/`Revivify`), and built `VasanArcWorkspace` & `VasanSuccessionCard` in `RegionalArcPanels.tsx` / `CampaignHUD.tsx` supporting all four persisted Thingstead endings (`ragnar_retained`, `yngvar_ascendant`, `daretop_accord`, `contested_standoff`) (`tests/test_vasan_campaign_integration.py`, `tests/test_campaign_regional_arcs.py`).
- **Vasan X2 balance, bespoke art packages & live Playwright QA:** `8,800` seeded Monte Carlo trials across 4 L6–L10 party builds (`engine-backend/adventure/vasan_balance.py`, `tests/test_vasan_x2_balance.py`, [docs/adventures/blackmarsh/vasan/X2_BALANCE_REVIEW.md](docs/adventures/blackmarsh/vasan/X2_BALANCE_REVIEW.md)), `82/82` SHA-256-approved reviewed text assets (`content/text/blackmarsh_vasan_slice1.yaml` + `slice2.yaml`). Built, indexed (`assets_index.json`, `784` keys), synced (`scripts/sync_assets.py --write`), and wired into `UnitKind` / `SPECIAL_DEMOS` (`?check=giant_crab|vasan_berserker|vasan_huscarl`) / live campaign spawns: `giant_crab`, `vasan_berserker`, and `vasan_huscarl` (`4×8` `2048×256` binary-alpha pose sheets + `384×512` portraits), all **8/8** Vasan leader `384×512` portraits (including medieval bareheaded redo of `chief_bjarni_portrait.png`), and all **10/10** Vasan scenes & nautical coast map. Live isolated Playwright QA (`scripts/qa_vasan_live.py`, ports `3093`/`8093`, disposable `ENGINE_DATA_DIR`) verified Check B (`4` yaws × `4` poses for `giant_crab`, `vasan_berserker`, `vasan_huscarl`), Check C (native 3:4 portraits in Initiative HUD for all 3 combatants + all 8 leaders in exploration scenes), full Slice 1 (`2411` → `2706` live 3D crab arena → `2707` omens & K3 clock → `1515` Tavis restoration/scrolls → `2015` live 3D berserker + 4 huscarls battle → `1406` anchorage at `1440×900` & `1280×720`) and Slice 2 (`0913` harbor signet inquiry/haggle/redeem → `2505` Taldane sober Ragnar → `2704` Daretop live 3D Hamdir holmgang + accord → `2509` Gamla → Thingstead Daretop Accord settlement) with `0` console/HTTP/broken-image errors and every screenshot visually inspected via `read_file`. **Still missing:** none for Vasan artwork — **`reef_crab_matriarch`** (Large `2×2`, `--target-height 190`) was completed on 13 December 2026 (`4×8` `2048×256` pose sheets + `384×512` portrait, synced in `assets_index.json` (`798` keys), wired into `UnitKind` / `?check=reef_crab_matriarch` / `VASAN_STANDIN_KINDS`, and live-Playwright Check B/C verified with `0` errors). See [docs/adventures/blackmarsh/vasan/PLAN.md](docs/adventures/blackmarsh/vasan/PLAN.md#7-current-status-snapshot-13-december-2026-done-vs-missing), [INTEGRATION_HANDOFF.md](docs/adventures/blackmarsh/vasan/INTEGRATION_HANDOFF.md#5-phase-2-sequential-integration-completion-snapshot-13-december-2026), [prompts/2026-12-12-blackmarsh-vasan-combatant-sprites.md](prompts/2026-12-12-blackmarsh-vasan-combatant-sprites.md), [prompts/2026-12-13-blackmarsh-missing-sprites.md](prompts/2026-12-13-blackmarsh-missing-sprites.md), and [learnings/2026-12-12-blackmarsh-vasan-integration.md](learnings/2026-12-12-blackmarsh-vasan-integration.md).

**Missing Art Wave M1–M6 Sequential Integration & Live Visual QA completed on `master` (18 December 2026):**
Integrated all six parallel model art packages (`14ad6f6b`, `43e5da81`, `a82b9326`, `5ce32e5b`, `8ac57ba5`, `794fef0c`) cleanly into `assets_index.json` (**824 → 905** indexed entries), synced `map-visualizer/public/assets/` and `map-visualizer/lib/generated-assets.ts` (`1,810/1,810` image decodes PASS), promoted Model 6's 15 staged W4 painted spell icons (`alarm`..`zone_of_truth`, bumped `?v=2`) and removed `staged_m6/`, and wired all runtime references without modifying any frozen files (`17/17` freeze checks PASS):
- **8 new `UnitKind` combatant sprite packages (34 `2048×256` pose sheets, `check_sheet.py` 34/34 PASS) + `?check=` demos (`151` demo aliases):** Smoking Bay bosses **`giant_sea_serpent`**, **`crystalline_skeleton`**, **`azure_king`**, and **`sapphire_enchantress`** (4 poses + portraits, replacing stand-ins in `SMOKING_BAY_STANDIN_KINDS`); SRD 5.2 summons **`otherworldly_steed`** (`Find Steed`, pp. 130–131) and **`draconic_spirit`** (`Summon Dragon`, pp. 166–167), plus `Animate Dead` Zombie (`p. 108`) wired to native `zombie`; player classes **`dwarf_paladin`** (`CLASS_KIND["paladin"]`) and **`woodland_druid`** (`CLASS_KIND["druid"]`) with 5 poses (`idle`/`attack`/`defend`/`hit`/`downed`) + portraits automatically discovered in Character Creator (`appearance_options()`).
- **Smoking Bay & Blackmarsh scenes/portraits (M2):** Wired `smoking_bay_chart-v1.png`, all 5 remaining Smoking Bay scene plates (`0913`, `1107`, `1816`, `2618`, `2714`), 5 Smoking Bay NPC portraits (`thil_cowled`, `king_neptar`, `lord_travvarn`, `archon_devers` added to `2618`, `smoking_bay_mermaid`), dedicated `river_bandit_portrait.png`, and Blackmarsh Opening/Undercastle portraits (`tavin.png`, `bera.png`, `sefton.png`).
- **Projectiles, HUD icons, items & documents (M6):** Wired `fireball` (`1024×256`), `lightning_bolt` (`1024×256`), `arrow` (`2048×256`), and `crossbow_bolt` (`2048×256`, dynamically resolved via freeze-safe `weapon_projectile_asset(unit)` in `models.py`/`game.py`/`game_c5_rogue.py`/`game_wave_c.py`/`game_authored_object_attack.py` without editing frozen `srd/equipment.py`, `srd/sheets.py`, or `srd/monsters.py`), 7 new ability icons (`shield`, `metamagic_seeking`, `metamagic_subtle`, `alchemists_fire`, `oil_flask`, `grapple`, `stabilize`), 15 promoted W4 painted icons, 9 adventure item icons, and 6 document page plates (`burial_ledger_page.png` etc.).
- **Local verification & isolated live Playwright QA:** `scripts/verify.py --without-backend` PASS (`1,810/1,810` decodes, `17/17` freezes, `15/15` frontend tests incl. updated `assets.test.ts`, strict TypeScript, 0-warning ESLint, invariants), `228+` targeted backend pytest assertions PASS (incl. new `tests/test_m1_m6_asset_wiring.py`), and isolated Playwright QA on `:3095`/`:8095` verifying Check B (4 camera yaws × all poses for all 8 new `UnitKind`s), Check C (3:4 portraits in Party Bar, Initiative Bar, and right-click `river_bandit` inspect card), Character Creator auto-selection for `Dwarf Paladin` & `Woodland Druid`, live HUD spell drawer icons, 56/56 + 15/15 browser HTTP 200 decodes, and Smoking Bay Slice 1 & 2 scenes/portraits/`1280×720` + live 3D `1112` Giant Sea Serpent & `2714` Crystalline Skeleton combats with `0` console/HTTP/broken-image/overflow errors (all PNGs visually inspected via `read_file`). See [learnings/2026-12-18-m1-m6-missing-assets-integration.md](learnings/2026-12-18-m1-m6-missing-assets-integration.md).

**R6 Engine & Test Restructuring (Gate + Waves 5–11) completed locally (18–19 December 2026):**
Completed all five post-gate restructuring tracks (`SUB-1`–`SUB-5`, `TKT-1`–`TKT-25`) on top of the verified `campaign_safety` gate (`a56d53ea`) without modifying unreleased frozen paths or breaking Schema-13 / v1 read-only compatibility ([final results & timings](docs/restructuring/results.md), [H2 runtime benchmark](docs/restructuring/benchmark.md#8-h2b-post-cutover-runtime-results--comparison-vs-h1-tickettkt-3), [combat boundaries & residual override inventory](docs/restructuring/combat-boundaries.md#5-complete-residual-override-inventory-post-c5b-51-multi-class-methods), [save compatibility & rollback contract](docs/restructuring/save-compatibility.md)):
- **Runtime hashing (`H2`):** Added `engine-backend/adventure/program_identity.py` separating verified immutable `Program` pinning (`ProgramStorageGuard`) from uncached mutable work/factory graphs (`mutable_graph_digest`), delivering `2.91×–3.52×` (`harbor-temple`), `3.17×` (`regional`), and `1.49×` (`measured`) warm-median speedups with identical state and RNG digests.
- **Regional arc adapters (`A1`–`A4`):** Unified all five Blackmarsh regional arcs (`Borders`, `Legacy`, `Raven`, `Vasan`, `Smoking Bay`) behind `campaign_arc_contract.py` + `campaign_arcs_*.py` (`campaign_arcs.py`: `3,390 → 1,705` lines) and exposed additive backend-owned `ArcOptionView.launch_intent` (`ArcLaunchIntentSpec`).
- **Combat & standalone world modularization (`C1`–`C5`, `W1`):** Recorded 8 deterministic C1 golden traces (`tests/combat_trace.py`), extracted `adventure/world_projection.py` (`world.py`: `3,731 → 2,833`), and decomposed `game.py` (`5,626 → 4,466`) across `game_action_dispatch.py` (all 5 outer `apply` overrides retired onto `INTERCEPTOR_HOOKS`), `game_targeting.py`, `game_visibility.py`, `game_movement.py`, `game_damage.py`, `game_reactions.py`, `game_turn_effects.py`, `game_initiative.py`, and `game_ability_dispatch.py` (116 explicit catalog-backed C5 IDs migrated; 51-method `GameSession.__mro__` residual inventory published).
- **Visualizer cleanup (`V1`–`V3`):** Added deterministic OpenAPI/Pydantic-to-TypeScript generator `scripts/export_api_types.py` emitting LF-pinned `map-visualizer/lib/generated-api.ts` with drift enforcement in `scripts/verify.py`, migrated `lib/{types,campaign,api}.ts` onto generated wire types, split `RegionalArcPanels.tsx` (`2,104 → 22` lines) into `components/regions/` consuming backend `launch_intent`, and extracted `lib/arena-selection.ts` + `app/hooks/` wired cleanly into `app/page.tsx` (`1,607 → 1,293` lines) while closing the `StartupCredits` reload-restore race.
- **Final local verification (`ticket/TKT-25`, `engine_fingerprint = 77489056d967...`):** Full `scripts/verify.py --workers 16` **PASS** (`6,283` passed, exact `3` historical Windows POSIX-only skips, `0` failed across `348` backend files / `+479` tests vs `BASE` `19d20985`, `0` dropped test defs; `1,439.0s` / `23m 59s` total wall, `-35.2%` vs `BASE`; `17/17` freezes / `127` files, `1,810/1,810` asset decodes, `151` demo aliases & `59` named cases, strict `tsc`, `0`-warning ESLint, `18/18` frontend assertion suites, OpenAPI parity, invariants), `--tier quick` **PASS** (`120/120` in `7.4s`), `8/8` C1 golden traces **PASS**, `22/22` immutable baseline SQLite fixtures verified before/after disposable legacy→v2 migration, `_write_region` fault-injection restart parity, and `export_to_legacy_v1_layout` rollback drills, and isolated `--scope browser` **8/8 PASS** (`395.5s`, all `23/23` PNGs visually inspected via `read_file`). **Retained limits:** full non-browser wall (`23m 59s`) remains above the aspirational `10–15 min` budget due to single-file measured-scene suites (`test_bm29_quiet_movement.py` `1,413.9s`, `test_bm28_support_flight.py` `1,055.9s`); hosted GitHub Actions CI not triggered per pre-2027-01-01 policy (`[skip ci]` local commits only).

Blackmarsh manual-save follow-up adds **Menu → Save game**, player-entered names,
immutable checkpoints and separate expedition branches on load, including live
combat and pending decisions. See the [implementation and verification record](prompts/2026-09-26-blackmarsh-manual-saves.md).
Combat replay pins the engine version; autosaves still use precombat recovery.
Published as `bbde172`; [hosted Verify passed](https://github.com/s-lund/tactical-engine/actions/runs/36268823670).

**Roadmap maintenance:** each Blackmarsh implementation milestone must update
the affected W/I/X/K/C/E items here as well as the campaign plan, recording the
shipped slice, verification and remaining scope. Campaign task completion does
not close an entire root item unless its broader acceptance is satisfied.

Every previous checkbox is accounted for in the [item audit](docs/plan-audit-2026-09-08.md). The [original plan](docs/plan-history-2026-09-08.md) preserves historical detail, prompts and evidence. Its dates, test totals, spawns and superseded limitations are not current acceptance claims. Do not execute the archive as a second backlog.

## Current game and engine

- [x] Vendor-neutral agent tooling: canonical `.agents/skills/`, `.agents/rules/`, and `config/mcp.json`; thin generated client adapters replace duplicated skills. See [agent tooling](docs/agent-tooling.md).

| Area | Implemented baseline | Remaining boundary |
| --- | --- | --- |
| Engine/client | Python/FastAPI owns rules/state; React Three Fiber renders backend state and sends intents; REST, individual Initiative, grid routing, attack LOS, playback/cancellation, shared tactical sight and discovery stops | Side turns in diagnostic fixtures only; arbitrary elevation/flight and live push remain later work |
| Combat | Action/Bonus Action/Reaction resources, automatic Opportunity Attacks, optional decisions, exact healing allocation, death saves/stabilization, Grapple/drag/escape, typed defenses, mastery primitives, cover, Fog Cloud/Entangle | Full class/rule coverage and additional area spell consumers; see the E delivery ledger for bounds |
| Characters | Creator, stored characters/named parties, portable individual XP, sequential advancement through character level 12 across all 12 SRD classes & 9 species, spell selection/preparation, ASI/feats, personal gear/stashes, playable Spell Scrolls (casting, Wizard transcription, scribing) | Levels 13–20, Level 7–9 spells, non-core subclasses and Epic Boon feats remain later C5 scope |
| Recent classes | All 12 SRD 5.2 classes (L1–L12): Fighter/Champion, Rogue/Thief, Bard/Lore, Cleric/Life, Sorcerer/Draconic (all 10 Metamagic incl. Subtle Spell), Paladin/Devotion, Ranger/Hunter, Wizard/Evoker, Barbarian/Berserker, Druid/Land (incl. Wolf/Rat/Black Bear Wild Shape), Monk/Open Hand, and Warlock/Fiend; all 9 SRD species traits & innate spells; mastery creator/advancement/rest choices; Alert, Magic Initiate (Cleric/Druid/Wizard, Origin+L4 repeatable), Skilled/Grappler/Savage Attacker; 139/139 eligible L0–L2, 42/42 L3, and all 103 L4–L6 SRD 5.2 spells; all ten feats below level 19; full W4 exploration/Blackmarsh district utility & authored NPC/guard reactions | Levels 13–20, Level 7–9 spells, non-core subclasses, Epic Boon feats, and future district-specific reactions; three L4–L6 spell limits ([Blackmarsh districts, icons, two combat Actions](docs/c5-l4-l6-spell-matrix.md#remaining-limitations), `TKT-145`..`TKT-147`); see C1/C2/C5 audits |
| Persistence/rest | Party continuity, spent resources, legacy checkpoint journaling/branching, authored rests, all-down stable-party recovery UX (`Accept defeat…` precombat rewind + all-down `Menu → Load game`) for Drowned Mill and Hollowbeck; BM06 atomic campaign owner/site histories, BM08 restart/recovery, named Blackmarsh exploration/combat saves with branch-on-load, campaign-scoped Blackmarsh `Accept defeat`; opt-in Blackmarsh combat autosaves that resume or rewind a fight after a restart ([contract](docs/live-combat-checkpoints.md)) | Combat autosaves are off by default and resume only on the same engine build; general multi-package/engine replay migrations remain open |
| Adventures | Drowned Mill/Hollowbeck deterministic fixture runtimes and accepted R3 journeys; BM08/BM15/BM23/BM33 Blackmarsh opening, two undercastle levels, and Botanical Dwellings (`0814`, `blackmarsh_botanical@1`), with four exact package pins, Temple of Thor `Revivify` diamond supply, and earned play through level five | General source import (v13 `I3` five-run gate after v12 1/5 pass on `run-03`), broader fixture migration, X2 encounter balance, and later campaign districts |
| Presentation | Directional billboards/portraits, ground textures, camera rotation, status icons, location backgrounds, P4 creator-to-art; BM07 package maps/scene art and BM08 visually inspected normal campaign controls with visited/light-filtered disclosure | Documented pose/art stand-ins and additional spell VFX |
| Quality | Unified verification/CI configuration, isolated browser QA, seeded fixtures, asset generation/decoding, capability/import inventories | Bounded tests/smoke do not prove whole journeys; hosted CI needs evidence for the actual revision |

The nine recent status spells are implemented in bounded form: Protection from Poison, Blindness/Deafness, Ensnaring Strike, Mirror Image, Charm Person, Color Spray, Invisibility, See Invisibility and Sleep. Sleep sphere/Color Spray cone previews already work. Do not schedule them again as wholly missing.

C2 is closed (**5 December 2026**): all **135/135** eligible L0–L2 SRD 5.2 spells across the ten C2 classes have live backend consumers, painted HUD icons/VFX, class/subclass/Magic Initiate/fighting-style access, and verified tests (`0` missing, `0` disabled, `0` defects, `0` stubs). See [the contract](docs/c2-combat-spells.md), [spell inventory](docs/c2-spell-inventory.md) and [exhaustive 135-spell audit](docs/c2-spell-audit.md); remaining Blackmarsh district W4 extensions and future authored NPC reactions stay tracked under W4.

Use [CAPABILITIES.md](CAPABILITIES.md), the [level-four delivery ledger](docs/level-four-work.md), and code/tests together. Disabled combat catalog rows do not prove passive creator/skill features are absent. Both generated inventories distinguish passive/context features; importing an unspecified context still requires review. Older prose claiming portable XP is absent or advancement stops at level 3 is superseded by current code. Generated-document corrections belong to R4.

### Current sandbox

- Flat 15×15 with the Fighter/Wizard/Cleric/Wood Elf Rogue demo quartet. Named loadouts are fixtures, not restrictions on saved-character choices. Default opposition includes the six-goblin warband and three skeletons; the single non-attacking skeleton entry is historical.
- `?check=wight` is an art diagnostic: exact existing BM20 Wight beside the mage, five held poses and matching inspect bust. BM23 registers BM21's accepted lower-works import and BM22's companion for normal campaigns; the development preview remains available separately.
- Backend movement uses eight directions, equal orthogonal/diagonal enter cost 1 and Difficult Terrain cost 2. Grapple dragging and explicit climbing legs add their costs. Mill B2 has authored three-foot ledges; Hollowbeck M4 has a no-floor shaft. The default sandbox remains flat.
- Rogue/Thief adds Steady Aim, Fast Hands item/interaction cost choices and Climb Speed on authored legs; current authored jumps are adjacent five-foot standing hops. Mill/Hollowbeck include declared pocket/lock/trap opportunities. Equipment salvage remains separate. Lore skill choices, optional Inspiration/Cutting Words and Life's Preserve Life allocation are implemented; see [delivery scope and evidence](docs/c1-rogue-bard-cleric.md).
- Backend supplies a 3×3 deployment phase before every normal combat. Default attacking-from-south uses tiles (6..8, 12..14); existing encounter/approach inputs still apply. Select, place/swap and confirm without spending combat resources. Diagnostic fixtures can skip setup.
- Formation confirmation rolls individual Initiative. Players order tied heroes; identical monsters share rolls but act individually. Backend turn order/round/active actor drive the HUD and sequential enemy playback. Surprise requires explicit encounter data. See [E1 delivery](docs/initiative-work.md).
- REST remains the contract: /game/init for debug/demo setup; /game/start, /game/state, /game/action, character/meta/save and party routes. Frontend presentation does not create game authority.
- Cover mechanics use explicit obstacle/terrain declarations, including half-cover grain sacks. Normal combat shares hero sight, remembers discovered terrain, hides unseen enemies and stops movement on discovery while preserving unused movement. Purple/blue tints alone imply no rule; adventure map knowledge remains separate.
- Startup Credits still quote NOTICE. Explore labels/log headings remain backend-authored, and combat uses compact common controls with expandable Actions / Abilities / Spells panels and direct owned weapon-set switches. Live Sandbox, Hollowbeck, Blackmarsh district, and Regional Arc fights now use archetype-driven `"tactical"` enemy AI (`ai_tactical.py`: hazard-aware routing, Dash, Disengage/kiting/cover, Goblin Nimble Escape Disengage/Hide, Dodge when bottlenecked, Concentration-breaker scoring, and friendly-fire-aware AoE), while legacy `"chase"` / `"hold_and_shoot"` / `"stay_in_water"` policies remain intact where pinned; an engine capability is still not by itself proof of AI use for every niche spell.
- Preserve locked billboard pivot/nudge, world-XZ overlays, backend hover/picking lists, portrait mappings and action-bar behavior in [AGENTS.md](AGENTS.md). Some poses/art still use documented fallbacks.

## Order and dependencies

Default priority order: **R → E → C → W → I → X/K**. **P** is an independent presentation/accessibility branch after its listed prerequisites; **T** is later transport work. Sections are priorities, not barriers requiring every item to finish before any later work starts.

**Focused milestone: F1–F6 below** records bounded readiness for this quartet, with the explicit limits in [F6](docs/f6-release-evidence.md). The broader R/C/W/P backlog and existing dependencies remain; this milestone does not certify arbitrary builds or complete classes.

```mermaid
flowchart TD
    R["R: reliability and current-game journeys"] --> E["E: shared combat primitives"]
    E --> C["C: character and combat spell completion"]
    R --> W["W: executable adventure data"]
    W --> I["I: Markdown proof, then PDF"]
    I --> X["X: other-ruleset adaptation"]
    I --> K["K: persistent region/campaign"]
    R --> P["P: controls and presentation"]
    R --> T["T: optional live transport"]
```

Item dependencies below are authoritative. R3 certifies current supported behavior before broad mechanics expansion. E items unblock only their consumers. World utility spells need W1–W3 and their relevant combat primitives; unrelated class features do not wait for the importer. C4 is the final class acceptance gate after W4's required story features; C3 form expansion does not block the other nine classes. Import can prove sources using current capabilities without every class/spell being finished. Campaign work does not require conversion when its sources already use supported rules. Art, keyboard controls and deployment do not require a strategic map.

## F — Focused readiness: four classes, two existing adventures

User-selected scope, **16 September 2026**: one saved party containing a **Sorcerer → Draconic Sorcery, Fighter → Champion, Cleric → Life Domain and Rogue → Thief**, playing **Drowned Mill and Hollowbeck**. Subclasses arrive through legal advancement, not at level one. Both adventures have historical supported-route acceptance; this milestone establishes current-revision readiness for this exact composition, including its no-Wizard item access.

Target the existing L1–L4 progression boundary. Prove fresh level-one entry to each adventure and continuity into the other adventure with earned levels/resources. Do not force either story to award level four: test any progression not earned in the journeys separately and label that evidence. This is a bounded playable-party milestone, not a claim that every spell, build or source rule is complete.

### Existing foundation to preserve

| Party member | Delivered foundation | Relevant unfinished work |
| --- | --- | --- |
| Fighter / Champion | Second Wind, Action Surge, Tactical Mind and Champion features with saved progression/recovery evidence ([record](docs/c1-fighter.md)) | Shared eligible feat/weapon choices and integrated party acceptance |
| Rogue / Thief | Expertise, Cunning Action, directional Sneak Attack, Steady Aim, Fast Hands, languages and authored climb/jump/lock/trap/pocket opportunities ([record](docs/c1-rogue-bard-cleric.md)) | Adventure item access and integrated use; broader traversal only if included in the supported contract |
| Cleric / Life | Divine Order, Divine Spark, Turn Undead, Disciple of Life, Preserve Life and domain access ([record](docs/c1-rogue-bard-cleric.md)) | Missing offered spells, authored utility uses and integrated preparation/recovery |
| Sorcerer / Draconic | Innate Sorcery, Font of Magic, Draconic Resilience and nine Metamagic consumers ([record](docs/c1-sorcerer-paladin-ranger.md)) | Subtle remains deferred; Command and Alter Self have subclass access metadata but lack usable consumers; remaining offered spells and integrated acceptance |

### Readiness checklist

- [x] **F1 — Publish the supported party/build contract.** Delivered 16 September: [bounded build contract and access audit](docs/focused-party-readiness.md), [exact creator/L2–L4 choices](docs/focused-party-builds.json), and backend contract tests. Covers ancestry/background, skills/tools, equipment, spells, Metamagic, feats, existing creator/level-up/recommendation/runtime disclosures and off-list grants. Explicit limits include Human traits, L4 Cleric's presentation-only fourth cantrip, Magic Initiate and Subtle; the initially missing Draconic grants were completed in F3. Preserves saved choices, directional Sneak Attack, authored traversal and checkpoint boundaries. This publishes the reproducible party; F2 reward access and F3 spell paths are now delivered, while F5 journeys are now recorded separately; F6 consolidates the release evidence and retained limits. **Feeds:** C1/C2/C4.
- [x] **F2 — Make adventure rewards usable without a Wizard.** Delivered 16 September: [rules-grounded bearer contract, reward audit and evidence](docs/f2-adventure-rewards.md). Any class may bear the party wand; exploration controls choose one bearer. Existing 1–3-charge and eligible Thief Fast Hands resolvers retain one authoritative stock. Acquisition, transfer, spending, dawn recovery/destruction, disk save/reload and next-adventure persistence are covered by 19 feature tests and an isolated normal-HUD regression. Repeat rewards preserve an existing wand and its charges; destruction permits a newly earned replacement. Fast Hands details now name the Bonus Action correctly. General hand occupancy/draw-stow remains F4/W7; seeded checks do not certify F5 journeys. **Feeds:** W5/W7, C1/C4.
- [x] **F3 — Close the quartet's required class/spell paths.** Delivered 16 September: [contracts, per-option boundaries and evidence](docs/f3-class-spell-paths.md). Command implements all five next-turn instructions, L2/Twinned targets, saves and cancellation. Alter Self implements natural Unarmed Strikes, aquatic movement on explicitly authored swimming tiles, descriptive appearance presets and slot-free form changes under one concentration lifetime. F1 saved-build tests cover all 30 direct casts plus Shield, Life healing/allocation, Fighter recovery and Thief item costs. Normal HUD regression covers both new spells and no-spend cancellation. Appearance reactions, broader underwater/story utility, full hand inventory and Thaumaturgy story effects remain explicit F4/W4/W7 boundaries; no F5 journey or exhaustive C2/C4 claim. **Depends on:** F1 and relevant C1/C2/E primitives.
- [x] **F4 — Resolve adventure-facing limitations for the supported routes.** Delivered 16 September: [owned-light contract, source audit and evidence](docs/f4-adventure-limitations.md). Restores the quartet's omitted starting packs; exposes their existing light supplies and an explicit once-only kit for older unsupplied heroes. Held torches, lamps and hooded lanterns have fuel, ignition/extinguishing, hood controls, checkpoint/party persistence and backend tactical illumination; a lit off-hand torch can use the Attack action. Dark rooms disclose limited sight; the tavern's authored fire can kindle held fuel. Destructible hanging lanterns remain independent. Mill's declared raw Strength check replaces generic Athletics; `injured_shoulder` is narrative only and `noise_penalty` remains explicitly inert. Untrained armor is prevented by the equipment interface; full draw/stow, armor timing, generic fire/detection/spell utility and broader traversal remain deferred. Seeded feature/UI evidence does not certify F5 journeys. **Feeds:** W3/W4/W7.
- [x] **F5 — Complete normal-UI journeys with this exact quartet.** Delivered 25 September: [route matrix, exclusions, fixes and balance assessment](docs/f5-journeys.md), [checkpoint/resource ledger](docs/f5-journey-evidence.json). Both independently fresh adventure orders completed; earned alternate endings and real backend restarts verified. Seven regression tests cover discovered boundary failures; root verification and eight browser checks passed. Remaining all-down stable-party recovery ergonomics and broader overflow/feature permutations are explicitly recorded; no balance or rewards changed. Original acceptance scope: Create/save the party and complete both adventures with ordinary combat, earned XP, available rests and actual resources; no enemy removal, forced victories or resource grants as journey evidence. Cover Mill water/obstacle alternatives, surrender or peaceful resolution and Kessel combat/aftermath; Hollowbeck clue alternatives, bribe/rescue, Vale combat and bargain/partial endings, plus defeat/checkpoint recovery and clock failure. Alternate endings may branch from earned checkpoints with provenance recorded. Exercise class features at their earned levels, Thieves' Tools, loot/overflow/equip/switch and wand access. Compare HP, slots, points/uses, charges, inventory/equipment, currency, flags, quests, XP and choices through save/reload and backend-restart checkpoint recovery. Prove both adventure orders and distinguish fresh-party runs from progressed-party continuation. Assess encounter difficulty, rest pressure, Hollowbeck's deadline and when subclasses actually become available; report problems before changing balance or rewards. **Depends on:** F1–F4; extends R3/C4/W7 rather than reusing their older acceptance as proof.
- [x] **F6 — Record release evidence and remaining limits.** Delivered 26 September: [release evidence, defect disposition and retained limits](docs/f6-release-evidence.md). The F5 runtime and exact-build journey ledger are unchanged; the ledger reproduces byte-for-byte from both raw exports. Reconciles readiness and the four implemented Draconic grants, preserves the explicitly deferred stable-party recovery flow and other F1–F5 boundaries, and records fresh root/browser verification and inspected presentation. Hosted CI exposed panel-resize races in the wand and W7 target-click checks; both QA harnesses now wait for stable canvas bounds and rendered zoom before clicking, with resource and salvage assertions unchanged. Exact-commit hosted Verify is reported in the push handoff; the older baseline run is identified separately. Seeded/level-four checks remain supplemental to F5 journeys. **Depends on:** F5, R4 and relevant P1 checks.

**Exit:** this quartet can be created, advanced within the supported boundary, used to finish both adventures through the supported routes, recover from checkpoints and carry its earned resources/rewards into the other adventure. Every offered choice in the declared supported build set has a working path; retained limitations are visible and recorded. F1's configuration contract, F2 reward access, F3 bounded spell paths and F4 adventure-facing limitations are delivered; F5 normal-UI journeys are delivered with the limits in docs/f5-journeys.md; F6 consolidates the release evidence and retained limits.

**Outside this immediate gate:** completing the other six classes, expanded Druid forms, every eligible spell/feat, general flight/falling, source-only Markdown/PDF import, generic campaign ownership/travel, a strategic map and live server push. Those backlog items remain open. Standalone adventure continuity does not claim persistent shared-world consequences. Full four-class rules completion still requires the applicable C1/C2/W4/W7 work and C4 acceptance beyond this bounded milestone.

## R — Reliability and acceptance of the existing game

Resource ownership fixes, type/lint repairs, isolated QA, seeded fixtures, asset synchronization and verification tooling are already implemented. Maintain them rather than rebuilding them.

R1–R3 acceptance is complete for existing supported behavior; see the [R3 matrix](docs/r3-acceptance.md) and [reliability ledger](docs/reliability-work.md) for delivered code and actual normal-UI routes. Independent tab sessions and checkpoint recovery after a backend restart are the accepted contract. Refresh retains a live session. Future mechanics and every changed revision still require the relevant acceptance and R4 verification.

- [x] **R1 — Complete session/action safety.** Existing action locking and saved-party revision checks are a partial foundation. Audit all mutation routes; define ownership so another tab cannot silently replace a game. Complete state/session revisions and playback acknowledgment behavior where needed. Verify stale requests, duplicate clicks/settlements, delayed responses and refresh during playback. Reuse existing playback IDs/guards. **Depends on:** existing isolated QA.
- [x] **R2 — Complete save resilience.** Accepted bounded contract completed 9 September: damaged/unsupported saves remain visible and preserved without hiding valid checkpoints; existing atomic/journal, version, identity and library-reference checks retained. Normal UI checkpoint recovery after a backend restart and complete resource comparisons passed. This does not promise live combat durability or automatic repair of ambiguous old quest-reward states. See the reliability ledger. **Depends on:** existing persistence; coordinate ownership with R1.
- [x] **R3 — Certify complete supported player journeys.** Accepted 9 September; [criterion-by-criterion evidence](docs/r3-acceptance.md). Creator → saved party → adventure → normal UI combat → exploration → save/reload; compare HP, slots/uses, inventory, flags, XP and progression. Both adventures' success, alternatives and failure/endings: Mill dialogue/water/obstacles/surrender/aftermath; Hollowbeck clues/clock/prisoners/bribes/level transitions. All scenarios, roster sizes 1–4, creator backtracking/class changes/scores/Expertise/disabled reasons; movement legality, allies/multi-tile obstacles, Dash/cancel, enemy turns, inspect/target cancel, hit/miss, multi-target confirmation, Guidance, depleted resources, competing consumable users, Hide/Search, Dodge/Disengage, Opportunity Attacks and Wild Shape. Acceptance distinguishes normal routes from focused fixtures and does not certify every build/outcome combination. **Depends on:** R1/R2 for final resilience acceptance. Direct enemy removal proves aftermath only.
- [x] **R4 — Keep status and verification evidence truthful (10 September audit).** Reconcile generated capability prose in its generator, stale contributor summaries and passive-feature status with code. Preserve implemented/context-disabled/presentation-only distinctions. Run root verification and relevant isolated browser checks for implementation changes; retain hosted CI evidence for the actual pushed revision. **Depends on:** none. [Audit and evidence](docs/r4-status-audit.md) complete this reconciliation; verification remains required for every later change.
- [x] **R5 — Targeted module separation.** Demo setup and playback transport/queue serialization are already extracted. Identify remaining ability resolution, lifecycle coupling, UI orchestration and story hooks in game.py, page.tsx and world.py. Extract boundaries needed by consumers with regression equivalence; no broad rewrite or repeat extraction of game_playback.py. **Depends on:** relevant R3 baseline; work alongside E/W consumers.

- [x] **R6 — Restructure testing and the engine.** Repair test selection, protect campaign progress and replay compatibility, then extract regional, combat and client responsibilities in stages. See the [execution plan](docs/restructuring/PLAN.md), [parallel task queue](docs/restructuring/tasks.yaml) and [coordinator prompt](prompts/2026-12-14-restructuring.md).
  - [x] Repair the four Recheck-3 persistence failures and add regression coverage. [Verification evidence](docs/restructuring/campaign-safety-checkpoint.md) is ready for independent review. The campaign safety gate remains closed.
  - [x] Address the three Recheck-4 failures in campaign and regional state validation. Cover contradictory active values, lost witness evidence and erased initialization markers. [Local checks](docs/restructuring/campaign-safety-checkpoint.md) still require independent review before Wave 5.

Exit evidence: normal-UI routes with recorded state comparisons, transition/fault regressions and inspected PNGs for visible changes. Existing smoke remains useful but insufficient.

Historical 9 September R3 increment: saved four-hero party completed Mill via Kessel combat, carried resources/gear into Hollowbeck, paid the pen bribe, rescued four prisoners and completed Vale combat plus settlement. Solo defeat/reload and several persistence fixes were recorded. R3 was open at that checkpoint; the later [final matrix](docs/r3-acceptance.md) closes supported-behavior acceptance and explicitly distinguishes pre-Initiative from post-Initiative routes.

Post-Initiative R increment: a saved Fighter/Cleric duo completed Mill via the
counterweight chain, normal bandit combat/surrender and ledger resolution; a
saved Fighter/Cleric/Rogue trio exercised Hollowbeck's clue gate and normal combat
defeat. Complete resource and world comparisons passed through UI save/load;
completed Mill also recovered after a real backend restart. Added creator
backtracking/edited-score/Expertise checks, removed the spent wheel-key action,
corrected healing-die/capped-healing logs and wipe-versus-clock failure text, and
added Initiative resume to root browser verification. See the reliability ledger
for historical artifacts and the subsequently completed R3 matrix. Hosted verification was
connected: [Verify passed for `5b548ea`](https://github.com/s-lund/tactical-engine/actions/runs/34393958149)
on 9 September after fixing a POSIX QA port probe and two nondeterministic test
setups. R3 was later accepted; subsequent engine changes require affected checks.
R4 remains an ongoing evidence requirement; focused-release evidence is in [F6](docs/f6-release-evidence.md), with the original reconciliation in the R4 audit.

## E — Shared engine primitives before dependent abilities

Read the pinned PDF and existing contracts before implementation. Normal combat uses the tested E1 lifecycle; side-turn adaptations remain only in diagnostic fixtures that skip formation.

- [x] **E1 — Individual Initiative and turn lifecycle.** Delivered 9 September at the user's requested priority: backend active-combatant authority, fixed Initiative order/shared identical-monster rolls, player tie chooser, explicit surprise/condition modifiers, individual resource/Reaction refresh, source/target effect hooks and sequential enemy playback. Adventure clocks/equipment guards migrated. Full verification: 734 backend tests plus frontend/repository checks; inspected Playwright tie and turn HUD, normal resume and camera checks. Alert remains C1; Champion consumers and death saves subsequently shipped with E2/E3. Diagnostic side-turn fixtures are explicit. See [contract and evidence](docs/initiative-work.md). **Original dependency:** R1–R3; supported R3 journeys were subsequently accepted.
- [x] **E2 — Required conditions and zero-HP lifecycle.** Delivered 10 September: source-owned Grapple/escape/release/drag, size/free-hand/incapacitation restrictions, condition immunities, death saves, stabilization, massive damage and natural recovery. All-down parties continue while recovery remains possible; healing retains Prone and unrelated unconscious effects. **Exploration adaptation (30 September 2026, player decision):** Prone ends only by spending movement (Rules Glossary → Prone, `rules/SRD_CC_v5.2.pdf`), and exploration has no movement economy. A conscious hero with Speed above 0 therefore stands in every committed district exploration state, after legacy exploration time, when combat ends and at arena entry. That covers both district campaigns and the legacy `WorldSession`. Speed-0 conditions and continued unconsciousness keep Prone, and older saves are normalized lazily. See [learnings](learnings/2026-09-30-prone-after-recovery.md).
- [x] **E3 — Damage defenses and Weapon Mastery.** Delivered typed resistance/immunity/vulnerability across weapon/spell damage, temporary-HP Concentration handling, all eight mastery primitives, creator training choices, Cleave/Push/Topple decisions and Champion critical movement/Initiative. Additional weapon catalog consumers, advancement/rest replacement and legacy training choices remain C1.
- [x] **E4 — Optional interrupts and allocations.** Delivered backend-owned indefinite Use/Skip decisions, exact Lay On Hands allocation, refresh recovery, queued continuation and stale-choice/path validation. Skip spends nothing; Opportunity Attacks remain automatic.
  - **BM23 affected E2/E4 journeys:** actual death saves and potion revival in the Wight fight, persisted Life Drain through restart/load/advancement, and separate terminal-loss plus all-down Accept defeat recovery. These reuse existing consumers; [evidence](docs/adventures/blackmarsh/BM23_PLAYER_JOURNEYS.md) does not certify broader rule coverage.
- [x] **E5 — Cover mechanics.** Delivered half/three-quarters/total cover for attacks, DEX saves and direct targeting; explicit authored terrain cover and half-cover grain sacks. Cover degrees do not stack; Sacred Flame retains its exception.
- [x] **E6 — General areas with matching VFX.** Delivered source-owned persistent fields, independent overlap/lifetimes, entry/exit visibility/terrain updates, Concentration cleanup and refresh reconstruction. Fog Cloud and Entangle are playable through preview/confirm/cancel with dedicated icons, mist and ground vines; checked on 8×8/15×15 at all four yaws. Additional spell shapes/consumers remain C2 and later progression.
- [x] **E7 — Terrain routing, tactical visibility and discovery interrupts.** Delivered shared hero sight, remembered terrain, hidden enemy filtering and discovery stops retaining unused movement. Authored water remains Difficult Terrain; Mill B2 climbing uses its stated three-foot ledges, and Hollowbeck M4 blocks ground movement into its shaft while allowing its Specter. General flight, falling, arbitrary heights and lighting await consuming contracts.

E2–E7 use the five player-approved adaptations. [Delivery contract and local evidence](docs/combat-engine-work.md) record the exact limits and checks. R3's earlier supported journeys remain historical acceptance; focused E checks do not recertify whole adventures after these changes or certify C1–C4 class journeys. Hosted CI is reported against the exact pushed commit separately from local verification.

Known deviation: Sneak Attack retains a user-locked facing/flank sandbox trigger (engine-backend/srd/sneak.py), not complete canonical Rogue behavior. Resolve that existing lock before changing the adaptation; do not silently change it as cleanup. Account for Hide's LOS-based eligibility and remaining grid/side-turn adaptations when their relevant slice changes.

## C — Finish accepted ten-class characters and combat spells

Scope: **Fighter, Wizard, Cleric, Rogue, Bard, Sorcerer, Paladin, Druid, Ranger, Barbarian; character levels 1–4**, including earlier prerequisites. Monk/Warlock and higher character levels are outside this batch. The [delivery ledger](docs/level-four-work.md) retains implemented slices.

**Priority decision, 15 September 2026:** finish the other nine classes through L4 without waiting for expanded Druid forms. The user resumed C3 on 6 December 2026 and scoped the playable forms to Wolf, Rat, and Bear. SRD-derived implementation uses `rules/SRD_CC_v5.2.pdf` and [NOTICE](NOTICE).

- [x] **C1 — Class features, feats and subclasses.** Closed **3 December 2026** across all ten classes through character level 4 (outside user-deferred C3 Druid forms and remaining W4 story utility): [per-class/per-level audit](docs/c1-class-features.md) and [ten-class acceptance record](docs/c4-ten-class-acceptance.md). Implemented mastery advancement/nonblocking legacy choices/Long Rest replacement within the live weapon catalog; Alert Initiative bonus and optional swap; Magic Initiate (Cleric/Druid/Wizard, Origin+L4 repeatable); L4 Alert, Savage Attacker, Skilled and Grappler alongside ASI (including off-hand weapon recalculation); all ten class/subclass kits through L4 (`Fighter/Champion`, `Rogue/Thief`, `Bard/Lore`, `Cleric/Life`, `Sorcerer/Draconic` with all ten Metamagic consumers including Subtle Spell, `Paladin/Devotion`, `Ranger/Hunter`, `Wizard/Evoker`, `Barbarian/Berserker`, and `Druid/Circle of the Land` non-form features). Preserves live fighting styles, Expertise/Scholar/Jack of All Trades/Deft Explorer, directional Sneak Attack, authored traversal and spent resources. **Depends on:** R3; E1 for Initiative features, E2/E3 for conditions/mastery, E4 for optional decisions.

  Remaining C1 completion checklist (reconcile with live code and the pinned PDF before implementing; retain delivered slices):

  - [x] **Shared feats, styles and weapons:** completed 26 November 2026 for the live weapon catalog. **Magic Initiate** is now wired end-to-end (`srd/magic_initiate.py`): Cleric/Druid/Wizard lists, INT/WIS/CHA casting-ability choice (per-spell DC/attack/healing modifier), two cantrips + one always-prepared L1 spell (forbidding overlap with class/other MI spells per user decision), 1/Long Rest free cast (spent first at L1; explicit L2+ upcast spends slot and keeps free cast; supports Shield reaction and exploration healing; no Disciple of Life on free cast), optional level-up Spell Change, repeatable on distinct lists at L4, nonblocking legacy Acolyte/Sage backfill, and Creator/Level-Up/Combat HUD support. Alert, Savage Attacker, Skilled, Grappler, Archery/Defense/GWF/TWF, Blessed/Druidic Warrior, and live weapon property/mastery projection (`srd/character.py` derives `Unit.weapon_properties` directly from `WeaponDef` flags so `club` Light and `shortbow`/`light_crossbow` Two-Handed stay aligned without modifying frozen `srd/equipment.py`) are all verified.
  - [x] **Fighter:** Tactical Mind optional spending/recovery; Second Wind, Action Surge and all L3 Champion benefits verified through saved-character progression and use. See [contract and acceptance](docs/c1-fighter.md).
  - [x] **Rogue:** Thief Fast Hands, Steady Aim and bounded authored Second-Story Work; Cant plus a Standard/Rare language choice. Expertise, Cunning Action and directional Sneak Attack preserved. See [delivery limits](docs/c1-rogue-bard-cleric.md), including longer jumps/general falling still pending.
  - [x] **Bard:** Lore's three skill choices and Cutting Words; optional Inspiration on failed D20 Tests, spending and recovery audited. Expertise and Jack of All Trades preserved. See [delivery evidence](docs/c1-rogue-bard-cleric.md).
  - [x] **Cleric:** Preserve Life allocation/caps/resources; Divine Order, Divine Spark, selected Turn Undead and Disciple of Life audited, preserving C2 domain access. See [delivery evidence](docs/c1-rogue-bard-cleric.md).
  - [x] **Sorcerer:** closed 28 November 2026 (`srd/components.py`, `game_reactions.py`, `tests/test_c1_subtle_and_spider_climb.py`). All ten Metamagic choices, legal selection/replacement, and live consumers are wired — including **Subtle Spell** with bounded V/S/M enforcement (`Silence` Action/Bonus + `Shield` reaction `(Subtle Spell, 1 SP)` + SRD p183 `Hide` Verbal-only break + Somatic/Material free-hand checks when both hands are occupied, exempting Two-Handed weapons between attacks per SRD p214 and Cleric/Paladin shields until W7 draw/stow lands; costly/consumed Material components still require a free hand per SRD p67). Innate Sorcery, Font of Magic (L1–L3), Draconic Resilience, and all four Draconic L3 grants are verified; see [contract and evidence](docs/c1-sorcerer-paladin-ranger.md).
  - [x] **Paladin:** Devotion Channel Divinity, tactical Divine Sense and Sacred Weapon, capacities/recovery, Lay On Hands, Smite, Fighting Style and C2 oath access. User-approved boundary: authored consecration/detection and light interactions remain W4. See [contract and evidence](docs/c1-sorcerer-paladin-ranger.md).
  - [x] **Ranger:** Hunter's Lore and legal Colossus Slayer/Horde Breaker gain/rest replacement with consumers; Favored Enemy, Deft Explorer and Fighting Style access verified. See [contract and evidence](docs/c1-sorcerer-paladin-ranger.md).
  - [x] **Wizard:** audited and closed 26 November 2026 (`docs/c1-wizard.md`, `tests/test_c1_wizard.py`): Arcane Recovery L1–L4 budgets/persistence, Scholar Expertise filtering, Evoker Evocation Savant (2 free L1–L2 Evocation book spells + preparation), Potent Cantrip across live spell-attack and save cantrips (no riders, downed logging on lethal miss, `flame_blade_attack` excluded), Long Rest cantrip replacement, and slot preservation across L1→L4. Ritual Adept remains W4; scroll transcription stays deferred; missing spell resolvers stay C2.
  - [x] **Barbarian:** audited and closed 26 November 2026 (`docs/c1-barbarian.md`, `tests/test_c1_barbarian.py`): Rage (capacity 2/2/3/3, Short/Long Rest recovery, Grapple/Punch-and-Grab enemy-save Rage extension, `petrified` ending Rage), Unarmored Defense (including CON ASI updates), Weapon Mastery (2→3 Melee, Long Rest single replacement), Danger Sense, Reckless Attack, Berserker Frenzy, and Primal Knowledge skill + tactical Search. Primal Knowledge exploration checks shipped in W4 (29 November 2026): exploration Rage (10 min) routes party Acrobatics/Intimidation/Perception/Stealth/Survival checks and cache Perception through Strength with Advantage, and raw Strength obstacles gain Rage Advantage.
  - [x] **Druid outside deferred C3:** closed 2 December 2026 (`srd/wave_d2.py`, `game_wave_d2.py`, `srd/checks.py`, `srd/character.py`, `srd/feature_rules.py`, `adventure/resources.py`, `adventure/w4_spells.py`, `tests/test_c1_druid_and_wave_d2.py`, isolated Playwright visual check on `3069`/`8069`, `3071`/`8071`, and `3073`/`8073`). Shipped Circle of the Land **`Land's Aid`** (60-ft 10-ft-radius Sphere, spends Wild Shape use, CON save 2d6 Necrotic/half + player-chosen ally heal 2d6 HP via `choose`), **`Wild Companion`** (Magic action in combat & exploration, chooses Wild Shape use or L1+ slot, 0 gp, summons Fey Owl familiar expiring on Long Rest), **`Primal Order: Magician`** (`+max(1, WIS mod)` to Arcana & Nature checks), and **`Druidic`** language + **`Herbalism Kit`** tool proficiency on creation & legacy repair. Painted 256×256 HUD icons (`lands_aid.png`, upgraded `wild_companion.png`, `help.png`), full 8-direction Owl idle sheet (`S/SW/W/NW/N` painted, `SE/E/NE` mirrored), and Owl 3:4 portrait shipped (`familiar_owl` combat poses use idle fallback; SRD 5.2 familiars cannot Attack). Expanded Wild Shape forms remain C3; Druidic story consumers remain W4.
  - [x] **Durable access and acceptance:** closed **3 December 2026** ([ten-class acceptance record](docs/c4-ten-class-acceptance.md), `tests/test_c4_ten_class_acceptance.py`, isolated Playwright visual check on `3075`/`8075`). Fixed created-Bard `bardic` Inspiration capacity initialization, Ranger L2 Deft Explorer language sync on `slot.record`, `parties.py` complete member capture and L4 `entry_earned_levels`, L4 ASI `offhand_profile` recalculation, stale Creator/Metamagic/Druid/`CLASS_SPECS`/`CAPABILITIES.md` disclosures, per-class L1–L4 `advancement.preview()` summaries for all ten classes, and `CharacterSummary` progressed-build display. Verified sequential L1→L4 advancement, nonblocking legacy same-level reviews, atomic invalid/stale rejection, feature-specific Short/Long Rest recovery without refunding spending, durable save/reload, and Mill→Hollowbeck cross-adventure reconstruction across all ten classes. Retained explicit boundaries: C3 Druid forms beyond Wolf and remaining 28 W4 utility/ritual spells & authored NPC reactions.

- [x] **C2 — Eligible cantrip/L1/L2 combat spells and access together.** Closed **5 December 2026** across all **135/135** eligible L0–L2 SRD 5.2 spells (`0` missing, `0` disabled, `0` enabled defects, `0` cosmetic stubs) and all seven caster classes through character level 4: [contract and evidence](docs/c2-combat-spells.md), [135-spell inventory](docs/c2-spell-inventory.md), [exhaustive 135-spell audit](docs/c2-spell-audit.md). Added Burning Hands, Thunderwave, Faerie Fire, persistent Animal Friendship, Shatter, Web, Shield reactions, Chromatic Orb, Dragon's Breath, Protection from Evil and Good, Command, Alter Self, and eight additional damage/healing cantrip/L1 consumers. Added Evocation Savant book choices, land grants, subclass grant metadata, Magic Initiate, and fighting-style extra-cantrip choices; always-prepared spells no longer consume normal preparation choices. Wave A (27 November 2026) repaired all 18 enabled-spell SRD 5.2 defects/gaps and bound 77 previously unbound `ABILITY_ICONS` PNGs. Wave B (28 November 2026) shipped all 10 art-ready L2 combat spells (`warding_bond`, `pass_without_trace`, `silence`, `spike_growth`, `enhance_ability`, `calm_emotions`, `enlarge_reduce`, `flaming_sphere`, `gust_of_wind`, `moonbeam`), their 3 later-turn controls, procedural 3D VFX, and SRD 5.2 Verbal-component `Silence`/`Subtle Spell` enforcement. Wave C (28 November 2026) shipped all 11 remaining cantrip & L1 combat spells (`resistance`, `shillelagh`, `true_strike`, `bane`, `divine_favor`, `expeditious_retreat` + `expeditious_dash`, `grease`, `hideous_laughter`, `ice_knife`, `longstrider`, `sanctuary`), non-Concentration persistent `Grease` 3D oil-slick VFX, and 11 bound painted 256×256 HUD icons. Wave D1 + `spider_climb` (28 November 2026) shipped 8 primitive-backed spells (`darkness`, `darkvision`, `heat_metal`, `suggestion`, `jump` + painted `jump.png` icon, `prayer_of_healing` exploration Short Rest, `levitate`, and `spider_climb` Climb Speed across authored heights & botanical climb links), 3 dynamic follow-ups (`heat_metal_burn`, `jump_leap`, `levitate_altitude`), seamless 3D `DarknessCloud` VFX, and `Levitate` elevation/ground-ring presentation. Wave D2 (2 December 2026) closed the final `4` icon/sprite-gated spells (`goodberry`, `feather_fall`, `find_familiar` + Druid `Wild Companion` Owl familiar, and `unseen_servant`). W4 Batches 1, 2, and A–E (28 November – 5 December 2026) closed all remaining `35` utility/ritual/sensory/illusion spells (`135/135` verified bounded spells shipped). Retained explicit boundaries: frozen Blackmarsh district W4 extensions, future authored NPC/guard reactions, Wizard scroll transcription, C3 expanded Druid forms beyond Wolf, species innate spells, and L3+ spells (C5). **Depends on:** relevant C1 access and E2/E4/E6; world-facing parts are W4.

  Remaining C2 completion checklist:

  - [x] **Exhaustive spell audit:** completed 27 November 2026 in [docs/c2-spell-audit.md](docs/c2-spell-audit.md). Reconciled all 135 eligible L0–L2 class-list spells plus subclass, fighting-style, Magic Initiate, and species off-list grants (including Infernal Tiefling's off-list `Hellish Rebuke`, currently stored-only) against `rules/SRD_CC_v5.2.pdf` and live runtime code, art, and tests (`93` verified bounded-complete after Waves A–D1 + `spider_climb`, `0` enabled defects, `3` enabled cosmetic stubs, `0` art-ready disabled L2 spells, `0` missing art-only combat spells, `0` disabled + `4` missing Wave D2 icon/sprite-gated spells, and `35` explicit `W4` utility/ritual spells).
  - [x] **Wave A — Enabled-spell SRD 5.2 repairs (18 spells):** completed 27 November 2026 (`tests/test_c2_wave_a.py`, `lib/assets.test.ts`, isolated Playwright visual check on `3055`/`8055`). Repaired `magic_weapon` (non-Concentration Touch `ally_or_self`), `spiritual_weapon` (20-ft move + 5-ft reach cap), `ray_of_enfeeblement` (STR attack/save/Athletics Disadv + repeat CON save), `dissonant_whispers` (forced Reaction flee), `heroism` (Frightened immunity + L2+ multi-target), `scorching_ray` (multi-target splitting), `magic_missile` (Sorcerer & Magic Initiate split defaults + Creator UI), `invisibility` (Bonus Action spell break), `hunters_mark` (free Bonus Action quarry transfer on 0 HP), `mind_spike` (upcast + anti-Hide/anti-Invisible tracking), `starry_wisp` (10-ft Dim Light + anti-Invisible), `divine_smite`/`searing_smite` (crit die doubling + slot scaling), `blur` (Blindsight/Truesight immunity), `barkskin` (unit tests), `produce_flame`/`flame_blade` (`light_cells`), and `lesser_restoration` (multi-condition choice + Skip); also bound 77 unbound `ABILITY_ICONS` PNGs so overhead/HUD status badges render PNG art.
  - [x] **Wave B — Art-ready L2 combat spells (10 spells):** completed 28 November 2026 (`srd/wave_b.py`, `game_wave_b.py`, `tests/test_c2_wave_b.py`, procedural 3D VFX in `PersistentAreas.tsx`, scaled billboards in `BattleScene.tsx`, `BattleHUD.tsx` `emptyAreaAllowed`, isolated Playwright visual check on `3056`/`8056`). Shipped `warding_bond`, `pass_without_trace`, `silence` (Verbal-component enforcement + `Subtle Spell` bypass; full S/M enforcement stays deferred), `spike_growth`, `enhance_ability`, `calm_emotions`, `enlarge_reduce` (2×2 footprint expansion when space allows), `flaming_sphere` (`move_flaming_sphere`), `gust_of_wind` (`redirect_gust_of_wind`), and `moonbeam` (`move_moonbeam`).
  - [x] **Wave C — Cantrip & L1 combat spells (11 spells):** completed 28 November 2026 (`srd/wave_c.py`, `game_wave_c.py`, `tests/test_c2_wave_c.py`, `Grease` 3D oil-slick VFX in `PersistentAreas.tsx`, `BattleHUD.tsx`, `ImpactVfx.tsx`, isolated Playwright visual check on `3057`/`8057` with a 4-hero custom Wave C party). Shipped `resistance` (11-type decision dialog, once/turn −1d4), `shillelagh` (Club/Quarterstaff spellcasting mod, d8→2d6, auto Force/normal), `true_strike` (non-Verbal S/M weapon attack with spellcasting mod, auto Radiant/normal, L5+ Radiant upgrade), `bane` (−1d4 attacks & saves), `divine_favor` (no Conc, +1d4 Radiant on weapon hits), `expeditious_retreat` (+ `expeditious_dash` Bonus Action), `grease` (non-Concentration 2×2 Difficult Terrain, DEX save on cast/entry/turn-end), `hideous_laughter` (Prone+Incapacitated, blocks `stand`, turn-end & on-damage Adv WIS save), `ice_knife` (non-Verbal S/M, 1d10 Piercing + hit-or-miss 5-ft burst 2d6+ Cold), `longstrider` (+10 ft Speed, no Conc, upcast), and `sanctuary` (WIS save intercept with AI auto-redirect / player lose-attack-or-spell, AoE bypass, breaks on offense), all 11 with dedicated painted 256×256 RGBA PNG HUD icons.
  - [x] **Wave D1 + `spider_climb` — Vision, control, metal, mobility & exploration rest (8 spells):** completed 28 November 2026 (`srd/wave_d.py`, `game_wave_d.py`, `adventure/world.py`, `adventure/resources.py`, `tests/test_c2_wave_d1.py`, `tests/test_c1_subtle_and_spider_climb.py`, `DarknessCloud` shader in `PersistentAreas.tsx`, `Levitate` hover + ground ring in `BattleScene.tsx`, `jump.png` painted 256×256 HUD icon, isolated Playwright visual checks on `3058`/`8058` and `3059`/`8059`). Shipped `darkness` (15-ft-radius Sphere blocking Darkvision/nonmagical light, visible to Blindsight/Truesight, dispelling L≤2 light spells), `darkvision` (Touch 8h no Conc, 150-ft Darkvision), `heat_metal` (+ `heat_metal_burn`; metal weapon/armor classification with Armor-vs-Weapon prompt, CON save drop or Disadvantage), `suggestion` (3 bounded tactical choices: Retreat, Stand Down, Drop & Withdraw; allied-damage/completion break), `jump` (+ `jump_leap` Free once/turn 30-ft leap for 10 ft movement skipping intermediate hazards), `prayer_of_healing` (disabled in combat; 10-min `WorldSession` exploration Short Rest + `2d8` HP + Disciple of Life, 1/Long Rest lock), `levitate` (+ `levitate_altitude`; 20-ft vertical suspension out of melee reach, scenery push/pull movement lock, gentle 0-damage descent on Concentration end), and `spider_climb` (Touch Conc 1h + upcast/Twinned multi-target; Climb Speed = Speed across `Grid.climb_cost`, `botanical_navigation`, and `botanical_volume_navigation`, hands stay free).
  - [x] **Remaining combat consumers (Wave D2 — 4 icon/sprite-gated spells):** completed 2 December 2026 (`srd/wave_d2.py`, `game_wave_d2.py`, `adventure/w4_spells.py`, `adventure/traps.py`, `adventure/resources.py`, `BattleScene.tsx`, `ImpactVfx.tsx`, `PartyPortraitBar.tsx`, `tests/test_c1_druid_and_wave_d2.py`, isolated Playwright live playtests on `3069`/`8069`, `3071`/`8071`, and `3073`/`8073`). Shipped `goodberry` (+ `eat_goodberry` Bonus Action +1 HP for conscious creatures, 24-hr stock, no Disciple of Life), `feather_fall` (combat fall Use/Skip Reaction via `_trigger_fall` with Subtle Spell/Magic Initiate support + exploration `hidden_pit`/`spiked_pit` trap Reaction & toggle), `find_familiar` (shared with Druid `Wild Companion`: `familiar_owl` Tiny AC 11 1 HP Fly 60 ft Flyby Darkvision 120 ft, Fey/Celestial/Fiend choice, 10 gp exploration cast/Ritual, pocket dismiss/reappear, Touch-spell Reaction delivery, `familiar_help`, `WorldSnapshot` persistence), and `unseen_servant` (`unseen_servant` translucent force token AC 10 1 HP STR 2 Invisible, Bonus Action `command_unseen_servant` 15-ft move + dropped-weapon pickup ≤30 lb / torch lighting, 60-ft dissipation, exploration Ritual safe unlocked-container opening), plus 7 painted 256×256 HUD icons, full 8-direction Owl idle sheet & portrait, Unseen Servant sheet & portrait, and `?check=wave_d2` diagnostic arena (`familiar_owl` combat poses use idle fallback).
  - [x] **Complete class access:** completed 28 November 2026 (`srd/spell_access.py`, `adventure/world.py`, `adventure/district_progression.py`, `adventure/advancement.py`, `srd/components.py`, `SpellPicker.tsx`, `LevelUpPanel.tsx`, `SpellChoicesPanel.tsx`, `CharacterSummary.tsx`, `tests/test_c2_class_journeys.py`, isolated Playwright visual check on `3060`/`8060`). Verified all 7 caster classes (`Wizard`, `Cleric`, `Bard`, `Sorcerer`, `Druid`, `Paladin`, `Ranger`) across creator → sequential L1→L4 advancement → Long Rest/level replacement → save/reload → cross-adventure reconstruction → combat cast & cancellation: Paladin/Ranger stay at L1 slots through L4; Blessed/Druidic Warrior deferred L2 cantrip selection, L3 swap-out, and `produce_flame`→`hurl_flame` grant work cleanly; Evocation Savant, Circle of the Land, Magic Initiate L1/L4 overlap guards, and subclass always-prepared grants stay outside ordinary preparation counts without refunding spent slots/free uses.
  - [x] **Resolution and presentation together:** completed 5 December 2026 across all `135/135` eligible L0–L2 SRD 5.2 spells (`0` remaining combat or utility/ritual spells). Every shipped spell has backend-owned targeting/prompts, optional decisions, saves/attacks, damage/healing, conditions, Concentration/duration/upcasting/cleanup, dedicated painted HUD icons/VFX, and truthful availability reasons verified by pytest and inspected isolated Playwright checks.
  - [x] **Explicit W4 boundary:** closed **5 December 2026** for the full 135-spell L0–L2 catalog across W4 Batches 1, 2, and A–E (`35/35` W4 utility/ritual/sensory/illusion spells wired with dedicated painted 256×256 HUD icons, combat/exploration consumers, Ritual / Wizard `Ritual Adept` support, and truthful combat-context availability). See the W4 roadmap entry below for Batch 1–2 and A–E delivery details. Remaining W4 scope is explicitly bounded to frozen Blackmarsh district extensions and future authored NPC/guard reactions — zero catalog entries are omitted or left as disabled placeholders.
  - [x] **Acceptance:** closed **5 December 2026** alongside C4 ten-class acceptance (3 December 2026, [docs/c4-ten-class-acceptance.md](docs/c4-ten-class-acceptance.md)). L1→L4 class journeys (`creator → save → sequential L1..L4 → rest swap → reload → cross-adventure reconstruction → cast/cancel/invalid target`), all 135/135 spell consumers, and live HUD/3D presentation are verified across `tests/test_c2_class_journeys.py`, `tests/test_c4_ten_class_acceptance.py`, `tests/test_c2_wave_a.py`..`test_c1_druid_and_wave_d2.py`, `tests/test_w4_utility_spells.py`, `tests/test_w4_primal_and_cantrips.py`, and `tests/test_w4_batch_a.py`..`test_w4_batch_e.py`, plus inspected isolated Playwright sessions (`3055`..`3081`). Inventories (`CAPABILITIES.md`, `docs/c2-spell-inventory.md`, `docs/c2-spell-audit.md`, `docs/import-capabilities.json`) are regenerated and synchronized.

- [x] **C3 — Druid Wild Shape form expansion.** Wolf and Rat from level 2, plus Black Bear from level 4. A combat picker uses the Druid’s learned forms, and Wolf-only saves can learn the added forms through Progression. All three have eight-direction idle, attack, defend, and hit sheets and HUD portraits. [C3 contract and evidence](docs/c3-wild-shape.md). **Depends on:** C1 eligibility, relevant E2/E3 and asset-creation checks.
- [x] **C4 — Complete progression acceptance.** Closed **3 December 2026** for all nine non-Druid classes plus non-form Circle of the Land Druid through level 4 ([acceptance record and evidence](docs/c4-ten-class-acceptance.md), `tests/test_c4_ten_class_acceptance.py`, isolated Playwright visual QA on `3075`/`8075` with 8 inspected PNGs and 0 console/page/HTTP errors). Covers Creator → SavedParty → Drowned Mill → sequential L1→L4 advancement → feature-specific Short/Long Rest recovery & Hit Point Dice & Arcane Recovery → legacy nonblocking pending choices → durable save/reload → Hollowbeck cross-adventure continuity → reconstructed L4 combat activation, with updated readiness/previews/`CharacterSummary`/`CAPABILITIES.md`. Explicit retained boundaries: C3 expanded Druid Wild Shape forms (Wolf only), remaining 28 W4 utility/ritual spells & authored NPC reactions, species innate spells, Monk/Warlock, and non-quartet L5+. Hosted CI pending an authorized push. **Depends on:** C1/C2, W4's accepted story prerequisites and relevant R3/P1 checks for the class under acceptance. C3 does not block the other nine classes; full expanded-Druid acceptance remains open under C3.

Later scope (historical C1–C4 boundary, subsequently expanded under C5 below): Wizard scroll transcription, scribing, and playable Spell Scrolls, higher-level slots (L3–L6), all 42 L3 + 50 L4–L6 spells (including `Spirit Guardians` and `Fireball`), Monk/Warlock, and all 9 SRD species traits shipped in the December 2026 C5 increments below; Levels 13–20, Level 7–9 spells, and non-core subclasses/feats remain open under C5.

- [ ] **C5 — Campaign-required progression beyond level four.** Authorized with
  Blackmarsh on 26 September. Extend advancement, required class/subclass features,
  spells, resource recovery and durable choices in bounded higher-level increments
  for the campaign's supported parties before opening dependent later areas.
  Preserve earned XP/equipment and prove normal earned-level journeys. Strong
  regional threats must not be downscaled merely to stay within L1–L4. The source
  does not specify a final campaign level; determine each increment from the
  authored district and pinned SRD. **Depends on:** relevant existing C/E access
  and resolution, R1/R2 persistence, and the district's reviewed X1/X2 requirements.
  This is later campaign work, not a new prerequisite for the opening district.
  - **BM23 progression evidence:** four ordinary confirmations at 2,775 earned XP
    reach level four, preserving spent slots and Life Drain until a real rest.
    C5 remains open. [BM24](docs/adventures/blackmarsh/BM24_RECONCILIATION.md)
    audits the first level-five increment: XP/proficiency/HP, third-level slots
    and durable choices, class/cantrip consumers and required subclass spells.
    The proving quartet needs another 14,900 party XP to reach level five.
    The user selected that quartet first and the botanical full route earning
    level five. [Reviewed per-slice contracts](docs/adventures/blackmarsh/PARALLEL_PLAN.md)
    release BM26a foundation and independent BM27/BM28 modules together; actual
    integrated C5 support precedes dependent district registration. Other classes'
    higher levels and subsequent campaign increments remain open; later 6–8/9–12
    bands are planning targets, not support.
  - **5 December 2026 — Level 5 ten-class & iconic Level 3 spell increment:**
    Expanded Level 5 advancement, resource recovery, and cantrip scaling across all
    10 supported classes (`Fighter`, `Barbarian`, `Paladin`, `Ranger`, `Rogue`,
    `Wizard`, `Cleric`, `Druid`, `Bard`, `Sorcerer`), adding `Fast Movement`,
    `Font of Inspiration`, `Memorize Spell`, `Wild Resurgence`, `Faithful Steed`
    (`Find Steed` Large 2×2 Otherworldly Steed), 15 additional SRD 5.2 Level 3
    spells (20 Level 3 spells total: `Spirit Guardians`, `Lightning Bolt`, `Haste`,
    `Counterspell`, `Hypnotic Pattern`, `Sleet Storm`, `Stinking Cloud`,
    `Call Lightning`, `Slow`, `Dispel Magic`, `Vampiric Touch`, `Beacon of Hope`,
    `Protection from Energy`, `Daylight`, `Bestow Curse`, plus existing `Fireball`,
    `Fear`, `Fly`, `Mass Healing Word`, `Revivify`), 17 hand-painted HUD icons,
    3D persistent area VFX, and `?check=c5` showcase ([delivery record](docs/c5-level-five.md),
    `tests/test_c5_level_five.py`, isolated Playwright visual check on `3085`/`8085`
    with 8 inspected PNGs and 0 console/page/HTTP errors).
  - **6 December 2026 — Full C5 completion (L5 non-quartet journeys, 42/42 L3 spells, 50 L4–L6 spells, L6–L12 ten-class progression & schema-12):**
    Completed Level 6–12 progression across all 10 classes (`srd/c5_l6_12_classes.py`,
    `game_c5_l6_12_classes.py`), slots 1–6 & Schema-12 migration (`CURRENT_SCHEMA = 12`
    preserving C3 Wild Shape forms and BM15/v1–v11 saves), all 22 remaining SRD 5.2
    Level 3 spells (`42/42 = 100%` L3 coverage; `srd/c5_l3_remaining.py`,
    `game_c5_l3_remaining.py`, `adventure/w5_l3_world.py`), 50 Level 4–6 spells with
    all 16 L7/L9 subclass grants (`srd/c5_l4_l6_spells.py`, `game_c5_l4_l6.py`,
    `adventure/w5_l4_l6_world.py`), earned non-quartet L1–L5 journeys (`tests/test_c5_non_quartet_journeys.py`),
    82 synced 256×256 HUD icons, L1–L6 HUD/UI & 16 new animated 3D persistent area VFX,
    and `?check=c5_high` L12 showcase ([delivery record](docs/c5-progression.md)).
    Live isolated Playwright playtest (`:8091`/`:3091`, disposable `ENGINE_DATA_DIR`, 1440×900)
    caught 3 live defects in Round 1, fixed in `de02730` (`AREA_SPELLS`, `UnitEffectView.id`
    deduplication, `WorldHUD` `utility_spell` drawer), and passed Round 2 with 0 console/page/HTTP/icon
    errors across 10 visually inspected PNGs covering `?check=c5_high`, `?check=c5`,
    L12 `CharacterSummary`, normal-UI `LevelUpPanel` L7→L8, and `WorldHUD` utility drawer.
    Hosted GitHub Actions CI is skipped via `[skip ci]` per the pre-2027-01-01 policy.
  - **8 December 2026 — Expanded C5 (All 9 SRD Species, 12/12 Classes with Monk & Warlock L1–L12, 6 Missing Spells, Playable Spell Scrolls & P9/P8 Polish):**
    Implemented all 9 SRD 5.2 species traits and innate spells (`srd/c5_species.py`,
    `game_c5_species.py`), added **Monk** (`Warrior of the Open Hand`; `srd/c5_monk.py`,
    `game_c5_monk.py`) and **Warlock** (`Fiend Patron`; `srd/c5_warlock.py`,
    `game_c5_warlock.py`) from Level 1 through Level 12 (bringing the Character Creator
    and engine to **12/12 selectable SRD 5.2 classes**), implemented the 6 missing SRD
    spells (`Eldritch Blast`, `Hex`, `Hellish Rebuke`, `Phantasmal Force` closing
    eligible L0–L2 coverage to **139/139**, `Contact Other Plane`, `Geas`), and added
    playable **Spell Scrolls** (`srd/c5_scrolls.py`, `game_c5_scrolls.py`,
    `adventure/w5_scrolls_world.py`: combat/exploration scroll casting with exact SRD
    pp. 241–242 DC/attack tables, higher-level check & fizzle handling, post-combat
    scroll sync, Wizard spellbook transcription, and scribing), plus P9 hover previews
    (`combat_preview.py`), P8 audio (`combatAudioProfile.ts`), 29 synced 256×256 HUD
    icons, and the `?check=c5_expanded` showcase ([delivery record](docs/c5-progression.md),
    [learning log](learnings/2026-12-08-c5-monk-warlock-species-scrolls.md),
    [prompt log](prompts/2026-12-08-c5-monk-warlock-species-scrolls.md)).
    Verified locally across `scripts/verify.py --without-backend` (100% pass: all 17
    freezes, 1,330/1,330 decoded images, 381 capabilities, 139/139 C2 spells, strict
    TypeScript, zero-warning ESLint, 15 frontend suites), a full 289-file backend
    housekeeping sweep on 9 December 2026 (closing all 21 discovered migration, frozen
    v6 validator, W4 reaction log, Hollowbeck IR, Sorcerous Restoration API, and
    Euclidean-grid test drifts — fixing `_v11_to_v12` `wild_shape_forms` on
    `NativeSceneReceipt` units and extracting `confirmed_party_level` into
    `adventure/district_level_gate.py` so frozen `candidate_v6_validation.py` matches
    its v7 invariant hash), and live isolated Playwright visual playtesting
    (`:8094`/`:3094`, 1440×900, 4 live defects fixed including multi-hit floating
    number React keys and `Stone's Endurance` playback-queue drain, 0 console/page/HTTP/icon
    errors across 12 visually inspected PNGs). Remaining higher-tier campaign scope:
    Levels 13–20, non-core subclasses/feats, and Level 7–9 spells. Hosted GitHub Actions
    CI not triggered per the pre-2027-01-01 policy.

## W — Reusable adventure execution and authored interactions

Equipment/reward work accepted on 8 September is tracked in [the equipment ledger](docs/equipment-rewards.md). It overlaps W2/W3/W5 and R3; do not schedule the shipped primitives again as wholly missing.

- [x] **W6 — Equipment and authored reward foundation.** (BM12 district slice: SRD price table, Dax shop with buy/sell and quality, bundles, temple potions, strongbox; see [delivery](docs/adventures/blackmarsh/BM12_CONSUMERS.md).) Body slots, two owned weapon presets, backend stat updates, grouped optional physical enemy salvage, personal transfers, weight/capacity and location-owned overflow. One curated regional cache choice per authored stash, with party/style fit; optional persisted party Perception checks; physical-tool picking/disarming; persistent object damage and previewed noise/trap consequences. Applied to Mill/Hollowbeck and enforced reward review at catalog registration; authoring skill updated. See the ledger for acceptance and bounded adaptations.
- [x] **W7 — Complete equipment/reward journeys and remaining rules.** Extend R3 with both adventures, roster sizes and class mixes: normal combat salvage → collect → equip/switch → save/reload → second adventure; trap/lock failures, capacity overflow, quiet alternatives and reward usefulness. **Coverage increment, 10 September:** 28 new seeded backend/API cases for sizes 1–4, both adventure orders, useful cache equipment, authored salvage, transfer/overflow and quiet/trap routes; [ordered plan and evidence](docs/w7-equipment-coverage.md). UI acceptance follow-up completed for both journeys (`--kind all` passes all cache/combat matrices), with collection, handoff, save/reload, and departure now covered across both scenarios and sizes 1–4. **Remaining rules shipped (29 November 2026, 0 image generations):** full SRD 5.2 armor training & consequences (`srd/w7_equipment.py`, `srd/character.py`, `combat.py`, `srd/saves.py`, `srd/components.py`, `game.py`, `game_initiative.py`, `adventure/equipment.py`, `adventure/world.py`, `adventure/w4_spells.py`) — untrained armor allowed with Disadvantage on STR/DEX D20 Tests (attacks, saves, skills, Initiative) and blocked combat/exploration spellcasting (even with Subtle Spell), untrained Shield (`+0` AC), `Chain Mail` STR 13 speed penalty (`-10 ft`) & Stealth Disadvantage, SRD body-armor don/doff timing disclosures and combat blocks (exploration armor swaps remain 0 elapsed rounds per player decision); combat single-weapon free draw/stow once/turn + explicit Draw / Stow / Shield controls in `CombatWeaponSets` (2-weapon swaps and Shield Utilize spend an Action, preserving P6 presets); and a reusable typed SRD 5.2 trap engine (`srd/traps.py`, `adventure/traps.py`, `adventure/ir.py`) supporting all seven SRD traps (`poisoned_needle`, `falling_net`, `hidden_pit`, `spiked_pit`, `collapsing_roof`, `fire_casting_statue`, `poisoned_darts`) with saves, typed damage/resistances, conditions, resets, search/study/disarm/escape actions, and W4 spell hooks (`Find Traps`, `Detect Magic`, `Knock`, `Mage Hand`), leaving Mill & Hollowbeck stories and all 10 authoring freezes unchanged. Verified by `tests/test_w7_remaining_rules.py`, `tests/test_w7_equipment_routes.py` (28/28), 279 focused backend tests, frontend type/lint/9 assertion suites, 10/10 authoring freezes, and isolated live Playwright visual QA (`3063`/`8063`). No merchant economy, ammunition depletion, dragging/lifting or appearance-by-equipped-item is implied by W6/W7. **Depends on:** W6, R1/R2 and relevant C/E primitives.

  - [x] **W7 acceptance review, 14 September:** removed forced/JavaScript click fallbacks; cancellation verifies the exact intent and resulting decision state. Salvage uses an independent defeated-enemy gear oracle and exact displayed quantities. All 16 UI journeys, three focused regression tests and root verification pass; see the coverage ledger. Remaining W7 rules stay open.

Golden fixtures already execute deterministically. Generalize without redesigning their stories. This branch can start after R3 without all C features; C4 only needs W4's accepted prerequisites.

- [x] **W1 — Strict executable IR contract.** Closed **5 December 2026** ([contract and W2/W3 plan](docs/w1-ir-contract.md), `adventure/ir_contract.py`, `adventure/ir.py`, `adventure/world.py`, `adventure/validate.py`, `scripts/ir_contract.py`, `tests/test_w1_ir_contract.py`). All 30+ standalone `AdventureIR` models now enforce `extra="forbid"` and reject boolean-as-integer coercion while preserving descriptive annotations in explicit inert `metadata` fields (`NarrativeMetadata`) and a typed `AssetManifest`. Loose dictionaries and operation strings are replaced with discriminated-union `IRCondition`, `IREffect`, `CreatureAbilityEffect`, `ObstacleCost`, `ClockTrigger`, and closed operation enums; unknown executable operations fail loudly at parse time. `audit_executable_contract(ir)` and `scripts/ir_contract.py` (wired into `scripts/verify.py`) classify every operation/requirement as `supported`, `stored_only`, or `unsupported` (both Mill and Hollowbeck pass with 0 unsupported requirements and truthful `stored_only` disclosures). Frozen Blackmarsh contracts (`candidate.py`–`candidate_v5.py`) and legacy inline prose (`scripts/text_assets.py`) remain byte-identical. **Depends on:** R3 reference behavior.
  - **Blackmarsh BM20 slice:** [candidate contract v5](docs/adventure-candidates-v5.md) for a district that extends a joined district: read-only imported facts, imported locations in a site the dependency imports, imported quest givers, imported description variants (own state only), conditional rests, the Poisoned Darts registry entry and exact Specter/Wight references. Validation runs the frozen v4 validator on a weakened projection plus v5 checks; v1–v4 stay byte-identical. [Delivery](docs/adventures/blackmarsh/BM20_CONSUMERS.md).
  - **Blackmarsh BM11/BM12 slice:** frozen [candidate contract v2](docs/adventure-candidates-v2.md) for districts that join a campaign: typed extensions, campaign facts, traps, containers, shops, services, party-level and device conditions, Accept defeat; standalone plus composition validation with ownership rules and an SRD trap registry. v1 stays byte-identical.
- [x] **W2 — Validation, loading and package registration.** Closed **5 December 2026** ([delivery and evidence](docs/w2-validation-registration.md), `adventure/validate.py`, `adventure/loader.py`, `adventure/catalog.py`, `main.py`, `scripts/ir_contract.py`, `tests/test_w2_validation_and_registration.py`). Added unique-ID checks across all 15 top-level and 8 nested collections (cleaning 5 duplicate flags in `hollowbeck.yaml`), complete entry-point/site/travel/actor/item/container/trap/dialogue/service/clue/gate/quest reference checks, W1 `IRCondition`/`IREffect`/`ObstacleCost` target checks, and a monotone lock-solvability fixpoint detecting circular locks, deadlocked locations, unsolvable required quest objectives (while permitting valid failure endings), and consumed-key exhaustion. `load_adventure()` and `load_validated_ir()` now enforce `ir_version`, pinned `srd_5_2` / `rules/SRD_CC_v5.2.pdf`, W2 semantic validation, reward review, exact `srd_ref` resolution, and W1 capability admission on every playable load. `catalog.py`, `GET /meta/adventure-packages`, and `scripts/ir_contract.py` provide metadata-derived scenario registration and version/SHA-256/capability diagnostics. **Depends on:** W1.
  - **BM23 registered slice:** the unchanged accepted BM21 lower-works import and exact BM22 companion now serve normal three-package campaigns. Public tests prove new pins and quiet upgrade-before-join/deferred recovery; [earned player journeys](docs/adventures/blackmarsh/BM23_PLAYER_JOURNEYS.md) complete bounded acceptance.
  - **Blackmarsh W1/W2 delivered slice — BM05a/BM05b/BM06/BM08:** strict versioned candidates, typed conditions/effects/checks/quest transactions, approved-text/reference validation, explicit creature variants and a conservative prerequisite filter. The frozen [BM05a contract](docs/adventures/blackmarsh/BM05A_VERIFICATION.md) remains unchanged. [BM05b](docs/adventures/blackmarsh/BM05B_RUNTIME.md) adds a separate interpreter and runtime admission for supported combat callback/start shapes; legacy fixtures retain their loader. BM06 pins exact package/text/binding identity on disk resume and rejects incompatible or incomplete snapshots. BM08 registers the opening with separate campaign REST/normal-picker consumers and proves the recorded opening routes.
- [x] **W3 — Generic runtime and presentation.** Closed **5 December 2026** ([delivery and evidence](docs/w3-generic-runtime.md), `adventure/ir.py`, `adventure/ir_contract.py`, `adventure/validate.py`, `adventure/world.py`, `adventure/arena.py`, `adventure/derive_assets.py`, `models.py`, `tests/test_w3_generic_runtime.py`). Executes declared skill/ability/DC obstacles, obstacle examination, prerequisites (`IRCondition` including `quest_state`), costs (`ObstacleCost`), effects (`IREffect` including `start_encounter` and `set_outcome`), declared `Outcome` epilogues/rewards, currency/starting items, and environment effects. Adds durable per-quest state (`quest_states`, `triggered_outcomes`, `used_interactables` on `WorldSnapshot`), data-driven rescue/escort (`Actor.escortable`/`freed_flag`/`returned_flag`/`rescue_xp`/`return_xp`), `QuestSettlement`, data-driven clues/gates/documents/labels/prose, `Location.art_variants`, spec-driven encounter assembly in `arena.py` (explicit coordinates, facing, sprite `kind` reuse, `ai_policy`, terrain tiles, `approach`/`flank_flag`, custom bystanders, and generic noncombat `resolve:` resolutions), and data-driven style/reuse keys in `derive_assets.py` — proved end-to-end with a pure data-driven third adventure (`adv.ash_cistern`) alongside intact Mill and Hollowbeck parity. **Depends on:** W1/W2; only the E primitives needed by the encounter; R5 as useful.
  - **BM23 player evidence:** four lower-works wins, seven charts, separate ledger/notes settlement, physical salvage/shop spending, light/discovery and three desktop sizes/four yaws inspected through ordinary controls.
  - **Blackmarsh BM20 slice:** runtime consumers for contract v5: Poisoned Darts (rolled dart count, no damage on a success, three firings then inert, no-item disarm), extender-first description variants and conditional rest profiles. [Delivery](docs/adventures/blackmarsh/BM20_CONSUMERS.md).
  - **Blackmarsh BM12 slice:** district runtime consumers for SRD traps (crossing and lock triggers, repeatable searches, disarms), a Thieves' Tools strongbox with a noise-started fight in another room, several encounters per site with departure, services, and party-level presentation conditions. [Delivery](docs/adventures/blackmarsh/BM12_CONSUMERS.md).
  - [x] **Text authoring foundation, 26 September:** reviewed English catalogs with stable IDs, character/delivery metadata, strict presentation-only reference resolution and review fingerprints; six Mill pilot assets (Wren, Mill Floor, both Kessel endings). Mandatory writing skill/guide and workflow routing; root Verify checks catalogs and a frozen inventory of 148 remaining supported inline fields. [Contract and evidence](docs/text-authoring.md). Voice/translation are preparation only: no audio, locale selection or runtime model calls.
  - **Blackmarsh runtime/player slice — BM05b–BM08:** generic independent quests, atomic effects and once-only gp/XP settlement; all declared conditions; first-match descriptions, deduplicated scenes, explicit navigation/document/progress bindings; existing checks with optional Use/Skip replay; real owned light/capacity/cache/rest and combat/deployment consumers. All five accepted imports execute backend full/partial, supplies in either settlement order and seeded combat routes. [BM05b evidence](docs/adventures/blackmarsh/BM05B_RUNTIME.md); [BM06](docs/adventures/blackmarsh/BM06_PERSISTENCE.md) makes campaign outcomes, owned resources and RNG durable. BM07 maps and BM08 normal controls now connect the selected unchanged import to player journeys, earned advancement/preparation and true backend restart. [BM08 local acceptance](docs/adventures/blackmarsh/BM08_PLAYER_JOURNEYS.md) includes visual inspection and affected legacy regressions.
- [x] **W4 — Authored utility spells and story checks.** **Batch 1 shipped (28 November 2026):** exploration (`WorldSession`: Drowned Mill & Hollowbeck) and tactical combat consumers for `Light`, `Dancing Lights` (+ `move_dancing_lights` + 3D wisps), `Detect Magic` (slot, 10-min Ritual, Wizard `Ritual Adept`, lead shielding, combat aura scan), `Speak with Animals` (slot, 10-min Ritual, `parley_beasts` SRD Influence check with rations Advantage & Beast intel), `Mage Hand` (safe 30-ft trap opening & dropped-weapon pickup), `Knock` (300-ft noise alert on Mill strongbox/sluice gate), and `Find Traps` (Crypt spring blade vs M2 natural roof exclusion), with `WorldHUD` split drawers (`Light and supplies` / `Utility spells`), `tests/test_w4_utility_spells.py` (10 tests), and 6-screenshot Playwright visual QA (`3061`/`8061`). **Batch 2 shipped (29 November 2026):** Barbarian L3 Primal Knowledge exploration action (spend 1 Rage, sustained up to 10 minutes / 100 rounds, blocked by Heavy armor/incapacitation, ends Concentration, hands off remaining duration to turn-by-turn combat Rage) applying Strength + Advantage to the five SRD skills in party checks, cache Perception and raw Strength obstacles; `Thaumaturgy` Booming Voice (1-minute Advantage on Intimidation, combat + exploration, effect chip); `Prestidigitation` (10 ft) and `Druidcraft` (30 ft) Fire Play light/snuff of held torches without a tinderbox (combat decision with no-spend Skip, synced back to `light_state`), sensory trick, and Druidcraft 24-hour weather per adventure; `tests/test_w4_primal_and_cantrips.py` (6 tests) and isolated Playwright QA (`3065`/`8065`). **Batch A shipped (4 December 2026):** Detection, Divination & Identification (`detect_evil_and_good`, `detect_poison_and_disease`, `identify`, `comprehend_languages`, `augury`, `locate_object`, `locate_animals_or_plants`) with 7 painted 256×256 HUD icons, sticky backend-owned two-step exploration prompts (`WorldPromptView` + discovery-safe labels + zero-spend Cancel), combat consumers for both Detect spells, truthful combat reasons for the other 5, Ritual / Wizard `Ritual Adept`, Hollowbeck lead-box blocking, `Augury` cumulative 25%/cast no-answer risk resetting on Long Rest, `tests/test_w4_batch_a.py` (10 tests), and isolated Playwright visual QA (`3077`/`8077`, 0 console/page/HTTP errors). **Batch B shipped (4 December 2026):** Survival, Rest, Light & Logistics (`mending`, `create_or_destroy_water`, `purify_food_and_drink`, `floating_disk`, `continual_flame`, `gentle_repose`, `rope_trick`) with 7 256×256 HUD icons (2 painted + 5 supersampled procedural illustrations due to 429 image-gen quota), `Continual Flame` eternal light (50 gp / 500 sp ruby dust, Cover/Uncover, Long Rest/snapshot persistence, `Darkness` dispel, water-rain immunity), `Create or Destroy Water` combat Fog Cloud dispersal / exposed-flame quenching & 4-mode exploration prompt, `Floating Disk` (+500 lb real `_cargo_loads()`/`_overloaded()` integration unblocking travel, Wizard `Ritual Adept`), `Rope Trick` 1-hour safe Short Rest in cleared `rest_allowed=False` dungeon rooms, `Mending` container durability/object repair, `Purify Food and Drink` Ritual, `Gentle Repose` 10-day O(1) corpse/remains preservation (combat Touch + exploration Ritual/Ritual Adept, 2 cp), `tests/test_w4_batch_b.py` (9 tests), and isolated Playwright visual QA (`3078`/`8078`). **Batch C shipped (4 December 2026):** Wards, Locks & Arcane Security (`alarm`, `arcane_lock`, `arcanists_magic_aura`, `magic_mouth`) with 4 supersampled 256×256 HUD icons, sticky exploration prompts, `Alarm` 8-hr Mental/Audible ward (Ritual / `Ritual Adept`, blocks party Surprise in warded room, Abjuration aura), `Arcane Lock` (25 gp / 250 sp gold dust, seals room passages/containers Until dispelled, `Knock` 10-min suppression), `Arcanist's Magic Aura` (24-hr O(1) combat & exploration `Mask` wired into `effective_creature_type()` for `Hold Person`/`Charm Person`/`Calm Emotions`/`Detect Evil and Good`/`Protection from Evil and Good`/`Divine Sense`/`Divine Smite`/`Turn Undead`/`Shatter` + object `False Aura` wired into live `Detect Magic` & `Identify`), `Magic Mouth` (10 gp / 100 sp jade dust, Ritual / `Ritual Adept`, One-time vs Repeating triggers firing on room re-entry), `tests/test_w4_batch_c.py` (6 tests), and isolated Playwright visual QA (`3079`/`8079`). **Batch D shipped (4 December 2026):** Social, Mind & Messaging (`message`, `illusory_script`, `detect_thoughts`, `enthrall`, `zone_of_truth`, `animal_messenger`) with 6 supersampled 256×256 HUD icons, sticky two-step exploration prompts (`WorldPromptView` + zero-spend Cancel), `Message` non-Verbal 120-ft whispered cantrip (ally/NPC recipient + Silence block), `Illusory Script` non-Verbal 10-day concealed writing (L1 slot / 11-min Ritual / Wizard `Ritual Adept`, 10 gp / 100 sp lead-based ink, Illusion aura to `Detect Magic`, O(1) expiry), `Detect Thoughts` combat (senses thinking creatures knowing a language within 30 ft including Invisible/Hidden foes + tactical surface thoughts) & exploration (Sense Thoughts with lead-box disclosure, Read Surface Thoughts + Probe Deeper WIS save), `Enthrall` (Bard L2 Concentration, WIS save −10 Perception granting party Advantage on exploration `stealth`/`sleight_of_hand`), `Zone of Truth` (10-min no-Concentration CHA save pass/fail disclosure, Enchantment aura, party Advantage on exploration `insight`), `Animal Messenger` (L2+ slot / 10-min Ritual, visited-location picker, Tiny CR 0 Beast CHA save, 24 hr + 48 hr/upcast O(1) expiry), `tests/test_w4_batch_d.py` (8 tests), and isolated Playwright visual QA (`3080`/`8080`). **Batch E shipped (5 December 2026):** Sensory & Illusion Utility (`elementalism`, `minor_illusion`, `disguise_self`, `silent_image` + dynamic `move_silent_image`) with 4 hand-painted 256×256 HUD icons, closing all **135/135** eligible L0–L2 SRD 5.2 spells across all ten C2 classes (`0` missing, `0` disabled, `0` defects, `0` stubs). `Elementalism` lights unlit held torches via Beckon Fire in combat & exploration Light drawer (light only, never snuffs, zero-spend Skip) plus 5-mode exploration prompt with 1-hr O(1) `Sculpt Element`; `Minor Illusion` (non-Verbal `S, M` — works in `Silence` & preserves `Hidden`, no Concentration, 1 min, recast replaces prior) provides ground-targeted 5-ft Cube Image (opaque `obscured_cells` to non-caster/non-Truesight until physical interaction) or Sound distraction + 3D illusion rendering + exploration Stealth/Sleight of Hand Advantage; `Disguise Self` (1 hr, no Concentration, truthful combat disable, Magic Initiate free cast) provides 4-persona sticky prompt + Deception/Performance Advantage; `Silent Image` (60 ft, 15-ft Cube = 3×3 tiles, Concentration 10 min) provides opaque `obscured_cells` until physical interaction, slot-free Magic action `move_silent_image`, 3D amethyst veil rendering, `BattleHUD` `emptyAreaAllowed` fix caught during live playtesting, and exploration Stealth/Deception Advantage. Verified with `tests/test_w4_batch_e.py` (7 tests), all W4/C2/hide/lighting suites, full image decode (`1010/1010`), TypeScript, zero-warning ESLint, 9 frontend assertion suites, and isolated Playwright visual QA (`3081`/`8081`, 5 screenshots inspected across exploration, combat HUD icons, and 3D illusions at yaw 0/1; 0 console/page/HTTP errors). **Final W4 Completion shipped (9 December 2026):** closed all remaining W4 scope with zero changes to frozen files and zero save schema bump (`CURRENT_SCHEMA = 12`; [learning log](learnings/2026-12-09-w4-district-utility-and-npc-reactions.md), [prompt log](prompts/2026-12-09-w4-district-utility-and-npc-reactions.md)):
  - **Blackmarsh district W4 extensions (`adventure/district_w4.py`, `district.py`, `district_services.py`, `district_devices.py`, `district_timed_light.py`, `district_combat.py`, `game_botanical_scene_elapsed.py`, `campaign_api*.py`, `campaign_player.py`, `CampaignHUD.tsx`):** wired exploration utility & ritual spells across light/fire cantrips (inside `Supplies & rest` and timed-light checks, with permanent `Continual Flame` immune to round ticks), detection/divination (`Detect Magic`, `Detect Evil and Good`, `Detect Poison and Disease`, `Find Traps`, `Identify`, `Comprehend Languages`, `Augury`, `Locate Object`, `Locate Animals or Plants`), `Knock` (60-ft unlock bypassing touch `LockTrigger` needle traps while enforcing data-driven 300-ft noise confirmation & precombat checkpoint), `Floating Disk` (+500 lb carry relief), `Rope Trick` / `Tiny Hut` cleared-room shelter rest overrides, `Alarm` anti-Surprise ward, `Goodberry` / `Prayer of Healing` / restoration / buffs / summons, and a dedicated categorized `Utility spells` modal in `CampaignHUD` with inline `Just now` feedback and safe `knownAbilityIcon` rendering.
  - **Authored NPC / guard reactions (`adventure/ir_contract.py`, `ir.py`, `validate.py`, `loader.py`, `w4_reactions.py`, `w4_illusion_world.py`, `world.py`, `WorldHUD.tsx`):** strict declared IR reaction rules (`disguise_present`, `suspicious_sound`, `visible_casting`, `bright_light`, `theft`, `hostile_act`), witnesses, cached recognition checks (`Disguise Self` Investigation vs Spell Save DC; `Alter Self: Change Appearance` Insight vs Deception/authored DC), exploration Sorcerer `Subtle Spell` toggle (1 SP, suppresses V/S `visible_casting` unless costly/consumed Material component), consequences (alert escalation, flags, dialogue refusal/redirect, obstacle DC shift, immediate encounter), durable `WorldSnapshot` persistence, declared reset rules, `WorldHUD` `Witness alertness` strip, and reviewed authored rules + approved `content/text/` catalog copy for Drowned Mill (5 rules, 6 assets) and Hollowbeck (7 rules, 9 assets; [editorial review](docs/writing/w4-reactions-review.md)). Also fixed pre-existing `reopenable_via` dialogue handling in `adventure/world.py`.
  - **Opt-in inert adventure metadata (`ConditionMechanic`, `NoisePenaltySpec`):** strictly opt-in typed definitions on `AdventureIR` consumed by `WorldSession` when declared, while leaving Drowned Mill's default `injured_shoulder` and `noise_penalty` intact as `stored_only` (`scripts/ir_contract.py` PASS: 0 unsupported requirements).
  - **Verification (9 December 2026):** `tests/test_w4_reactions_and_metadata.py` (11/11), `tests/test_district_w4_utility.py` (7/7), Mill/Hollowbeck/IR/text suites (149/149), Blackmarsh non-socket district/campaign suites (206/206) + API/save `TestClient` suites (36/36), `scripts/verify.py --without-backend` (PASS: all 17 freezes / 127 files, 1,330/1,330 decoded images, text assets, IR contracts, strict TypeScript, zero-warning ESLint, 15 frontend suites), and isolated live Playwright visual playtesting (`3096`/`8096`, 1440×900 & 1280×720, 12 visually inspected PNGs across Drowned Mill, Hollowbeck, and Blackmarsh; caught and fixed misleading crowbar-duration copy in `Knock` confirmation modal; 0 console/page/HTTP/image errors). Full repo backend pytest sweep not run; hosted GitHub Actions CI not triggered per pre-2027-01-01 policy. **Depends on:** W1–W3, class access and relevant E primitives.
- [x] **W5 — Existing-adventure content/item remainder.** Mill Part 5 lore, spoken Wren lines, readable crossings and conditional completion vignettes are authored in IR; loft remains empty. Wand 1–3 charge choices preserve resource/destruction behavior and show automatic-hit previews. Hollowbeck burial-ledger knowledge and its dialogue prerequisite now resolve. Existing gear, keys and stock retained; alternate routes rechecked. [Item audit and evidence](docs/w5-content-items.md): F4 now supplies bounded carried lighting; general lighting remains W3/W4; existing item access/targeting stays bounded. Local Verify and focused browser checks passed; no hosted run without a push.

## P — Controls, readability and art

- [x] **Workshop monster studies (26 December 2026)** — Two rigged revisions of each of the 16 Workshop monsters, reviewed against the original models and directional sprite templates. [Viewer and reproduction instructions](scripts/monster_studies/README.md).
- [x] **Four animal sculpts (27 December 2026)** — A third rigged study for the Celestial Steed, black bear and both scavenger dogs. The [animal viewer](http://127.0.0.1:8166/?group=animals#otherworldly_steed) compares each sculpt with its previous finish or original model and its directional sprite.
- [x] **Group C approval (27 December 2026)** — The Workshop and Godot use the third pass for the four animals and the second for the other 12. The comparison viewer retains all 16 originals and 36 revisions. All 120 clips passed Godot movement checks in both the isolated review copy and the game project.

**BM07 bounded W3/P delivery:** [presentation package and evidence](docs/adventures/blackmarsh/BM07_PRESENTATION.md).
Strict asset/subject/route/anchor bindings, backend-only discovery filtering,
independent concealed-room images, owned-light gating, explicit map URLs/aspects
and current-scene/portrait projection. Twelve generated illustrations plus
existing bandit portrait reuse fulfill 19 requests without editing frozen imports.
37 focused checks include disclosure, stale intents, disk restore and indexed
asset copies; actual map/scene consumer screenshots cover partial discovery,
dark/lit rooms, portrait labels, expanded and narrow layouts. The development
preview remains historical BM07 evidence. BM08 adds accepted normal-control
journeys, visual inspection and affected legacy regressions. Wider W3 fixture
migration remains open.

Prioritize defects exposed by R3 immediately. Optional decoration waits for a visible use, not an entire campaign.

- [x] **P5 — Scalable combat action, ability and spell bar.** Compact common controls plus expandable Actions / Abilities / Spells panels; casters get a wide bounded grid and spell-level filters, martial panels stay compact. Backend supplies category, spell level, costs and availability. Each hero remembers their panel/filter during combat; browsing preserves targeting, and Confirm/Cancel remain outside the list. Accessible details, keyboard activation and layout-aware camera framing keep large lists usable at 1280×720 and 1440×1000. The named level-four stress fixture has 92 existing spells plus two follow-up abilities; it does not implement level five. [Contract and evidence](docs/combat-controls-work.md).
- [x] **P6 — Direct combat weapon-set controls.** Selected saved heroes show both owned presets beside attacks, including main/off-hand contents, active set, Action cost and backend unavailable reasons. Switching reuses W6 and fully clears targeting; demo actors without owned presets omit these controls. Normal UI verified greatsword → shortbow and mace/shield → shortbow, including AC/resource changes, salvage/equip, save/reload and next-adventure persistence. Full draw/stow rules remain W7. [Contract and evidence](docs/combat-controls-work.md).

- [x] **P1 — Visual/usability matrix.** Inspected five poses at four yaws, feet/overlays/portraits, projectiles and Undertow motion, tree zoom, 1440×1000 and 1280×720 desktops, south-edge controls, long logs/tooltips and creator focus/error recovery. Corrected duplicated directions and reserved an unobscured picture area beside exploration controls. [Acceptance evidence](docs/presentation-work.md#acceptance-8-september-2026). Repeat affected cases as features ship.
- [x] **P2 — Mouse controls, Q/E and player deployment.** Accepted scope: retain mouse control and Q/E rotation. The keyboard tile/target selection deferred here shipped in MS-3 (TKT-120–123). Placement/swapping and explicit confirmation use the backend 3×3 zone before every normal combat, with encounter/approach inputs, resource preservation and refresh recovery. Text-input focus and locked mouse hover are preserved. Formation confirmation now enters the E1 Initiative lifecycle.
- [x] **P3 — Needed adventure/spell art.** Human river-bandit crossbow poses and undercroft surrender (both water levels); Kessel waterline, animated Undertow/hold, Escape control and authored departure; existing-identity directional/downed repairs; dedicated Starry Wisp projectile. Tavern NPC world models remain conditional on an actual consuming scene; portraits/stills already serve exploration. Area VFX remain E6; this art work does not complete Starry Wisp's pending rule slice.
- [x] **P4 — Creator-to-asset workflow.** Existing indexed appearances with South preview, plus editable saved/downloadable custom requests. The documented agent commission creates an idle-South preview first and waits for acceptance before the full directional pose set and 3:4 portrait. An art-only binding endpoint preserves character progression, resources and equipment. No automatic generation queue; pictured gear does not author stats or equipped gear. [Workflow](docs/presentation-work.md#creator-artwork).
  - **Human female Cleric appearance (6 December 2026):** chainmail, flail and shield in five eight-direction pose sheets and a 3:4 party portrait. Available in the creator appearance picker and the `?check=human_female_cleric` sandbox preview. [Art record](prompts/2026-12-06-human-female-cleric.md).
  - **Human male Fighter with two-handed sword (7 December 2026):** alternate creator appearance with five eight-direction greatsword sheets and a matching 3:4 portrait. Preview beside the default party with `?check=human_male_fighter_two_handed_sword`. [Art record](prompts/2026-12-07-human-male-fighter-two-handed-sword.md).
- [x] **P7 — Background and site-map art logic/story audit & replacement (24 November – 1 December 2026).** Audited all 72 background and site-map illustrations across Blackmarsh (opening, Undercastle L1/L2, botanical source-only proposals), Hollowbeck, and Drowned Mill for physical/AI logic errors (Group 1) and story/role mismatches (Group 2), preserving original painterly CRPG styles, `1536×1024` RGB PNG format, `ROOM_ART` cutaway boxes, and pin positions.
  - **Group 1 — Shipped (`f30857a`, [hosted Verify passed](https://github.com/s-lund/tactical-engine/actions/runs/45334166520)):** replaced all 20 physical/logic-error assets and public mirrors — Blackmarsh Undercastle L1 (`stair`, `ossuary`, `gallery`), Hollowbeck (`tavern`, `smithy`, `m2`, `m6`), Drowned Mill (`mill_floor`, `loft`, `grain_store`, `kessel_departed`, all four `undercroft_*` water/surrender variants), site maps (`village`, `mill-exterior`, `mill`, `mine` — `mine` story mismatches also resolved here), and botanical source-only `reserve_annex-v1.png` (plus `assets/scenes/blackmarsh_botanical/proposed-bindings.json` sha256). Verified with local `scripts/verify.py`, live Playwright playtests (`1440×900`, 0 console/network errors, 19/19 public assets HTTP 200, including direct interactive `SiteMap` expand/hover/click-to-travel and progressive `data-map-reveal` cutaway checks on `mill` and `village`), and `ROOM_ART`/pin alignment composites (`mill`, `mine`, `village`).
  - **Group 2 — Shipped (2 December 2026; local verification complete, hosted CI skipped per user instruction):** replaced all 6 Group 2 assets plus the feathered `cemetery-exterior.png` open-grave patch at exact `1536×1024` opaque RGB PNG (`colortype=2`), synced all 5 indexed public mirrors via `scripts/sync_assets.py --write`, and updated both `apron_fork-v1.png` and `apron_fork-repaired-v1.png` SHA-256 digests in `assets/scenes/blackmarsh_botanical/proposed-bindings.json`:
    - `assets/sprites/environments/m7/m7.png` (+ public mirror) — removes extra floor winch, keeps round dry chamber, stone door, and shaft rope.
    - `assets/site-maps/cemetery.png` & `assets/site-maps/cemetery-exterior.png` (+ public mirrors) — rebuilds `loc.crypt` `(26,66,60,31)` cutaway with vaulted wall burial niches and coherent stairs matching `crypt.png`, and moves the tilted headstone out of the open grave pit.
    - `assets/sprites/environments/millers_room/millers_room.png` (+ public mirror) — replaces doorway gear-housing view with dim landing/stairs, adds ransacked drawers/chest/papers and solemn shrouded five-weeks-dead miller.
    - `assets/scenes/blackmarsh_botanical/apron_fork-v1.png` — replaces four distant conical huts with pitched-roof stone cottages matching `glasshouse-v1` / `cottage_court-v1` while keeping the washed-out west span.
    - `assets/scenes/blackmarsh_botanical/apron_fork-repaired-v1.png` — edited from `apron_fork-v1.png` preserving the four pitched-roof stone cottages while bridging the washed-out west causeway span with heavy timber beams, planking, and visibly driven iron spikes.
    - `assets/blackmarsh/undercastle/gate.png` (+ public mirror) — fixes gate arch/door geometry (inward-swung arched double oak doors hinged at the far courtyard archway jambs so the leaves close cleanly), mounts forged-iron pull rings squarely on the broad wooden door faces, replaces the lit kerosene lamp with an unlit medieval iron spouted oil pan lamp, removes all white-tree emblems from banners and cloaks, and depicts two distinct, non-mirrored Greywood elf sentries watching the sunlit cobbled ward.
    - **Verification:** `scripts/validate_assets.py` (PASS), `scripts/sync_assets.py` (PASS), `node scripts/decode_assets.cjs` (`960/960` passed), `node scripts/audit_presentation.cjs` (PASS, 23 directional identities), all 54 static/schema/freeze/frontend checks in `scripts/verify.py` (PASS, including TypeScript, ESLint 0 warnings, and all 9 frontend assertion suites), targeted affected backend suites (`128 passed` across 10 asset/presentation/site-map/BM15/BM22/BM28 suites + `19 passed` in `test_adventure_resources.py`; full 4,400+ backend pytest run was interrupted at 25% by a server restart), `cemetery` `ROOM_ART`/pin alignment composite inspection, and live isolated Playwright visual playtests (`3068`/`8068`, 0 console/page/network errors, 5/5 public assets HTTP 200 and `1536×1024` browser decode, screenshots personally inspected for Drowned Mill Miller's Room, Hollowbeck Cemetery exterior + expanded + post-Ghoul `loc.crypt` cutaway reveal + expanded, and Blackmarsh Undercastle Castle Gate at `1440×900` and `1920×1080`). Hosted CI skipped per user instruction.

- [x] **P8 — Combat Visual Redesign ("Drowned Borderland") ([spec](docs/visual/REDESIGN_SPEC.md), [audit](docs/visual/AUDIT.md)).**
  - [x] **Milestone 1 (Phase 0 — Foundations & Baseline, 6 December 2026):** `look.config.ts` (`?look=` presets & `?tune=1` panel), `visualClock.ts` / `seededRandom.ts`, 9 deterministic visual fixtures (`visual_f1..visual_f9`), `scripts/visual-capture.ts`, and `docs/visual/phase-0/before/F1..F9.png` baseline.
  - [x] **Milestone 2 (Phases 1–4 — "The Living Battlefield", 6 December 2026 — locked):** presentation-only backend pass-throughs (`reachable_routes`, `difficult_tiles`, `arena_biome`), user-approved **Euclidean Grid Circle** distance rule (`DIAGONAL_COST = √2` for movement, circular/spherical spell areas, light/darkvision radii, and ranged distances; 5-ft melee/touch/cube-anchor adjacency preserved on all 8 neighbors; documented in `rules/engine-mapping.md`), **Preset A (`Clear Overcast`)** promoted to default look (`look.config.ts`), unified `LayeredComposer` (`GROUND_LAYER` → 3D-gated `N8AO` → `SPRITE_LAYER` → Bloom → AgX/ACES → `GrimGrade` + 24fps grain → Vignette → SMAA), world-fixed key + visibility-gated `DynamicLightPool`, 6-surface supersampled WebP PBR terrain atlases (`ASSETS.md`) with one-time `768×768` offscreen static bake, GPU-instanced wind-swaying `TerrainScatter`, recessed stone-masonry 3D `PitShaft` (with `dark_without_light` emissive gating), organic continuous circular spell shaders (`Spirit Guardians`, `Sleet Storm`, `Fog Cloud`), lit `MeasuredStructures` / `AuthoredObject`, LUT `AmbientMist`, bilinear world-XZ isolines + exact `PathPreview` + perceptual post-lighting Fog of War, and heroic scale (`defaultOrthoZoom: 29`) + `SpriteLitMaterial`. Verified locally: 963 targeted backend & QA tests across 55 combat/movement/spell/lighting/AI/visibility/botanical suites (963 passed, 0 failed), `scripts/verify.py --without-backend` (PASS, 0 ESLint warnings, strict TS, 11/11 frontend assertion suites), live `scripts/qa.py` (`move-and-settle`, `f4-lighting` + screenshots inspected), and `visual-capture.ts` (9/9 byte-identical `?visualQA=1` determinism, `?tune=1` PASS, vertically stacked `docs/visual/phase-1-4/compare/F1..F9_compare.png` visually inspected). Hosted CI skipped per user rule.
  - [x] **Milestone 3 (Phases 5 + 7 — Combat Feel & Soundscape, 6–7 December 2026):** presentation-only backend pass-throughs (`CombatPlayback.damage_type`, `CombatPlayback.target_results`, `PendingDecisionView.trigger_unit_id`, `shield_of_faith` reaction icon), *Alegreya SC* / *Alegreya Sans* fonts (`next/font/google`), procedural attacker/defender choreography (`combatChoreography.ts`, `SpriteLitMaterial` `uHitFlash` + `uSpotlightDim`), playback-clock hit-stop, squared-trauma zero-roll camera shake & crit zoom punch (`combatJuice.ts`, Reduce Motion + `?visualQA=1` gated), world-projected floating combat numbers (`DamageNumbers.tsx` with `firstRenderedAtMs` cold-load protection), 64-cap GPU-instanced battle decals (`BattleDecals.tsx` — blood/bone/ichor/debris/ash + scorch/frost + F9 aftermath), melee slash arcs / damage-type impact bursts / surface-aware footstep puffs & puddle ripples (`CombatVfxLayer.tsx`, shared `terrainSurface.ts`), GPU-instanced visibility-gated ambient particles (`AmbientParticles.tsx`), F7 reaction spotlighting (`ReactionSpotlight.tsx` + lower-third dark-iron/gold `CombatDecision.tsx`), non-blocking *Alegreya SC* `TurnBanner.tsx`, smooth `300 ms` Q/E yaw tween & visibility-safe smart pan (`IsometricCamera.tsx`), and spatial/surface-aware real-Foley soundscape (`combatAudioProfile.ts`, `audioEngine.ts`, `AudioControls.tsx`, `?soundtest=1` `SoundTestDrawer.tsx`, 43 curated Mixkit Free + OpenGameArt CC0 WAVs for blunt/pierce/slash flesh & armor impacts, oak/iron/arcane shield blocks, bow releases, Fire Bolt / Fireball / elemental & healing magic, body/bone collapses, mud/earth/stone footsteps, plus overcast wind / interior stone chamber / drip / torch crackle ambience, all logged in `ASSETS.md` & `public/sfx/LICENSE.txt`). Verified locally: 134 targeted backend tests across 8 combat/reaction/decision/fixture suites (134 passed, 0 failed; full repo pytest sweep not run), `scripts/verify.py --without-backend` (PASS, strict TS, 0 ESLint warnings, 12/12 frontend assertion suites, 1092/1092 image decodes), live `scripts/qa.py` (`move-and-settle`, `c2-shield`, `f4-lighting` + screenshots inspected), live interactive combat + soundscape playtests without `?visualQA=1` (43/43 unique `/sfx/*.wav` HTTP 200 & Web Audio decoded, 0 errors, screenshots inspected), and `visual-capture.ts` (9/9 byte-identical `?visualQA=1` determinism, `?tune=1` PASS, vertically stacked `docs/visual/phase-5-7/compare/F1..F9_compare.png` visually inspected). Hosted CI skipped per user rule.
  - [x] **Milestone 4 (Phase 6 — Full-Bleed Painted-CRPG UI Reskin, 7 December 2026 — locked):** full-bleed 100% map viewport (`controlsInset={0}`) with subtle top/bottom dark gradient scrims and zero flat-black HUD slab; pre-baked deterministic `128×128` tileable panel grain (`map-visualizer/public/textures/ui/panel_grain.png`, logged in `ASSETS.md`) and user-locked environment-matched UI chrome themes driven by `resolveArenaAmbientProfile` in `look.config.ts` / `?tune=1` (**Smoked Vellum & Leather** `smoked-vellum` for outdoor arenas + **Borderland Stone** `borderland-stone` for indoor/measured rooms; review-only presets deleted) with corner rivets, max `2 px` border radius, zero blue accents/hyperlinks, and ≥ 4.5:1 text contrast; top-center Portrait-Medallion Initiative Ribbon (`Initiative.tsx`, uniform-height grayscale `DOWN` badges, zero concealed-actor leaks, `WorldHUD` right-sidebar clearance); hammered left `PartyPortraitBar.tsx` (crimson HP bar, tabular HP, Action/Bonus pips, Concentration + condition micro-icons); floating bottom-center command dock (`BattleHUD.tsx`, segmented pale-steel movement bar, `◆ Action / ◇ Bonus / ▲ React` pips, framed painted weapon cards, `Actions/Abilities/Spells` tabs, `Q/E` rotate, forged-rust `End Turn`, pinned `Armed action` bar); upward-expanding `CombatActionBrowser.tsx` with framed icon sockets and non-blue `i` detail disclosures; collapsible top-right `CombatLogPanel.tsx`; on-demand `?` `HelpOverlay.tsx`; bottom-anchored non-blocking Reaction Interrupt & *Alert: Initiative Swap* cards (`CombatDecision.tsx`) preserving full formation visibility; and browser QA harness sync (`scripts/qa_r3_cases.py`, `scripts/qa_canvas.py`, `scripts/qa_controls_case.py`, `scripts/qa_combat.py`, `scripts/qa_f3_case.py`). Verified locally: `scripts/verify.py --without-backend` (PASS, `1104/1104` image decodes, strict TS, 0 ESLint warnings, 12/12 frontend assertion suites), all 10/10 live browser QA regressions (`f4-lighting`, `default-smoke`, `move-and-settle`, `initiative-ties`, `combat-controls`, `reliability-supplies`, `f2-rewards`, `f3-spells`, `reliability-capacity`, `c2-shield` + screenshots inspected), and `visual-capture.ts` (9/9 byte-identical `?visualQA=1` determinism, `?tune=1` PASS, vertically stacked `docs/visual/phase-6/compare/F1..F9_compare.png` visually inspected for both outdoor Smoked Vellum and indoor Borderland Stone). No backend code changed; full backend pytest sweep not re-run; hosted CI skipped per user rule.
  - [x] **Milestone 5 (Phase 8 — Depth Polish + Cross-Adventure Floor Check, 7 December 2026 — complete):** cached frame-clamped OpenGL tangent-space sprite normal map generator (`computeSpriteNormalRgba` / `generateSpriteNormalMap` in `lib/texture.ts`, silhouette bevel + 3×3 smoothed luminance Sobel relief, logged in `ASSETS.md`) blended into `SpriteLitMaterial.ts` (`LOOK.spriteNormals.enabled = true`, `strength: 0.65`, profile-harmonized ambient floor tint, matte-painted combatant sheen, live `?tune=1` controls); calibrated `blackmarsh-rain` (visibility-gated GPU-instanced slanted rain streaks in `WeatherRain.tsx`, deterministic concentric puddle ripples + drenched roughness in `TerrainGroundShader.ts`, procedural rain drizzle ambience in `audioEngine.ts`) and `night` (cold moonlight key, dominant warm flickering magic/torchlight, visible party camp-torch fallback in `DynamicLightPool.tsx` strictly respecting `dark_without_light` & Fog of War); reflective animated water shader for backend `water_tiles` (`uWaterTex` padded bilinear mask, murky `#1E2A2C` depth, dual-layer animated wave normals, Fresnel sky reflection, darkened damp shoreline + foam, post-lighting Fog of War & isoline preservation, plus clamped outer-margin water exclusion in `TerrainScatter.tsx`); camera-facing measured-room wall cutaway (`lib/wallCutaway.ts` + `MeasuredStructures.tsx`, dropping foreground ≥ 6-ft walls to a dark architectural cross-section stub across all four Q/E 90° camera yaws while preserving low 3-ft ledges, perched-unit supports, and Fog of War); and cross-adventure wrapped-floor polish (luminance micro-relief normals + outdoor domain-warped border feathering in `TerrainGroundShader.ts`). Verified locally: `scripts/verify.py --without-backend` (PASS, `1104/1104` image decodes, strict TS, 0 ESLint warnings, 14/14 frontend assertion suites including new `texture.test.ts` & `wallCutaway.test.ts`), `visual-capture.ts` (9/9 byte-identical `?visualQA=1` determinism, `?tune=1` PASS, SwiftShader `F1 275.7 ms`, `F2 286.3 ms`, `F6 527.0 ms`, vertically stacked `docs/visual/phase-8/compare/F1..F9_compare.png` visually inspected), Phase 8 showcases (`docs/visual/phase-8/showcase/weather_and_night_profiles.png`, `F6_wall_cutaway_yaws.png`, `adventures_floor_and_water.png` covering Drowned Mill Kessel Undercroft & Undercroft Bandits + Hollowbeck Desecrated Row & Mine M4 visually inspected), and 5/5 live browser QA regressions (`f4-lighting`, `move-and-settle`, `f2-rewards`, `c2-shield`, `combat-controls`). No backend code changed; full backend pytest sweep not re-run; hosted CI skipped per user rule.
- [x] **P9 — Combat Tactical UX & Ergonomics Backlog (player feedback, 7 December 2026 — complete).**
  - [x] **Auto-skip unconscious (0 HP) hero turns:** backend-authoritative `GameState.auto_end_turn` and structured presentation-only `DeathSaveCallout` (`models.py`, `game_initiative.py`, `game.py`) flag unconscious 0 HP player turns during initiative combat when at least one conscious ally remains (`auto_end_turn = False` when all heroes are down so *Accept defeat…* / Load stays usable, when a natural 20 wakes the hero with 1 HP, or for non-0-HP magical *Sleep*); frontend plays a crisp world-projected floating Death Save callout (`DEATH SAVE ✓/✕`, `CRIT FAIL ✕✕`, `STABILIZED`, `NAT 20! +1 HP`, `SLAIN`) with a high-contrast dark-iron sublabel pill plus a non-blocking dock notice before auto-advancing after `1.2 s` (`650 ms` under Reduce Motion; suppressed in `?visualQA=1`).
  - [x] **XCOM-style target hover hit-% & full tactical breakdown:** backend-authoritative `engine-backend/combat_preview.py` + `srd/saves.py:estimated_save_fail_chance` extend `AttackableUnit` with exact hit % or save fail %, effective `d20+bonus vs AC` / `Save DC` + half-on-save, dice formula + damage type + trait-adjusted `min–max` damage (and heal range), `Advantage`/`Disadvantage`, `Half`/`3/4` Cover (gated strictly to attack rolls and cover-affected DEX saves), Sneak Attack (`sneak_formula`, preserving the legacy unarmed `sneak_applied` contract), and `Resistant`/`Vulnerable`/`Immune` tags — strictly visibility-gated. Rendered via world-projected `TargetHoverCard.tsx` (`lib/targetPreview.ts`) across all four Q/E camera yaws for armed weapons, spells, area-spell occupants, and unarmed equipped standard weapons.
  - [x] **Direct left-click standard weapon attack & right-click inspect/cancel:** left-clicking an in-range hostile without an armed ability directly dispatches the equipped standard weapon attack (`is_weapon_attack` only; casters without a held weapon such as the sandbox Wizard stay spell-first), with crosshair cursor + hover-only rust threat brackets; right-clicking any visible creature opens the top-left *Inspecting* panel without attacking (and left-clicking out-of-range enemies still inspects), while right-clicking empty ground disarms active targeting (`GridTiles.tsx`, `BattleScene.tsx`, `page.tsx`, `BattleHUD.tsx`, `HelpOverlay.tsx`).
  - [x] **Non-blocking *Alert: Initiative Swap* overlay (shipped in P8 Milestone 4, 7 December 2026):** anchored the Initiative Swap prompt cleanly above the bottom dock with a transparent backdrop (`CombatDecision.tsx`) so unit formation and the top Initiative ribbon stay unobstructed while choosing who to swap.
  - **Verification (7 December 2026):** 172 targeted backend tests (`test_p9_tactical_ux.py`, `test_dying.py`, `test_initiative.py`, `test_hud_presentation.py`, `test_sneak_attack.py`, `test_bm28_fireball_consumers.py`, `test_bm27_rogue_consumers.py`, `test_bm27_fighter_integration.py`, `test_world_all_down_recovery.py` — 172 passed, 0 failed; full repo pytest sweep not re-run), `scripts/verify.py --without-backend` (PASS, strict TS, 0 ESLint warnings, 15/15 frontend assertion suites including new `targetPreview.test.ts`, 1104/1104 image decodes, all adventure contracts/freezes), live isolated Playwright P9 playtest (`01`–`05` screenshots visually inspected for unarmed Dagger + `Sneak +1d6` hover card, right-click inspect without attacking, direct left-click weapon attack, unarmed Wizard weapon-only guard, armed *Fire Bolt* & *Sacred Flame* hover cards, floating Death Save callout + automatic turn advance, and all-down pause — 0 console/page errors), 4/4 live `scripts/qa.py` regressions (`combat-controls`, `move-and-settle`, `c2-shield`, `f4-lighting`), and `scripts/visual-capture.ts --verify-determinism --check-tune` (9/9 byte-identical `?visualQA=1`, `?tune=1` PASS). Hosted CI skipped per user rule. [Learnings](learnings/2026-12-07-p9-tactical-ux-and-hover-preview.md).

## I — Prove source-only import, then PDF

- [ ] **I1 — Markdown intake and traceability.** Accept ordinary source without fixture headings/golden YAML; preserve identity/version/edition/sections. Link interpreted locations/connections/actors/items/encounters/clues/conditions/endings to source. Report omissions, ambiguity, inferred prose and unsupported/adapted mechanics separately. Record reproducible source → candidate → validation → correction → registration steps/versions. **Depends on:** W1 candidate contract; intake research can start earlier.
  - **Delivered foundation — BM01–BM03:** reusable Markdown/TXT/RTF/PDF source inventory and anchored extraction, strict reviewed coverage ledger, ten focused tests, staged setting workflow, and frozen adapted-manuscript/contracts/catalog with 22 withheld acceptance cases. Blackmarsh has eight source files and 143 anchored requirements. [Evidence](docs/adventures/blackmarsh/VERIFICATION.md), [authoring evidence](docs/adventures/blackmarsh/BM03_VERIFICATION.md). Candidate generation, IR traceability and playable registration remain; I1/I3/I4 are not complete. Hosted [Verify passed](https://github.com/s-lund/tactical-engine/actions/runs/36232968507) for `a5d1e32ac22148e22f11905f1b9c381e668ff0d6`; that result certifies the published foundation, not subsequent edits or unimplemented gameplay.
  - **Blackmarsh authoring import gate delivered — BM05a/BM04:** [v1 schema and CLI](docs/adventure-candidates.md), source-digest membership checks, and frozen procedures. Root Verify checks schema freshness and authoring/procedure freezes. The [first five imports](docs/adventures/blackmarsh/imports/v1/RESULTS.md) remain retained: one valid, four rejected. A generic [authoring guide](docs/adventure-candidates/authoring-guide-v2.md) clarified text kinds, references, callback ownership and rereads. The [revision-2 trial](docs/adventures/blackmarsh/imports/v2/RESULTS.md) passed all five unchanged raw candidates, 22 mapped cases each, 30 negative probes and separate semantic review against unchanged source/oracle/schema/validator. This closes bounded adapted-manuscript authoring acceptance only. Raw/unseen-source conversion and normal-action runtime journeys remain; I1/I3/I4 stay open. Synthetic probes are additional evidence, not independent imports.
  - **BM13 traceability evidence, acceptance failed:** [The undercastle trial](docs/adventures/blackmarsh/imports/undercastle/RESULTS.md) retains the nine frozen inputs, five unmodified candidates/reports, source hashes and exact inventory/edge/fixed-value/27-case paths per import. Four candidates validate; one fails. Independent review and backend checks retain additional source/format gaps. This adds failure evidence without closing I1 or changing the earlier accepted BM04 results.
- [ ] **I2 — Third unseen Markdown adventure.** Use a short openly licensed source within supported capabilities; define independent expected content/behavior before evaluating IR. Register a playable result and record reusable new primitives, never story-ID branches. Consolidates the old “one real locale” request. **Depends on:** I1, W2/W3 and only the source's required E/C/W4 features.
- [ ] **I3 — Five imports and complete routes.** Retain five independent source-only imports, structural expectations and failures. Withhold golden Part 2 during evaluation; do not replace hand-fed runtime YAML until the existing five-run requirement passes. Keep LLM calls outside deterministic CI. Prove normal-action success, alternatives, failure and save/reload with isolated UI evidence. **Depends on:** I2 and R3 methodology.
  - **BM08 runtime follow-through:** the selected unchanged revision-2 run-01 import now has normal-player opening routes, earned L2, once-only settlement/revisit, true restart and explicit recovery evidence. The other four accepted imports retain their independent authoring/backend evidence; they are not five new normal-UI playthroughs. This curated opening does not certify unseen-source conversion, the third Markdown adventure or raw-PDF importing. I1–I4 remain open.
  - **BM13 original trial retained, not accepted:** [Five fresh-context imports](docs/adventures/blackmarsh/imports/undercastle/RESULTS.md) preserve the unchanged nine-file packet, 135 mapped oracle cases, all raw failures, 30 negative attempts (24 isolated), candidate-specific backend routes and a separate source-fidelity review. Four CLI/composition passes and one empty-scene rejection do not meet the all-five gate. Original evidence remains unchanged; the user subsequently authorized the separate revision below.
  - **BM13 revision2 retained, its gate unmet:** [Revision-2 results](docs/adventures/blackmarsh/imports/undercastle-v2/RESULTS.md) retain a ten-file packet and five fresh outputs against versioned v3 consumers. Four validate; one misses the needle adaptation. Frozen checks: 275 pass, 75 fail/error; 36 isolated negative rejections. Separate diagnostics distinguish light-error wording and zero-payout ledger assumptions from generator defects. Portable documents, first-conversation greeting, optional loot and explicit policies are implemented; local root Verify passes (1,624 backend tests, three skips). Neither this trial nor the original closes I1/I3 or BM14/BM15.
  - **BM13 revision3 bounded gate complete:** [Five fresh unchanged imports](docs/adventures/blackmarsh/imports/undercastle-v3/RESULTS.md) pass CLI/composition, 360 frozen behavior checks and 75 isolated negative probes. Sealed primary and fresh independent source reviews agree; prior failures remain unchanged. The frozen guide naming erratum and consumer/presentation limits are retained. BM14 supplies a separate presentation companion for unchanged run-01; BM15 player journeys are delivered; I1/I3 remain open.
  - **BM21 single-import trial, gate failed:** [one fresh-context level-two import](docs/adventures/blackmarsh/imports/undercastle-l2/RESULTS.md) under candidate contract v5, a generated `@3` extension surface and label-based frozen drivers (45 route, 6 fight/persistence/migration, 20 negative probes). The unchanged CLI rejects one field whose rule no packet file states; a labelled one-field diagnostic passes everything. Retained unrepaired. [Revision 2](docs/adventures/blackmarsh/imports/undercastle-l2-v2/RESULTS.md) (authoring guide revision 6) validates and passes fights and probes; 6 route checks failed on fixture-shaped driver assumptions until a recorded [evaluator erratum](docs/adventures/blackmarsh/imports/undercastle-l2-v2-erratum/RESULTS.md), after which the unchanged output passes 45/45 and the bounded gate is complete. One import is not the five-run evidence; I1/I3 stay open.
  - **BM23 I1/I3 follow-through:** BM21's one unchanged accepted lower-works import
    now has a normal earned-quartet route, real spending/healing, failure/recovery
    and restart/named-load evidence. Genuine BM15-engine compatibility fixtures
    are labelled separately. This does not supply five new imports or certify
    unseen-source/PDF conversion; I1–I4 stay open.
- [ ] **I4 — PDF proving case.** After Markdown works, extract prose/tables/keyed maps/scans, record unresolved material and compare with the original. Run the same import/validation/routes; separate extraction from interpretation/runtime failures. **Depends on:** I3.

## X — Later other-ruleset adaptation

- [ ] **X1 — Example-led conversion and mapping.** Inspect actual source/edition, party capability, encounter roles, danger and noncombat difficulty. Record original stats/checks/items beside supported targets, rationale/uncertainty/unresolved powers/conditions/rewards. Preserve story dependencies and choices; no fixed arithmetic conversion assumed. **Depends on:** I3 (I4 for PDF), W2/W3 and target capabilities.
  - **Blackmarsh — Smoking Bay Exploration & Viz (L8–12, Slice 1 + Slice 2: all 10 hexes `0909`, `1107`, `1112`, `1816`, `2618`, `2114`, `2410`, `2416`, `2714`, `1914`) X1/X2/K1/K3 slice (14–18 December 2026):** Merged onto `master` ([arc plan & Done/Not-Done snapshot](docs/adventures/blackmarsh/smoking_bay/PLAN.md#5-current-status-snapshot-18-december-2026--done-vs-not-done), [INTEGRATION_HANDOFF.md](docs/adventures/blackmarsh/smoking_bay/INTEGRATION_HANDOFF.md)). **Done:** reusable SRD 5.2 **Underwater Combat** (p. 16), **Swimming** & **Suffocation** (p. 189) (`srd/underwater.py`, `game_smoking_bay.py`), deterministic **Viz Economy** (`adventure/viz_economy.py`), deterministic **28-day Lunar Calendar** (`adventure/lunar_calendar.py`), 13 unmodified SRD 5.2 aquatic/elemental stat blocks (`Water Elemental` p. 334, unmodified CR 17 `Dragon Turtle` p. 278, Sharks, Merfolk, Merrow, Giant Octopus, Plesiosaurus, Chuul, Harpy, Archmage, Stone Golem) + 10 X1 adaptations (`srd/creatures_smoking_bay.py`), full campaign/K1/K3 wiring (`campaign_arcs_smoking_bay.py`, `optional_arc_packages()` Slice 1 & 2, Schema-13 `k1_factions` & `k3_travel` incl. Rumors 7/14/17, 29/29 approved text assets), `SmokingBayArcWorkspace` + live underwater combat HUD badge, 4,400-trial X2 balance review, and Art Waves 1–3 (**12/12** bespoke 16:9 scene plates + regional chart, native 4-pose 8-dir **`water_elemental`**, **`dragon_turtle`**, **`giant_sea_serpent`**, **`crystalline_skeleton`**, **`azure_king`**, and **`sapphire_enchantress`** + portraits + `?check=` demos + live 3D combat visual QA at `0909`, `1112`, `1914`, and `2714`, and all **11/11** Smoking Bay NPC/boss portraits wired incl. `thil_cowled`, `king_neptar`, `lord_travvarn`, `archon_devers`, and `smoking_bay_mermaid`). **Not done / optional:** minor aquatic enemy combat sprites (sharks, chuul, giant octopus, merrow, merfolk skirmisher, plesiosaurus, harpy, stone golem — using verified stand-ins), combat sprites for portrait-only NPCs (`king_neptar`, `lord_travvarn`, `archon_devers`, `smoking_bay_mermaid`), and independent non-author review / earned L8→L12 continuity replay ([ART_SPECS.md](docs/adventures/blackmarsh/smoking_bay/ART_SPECS.md)).
  - **Blackmarsh — Atacyl's Legacy (L5–8, Slice 1: `0918` + `1214`) X1/X2 slice (11 December 2026):** Merged `feat/blackmarsh-legacy` onto `master` (`4272b41c`) and wired exact SRD 5.2 `Wraith` (pp. 339–340) & `Mage` (p. 302) plus X1-reviewed `Sir Autse Darkheart` (`CR 8` Wraith Martial Commander, max 1 Life Drain/turn, `Parry` +3 AC, `Commander's Order`) and `Coven Warlock` (`CR 4`) into `srd/creatures_legacy.py` and shared combat (`game_c5_revivify.py` `Aura of Life` max-HP immunity, `game.py` `Aura of Life` Necrotic resistance & `Parry`, `combat.py` live `Sunlight Sensitivity` under `Daylight`/`Sunbeam`/open sun-shutters, `game_monsters.py` `Create Specter` / `Commander's Order` / Multiattack). Live FastAPI `/legacy/slice1/*` routes (`legacy_api.py`), Schema-13 K1/K3 hooks (`rumor.bm.13` strictly false, `fact.bm.0918.*`, `fact.bm.1214.*`, `leg.bm.0913_to_0918`, `leg.bm.0913_to_1214`), 47 approved text assets, 6 synced scene/map paintings, 3 synced HUD portraits, and `darkheart_wraith` (`?check=darkheart_wraith`, visually verified live across 4 yaws and 4 poses) are integrated on `master` (`9c10b587`). Quantitative X2 Monte Carlo balance report ([X2_BALANCE_REVIEW.md](docs/adventures/blackmarsh/legacy/X2_BALANCE_REVIEW.md)) verified 21,600 trials across 4 party compositions (including 2 no-Cleric builds). Remaining: `wraith` & `coven_warlock` 8-dir sheets (paused on upstream image-gen 429 quota), Darkheart interactive HUD hover-card shot, `campaign_packages.py` picker registration + visualizer Legacy UI panel + earned L5→L8 normal-UI playthrough, and deferred Slice 2 deeper Undercastle (`0913`).
  - **Blackmarsh Borders (L5–7) X1 slice (11 December 2026):** 15 exact SRD 5.2 stat blocks & trait resolvers in `srd/creatures_borders.py` (`Troll` Regeneration + Fire/Acid suppression & Loathsome Limbs, `Troll Limb`, `Ochre Jelly` & `Black Pudding` Split/Corrosive Form/Amorphous/Spider Climb/`Mending`, plus Bandit/Captain/Scout/Guard/Noble/Veteran/Knight/Tough/Gladiator templates cited to `rules/SRD_CC_v5.2.pdf`), with Large `2×2` `troll` wired into live `?check=troll` combat demo and verified visually across 4 yaws, 4 poses, and HUD portrait. Balance proof (X2) and Ooze 4-pose map integration (8 combat frames awaiting image quota reset) remain open.
  - **Blackmarsh BM20 slice:** exact SRD 5.2 Specter (Incorporeal Movement; Fly used as ground movement, declared) and Wight (Multiattack with a save-based Life Drain, printed Initiative) for v5 districts, and Hit Point maximum reduction until a Long Rest with death at a maximum of 0 ([delivery](docs/adventures/blackmarsh/BM20_CONSUMERS.md)). The sandbox specter stays simplified. Life Drain is very lethal under the rules; X2 balance review remains open.
  - **Blackmarsh BM12 slice:** exact SRD 5.2 Skeleton, Zombie, Ghoul, Cultist and Cultist Fanatic stat blocks for v2 districts, including traits and enemy spellcasting ([delivery](docs/adventures/blackmarsh/BM12_CONSUMERS.md)); the frozen sandbox sheets stay simplified and unchanged. Balance (X2) is unproven.
  - **Blackmarsh BM10 undercastle contract (declared deviations; BM12 implemented the exact blocks for v2 districts):** exact SRD Skeleton/Zombie/Ghoul/Cultist/Cultist Fanatic stat blocks are required; the frozen sandbox sheets stay simplified. The user-chosen Dax Brothers quality property (+1 to weapon attack rolls and tool checks) is an original mechanic beyond SRD 5.2. Torch packs of five at 1 gp and whole-gp price rounding adapt SRD copper/silver prices to the gp-only campaign. Arena darkness is not simulated. See [contracts](docs/adventures/blackmarsh/UNDERCASTLE_CONTRACTS.md).
  - **Blackmarsh BM05a/BM08 slice:** the reviewed Shortsword Bandit adaptation has an explicit validated variant reference and recoverable-gear contract. Exact `srd_ref: Bandit` remains unresolved; no false alias or new combat rules were added. [Provenance and limits](docs/adventure-candidates.md#creature-provenance). BM08's fresh intended quartet won the actual opening fight in five player turns with caster-slot spending, followed by salvage, restart, partial settlement and recovery through a Long Rest. This demonstrates that route, not statistical balance or general conversion; X1/X2 remain open.
- [ ] **X2 — Balance/dependency proof.** Test encounters/alternatives with intended party and resource pressure across the adventure. Schema validity is not equivalent challenge. Resolve unsupported mechanics before claiming playability. **Depends on:** X1 and R3/I3 route evidence.
  - **Smoking Bay (L8–12) X2 quantitative balance proof (13 December 2026):** 4,400 deterministic seeded combat trials (`adventure/smoking_bay_balance.py`, 100 trials × 44 encounter/comp/regime cells across 4 L8–L12 party builds) quantifying underwater preparation & `2410` pillar resonance gains and confirming unmodified CR 17 `Dragon Turtle` (`1914`) retains 44%–80% TPK risk even at L12 while peaceful survey/harvest achieves exact L8→L12 XP parity (`264,000` party XP) ([X2_BALANCE_REVIEW.md](docs/adventures/blackmarsh/smoking_bay/X2_BALANCE_REVIEW.md)).
  - **Atacyl's Legacy Slice 1 X2 quantitative balance proof (11 December 2026):** 21,600 deterministic seeded combat trials (`adventure/legacy_balance.py`, 200 seeds × 108 scenarios across 4 L5–L8 party comps including 2 no-Cleric builds × 4 tactical regimes) proving safe sunlit Bluff Overlook retreat, operable `0918` sun-shutters, `1214` Coven Marsh-Ward Charm, Temple/Coven restoration, and strict SRD 5.2 Spell Scroll legality ([X2_BALANCE_REVIEW.md](docs/adventures/blackmarsh/legacy/X2_BALANCE_REVIEW.md)).
  - **BM23 bounded result:** the earned L3 quartet completed the lower works with real potions, Dax upgrades, town rests, defensive choices and retreats. Specters reduced Ada's maximum by 18; Thale reduced Ember's by 17 and downed Ada. A separate passive Specter branch killed all four. This proves one playable route and retains severe Life Drain risk; it does not certify the authored “Low” rating or statistical balance. No source/stat/reward change was made. [Record](docs/adventures/blackmarsh/BM23_PLAYER_JOURNEYS.md).

## K — Later persistent region and campaign

**BM07 K1/K3 presentation slice:** reviewed painted region/town/source anchors
for Castle 0913 and lighthouse 0712, distinct five-mile/forty-foot source scales,
and a charter overlay confined to their southwest bay sector, away from 0909.
Lighthouse room cards are an authored schematic, not extracted source interiors.
Discovery projects existing campaign history without additional save state.
This supplies illustrations and declared routes, not strategic hex movement,
sailing, a shared Mill/Hollowbeck setting or the broader world simulation.

**BM14 K1/K3 and W3 presentation slice:** gate/Dax source-town markers and an
entrance-only undercastle schematic project composed package identities and
existing visits/light. Six structural rooms, gate/shop scenes and two portraits
are delivered separately from frozen gameplay, with existing undead/cultist art
reused. PC sizes and three arenas at four yaws were inspected. No save fields,
source import claims or new mechanics. [Evidence](docs/adventures/blackmarsh/BM14_PRESENTATION.md).
BM15 then added the missing controls, cross-district player journeys and restart
acceptance ([record](docs/adventures/blackmarsh/BM15_PLAYER_JOURNEYS.md)); K4 and
the X2 balance review stay open beyond this district.

- [ ] **K1 — World foundation and placement.** Define setting/geography/climate/settlements/cultures/factions/history/calendar/travel/magic. Blackmarsh is selected for the first staged campaign; its source ledger establishes the main setting, and [The Road to the Castle](docs/adventures/blackmarsh/road_to_the_castle/DESIGN.md) settles the Mill/Hollowbeck open point by placing both along the river Ash south of Castle Blackmarsh (`1118–1116`, `[new]` valley geography feeding into `0913` via the marsh lakes) while keeping standalone scenarios and saves compatible. Broader world runtime remains open. **Depends on:** source evidence; implementation follows I3; conversion only if needed.
  - **Blackmarsh Borders + Atacyl's Legacy Schema-13 K1 slice (11 December 2026):** reusable `adventure/k1_factions.py` (`FactionLedgerState`, standing tiers, 6 non-conflated Blackmarsh factions, rumor-vs-fact separation rejecting false promotion of `rumor.bm.10`/`rumor.bm.13`, atomic once-only `WitnessReport`, non-blocking price multipliers, plus Legacy's `BLACKMARSH_LEGACY_KNOWLEDGE` & `LEGACY_WITNESS_REPORTS`) persisted on `State9` under Schema 13 (`docs/adventures/blackmarsh/borders/SCHEMA_13_INTEGRATION_SPEC.md`). Broader world-setting runtime and campaign-picker adoption remain open.
- [ ] **K2 — Campaign ownership.** Distinguish portable characters, parties, adventure instances, campaigns and world. Define NPC/faction identities, deaths/rescues, aftermath/time/rewards/repeatability/save versions; preserve isolated scenarios/saves. **Depends on:** R1/R2, W2/W3, K1 identities.
  - **Schema-13 K1/K3 persistence slice (11 December 2026):** `CURRENT_SCHEMA = 13` (`record-v12-to-v13`) persists `k1_factions` and `k3_travel` on `State9` with lossless Schema-12 upgrade, fail-closed validation on damaged v12/truncated v13 payloads, and manual-save digest v13 compatibility (`campaign_manual_saves.py`, `tests/test_schema13_persistence.py`). Shared with Atacyl's Legacy (`0918`/`1214`) integration; optional package picker registration remains open.
  - **BM06/BM08 bounded K1/K2 slice:** stable campaign/party identities and source-keyed site histories for the opening; one current aggregate owns portable resources, quests/NPCs/discovery/item sources/cache rolls and reward events. Versioned SQLite records commit atomically with cross-process CAS. Exact package/text/binding pinning, complete nested-save validation and unavailable-record listings preserve incompatible data. BM08 exposes explicit new-expedition copies of supported saved parties, normal resume and restart evidence. Legacy saves stay independent; unsupported shared inventory/fractional currency conversion is rejected without loss. Multi-package migration and broader world/faction identities remain open; [backend delivery](docs/adventures/blackmarsh/BM06_PERSISTENCE.md), [player evidence](docs/adventures/blackmarsh/BM08_PLAYER_JOURNEYS.md).
  - **BM11 multi-package K2 slice:** campaign record schema 2 owns an ordered set of exact package pins. Explicit append-only migrations (`record-v1-to-v2`, `join-district-v1`) add a registered district to existing BM06/BM08 autosaves and manual-save branches without rewriting the opening's pin, at a quiet exploration checkpoint only; refused, stale, faulted or corrupt migrations leave the source untouched. Typed cross-package extensions and campaign-owned facts (draft contract v2) never let one package write another's state. Evidence uses genuine BM10-engine saves. Package upgrades (a changed pinned fingerprint), and general world/faction ownership remain open; BM15 registered the district for players. [Delivery](docs/adventures/blackmarsh/BM11_OWNERSHIP.md).
  - **BM20 chained-district K2 slice:** a district may extend a joined district: composition order is proved, a campaign still on undercastle@2 refuses the join, and Resume upgrades to @3 before joining; manual saves keep all three pins. Record schema 4 (`record-v3-to-v4`) adds each hero's Hit Point maximum reduction, with manual-save digest version 4. [Delivery](docs/adventures/blackmarsh/BM20_CONSUMERS.md).
  - **BM17 package-upgrade K2 slice:** an explicit `upgrade-district-v1:<id>@<from>-><to>` migration moves a district pin to a later version of the same package at a quiet exploration checkpoint. State carries over by stable ID; a missing ID refuses. The whole record is validated and committed by compare-and-swap, and the store allows a pin change only with its own marker. Retired versions stay readable for deferred records and older manual saves. First use: undercastle@2 → @3 (study-side statue erratum, candidate contract v4). Downgrades, removals, splitting or merging packages, and mid-session upgrades remain open. [Delivery](docs/adventures/blackmarsh/BM17_UPGRADE.md).
  - **BM23 player K2 slice:** normal campaigns own opening/@3/lower-works pins. Genuine BM15-engine fixtures prove ordered upgrade/join; the genuine BM08 replay proves two actual process restarts, a cross-district named branch with exact spent resources/drains, and both explicit recovery paths. Immutable source saves and the earned L4 primary remain separate. General migrations/world ownership remain open.
- [ ] **K3 — Travel and adventure lifecycle.** Backend discovery/hooks/travel/entry/exit/return/aftermath; deadline start/away-time/recurrence, wilderness movement/supplies/random encounters, camping/rest interruptions, factions/reputation and between-session simulation. Define the wilderness rest contract separately from existing authored-location rests. Derive encounter approach from travel. Keep Mill's deliberate no-return rule unless its source contract changes. **Depends on:** K1/K2 and E7 when terrain routing is needed.
  - **Blackmarsh Borders + Atacyl's Legacy Schema-13 K3 slice (11 December 2026):** reusable `adventure/k3_travel.py` (`TravelLedgerState`, overland/coastal travel legs incl. Legacy's `BLACKMARSH_LEGACY_LEGS`, trigger-on-hook away-time clocks advanced by committed `district_services.elapse_party_and_fuel`, `0912` signal-tower relay, 3-stage bounded force abstraction, SRD 5.2 camp spell integration incl. `Create Food and Water` in `district_w4.py`, and `TravelApproachContext` consumed by `district_combat.py` with `Alarm` surprise override). Broader wilderness campaign-picker integration and between-session simulation remain open.
  - **BM06/BM08 bounded K3 slice:** declared local/charter travel spends the shared clock once and preserves both sites on return, without entry refill or repeated outcomes. Whole precombat checkpoints precede deployment; interrupted combat and defeat use explicit recovery with newer revisions. BM08 normal controls prove return/revisit, true restart, interrupted-deployment recovery and separate solo terminal-defeat recovery with matching party/clock. Pending-check restart returns to the unchanged baseline. The existing all-down stable-survivor wait/abandon UX remains deferred; broader wilderness/lifecycle simulation remains open.
- [ ] **K4 — Region/campaign proving cases.** Validate Mill/Hollowbeck/third-adventure placement against source requirements; then prove connected multi-locale adventures/campaign arcs with consequences/resource pressure. Start with data/location graph; strategic graphics/3D are later presentation. **Depends on:** K3 and relevant I3/X2 evidence.
  - **The Road to the Castle — Mill & Hollowbeck K4 slice (29 December 2026):** proved the Mill (`1118–1117`) and Hollowbeck (`1116–1216`) Ash-valley placement, Story Card pattern (`adventure/road_story_cards.py`), castle-gate handover (`adventure/road_handover.py`), durable arrival memory (`CampaignRecord.road_memory`), harbor quay faces/remarks, Mara Venn remarks, and SRD 5.2 Wand of Magic Missiles campaign continuity across both Godot and browser clients ([design](docs/adventures/blackmarsh/road_to_the_castle/DESIGN.md)). Broader K4 proving cases (Step 10 later-chapter Thanes/Kestrel reactions and third road/regional stories) stay open.
  - **BM23/BM24 K3/K4 continuation:** earned BM08 → first undercastle → lower works → town report/rest → four confirmed L4 choices, with once-only rewards and actual travel/resource costs. Mill/Hollowbeck load/return regressions pass; they are still separate scenarios. Completed BM24 selects 0814 botanical dwellings with authored routes/rests for levels 4→5 and connected optional arcs with provisional later level ranges. The [parallel schedule](docs/adventures/blackmarsh/PARALLEL_PLAN.md) releases district consumers/art from reviewed identities alongside C5 work; all required runtime, import, visual and earned-player gates remain. Later geography/lifecycle remains open.

## T — Later transport option

- [ ] **T1 — Live server push when needed by a client.** WebSocket/other push remains a valid later option. REST supports today's game; push is not prerequisite to classes/imports/keyboard/region graphs. Define the client need and preserve authoritative revisions plus reconnect/duplicate handling. **Depends on:** R1/R2.

## Completion and maintenance

- Resolver/access/resources/persistence plus required visual evidence define a shipped slice. New spells must work from creator/level-up/rest through saved gameplay in the same change. Passive features need sheet/trigger evidence, not invented buttons.
- Follow [AGENTS.md](AGENTS.md) and ability-creation, asset-creation, story-to-game and visualizer-playwright as applicable. Backend owns mechanics; UI/art paint it. Preserve locked placement/hover/deployment contracts.
- Adventure authoring now produces `docs/adventures/<id>/PLAN.md` before implementation: source/capability gaps, A/B/C model roles, dependencies and route evidence. See the [story-to-game planning guide](.agents/skills/story-to-game/planning.md) and [26 September skill review](learnings/2026-09-26-story-to-game-skill-review.md). This workflow update does not close I/W/K runtime work.
- Maintain [learnings/](learnings/), [prompts/](prompts/), delivery ledgers and this snapshot. Regenerate inventories through scripts and synchronize source/public assets.
- Run checks appropriate to actual changes. Documentation-only work does not certify runtime behavior; historical test totals/catalog entries do not establish whole-adventure acceptance.

Rules baseline: PDF named by [rules/README.md](rules/README.md), currently rules/SRD_CC_v5.2.pdf; [section map](rules/engine-mapping.md). Retained adaptations remain explicit above; original REST/isometric/playback presentation is not a rules deviation.

This work includes material from the System Reference Document 5.2 (“SRD 5.2”) by Wizards of the Coast LLC, available at https://www.dndbeyond.com/srd. The SRD 5.2 is licensed under the Creative Commons Attribution 4.0 International License, available at https://creativecommons.org/licenses/by/4.0/legalcode.

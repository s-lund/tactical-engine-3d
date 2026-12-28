# Browser version and Godot version side by side

Every component of `map-visualizer/components` and every function of `map-visualizer/lib/api.ts`.
**done**: does the same · **partly**: what is missing is named · **open**: not begun · **not needed**.
"Step" is the step of `prompts/1-game-to-godot.md` that brings the rest. As of step 7, part L (Northeast Wilds & Crimson Hills) and step 8 (28 December 2026).

## Components

| Browser | Godot | State | What is missing |
|---|---|---|---|
| `BattleScene` | `scripts/battle.gd`, `scripts/stage.gd` | done | |
| `IsometricCamera` | `scripts/stage.gd` | done | comes closer than the browser version, because the figures bear it |
| `BattleLighting` | `scripts/stage.gd` (`TIMES`), `shaders/surround.gdshaderinc` | done | dusk, night, room, rain, under water as in the browser version, and a morning |
| `DynamicLightPool` | `scripts/lights.gd`, `scripts/lamp.gd` | done | at most eight, never one on a tile that is not in sight |
| `LayeredComposer`, `LayeredRenderPass` | `scripts/finish.gd` | done | Godot sorts by real depth, so two passes are not necessary |
| `OcclusionSystem` | `scripts/battle.gd` (`_thin`) | done | |
| `TacticalVisibility` | `scripts/land.gd`, `shaders/surround.gdshaderinc` (`sight`) | done | the ground, scenery, water and air ask the same picture of what is seen |
| `TerrainGround` | `scripts/land.gd`, `shaders/ground.gdshader`, `water.gdshader`, `stone.gdshader` | done | water has a real surface, whoever wades stands in it |
| `TerrainScatter` | `scripts/stage.gd` (tufts), `scripts/land.gd` (pebbles) | done | |
| `PitShaft` | `scripts/land.gd` (`_dig`) | done | |
| `MeasuredStructures` | `scripts/land.gd` (`_measure`, `_open_walls`) | done | walls in front of a visible room are cut down |
| `GridTiles` | `scripts/marks.gd`, `shaders/marks.gdshader` | done | |
| `TacticalMarkers` | `scripts/marks.gd`, `scripts/figure.gd` | done | the focus of the keyboard included |
| `PathPreview` | `scripts/marks.gd` (`way`), `scripts/signs.gd` | done | |
| `MeasuredAbilityArea` | `scripts/marks.gd` (`_show_points`) | done | |
| `SpriteBillboard` | `scripts/drawing.gd`, `model.gd`, `actor.gd`, `figure.gd` | done | |
| `UnitStatusIcons` | `scripts/signs.gd`, rings in `scripts/figure.gd` | done | that somebody who lies there is down and prone gets no sign |
| `ProjectileBillboard` | `scripts/bolt.gd` | done | |
| `ImpactVfx` | `scripts/effects.gd`, colours in `scripts/look.gd` | done | a spell over many tiles is one wave with flames, frost or sparks, not a ring on each tile |
| `CombatVfxLayer` | `scripts/effects.gd`, `scripts/stage.gd` (`shake`, `punch`) | done | less movement on request (`scripts/settings.gd`) |
| `DamageNumbers` | `scripts/numbers.gd` | done | rolls against dying included |
| `BattleDecals` | `scripts/effects.gd` (`trace`) | done | traces stay where the blow fell and do not follow the wounded |
| `TurnBanner` | `scripts/hud.gd` (`_announce`) | done | |
| `ReactionSpotlight` | `scripts/effects.gd` (`_tie`), `scripts/stage.gd` (`hush`) | done | |
| `PersistentAreas`, `NativeWebObject`, `AuthoredObject` | `scripts/areas.gd`, `scripts/thing.gd` | done | spells for which the browser version has no picture of their own (it draws vines for them) get a quiet glow in their colour |
| `WeatherRain`, `AmbientParticles`, `AmbientMist` | `scripts/weather.gd` | done | rain, as in the browser version, only when it is asked for: `--time rain` |
| `HitPointMaximumLoss` | `scripts/vitals.gd` (`loss`) | done | |
| `BattleHUD` | `scripts/hud.gd`, `dock.gd`, `corner.gd` | done | in an adventure and in the campaign too; "Light & supplies" and "Finish cast"/"Finish action round" are `scripts/camp.gd` (`Supplies`) and `scripts/hud.gd` (`_show_round`) |
| `CombatActionBrowser` | `scripts/dock.gd` (`Drawer`), `card.gd` | done | |
| `CombatDecision` | `scripts/questions.gd` | done | |
| `CombatWeaponSets` | `scripts/dock.gd` (`_weapons`) | done | |
| `FlightMovement` | `scripts/dock.gd` (`Flight`) | done | tiles in the air can be reached with the keyboard too |
| `Initiative` | `scripts/order.gd`, `scripts/questions.gd` (tied heroes) | done | |
| `PartyPortraitBar` | `scripts/party.gd` | done | |
| `CombatLogPanel` | `scripts/record.gd` | done | the filter is new; lines of the story included |
| `TargetHoverCard` | `scripts/hover.gd`, `scripts/preview.gd` | done | |
| `HelpOverlay` | `scripts/help.gd` | done | |
| `AudioControls` | `scripts/corner.gd`, `scripts/settings.gd`, `scripts/sounds.gd` | done | |
| `SceneReadiness` | `scripts/autoplay.gd` | not needed | evidence for tests in the browser; the scripted player does this here |
| `StartupCredits`, `MainMenu`, `FrameShell` | `scripts/menus.gd` | done | "Quit" is new |
| `ScenarioSelect` | `scripts/menus.gd` | done | |
| `PartySelect` | `scripts/menus.gd` | done | |
| `SavedParties` | `scripts/menus.gd` | done | the next adventure is chosen with buttons instead of a list to unfold |
| `LoadGame` | `scripts/menus.gd` | done | |
| `CharacterCreator`, `ScoreAllocation`, `SpellPicker` | `scripts/creator.gd`, `hero_draft.gd` | done | the step "Appearance" (`look_page.gd`) with body and head of the hero's own does not exist in the browser version; it shows such a hero with the portrait |
| `AppearancePicker` | `scripts/creator.gd` (`_confirm`) | done | choice of a portrait; "Request custom art" is left out by the owner's decision |
| `CharacterSummary`, `CharacterPortrait` | `scripts/hero_sheet.gd`, `entry.gd` | done | |
| `LevelUpPanel`, `SpellChoicesPanel` | `scripts/level.gd`, `level_draft.gd`, `spell_pick.gd` | done | |
| `LocationViewport` | `scripts/place.gd` | done | |
| `WorldHUD` | `scripts/story.gd`, `scripts/defeat.gd` | done | for both adventures, also during a fight. The small picture of the place is left out, because the large one is behind it |
| `SiteMap` | `scripts/site_map.gd` | done | |
| `EquipmentPanel` | `scripts/gear.gd` | done | a large sheet over the picture instead of a long list in the column |
| `CampaignSaves`, `CampaignManualSaves`, `CampaignSaveGame` | `scripts/menus.gd` | done | automatic, with a name, in the middle of a fight, going on with an interrupted fight or back to the moment before it |
| `CampaignHUD`, `DistrictScene`, `CampaignSiteMap` | `scripts/district.gd`, `camp.gd`, `place.gd`, `site_map.gd`, `gear.gd` | done | commissions, supplies, spells, trade and regions are sheets over the picture, as the dialogs of the browser version; lists to unfold are rows of buttons |
| `QuietRoom` | `scripts/walk.gd` | done | the room stays visible while the server works out the next one, with a note; walls the party has not seen yet are not drawn, because the server does not list them |
| `RegionalArcsLauncher` | `scripts/camp.gd` (`Regions`) | partly | all regions are listed with picture, levels and text; Borders, Legacy, Ostrobard, Raven, Vasan, Smoking Bay, Dragon Mountain, Western Wilds, Southern Frontier, Greywoods & Halfling Shire and Northeast Wilds & Crimson Hills can be entered, while Castle Intrigue & Deeper Undercastle remains locked |
| `RegionalArcPanels`, `regions/shared`, `regions/index`, `lib/regional-launch.ts`, `ArcCombatOverlayBanner` | `scripts/region.gd`, `district.gd`, `corner.gd` (`_region`) | done | once for all regions; the ledger is a row of pages instead of a long list |
| `regions/BordersArcWorkspace` | `scripts/borders.gd` | done | asks before the way to part 2, which cannot be taken back |
| `regions/LegacyArcWorkspace` | `scripts/legacy.gd` | done | says only as much about the rumor as the party knows; the rule for scrolls is given as the rules have it |
| `regions/OstrobardArcWorkspace` | `scripts/ostrobard.gd` | done | tags wrap cleanly inside the picture; Heartland Warrant Sealed stands below the scene description |
| `regions/RavenArcWorkspace` | `scripts/raven.gd` | done | 1807 HQ levers follow server `active_hq_levers`; human-readable document names and clean encounter/knowledge labels; indoor light for cave, hall and sanctum |
| `regions/VasanArcWorkspace` | `scripts/vasan.gd` | done | `Succession & fleet` (toned claimant statuses, Egil's bounded fleet, Kostbera's omens), `Factions & lore`, `Clocks & chart` (dormant notes, clean chart caption), ending box when distinct from description, indoor light for Castle Taldane Mead-Hall |
| `regions/SmokingBayArcWorkspace` | `scripts/smoking_bay.gd` | done | lunar & Viz picture tags (amber Full Moon pill without duplicate text), metric depths, warm orange `Underwater readiness` cautions box (`Region.cautions`), `Viz, lunar & sites` / `Factions & lore` / `Clocks & chart` (teal clock bar, dormant notes, clean `"Smoking Bay"` chart caption), `water_breathing` icon for `amphibious`, live underwater 3D sea lighting & combat banner. Six native bespoke sprites (`water_elemental` 2×2 / 3×3 maelstrom, `dragon_turtle` 4×4, `giant_sea_serpent` 3×3, `crystalline_skeleton` 3×3, `azure_king`, `sapphire_enchantress`); creatures in `SMOKING_BAY_STANDIN_KINDS` borrow verified stand-ins (in live encounters: `hunter_shark` & `chuul` → `giant_crab` 2×2, `giant_octopus` → `black_pudding` 2×2, `merrow` → `troll` 2×2, `lord_travvarn` → `vasan_berserker`, `archon_devers` → `cleric`; plus catalog stand-ins `reef_shark` → `giant_crab`, `giant_shark`/`plesiosaurus` → `hydra`, `merfolk_skirmisher`/`king_neptar` → `vasan_huscarl`, `smoking_bay_mermaid` → `coven_warlock`, `harpy` → `specter`, `archmage` → `elf_mage`, `stone_golem` → `awakened_tree_natural`) |
| `regions/DragonMountainArcWorkspace` | `scripts/dragon_mountain.gd` | done | wrapping picture tags (Part 1/Part 2, hex, gold/XP, rations/Viz, plus up to five conditional tactical buffs), `Sites & gear` (6-site ledger with clean labels, expedition stock, cross-arc intel badges, Rumor 6 status), `Factions & lore`, `Clocks & map` (amber clock bar, clean `"Dragonbone Peaks & Smoking Bay"` caption), `Dragonbone & Mountain Chronicle Sealed` ending box, indoor stone flooring & room lighting for Dragonbone Caverns (`2105`), airborne `flight_altitude_feet` elevation with drop-line (`figure.gd`), and `Signs.LIKE` status icons on portraits and vitals. All **9/9** Dragon Mountain combatants use bespoke 4-pose 8-direction sprites (`red_dragon` scaling dynamically across 2×2 Young, 3×3 Dakack, and 4×4 Scytheback footprints, `wyvern`, `manticore`, `chimera`, `gargoyle`, `naomi`, `dryad`, `wizard_of_the_isle`, `cee_three` 2×2); no Dragon Mountain combatant borrows a stand-in |
| `regions/WesternWildsArcWorkspace` | `scripts/western_wilds.gd` | done | wrapping picture tags (Part 1/Part 2, hex, gold/XP, rations & Shared Viz, plus up to five conditional tactical buffs: `Acid Resistance Armed`, `Thunder-Chime Bomb Primed`, `Viz-Alloy / +1 Edge`, `Sword of Law Blessing`, `0616 Gorge Bridged (<method>)`), 6 action groups (`Tactical preparation`, `Actions`, `Oldan Hold Viz market & Bolzak craft`, `Oldan Hold quartermaster`, `Western frontier routes`, `Rest`), `Sites & Viz` (9-site ledger with clean labels, Shared Viz ledger & forms, Bolzak Craft commissions owned, supply stock), `Factions & lore`, `Clocks & map` (amber clock bar, clean `"Western Wilds & Oldan Hold"` caption), `Western Wilds & Northern Company Chronicle` ending box, indoor stone flooring & room lighting for Daur Anthar Viz-Forge (`0105`), and `Signs.LIKE` icons (`ww_acid_res`, `ww_viz_alloy_edge`, `frightful_presence`). All **7/7** new Western Wilds creatures use bespoke 4-pose 8-direction sprites (`black_dragon` with `light` cutout mode scaling dynamically across 2×2 Young and 3×3 Adult footprints, `earth_elemental` 2×2, `giant_boar` 2×2 quadruped, `hobgoblin_warlord`, `kobold_warrior`, `lake_king`, `nixie`) alongside existing bespoke `goblin_spear`, `goblin_club_shield`, and `gargoyle`; no Western Wilds combatant borrows a stand-in |
| `regions/SouthernFrontierArcWorkspace` | `scripts/southern_frontier.gd` | done | wrapping picture tags (up to 9 simultaneous pills: Part 1/Part 2 + hex, gold/XP, rations & Shared Viz, 28-day Lunar Calendar badge highlighted indigo on Full Moon, plus up to five conditional tactical buffs: `Fire-Ward Oil Armed`, `Silvered Moon-Oil Armed`, `Giant-Bane Kit Armed`, `Bog-Waders Armed`, `Smuggler Tide Chart`), 6 action groups (`Tactical preparation`, `28-day lunar calendar & rites`, `Actions`, `Norbury Castle quartermaster`, `Southern Frontier & Tave routes`, `Rest`), `Sites & lunar` (6-site ledger with clean labels, Lunar Calendar / `1309 Stone Link` / `All-Race Rites` status, supply stock), `Factions & lore`, `Clocks & map` (amber clock bar, clean `"Southern Frontier & Swamp Monolith"` caption), `Southern Frontier & Swamp Monolith Chronicle` ending box, live daylight → Full-Moon scene/narration/dual-portrait swap at `1709`, outdoor lighting across all 6 coastal/marsh/foothill scenes, and `Signs.LIKE` icons (`sf_fire_ward`, `sf_silver_edge`, `sf_giant_bane`, `sf_bog_waders`, `weretiger_curse`, `hill_giant_trash_lob`/`poisoned`, `pirate_charm`/`charmed`, `prone`). All **3/3** new Southern Frontier creatures use bespoke 4-pose 8-direction sprites (`hill_giant` 3×3 Huge, `weretiger` 2×2 Large, `shelleater_chief` 1×1 Small) alongside existing bespoke `chimera`, `kobold_warrior`, `bandit_short_sword`, and `river_bandit`; no Southern Frontier combatant borrows a stand-in |
| `regions/GreywoodsShireArcWorkspace` | `scripts/greywoods_shire.gd` | done | wrapping picture tags (up to 10 simultaneous pills: Part 1/Part 2 + hex in emerald, gold/XP, rations & Shared Viz, dynamic cyan/slate Stardell Falls badge `Behind the Falls · Temple of Silvanus` vs `Twin Grey-Stone Towers & 40-ft Falls` converted to `12-m`, conditional `Rumor 03 Confirmed (Planar Rift)` / `Rumor 04 Refuted` badges, and up to four conditional tactical buffs: `Stardell Mist-Flask Armed`, `Ashdown Antivenom Armed`, `Grey Ash-Ward Armed`, `Holbein Quicklime Kit Armed`), 6 action groups (`Tactical preparation`, `Stardell Falls & Temple of Silvanus`, `Actions`, `Greenton & Sack outfitter`, `Shire, Greywoods & Rednut routes`, `Rest`), `Sites & Viz` (6-site ledger with clean labels, Shared Viz / Silvanus Sanctuary / Holbein Painting Commission / Rumor 03 & 04 / supply stock), `Factions & lore`, `Clocks & map` (emerald `#10B981` clock bar, clean `"Greywoods, Stardell Falls & Halfling Shire"` caption), `Greywoods & Halfling Shire Chronicle` ending box, live behind-the-falls Silvanus sanctuary view swap at `0804` with wrapping title layout (`district.gd`), outdoor lighting across all 6 scenes, and `Signs.LIKE` icons (`gw_viz_flask`/`stardell_mist_ward`, `gw_antivenom`/`ashdown_antivenom`, `gw_ash_ward`/`grey_ash_ward`, `gw_alkali_lime`/`alkali_ooze_ward`, `burning`, `grappled`, `restrained`). All **3/3** new Greywoods Shire bespoke sprites use 4-pose 8-direction sheets (`fire_elemental` 2×2 Large and `salamander` 2×2 Large cut in `"flame"` mode, `giant_constrictor_snake` 3×3 Huge) alongside existing bespoke `ochre_jelly`, `black_pudding`, `griffon`, `hippogriff`, `bandit_short_sword`, and `river_bandit`; per `GREYWOODS_SHIRE_SPRITE_KINDS`, `giant_venomous_snake` and `swarm_of_venomous_snakes` (`1×1` Medium) reuse `giant_constrictor_snake`, scaling cleanly in `figure.gd` to differentiate `3×3` Huge constrictors from `1×1` Medium vipers and swarms |
| `regions/NortheastWildsArcWorkspace` | `scripts/northeast_wilds.gd` | done | wrapping picture tags (up to 11 simultaneous pills: Part 1/Part 2 + hex in rose, gold/XP, rations & Shared Viz, 28-day Lunar Calendar badge highlighted indigo on Full Moon, dynamic cyan/amber `2401` badge `Queen's Chamber · Buried 10'×10'×10' Cube` vs `Half-Mile River-Valley Ant Warrens` converted to metric `3×3×3 m` and `750-meter` via `metric.gd`, conditional `Rumor 18 Refuted (20/20)` and `Pixie Pollen-Musk` badges, and up to four conditional tactical buffs: `Moon-Ward Salts Armed`, `Silvered Bells Armed`, `Formic Ant-Balm Armed`, `Pitch-Torch Brand Armed`), 7 action groups (`Tactical preparation`, `28-day lunar calendar & curse`, `Queen's Chamber & Buried 10' Cube` shown in metric, `Actions`, `Crimson Hills field outfitter`, `Crimson Hills & wild north routes`, `Rest`), `Sites & Viz` (4-site ledger with clean labels, Lunar Calendar / 1-in-20 Ant Egg Viz / Rumor 18 / 2201 Raven Log / 1309–1709 Stone Link / supply stock), `Factions & lore`, `Clocks & map` (rose `#F43F5E` clock bar, clean `"Northeast Wilds & Crimson Hills"` caption), `Northeast Wilds & Crimson Hills Chronicle` ending box, all 3 dynamic scene/portrait swaps (`2306` relieved ravine, `2201` Full-Moon curse with dual portraits, `2401` river-valley ↔ Queen's Chamber toggle with dual portraits), indoor stone flooring & room lighting for subterranean `loc.bmnw.ant_warrens_2401` (`2401_ant_queen_chamber` & `2401_cube_sentinel`), and `Signs.LIKE` icons (`nw_moon_salts`/`moon_ward_salts`, `nw_pixie_bells`/`pixie_honey_bells`, `nw_ant_balm`/`formic_ant_balm`, `nw_cold_iron_pitch`/`pitch_flame_brand`, `horrific_visage`/`frightened`, `stone_golem_slow`/`slowed`). All **5/5** new Northeast Wilds bespoke sprites use 4-pose 8-direction sheets cut cleanly in `"light"` mode (`pixie_sprite` 1×1 Tiny, `treant` 3×3 Huge, `cursed_ghost` 1×1 Medium, `giant_ant` 2×2 Large, `stone_golem` 2×2 Large) alongside existing bespoke `king_suduk`, `orc_warrior`, `wraith`, and `wight`; per `NORTHEAST_WILDS_SPRITE_KINDS`, `3×3` Huge `giant_ant_queen` reuses `giant_ant`, scaling cleanly in `figure.gd` to differentiate the `3×3` Huge Queen from `2×2` Large Acid-Spitting Soldiers and Mandible Guards |
| `LookTuningPanel`, `SoundTestDrawer` | | not needed | tools for developers |

## Functions of `lib/api.ts`

| Browser | Godot (`scripts/link.gd`) | State |
|---|---|---|
| `initGame` | `begin` | done |
| `fetchGameState` | `fetch` | done |
| `sendAction` | `act` | done |
| `formatApiErrorDetail` | `_why`, `_said` | done; bare codes are put into sentences |
| `queryValuesFromSearch`, `normalizeAdventureId`, `adventureIdFromSearch`, `checkIdFromSearch` | `--start` on the command line | not needed (address line of the browser) |
| `fetchParties`, `createParty`, `renameParty` | `ask` in `scripts/menus.gd` | done |
| `startPartyAdventure`, `importPartySave` | `ask` in `scripts/menus.gd` | done |
| `fetchCharacterOptions`, `fetchSpellOptions`, `previewCharacter`, `fetchAppearances`, `fetchCharacters`, `createCharacter` | `ask` in `scripts/creator.gd`, `menus.gd` | done |
| `fetchScenarios`, `startGame`, `fetchSaves` | `start`, and `ask` in `scripts/menus.gd` | done |
| `loadSave`, `writeSave` | `ask` in `scripts/menus.gd`, `scripts/game.gd` | done |
| `fetchCampaigns`, `createCampaign`, `resumeCampaign`, `setLiveCombatAutosave`, `fetchCampaignManualSaves`, `saveCampaignGame`, `loadCampaignManualSave` | `ask` in `scripts/menus.gd` | done |
| `sendCampaignIntent`, `sendCampaignCombat`, `fetchQuietMovement` | `intend`, `act`, `open_room` | done |
| `fetchActiveCampaign` | | not needed: every window of the Godot version has a session of its own, which ends with it |

The way of talking to the server (`lib/sessionTransport.ts`: headers, one request at a time, repeating, 409) is in `scripts/link.gd`, what a click means (`lib/arena-pointer.ts`, `app/hooks/useArenaInput.ts`) in `scripts/clicks.gd`, the keyboard on the map (`lib/arena-focus.ts`) in `scripts/keys.gd`, the parts of a chance (`lib/targetPreview.ts`) in `scripts/preview.gd`. `tests/same_choices.mjs` compares these and every button with the browser's own code; `tests/same_sounds.mjs` does the same for the sounds of blows, shots and steps.

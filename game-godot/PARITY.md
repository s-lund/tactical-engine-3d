# Browser version and Godot version side by side

Every component of `map-visualizer/components` and every function of `map-visualizer/lib/api.ts`.
**done**: does the same · **partly**: what is missing is named · **open**: not begun · **not needed**.
"Step" is the step of `prompts/1-game-to-godot.md` that brings the rest. As of step 2 (25 December 2026).

## Components

| Browser | Godot | State | What is missing |
|---|---|---|---|
| `BattleScene` | `scripts/battle.gd`, `scripts/stage.gd` | partly | areas, weather, light by landscape (step 3) |
| `IsometricCamera` | `scripts/stage.gd` | partly | quarter turns, zoom and moving are there; limits and "fit to map" of the browser to compare (step 3) |
| `BattleLighting` | `scripts/stage.gd`, `shaders/surround.gdshaderinc` | partly | one daylight only; dim, dark, night (step 3) |
| `DynamicLightPool` | `scripts/lamp.gd` | partly | lanterns; torches, webs on fire, lights of spells (step 3) |
| `LayeredComposer`, `LayeredRenderPass` | `scripts/finish.gd` | done | Godot sorts by real depth, so two passes are not necessary |
| `OcclusionSystem` | `scripts/battle.gd` (`_thin`) | done | |
| `TacticalVisibility` | `scripts/marks.gd`, `shaders/marks.gdshader` | partly | soft edge as in the browser to compare (step 3) |
| `TerrainGround` | `scripts/stage.gd`, `shaders/ground.gdshader` | partly | one clearing for every fight; landscapes, rooms, water, heights, difficult ground (step 3) |
| `TerrainScatter` | `scripts/stage.gd` (tufts) | partly | scatter by landscape, forest around the map (step 3) |
| `PitShaft` | | open | step 3 |
| `MeasuredStructures` | | open | step 3 |
| `GridTiles` | `scripts/marks.gd` | partly | cover, difficult ground, tiles of heights (step 3) |
| `TacticalMarkers` | `scripts/marks.gd`, `scripts/figure.gd` | partly | selected, active, target; focus of the keyboard (step 4) |
| `PathPreview` | `scripts/marks.gd` (`way`) | partly | the way as dots; costs and warnings (step 3) |
| `MeasuredAbilityArea` | | open | areas are shown as tiles only (step 3) |
| `SpriteBillboard` | `scripts/drawing.gd`, `scripts/model.gd`, `scripts/actor.gd` | partly | flying at a height is placed but not shown with a line to the ground (step 3) |
| `UnitStatusIcons` | | open | conditions are named on the hover card only (step 3) |
| `ProjectileBillboard` | `scripts/bolt.gd` | done | |
| `ImpactVfx` | `scripts/actor.gd` (`flash`) | partly | the struck one flashes; sparks and light (step 3) |
| `CombatVfxLayer` | | open | step 3 |
| `DamageNumbers` | `scripts/numbers.gd` | done | |
| `BattleDecals` | | open | step 3 |
| `TurnBanner` | | open | step 3 |
| `ReactionSpotlight` | | open | step 3 |
| `PersistentAreas`, `NativeWebObject`, `AuthoredObject` | | open | step 3 |
| `WeatherRain`, `AmbientParticles`, `AmbientMist` | | open | step 3 |
| `HitPointMaximumLoss` | | open | step 4 |
| `BattleHUD` | `scripts/hud.gd` | partly | simple controls for the sandbox: actions, spells, end turn, cancel; the rest in step 4 |
| `CombatActionBrowser` | `scripts/hud.gd` (`_bottom`) | partly | buttons in a row; groups, slots, targets for several (step 4) |
| `CombatDecision` | `scripts/hud.gd` (`_middle`) | partly | options and shares; special forms (step 4) |
| `CombatWeaponSets` | | open | step 4 |
| `FlightMovement` | | open | step 4 |
| `Initiative` | `scripts/hud.gd` (`_order`, order of tied heroes) | partly | order of ties by buttons; keyboard (step 4) |
| `PartyPortraitBar` | | open | step 4 |
| `CombatLogPanel` | `scripts/hud.gd` | partly | text; folding and filter (step 4) |
| `TargetHoverCard` | `scripts/hud.gd` (`look_at_unit`) | partly | hit points, armour, conditions, chance to hit; parts of the chance (step 4) |
| `HelpOverlay`, `AudioControls` | | open | steps 4 and 5; sounds are fetched already (`art/sfx`) |
| `SceneReadiness` | `scripts/autoplay.gd` | not needed | evidence for tests in the browser; the scripted player does this here |
| `StartupCredits`, `MainMenu`, `ScenarioSelect`, `FrameShell` | | open | step 5 |
| `PartySelect`, `SavedParties`, `LoadGame` | | open | step 5, loading and saving step 6 |
| `CharacterCreator`, `ScoreAllocation`, `SpellPicker`, `AppearancePicker`, `CharacterSummary`, `CharacterPortrait` | | open | step 5 |
| `LevelUpPanel`, `SpellChoicesPanel` | | open | step 6 |
| `LocationViewport`, `WorldHUD`, `SiteMap`, `EquipmentPanel` | | open | step 6 |
| `CampaignSaves`, `CampaignManualSaves` | | open | step 7 |
| `CampaignHUD`, `DistrictScene`, `QuietRoom` | | open | step 7 |
| `RegionalArcPanels`, `regions/BordersArcWorkspace`, `regions/LegacyArcWorkspace`, `regions/RavenArcWorkspace`, `regions/SmokingBayArcWorkspace`, `regions/VasanArcWorkspace`, `regions/shared`, `regions/index` | | open | step 7 |
| `LookTuningPanel`, `SoundTestDrawer` | | not needed | tools for developers |

## Functions of `lib/api.ts`

| Browser | Godot (`scripts/link.gd`) | State |
|---|---|---|
| `initGame` | `begin` | done |
| `fetchGameState` | `fetch` | done |
| `sendAction` | `act` | done |
| `formatApiErrorDetail` | `_why` | done |
| `queryValuesFromSearch`, `normalizeAdventureId`, `adventureIdFromSearch`, `checkIdFromSearch` | `--start` on the command line | not needed (address line of the browser) |
| `fetchParties`, `createParty`, `renameParty`, `startPartyAdventure`, `importPartySave` | | open (steps 5 and 6) |
| `fetchCharacterOptions`, `fetchSpellOptions`, `previewCharacter`, `fetchAppearances`, `fetchCharacters`, `createCharacter` | | open (step 5) |
| `fetchScenarios`, `startGame`, `fetchSaves`, `loadSave`, `writeSave` | | open (steps 5 and 6) |
| `fetchCampaigns`, `fetchActiveCampaign`, `createCampaign`, `resumeCampaign`, `setLiveCombatAutosave`, `sendCampaignIntent`, `sendCampaignCombat`, `fetchQuietMovement`, `fetchCampaignManualSaves`, `saveCampaignGame`, `loadCampaignManualSave` | | open (step 7) |

The way of talking to the server (`lib/sessionTransport.ts`: headers, one request at a time, repeating, 409) is in `scripts/link.gd`, what a click means (`lib/arena-pointer.ts`) in `scripts/clicks.gd`. `tests/same_choices.mjs` compares the second with the browser's code, tile by tile.

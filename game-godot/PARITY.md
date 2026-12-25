# Browser version and Godot version side by side

Every component of `map-visualizer/components` and every function of `map-visualizer/lib/api.ts`.
**done**: does the same · **partly**: what is missing is named · **open**: not begun · **not needed**.
"Step" is the step of `prompts/1-game-to-godot.md` that brings the rest. As of step 4 (25 December 2026).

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
| `BattleHUD` | `scripts/hud.gd`, `dock.gd`, `corner.gd` | partly | the fight is complete; the button "Menu" comes with step 5, supplies and what belongs to a campaign with steps 6 and 7 |
| `CombatActionBrowser` | `scripts/dock.gd` (`Drawer`), `card.gd` | done | |
| `CombatDecision` | `scripts/questions.gd` | done | |
| `CombatWeaponSets` | `scripts/dock.gd` (`_weapons`) | done | |
| `FlightMovement` | `scripts/dock.gd` (`Flight`) | done | tiles in the air can be reached with the keyboard too |
| `Initiative` | `scripts/order.gd`, `scripts/questions.gd` (tied heroes) | done | |
| `PartyPortraitBar` | `scripts/party.gd` | done | |
| `CombatLogPanel` | `scripts/record.gd` | done | the filter is new; lines of the story come with step 6 |
| `TargetHoverCard` | `scripts/hover.gd`, `scripts/preview.gd` | done | |
| `HelpOverlay` | `scripts/help.gd` | partly | the fight; the rest with step 5 |
| `AudioControls` | `scripts/corner.gd`, `scripts/settings.gd`, `scripts/sounds.gd` | done | |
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

The way of talking to the server (`lib/sessionTransport.ts`: headers, one request at a time, repeating, 409) is in `scripts/link.gd`, what a click means (`lib/arena-pointer.ts`, `app/hooks/useArenaInput.ts`) in `scripts/clicks.gd`, the keyboard on the map (`lib/arena-focus.ts`) in `scripts/keys.gd`, the parts of a chance (`lib/targetPreview.ts`) in `scripts/preview.gd`. `tests/same_choices.mjs` compares these and every button with the browser's own code; `tests/same_sounds.mjs` does the same for the sounds of blows, shots and steps.

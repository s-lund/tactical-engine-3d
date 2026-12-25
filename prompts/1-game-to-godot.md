# Move the game to Godot, with 3D battle maps

Work in `C:\Users\big10\projects\tactical-engine-3d`. All paths below start there.

## What I want

Today the game runs in the browser (`map-visualizer/`, Next.js and React Three Fiber) and draws its battle maps with flat sprites. Build the whole game anew in Godot 4.7.2: menus, character creator, story, exploration and fights, the battle maps with 3D models. **The goal is one game that people download, install and play**, on a computer without Python, Godot or any of our project files.

- **The Python server stays the boss.** `engine-backend/` keeps deciding rules, paths, turns, hits, sight, story, prices and saves. Godot shows its state and sends the player's choices, nothing more. In the installed game it is packed inside and runs unseen in the background.
- **3D where a model exists, sprite where it does not.** 23 of the 80 kinds of figures and scenery are finished in 3D. The others stand on the map as their sprites, so every fight works from the first day. More models are made in a separate job. **This job makes no 3D models.** It takes the finished ones, and if one has a fault, write it down for the other job.
- **The sprites stay for good.** So far they look better than the 3D models. They are the reference for improving the models, version after version, so nobody deletes, changes or overwrites them, not even when a kind has its model.
- **The browser version is only a reference while we build.** It is not part of the game that people install. Leave it as it is and working until Godot can do everything. Only I decide when it goes.

This is too much for one session. Follow "Order of work" below, **stop wherever it says stop and show me the result**, and keep `game-godot/PROGRESS.md` so that a new session can go on with only this prompt and that file.

## Before anything else: the 3D workshop moves in

Our 3D bodies, gear, movements, tools and skills were made in another project, `C:\Users\big10\projects\3d-test`. **When both jobs are done, `tactical-engine-3d` needs nothing from there any more:** not for playing, not for building the game, and not for improving models or making new ones.

So the workshop moves to `workshop-3d/` in this project first. This section is the same in both prompts, and whichever job starts first does it:

- `workshop-3d/MOVED.md` exists: done, go on with your job.
- `workshop-3d/` exists without that file: the other job is still at it. Do not touch it, and tell me.
- Neither exists: do it now, as follows. Paths in this section start in `3d-test`, and after copying in `workshop-3d/`.

| What | How |
|---|---|
| Copy, do not move | `3d-test` stays untouched. After this step nobody reads from it again |
| Same layout | The same folders inside `workshop-3d/` as in `3d-test`, `.claude/skills` included. The tools find each other that way. All of it is 28 GB, about 4 GB of that caches and logs. Leave out only what nobody needs, and list it. `bodies/work/*/body.npz` **is** needed |
| Drawings | `battle-map/tools/sprites.py`, `battle-map/tools/scenery/kit.py` and `monsters/wolf/views.py` (with a copy in `library/monsters/wild_shape_wolf/source`) read the drawings of an older project, `tactical-engine`. Let them read `assets/sprites` of this one. The drawings are the same in both, all 5,965 files |
| Names | `patterns/dnd` gets another name, and so does everything that refers to it. The name also stands in some READMEs, skills and JSON files. It is not allowed in this project |
| My wishes | Claude's notes on what I like and what I decided lie in `C:\Users\big10\.claude\projects\C--Users-big10-projects-3d-test\memory`. A session in this project does not see them. Put what matters for further work into `workshop-3d/WISHES.md`, and read that file before you make anything |
| These prompts | Copy both into `prompts/` of this project |
| Git | **The repository is public.** Put `workshop-3d/` into `.gitignore` as a whole. Then propose what goes in later (code, skills and recipes have only about 6 MB) and where the large files are kept safe, and wait for my yes. Mind that `.gitignore` leaves out every folder called `out/`, so also `bodies/out`. The photos in `reference/photos` and `patterns/photos` belong to shops: never into the repository, never into the game |

### What is finished is copied, never made again

These exist, are finished, and are used as they are:

| What | How many |
|---|---|
| Figures | 6 heroes, 6 monsters, 12 pieces of scenery |
| Single pieces: clothes, armour, belts, weapons, shields, hair | 136, and 19 whole outfits fitted to all bodies |
| Bodies and heads | 27 bodies; 3 faces with their sliders, hair and beards |
| Holds and fight movements | for 29 sets of weapons on all bodies, and the monsters' own movements |
| For the map | light copies of all figures and scenery, and cut sheets of their 23 sprites, in `battle-map/assets` |

- **Copy the files themselves.** Do not run the tools to make them again, even where that would be possible. Some were corrected by hand afterwards, and that would be lost. After copying, compare all files with the originals by checksum, apart from those changed on purpose.
- **Before you make anything, search** `library/catalogue.json`, `library/loadouts.json` and `bodies/out/gear.json`. New is only what is not there. If something is nearly right, take it and adapt a copy under a new name.
- **Converting is allowed**, for example packing movements into a GLB for Godot, as long as the original stays as it is.
- **Improving a finished asset** happens only when I say so, as a new version beside the old one.

### Check the move

With recorded file access: cut one sprite sheet, build one piece of gear, put together one person, build one monster, open the viewers. This only shows that the tools work, so **everything it makes goes into a temporary folder and is thrown away**; no finished file may change. Nothing may open a file in `3d-test` or in `tactical-engine`. Then write `MOVED.md`: what came along, what did not, which programs are needed (Blender 5.2 with the extension MPFB, Python with its packages, Godot 4.7.2), and how to repeat the check.

## Decisions already made

Tell me if one of them turns out to be wrong. Do not change it silently.

| Question | Decision |
|---|---|
| Where does it run? | As an installed program on Windows 10 and 11, 64 bit, with the Forward+ renderer. No web export. Other systems are not planned, but do not block them without need |
| Folder | `game-godot/` in the repository, language GDScript |
| Starting | Installed: one click in the start menu, no console window. While we build: `start.cmd`. In both cases Godot starts the server, waits until it answers, and ends only a server it started itself |
| Look of the battle map | Like the demo `workshop-3d/battle-map`, which I like: dusk light, dark outline around figures, soft shadows, scenery that sways and turns thin in front of figures |
| Look of menus and panels | Like the browser version: dark iron and parchment, the same fonts (Alegreya SC and Alegreya Sans, free licence), the same colours (`map-visualizer/app/globals.css`). Tidy up where Godot makes it easy, but do not design it anew |
| Story places | Stay painted pictures with text, dialogue and choices, as now. They do not become 3D places to walk through |
| Texts | Exactly those of the server and the browser version. A new text follows `.agents/rules/text-authoring.md` |
| Sprite rules | `docs/visualizer-invariants.md` calls its rules locked. For Godot I lift section 1 (how sprites stand on tiles). Sections 2 to 4 still hold in substance: the server's lists decide what is reachable or can be attacked, mouse and keyboard send the same choices, portraits stay in the controls and off the map |
| Saves | The format of characters, parties and saves stays the same, so those from the browser version can be taken over. The installed game keeps them in the player's own folder. An update or uninstalling never deletes them |
| Sprite or model? | A kind with a model is shown in 3D, unless its card says `"show": "sprite"`. I decide that for each kind after comparing. In the settings the player can switch figures and scenery to drawn, as F and G do in the demo. So all sprites are part of the installed game |
| Models in git | Leave them out for now (`.gitignore`). A script brings them in from `workshop-3d/`. The repository already has 2.3 GB of history. Ask me before you commit models or set up Git LFS. The installed game contains them, of course: the build takes them from the folder |

## Read first

| What | Why |
|---|---|
| `AGENTS.md`, `engine-backend/AGENTS.md`, `docs/visualizer-invariants.md`, `docs/deployment-contract.md` | The rules of this project. `PLAN.md` has 200 KB: read its beginning, search the rest |
| `map-visualizer/components/BattleScene.tsx` and what it imports | The list of everything the map has to show |
| `map-visualizer/app/page.tsx`, `app/hooks/`, `lib/api.ts`, `lib/campaign.ts` | Which screens there are, how one leads to the next, and every call to the server |
| `map-visualizer/lib/sessionTransport.ts`, `app/hooks/usePlaybackAck.ts`, `engine-backend/session_runtime.py` | How a client talks to the server |
| `engine-backend/models.py`: `GameState`, `Unit`, `MovePlayback`, `CombatPlayback`, `GameAction`, `WorldView`, `CharacterDraft`; `engine-backend/campaign_api_models.py` | The data |
| `workshop-3d/battle-map/README.md`, then `map.js`, `hero.js`, `drawing.js`, `ground.js`, `scenery.js`, `look.js` | The demo. It already solves sprites beside 3D, walking, outline and light, for three.js |
| `workshop-3d/library/README.md`, `workshop-3d/attacks/README.md` | The models and movements, and how they are used in Godot |
| `workshop-3d/attacks/godot/attacks.gd`, `workshop-3d/.claude/skills/weapon-holds/assets/godot/weapon_hold.gd` | Godot scripts that exist and were tested in 4.7.2 |
| `workshop-3d/character-creator/README.md`, `workshop-3d/bodies/README.md`, `workshop-3d/heads/README.md` | For step 5, part B, and step 8: heroes with a body, face and gear of their own |

Look at the demo as well: `workshop-3d/battle-map/start.cmd`, then http://127.0.0.1:8152/

## Facts, checked on 25 December 2026

**Size and view**
- **Players read metric** (owner's decision, 25 December 2026): meters, kilometers, kilograms, liters, with American spelling. Only the Godot version converts, when it shows a text (`game-godot/scripts/metric.gd`); rules, server and the browser version stay as they are.
- A tile is 1.5 units wide, and the models are in metres. A tile is 5 feet, so 1 unit = 1 metre and nothing needs scaling. Heights in feet × 0.3 give metres.
- `gridToWorld` in `map-visualizer/lib/gridCoords.ts` puts the middle of the grid at the origin.
- The camera is orthographic, looks down 39.3 degrees (`atan(18 / 22)`), starts at 45 degrees and turns in quarters with Q and E.
- A unit looks in one of eight directions (`facing`), and can cover up to 8 × 8 tiles (`footprint_w`, `footprint_h`).

**Talking to the server** (http://127.0.0.1:8000)
- Every request carries `X-Game-Session`, a UUID. The first `GET /game/state` with it creates the session. Keep the UUID in `user://`, so that a restarted window finds its game again while the server runs.
- Answers carry `X-State-Revision` and `X-Game-Incarnation`. Every changing request sends them back as `If-Match` and `X-Game-Incarnation`, with a new `X-Request-Id`. Send one at a time. After a broken connection, repeat with the same `X-Request-Id`.
- 409 means the state is out of date: fetch it again, do not guess.
- Choices go to `POST /game/action` as `{"action": {"type": "move", ...}}` and return the whole new state. Fights of a campaign go to `POST /campaigns/{id}/combat` instead.
- The server sends nothing by itself.

**Three ways to play, and they work differently**

| | Sandbox | Adventures | Campaign |
|---|---|---|---|
| Which | `sandbox` | `drowned_mill`, `hollowbeck` | `blackmarsh_opening` |
| Start | `POST /game/init` | `POST /game/start` with `scenario_id` and `party_ids` (ids of characters), or from a saved party `POST /parties/{id}/adventures` | `POST /campaigns` with `party_id` and `party_revision` |
| State | `GameState` | `GameState` with `world`: place, text, actions, dialogue, map, quests | `CampaignView`: `view`, `scene`, `maps`, `party`, `services`, `rest`, `regional_arcs`; in a fight `combat` holds a `GameState` |
| Choices | `/game/action` | `/game/action`, in the story with `{"type": "world", "action_id": ...}` | `/campaigns/{id}/intent`, in a fight `/campaigns/{id}/combat` |
| Saves | cannot be saved | `/saves`, by hand and by itself | Progress is kept by itself, `/campaign-saves` by hand. In the middle of a fight only if the player switches it on (`live_combat_autosave`) |

The list the player sees comes from `GET /game/adventures`.

**Movements the server asks for**
- `playback` in the state holds a walk or a blow whose result is already decided. Godot plays it, then confirms with `settle_move` or `settle_combat`, together with `playback_id` and `playback_epoch` beside `action`. The game waits until then.
- If the moving unit is hidden, nothing can be shown: confirm at once.
- Browser and Godot must never share one session: both would confirm, and one of them gets a 409.

**Starting a fight for testing** (tried out, the headers above too)
- `POST /game/init?encounter=attacking&approach=S` starts a sandbox fight on 15 × 15 tiles, beginning with the placing of the heroes. After `confirm_deployment` the server may first ask for the order of tied heroes (`initiative_ties`) or a decision (`pending_decision`). Until that is answered it refuses other actions with 400.
- `POST /game/init?troll_demo=true` puts one kind on the map. `SPECIAL_DEMOS` in `engine-backend/demo_catalog.py` lists the others.

**Finished in 3D**

| Group | Kinds |
|---|---|
| Heroes | `fighter`, `barbarian`, `cleric`, `ranger`, `mage`, `elf_rogue` |
| Monsters | `goblin_spear`, `goblin_club_shield`, `goblin_shaman`, `orc_warrior`, `troll`, `wild_shape_wolf` |
| Scenery | `oak_tree`, `birch_tree`, `pine_tree`, `round_shrub`, `thorny_hedge`, `dead_scrub`, `huge_boulder`, `mossy_cobble`, `cracked_menhir`, `grain_sacks`, `hanging_lantern` (use the model `lantern_post`) |

Take the light copies in `workshop-3d/battle-map/assets` (50,000 to 330,000 triangles, 4 to 22 MB). The full ones in `workshop-3d/library/` have up to 890,000 triangles and show nothing more on a map.

**What is still missing in the models**
- The light copies have **no movements inside**. Heroes and monsters have them in a JSON file next to the model. Only the bodies in `workshop-3d/bodies/out/attacks` also have them as GLB; `workshop-3d/attacks/tools/godot.py` shows how to write that.
- **Standing and walking are not clips at all.** `hero.js` works them out while it runs. Port that or turn it into clips.
- There is **no movement for casting a spell.** The sprites use their attack picture for spells too. Do the same for now.
- The shade in the folds of the monsters, and between leaves, is stored as vertex colours. Without them they look flat and too bright.

## Folder for the models

The job that makes new models delivers in the same form, so keep to it exactly. Each kind has a folder `game-godot/models/<kind>/`, named as in `UnitKind` in `engine-backend/models.py`:

| File | Contents |
|---|---|
| `<kind>.glb` | Light figure in metres, y up, origin on the ground between the feet, front towards +z. Movements inside: `idle`, `walk`, `attack` (more: `attack_2`, ...), `cast`, `defend`, `hit`, `down`, `rise`. What does not exist is left out |
| `<kind>.json` | Card, see below |

```json
{
  "kind": "troll", "title": "Troll", "height_m": 2.53, "footprint": [2, 2], "triangles": 123630,
  "version": 1, "source": "workshop-3d/library/monsters/troll",
  "sprite": "enemies/troll/troll", "show": "3d",
  "animations": {"attack": {"title": "Claws", "seconds": 2.05, "hit": [0.9]}, "down": {"seconds": 1.8, "lies": 1.5}},
  "points": {"shoot": {"bone": "hand_r", "at": [0, 0, 0.1]}},
  "vertex_shade": true
}
```

`hit` says when a blow lands, `lies` from when on a fallen figure lies still, `points` where an arrow, spell or flame begins. `version` goes up with every improved model, `sprite` is the folder of its reference in `assets/sprites`, and `show` is `3d` or `sprite`. The numbers above are only an example.

There is no common list of models. Godot looks which folders exist. **No folder, or `"show": "sprite"`, means: draw the sprite.** This way a new model appears on the map without a change to the code.

## What the battle map has to show

| Area | Today in |
|---|---|
| Ground: landscapes, rooms, water, difficult ground, raised ground, pits, walls that open towards the camera | `TerrainGround`, `TerrainScatter`, `PitShaft`, `MeasuredStructures` |
| Marks: reachable, attackable, selected, active, placing of heroes, cover, spell areas, path | `GridTiles`, `TacticalMarkers`, `PathPreview`, `MeasuredAbilityArea` |
| Light and sight: bright, dim, dark, seen, once seen, torches | `BattleLighting`, `DynamicLightPool` |
| Figures: standing, walking, flying at a height, large ones, fallen ones, signs for conditions | `SpriteBillboard`, `UnitStatusIcons` |
| Blows: projectiles, flashes, numbers, traces on the ground, announcement of turns, reactions | `ProjectileBillboard`, `ImpactVfx`, `CombatVfxLayer`, `DamageNumbers`, `BattleDecals`, `TurnBanner`, `ReactionSpotlight` |
| Lasting spells and objects: fog, webs, the cabinet | `PersistentAreas`, `NativeWebObject`, `AuthoredObject` |
| Weather and sound | `WeatherRain`, `AmbientParticles`, `AmbientMist`, `lib/audioEngine.ts`, files in `public/sfx` |
| Controls: actions, spells, decisions, initiative, weapons, party portraits, log, hover card | `BattleHUD`, `CombatActionBrowser`, `CombatDecision`, `Initiative`, `CombatWeaponSets`, `FlightMovement`, `PartyPortraitBar`, `CombatLogPanel`, `TargetHoverCard` |

## What the rest of the game has to show

| Area | Today in |
|---|---|
| Start: credits with the prescribed text from `NOTICE`, word for word; main menu; choice of adventure | `StartupCredits`, `MainMenu`, `ScenarioSelect`, `FrameShell` |
| Parties and saves: put together a party of up to four, rename, resume, save, load, automatic saves | `PartySelect`, `SavedParties`, `LoadGame`, `CampaignSaves`, `CampaignManualSaves` |
| Character creator in nine steps: name, species, class, background, scores, skills, equipment, spells, confirm | `CharacterCreator`, `ScoreAllocation`, `SpellPicker`, `AppearancePicker`, `CharacterSummary` |
| Growing: new level, choice of spells | `LevelUpPanel`, `SpellChoicesPanel` |
| Story of the two adventures: picture of the place, text, dialogue, actions, inventory, quests, documents, map | `LocationViewport`, `WorldHUD`, `SiteMap`, `EquipmentPanel` |
| Campaign: districts, trade, healing, rest, equipment, spells outside fights, room map with walking | `CampaignHUD`, `DistrictScene`, `QuietRoom` |
| Campaign regions: five areas with panels of their own | `RegionalArcPanels`, `regions/` (Borders, Legacy, Raven, Smoking Bay, Vasan) |
| Everywhere: party portraits, help, sound settings, less movement on request, messages when something fails | `PartyPortraitBar`, `HelpOverlay`, `AudioControls`, `lib/visualClock.ts` |

Not needed in Godot: the tools for developers `LookTuningPanel` and `SoundTestDrawer`.

## One game to install

What has to change so that it runs on other people's computers. The facts were checked in the code or measured.

| Point | Today | For the installed game |
|---|---|---|
| Python | The server needs Python 3.12 and six packages | Pack it into a program of its own, for example with PyInstaller. No console window |
| Files of the server | It also reads outside `engine-backend/`: `content/text`, `assets_index.json`, `docs/adventures/blackmarsh`, `rules/README.md`, and it checks that the pictures of the heroes exist in `assets/sprites/characters/player`. It finds them by its own place in the project | All of them go into the package, and the server has to find them there. Do not guess the list: record which files it opens |
| Where saves go | `engine-backend/data`, or the folder in `ENGINE_DATA_DIR` | The player's own folder. The program folder may be write-protected |
| Port | Always 8000 | A free port on 127.0.0.1 only, chosen at the start. No question from the firewall. A second start brings the open window forward |
| Ending | By hand | Closing or a crash of the game leaves no server behind. If the server crashes, the game says so and starts it again |
| **Updates** | Most saves survive a new version. But a campaign save made in the middle of a fight, or with a decision still open, only loads if every Python file of the server is exactly the same (`engine_fingerprint()` in `campaign_manual_saves.py`). The state before the fight stays available | As it is, every update breaks these saves, even one that changes no rule. Packed without `.py` files it is the other way round: the check no longer sees any difference, not even where the rules did change. Make a proposal, for example a version number for the rules, and wait for my yes. Until then the game warns before an update |
| Size | Pictures of the browser version 550 MB, the 23 light models 150 MB. The full drawings in `source_renders` have 1.4 GB | Only what the game shows goes in, so not `source_renders`. Tell me the size at every stop |
| Rights | `ASSETS.md` names fonts, sounds and ground, but not where sprites, portraits and paintings come from. The bodies are built on the MakeHuman base mesh | A list of everything in the package, with origin and licence, and whether it may be passed on. What is unclear you tell me, and do not settle it yourself. Credits in the game, licences of Godot and of the Python packages included |

## Order of work

**Step 1: Models in Godot.** Create the project and a script `game-godot/tools/import_models.py` that fetches the 23 finished kinds from `workshop-3d/`, packs their movements into the GLB and writes the cards. For all 80 kinds it also fetches the sprites, those with a model included. For the 23 finished kinds the cut sheets exist in `workshop-3d/battle-map/assets/sprites`; take those. Cut the others from `source_renders` as `workshop-3d/battle-map/tools/sprites.py` does, because the 256 pixel sheets look too coarse beside 3D. Then a showroom scene with all 80 kinds on tiles, and a **comparison**: one kind as sprite and as model side by side, on the same ground, in the same light, equally tall, from the map's camera, in all eight directions and every pose that has a drawing. One key swaps the two on the same spot. A script saves this as a picture for any kind; the job that makes the models uses it too.
*Done when:* every model plays every movement it has, no weapon hangs in the air, and sprites stand at the right height with a shadow, behind and in front of 3D figures as they should.

**Step 2: One whole fight.** Connection to the server, then the sandbox fight from placing the heroes to its end: select, walk, attack, end turn, enemies' turn, falling. Simple controls are enough. Weapon and number meet at the moment the blow lands.
Then pack exactly this much, with the server inside, as a first trial. If packing causes trouble, we want to know it now and not at the end.
*Done when:* I can play a sandbox fight to its end with the mouse, a script can do it alone, and the packed trial does the same from a folder outside the project. **Stop here and show me**, with the comparison pictures of all 23 models, so that I can choose sprite or model for each.

**Step 3: The rest of the battle map**, area by area after the first table above.

**Step 4: The rest of the controls in a fight**, including the keyboard. A whole fight has to work without the mouse, as in the browser.
*Done when:* every demo in `SPECIAL_DEMOS` can be played as in the browser. **Stop.**

**Step 5: Start, menus and character creator.** *(Changed on 25 December 2026: the player's own body and head moved here from step 8.)* From the start over credits and main menu to a new hero, a party and the start of a sandbox fight. The lists of parties and saves are there too; saving and loading itself comes with step 6, because the sandbox cannot be saved. The creator takes every choice, limit and reason from the server (`/meta/character-options`, `/meta/spell-options`, `/characters/preview`).

- **Part A: menus and creator.** The nine steps of the browser. The hero's picture is chosen from premade portraits, to begin with the 14 of `/meta/appearances`; there will be more. "Request custom art" is left out of the Godot version; a hero that already has such a text keeps it unchanged. A way to quit the program is new. Until part B is done the map shows the figure that belongs to the portrait.
- **Part B: body and head**, right after the species: type, height and build; face with sliders; hair and beard; colours of skin, eyes and hair, as in `workshop-3d/character-creator`. The figure can be turned and seen close up, with random and undo. First a proposal (how the look is stored, how the figure is built, what the six other species get, what the hero wears until step 8, size of the package), then wait for my yes.

*Part A is done when:* I can go from the start over credits and menu to a new hero, a party and a sandbox fight with that party, and make a hero of each of the 12 classes, and the server stores the same hero as after the same choices in the browser. **Stop.**
*Part B is done when:* the hero stands on the map with a body and head of their own, walks, fights, falls, and looks the same after closing and reopening. **Stop.**

**Step 6: The two adventures**, The Drowned Mill and Hollowbeck, with fights, new levels, saving and loading in between.
*Done when:* both can be played from beginning to end without a browser. **Stop.**

**Step 7: The Blackmarsh campaign.** First districts, trade, rest and room map, then the five regions one after the other. **Stop after the districts and after every region.**

**Step 8: The hero's equipment in 3D.** *(Changed on 25 December 2026: body and head are part of step 5.)* This is new, the browser cannot do it. The hero visibly wears and carries exactly what the server lists under `equipped` (for example `chain_mail`, `greatsword`), piece by piece. Outfits, weapons and movements for it are finished in `workshop-3d/`. **First make a proposal and wait for my yes**, because it needs a decision: which equipment of the server has a matching piece in `workshop-3d/library`, and what is shown for the rest?

**Stop** when the first hero stands on the map in the equipment the server lists.

**Step 9: Close the gaps.** Go through the list in `PARITY.md` (see below) and close every gap, or name it. Then tell me whether the browser version can go. **Stop.**

**Step 10: The game to install.** Everything in the table "One game to install", with an installer, an entry in the start menu, an icon, and uninstalling. One command builds it all from the project. Ask me first for the name of the game: `tactical-engine` is only the project. Tell me too what a signature for the installer costs, because without one Windows warns people about an unknown publisher.
*Done when:* it installs, plays, updates over an older version, after which every kind of save still loads, and uninstalls without deleting saves. **Stop.** Publishing it anywhere is my decision.

## How to check

- **Look at pictures yourself.** Save screenshots from a Godot window (`--headless` draws nothing) and open every one. Compare them with the demo and with the browser map in the same state.
- **Look close up and in motion**, at hands, weapons, elbows and clothes in a step. Small standing pictures have hidden faults before.
- **Test the connection without a window:** outdated state, a repeated request, a restarted server, a hidden unit walking.
- **Compare with the browser:** the same state has to offer the same tiles, targets, actions, dialogue and prices. Godot works out none of them.
- **Test the packed game as a stranger would have it:** started from another folder, without Python and Godot in the `PATH`, and with recorded file access: it must not open a single file of the project. At the end I also try it on a second computer.
- **Independent:** at the end of your job no file of this project names `3d-test`, except `MOVED.md` and the prompts, and none names a fixed path on my computer that is needed to build or play. Repeat the check from the section on moving in. I will then rename `3d-test` for a trial, and everything has to go on working.
- **Keep a list of what is done** in `game-godot/PARITY.md`: every component in `map-visualizer/components` and every function in `lib/api.ts`, with its counterpart in Godot and one of the words done, partly, open, not needed. It shows at every stop how far we are.
- **Play the routes that are already described** for the browser, for example in `docs/f5-journeys.md`, and compare the results.
- **Readable and usable:** all screens at 1920 × 1080 and 2560 × 1440, long texts and lists too, with mouse and with keyboard alone.
- **Speed:** 60 frames a second at 2560 × 1440 with 13 figures in 3D on this computer (RTX 5060 Ti). Measure in a visible window.
- `scripts/verify.py` has to stay green, and existing saves have to stay as they are. Use a server of your own with its own `ENGINE_DATA_DIR` for tests, on another port than 8000. My characters and saves belong in `engine-backend/data/`: never test with them. This copy of the game has none yet. My older ones lie in `../tactical-engine/engine-backend/data`: to try whether old saves load, copy them into a test folder and leave the originals alone.
- **Change the server only** where Godot or the installed game cannot work without it. Say so first, with a test, and without changing the rules or the browser version.

## Rules

- Do not write "Dungeons & Dragons" or "D&D" anywhere, also not shortened in file names. The same goes for `dnd`.
- Commit and push only when I say so.
- `assets/sprites` is only read, never written. That holds above all for `source_renders`, the full drawings.
- Ask before you download anything: fonts, Godot's export templates, tools for packing and for the installer. Pictures, sounds and fonts keep their licence notes (`ASSETS.md`, `public/sfx/LICENSE.txt`).
- Add a short section on the Godot version to `README.md` and `AGENTS.md`: how to start it, how to bring in models, what is missing.
- At each stop tell me in plain words what works, what does not yet, and what you decided without me.

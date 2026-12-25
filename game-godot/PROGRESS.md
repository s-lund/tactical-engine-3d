# Progress of the Godot version

The task is in [prompts/1-game-to-godot.md](../prompts/1-game-to-godot.md). With that file and this one a new session can go on. What is there and what is missing, component by component: [PARITY.md](PARITY.md).

| Step | State |
|---|---|
| Moving in of the 3D workshop (`workshop-3d/`, see its `MOVED.md`) | done |
| 1 Models in Godot | done |
| 2 One whole fight, packed trial | done. Which of the 23 kinds are shown as model: all, until the user says otherwise (`show` in the card) |
| 3 The rest of the battle map | done, shown to the user |
| 4 The rest of the controls in a fight, keyboard included | done, shown to the user |
| 5 Menus, party, character creator … 10 Game to install | open |

## Start

- `game-godot/start.cmd`, or `godot --path game-godot`. The game starts its own rules server on a free port and ends it.
- `… -- --play [--fights 2] [--pace 3] [--shots folder] [--start troll_demo=true]`: a script plays with mouse events. `--data folder` chooses the folder for saves; scripts never use `engine-backend/data`.
- `… -- --play --keys`: the same with the keyboard alone. `--demos troll,wight` plays demonstrations one after the other, in each at most `--wishes 10` different actions and spells for three turns.
- Volumes, mute and less movement are kept in `user://settings.cfg`. Scripts neither read nor write it.
- `… -- --time morning|dusk|night|room|rain|sea`: another light than the one that belongs to the place. `--mute`: no sound; a script that plays is silent unless `--sound`.
- Models and drawings are not in Git: `python game-godot/tools/import_models.py` and `import_art.py` bring them back from `workshop-3d/` and `assets/`.

## Where things are

| File | What it does |
|---|---|
| `server/serve.py`, `scripts/host.gd` | server on a free port, ends with the game, is started again after a crash |
| `scripts/link.gd` | the way of talking to the server: one request at a time, repeating, 409 |
| `scripts/clicks.gd` | what a click means on a tile, a portrait, a button, a slot, line by line from `lib/arena-pointer.ts`, `app/hooks/useArenaInput.ts` and `BattleHUD`; the hints and the chance to hit |
| `scripts/keys.gd` | the keyboard on the map: which tiles and creatures can be reached, in which order, what is read out (`lib/arena-focus.ts`) |
| `scripts/battle.gd` | shows the state: figures, walks, blows, end of the fight, mouse |
| `scripts/hud.gd`, `part.gd` | the frame of the controls: what is where, Tab and Esc, where the focus returns to. A new piece extends `Part` and is built anew only when what it shows has changed |
| `scripts/dock.gd`, `card.gd` | bottom: hero, weapons, sets of weapons, lists of actions and spells, whatever is ready (slot, targets, confirm), flying, placing |
| `scripts/party.gd`, `order.gd`, `record.gd`, `corner.gd` | portraits; turn order; log with folding and filter; sound, help and who is being looked at |
| `scripts/questions.gd` | everything that waits for an answer: reactions, shares, small map, tied heroes, end of a fight |
| `scripts/hover.gd`, `preview.gd`, `vitals.gd` | card beside the mouse; parts of the chance to hit (`lib/targetPreview.ts`); effects and loss of maximum hit points |
| `scripts/help.gd`, `settings.gd` | help for the fight; volumes, mute, less movement |
| `scripts/ui.gd`, `numbers.gd` | look of panels and buttons, scaling with the window; numbers above figures |
| `scripts/autoplay.gd` | the scripted player, with mouse events or with keys |
| `scripts/land.gd` | the ground of a fight: landscape, rooms, water, heights, pits, measured walls, what is in sight |
| `scripts/marks.gd`, `signs.gd` | reachable and attackable tiles, cover, areas, the way and its costs; signs and hit points above figures |
| `scripts/figure.gd`, `thing.gd`, `bolt.gd` | one unit with rings and height; cabinet and web, which have neither drawing nor model; projectiles |
| `scripts/lights.gd`, `effects.gd` | torches and glowing spells; what a blow does to the air and the ground |
| `scripts/areas.gd`, `weather.gd`, `sounds.gd` | spells that last; rain, dust, sparks, mist; everything one hears |
| `scripts/look.gd` | colours and styles of damage and of about 130 spells |
| `scripts/actor.gd`, `model.gd`, `drawing.gd`, `kinds.gd` | a kind as 3D model or as drawing; which exist is read from the folders |
| `scripts/stage.gd`, `finish.gd`, `lamp.gd`, `shaders/` | camera, light, ground, last touch of the picture |
| `scenes/showroom.tscn`, `clearing.tscn`, `compare.tscn` | all 80 kinds; the clearing of the demo; one kind as sprite and as model (`scripts/compare.gd` tells how to call it) |
| `tools/pack.py`, `record_files.py`, `server_files.json` | the packed trial, and the files the server needs, recorded |

## Tests

`G` is the Godot program with `_console` in its name.

| Call | Checks |
|---|---|
| `G --headless --path game-godot --script res://tests/connection.gd` | outdated state, lost answer, repeated request, server that dies |
| `G --headless --path game-godot --script res://tests/playback.gd` | hidden unit walking, everything confirmed once, stopping, falling, end of a fight, number and weapon meet for every model |
| `G --headless --path game-godot --script res://tests/demos.gd` | all 64 demonstrations open, everybody stands on their tile |
| `node game-godot/tests/same_choices.mjs G [seconds]` | the real controls offer and send the same as the browser's own components, in about 300 states from a sandbox fight, all demonstrations and 15 test cases of `scripts/qa_fixtures.py`: clicks and right clicks on every tile, portraits, every button in every list, slots, heights, shares, tied heroes, keys step by step, parts of the chance to hit, texts. About a minute; `browser_controls.mjs` runs the browser's code, `serve_cases.py` is the server with the test cases |
| `python game-godot/tests/play_demos.py G [--keys]` | all 64 demonstrations played with the mouse, or with the keyboard alone; two to three minutes each |
| `node game-godot/tests/same_sounds.mjs G` | 2400 mixed blows, shots, swings and steps have the same sounds as in the browser's own code; left, right, wind and silence measured at the end of the sound |
| `uv run --project engine-backend --locked python game-godot/tests/states.py <folder> [parts]`, then `G --path game-godot res://tests/look.tscn -- --states <folder> --only spells_ --out <pictures>` | pictures of rooms, figures, spells, blows, light and all panels (`panels`, `--only panel_`), without a server; `tests/look.gd` tells the other choices |
| `G --headless --path game-godot --script res://tests/movements.gd` | every movement of every model |
| `G --path game-godot res://tests/speed.tscn -- --size 2560x1440 --walk` | time per picture with 13 figures in 3D; `--state file.json` takes one of the states above |
| `python game-godot/tests/packed.py <folder>` | the packed game from a foreign folder, without Python and Godot in `PATH`: a whole fight, no file of the project opened, nothing left running (needs psutil) |

`scripts/verify.py` on 25 December 2026: everything passes except two tests in `test_campaign_arc_migration.py`. They ask Git for commit `19d20985` of the older project, which this copy does not contain. They fail without the Godot version too.

Speed at 2560x1440 with 13 figures or with every panel full: scripts 1 ms, graphics card 5 ms per picture (60 a second allow 16). On this computer something outside the game holds windows at 30 pictures a second, so 60 were not seen, only worked out.

## Packed trial

`python game-godot/tools/pack.py <new folder outside the project> --godot <Godot program>`. As of step 4: 1160 MB, of which 852 MB pictures, models and sounds, 181 MB Godot, 104 MB Python, 23 MB server and texts. Packed for an installer about a quarter of the pictures' size is left (measured on samples).

- Makeshift, because nothing was downloaded: the program is the Godot editor with the game beside it, and the server runs in a copy of the Python that uv installed. Export templates and a program of its own for the server come with a yes.
- `tools/server_files.json` lists what the server opens outside its `.py` files, recorded while all its tests ran (`tools/record_files.py`). Of the pictures of the heroes it only wants to know whether they exist; empty files stand in for them.
- 621 MB are the drawings of all 80 kinds, stored as the graphics card needs them. Stored as WebP they would take about 66 MB, but load more slowly and need four times the memory on the card. To be decided in step 10.

## Decided without asking

- **Heights** of the 57 kinds without a model are estimated (`tools/kinds.py`); the poses of a drawing are scaled so that the body keeps its size.
- The card of a model has one more entry, `animations.walk.metres`: how far a step goes, so that feet do not slide.
- Own tone mapping, so that the light is the same as in the demo. Automatic coarser meshes (LOD) are off, they tore holes into thin parts.
- On the map figures walk faster than their natural pace (4.6 m/s), or a fight would be slow.
- A click on the body of somebody who can be attacked means their tile, also where the body covers the tile behind. Everywhere else the ground under the mouse decides.
- Trees in front of somebody are drawn with a quarter of their pixels.
- **Traces of a blow** lie where it fell; in the browser version they follow the wounded. Blood dries, frost and embers go; at most 64.
- **Spells over many tiles** are one wave with flames, frost or sparks, not a ring for each tile.
- **Lasting spells without a picture of their own** (the browser version draws vines for them) get a quiet glow in their colour on exactly the tiles of the server.
- `conjure_animals` shows three see-through wolves, `guardian_of_faith` a see-through armed figure.
- Hard blows stop everything for 70 to 120 thousandths of a second and shake the picture a little, as in the browser version. "Reduce motion" switches it off.
- Rain is only there on request, as in the browser version: nothing the server says asks for it.
- The sounds the browser works out while it runs (wind, hush, crackling, rain, tones of the controls) are made once by `tools/import_art.py` after the same recipe.
- **End of a sandbox fight:** the server never declares one, it goes on taking turns. Godot only reads the lists (nobody of the party above 0 hit points; no enemy in sight above 0) and then offers a new fight. The texts of that panel are new.
- The panel for decisions sits low, so that the map stays in view.
- **Keyboard:** the map has the focus from the start and gets it back after every dialog. Tab goes from the map to whatever is ready, the hero, an open list (arrows inside), flying, portraits, sound and help, log. The two buttons for turning the view are left out, Q and E do that. The focused tile shows the same card and the same way as the mouse.
- No key of its own for ending the turn, as in the browser version: Tab leads there.
- Lists of choices (slot, height, level) are rows of buttons, not menus to unfold.
- While a weapon or spell is ready, the open list steps aside and comes back afterwards; if a list would cover the hero, the map moves.
- While a question is open, clicks on the map do nothing.
- Less movement also stops the zoom at critical hits and the gliding of the camera. The setting of the system counts too.
- The log is also there in fights of an adventure, where the browser version shows it in another panel.
- **New texts**, reviewed against `docs/writing/guide.md` as short labels: the filter of the log (All, Attacks, Spells, Healing) and one row "Keyboard" in the help. All others are the browser's own.
- Every window has its own session and its own server. The session is not kept over a restart, because the server ends with the window.

## Known faults

- **Server, in both versions:** in the demonstration `visual_f6` "End Turn" is refused with `botanical_flight_encounter_mismatch` (`engine-backend/adventure/botanical_flight.py`). Not changed; the message appears above the controls.
- Models, for the other job: hems of the fallen mage (up to 29 cm), coat of the ranger (19 cm) and strips of the barbarian (12 cm) go through the ground when they lie; shoes sink in 2–3 cm. Nothing was changed on them.
- `skeleton` `idle` has no full drawing, only the small sheet; its green edges are taken out while cutting.
- Rights of sprites, portraits, bodies and sounds are partly unclear: [RIGHTS.md](RIGHTS.md).
- Fonts: Alegreya is not there yet, a font of the system stands in. It has to be downloaded, which needs a yes.

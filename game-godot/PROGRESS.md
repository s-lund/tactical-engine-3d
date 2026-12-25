# Progress of the Godot version

The task is in [prompts/1-game-to-godot.md](../prompts/1-game-to-godot.md). With that file and this one a new session can go on. What is there and what is missing, component by component: [PARITY.md](PARITY.md).

| Step | State |
|---|---|
| Moving in of the 3D workshop (`workshop-3d/`, see its `MOVED.md`) | done |
| 1 Models in Godot | done |
| 2 One whole fight, packed trial | done. Which of the 23 kinds are shown as model: all, until the user says otherwise (`show` in the card) |
| 3 The rest of the battle map | done, shown to the user |
| 4 Rest of the controls in a fight … 10 Game to install | open |

## Start

- `game-godot/start.cmd`, or `godot --path game-godot`. The game starts its own rules server on a free port and ends it.
- `… -- --play [--fights 2] [--pace 3] [--shots folder] [--start troll_demo=true]`: a script plays with mouse events. `--data folder` chooses the folder for saves; scripts never use `engine-backend/data`.
- `… -- --time morning|dusk|night|room|rain|sea`: another light than the one that belongs to the place. `--mute`: no sound; a script that plays is silent unless `--sound`.
- Models and drawings are not in Git: `python game-godot/tools/import_models.py` and `import_art.py` bring them back from `workshop-3d/` and `assets/`.

## Where things are

| File | What it does |
|---|---|
| `server/serve.py`, `scripts/host.gd` | server on a free port, ends with the game, is started again after a crash |
| `scripts/link.gd` | the way of talking to the server: one request at a time, repeating, 409 |
| `scripts/clicks.gd` | what a click on a tile means, line by line from `lib/arena-pointer.ts` |
| `scripts/battle.gd` | shows the state: figures, walks, blows, end of the fight, mouse |
| `scripts/hud.gd`, `ui.gd`, `numbers.gd` | controls, look of the panels, numbers |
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
| `node game-godot/tests/same_choices.mjs G [seconds]` | every tile offers the same choice as the browser's own code; 40 seconds are enough for about 50 demonstrations, 75 for all |
| `node game-godot/tests/same_sounds.mjs G` | 2400 mixed blows, shots, swings and steps have the same sounds as in the browser's own code; left, right, wind and silence measured at the end of the sound |
| `uv run --project engine-backend --locked python game-godot/tests/states.py <folder> [parts]`, then `G --path game-godot res://tests/look.tscn -- --states <folder> --only spells_ --out <pictures>` | pictures of rooms, figures, spells, blows, light, without a server; `tests/look.gd` tells the other choices |
| `G --headless --path game-godot --script res://tests/movements.gd` | every movement of every model |
| `G --path game-godot res://tests/speed.tscn -- --size 2560x1440 --walk` | time per picture with 13 figures in 3D; `--state file.json` takes one of the states above |
| `python game-godot/tests/packed.py <folder>` | the packed game from a foreign folder, without Python and Godot in `PATH`: a whole fight, no file of the project opened, nothing left running (needs psutil) |

`scripts/verify.py` on 25 December 2026: everything passes except two tests in `test_campaign_arc_migration.py`. They ask Git for commit `19d20985` of the older project, which this copy does not contain. They fail without the Godot version too.

## Packed trial

`python game-godot/tools/pack.py <new folder outside the project> --godot <Godot program>`. As of step 3: 1160 MB, of which 852 MB pictures, models and sounds, 181 MB Godot, 104 MB Python, 23 MB server and texts. Packed for an installer about a quarter of the pictures' size is left (measured on samples).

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
- Hard blows stop everything for 70 to 120 thousandths of a second and shake the picture a little, as in the browser version. A switch against it comes with step 4.
- Rain is only there on request, as in the browser version: nothing the server says asks for it.
- The sounds the browser works out while it runs (wind, hush, crackling, rain, tones of the controls) are made once by `tools/import_art.py` after the same recipe.
- **End of a sandbox fight:** the server never declares one, it goes on taking turns. Godot only reads the lists (nobody of the party above 0 hit points; no enemy in sight above 0) and then offers a new fight. The texts of that panel are new.
- The panel for decisions sits low, so that the map stays in view.
- Every window has its own session and its own server. The session is not kept over a restart, because the server ends with the window.

## Known faults

- Models, for the other job: hems of the fallen mage (up to 29 cm), coat of the ranger (19 cm) and strips of the barbarian (12 cm) go through the ground when they lie; shoes sink in 2–3 cm. Nothing was changed on them.
- `skeleton` `idle` has no full drawing, only the small sheet; its green edges are taken out while cutting.
- Rights of sprites, portraits, bodies and sounds are partly unclear: [RIGHTS.md](RIGHTS.md).
- Fonts: Alegreya is not there yet, a font of the system stands in. It has to be downloaded, which needs a yes.

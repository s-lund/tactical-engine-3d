# Progress of the Godot version

The task is in [prompts/1-game-to-godot.md](../prompts/1-game-to-godot.md). With that file and this one a new session can go on. What is there and what is missing, component by component: [PARITY.md](PARITY.md).

| Step | State |
|---|---|
| Moving in of the 3D workshop (`workshop-3d/`, see its `MOVED.md`) | done |
| 1 Models in Godot | done |
| 2 One whole fight, packed trial | done, **waiting for the user**: sprite or model for each of the 23 kinds |
| 3 Rest of the battle map … 10 Game to install | open |

## Start

- `game-godot/start.cmd`, or `godot --path game-godot`. The game starts its own rules server on a free port and ends it.
- `… -- --play [--fights 2] [--pace 3] [--shots folder] [--start troll_demo=true]`: a script plays with mouse events. `--data folder` chooses the folder for saves; scripts never use `engine-backend/data`.
- Models and drawings are not in Git: `python game-godot/tools/import_models.py` and `import_art.py` bring them back from `workshop-3d/` and `assets/`.

## Where things are

| File | What it does |
|---|---|
| `server/serve.py`, `scripts/host.gd` | server on a free port, ends with the game, is started again after a crash |
| `scripts/link.gd` | the way of talking to the server: one request at a time, repeating, 409 |
| `scripts/clicks.gd` | what a click on a tile means, line by line from `lib/arena-pointer.ts` |
| `scripts/battle.gd` | shows the state: figures, walks, blows, end of the fight, mouse |
| `scripts/hud.gd`, `ui.gd`, `numbers.gd` | controls, look of the panels, numbers |
| `scripts/marks.gd`, `figure.gd`, `bolt.gd` | tiles and rings, one unit, projectiles |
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
| `node game-godot/tests/same_choices.mjs G` | every tile offers the same choice as the browser's own code |
| `G --headless --path game-godot --script res://tests/movements.gd` | every movement of every model |
| `G --path game-godot res://tests/speed.tscn -- --size 2560x1440 --walk` | time per picture with 13 figures in 3D |
| `python game-godot/tests/packed.py <folder>` | the packed game from a foreign folder, without Python and Godot in `PATH`: a whole fight, no file of the project opened, nothing left running (needs psutil) |

`scripts/verify.py` on 25 December 2026: everything passes except two tests in `test_campaign_arc_migration.py`. They ask Git for commit `19d20985` of the older project, which this copy does not contain. They fail without the Godot version too.

## Packed trial

`python game-godot/tools/pack.py <new folder outside the project> --godot <Godot program>`. As of step 2: 1159 MB, of which 851 MB pictures and models, 181 MB Godot, 104 MB Python, 23 MB server. Packed for an installer about a quarter of the pictures' size is left (measured on samples).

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
- **End of a sandbox fight:** the server never declares one, it goes on taking turns. Godot only reads the lists (nobody of the party above 0 hit points; no enemy in sight above 0) and then offers a new fight. The texts of that panel are new.
- The panel for decisions sits low, so that the map stays in view.
- Every window has its own session and its own server. The session is not kept over a restart, because the server ends with the window.

## Known faults

- Models, for the other job: hems of the fallen mage (up to 29 cm), coat of the ranger (19 cm) and strips of the barbarian (12 cm) go through the ground when they lie; shoes sink in 2–3 cm. Nothing was changed on them.
- `skeleton` `idle` has no full drawing, only the small sheet; its green edges are taken out while cutting.
- Rights of sprites, portraits, bodies and sounds are partly unclear: [RIGHTS.md](RIGHTS.md).
- Fonts: Alegreya is not there yet, a font of the system stands in. It has to be downloaded, which needs a yes.

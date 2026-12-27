# Progress of the Godot version

The task is in [prompts/1-game-to-godot.md](../prompts/1-game-to-godot.md). With that file and this one a new session can go on. What is there and what is missing, component by component: [PARITY.md](PARITY.md).

| Step | State |
|---|---|
| Moving in of the 3D workshop (`workshop-3d/`, see its `MOVED.md`) | done |
| 1 Models in Godot | done |
| 2 One whole fight, packed trial | done. Which of the 23 kinds are shown as model: all, until the user says otherwise (`show` in the card) |
| 3 The rest of the battle map | done, shown to the user |
| 4 The rest of the controls in a fight, keyboard included | done, shown to the user |
| 5 A Start, menus, party, character creator | done, shown to the user |
| 5 B Body and head of the hero's own | done for human, elf and dwarf, shown to the user; the other six species keep the figure of their portrait by the owner's decision |
| 6 A Story screens, saving, The Drowned Mill | done, shown to the user |
| 6 B Hollowbeck, new levels, from one adventure to the other | done, shown to the user |
| 7 A Blackmarsh: districts, trade, rest, room map, saves | done, shown to the user |
| 7 B Region Borders, both parts, and the common pieces of all regions | done, shown to the user |
| 7 C Region Legacy (Atacyl's Legacy) | done, shown to the user |
| 7 D to H The other five regions, one after the other | open |
| 8 Equipment in 3D | done, verified (`498d61e`, `equipment.tscn` 277/277 combos + live Vulkan `live_gear.tscn`) |
| 9 Last gaps … 10 Game to install | open |

## Start

- `game-godot/start.cmd`, or `godot --path game-godot`: credits, then the main menu. The game starts its own rules server on a free port and ends it.
- `… -- --start [troll_demo=true]`: straight into a fight with the ready-made heroes, without credits and menu. `--play`, `--demos` and `--keys` skip them too.
- `… -- --play --menus [--keys]`: the script begins at the credits, makes two heroes and a party, fights, goes to the menu and back once.
- `… -- --play --menus --adventure drowned_mill [--keys] [--heroes 4] [--pace 6] [--limit 900]`: the script plays the adventure to its end and reacts to what the server offers. `--stop-at 13` saves and closes the game after 13 choices, `--resume` with the same `--data` loads that save and goes on. `--lose` loses the first fight, concedes and plays on. `--record file` notes every state of the story, one line each. `scripts/storyplay.gd` names the rest.
- `… --adventure hollowbeck:full` (or `bargain`, `partial`, `late`; the Mill has `recite` and `fight`) chooses the ending, `--adventure drowned_mill:recite,hollowbeck:bargain` plays one after the other with the same party and compares what the heroes left with and what they arrive with.
- `… -- --play --menus --adventure blackmarsh_opening [--keys]`: the script plays the campaign from the harbor to the end of the lower works. `--route fights` takes the shortest way with all fights, `--route room` goes to the herbarium with its room map (the party has to be fighter, sorcerer, cleric and rogue of level 3 to 5, see `tests/campaign_party.py`). `--resume` goes on with the expedition it left with `--stop-at` and compares it with what it left, `--resume saved` loads the save with a name instead, `--resume first` or `live` goes on without such a note, `live` in the middle of a fight; `--expedition <id>` names one, `--goal <part of an action>` begins the list of goals there, `--until <place>` stops there, `--break-at 2` closes the game in round 2, `--autosave on` switches the autosave of fights on. `scripts/districtplay.gd` has the list of goals.
- `… --adventure blackmarsh_opening --region borders --resume first [--keys]`: the script plays a region with the expedition it finds in the folder (the party should have its level, see `tests/campaign_party.py`): first part, second part, every fight, withdrawing once, to the castle and back, every page of the ledger. `--part 1` or `2` plays one of them, `--route quick` settles fights without fighting. It saves before every fight and loads that save when a hero stays down. `scripts/regionplay.gd` has the list of goals.
- Without `--data` the heroes and parties of `engine-backend/data` are used, those of the browser version.
- A half-finished hero and party are kept in `user://setup.json`, `--setup file` chooses another file. With `--data` or `--play` nothing is kept.
- `… -- --play [--fights 2] [--pace 3] [--shots folder]`: a script plays with mouse events. `--data folder` chooses the folder for saves; scripts never use `engine-backend/data`.
- `… -- --play --keys`: the same with the keyboard alone. `--demos troll,wight` plays demonstrations one after the other, in each at most `--wishes 10` different actions and spells for three turns. With `--headless` give a `--size` too, or the mouse finds nothing.
- Volumes, mute and less movement are kept in `user://settings.cfg`. Scripts neither read nor write it.
- `… -- --time morning|dusk|night|room|rain|sea`: another light than the one that belongs to the place. `--mute`: no sound; a script that plays is silent unless `--sound`.
- Models, drawings and the bodies of heroes are not in Git: `python game-godot/tools/import_models.py`, `import_art.py` and `import_bodies.py` bring them back from `workshop-3d/` and `assets/`. Without `game-godot/heroes/` the game runs too; heroes then have the figure of their portrait.
- Finished figures of heroes are kept in `user://heroes`, the last 24, about 6 MB each; with `--data` beside that folder. They may be deleted at any time.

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
| `scripts/menus.gd`, `entry.gd` | credits, main menu, adventures, party, saved parties, starting, saving, loading and importing: lists, errors with "Try again", Tab between groups and arrows inside; one entry of a list |
| `scripts/story.gd`, `place.gd` | the column of an adventure, line by line from `WorldHUD.tsx`: place, description, day, talk, choices with their reasons, map, quest, documents, purse, stashes, spells and their questions, saving; the painted place behind it, dark without a light (`LocationViewport.tsx`) |
| `scripts/site_map.gd`, `gear.gd`, `sheet.gd` | map of the site, small and large (`SiteMap.tsx`); equipment and loot (`EquipmentPanel.tsx`); the large sheet over the picture that both and the documents use |
| `scripts/level.gd`, `level_draft.gd`, `spell_pick.gd` | new levels and the choices that were put off, and choosing spells after a rest (`LevelUpPanel.tsx`, `SpellChoicesPanel.tsx`): the sheet; what is chosen, without any drawing; the lists of spells, which the creator uses as well |
| `scripts/defeat.gd` | conceding a fight in two steps, when every hero is down (`accept_defeat` in `app/page.tsx`) |
| `scripts/district.gd` | the column of the campaign, line by line from `CampaignHUD.tsx` and `DistrictScene.tsx`: place, acting hero, talk, actions with their warnings, checks, containers, documents, travel, map |
| `scripts/camp.gd` | the sheets of the campaign: commissions, supplies and rest with healing, light, salvage and caches, utility spells, trade, regions, hero, and the question before something that cannot be taken back |
| `scripts/region.gd` | what all regions have in common (`regions/shared.tsx`, `RegionalArcPanels`, `lib/regional-launch.ts`): which ones can be played (`READY`), choices, the ledger with its pages, factions, clocks, map, the way home, the banner of a fight. A new region is a small file that extends it, plus its name in `READY` |
| `scripts/borders.gd`, `legacy.gd` | the regions Borders (`BordersArcWorkspace.tsx`) and Legacy (`LegacyArcWorkspace.tsx`) |
| `scripts/walk.gd` | the room map: hero, height, tile, walk, stop, decisions, attacking objects (`QuietRoom.tsx`) |
| `scripts/storyplay.gd`, `districtplay.gd`, `regionplay.gd` | the scripted player for adventures; the one for the campaign; the one for its regions |
| `scripts/hero_draft.gd`, `creator.gd`, `hero_sheet.gd` | the hero being made, line by line from `CharacterCreator.tsx`, `ScoreAllocation.tsx`, `SpellPicker.tsx`, without any drawing; its ten steps on the screen; the summary of a hero |
| `scripts/look_page.gd`, `hero_stand.gd` | the step "Appearance": body, face, hair, colours, chance, undo; the figure beside it that can be turned and seen close up |
| `scripts/hero_look.gd` | what a look is: the same fields as `HeroLook` in `engine-backend/models.py`; what each species begins with, what exists, chance |
| `scripts/hero_shape.gd`, `hero_head.gd`, `drape.gd`, `shelf.gd` | builds body, clothes, head and hair out of `heroes/`, in threads, as `workshop-3d/dressing-room/figure.js` and `heads.js` do; keeps the finished figure |
| `scripts/hero_model.gd`, `hero_gear.gd`, `roster.gd` | the finished figure as an actor on the map; equipped armor, weapon sets, lit torches and dropped props in 3D; which unit of a fight is which hero |
| `fonts/` | Alegreya SC and Alegreya Sans with their licences, in Git |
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
| `scripts/metric.gd` | puts feet, miles, pounds and gallons into metric at the moment a text is shown |
| `tools/import_bodies.py` | makes `heroes/` out of the workshop's bodies, faces, hair, clothes, weapons and movements: about a minute, then Godot reads the pictures |
| `tools/pack.py`, `record_files.py`, `server_files.json` | the packed trial, and the files the server needs, recorded |

## Tests

`G` is the Godot program with `_console` in its name.

Another thread changes the server in the same folder. To test Godot and not its half-finished work, put a clean copy of the last commit somewhere and set the variable `BACKEND` to its folder `engine-backend`: the game and all tests here then start that server. An installed game ignores it.

| Call | Checks |
|---|---|
| `G --headless --path game-godot --script res://tests/connection.gd` | outdated state, lost answer, repeated request, server that dies |
| `G --headless --path game-godot --script res://tests/playback.gd` | hidden unit walking, everything confirmed once, stopping, falling, end of a fight, number and weapon meet for every model |
| `G --headless --path game-godot --script res://tests/demos.gd` | all demonstrations of the server (77 now) open, everybody stands on their tile |
| `node game-godot/tests/same_choices.mjs G [seconds]` | the real controls offer and send the same as the browser's own components, in about 300 states from a sandbox fight, all demonstrations and 15 test cases of `scripts/qa_fixtures.py`: clicks and right clicks on every tile, portraits, every button in every list, slots, heights, shares, tied heroes, keys step by step, parts of the chance to hit, texts. About a minute; `browser_controls.mjs` runs the browser's code, `serve_cases.py` is the server with the test cases |
| `node game-godot/tests/same_story.mjs G [seconds] [recorded steps]` | the column of an adventure offers, locks, says and sends the same as the browser's own `WorldHUD`, `SiteMap`, `EquipmentPanel`, `LocationViewport` and the defeat of `app/page.tsx`, in about 300 states of The Drowned Mill and Hollowbeck: nine players choose, partly by chance, partly on the way to one of the endings, and with a file from `--record` every state of a whole game is compared too. Buttons, reasons, texts, pictures, portraits, equipment of every hero, and what is locked while the server is asked. About a minute; `browser_story.mjs` runs the browser's code |
| `node game-godot/tests/same_campaign.mjs G [seconds] [recorded files, with commas] [file for the states]` | the campaign offers, locks, asks and sends the same as the browser's own `CampaignHUD`, `DistrictScene`, `QuietRoom`, `CampaignSaves`, `CampaignManualSaves`, `EquipmentPanel`, `BordersArcWorkspace`, `LegacyArcWorkspace` and the fight of a campaign: fourteen players with a server each (first commission, by chance, a lost and a won fight, a town and a herbarium with a party of level 5; Borders part 1 and part 2, each with a plan and by chance; Legacy with its errands, by way of the castle with drained heroes, against the coven and by chance), plus lists of saves in every shape and, with files from `--record`, every state of whole games. `BACKEND=<folder>` takes another copy of the server, `WAYS=10,11,12,13` plays only those players (here Legacy). About three minutes; `browser_campaign.mjs` runs the browser's code |
| `python game-godot/tests/campaign_party.py <empty folder> [level] [sorcerer or wizard] [backend folder]` | no check: puts an expedition with four heroes of that level into a new folder for saves |
| `G --path game-godot res://tests/places.tscn -- <states> <pictures> 1920x1080 5 28:Trade` | no check: pictures of places and sheets of the campaign out of recorded states |
| `node game-godot/tests/same_levels.mjs G [seed]` | a hero of each of the 12 classes rises to level 4 (level 3 in Hollowbeck, 4 to have the first feat too) and chooses spells after a rest: gains, choices, limits, recommendations, texts, what is sent, what the server refuses and what it stores are the same as with the browser's own components; every sheet fits the window. Another seed makes other choices. Under a minute |
| `node game-godot/tests/same_heroes.mjs G [seed]` | a hero of each of the 12 classes, with random species, backgrounds, scores, skills, equipment and spells: the creator offers, locks and says the same as the browser's own components at every step, sends the same, and the server stores the same hero. Credits against `NOTICE`, ten more menu screens. Half a minute |
| `G --path game-godot res://tests/menus.tscn -- --size 2560x1440 --out <pictures>` | every screen of the menus with short and with very long lists; no answer, refusal and trying again; keyboard alone; what is half-finished survives a restart; a server that dies; the step "Appearance". With `--headless` and without `--out` only the checks. `--only creator`, `look`, `chance`, `lists` or `saves` runs one part, so that all five can run at the same time in under a minute. `saves`: a new and a saved party set out, saving, closing, loading, going on exactly there, an older save as a copy of the party, an old save imported, a hero deleted from the list, refusals. `--old <copy of a data folder>` tries every save in it |
| `python game-godot/tests/metric.py G [<file>]` | puts every text the server and the stories can say into metric, lists what is left with a unit in it, and checks 68 wordings; a quarter of a minute |
| `node game-godot/tests/same_body.mjs G` | eight heroes built in Godot and by the workshop's own `figure.js`, compared point by point; half a minute |
| `python game-godot/tests/same_look.py G [--shots <pictures>]` | two heroes made by a script, with the mouse and with the keyboard alone; the game is closed and opened again twice, once without the kept figures; the figures on the map have to be the same in every point. About a minute |
| `G --path game-godot --resolution 1920x1080 res://tests/heroes.tscn -- --shot picture.png --row classes --pose attack` | pictures of heroes: all classes, sizes, faces, colours, and `--row map` for invisible, lying, enlarged, reduced, as a wolf |
| `python game-godot/tests/play_demos.py G [--keys]` | all demonstrations (77 now) played with the mouse, or with the keyboard alone; three to four minutes each |
| `node game-godot/tests/same_sounds.mjs G` | 2400 mixed blows, shots, swings and steps have the same sounds as in the browser's own code; left, right, wind and silence measured at the end of the sound |
| `uv run --project engine-backend --locked python game-godot/tests/states.py <folder> [parts]`, then `G --path game-godot res://tests/look.tscn -- --states <folder> --only spells_ --out <pictures>` | pictures of rooms, figures, spells, blows, light and all panels (`panels`, `--only panel_`), without a server; `tests/look.gd` tells the other choices |
| `G --headless --path game-godot --script res://tests/movements.gd` | every movement of every model |
| `G --headless --path game-godot res://tests/equipment.tscn` | all 277 legal hand combinations across 18 holds, 4 armors, 12 unarmored class outfits × 3 bodies, 162 move packs, sub-millisecond set switching, weapon drop, torch burnout and Wild Shape |
| `G --path game-godot --resolution 1920x1080 res://tests/live_gear.tscn -- --data <temp> --out <shots>` | live Vulkan end-to-end Step 8 check against an isolated server: sandbox & story maps, live set switching, lit torch glow, dropped weapon ground prop, and Dragonborn portrait-figure fallback |
| `G --path game-godot res://tests/speed.tscn -- --size 2560x1440 --walk` | time per picture with 13 figures in 3D; `--state file.json` takes one of the states above, `--heroes` gives four of them bodies of their own |
| `python game-godot/tests/packed.py <folder>` | the packed game from a foreign folder, without Python and Godot in `PATH`: a whole fight, no file of the project opened, nothing left running (needs psutil). With `--adventure hollowbeck:partial --limit 1500 --pace 6` it plays an adventure instead: four heroes, saving after 13 choices, closing, opening, loading exactly as it was, to the end |

`scripts/verify.py` on 26 December 2026, on a clean copy of commit `5a70a47` with the changes of step 7 B: everything passes except three tests of the server, none of which has to do with the Godot version. Two in `test_campaign_arc_migration.py` ask Git for commit `19d20985` of the older project, which this copy does not contain. `test_schema13_roundtrip_and_slice1_to_slice2_handoff` in `test_vasan_operations.py` fails now and then: it depends on the random order Python gives to sets (always with `PYTHONHASHSEED=15`, never with 0 to 14). On the newer commit `a86f539` (enemies that plan their turns) everything but the server's own tests was run again and passes, and so do `same_choices`, `same_campaign` and `demos.gd`. The project folder itself was not checked: the other thread's changes to the server lie there unfinished.

With the changes of step 7 C on a clean copy of commit `e8d1023`: everything but the server's own tests passes, and so do `same_campaign` (528 states), `same_choices` (328), `same_story` (737) and `demos.gd` (77 demonstrations). Of the server's own tests, on the same commit, these fail without the Godot version having anything to do with it: the two about commit `19d20985`; five in `test_c5_magic_jar.py` (`KeyError: 'mage-1-body'`), also when run alone; `test_save_during_deployment_and_pending_move` in `test_campaign_manual_saves.py` failed once in the whole run and passes alone.

Again on a clean copy of commit `498d61e` (the server of other jobs with regions repaired, saves that survive updates, and step 8) with the changes of step 7 C: everything but the server's own tests passes, which were not run again; `same_campaign` (573 states), `same_story` (279 in its usual time), `equipment.tscn` and the five parts of `menus.tscn`, each by itself (326 checks), too. `menus.tscn` in one go stumbles in its last part over the heroes that the parts before have left (11 faults). `same_choices` passes with 91 of 92 demonstrations and test cases, and `demos.gd` has 14 faults, both because of `visual_f6` (known faults).

**Borders as the script played it (26 December 2026):** both parts in one go to the end, once with the mouse and once with the keyboard alone, the second time against commit `a86f539`. All ten fights were fought in both ways, spread over several parties of level 7: the shore scouts and all six of part 2 were won, the prowling trolls only with the mouse; the trolls at the wagons and in the carrion pit were never beaten by the script, because it has hardly any fire (with the keyboard its time ran out in the sixth round of the last one). It then takes the way without a fight that the server offers. Leaving for the castle and coming back, a save with a name in the middle of the region, and a fight that was broken off in round 2 all came back exactly as they were left.

**Legacy as the script played it (26 December 2026, commit `e8d1023`):** to the end with the mouse and with the keyboard alone (the keyboard in two sittings, because the server refused a save in between, see the known faults). All five fights were won at level 8, each by mouse and by keyboard. Withdrawing was used in the gatehouse and in the sanctum. Two fights were lost and conceded: the gatehouse by mouse, the coven by keyboard. The partial report was filed by a party of level 5 without a fight. Leaving for the castle and coming back, a save with a name, and a fight broken off in round 2 all came back exactly as they were left. After the sanctum heroes were down and stayed unconscious (known fault of the server), so the script loaded its save there and took the way without a fight to go on to the end.

**And again on commit `498d61e`, in the evening of the same day:** by mouse from the commission to the inn, with the gatehouse (withdrawn from once), the scriptorium, the barracks and the sanctum won; by keyboard the coven, withdrawn from once, which the server now allows, and then won; by keyboard the partial report with a party of level 5; and a lost fight with the coven, conceded, after which all four heroes were awake with 1 hit point each. Borders was played by mouse through both parts, mostly settled without fights. No faults in any of them. After the sanctum one hero had no maximum hit points left and was dead, so the script again took the way without that fight. After fighting the coven the partial report is not offered (known faults).

**Consolidation check (27 December 2026, on unified `81297a0` + consolidation fixes):** full `scripts/verify.py --tier full` passes (`7,693 passed, 3 POSIX skipped, 0 failed` across all `448` backend files, `17/17` freezes, `8/8` C1 golden traces, OpenAPI/capabilities/assets/frontend), isolated browser Playwright QA passes `9/9` (`9/9` PNGs inspected), and the full Godot suite passes with zero faults: `connection.gd`, `playback.gd` (skips non-attacking static/captive models), `movements.gd` (`82` models), `demos.gd` (`77/77`, including `visual_f6` and the 13 newly registered Ostrobard/Dragon Mountain sprites), `equipment.tscn` (`277/277` combos), `menus.tscn` (`269` checks, `0` faults in a single full run after isolating `_saves` and hardening `link.gd`), `metric.py` (`68` wordings, `0` faults, plus `record.gd` now translates combat/story log lines via `Metric.of()`), `same_body.mjs` (`8/8` `all the same`), `same_heroes.mjs`, `same_levels.mjs`, `same_sounds.mjs`, `same_choices.mjs` (`92/92`), `same_story.mjs`, `same_campaign.mjs` (`14/14` players), plus real-window Vulkan visual checks (`live_gear.tscn`, `compare.tscn` for redone `npc_ned`, and post-fix `red_dragon` metric log).

Speed at 2560x1440 with 13 figures or with every panel full: scripts 1 ms, graphics card 5 ms per picture (60 a second allow 16). On this computer something outside the game holds windows at 30 pictures a second, so 60 were not seen, only worked out. Four heroes with bodies of their own take the graphics card about a third longer than four of the ready-made figures (measured one after the other while other programs used the card: 17.7 against 13.4 ms, so the 5 ms are not comparable); hair is most of it.

## Packed trial

`python game-godot/tools/pack.py <new folder outside the project> --godot <Godot program>`. As of step 7 C: 1888 MB, 18 MB more than after step 7 B; most of it are models that the model job brought in on the morning of 26 December (specter, wraith, unseen servant), the region itself needed no new pictures. The packed game played Legacy from the castle to the partial report. Step 7 B: 1870 MB, 2 MB more than after step 7 A (portraits of the people in the regions). About 1560 MB are pictures, models and sounds, 181 MB Godot, 104 MB Python, 24 MB server and texts. Step 7 A had added 196 MB to the 1672 MB of step 6: 55 MB for the campaign's pictures (places, people, maps, regions; 43 MB as WebP, 268 MB as the original PNG), 140 MB for eight models that came in on the evening of 25 December. The bodies of the heroes are 356 MB: pictures of clothes and skin 151, bodies and clothes 128, heads and hair 46, movements 23, the rest small. Packed for an installer about a quarter of the pictures' size is left (measured on samples). With the variable `BACKEND` the server is taken from a clean copy.

- `tests/packed.py` also lets the packed game play adventures: Hollowbeck and then The Drowned Mill with the same party, saved, closed, opened, loaded exactly as it was left, played to the end.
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
- **Menus and creator:** no menus to unfold, every choice lies open as buttons. Portraits have a list of their own that scrolls, so there can be many more of them. The four lists of a wizard's spells are tabs, Magic Initiate is one of them.
- Beside a locked "Next" stands what is missing. The browser version only locks the button.
- What goes on lies at the bottom right, what goes back at the left or top right.
- "New fight" at the end of a fight takes the same heroes again; "Menu" is there too.
- Lists follow the focus only while the keyboard is in use, or a click at the edge of a list would be lost.
- A half-finished hero and party also survive a restart, not only a reload as in the browser version.
- As in the browser version, one can leave "Class" with too few weapon masteries; the last step then says so and locks "Create".
- **New texts of the menus**, reviewed against `docs/writing/guide.md` as labels and messages (each says what happens or what to do, none promises something the game cannot do yet): "Quit", "The current fight will not be kept.", "Try again", "Loading…", "The rules server stopped. It is being started again.", the same with "this fight is lost", "The rules server does not start. What it said is in …", "Portrait", "The portrait does not change your equipped items or stats.", "Could not load the portraits. Your suggested portrait is still available.", "Choose n class skills, or clear them all for the default set.", "Choose n expertise skills, or clear them all.", "Spend all 27 points to continue.", "Fill every spell list to continue.", "Finish Magic Initiate (…) to continue.", "Choose two different abilities.", "Class skills — n/m", "Expertise — n/m", "Step n of 9", "Review", "Rename party". All others are the browser's own.
- **Appearance:** the look belongs to a new hero only; heroes made before keep the figure of their portrait. There is no step to change the look later.
- As long as nothing about the head was chosen, another body brings its own face and hair along. Another species keeps what was chosen; an elf gets pointed ears, and the others do not keep them.
- "Undo" goes back up to 80 steps, one slider moved is one step. It ends with the step. A double click on a slider sets it back to the middle, and near the middle it stays there. The arrow keys move it by a tenth.
- **New texts of the step**, reviewed against `docs/writing/guide.md` as labels: the names of the parts, sliders, styles and colours (those of the workshop, with American spelling), "Drag to turn, or press Q and E. Scroll to move closer.", "Whole figure", "Head", "Turn left", "Turn right", "Random body" (face, hair, colors), "Random everything", "Reset face", "Undo", "Own color", "Height and build do not change your stats.", "There is no beard for this face.", "On the map, this species keeps the figure of its portrait. You choose the portrait on the Confirm step.", "This copy of the game has no bodies to choose from. …", "Preparing heroes…".
- Skin below clothes is taken away where nobody can see it, or it would show through when a hero falls. The workshop's tool does not do that.
- **Story:** talk, news and the ending stand below the picture of the place, not in the column, so they can be read without scrolling. Equipment, documents and the large map are a sheet over the picture instead of a long list in the column. The small picture of the place is left out, because the large one is behind it.
- The next adventure of a saved party is chosen with buttons, not with a list to unfold.
- In a fight of an adventure the column stays, as in the browser version, and shows what `WorldHUD` shows there. The map is moved and zoomed so that the fight fits beside it. "Menu" is only in the column then.
- **New levels:** the sheet with gains and choices lies in the middle over the story, however long it is, with its two buttons always in sight. The lists of spells are the same as in the creator. A refusal of the server stays to be read until something is accepted.
- The large map shows only the site where the party is, as in the browser version. The way to another site is a button.
- "Saved parties" says "Loading…" after coming back from a game until the new state is there, instead of showing for a moment what the party had before.
- Short forms in the texts of spells ("10 gal", "300 yd", "15 mi", "1 in of metal") are put into metric as well.
- **New texts of the story**, reviewed against `docs/writing/guide.md` as messages (each says what happens, none promises something): "This adventure cannot be played in this version yet.", "The rules server stopped. It is being started again. Load the adventure to go on." All others are the browser's own.
- **Campaign:** commissions, supplies and rest, utility spells, trade, regions and equipment are sheets over the picture; whatever is opened last lies on top. What the browser version unfolds is a row of buttons.
- **Regions:** all are listed as the server offers them, with picture, levels and text. "Enter optional arc" is locked for those that are still to come and says that this version cannot play the region yet; so are commissions in the castle that lead into one of them. An expedition that was saved inside a region by the browser version can be loaded; it says so and offers the way back to the castle that the server offers. The sentence above the list is our own, because the browser's names parts of the program ("orchestration").
- **Inside a region** the place looks like a district: painted picture with people, text below, choices in the column. What the browser version lists one below the other in its ledger is a row of pages (factions, clocks and signals, camp and map); the ledger takes the height that the choices leave free. The map of the region can be opened large.
- **Before part 2 of Borders** the game asks once more, because the party cannot return to part 1. The browser version goes on without a word. Regions whose parts are not one-way do not ask.
- **Legacy** begins in the castle's temple and uses the gate and the inn as its own places. Choices are grouped (sun-shutters, fight, rest and retreat, travel, scrolls); the ledger has the pages sun-shutters and ward, temple scrolls, map. Lost maximum hit points stand in a violet box with the places that restore them.
- About rumor 13 the ledger only says how far the party is with it, and who is behind it once it has been proved false. The browser version gives the answer from the beginning.
- The rule for reading scrolls is given as the rules have it ("Spell Scroll", rules/SRD_CC_v5.2.pdf); the browser's sentence is wrong. The ward is "active" while it waits for its fight; the browser version says "used".
- Fights in the conclave have the light of a room, with sun rays when the shutter is open. The browser version goes by the place where the party was in the castle.
- Who stands in sunlight carries the picture of a sun; the letters "IN" stood there before.
- Words from the planning are left out of our own headings: "Part 2" instead of "Slice 2", names instead of ids in reports of witnesses, only Sigrun's force under her march, no unnamed clocks of other regions. Labels of buttons are the server's and stay as they are, also "(Live 3D Battle)" and hex numbers.
- A message that only repeats the description of the place is not shown twice.
- Bare codes of the server that can come up in a region are put into sentences (`CODES` in `scripts/link.gd`); every other code is shown with spaces and a period.
- **New texts of the regions**, reviewed against `docs/writing/guide.md` as messages and labels: "Go on to part 2? The party cannot return to part 1 of this region.", "Go on to part 2 →", "← Castle Blackmarsh", "Finish this fight or withdraw from it first.", "It is too late for that.", "It is too late for that. Defend the palisade at Blackoak instead.", "The party cannot travel there from here." With Legacy came: "The party cannot withdraw from this fight.", "The charm does not work here. Save it for a fight further inside the conclave.", "That is not enough for a report. Mara Venn also needs what the coven knows about the conclave.", "Maximum hit points lost to Life Drain" with "Sera (−12). Restored at the Temple of Thor (120 gp), at the Coven Shrine (60 gp), or by a long rest at the Scholar’s Inn.", "Rumor 13: not heard yet" (heard, confirmed, proved false, seen), "Coven ward: ready" (active, used up), "Open · sunlight", "Closed · DC 13", "Tried already, until a short rest: Sera", "Ready. It can be activated before a fight in the conclave.", "Active for the fight: Barracks.", "Used up.", "Sir Autse Darkheart commands the conclave alone.", "Only a hero with the spell on their class list can read a scroll. If its level is higher than they can cast, they need an ability check, DC 10 + the spell’s level.", "Can read it: Sera", "Nobody in the party has this spell on their class list."
- **Room map:** the room stays visible while the server works out the next step, with a note; the browser version empties the view for that time. The server takes 4 to 5 seconds for it, at times more than half a minute.
- A Hit Point maximum that a monster has lowered stands on the portrait outside fights too ("−25 max HP"); the browser version says so there only during a fight.
- **Slow requests:** after a few seconds a line says that the server is still working. A fight of the campaign needs a good second for every request.
- **Arrow keys** move only inside the row or list that has the focus, and at its end to the next one that Tab reaches too. Godot's own rule looks for the nearest button on the screen and jumped into other lists and behind an open sheet. This holds for all of the game.
- The rooms below the castle get a stone floor and dim light like every other cellar. The browser version decides that by words in the name of a place, and the lower works have none of those words, so it shows a meadow at dusk there.
- **New texts of the campaign**, reviewed against `docs/writing/guide.md` as messages and labels (none promises something): "The game server is still working…", "Bram cannot move anywhere from here." (where the browser version leaves the room map without a word), "This region cannot be played in this version yet.", "This expedition is in one of the regions. This version cannot show it yet.", "These regions are optional and meant for heroes of level 5 and higher. Your party, gold, and XP stay the same wherever you go." All others are the browser's own.
- Every window has its own session and its own server. The session is not kept over a restart, because the server ends with the window.

## Step 5, part B: how it is done

- **Storing.** One optional field `look` in `CharacterDraft` and `CharacterRecord` (`engine-backend/models.py`), left out when empty, so old files stay the same byte for byte. No rule reads it, nonsense is refused, `tests/test_hero_look.py` checks it. It does not appear in the description of the API, so the browser version's generated types did not change. The portrait stays in `kind`, as before. The state of a fight does not change: a unit has the id of the stored hero, and Godot reads the look from `/characters`.
- **Which unit is which hero.** Same id and same `kind`. Turned into a wolf it is the wolf, changed back it is itself again. Who chooses drawings in the settings sees the drawing of the portrait.
- **Building** takes 1 to 4 s the first time, in threads, and begins as soon as a hero is made or chosen for the party. Afterwards the figure lies ready (0.1 s). In the creator, in shirt and hose, a change of the face shows after 0.1 to 0.5 s; colours at once.
- **Clothes until step 8**, by class: barbarian, fighter, ranger, rogue: the outfits of today's models. Cleric: mail over gambeson, mace and shield. Paladin: half plate without helmet, sword and shield. Druid: hide, staff. Bard: studded leather, rapier and dagger. Monk: tunic, quarterstaff. Sorcerer: shirt and vest, dagger. Warlock and wizard: robe, staff. So a fighter with a greatsword still carries sword and shield.
- **Species.** Human and elf: man or woman. Dwarf: one body. Every one of the three faces can be chosen for every body. Dragonborn, gnome, goliath, halfling, orc and tiefling keep the figure of their portrait; the step shows that figure and says so.
- There is no movement for casting a spell; the attack stands in, as with today's models. Hair under hoods and helmets is not carried over; heroes go bareheaded until step 8.

## Units: metric (decision of the owner, 25 December 2026)

- **Players of the Godot version read meters, kilometers, kilograms and liters**, with American spelling. The height of a hero is in centimeters.
- The rules PDF, the server, stored games and the browser version stay in feet and pounds. Godot converts a text when it shows it (`scripts/metric.gd`), so every text of the server is covered, also those of later steps. New texts of the Godot version may be written in either.
- 5 feet = 1.5 m, as on the map; a mile = 1.5 km; a pound = 0.5 kg; a gallon = 4 l; a yard = 0.9 m. These are round values, so distances stay whole numbers of tiles. A cubic foot is 0.027 m³.
- Labels, buttons and hints ask Godot's translation, and that is where the conversion sits. `text` keeps the original, so the comparisons with the browser version still compare the same words. Controls that draw their letters themselves call `Metric.of()`.
- Left alone: "at your feet", a farmer's yard and the like. Written-out numbers become figures: "ten feet" is "3 meters".

## Known faults

- **Server, in both versions (fixed on server 26 December 2026):** in the demonstration `visual_f6` "End Turn" was refused with `botanical_flight_encounter_mismatch` (`engine-backend/adventure/botanical_flight.py`). Fixed in `engine-backend/game_visual_fixtures.py` (`encounter.visual_f6` now builds a self-contained 12×12 measured botanical fixture; `engine-backend/tests/test_visual_fixtures.py` `5/5` pass and live browser End Turn verified `HTTP 200`). Played again in Godot on commit `498d61e`: no faults.
- Models, for the other job: hems of the fallen mage (up to 29 cm), coat of the ranger (19 cm) and strips of the barbarian (12 cm) go through the ground when they lie; shoes sink in 2–3 cm. Nothing was changed on them.
- `skeleton` `idle` has no full drawing, only the small sheet; its green edges are taken out while cutting.
- A fallen monk shows a tiny speck of skin at the left and right edge of the collar, a barbarian and a cleric a light spot there at most.
- **Text of the adventure, in both versions:** the description of the mill's undercroft contains a sentence for authors: "The authored noise penalty has no defined mechanic; no extra penalty applies." Not changed.
- **Resolved on 26–27 December 2026:**
  - `13` Ostrobard/Dragon Mountain campaign creatures (`cee_three`, `centaur_trooper`, `chimera`, `dryad`, `gargoyle`, `griffon`, `hippogriff`, `manticore`, `naomi`, `red_dragon`, `roc`, `wizard_of_the_isle`, `wyvern`) registered in `tools/kinds.py` and imported into `sprites/`; 4 model heights synced (`monk`, `npc_sela`, `miller_corpse`, `rat_swarm`) and redone Ned portrait/sprites re-imported.
  - `visual_f6` HTTP 500 across `reset()` and borrowed dice leakage (`f9b2c0b`, `81297a0`); Herbarium spider combat + live combat autosave (`f9b2c0b`); Castellan `"Talk to actor.bmu2.thale"` speaker name (`f9b2c0b`); Legacy sun-shutter RNG, post-coven partial report, post-victory warnings/portraits/shutters, `collect_cache`, and Rumor 13 status (`f9b2c0b`); regional downed-hero recovery (`abb0534`), round-wrap combat replay (`6f46676`), and Blackmarsh regional service/name cleanup (`f844c23`).
  - `same_body.mjs` ("Tall monk" clothes, now `8/8` `all the same`), `menus.tscn` single-run hero leakage (now `269/269` `0` faults), `playback.gd` non-attacking model skip, and `record.gd` metric log translation.
- **Server, campaign, in both versions** (details in [learnings](../learnings/2026-12-26-godot-campaign.md)): the room map currently supports only supported measured-body parties (levels 3–5, now gated cleanly via `room_map_available`); every request of a campaign fight takes a second and more, a step on the room map 4 to 5 seconds and at times over half a minute.
- Rights of sprites, portraits, bodies and sounds are partly unclear: [RIGHTS.md](RIGHTS.md).
- Once, of all the mouse runs of step 7 C, the first click right after closing the menu ("Engage Gatehouse") had no effect; the second one worked. The cause was not found. The script now says when a button has moved away under the mouse, and it did not happen again.
- Once a headless program of `same_campaign.mjs` ended with a memory error after it had printed its result; the comparison itself was complete.
- Once, of many runs of the demonstrations by keyboard, one of the hidden programs ended with an error code although all its fights were played without a fault. More than 150 further programs ended cleanly, so the cause is not known. `play_demos.py` now names the program, its code and its log.

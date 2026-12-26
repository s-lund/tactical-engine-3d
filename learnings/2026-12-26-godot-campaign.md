# Godot client: findings from the districts of the Blackmarsh campaign (26 December 2026)

Step 7, part A of [prompts/1-game-to-godot.md](../prompts/1-game-to-godot.md). State and tests:
[game-godot/PROGRESS.md](../game-godot/PROGRESS.md).

## Faults in the client that only playing found

- **Arrow keys left the open sheet.** Godot's own arrow navigation looks for the nearest button on
  the screen. From the row of buyers it jumped into the list of goods, and from there to buttons
  behind the sheet; some buttons could not be reached at all. Arrows now stay in the group that
  has the focus and go on with the next one Tab reaches too (`Hud.arrow` in `scripts/hud.gd`).
- **Spells after a rest opened below "Supplies & rest".** The rest is taken from one sheet, and its
  answer opens another. Both lie in the same layer, in the order they were made. Whatever is opened
  last is now moved to the top (`Sheet.open`). The scripted player with the mouse did not notice,
  it only reported that spells could not be put off; a picture showed why.
- **A meadow in the cellar.** Which ground and light a fight has is decided by words in the name of
  the place, and the ids of the lower works (`loc.bmu2.…`) contain none of them. The browser version
  shows a meadow at dusk there. Godot's list has these places now (`INDOORS` in `scripts/land.gd`).
- **The room went dark after every step.** The answer to a step does not contain where one can walk
  next; that is a second question of several seconds. The room as it was seen last stays until then
  (`Link._still`).
- **A choice of spells that was put off had no button.** The comparison of states did not find it,
  because no state it had seen contained one. Recorded games are now part of the comparison.

## Working with the campaign's server

- What is on the map has an order: a spell cast outside a fight, then a round against an object,
  then the fight. The quiet room map comes last. `Link.arena` is the only place that knows it.
- A named save makes a party branch of its own, so `party_id` differs after loading. Everything else
  is exactly as it was.
- A fight that was autosaved, or a named save in a fight, loads only while every Python file of the
  server is unchanged. All tests of saves ran against a clean copy of commit `38d5b4d`.
- **Tests must name the server they use.** While another thread changes the server, a test that
  starts `engine-backend/` of the project reports its half-finished work as faults of Godot.
  The variable `BACKEND` makes the game and its tests take another copy.
  Before looking for a cause in the client, repeat the test there.

## Faults of the server, written down and not changed

- The room map and casting on it are only for a party of fighter (Champion), sorcerer (Draconic),
  cleric (Life) and rogue (Thief) of level 3 to 5. Every other party is told `room_map_available`
  too and then refused with the bare code `botanical_flight_checked_quartet_required`.
- With "Autosave live combat" switched on, the fight with the spiders in the herbarium cannot begin:
  `native_elapsed_actual_speculative_district_owner_required`
  (`game_botanical_scene_elapsed.py`). With it switched off it begins. Ordinary fights are not affected.
- Some refusals are bare codes instead of sentences, such as `disarm_tool_required`.
- A hero can still be stuck in a web when the fight with the spiders is over. The ways out are offered
  all the same, and each is refused with the bare code `campaign_web_departure`. Nothing says that the
  web has to be struck first, on the room map ("Attack the binding web"). Both versions.
- Every request in a campaign fight takes at least 1.1 seconds, a step on the room map 4 to 5, at
  times 41. All other requests wait during that time.
- In the castellan's hall both versions offer "Talk to actor.bmu2.thale". The names of speakers come
  from `scene.portrait_names`, and the castellan has no portrait, so there is only his id.

## The scripted player

- It has to wait one frame before it presses something, because what has just been opened gets its
  place in the next frame.
- What a script never does, nobody has seen. Three things were missing until the end: supplies in a
  fight, the web that is left after a fight, and the room map with the keyboard alone.
- Torches burn down. Without a light nothing can be charted, so it buys new ones, as a player would.

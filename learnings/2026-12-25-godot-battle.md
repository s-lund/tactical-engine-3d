# Godot client: findings from the first whole fight (25 December 2026)

Steps 1 and 2 of [prompts/1-game-to-godot.md](../prompts/1-game-to-godot.md). State and tests:
[game-godot/PROGRESS.md](../game-godot/PROGRESS.md).

## Server

- **A sandbox fight never ends.** With every enemy down, or the whole party at 0 hit
  points, the server goes on rotating turns and no field of `GameState` says that the
  fight is over. The browser version shows nothing either. A client has to read the lists.
- **`session_instance` stays the same for a new fight** (`POST /game/init`). A client that
  keeps figures by unit id lets the old ones glide to the new places. The Godot client
  forgets everything when it asked for a new fight itself.
- `visible_tiles`, `ability_tiles`, `area_aim_tiles` and others can be `null`. For
  `visible_tiles` that means "no fog", not "nothing seen".
- During a move `position` is still the start; during a blow `hp` already is the result.
  Hit points on screen may only change when the weapon lands.
- `auto_end_turn` goes on after the party has fallen, so a client that follows it keeps
  the enemies walking behind its closing panel.

## Godot

- **Thin tree crowns.** Blending leaves with alpha adds up to a solid crown, because dozens
  of layers lie behind each other. A depth pass before
  it made the crown vanish altogether (cause not found), and the stencil keeps whatever is
  drawn first, often the trunk. Leaving out pixels in an even pattern needs no sorting and leaves
  outlines whole.
- A script given with `--script` is compiled before the autoloads exist. Classes that use one
  have to be loaded later with `load()`.
- `--export-pack` works without export templates.
- A screen set to 30 Hz caps the game at 30 pictures a second, also without vsync in a
  window. `DisplayServer.screen_get_refresh_rate()` tells; measure the time of the graphics
  card instead of counting pictures.

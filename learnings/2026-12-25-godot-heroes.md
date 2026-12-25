# Godot client: findings from the heroes' own bodies (25 December 2026)

Step 5, part B of [prompts/1-game-to-godot.md](../prompts/1-game-to-godot.md). State and tests:
[game-godot/PROGRESS.md](../game-godot/PROGRESS.md).

## Faults and their causes

- **The game stood still for ever** when a figure was needed at once and a thread was still building
  it. The thread hands its meshes to the graphics card through the main thread, and that one waited
  for the thread. Whoever waits now keeps passing things on (`HeroShape.wait_for`). It showed only in
  the speed test, because the menus wait picture by picture.
- **Closing the window for a colour crashed Godot.** The window told about it, the page was built
  anew at once, and the button the window belongs to was taken away while it was still closing. The
  page is now built afterwards.
- **A name of a colour was never found:** the keys of a constant dictionary written as `{Warm = …}`
  are not `String` for `is String`.
- **Skin came through the monk's tunic when he fell.** Clothes follow the bones a little differently
  than the skin. The import now marks skin that lies under cloth; where nobody can look in it is left
  out, near the edges it is pressed in by a few millimetres.
- **An old figure was shown after the files had changed.** Kept figures carry the version of the
  files they were made from; the version is now worked out from their contents.
- `HSlider.custom_step` does not exist for scripts; the arrow keys are handled by the slider's user.
- Two groups of controls with the same name were one stop for Tab, so the first sliders could not be
  reached.

- **The program crashed on closing** once a translation written in GDScript was registered (units in
  metric). Godot takes the scripts away before it lets go of its translations. `Metric.end()` removes
  it when the tree is left. The tests showed no wrong text, only the exit code told.

## Working

- An existing script, `look.gd`, was overwritten by a new one of the same name. Git had the same
  version, so nothing was lost. Look whether a name is taken before writing a file.
- `--size` belongs to the game and comes after `--`. Before `--` Godot does not know it, starts the
  main game and uses the player's own folder. Godot's own option is `--resolution`.
- A figure in the menus needs a world of its own, but the light of our shaders is the same for all
  worlds. The map gets its light back when the page closes.

## Comparing with the workshop

- `figure.js` runs in Node, so eight heroes are compared point by point (`tests/same_body.mjs`).
  Below the chin up to one point in 200 may differ: the workshop rounds places to the cells of a map,
  and a tenth of a millimetre decides which cell it is.
- 444 MB of clothes became 124 by keeping only differences to the plain body, in whole steps.

## Server

- A new optional field must not change old files or the browser's types. `exclude_if` leaves it out
  when it is empty, and `SkipJsonSchema` keeps it out of the description the types are made from.

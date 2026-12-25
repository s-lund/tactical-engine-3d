# Godot client: findings from menus and character creator (25 December 2026)

Step 5, part A of [prompts/1-game-to-godot.md](../prompts/1-game-to-godot.md). State and tests:
[game-godot/PROGRESS.md](../game-godot/PROGRESS.md).

## Faults that only showed when somebody really clicks

- **A click got lost at the edge of a list.** `ScrollContainer.follow_focus` scrolls when an entry
  takes the focus, and an entry takes it when the mouse button goes down. A half-visible entry
  moved away under the mouse, the button came up over another one, and nothing happened. The
  lists of the fight had the same fault. Now lists follow the focus only while the keyboard is
  in use (`Ui.follow`).
- A mouse wheel event needs its release too. Without it Godot keeps sending the next click to
  the list. That was a fault of the script that plays, not of the game.
- **Enter went back instead of on.** While a list was loading, "Back" was the only button and had
  the focus; when the list came, the focus stayed there. Loading, loaded and failed now count as
  three different screens, and each puts the keyboard on the first thing to do.
- A button that is locked while the server is asked loses the focus. The menu remembers where it
  was and gives it back.
- An old error stayed on the screen after the rules server had been started again.
- The script that plays got stuck for seven rounds: it walked to the tile nearest to an enemy as
  the crow flies and stood behind a wall. A tile where a turn began now gets dearer each time.

## Comparing with the browser version

- The creator is split in two: `hero_draft.gd` knows choices and limits and draws nothing,
  `creator.gd` draws. The test drives the drawn buttons, so it checks both.
- Random choices there and back found what a straight walk through the steps does not: clicking
  the background that is already chosen sets its increases and skills back, and the order of
  spells matters when they are laid out in two columns (row by row, not column by column).
- The browser lets one leave the step "Class" with too few weapon masteries; only the server says
  so on the last step. Godot does the same.

## Godot

- `LineEdit` tells about new text one frame later. A test has to wait before it looks.
- Arrow keys look for neighbours by position. Directly after a page is built there are no
  positions yet, and the first button wins. Wait one frame.
- `bool(null)` is an error, `get_meta(name, null)` complains as if no default were given, and
  `_get` is taken by every object.
- A headless window is tiny unless it gets a size, and lists then lay out differently.

## Hair on a head, tried for part B

- Glue, sliders and neck are sums of shifts; only what is worn makes it complicated. Without
  headgear about 250 lines of GDScript do the work of `dressing-room/heads.js`.
- The workshop's code runs in Node without a browser when the pictures are taken out of the GLB
  files before three.js reads them. So a port can be compared point by point: the four heads
  tried differ by less than a thousandth of a millimetre.
- Time for one head: 0.5 to 1.5 s for looking at the clothes, 0.05 to 0.3 s for face and hair.

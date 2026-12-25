# Godot client: findings from the controls (25 December 2026)

Step 4 of [prompts/1-game-to-godot.md](../prompts/1-game-to-godot.md). State and tests:
[game-godot/PROGRESS.md](../game-godot/PROGRESS.md).

## Comparing with the browser version

- **The browser's components run in Node without a browser.** Node's `registerHooks` translates
  `.tsx` on the way in, a page of code stands in for React's hooks, and the part of `page.tsx`
  that puts the controls together is cut out of the file by its syntax tree. So the test always
  asks the code of today, and pressing a button in it returns the very action it would send.
- Pressing every button changes the state of the page. Lists have to be closed again before the
  next look, or the test finds "missing" buttons.
- The test found what no picture shows: Godot forgot the inspected creature with every button,
  the browser only when something new is taken up.
- One server does one thing at a time. Eight players need eight servers.
- Demonstrations do not reach everything. Flying, shares, tied heroes and sets of weapons came
  from the named test cases in `scripts/qa_fixtures.py`.

## Server

- In `visual_f6` "End Turn" fails with `botanical_flight_encounter_mismatch`: the check of
  `botanical_flight.py` refuses an encounter that was not begun through the campaign. The browser
  version has the same fault.
- A cast can answer with a `playback` before the new choices (heights of flying) are there.
  Confirm it first, then look.

## Godot

- **A picture nobody holds turns into a white square.** `draw_texture_rect()` only notes a number;
  if the texture is loaded inside `_draw()` and dropped, it is gone before the frame is drawn.
  Keep it in a variable of the control.
- Minimum sizes are only right once a control is in the tree, because the theme's font counts.
- A freed panel stays valid until the end of the frame. Ask `is_inside_tree()` before giving it
  the focus.
- Live regions for screen readers are in `AccessibilityServer`, not in `DisplayServer`.
- Without a display the window is 64x64. With `--size 1920x1080` layout, mouse and keyboard work
  headless, and ten whole games fit beside each other.
- `--script` runs before the autoloads and class names it needs are there; a test that uses the
  whole game is better a scene.
- Tests have to scale the window as the game does (`Ui.fit`). Without it pictures at 2560x1440
  showed controls a quarter too small, and everything seemed to have room.

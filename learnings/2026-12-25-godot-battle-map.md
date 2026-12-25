# Godot client: findings from the rest of the battle map (25 December 2026)

Step 3 of [prompts/1-game-to-godot.md](../prompts/1-game-to-godot.md). State and tests:
[game-godot/PROGRESS.md](../game-godot/PROGRESS.md).

## Server

- `meta.breaches` of a wall of ice is a list of `[x, y]` pairs, while `burning_tiles` of a web has
  the keys `"x,y"`.
- An `AreaEffect` keeps its id while its tiles move (flaming sphere, spirit guardians). Compare
  tiles and `meta`, not only the id.
- No field asks for weather. The rain of the browser version is a choice in its address line.

## Godot

- **Colours of MultiMesh instances, of vertices and of decals are taken as they are**, not as sRGB.
  Everything looks washed out until they are converted (`srgb_to_linear()`, or `pow(c, 2.2)`).
- **Puffs of fog are cut by the ground** in a straight line. Shifting them towards the eye by a
  part of their size, which an orthographic view does not show, avoids it without a depth texture.
- Decals fall on everything below them, figures too. The ground lies on a layer of its own and
  the decals only see that one.
- An effect on an audio bus works **before** the volume of the bus. What `AudioEffectCapture`
  hears on the master bus still has to be multiplied with its volume, or a test calls a silent
  game loud.
- Without a display (`--headless`) a window says it is minimised. Whatever rests while minimised
  has to ask `DisplayServer.get_name()` first.
- Sound players that are not placed in space have no left and right. Five buses with a panner
  each do it.
- `pow()` of a negative number gives black dots along a line in a shader; clamp first.
- A new `class_name` is unknown until the project was imported once (`--headless --import`).

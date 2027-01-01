# 3D asset skill, tested on the gargoyle

What the first complete run of [.agents/skills/3d-assets](../.agents/skills/3d-assets/SKILL.md) taught. The rules are in the skill; here are the root causes.

- **Hands melted to the thighs.** In the rest pose the hands touched the thighs, and the clay joined them to one skin. Every movement then pulled sheets from hand to thigh. No old check saw it, because the mesh was closed and on the ground. `a3d.py check` now measures how far skin is pulled out between distant bones.
- **Black blots in the folds.** The ink followed the curvature of the reduced mesh, which peaks at single points. A line needs a value that is even along the fold: height below the smoothed surroundings on the fine clay, once narrow and once wide.
- **Arms through the jaw.** Pictures did not show it. The pass-through test did, but said only yes or no. It now gives the depth. Posing by hand failed four times; a search on the real skin found free poses in under a minute.
- **A tester that lied.** The quick pose tester first called bad poses free: the finished file is scaled to the height on its card (here 0.93), the builder is not. Compare a new tool with the finished result once before trusting it.
- **Model null in the game after a clean import.** Godot reads a file in again only if its time changed, and the pictures it took out earlier had been moved away as old. Its fingerprint in the `.import` file is not that of the picture in the model. Delivery now forces a fresh import and counts the pictures afterwards.

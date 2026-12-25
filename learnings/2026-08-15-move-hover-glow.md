# Hover glow for reachable move tiles

## Problem
Reachable tiles used a flat sky-blue fill. Hovering the map gave no extra cue for the tile that a click would actually move to. Billboard sprites are larger than one cell, so per-mesh `onPointerOver` on tiles misses (the sprite steals the ray).

## Fix
- Keep the reachable fill, and add an additive cyan rim around every valid move tile.
- On hover of a reachable tile, add a brighter outer glow so the click destination is obvious.
- First pass used additive blending on fill + halo + rims and blew the hovered tile out to white. Use normal blending and **rings** (not a solid overlay) for the glow around the tile.
- Pick the hovered cell by intersecting the pointer against the Y=0 ground plane (DOM `pointermove` on the canvas), not tile meshes. Camera yaw does not need a separate mapping: the glow is on the tile in world XZ.
- Invalid / occupied / unselected tiles do not glow. Cursor is `pointer` only on reachable tiles.

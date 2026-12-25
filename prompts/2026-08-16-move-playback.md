# Prompt log: path slide on move

## Intent
When a move is made (player, NPC, or monster), slide the figure along the optimal path instead of appearing on the target tile.

## Locked behavior
- Slide speed: 180 ms per orthogonal hop, 270 ms per diagonal hop.
- Backend owns the path. Visualizer walks that waypoint list (tile center to tile center), it does not compute a path.
- Facing updates each hop to the local step direction.
- Player Cancel / Esc: stop on the nearer tile of the current hop, leftover MP stays. Input otherwise locked while sliding.
- End Turn AI chases play as the same slide, HUD locked, not player-cancellable.
- Future perception/reveals will interrupt in-progress movement via the same cancel (added to `PLAN.md`).

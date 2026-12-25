# Move playback (path slide)

## Problem
`move` and End Turn chase snapped figures to the destination tile. The engine already had the cheapest path (`PathResult.path` / `facings`) but did not send it, so the visualizer had nothing to walk.

## Fix
- Backend owns the path. `move` and each AI chase put a `move_playback` on state (path includes start, one facing per hop). Position and MP do not change until `settle_move` or `cancel_move`.
- The visualizer only interpolates **between consecutive backend waypoints** in world XZ. It does not invent a path or remap for camera yaw.
- Slide timing: 180 ms orthogonal, 270 ms diagonal (matches 1.0 / 1.5 MP).
- Facing updates every hop to that step’s direction; the 8-dir sheet is still camera-relative.
- Player Cancel / Esc snaps to the nearer tile of the current hop (halfway commits the step) and spends only that prefix. AI slides are not player-cancellable.
- End Turn queues every goblin chase and stays on the enemy side until the last `settle_move`, then player MP refills.
- Later perception/reveals should reuse this cancel (backend-chosen stop tile). See `PLAN.md`.

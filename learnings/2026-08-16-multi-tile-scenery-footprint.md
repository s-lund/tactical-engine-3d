# Multi-tile scenery occupancy (2×2 boulder)

## Symptom
A “4-tile stone” cannot be four 1-tile props or a 1-tile sprite that merely overhangs. Pathfinding would only block one cell.

## Root cause
`Unit.position` was the only occupied cell. `_occupied` added that one tile. The visualizer planted the billboard on that origin and used `PLANE_SIZE` (2.4). Doubling scale for a 2×2 *and* using art that already fills the 256 cell made a ~5-tile mountain.

## Fix
- Backend: `footprint_w` / `footprint_h` on `Unit` (default 1×1). `occupied_cells()` is origin plus the rectangle. `_occupied` unions those cells. Spawn finds a free rectangle; init exclusion applies to every cell of the footprint.
- Visualizer: expand occupied meshes from those fields. Plant the sprite at the footprint center: `gridToWorld(x + (w-1)/2, y + (h-1)/2)`. Do not invent extra blocked tiles.
- Boulder scale: `PLANE_SIZE * (1 + 0.35 * (span - 1))` so a full-cell 2×2 rock covers the square without a 2× plane. Trees can keep full span scale for canopies.

Do not lift the sprite on world Y. Foot pivot stays `15/256`.

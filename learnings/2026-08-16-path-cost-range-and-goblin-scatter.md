# Path-cost range and goblin scatter (2026-08-16)

## Range looked like a circle through obstacles

Movement already used 8-dir Dijkstra (ortho 1.0, diagonal 1.5) with occupied tiles in `blocked`. Two gaps still made range feel like a Chebyshev circle:

1. **Diagonal corner-clip.** `Grid.neighbors` allowed a diagonal step even when an orthogonal corner was scenery or another unit. A bush barely notched the fill; you could squeeze “through” the corner.
2. **Melee used raw 8-adjacent coords.** `is_adjacent` ignored the walkability graph, so a diagonal swing counted even with a wall on the corner. There is still **no LOS** — attack is hop-count on the same graph (melee = 1 hop). Occupied enemy tiles are legal destinations; other blocked tiles still cut the fill.

Fix: diagonals require both orthogonal corners walkable. `reachable_tiles` / `strike_tiles` stay Dijkstra path-cost. `attackable_unit_ids` uses `in_step_range` with the same neighbors. Range wraps around obstacles instead of going through them.

## Goblin 3×2 sat on the party’s doorstep

`pick_warband_tiles` packed a 3×2 at `(6, 10)` (one rank north of the default south party). Scatter now uses `opposite_half_rect(encounter, approach)`:

- attacking/stumble + S → north half `y=0..6`
- + N → south half `y=8..14`
- + W → east half `x=8..14`
- + E → west half `x=0..6`
- defended (center, faces S) → south half `y=8..14`, still excluding the 3×3 zone

Six bins across that half (3 along the party line, 2 in depth; axes swap for E/W), inland jitter, Chebyshev gap 2. Not a far-edge clump. Warband faces the party. Deployment exclusion is unchanged (init-only).

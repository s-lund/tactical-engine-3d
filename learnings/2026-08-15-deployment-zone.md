# Hero 3×3 deployment zone

## Rules (grilled)
- Attacked / defended → 3×3 centered on the 15×15 (`x=6..8, y=6..8`).
- Attacking or stumble → 3×3 flush on the approach edge, centered on that edge. Approach is the strategic-map side the party comes from (not built yet). Sandbox default: **attacking from the south**.
- Exclusion is **init only**: bushes and enemies must not spawn in the 9 tiles. After battle starts anyone may walk through them.
- Formation: inward-most rank of the 3×3 (closest to the fight), facing inward. fighter → mage → cleric west-to-east (or north-to-south on a column).
- Overlay: amber highlight now, hidden after the first hero move or End Turn. Later this becomes a real pre-battle deployment phase (logged on `PLAN.md`).

## Geometry
South attack (default): zone `(6..8, 12..14)`. Front rank `y=12`, facing `N`. Skeleton keeps `(7,0)` because that tile is outside the zone. If the zone covers `(7,0)` (north approach), pick the north-most free tile closest to center x.

`POST /game/init?encounter=defended` and `?encounter=attacking&approach=N` are already wired for when the strategic map exists.

## Visual
Backend owns `deployment_tiles` and `show_deployment_zone`. The visualizer only tints those cells. Camera yaw does not remap the zone: it lives on world XZ like the rest of the grid.

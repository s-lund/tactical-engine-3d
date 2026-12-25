# Terrain bushes: new bucket, chest-high cell, scenery occupancy

## Where they live
Characters already occupy `characters/player` and `enemies/<type>`. Bushes are scenery, so they go in a new bucket:

`assets/sprites/terrain/bushes/<stem>/`

copied to the same relative path under `map-visualizer/public/assets/`. Trees can later sit beside them as `terrain/trees`.

## Do not stretch props to mage height
`build_sheet.py` used to always scale the opaque bbox to 210px (mage cell). A chest-high bush would become as tall as the mage on the billboard. Use `--target-height 148` and keep foot pad 15 so the mound sits on the tile with empty cell above.

## Occupied brown crushes dark foliage
Binary alpha can still look like a stain: luma 32 olive on occupied `#78716c` reads as a hole. Bushes stitch with `--luma-floor 52`. The frontend `punchBlackToAlpha` edge flood (threshold 16) is unchanged.

## Backend is occupancy, not a fake visualizer sprite
`controller="scenery"`: listed in `units`, occupies the tile (pathfinding walks around), not selectable, not chased, MP 0. Blocking LOS is a later flag; these three do not.

## Plant cameras
A "top-down bush icon" stands up as a wreath on the vertical billboard. Match the mage's ~40° isometric (crown + front face). Round symmetric shrubs may duplicate one South render into all eight cells after W/E prove the silhouette does not change.

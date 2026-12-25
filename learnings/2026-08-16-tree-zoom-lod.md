# Tree zoom LOD (canopy vs trunk)

## What we shipped
Three scenery trees: `oak_tree` occupies 2×2, `birch_tree` and `pine_tree` occupy 1×1. They block movement. The visualizer hard-swaps the idle canopy sheet for a bole sheet when local `camera.zoom > 36`. Backend does not know about zoom.

## Why a second sheet
A single 256-cell tree scaled to cover 2×2 still paints a full canopy when you scroll in, which hides adjacent units. The trunk sheet is the same camera/scale as the canopy, then the upper crown is clipped so only the bole remains. Same billboard size and foot pivot; only the texels change.

## Stitch trap
`build_sheet.py` fits foreground bbox to height 210. A leafless tree whose twigs fill the frame becomes a winter-tree silhouette, not a thin column. `--match-scale-stem` keeps canopy scale; a post-clip of the fitted cell (`oak` ~92px, `birch` ~118px, `pine` ~78px above the 15px foot) is what actually hides the canopy.

## Visualizer trap
`useLoader` throws if a trunk PNG 404s, and that error unmounts **every** sprite (Suspense is around the whole unit list). Copy public sheets before the map-check. `?zoom=` is read by `IsometricCamera` so Playwright can screenshot trunks without wheel events.

## Occupancy
`oak_tree` is 2×2 (pivot at the four-tile junction). `birch_tree` and `pine_tree` are 1×1 (pivot at the tile center). Same `footprint_w`/`footprint_h` as the boulder. Plane scale is milder than 2× so the art sits on that footprint instead of a five-tile mountain.

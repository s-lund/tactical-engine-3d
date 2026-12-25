# Combat arena ground tiles

Date: 2026-08-22

## What shipped

Visualizer paints a repeating 128×128 albedo on world XZ during adventure combat. Room still (`world.location_art`) wins; else locale (`adv.drowned_mill` → mill-floor timber); else gray checkerboard (sandbox, no `world`). Engine cells stay 1. No tile PNG paths in game state.

## Sampling

Cropping a perspective still and offset-blending it into a tile left a plus-shaped seam in every cell (blurry smear). The shipped tiles take **palette + grain stats** from a floor crop, then build a **periodic** plank / packed-earth / wet-stone albedo and color-match it. Script: `.cursor/skills/asset-creation/scripts/build_ground_tiles.py`.

## Repeat scale

One texture repeat per cell. `GroundAlbedo` is a single plane of `width * TILE_SIZE` × `height * TILE_SIZE` with `RepeatWrapping` and `repeat = (width, height)`. `TILE_SIZE` is 1.5. Per-cell `TILE_MESH` (0.96) planes would show gaps; the albedo plane fills them. Yaw is camera-only; UVs stay on XZ.

## Overlays

Textured path: albedo at y = −0.06; translucent fills (reachable / deploy / water / elevation) at −0.04; existing rims unchanged. Do not bake overlay color into the albedo mesh or cyan/amber blow out / hide the still. Sandbox keeps the old colored checkerboard meshes. No extra water texture.

# Feet on the diamond center, not the far vertex

`gridToWorld` already returns the occupied-tile / footprint center on y=0. A `THREE.Sprite` still *looked* planted on the far (top) vertex of that diamond at every 90° yaw.

## Cause

`THREE.Sprite` is spherical: the quad is parallel to the camera, including pitch. The isometric camera looks down, so camera-up has a world-XZ component toward the far corner. The foot pivot is the 3D tile center, but the visible base of the art rides up the screen with that tilt and reads as the far vertex. Occupied-tile highlights (the “resting area”) stay on the ground; the figure does not.

Copying `camera.quaternion` onto a Mesh is the same pitch. Lifting the pivot on world Y (`y = 0.85`) overshoots the other way and parks feet on the **near** vertex.

## Fix

Vertical plane, **yaw only** toward the camera (`atan2` on XZ). Translate the geometry so the 15px foot line (`FOOT_CENTER_V`) is at local y=0. Keep `mesh.position.y = 0`. 1×1 units stand on the tile center; 2×2 (boulder, oak) on the four-tile junction. Overlays stay on world XZ.

## Check

Headless Chromium, dismiss Credits, then screenshot. Overlay math on a full-page PNG is not enough: the first load is the Credits modal, not the map.

# Orthographic mouse-wheel zoom

## Pitfall
The isometric camera is **orthographic**. Zooming by changing orbit distance (or rewriting `left` / `right` / `top` / `bottom`) fights React Three Fiber’s resize path and can collapse the view. Distance is what keeps the 90° yaw orbit (`DISTANCE` 22, `ELEVATION` 18, `lookAt(0,0,0)`).

## Fix
- Mutate `OrthographicCamera.zoom` and call `updateProjectionMatrix()`.
- Default zoom stays `36` (Canvas camera prop). Clamp to `[16, 88]` so the 15×15 board cannot shrink to a speck or fill the near plane as a single tile.
- Wheel up (negative `deltaY`) increases zoom (in). Exponential step so notches feel even at any level.
- Zoom is local presentation (a ref on `IsometricCamera`), same as yaw — not game state. Ground-plane picking and world-XZ overlays keep working because the camera still looks at the origin; only the frustum scale changes.

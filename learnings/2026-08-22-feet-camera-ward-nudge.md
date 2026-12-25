# Camera-ward stand nudge + sprite layer pass

Player-eye report: every asset’s base sat **north** of the occupied diamond’s left–right midline (far / top vertex), and the yellow deploy-zone rims cut through hero shins.

## Cause

1. **Feet.** A vertical yaw-only billboard whose pivot is `gridToWorld` (tile / footprint center) projects the foot line to the geometric midline. In this ortho isometric view the body still paints over the far half of the diamond, so the figure *reads* as perched on the far vertex. Declaring that empty near half “correct” did not match the annotated screenshots. A world-Y lift (`y = 0.85`) had already been tried and overshoots to the near vertex.

2. **Yellow rims.** Deploy/reach/select rings are transparent meshes on the ground. With a single `gl.render`, they sorted on top of billboards (`renderOrder` 2 vs sprites that were 1, then 10 — still not enough once alphaTest / transparent lists mixed). Pixel counts showed amber `#f59e0b` through mage/cleric cores.

## Fix

- **Stand nudge (sprites only):** `standNudgeForYawSteps` in `SpriteBillboard.tsx` shifts the mesh XZ toward the camera by **half** the footprint AABB’s center→near half-diagonal (`STAND_NUDGE_SCALE = 0.5`). Scale 1 sat on the near vertex (too low). Overlays stay on `gridToWorld`. Baked into the mesh `position` prop (not only `useFrame`) so the first paint cannot snap back to the tile center. Logical path / facing still use the un-nudged tile.
- **Two-pass render:** `LayeredRenderPass` (`useFrame` priority 1). Pass 0 = ground + rims (layer 0). Clear depth. Pass 1 = billboards + projectiles (`SPRITE_LAYER = 1`). Rims cannot cut legs. Ground overlays keep `depthTest={false}` as a same-pass fallback. The sprite pass must set `scene.background = null`: a Color background force-clears the framebuffer and would wipe the grid (sprites floating on `#18181b`).

Do **not** copy `camera.quaternion` or use `THREE.Sprite` for units.

## Check

Headless Chromium, Credits Continue, sandbox `asset_check_yaw{0,1}.png`. Inside each occupied diamond, lowest non-tile texel sits on the **near** vertex (dNear ≈ 0) at yaw 0 and 90; amber rim hits in the sprite core = 0. Mill Grain Store uses the same billboard path.

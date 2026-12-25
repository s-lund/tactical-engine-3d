# Scenery ghosting when it hides units

Visualizer-only. Backend still has no line of sight. `controller === "scenery"` may drop to 40% opacity; heroes, NPCs, and monsters never fade.

## How it decides
Camera-facing sprites use `depthTest={false}`, so GPU depth cannot tell us who covers whom. Each frame, live sprite pivots are projected with `camera.matrixWorldInverse`. A scenery body box (quad inset 28% left/right, foot → 72% up, same 15/256 foot pivot as the billboard) ghosts when it overlaps a unit box **and** is at least 0.15 closer in view Z. Q/E yaw, zoom, 2×2 footprints, and walk/combat offsets come along for free.

## R3F trap
`useFrame(fn, priority)` with **priority > 0** increments Fiber’s manual-render flag. Automatic `gl.render` stops and the canvas stays empty (HTML zinc shows through a transparent buffer). Keep the occlusion pass at default priority 0. Do not “run after sprites” with priority 1 unless that callback also calls `gl.render(scene, camera)`.

## Fade
Scenery materials lerp opacity toward 0.4 or 1 over 150ms. `alphaTest={0.15}` stays; opaque texels at 0.4 still pass. Painter order is unchanged, so the ghost silhouette stays in front of the unit.

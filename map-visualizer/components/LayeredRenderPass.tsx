"use client";

import { useFrame } from "@react-three/fiber";

/** Ground, tiles, and overlay rims. */
export const GROUND_LAYER = 0;
/** Billboards. Drawn in a second pass so deploy/reach rims cannot cut legs. */
export const SPRITE_LAYER = 1;

/**
 * R3F auto-render draws transparent rims after or on top of sprites. A second
 * pass with only layer 1, depth cleared, paints every billboard above the grid.
 * A useFrame priority > 0 opts out of auto-render — this callback must call
 * gl.render itself.
 */
export function LayeredRenderPass() {
  useFrame(({ gl, scene, camera }) => {
    const prevAutoClear = gl.autoClear;
    const prevBackground = scene.background;

    gl.autoClear = true;
    camera.layers.set(GROUND_LAYER);
    gl.render(scene, camera);

    // A Color scene.background force-clears the color buffer even when
    // autoClear is false (WebGLBackground). Null it for the sprite pass or
    // the checkerboard from pass 0 is wiped and only billboards remain.
    scene.background = null;
    gl.autoClear = false;
    gl.clear(false, true, false);
    camera.layers.set(SPRITE_LAYER);
    gl.render(scene, camera);

    scene.background = prevBackground;
    gl.autoClear = prevAutoClear;
    camera.layers.enable(GROUND_LAYER);
    camera.layers.enable(SPRITE_LAYER);
  }, 1);
  return null;
}

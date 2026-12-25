import assert from "node:assert/strict";

import {
  FADE_SECONDS,
  FOOT_CENTER_V,
  GHOST_OPACITY,
  MIN_DEPTH_DELTA,
  OCCLUDE_BODY_V1,
  OCCLUDE_INSET_U,
  STAND_NUDGE_SCALE,
  fadeOpacity,
  ghostingSceneryIds,
  rectsOverlap,
  sceneryOccludesUnit,
  spriteViewRect,
  type ViewRect,
} from "./occlusion";

function rect(
  left: number,
  right: number,
  bottom: number,
  top: number,
  z: number,
): ViewRect {
  return { left, right, bottom, top, z };
}

const overlappingA = rect(0, 1, 0, 1, -10);
const overlappingB = rect(0.5, 1.5, 0.5, 1.5, -12);
const disjoint = rect(3, 4, 3, 4, -12);

// Locked billboard placement geometry constants (docs/visualizer-invariants.md).
assert.equal(FOOT_CENTER_V, 15 / 256);
assert.equal(STAND_NUDGE_SCALE, 0.5);

assert.equal(rectsOverlap(overlappingA, overlappingB), true);
assert.equal(rectsOverlap(overlappingA, disjoint), false);
assert.equal(rectsOverlap(overlappingA, rect(1, 2, 0, 1, -12)), false);

const body = spriteViewRect(0, 0, -10, 2.4);
assert.ok(Math.abs(body.left - (-0.5 * 2.4 + OCCLUDE_INSET_U * 2.4)) < 1e-9);
assert.ok(Math.abs(body.right - (0.5 * 2.4 - OCCLUDE_INSET_U * 2.4)) < 1e-9);
assert.ok(Math.abs(body.bottom) < 1e-9);
assert.ok(
  Math.abs(body.top - ((OCCLUDE_BODY_V1 - FOOT_CENTER_V) * 2.4)) < 1e-9,
);
assert.equal(body.z, -10);

const sceneryFront = spriteViewRect(0, 0, -10, 2.4);
const unitBehind = spriteViewRect(0.2, 0.2, -10 - MIN_DEPTH_DELTA - 0.05, 2.4);
assert.equal(sceneryOccludesUnit(sceneryFront, unitBehind), true);

const sceneryBeside = spriteViewRect(8, 0, -9, 2.4);
assert.equal(sceneryOccludesUnit(sceneryBeside, unitBehind), false);

const sceneryBehind = spriteViewRect(0, 0, -14, 2.4);
assert.equal(sceneryOccludesUnit(sceneryBehind, unitBehind), false);

const sceneryTied = spriteViewRect(0, 0, unitBehind.z + MIN_DEPTH_DELTA * 0.5, 2.4);
assert.equal(sceneryOccludesUnit(sceneryTied, unitBehind), false);

const ids = ghostingSceneryIds(
  [
    { id: "bush", rect: sceneryFront },
    { id: "far-rock", rect: sceneryBehind },
  ],
  [{ id: "goblin", rect: unitBehind }],
);
assert.deepEqual([...ids], ["bush"]);

assert.equal(fadeOpacity(1, true, FADE_SECONDS), GHOST_OPACITY);
assert.equal(fadeOpacity(GHOST_OPACITY, false, FADE_SECONDS), 1);
assert.ok(fadeOpacity(1, true, FADE_SECONDS / 2) < 1);
assert.ok(fadeOpacity(1, true, FADE_SECONDS / 2) > GHOST_OPACITY);

console.log("occlusion tests ok");

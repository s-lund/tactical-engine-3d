import type { Facing } from "./types";

/** Sheet order matches mage_0_S … mage_7_SE (clockwise from South). */
export const FACING_ORDER: Facing[] = [
  "S",
  "SW",
  "W",
  "NW",
  "N",
  "NE",
  "E",
  "SE",
];

export const FACING_INDEX: Record<Facing, number> = {
  S: 0,
  SW: 1,
  W: 2,
  NW: 3,
  N: 4,
  NE: 5,
  E: 6,
  SE: 7,
};

/**
 * Camera "from" direction index on the same 8-way compass as unit facing.
 * Uses atan2(x, z) so +Z = South (index 0). Sheet indices increase clockwise,
 * while atan2 increases counter-clockwise — invert the angle before indexing.
 */
export function cameraFromIndex(
  cameraX: number,
  cameraZ: number,
  targetX: number,
  targetZ: number,
): number {
  const dx = cameraX - targetX;
  const dz = cameraZ - targetZ;
  const rad = Math.atan2(dx, dz);
  const degCcw = ((rad * 180) / Math.PI + 360) % 360;
  const degCw = (360 - degCcw) % 360;
  return Math.round(degCw / 45) % 8;
}

export function displayFrameIndex(
  unitFacing: Facing,
  cameraX: number,
  cameraZ: number,
  targetX: number,
  targetZ: number,
): number {
  const unitIndex = FACING_INDEX[unitFacing];
  const camIndex = cameraFromIndex(cameraX, cameraZ, targetX, targetZ);
  return (unitIndex - camIndex + 8) % 8;
}

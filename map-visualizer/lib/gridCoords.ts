import type { Vec2 } from "@/lib/types";

/** World-space side length of one square tile. Backend cells stay 1. */
export const TILE_SIZE = 1.5;

export function gridToWorld(
  x: number,
  y: number,
  width: number,
  height: number,
): [number, number, number] {
  const offsetX = (width - 1) / 2;
  const offsetZ = (height - 1) / 2;
  return [(x - offsetX) * TILE_SIZE, 0, (y - offsetZ) * TILE_SIZE];
}

/** Inverse of gridToWorld XZ. Out-of-bounds tiles are the caller's problem. */
export function worldToGrid(
  wx: number,
  wz: number,
  width: number,
  height: number,
): Vec2 {
  const offsetX = (width - 1) / 2;
  const offsetZ = (height - 1) / 2;
  return {
    x: Math.round(wx / TILE_SIZE + offsetX),
    y: Math.round(wz / TILE_SIZE + offsetZ),
  };
}

import { TILE_SIZE, worldToGrid } from "./gridCoords";
import type { Vec2 } from "./types";

type Point = { x: number; y: number; z: number };

/**
 * The tile a pointer ray means: the one whose top it meets first. `supports`
 * names raised tiles in feet and may leave out the rest; a tile without an
 * entry lies on the ground, as everywhere else in the client.
 */
export function pickTile(
  ray: { origin: Point; direction: Point },
  width: number,
  height: number,
  supports: Readonly<Record<string, number>> = {},
): Vec2 | null {
  let nearest: Vec2 | null = null;
  let distance = Infinity;
  for (const feet of new Set([0, ...Object.values(supports)])) {
    const along = ((feet * TILE_SIZE) / 5 - ray.origin.y) / ray.direction.y;
    if (!(along >= 0 && along < distance)) continue;
    const { x, y } = worldToGrid(
      ray.origin.x + ray.direction.x * along,
      ray.origin.z + ray.direction.z * along,
      width,
      height,
    );
    if (x < 0 || y < 0 || x >= width || y >= height) continue;
    if ((supports[`${x},${y}`] ?? 0) !== feet) continue;
    nearest = { x, y };
    distance = along;
  }
  return nearest;
}

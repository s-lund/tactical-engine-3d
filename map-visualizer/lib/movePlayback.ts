import type { MoveStop, Vec2 } from "@/lib/types";

/** Seconds to slide one grid hop. Ortho and diagonal both cost 1 square. */
export const ORTHO_HOP_SEC = 0.18;
export const DIAGONAL_HOP_SEC = 0.18;

export function hopDurationSec(from: Vec2, to: Vec2): number {
  return from.x !== to.x && from.y !== to.y ? DIAGONAL_HOP_SEC : ORTHO_HOP_SEC;
}

/** Snap cancel to the nearer end of the current hop (halfway = commit the step). */
export function cancelStopTile(
  path: Vec2[],
  hopIndex: number,
  hopProgress: number,
): Vec2 {
  const last = path[path.length - 1];
  const current = path[hopIndex];
  if (last == null) {
    return { x: 0, y: 0 };
  }
  if (current == null || hopIndex >= path.length - 1) {
    return last;
  }
  if (hopProgress >= 0.5) {
    return path[hopIndex + 1] ?? last;
  }
  return current;
}

/** Use the exact retained index when vertical waypoints share an XY tile. */
export function cancelStopPoint(path: Vec2[], heights: number[] | null | undefined,
  hopIndex: number, hopProgress: number): MoveStop {
  const tile = cancelStopTile(path, hopIndex, hopProgress);
  const index = Math.min(path.length - 1, hopIndex + (hopProgress >= .5 ? 1 : 0));
  const height = heights?.[Math.max(0, index)];
  return height == null ? tile : { ...tile, height_feet: height };
}

export function playbackHeight(heights: number[] | null | undefined, hop: number,
  progress: number, fallback: number): number {
  const from = heights?.[hop];
  if (from == null) return fallback;
  const to = heights?.[hop + 1] ?? from;
  return from + (to - from) * progress;
}

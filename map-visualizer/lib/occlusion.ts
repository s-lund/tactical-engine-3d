/**
 * View-space body boxes for yaw-only vertical billboards.
 *
 * The world position is the foot pivot on the ground (tile / footprint
 * center). View +X is right, +Y is up, −Z is farther from the camera.
 *
 * Empty cell padding is not blocking, so the box is inset from the full quad.
 */

/** Matches SpriteBillboard foot pivot (15px of a 256 cell). */
export const FOOT_CENTER_V = 15 / 256;
/**
 * Fraction of a footprint's center->near half-diagonal for camera-ward stand nudge.
 * 1 parks feet on the near vertex; 0.5 keeps feet on the midline (docs/visualizer-invariants.md).
 */
export const STAND_NUDGE_SCALE = 0.5;
/** Fraction of quad width trimmed from each side. */
export const OCCLUDE_INSET_U = 0.28;
/** Body top as a fraction of quad height, measured from the quad bottom. */
export const OCCLUDE_BODY_V1 = 0.72;
/** Scenery must be this much closer (view Z) before it counts as in front. */
export const MIN_DEPTH_DELTA = 0.15;
export const GHOST_OPACITY = 0.4;
export const FADE_SECONDS = 0.15;

export interface ViewRect {
  left: number;
  right: number;
  bottom: number;
  top: number;
  /** View-space Z. Larger (less negative) is closer to the camera. */
  z: number;
}

export function spriteViewRect(
  viewX: number,
  viewY: number,
  viewZ: number,
  planeSize: number,
): ViewRect {
  const half = planeSize * 0.5;
  const inset = OCCLUDE_INSET_U * planeSize;
  const quadBottom = viewY - FOOT_CENTER_V * planeSize;
  return {
    left: viewX - half + inset,
    right: viewX + half - inset,
    bottom: quadBottom + FOOT_CENTER_V * planeSize,
    top: quadBottom + OCCLUDE_BODY_V1 * planeSize,
    z: viewZ,
  };
}

export function rectsOverlap(a: ViewRect, b: ViewRect): boolean {
  return a.left < b.right && a.right > b.left && a.bottom < b.top && a.top > b.bottom;
}

/** True when scenery is in front of the unit and their body boxes overlap. */
export function sceneryOccludesUnit(scenery: ViewRect, unit: ViewRect): boolean {
  if (scenery.z < unit.z + MIN_DEPTH_DELTA) return false;
  return rectsOverlap(scenery, unit);
}

export function ghostingSceneryIds(
  scenery: readonly { id: string; rect: ViewRect }[],
  units: readonly { id: string; rect: ViewRect }[],
): Set<string> {
  const ghosting = new Set<string>();
  for (const item of scenery) {
    for (const unit of units) {
      if (sceneryOccludesUnit(item.rect, unit.rect)) {
        ghosting.add(item.id);
        break;
      }
    }
  }
  return ghosting;
}

export function fadeOpacity(
  current: number,
  ghosting: boolean,
  delta: number,
): number {
  const target = ghosting ? GHOST_OPACITY : 1;
  const step = (1 / FADE_SECONDS) * Math.max(0, delta);
  const diff = target - current;
  if (Math.abs(diff) <= step) return target;
  return current + Math.sign(diff) * step;
}

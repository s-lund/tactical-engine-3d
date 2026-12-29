import { TILE_SIZE } from "./gridCoords";
import type { Unit } from "./types";

/** At true scale 20 feet would be four tiles, and nobody could tell whose tile it is. */
const AIR_SCALE = 0.55;
const AIR_MAX = 3.6;
/** World units per second. The same numbers as in `game-godot/scripts/figure.gd`. */
const LIFT_SPEED = 2.5;

type LiftedUnit = Pick<Unit, "kind" | "position" | "hover_z" | "flight_altitude_feet">;

/**
 * How far above its standing place a creature is drawn, in world units.
 *
 * `footFeet` is its entry in `foot_heights_feet`. Measured scenes already count the altitude
 * of a flyer there; every other arena reports only `flight_altitude_feet`.
 */
export function unitLift(unit: LiftedUnit, footFeet: number): number {
  const hover = unit.hover_z ?? unit.position.z ?? 0;
  if (hover > 0) {
    return hover * TILE_SIZE * (unit.kind === "familiar_owl" ? 0.22 : AIR_SCALE);
  }
  const airFeet = unit.flight_altitude_feet ?? 0;
  if (airFeet <= 0 || footFeet > 0) return 0;
  return Math.min(((airFeet * TILE_SIZE) / 5) * AIR_SCALE, AIR_MAX);
}

/** Height of a creature's feet above the ground plane, for whatever is drawn at its body. */
export function unitFootY(
  unit: LiftedUnit & Pick<Unit, "id">,
  footHeights: Record<string, number> | null | undefined,
): number {
  const footFeet = footHeights?.[unit.id] ?? 0;
  return (footFeet * TILE_SIZE) / 5 + unitLift(unit, footFeet);
}

/** One frame on the way up or down. */
export function easeLift(now: number, target: number, deltaSeconds: number): number {
  const step = Math.max(0, deltaSeconds) * LIFT_SPEED;
  return Math.abs(target - now) <= step ? target : now + Math.sign(target - now) * step;
}

import { playCombatImpactSfx } from "./audioEngine";

export const COMBAT_WINDUP_MS = 180;
export const FORCED_MOVE_MS = 500;
export const FORCED_HOLD_MS = 600;
export const COMBAT_IMPACT_HOLD_MS = 280;
export const COMBAT_TOTAL_MS = COMBAT_WINDUP_MS + COMBAT_IMPACT_HOLD_MS;
export const PROJECTILE_MS_PER_TILE = 90;
export const PROJECTILE_PULSE_FPS = 10;

export type SfxName = "hit" | "miss";

let sfxCounter = 0;

export function playSfx(name: SfxName, seedKey?: string): void {
  sfxCounter += 1;
  playCombatImpactSfx({
    outcome: name,
    seedKey: seedKey ?? `${name}:${sfxCounter}`,
  });
}

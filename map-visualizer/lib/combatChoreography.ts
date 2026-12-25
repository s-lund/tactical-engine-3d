import type { LookConfig } from "./look.config";
import type { CombatDelivery, CombatOutcome } from "./types";

export interface PoseMotionSample {
  /** Offset along normalized direction toward opponent (in tile units). */
  alongTiles: number;
  /** Offset perpendicular to opponent direction (in tile units; miss sidestep). */
  perpTiles: number;
  /** Vertical lift/slump offset (in tile units). */
  verticalTiles: number;
  /** Uniform sprite scale multiplier (1 = unchanged). */
  scaleX: number;
  scaleY: number;
  /** Pure white impact flash intensity (0..1). */
  hitFlash: number;
}

const NEUTRAL_POSE: PoseMotionSample = {
  alongTiles: 0,
  perpTiles: 0,
  verticalTiles: 0,
  scaleX: 1,
  scaleY: 1,
  hitFlash: 0,
};

function easeOutCubic(t: number): number {
  const u = 1 - Math.min(1, Math.max(0, t));
  return 1 - u * u * u;
}

function easeInOutQuad(t: number): number {
  const c = Math.min(1, Math.max(0, t));
  return c < 0.5 ? 2 * c * c : 1 - Math.pow(-2 * c + 2, 2) / 2;
}

/**
 * Procedural combat attacker choreography (Phase 5):
 * - Melee: 80ms anticipation pull-back -> 90ms lunge -> 60ms impact hold -> 200ms ease-out return.
 * - Ranged / Spell: 70ms gather -> 90ms subtle recoil on release -> 180ms return.
 *
 * Units that have dedicated attack pose sheets still get 60% of the physical lunge
 * so strikes carry kinetic weight without sliding off their tile.
 */
export function sampleAttackerChoreography(params: {
  elapsedSec: number;
  delivery: CombatDelivery;
  usePoseSheet: boolean;
  look: LookConfig;
}): PoseMotionSample {
  const { elapsedSec, delivery, usePoseSheet, look } = params;
  if (elapsedSec < 0) return NEUTRAL_POSE;
  const tMs = elapsedSec * 1000;
  const poseGain = usePoseSheet ? 0.62 : 1.0;

  if (delivery === "melee") {
    const pull = look.juice.anticipationTiles * poseGain;
    const lunge = look.juice.lungeTiles * poseGain;
    if (tMs < 80) {
      const p = easeInOutQuad(tMs / 80);
      return {
        alongTiles: -pull * p,
        perpTiles: 0,
        verticalTiles: 0,
        scaleX: 1 + 0.03 * p,
        scaleY: 1 - 0.03 * p,
        hitFlash: 0,
      };
    }
    if (tMs < 170) {
      const p = easeOutCubic((tMs - 80) / 90);
      return {
        alongTiles: -pull + (pull + lunge) * p,
        perpTiles: 0,
        verticalTiles: 0.025 * Math.sin(p * Math.PI),
        scaleX: 1 + 0.05 * Math.sin(p * Math.PI),
        scaleY: 1 - 0.02 * Math.sin(p * Math.PI),
        hitFlash: 0,
      };
    }
    if (tMs < 230) {
      return {
        alongTiles: lunge,
        perpTiles: 0,
        verticalTiles: 0,
        scaleX: 1.02,
        scaleY: 0.99,
        hitFlash: 0,
      };
    }
    const p = easeOutCubic((tMs - 230) / 200);
    return {
      alongTiles: lunge * (1 - p),
      perpTiles: 0,
      verticalTiles: 0,
      scaleX: 1 + 0.02 * (1 - p),
      scaleY: 1 - 0.01 * (1 - p),
      hitFlash: 0,
    };
  }

  // Ranged projectile / spell cast recoil at windup release (~170ms).
  const recoil = 0.055 * poseGain;
  if (tMs < 130) {
    const p = easeInOutQuad(tMs / 130);
    return {
      alongTiles: 0.025 * poseGain * p,
      perpTiles: 0,
      verticalTiles: 0.015 * p,
      scaleX: 1,
      scaleY: 1 + 0.02 * p,
      hitFlash: 0,
    };
  }
  if (tMs < 220) {
    const p = easeOutCubic((tMs - 130) / 90);
    return {
      alongTiles: 0.025 * poseGain - (0.025 * poseGain + recoil) * p,
      perpTiles: 0,
      verticalTiles: 0,
      scaleX: 1,
      scaleY: 1,
      hitFlash: 0,
    };
  }
  const p = easeOutCubic((tMs - 220) / 180);
  return {
    alongTiles: -recoil * (1 - p),
    perpTiles: 0,
    verticalTiles: 0,
    scaleX: 1,
    scaleY: 1,
    hitFlash: 0,
  };
}

/**
 * Procedural combat defender impact choreography (Phase 5):
 * - Hit: 1-frame pure white flash decaying 0.8 -> 0 over hitFlashMs, directional
 *   knockback away from attacker (knockbackTiles), 220ms recovery.
 * - Crit: stronger knockback (1.35x) + crisp squash.
 * - Miss: perpendicular 0.08-tile sidestep + defend brace.
 * - Downed: smooth 250ms slump downward into mud.
 */
export function sampleDefenderChoreography(params: {
  impactElapsedSec: number;
  outcome: CombatOutcome;
  critical: boolean;
  downed: boolean;
  sidestepSign: 1 | -1;
  usePoseSheet: boolean;
  look: LookConfig;
}): PoseMotionSample {
  const { impactElapsedSec, outcome, critical, downed, sidestepSign, usePoseSheet, look } = params;
  if (impactElapsedSec < 0) return NEUTRAL_POSE;
  const tMs = impactElapsedSec * 1000;
  const poseGain = usePoseSheet ? 0.72 : 1.0;

  if (outcome === "hit") {
    const flashMs = Math.max(40, look.juice.hitFlashMs);
    let hitFlash = 0;
    if (tMs < 24) {
      hitFlash = 1.0; // crisp 1-frame pure white impact pop
    } else if (tMs < flashMs) {
      hitFlash = 0.8 * (1 - (tMs - 24) / Math.max(1, flashMs - 24));
    }

    const kb = look.juice.knockbackTiles * (critical ? 1.38 : 1.0) * poseGain;
    let along = 0;
    let scaleX = 1;
    let scaleY = 1;
    if (tMs < 55) {
      const p = easeOutCubic(tMs / 55);
      along = -kb * p;
      scaleX = 1 + (critical ? 0.08 : 0.05) * p;
      scaleY = 1 - (critical ? 0.07 : 0.04) * p;
    } else {
      const p = easeOutCubic((tMs - 55) / 220);
      along = -kb * (1 - p);
      scaleX = 1 + (critical ? 0.08 : 0.05) * (1 - p);
      scaleY = 1 - (critical ? 0.07 : 0.04) * (1 - p);
    }

    const slump = downed ? -0.08 * easeInOutQuad(tMs / 250) : 0;
    return {
      alongTiles: along,
      perpTiles: 0,
      verticalTiles: slump,
      scaleX,
      scaleY: downed ? Math.max(0.84, scaleY - 0.12 * easeInOutQuad(tMs / 250)) : scaleY,
      hitFlash,
    };
  }

  // Miss: clean perpendicular sidestep dodge (0.08 tiles) + return.
  const dodge = 0.08 * poseGain;
  const p = tMs < 95 ? easeOutCubic(tMs / 95) : 1 - easeOutCubic((tMs - 95) / 190);
  return {
    alongTiles: 0.02 * poseGain * p,
    perpTiles: sidestepSign * dodge * p,
    verticalTiles: 0,
    scaleX: 1 - 0.03 * p,
    scaleY: 1 + 0.02 * p,
    hitFlash: 0,
  };
}

/** Smooth 0.04-tile vertical footstep bounce during tile-to-tile movement (~4 steps/s). */
export function sampleWalkStepBobTiles(hopProgress: number): number {
  const c = Math.min(1, Math.max(0, hopProgress));
  if (c <= 0 || c >= 1) return 0;
  return Math.sin(c * Math.PI) * 0.04;
}

/** Resolve semantic damage/element colour strictly from look.config.ts tokens. */
export function resolveDamageTypeColor(
  damageType: string | null | undefined,
  abilityId: string | null | undefined,
  look: LookConfig,
): string {
  const dt = (damageType ?? "").trim().toLowerCase();
  const id = (abilityId ?? "").trim().toLowerCase();

  const match = (s: string): string | null => {
    if (!s) return null;
    if (s.includes("radiant") || s.includes("sacred") || s.includes("guiding") || s.includes("spirit_guardians") || s.includes("daylight")) {
      return look.damageType.radiant;
    }
    if (s.includes("fire") || s.includes("burn") || s.includes("flame") || s.includes("heat")) {
      return look.damageType.fire;
    }
    if (s.includes("cold") || s.includes("frost") || s.includes("ice") || s.includes("sleet")) {
      return look.damageType.cold;
    }
    if (s.includes("necrotic") || s.includes("chill") || s.includes("vampiric") || s.includes("drain")) {
      return look.damageType.necrotic;
    }
    if (s.includes("lightning") || s.includes("shock")) {
      return look.damageType.lightning;
    }
    if (s.includes("thunder") || s.includes("shatter")) {
      return look.damageType.thunder;
    }
    if (s.includes("acid")) return look.damageType.acid;
    if (s.includes("poison") || s.includes("stinking") || s.includes("sickness")) {
      return look.damageType.poison;
    }
    if (s.includes("psychic") || s.includes("mockery") || s.includes("mind")) {
      return look.damageType.psychic;
    }
    if (s.includes("force") || s.includes("magic_missile") || s.includes("eldritch")) {
      return look.damageType.force;
    }
    if (s.includes("heal") || s.includes("cure") || s.includes("second_wind") || s.includes("lay_on_hands")) {
      return look.palette.heal;
    }
    if (s.includes("bludgeon")) return look.palette.reed;
    return null;
  };

  return match(dt) ?? match(id) ?? look.palette.textPrimary;
}

export type DecalTraceKind = "blood" | "bone" | "ichor" | "debris" | "ash" | "scorch" | "frost" | "acid";

/** Map authoritative backend creature_type + unit kind to persistent battlefield trace kind. */
export function resolveCreatureTraceKind(
  creatureType: string | null | undefined,
  unitKind: string | null | undefined,
): DecalTraceKind {
  const ctype = (creatureType ?? "").toLowerCase();
  const kind = (unitKind ?? "").toLowerCase();
  if (kind.includes("specter")) return "ash";
  if (
    ctype === "undead" ||
    kind.includes("skeleton") ||
    kind.includes("wight") ||
    kind.includes("zombie") ||
    kind.includes("ghoul")
  ) {
    return "bone";
  }
  if (kind.includes("spider") || ctype === "monstrosity" || ctype === "ooze") {
    return "ichor";
  }
  if (
    ctype === "object" ||
    ctype === "construct" ||
    kind === "authored_object" ||
    kind === "monster_web" ||
    kind.includes("awakened_tree")
  ) {
    return "debris";
  }
  return "blood";
}

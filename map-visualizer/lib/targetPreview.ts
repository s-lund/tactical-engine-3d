import type { AttackableUnit, DeathSaveCallout } from "./types";

export interface TargetPreviewBadge {
  id: string;
  label: string;
  tone: "positive" | "negative" | "neutral" | "warn";
}

export interface TargetPreviewSummary {
  mode: "attack" | "auto_hit" | "save" | "heal" | "utility";
  actionName: string;
  primaryNumber: string;
  primaryCaption: string;
  primaryTone: "high" | "medium" | "low" | "heal" | "neutral";
  rollSummary: string | null;
  effectLine: string | null;
  rangeLabel: string | null;
  damageType: string;
  badges: TargetPreviewBadge[];
}

function pctTone(pct: number): "high" | "medium" | "low" {
  if (pct >= 75) return "high";
  if (pct >= 45) return "medium";
  return "low";
}

function formatRange(min: number | null | undefined, max: number | null | undefined, suffix: string): string | null {
  if (min == null || max == null) return null;
  if (min === max) return `${min} ${suffix}`;
  return `${min}–${max} ${suffix}`;
}

export function buildTargetPreviewSummary(
  preview: AttackableUnit,
  fallbackActionName = "Attack",
): TargetPreviewSummary {
  const actionName = preview.attack_name?.trim() || fallbackActionName;
  const badges: TargetPreviewBadge[] = [];

  if (preview.advantage) {
    badges.push({ id: "advantage", label: "Advantage", tone: "positive" });
  } else if (preview.disadvantage) {
    badges.push({ id: "disadvantage", label: "Disadvantage", tone: "negative" });
  }

  if (preview.cover_degree === "half" && (preview.cover_bonus ?? 0) > 0) {
    badges.push({ id: "cover", label: `Half Cover (+${preview.cover_bonus})`, tone: "neutral" });
  } else if (preview.cover_degree === "three_quarters" && (preview.cover_bonus ?? 0) > 0) {
    badges.push({ id: "cover", label: `3/4 Cover (+${preview.cover_bonus})`, tone: "warn" });
  }

  if (preview.sneak_formula) {
    badges.push({ id: "sneak", label: `Sneak ${preview.sneak_formula}`, tone: "positive" });
  } else if (
    preview.sneak_applied ||
    (preview.implicit_effects ?? []).some((e) => e.id === "sneak_attack")
  ) {
    badges.push({ id: "sneak", label: "Sneak Attack", tone: "positive" });
  }

  if (preview.damage_trait === "resistant") {
    badges.push({ id: "trait", label: "Resistant (½)", tone: "warn" });
  } else if (preview.damage_trait === "vulnerable") {
    badges.push({ id: "trait", label: "Vulnerable (2×)", tone: "positive" });
  } else if (preview.damage_trait === "immune") {
    badges.push({ id: "trait", label: "Immune (0)", tone: "negative" });
  }

  const dmgType = (preview.damage_type ?? "").trim().toLowerCase();
  const dmgTypeLabel = dmgType && dmgType !== "elemental" ? ` ${dmgType}` : "";
  const damageLine = preview.damage_formula
    ? `${preview.damage_formula}${dmgTypeLabel}`
    : null;
  const damageRange = formatRange(preview.damage_min, preview.damage_max, "dmg");

  const healLine = preview.heal_formula ? `${preview.heal_formula} HP` : null;
  const healRange = formatRange(preview.heal_min, preview.heal_max, "HP");

  if (preview.save_dc != null && preview.save_ability) {
    const failPct = preview.save_fail_chance ?? null;
    const halfNote = preview.save_half_on_success ? " · Half on save" : "";
    return {
      mode: "save",
      actionName,
      primaryNumber: failPct != null ? `${failPct}%` : `DC ${preview.save_dc}`,
      primaryCaption: failPct != null ? "FAIL SAVE" : `${preview.save_ability} SAVE`,
      primaryTone: failPct != null ? pctTone(failPct) : "medium",
      rollSummary: `${preview.save_ability} DC ${preview.save_dc}${halfNote}`,
      effectLine: damageLine,
      rangeLabel: damageRange,
      damageType: dmgType,
      badges,
    };
  }

  if (healLine || healRange) {
    return {
      mode: "heal",
      actionName,
      primaryNumber: "HEAL",
      primaryCaption: "RESTORE",
      primaryTone: "heal",
      rollSummary: null,
      effectLine: healLine,
      rangeLabel: healRange,
      damageType: "radiant",
      badges,
    };
  }

  if (preview.hit_chance === 100 && (preview.attack_bonus ?? 0) === 0 && (damageLine || damageRange)) {
    return {
      mode: "auto_hit",
      actionName,
      primaryNumber: "100%",
      primaryCaption: "AUTO HIT",
      primaryTone: "high",
      rollSummary: "Automatic hit",
      effectLine: damageLine,
      rangeLabel: damageRange,
      damageType: dmgType,
      badges,
    };
  }

  if (preview.hit_chance > 0 || damageLine) {
    const bonus = preview.attack_bonus ?? 0;
    const sign = bonus >= 0 ? `+${bonus}` : `${bonus}`;
    const ac = preview.target_ac;
    return {
      mode: "attack",
      actionName,
      primaryNumber: `${preview.hit_chance}%`,
      primaryCaption: "TO HIT",
      primaryTone: pctTone(preview.hit_chance),
      rollSummary: ac != null ? `d20${sign} vs AC ${ac}` : `d20${sign}`,
      effectLine: damageLine,
      rangeLabel: damageRange,
      damageType: dmgType,
      badges,
    };
  }

  return {
    mode: "utility",
    actionName,
    primaryNumber: "TARGET",
    primaryCaption: "EFFECT",
    primaryTone: "neutral",
    rollSummary: null,
    effectLine: null,
    rangeLabel: null,
    damageType: "",
    badges,
  };
}

export function clampHoverCardPosition(
  anchorX: number,
  anchorY: number,
  cardW: number,
  cardH: number,
  viewportW: number,
  viewportH: number,
  options?: { topSafe?: number; bottomSafe?: number; offsetX?: number },
): { left: number; top: number; placement: "right" | "left" } {
  const margin = 14;
  const topSafe = options?.topSafe ?? 74;
  const bottomSafe = options?.bottomSafe ?? 138;
  const offsetX = options?.offsetX ?? 34;

  let placement: "right" | "left" = "right";
  let left = anchorX + offsetX;
  if (left + cardW > viewportW - margin) {
    placement = "left";
    left = anchorX - offsetX - cardW;
  }
  left = Math.max(margin, Math.min(viewportW - cardW - margin, left));

  const maxTop = Math.max(topSafe, viewportH - cardH - bottomSafe);
  const rawTop = anchorY - cardH * 0.52;
  const top = Math.max(topSafe, Math.min(maxTop, rawTop));

  return { left: Math.round(left), top: Math.round(top), placement };
}

export interface FormattedDeathSaveCallout {
  text: string;
  sublabel?: string;
  tone: "gold" | "heal" | "hurt" | "neutral";
  critical: boolean;
  durationMs: number;
}

export function formatDeathSaveCallout(callout: DeathSaveCallout): FormattedDeathSaveCallout {
  const tally = `${callout.successes}/3 ✓ · ${callout.failures}/3 ✕`;
  const rollPrefix = callout.roll != null ? `ROLL ${callout.roll} · ` : "";
  switch (callout.outcome) {
    case "revived":
      return {
        text: "NAT 20! +1 HP",
        sublabel: "REGAINS CONSCIOUSNESS",
        tone: "gold",
        critical: true,
        durationMs: 1650,
      };
    case "stable":
      return {
        text: "STABILIZED",
        sublabel: "3/3 DEATH SAVES",
        tone: "heal",
        critical: false,
        durationMs: 1450,
      };
    case "died":
      return {
        text: "SLAIN",
        sublabel: "3/3 FAILURES",
        tone: "hurt",
        critical: true,
        durationMs: 1650,
      };
    case "critical_failure":
      return {
        text: "CRIT FAIL ✕✕",
        sublabel: `ROLL 1 · ${tally}`,
        tone: "hurt",
        critical: true,
        durationMs: 1400,
      };
    case "failure":
      return {
        text: "DEATH SAVE ✕",
        sublabel: `${rollPrefix}${tally}`,
        tone: "hurt",
        critical: false,
        durationMs: 1350,
      };
    case "success":
      return {
        text: "DEATH SAVE ✓",
        sublabel: `${rollPrefix}${tally}`,
        tone: "heal",
        critical: false,
        durationMs: 1350,
      };
    case "stable_tick":
      return {
        text: "STABLE",
        sublabel: "UNCONSCIOUS",
        tone: "neutral",
        critical: false,
        durationMs: 1150,
      };
    case "blocked":
      return {
        text: "HEAL BLOCKED",
        sublabel: "CHILL TOUCH",
        tone: "hurt",
        critical: false,
        durationMs: 1350,
      };
  }
}

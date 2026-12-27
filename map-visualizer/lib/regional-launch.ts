import type {
  ArcClockRow,
  ArcKnowledgeRow,
  ArcLargeForceRow,
  ArcOptionView,
  LegacyArcView,
  RegionalArcIntent,
} from "./campaign";

/**
 * "Spell Scroll", rules/SRD_CC_v5.2.pdf pp. 241-242:
 * A spell must be on the caster's class spell list to be read at all; an ability
 * check (DC 10 + spell level) applies only if the spell is on their list and of
 * a higher level than they can normally cast.
 */
export const LEGACY_SPELL_SCROLL_RULE =
  "Only a hero with the spell on their class spell list can read a scroll. If its level is higher than they can normally cast, they must succeed on a spellcasting ability check (DC 10 + spell level).";

export const LEGACY_RUMOR_REFUTED_NOTE =
  "Sir Autse Darkheart commands the conclave alone.";

const LEGACY_RUMOR_LABELS: Record<string, string> = {
  unheard: "Not heard yet",
  rumor_heard: "Heard",
  verified_true: "Confirmed",
  refuted_false: "Proved false",
  witnessed: "Seen",
};

export function formatLegacyRumorStatus(status: string): string {
  return LEGACY_RUMOR_LABELS[status] ?? status.replace(/_/g, " ");
}

export function legacyWardBadge(
  legacy: Pick<LegacyArcView, "active_ward_encounter" | "coven_ward_consumed">,
): string {
  if (legacy.active_ward_encounter) return "Coven Ward Active";
  if (legacy.coven_ward_consumed) return "Coven Ward Used";
  return "Coven Marsh-Ward Ready";
}

export function legacyWardDescription(
  legacy: Pick<
    LegacyArcView,
    "coven_ward_boon" | "active_ward_encounter" | "coven_ward_consumed"
  >,
  formatEncounterLabel: (raw: string) => string,
): string {
  if (!legacy.coven_ward_boon) {
    return "Parley with Elder Maren Vael at 1214 Coven Shrine to earn a one-encounter Aura of Life ward.";
  }
  if (legacy.active_ward_encounter) {
    return `Active for ${formatEncounterLabel(legacy.active_ward_encounter)}.`;
  }
  if (legacy.coven_ward_consumed) {
    return "Consumed in sanctified battle.";
  }
  return "Ready to activate before any 0918 undead battle.";
}

export function filterBordersClocks(clocks: readonly ArcClockRow[]): ArcClockRow[] {
  return clocks.filter((c) => c.label !== c.clock_id || c.status !== "dormant");
}

export function filterBordersForces(
  forces: readonly ArcLargeForceRow[],
): ArcLargeForceRow[] {
  return forces.filter((f) => f.force_id === "force.bm.0107.sigrun");
}

export function filterHeardKnowledge(
  items: readonly ArcKnowledgeRow[],
): ArcKnowledgeRow[] {
  return items.filter((k) => k.status !== "unheard");
}

/**
 * Resolve a backend-provided launch intent from an ArcOptionView without
 * synthesizing or duplicating arc-to-method selection in the frontend.
 *
 * Returns null when the backend omitted `launch_intent` or supplied an
 * incomplete payload so callers can safely disable the launcher button.
 */
export function resolveArcLaunchIntent(option: ArcOptionView): RegionalArcIntent | null {
  const spec = option.launch_intent;
  if (!spec) return null;
  if (spec.type !== "regional_arc") return null;
  if (typeof spec.arc !== "string" || spec.arc.length === 0) return null;
  if (typeof spec.method !== "string" || spec.method.length === 0) return null;
  return {
    type: "regional_arc",
    arc: spec.arc,
    method: spec.method,
    params: { ...(spec.params ?? {}) },
  };
}

export function canLaunchArcOption(option: ArcOptionView, busy: boolean): boolean {
  return !busy && resolveArcLaunchIntent(option) !== null;
}

export function arcOptionActionLabel(option: ArcOptionView): string {
  if (option.active) return "Continue this arc";
  if (option.started) return "Resume this arc";
  return "Enter optional arc";
}

export function returnToCastleIntent(): RegionalArcIntent {
  return {
    type: "regional_arc",
    arc: "hub",
    method: "return_to_castle",
    params: {},
  };
}

export function advanceSlice2Intent(
  method: "advance_borders_slice2" | "advance_raven_slice2",
): RegionalArcIntent {
  return {
    type: "regional_arc",
    arc: "hub",
    method,
    params: {},
  };
}

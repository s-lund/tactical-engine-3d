import type { ArcOptionView, RegionalArcIntent } from "./campaign";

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

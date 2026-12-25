/**
 * Deterministic keyboard focus cycling over the backend's legal arena lists.
 *
 * Pure and read-only: the stop list is a projection of `deployment_targets`,
 * `reachable_tiles`, `ability_tiles`, `area_aim_tiles`, `strike_tiles` and
 * `attackable_unit_ids` from the displayed `GameState`. Nothing here decides
 * legality, reachability or occupancy; focus carries only a tile coordinate or
 * a unit id in WORLD (grid) space.
 *
 * Camera yaw (Q/E) is intentionally absent from every signature: rotating the
 * view never changes the stops, their order or the focused choice.
 *
 * Normal browser Tab traversal is untouched; this helper only computes the
 * next stop when a caller (TKT-121) chooses to route arrow/bracket keys here.
 *
 * Stop order (forward) for any mode:
 *   1. tile stops, row-major (y ascending, then x ascending), de-duplicated;
 *   2. unit stops, ordered by anchor (position y, then x) then unit id.
 * Reverse is the exact reverse of that sequence. Both wrap around.
 * A multi-tile unit contributes exactly one stop (its id); any listed tile
 * covered by a listed attackable unit's footprint is dropped as a tile stop.
 */

import { footprintTiles, type GameState, type Unit } from "./types";

export type ArenaFocusMode = "none" | "deploy" | "area" | "target" | "move";

export type ArenaFocus =
  | { kind: "tile"; x: number; y: number }
  | { kind: "unit"; id: string };

export type ArenaFocusDirection = "forward" | "reverse";

export interface ArenaFocusStops {
  mode: ArenaFocusMode;
  /** Identity of the arena/action/actor; focus is dropped when it changes. */
  contextKey: string;
  stops: ArenaFocus[];
}

export interface ArenaFocusState {
  contextKey: string;
  focus: ArenaFocus;
}

export function sameArenaFocus(a: ArenaFocus | null, b: ArenaFocus | null): boolean {
  if (!a || !b) return a === b;
  if (a.kind === "tile" && b.kind === "tile") return a.x === b.x && a.y === b.y;
  return a.kind === "unit" && b.kind === "unit" && a.id === b.id;
}

function tileStops(tiles: ReadonlyArray<{ x: number; y: number }> | undefined): ArenaFocus[] {
  const seen = new Set<string>();
  const out: ArenaFocus[] = [];
  for (const tile of tiles ?? []) {
    const key = `${tile.x},${tile.y}`;
    if (seen.has(key)) continue;
    seen.add(key);
    out.push({ kind: "tile", x: tile.x, y: tile.y });
  }
  return out.sort((a, b) =>
    a.kind === "tile" && b.kind === "tile" ? a.y - b.y || a.x - b.x : 0,
  );
}

function unitStops(state: GameState): { stops: ArenaFocus[]; covered: Set<string> } {
  const byId = new Map<string, Unit>(state.units.map((unit) => [unit.id, unit]));
  const covered = new Set<string>();
  const units: Unit[] = [];
  const seen = new Set<string>();
  for (const item of state.attackable_unit_ids ?? []) {
    const unit = byId.get(item.unit_id);
    if (!unit || seen.has(unit.id)) continue;
    seen.add(unit.id);
    units.push(unit);
    for (const tile of footprintTiles(unit)) covered.add(`${tile.x},${tile.y}`);
  }
  units.sort(
    (a, b) => a.position.y - b.position.y || a.position.x - b.position.x || (a.id < b.id ? -1 : a.id > b.id ? 1 : 0),
  );
  return { stops: units.map((unit) => ({ kind: "unit", id: unit.id })), covered };
}

function withoutCovered(tiles: ArenaFocus[], covered: Set<string>): ArenaFocus[] {
  return tiles.filter((stop) => stop.kind !== "tile" || !covered.has(`${stop.x},${stop.y}`));
}

/** Build the ordered focus stops for the active selection mode from backend lists. */
export function buildArenaFocusStops(state: GameState | null): ArenaFocusStops {
  if (!state) return { mode: "none", contextKey: "", stops: [] };
  const armed = state.armed_action_id ?? null;
  const base = [
    state.session_instance ?? "",
    state.mode ?? "",
    state.active_unit_id ?? "",
    state.selected_unit_id ?? "",
  ];
  const key = (mode: ArenaFocusMode) => [...base, mode, armed ?? ""].join("|");

  if (state.deployment_pending) {
    return { mode: "deploy", contextKey: key("deploy"), stops: tileStops(state.deployment_targets) };
  }
  const units = unitStops(state);
  if (armed) {
    const filter = state.combat_actions?.find((item) => item.id === armed)?.target_filter;
    if (filter === "area") {
      return {
        mode: "area",
        contextKey: key("area"),
        stops: [...withoutCovered(tileStops(state.area_aim_tiles), units.covered), ...units.stops],
      };
    }
    return {
      mode: "target",
      contextKey: key("target"),
      stops: [...withoutCovered(tileStops(state.ability_tiles), units.covered), ...units.stops],
    };
  }
  const tiles = tileStops([...(state.reachable_tiles ?? []), ...(state.strike_tiles ?? [])]);
  return {
    mode: "move",
    contextKey: key("move"),
    stops: [...withoutCovered(tiles, units.covered), ...units.stops],
  };
}

/**
 * Keep the focus only if it belongs to the same arena/action/actor context and
 * is still present in the current legal stops; otherwise clear it.
 */
export function revalidateArenaFocus(
  prev: ArenaFocusState | null,
  current: ArenaFocusStops,
): ArenaFocusState | null {
  if (!prev || prev.contextKey !== current.contextKey) return null;
  return current.stops.some((stop) => sameArenaFocus(stop, prev.focus)) ? prev : null;
}

/**
 * Advance focus one stop. With no valid current focus, forward lands on the
 * first stop and reverse on the last. Empty list -> null; singleton -> itself.
 */
export function cycleArenaFocus(
  prev: ArenaFocusState | null,
  state: GameState | null,
  direction: ArenaFocusDirection,
): ArenaFocusState | null {
  const current = buildArenaFocusStops(state);
  const { stops } = current;
  if (stops.length === 0) return null;
  const valid = revalidateArenaFocus(prev, current);
  const index = valid ? stops.findIndex((stop) => sameArenaFocus(stop, valid.focus)) : -1;
  let next: number;
  if (index < 0) next = direction === "forward" ? 0 : stops.length - 1;
  else next = (index + (direction === "forward" ? 1 : -1) + stops.length) % stops.length;
  return { contextKey: current.contextKey, focus: stops[next] };
}

export interface VisibleArenaFocusTarget {
  kind: "tile" | "unit";
  x: number;
  y: number;
  w: number;
  h: number;
  label: string;
}

function visibleTileKeys(state: GameState): Set<string> | null {
  if (state.visible_tiles == null) return null;
  return new Set(state.visible_tiles.map((t) => `${t.x},${t.y}`));
}

/**
 * Resolve the currently focused stop to a visible world target + safe label.
 * Never reveals concealed units or tiles outside `state.visible_tiles`.
 */
export function resolveVisibleArenaFocusTarget(
  state: GameState | null,
  focus: ArenaFocus | null,
): VisibleArenaFocusTarget | null {
  if (!state || !focus) return null;
  const vis = visibleTileKeys(state);
  if (focus.kind === "tile") {
    if (vis !== null && !vis.has(`${focus.x},${focus.y}`)) return null;
    return {
      kind: "tile",
      x: focus.x,
      y: focus.y,
      w: 1,
      h: 1,
      label: `Tile (${focus.x}, ${focus.y})`,
    };
  }
  const unit = state.units.find((item) => item.id === focus.id);
  if (!unit || unit.concealed) return null;
  const tiles = footprintTiles(unit);
  if (vis !== null && tiles.every((t) => !vis.has(`${t.x},${t.y}`))) return null;
  return {
    kind: "unit",
    x: unit.position.x,
    y: unit.position.y,
    w: unit.footprint_w ?? 1,
    h: unit.footprint_h ?? 1,
    label: unit.name || unit.id,
  };
}

/**
 * Accessible live-region announcement matching the visible keyboard focus marker.
 * Uses only the supplied unit label or tile coordinate; empty string when hidden.
 */
export function formatArenaFocusAnnouncement(
  state: GameState | null,
  focus: ArenaFocus | null,
  mode: ArenaFocusMode,
): string {
  const target = resolveVisibleArenaFocusTarget(state, focus);
  if (!target) return "";
  switch (mode) {
    case "deploy":
      return `Deploy focus: ${target.label}`;
    case "area":
      return `Area aim: ${target.label}`;
    case "target":
      return `Target focus: ${target.label}`;
    case "move":
      return target.kind === "unit"
        ? `Target focus: ${target.label}`
        : `Move focus: ${target.label}`;
    default:
      return target.label;
  }
}

/** Concise contextual keyboard key hint for the active map mode. */
export function arenaFocusKeyHint(mode: ArenaFocusMode): string {
  const action =
    mode === "deploy"
      ? "Enter Place"
      : mode === "area"
        ? "Enter Aim"
        : mode === "target"
          ? "Enter Target"
          : "Enter Select";
  const cancel = mode === "target" || mode === "area" ? " · Esc Cancel" : " · Esc Clear";
  return `←/→ or [/] Cycle · ${action} · Q/E Rotate${cancel}`;
}

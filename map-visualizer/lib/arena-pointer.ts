/**
 * Pure tile-click routing shared by the pointer and the keyboard (TKT-121).
 *
 * This is the verbatim decision tree that `useArenaInput.handleTileClick` used
 * to own, lifted out of React so tests can assert the exact intent a click
 * emits. Keyboard activation calls the same function with the focused tile, so
 * an Enter on a focused stop and a pointer click on that tile can never diverge.
 *
 * Read-only over the backend `GameState`: legality, reachability and occupancy
 * come from `deployment_targets`, `reachable_tiles`, `ability_tiles`,
 * `area_aim_tiles` and `attackable_unit_ids`; nothing is invented here.
 */

import { footprintTiles, type CombatActionView, type GameAction, type GameState, type Unit } from "./types";

/**
 * Resolve the unit occupying `(x, y)`, preferring an id present in the
 * backend's legal target list when overlapping objects share a tile (e.g. Web).
 */
export function unitOnTile(
  units: Unit[],
  x: number,
  y: number,
  targetIds?: ReadonlySet<string>,
): Unit | undefined {
  const occupants = units.filter((unit) =>
    footprintTiles(unit).some((tile) => tile.x === x && tile.y === y),
  );
  return occupants.find((unit) => targetIds?.has(unit.id)) ?? occupants[0];
}

export interface ArenaTileClickContext {
  state: GameState | null;
  busyPlayback: boolean;
  exploring: boolean;
  combatActions: CombatActionView[];
  flightHeight: number | null;
  quietCast: boolean;
}

export interface ArenaTileClickEffects {
  runAction: (action: GameAction) => void;
  setInspectedId: (id: string | null) => void;
  setError: (next: string | null) => void;
}

/** Route a tile click (pointer or keyboard activation) to backend intents. */
export function routeArenaTileClick(
  ctx: ArenaTileClickContext,
  x: number,
  y: number,
  effects: ArenaTileClickEffects,
): void {
  const { state, busyPlayback, exploring, combatActions, flightHeight, quietCast } = ctx;
  const { runAction, setInspectedId, setError } = effects;
  if (!state || busyPlayback || exploring) return;
  const occupant = unitOnTile(
    state.units,
    x,
    y,
    state.armed_action_id && !state.deployment_pending
      ? new Set((state.attackable_unit_ids ?? []).map((item) => item.unit_id))
      : undefined,
  );
  const selectedId = state.selected_unit_id;
  if (state.deployment_pending) {
    setError(null);
    if (selectedId && state.deployment_targets?.some((tile) => tile.x === x && tile.y === y)) {
      runAction({ type: "deploy", unit_id: selectedId, target: { x, y } });
    } else if (occupant?.controller === "player") {
      runAction(occupant.id === selectedId ? { type: "deselect" } : { type: "select", unit_id: occupant.id });
    }
    return;
  }
  const flight =
    !state.armed_action_id && flightHeight != null
      ? state.flight_moves?.find(
          (move) => move.x === x && move.y === y && move.height_feet === flightHeight,
        )
      : null;
  if (flight && selectedId) {
    setInspectedId(null);
    runAction({
      type: "flight_move",
      unit_id: selectedId,
      target: { x: flight.x, y: flight.y, height_feet: flight.height_feet },
    });
    return;
  }
  const reachable = new Set(state.reachable_tiles.map((tile) => `${tile.x},${tile.y}`));
  const attackableIds = new Set((state.attackable_unit_ids ?? []).map((item) => item.unit_id));
  const armed = state.armed_action_id;
  const armedKind = combatActions.find((item) => item.id === armed)?.group ?? null;
  if (armed && selectedId && combatActions.find((item) => item.id === armed)?.target_filter === "area") {
    const inArea =
      state.area_target &&
      occupant &&
      state.attackable_unit_ids?.some((item) => item.unit_id === occupant.id);
    if (armed === "sleep" && inArea) {
      runAction({ type: "cast", unit_id: selectedId, ability_id: armed, target_id: occupant.id });
    } else if (state.area_aim_tiles?.some((tile) => tile.x === x && tile.y === y)) {
      runAction({ type: "cast", unit_id: selectedId, ability_id: armed, target: { x, y } });
    }
    return;
  }
  const abilityTiles = new Set((state.ability_tiles ?? []).map((tile) => `${tile.x},${tile.y}`));
  const disarm = () => {
    if (selectedId && armed) {
      runAction({ type: "arm", unit_id: selectedId, action_id: null });
    }
  };

  if (quietCast && (!armed || !occupant || !attackableIds.has(occupant.id))) {
    if (armed && !occupant) disarm();
    return;
  }

  const castOrToggle = (targetId: string) => {
    if (!selectedId || !armed) return;
    if (armedKind === "attack") {
      runAction({ type: "attack", unit_id: selectedId, target_id: targetId, attack_id: armed });
      return;
    }
    runAction({ type: "cast", unit_id: selectedId, ability_id: armed, target_id: targetId });
  };

  if (occupant && selectedId && occupant.id === selectedId) {
    if (armed && attackableIds.has(occupant.id)) {
      setInspectedId(null);
      castOrToggle(occupant.id);
      return;
    }
    setInspectedId(null);
    disarm();
    runAction({ type: "deselect" });
    return;
  }

  if (occupant?.controller === "player") {
    if (armed && attackableIds.has(occupant.id) && selectedId) {
      setInspectedId(null);
      castOrToggle(occupant.id);
      return;
    }
    if (state.initiative_order?.length && occupant.id !== state.active_unit_id) {
      setInspectedId(occupant.id);
      return;
    }
    setInspectedId(null);
    runAction({ type: "select", unit_id: occupant.id });
    return;
  }

  if (armed) {
    if (occupant && attackableIds.has(occupant.id) && selectedId) {
      setInspectedId(null);
      castOrToggle(occupant.id);
      return;
    }
    if (!occupant && abilityTiles.has(`${x},${y}`) && selectedId && armed) {
      setInspectedId(null);
      setError(null);
      runAction({ type: "cast", unit_id: selectedId, ability_id: armed, target: { x, y } });
      return;
    }
    if (reachable.has(`${x},${y}`)) {
      setError("Choose a target, or click empty ground to cancel.");
      return;
    }
    if (!occupant) {
      setError(null);
      disarm();
      return;
    }
    return;
  }

  if (occupant?.controller === "ai") {
    const canDirectWeaponAttack =
      Boolean(selectedId) &&
      !quietCast &&
      attackableIds.has(occupant.id) &&
      combatActions.some((item) => item.group === "attack" && item.enabled);
    if (canDirectWeaponAttack && selectedId) {
      setInspectedId(null);
      setError(null);
      runAction({ type: "attack", unit_id: selectedId, target_id: occupant.id });
      return;
    }
    setInspectedId(occupant.id);
    setError(null);
    return;
  }

  if (reachable.has(`${x},${y}`) && selectedId && !(flightHeight != null && state.flight_moves?.length)) {
    setInspectedId(null);
    runAction({ type: "move", unit_id: selectedId, target: { x, y } });
  }
}

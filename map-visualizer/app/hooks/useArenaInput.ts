"use client";

import { useCallback, useEffect, useMemo, useState } from "react";
import { playUiSfx } from "@/lib/audioEngine";
import {
  buildArenaFocusStops,
  revalidateArenaFocus,
  type ArenaFocus,
  type ArenaFocusMode,
  type ArenaFocusState,
} from "@/lib/arena-focus";
import {
  focusedCoord,
  focusedUnitId,
  isTextEntryTarget,
  routeArenaKey,
  type ArenaKeyEventLike,
} from "@/lib/arena-keyboard";
import { routeArenaTileClick, unitOnTile } from "@/lib/arena-pointer";
import { yawFromSearch } from "@/lib/qa-camera";
import type { CombatActionView, GameAction, GameState, Playback, Unit } from "@/lib/types";

export { unitOnTile };

export interface UseArenaInputOptions {
  search: string;
  state: GameState | null;
  playback: Playback | null;
  busyPlayback: boolean;
  exploring: boolean;
  quietCast: boolean;
  objectRound: boolean;
  runAction: (action: GameAction) => void;
  setError: (next: string | null) => void;
  /** A backend request is in flight; keyboard map keys are ignored meanwhile. */
  pending?: boolean;
  /** A level-up, spell-choice, decision or initiative modal owns input. */
  modalOpen?: boolean;
  /** Optional move cancellation callback invoked on Escape during cancellable move playback. */
  onCancelMove?: () => void;
}

export interface ArenaInputControls {
  rotationSteps: number;
  setRotationSteps: (steps: number | ((current: number) => number)) => void;
  rotateCcw: () => void;
  rotateCw: () => void;
  flightHeight: number | null;
  setFlightHeight: (height: number | null) => void;
  inspectedId: string | null;
  setInspectedId: (id: string | null) => void;
  inspected: Unit | null;
  selected: Unit | undefined;
  combatActions: CombatActionView[];
  armedActionId: string | null;
  armedGroup: CombatActionView["group"] | null;
  targeting: boolean;
  targetingLabel: string | null;
  toHitLabel: string | null;
  handleTileClick: (x: number, y: number) => void;
  handleTileRightClick: (x: number, y: number) => void;
  handlePortraitSelect: (unitId: string) => void;
  /**
   * Current keyboard focus (TKT-121), revalidated against the displayed legal
   * stops: null when none or stale. Carries only a tile coordinate or unit id.
   * TKT-122 renders the marker and announcement from these fields.
   */
  arenaFocus: ArenaFocusState | null;
  focusedStop: ArenaFocus | null;
  /** Grid tile of the focused stop (unit stops resolve to the anchor tile). */
  focusedCoord: { x: number; y: number } | null;
  focusedUnitId: string | null;
  arenaFocusMode: ArenaFocusMode;
  /** Attach to the focusable battle-map element (`onKeyDown`). */
  handleMapKeyDown: (event: ArenaKeyEventLike & { preventDefault: () => void }) => void;
  /** Mouse hover/click hands control back to the pointer: drops keyboard focus. */
  handleMapPointerActivity: () => void;
  clearArenaFocus: () => void;
}

/**
 * Camera yaw, tile/portrait click orchestration, keyboard shortcuts (Q/E/Esc),
 * and owner-scoped inspection/flight height UI state. Purely reads backend
 * legality lists without inventing reachability, occupancy, or hit chances.
 */
export function useArenaInput(options: UseArenaInputOptions): ArenaInputControls {
  const {
    search,
    state,
    playback,
    busyPlayback,
    exploring,
    quietCast,
    objectRound,
    runAction,
    setError,
    onCancelMove,
    pending = false,
    modalOpen = false,
  } = options;

  const [rotationSteps, setRotationSteps] = useState(() => yawFromSearch(search));
  const [flightState, setFlightState] = useState<{ owner: string | null; value: number | null }>({
    owner: null,
    value: null,
  });
  const [inspectedState, setInspectedState] = useState<{ selection: string | null | undefined; id: string | null }>({
    selection: undefined,
    id: null,
  });

  const currentFlightOwner = state ? `${state.session_instance}:${state.selected_unit_id}` : null;
  const flightHeight = flightState.owner === currentFlightOwner ? flightState.value : null;
  const setFlightHeight = useCallback(
    (value: number | null) => setFlightState({ owner: currentFlightOwner, value }),
    [currentFlightOwner],
  );

  const currentSelection = state ? `${state.session_instance ?? ""}:${state.selected_unit_id ?? ""}` : null;
  const inspectedId = inspectedState.selection === currentSelection ? inspectedState.id : null;
  const setInspectedId = useCallback(
    (id: string | null) => setInspectedState({ selection: currentSelection, id }),
    [currentSelection],
  );

  const rotateCcw = useCallback(() => {
    setRotationSteps((steps) => (((steps + 1) % 4) + 4) % 4);
  }, []);

  const rotateCw = useCallback(() => {
    setRotationSteps((steps) => (((steps - 1) % 4) + 4) % 4);
  }, []);

  const selected = state?.units.find((unit) => unit.id === state.selected_unit_id);
  const attackable = state?.attackable_unit_ids ?? [];
  const combatActions = useMemo(() => state?.combat_actions ?? [], [state?.combat_actions]);
  const armedActionId = state?.armed_action_id ?? null;
  const armedGroup = combatActions.find((item) => item.id === armedActionId)?.group ?? null;
  const targeting = Boolean(armedActionId) && !busyPlayback;

  const inspected =
    state?.units.find(
      (unit) =>
        unit.id === inspectedId &&
        (unit.controller === "ai" ||
          (unit.controller === "player" && unit.id !== state.selected_unit_id)),
    ) ?? null;

  const toHitLabel = (() => {
    if (!targeting) return null;
    if (combatActions.find((action) => action.id === armedActionId)?.target_filter === "area") {
      return "Area preview — review targets, then Confirm";
    }
    const first = attackable[0];
    if (!first) return null;
    const name = first.attack_name ?? selected?.attack_name ?? "Attack";
    if (first.save_dc != null && first.save_ability) {
      return `${name} ${first.save_ability} vs DC ${first.save_dc}`;
    }
    if (first.hit_chance === 100) return `${name} — automatic hit`;
    if (first.hit_chance === 0 && armedActionId && armedActionId !== "mace") {
      return `${name} — click a highlighted creature`;
    }
    const bonus = first.attack_bonus ?? selected?.attack_bonus ?? 0;
    const ac = first.target_ac;
    const sign = bonus >= 0 ? `+${bonus}` : String(bonus);
    const disadv = first.disadvantage === true;
    const sneak =
      first.sneak_applied === true ||
      (first.implicit_effects ?? []).some((effect) => effect.id === "sneak_attack");
    const suffix = [
      disadv ? "Disadvantage" : null,
      sneak ? "Sneak Attack if this hit connects" : null,
    ]
      .filter(Boolean)
      .map((part) => ` · ${part}`)
      .join("");
    if (ac == null) return `${name} d20${sign} (${first.hit_chance}%)${suffix}`;
    return `${name} d20${sign} vs AC ${ac} (${first.hit_chance}%)${suffix}`;
  })();

  const targetingLabel = targeting
    ? state?.cast_requires_confirmation
      ? "Select targets, then Confirm. Esc cancels."
      : armedActionId === "bless"
        ? `Click up to ${state?.cast_target_limit ?? 3} allies, then Confirm. Empty ground or Esc cancels.`
        : armedActionId === "guidance"
          ? "Click an ally, then choose a skill. Empty ground or Esc cancels."
          : armedActionId === "misty_step" ||
              combatActions.find((item) => item.id === armedActionId)?.target_filter === "empty_tile"
            ? "Click a highlighted empty tile. Esc cancels."
            : armedGroup === "spell"
              ? combatActions.find((action) => action.id === armedActionId)?.target_filter === "area"
                ? "Choose an area on the map, then Confirm. Esc cancels."
                : "Choose a target — click that creature's tile. Empty ground or Esc cancels."
              : "Choose a target — click its tile. Empty ground or Esc cancels."
    : null;

  const handleTileClick = useCallback(
    (x: number, y: number) =>
      routeArenaTileClick(
        { state, busyPlayback, exploring, combatActions, flightHeight, quietCast },
        x,
        y,
        { runAction, setInspectedId, setError },
      ),
    [state, busyPlayback, exploring, combatActions, runAction, setInspectedId, setError, flightHeight, quietCast],
  );

  const [arenaFocusRaw, setArenaFocusRaw] = useState<ArenaFocusState | null>(null);
  const focusStops = useMemo(() => buildArenaFocusStops(state), [state]);
  // Derived, never stored: a stale stop is invisible and cannot activate.
  const arenaFocus = useMemo(
    () => revalidateArenaFocus(arenaFocusRaw, focusStops),
    [arenaFocusRaw, focusStops],
  );
  const playbackActive = playback != null;

  const clearArenaFocus = useCallback(() => setArenaFocusRaw(null), []);

  const handleMapKeyDown = useCallback(
    (event: ArenaKeyEventLike & { preventDefault: () => void }) => {
      const result = routeArenaKey(event, arenaFocusRaw, {
        state,
        playbackActive,
        busyPlayback,
        pending,
        exploring,
        modalOpen,
      });
      if (result.preventDefault) event.preventDefault();
      setArenaFocusRaw(result.focus);
      // Keyboard activation is exactly a pointer click on the focused tile.
      if (result.activate) handleTileClick(result.activate.x, result.activate.y);
    },
    [arenaFocusRaw, state, playbackActive, busyPlayback, pending, exploring, modalOpen, handleTileClick],
  );

  const handleTileRightClick = useCallback(
    (x: number, y: number) => {
      if (!state || busyPlayback || exploring || state.deployment_pending) return;
      const occupant = unitOnTile(state.units, x, y);
      if (
        occupant &&
        !occupant.concealed &&
        (occupant.controller === "ai" || occupant.controller === "player")
      ) {
        if (occupant.controller === "player" && occupant.id === state.selected_unit_id) {
          if (state.armed_action_id) {
            playUiSfx("click");
            runAction({ type: "arm", unit_id: state.selected_unit_id, action_id: null });
          }
          setInspectedId(null);
          return;
        }
        setInspectedId(occupant.id);
        setError(null);
        return;
      }
      if (state.armed_action_id && state.selected_unit_id) {
        playUiSfx("click");
        runAction({ type: "arm", unit_id: state.selected_unit_id, action_id: null });
        setError(null);
        return;
      }
      setInspectedId(null);
    },
    [state, busyPlayback, exploring, runAction, setInspectedId, setError],
  );

  const handlePortraitSelect = useCallback(
    (unitId: string) => {
      if (!state || exploring || busyPlayback || objectRound) return;
      const occupant = state.units.find((unit) => unit.id === unitId);
      if (occupant?.controller !== "player") return;
      setInspectedId(null);
      setError(null);
      const armed = state.armed_action_id;
      const attackableIds = new Set((state.attackable_unit_ids ?? []).map((item) => item.unit_id));
      if (
        armed &&
        attackableIds.has(unitId) &&
        state.selected_unit_id &&
        combatActions.find((item) => item.id === armed)?.group === "spell"
      ) {
        runAction({
          type: "cast",
          unit_id: state.selected_unit_id,
          ability_id: armed,
          target_id: unitId,
        });
        return;
      }
      if (quietCast) return;
      if (state.initiative_order?.length && unitId !== state.active_unit_id) {
        setInspectedId(unitId);
        return;
      }
      if (state.selected_unit_id === unitId) {
        runAction({ type: "deselect" });
        return;
      }
      runAction({ type: "select", unit_id: unitId });
    },
    [state, exploring, busyPlayback, objectRound, quietCast, combatActions, runAction, setInspectedId, setError],
  );

  useEffect(() => {
    // Keyboard handler registers yaw rotation and Escape disarm/cancel only.
    const onKeyDown = (event: KeyboardEvent) => {
      if (event.repeat) return;
      if (isTextEntryTarget(event.target)) return;
      const key = event.key.toLowerCase();
      if (key === "q") {
        rotateCcw();
      } else if (key === "e") {
        rotateCw();
      } else if (key === "escape") {
        setArenaFocusRaw(null);
        if (playback?.kind === "combat") return;
        if (playback?.kind === "move") {
          onCancelMove?.();
          return;
        }
        if (state?.armed_action_id && state.selected_unit_id) {
          runAction({ type: "arm", unit_id: state.selected_unit_id, action_id: null });
          setError(null);
          return;
        }
        onCancelMove?.();
      }
    };
    window.addEventListener("keydown", onKeyDown);
    return () => window.removeEventListener("keydown", onKeyDown);
  }, [rotateCcw, rotateCw, onCancelMove, runAction, setError, state?.armed_action_id, state?.selected_unit_id, playback?.kind]);

  return {
    rotationSteps,
    setRotationSteps,
    rotateCcw,
    rotateCw,
    flightHeight,
    setFlightHeight,
    inspectedId,
    setInspectedId,
    inspected,
    selected,
    combatActions,
    armedActionId,
    armedGroup,
    targeting,
    targetingLabel,
    toHitLabel,
    handleTileClick,
    handleTileRightClick,
    handlePortraitSelect,
    arenaFocus,
    focusedStop: arenaFocus?.focus ?? null,
    focusedCoord: focusedCoord(state, arenaFocus),
    focusedUnitId: focusedUnitId(arenaFocus),
    arenaFocusMode: focusStops.mode,
    handleMapKeyDown,
    handleMapPointerActivity: clearArenaFocus,
    clearArenaFocus,
  };
}

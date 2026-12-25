/**
 * Keyboard routing for the focused battle map (TKT-121).
 *
 * Documented keys, active only while the battle-map element has DOM focus:
 *   ArrowRight / ArrowDown / "]"  next legal stop
 *   ArrowLeft  / ArrowUp   / "["  previous legal stop
 *   Enter / Space                 activate the focused stop (same handler as a
 *                                 pointer click on that tile)
 * Escape, Q and E stay on the window-level handler in `useArenaInput`; Tab is
 * never intercepted.
 *
 * Pure and read-only. Stops come from `arena-focus.ts` (a projection of the
 * backend legal lists); activation resolves to a plain `{x, y}` that the caller
 * feeds to the existing tile handler. Cycling and a failed activation emit
 * nothing, so they can never pay an action or a slot. Deployment confirmation
 * and multi-target cast confirmation are explicit HUD buttons and are never
 * reachable from here.
 */

import {
  buildArenaFocusStops,
  cycleArenaFocus,
  revalidateArenaFocus,
  type ArenaFocus,
  type ArenaFocusState,
} from "./arena-focus";
import type { GameState } from "./types";

export type ArenaKeyCommand = "next" | "previous" | "activate";

export interface ArenaKeyEventLike {
  key: string;
  repeat?: boolean;
  ctrlKey?: boolean;
  altKey?: boolean;
  metaKey?: boolean;
  target?: unknown;
}

export interface ArenaKeyGate {
  state: GameState | null;
  /** Any move/combat playback is on screen or being acknowledged. */
  playbackActive: boolean;
  busyPlayback: boolean;
  /** A backend request is in flight. */
  pending: boolean;
  exploring: boolean;
  /** A level-up, spell-choice, decision or initiative modal owns input. */
  modalOpen: boolean;
}

export interface ArenaKeyResult {
  /** Consume the browser default (scroll, button click) for this key. */
  preventDefault: boolean;
  /** Focus to store (revalidated; null when none). */
  focus: ArenaFocusState | null;
  /** Tile to hand to the existing tile-click handler, if any. */
  activate: { x: number; y: number } | null;
}

export const TEXT_ENTRY_SELECTOR =
  'input, textarea, select, [contenteditable=""], [contenteditable="true"], [contenteditable="plaintext-only"]';
export const MODAL_SELECTOR = 'dialog, [role="dialog"], [role="alertdialog"], [aria-modal="true"]';

function closest(target: unknown, selector: string): boolean {
  const el = target as { closest?: (selector: string) => unknown } | null | undefined;
  return typeof el?.closest === "function" && Boolean(el.closest(selector));
}

export function isTextEntryTarget(target: unknown): boolean {
  return closest(target, TEXT_ENTRY_SELECTOR);
}

export function isModalTarget(target: unknown): boolean {
  return closest(target, MODAL_SELECTOR);
}

export function arenaKeyCommand(event: ArenaKeyEventLike): ArenaKeyCommand | null {
  if (event.ctrlKey || event.altKey || event.metaKey) return null;
  switch (event.key) {
    case "ArrowRight":
    case "ArrowDown":
    case "]":
      return "next";
    case "ArrowLeft":
    case "ArrowUp":
    case "[":
      return "previous";
    case "Enter":
    case " ":
    case "Spacebar":
      return "activate";
    default:
      return null;
  }
}

export function arenaKeyboardBlocked(gate: ArenaKeyGate): boolean {
  return (
    !gate.state ||
    gate.playbackActive ||
    gate.busyPlayback ||
    gate.pending ||
    gate.exploring ||
    gate.modalOpen
  );
}

/** The tile a focus stop activates: the tile itself, or a unit's anchor tile. */
export function focusActivationTile(state: GameState, focus: ArenaFocus): { x: number; y: number } | null {
  if (focus.kind === "tile") return { x: focus.x, y: focus.y };
  const unit = state.units.find((item) => item.id === focus.id);
  return unit ? { x: unit.position.x, y: unit.position.y } : null;
}

export function focusedCoord(state: GameState | null, focus: ArenaFocusState | null): { x: number; y: number } | null {
  return state && focus ? focusActivationTile(state, focus.focus) : null;
}

export function focusedUnitId(focus: ArenaFocusState | null): string | null {
  return focus?.focus.kind === "unit" ? focus.focus.id : null;
}

/**
 * Decide what one keydown on the map does. `prev` is the stored focus; stale
 * focus (other context, or no longer a legal stop) is dropped first and can
 * never activate.
 */
export function routeArenaKey(
  event: ArenaKeyEventLike,
  prev: ArenaFocusState | null,
  gate: ArenaKeyGate,
): ArenaKeyResult {
  const command = arenaKeyCommand(event);
  const valid = revalidateArenaFocus(prev, buildArenaFocusStops(gate.state));
  const idle: ArenaKeyResult = { preventDefault: false, focus: valid, activate: null };
  if (!command) return idle;
  // Text fields and modal dialogs keep their own keys entirely.
  if (isTextEntryTarget(event.target) || isModalTarget(event.target)) return idle;
  // Held keys, playback, requests and modals swallow the key without acting.
  if (event.repeat || arenaKeyboardBlocked(gate)) return { ...idle, preventDefault: true };
  if (command === "activate") {
    const tile = valid && gate.state ? focusActivationTile(gate.state, valid.focus) : null;
    return { preventDefault: Boolean(tile), focus: valid, activate: tile };
  }
  const next = cycleArenaFocus(valid, gate.state, command === "next" ? "forward" : "reverse");
  return { preventDefault: true, focus: next, activate: null };
}

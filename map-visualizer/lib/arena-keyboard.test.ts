import assert from "node:assert/strict";
import { buildArenaFocusStops, type ArenaFocusState } from "./arena-focus";
import {
  arenaKeyCommand,
  focusActivationTile,
  focusedCoord,
  focusedUnitId,
  isModalTarget,
  isTextEntryTarget,
  routeArenaKey,
  type ArenaKeyEventLike,
  type ArenaKeyGate,
} from "./arena-keyboard";
import { routeArenaTileClick, unitOnTile } from "./arena-pointer";
import type { CombatActionView, GameAction, GameState, Unit } from "./types";

function unit(id: string, x: number, y: number, extra: Partial<Unit> = {}): Unit {
  return { id, name: id, controller: "player", position: { x, y }, ...extra } as Unit;
}

function game(overrides: Partial<GameState> = {}): GameState {
  return {
    mode: "combat",
    reachable_tiles: [],
    selected_unit_id: "hero",
    active_unit_id: "hero",
    session_instance: "s1",
    state_revision: 1,
    units: [unit("hero", 0, 0)],
    ...overrides,
  } as GameState;
}

const action = (id: string, group: "attack" | "spell", extra: Partial<CombatActionView> = {}) =>
  ({ id, label: id, group, enabled: true, ...extra }) as CombatActionView;

/** Test double for the page: the keyboard path and the pointer path share one effect sink. */
class Harness {
  actions: GameAction[] = [];
  inspected: Array<string | null> = [];
  errors: Array<string | null> = [];
  focus: ArenaFocusState | null = null;
  /** Un-narrowed read of the stored focus (TS cannot see key() mutate it). */
  current(): ArenaFocusState | null {
    return this.focus;
  }
  flightHeight: number | null = null;
  quietCast = false;
  constructor(
    public state: GameState,
    public gate: Partial<Omit<ArenaKeyGate, "state">> = {},
  ) {}

  private effects() {
    return {
      runAction: (next: GameAction) => this.actions.push(next),
      setInspectedId: (id: string | null) => this.inspected.push(id),
      setError: (next: string | null) => this.errors.push(next),
    };
  }

  private context(state = this.state) {
    return {
      state,
      busyPlayback: Boolean(this.gate.busyPlayback),
      exploring: Boolean(this.gate.exploring),
      combatActions: state.combat_actions ?? [],
      flightHeight: this.flightHeight,
      quietCast: this.quietCast,
    };
  }

  /** Same wiring as `useArenaInput.handleMapKeyDown`. */
  key(key: string, extra: Partial<ArenaKeyEventLike> = {}): { prevented: boolean } {
    const result = routeArenaKey({ key, ...extra }, this.focus, {
      state: this.state,
      playbackActive: false,
      busyPlayback: false,
      pending: false,
      exploring: false,
      modalOpen: false,
      ...this.gate,
    });
    this.focus = result.focus;
    if (result.activate) {
      routeArenaTileClick(this.context(), result.activate.x, result.activate.y, this.effects());
    }
    return { prevented: result.preventDefault };
  }

  click(x: number, y: number) {
    routeArenaTileClick(this.context(), x, y, this.effects());
  }

  /** Focus the stop at `index` of the current stops using only the documented next key. */
  focusStop(index: number) {
    for (let i = 0; i <= index; i += 1) this.key("ArrowRight");
  }

  /** Apply a new backend state (stale focus is dropped by the next key, like the hook's derived focus). */
  apply(state: GameState) {
    this.state = state;
  }
}

function pointerActions(state: GameState, x: number, y: number, setup?: (h: Harness) => void): GameAction[] {
  const pointer = new Harness(state);
  setup?.(pointer);
  pointer.click(x, y);
  return pointer.actions;
}

// ---------------------------------------------------------------------------
// Key mapping: documented keys only; Tab/Q/E/Escape and modified keys are not map keys.
// ---------------------------------------------------------------------------
assert.equal(arenaKeyCommand({ key: "ArrowRight" }), "next");
assert.equal(arenaKeyCommand({ key: "ArrowDown" }), "next");
assert.equal(arenaKeyCommand({ key: "]" }), "next");
assert.equal(arenaKeyCommand({ key: "ArrowLeft" }), "previous");
assert.equal(arenaKeyCommand({ key: "ArrowUp" }), "previous");
assert.equal(arenaKeyCommand({ key: "[" }), "previous");
assert.equal(arenaKeyCommand({ key: "Enter" }), "activate");
assert.equal(arenaKeyCommand({ key: " " }), "activate");
for (const key of ["Tab", "q", "Q", "e", "E", "Escape", "a", "Shift"]) {
  assert.equal(arenaKeyCommand({ key }), null, `${key} is not a map key`);
}
assert.equal(arenaKeyCommand({ key: "Enter", ctrlKey: true }), null);
assert.equal(arenaKeyCommand({ key: "ArrowRight", altKey: true }), null);
assert.equal(arenaKeyCommand({ key: "ArrowRight", metaKey: true }), null);
{
  const h = new Harness(game({ reachable_tiles: [{ x: 1, y: 0 }] }));
  for (const key of ["Tab", "q", "e", "Escape"]) {
    assert.deepEqual(h.key(key), { prevented: false }, `${key} is never consumed by the map router`);
  }
  assert.equal(h.focus, null);
  assert.deepEqual(h.actions, []);
}

// ---------------------------------------------------------------------------
// Deployment: place and swap using deployment_targets; confirmation stays explicit.
// ---------------------------------------------------------------------------
const deploy = () =>
  game({
    deployment_pending: true,
    selected_unit_id: "h1",
    active_unit_id: null,
    units: [unit("h1", 0, 0), unit("h2", 1, 0), unit("foe", 5, 5, { controller: "ai" })],
    deployment_targets: [
      { x: 1, y: 0 }, // occupied by ally h2 -> backend swap
      { x: 2, y: 0 }, // free
      { x: 0, y: 1 },
    ],
  });
{
  const h = new Harness(deploy());
  assert.equal(buildArenaFocusStops(h.state).mode, "deploy");
  // No focus yet: Enter does nothing (never auto-activates a first stop).
  h.key("Enter");
  assert.deepEqual(h.actions, []);
  // Swap with ally on (1,0): same intent as clicking (1,0).
  h.focusStop(0);
  assert.deepEqual(h.focus?.focus, { kind: "tile", x: 1, y: 0 });
  h.key("Enter");
  assert.deepEqual(h.actions, [{ type: "deploy", unit_id: "h1", target: { x: 1, y: 0 } }]);
  assert.deepEqual(h.actions, pointerActions(deploy(), 1, 0));
  // Place on the free tile (2,0): next stop, activate with Space.
  h.key("ArrowRight");
  h.key(" ");
  assert.deepEqual(h.actions[1], { type: "deploy", unit_id: "h1", target: { x: 2, y: 0 } });
  assert.deepEqual([h.actions[1]], pointerActions(deploy(), 2, 0));
  // Reverse wraps from the first stop to the last stop (0,1).
  const rev = new Harness(deploy());
  rev.key("[");
  rev.key("Enter");
  assert.deepEqual(rev.actions, pointerActions(deploy(), 0, 1));
  // Deployment confirmation is an explicit button; no key ever emits it.
  const all = [...h.actions, ...rev.actions];
  assert.equal(all.some((item) => item.type === "confirm_deployment"), false);
  for (const key of ["Enter", " ", "ArrowRight", "ArrowLeft", "[", "]", "ArrowUp", "ArrowDown"]) {
    const probe = new Harness(deploy());
    probe.focusStop(1);
    probe.key(key);
    assert.equal(probe.actions.some((item) => item.type === "confirm_deployment"), false, key);
  }
}

// ---------------------------------------------------------------------------
// Move: Enter on a reachable tile == pointer click.
// ---------------------------------------------------------------------------
const moveState = () =>
  game({
    reachable_tiles: [
      { x: 2, y: 1 },
      { x: 1, y: 0 },
    ],
    units: [unit("hero", 0, 0)],
  });
{
  const h = new Harness(moveState());
  h.focusStop(0);
  assert.deepEqual(focusedCoord(h.state, h.focus), { x: 1, y: 0 });
  assert.equal(focusedUnitId(h.focus), null);
  h.key("Enter");
  assert.deepEqual(h.actions, [{ type: "move", unit_id: "hero", target: { x: 1, y: 0 } }]);
  assert.deepEqual(h.actions, pointerActions(moveState(), 1, 0));
  h.key("]");
  h.key("Enter");
  assert.deepEqual(h.actions[1], { type: "move", unit_id: "hero", target: { x: 2, y: 1 } });
  assert.deepEqual([h.actions[1]], pointerActions(moveState(), 2, 1));
}

// ---------------------------------------------------------------------------
// Legal attack target (unit stop) and armed single target.
// ---------------------------------------------------------------------------
const meleeState = () =>
  game({
    reachable_tiles: [{ x: 1, y: 0 }],
    units: [unit("hero", 0, 0), unit("orc", 3, 2, { controller: "ai" })],
    attackable_unit_ids: [{ unit_id: "orc", hit_chance: 70 }] as GameState["attackable_unit_ids"],
    combat_actions: [action("mace", "attack")],
  });
{
  const h = new Harness(meleeState());
  assert.deepEqual(buildArenaFocusStops(h.state).stops, [
    { kind: "tile", x: 1, y: 0 },
    { kind: "unit", id: "orc" },
  ]);
  h.focusStop(1);
  assert.equal(focusedUnitId(h.focus), "orc");
  assert.deepEqual(focusedCoord(h.state, h.focus), { x: 3, y: 2 });
  h.key("Enter");
  assert.deepEqual(h.actions, [{ type: "attack", unit_id: "hero", target_id: "orc" }]);
  assert.deepEqual(h.actions, pointerActions(meleeState(), 3, 2));
}
const armedSpell = () =>
  game({
    armed_action_id: "firebolt",
    ability_tiles: [{ x: 4, y: 0 }],
    units: [unit("hero", 0, 0), unit("orc", 3, 2, { controller: "ai" })],
    attackable_unit_ids: [{ unit_id: "orc", hit_chance: 70 }] as GameState["attackable_unit_ids"],
    combat_actions: [action("firebolt", "spell", { target_filter: "creature" })],
  });
{
  const h = new Harness(armedSpell());
  assert.equal(buildArenaFocusStops(h.state).mode, "target");
  h.focusStop(1);
  h.key("Enter");
  assert.deepEqual(h.actions, [{ type: "cast", unit_id: "hero", ability_id: "firebolt", target_id: "orc" }]);
  assert.deepEqual(h.actions, pointerActions(armedSpell(), 3, 2));
  // Armed attack uses the attack intent with the armed attack id.
  const attack = () => ({ ...armedSpell(), armed_action_id: "mace", combat_actions: [action("mace", "attack")] }) as GameState;
  const a = new Harness(attack());
  a.focusStop(1);
  a.key("Enter");
  assert.deepEqual(a.actions, [{ type: "attack", unit_id: "hero", target_id: "orc", attack_id: "mace" }]);
  assert.deepEqual(a.actions, pointerActions(attack(), 3, 2));
  // Empty ground target for an armed ground-targeted spell.
  const ground = new Harness(armedSpell());
  ground.focusStop(0);
  assert.deepEqual(ground.focus?.focus, { kind: "tile", x: 4, y: 0 });
  ground.key("Enter");
  assert.deepEqual(ground.actions, [
    { type: "cast", unit_id: "hero", ability_id: "firebolt", target: { x: 4, y: 0 } },
  ]);
  assert.deepEqual(ground.actions, pointerActions(armedSpell(), 4, 0));
}

// ---------------------------------------------------------------------------
// Ground spell aim (area): Enter on an aim tile == pointer; confirmation explicit.
// ---------------------------------------------------------------------------
const areaState = (extra: Partial<GameState> = {}) =>
  game({
    armed_action_id: "fireball",
    area_aim_tiles: [
      { x: 5, y: 5 },
      { x: 4, y: 5 },
    ],
    area_target: { x: 4, y: 5 } as GameState["area_target"],
    cast_requires_confirmation: true,
    units: [unit("hero", 0, 0)],
    combat_actions: [action("fireball", "spell", { target_filter: "area" })],
    ...extra,
  });
{
  const h = new Harness(areaState());
  assert.equal(buildArenaFocusStops(h.state).mode, "area");
  h.focusStop(1);
  assert.deepEqual(h.focus?.focus, { kind: "tile", x: 5, y: 5 });
  h.key("Enter");
  assert.deepEqual(h.actions, [
    { type: "cast", unit_id: "hero", ability_id: "fireball", target: { x: 5, y: 5 } },
  ]);
  assert.deepEqual(h.actions, pointerActions(areaState(), 5, 5));
  // The cast Confirm lives on a HUD button; the map keys never send confirm:true.
  assert.equal(JSON.stringify(h.actions).includes("confirm"), false);
  // Tile that is not an aim tile cannot be reached by keyboard at all.
  const away = new Harness(areaState());
  for (let i = 0; i < 6; i += 1) {
    away.key("ArrowRight");
    assert.ok([[4, 5], [5, 5]].some(([x, y]) => focusedCoord(away.state, away.focus)?.x === x && focusedCoord(away.state, away.focus)?.y === y));
  }
  // Sleep-style area: a unit stop inside the affected set casts at that creature.
  const sleep = () =>
    areaState({
      armed_action_id: "sleep",
      units: [unit("hero", 0, 0), unit("orc", 4, 5, { controller: "ai" })],
      attackable_unit_ids: [{ unit_id: "orc", hit_chance: 0 }] as GameState["attackable_unit_ids"],
      combat_actions: [action("sleep", "spell", { target_filter: "area" })],
    });
  const s = new Harness(sleep());
  const unitIndex = buildArenaFocusStops(s.state).stops.findIndex((stop) => stop.kind === "unit");
  s.focusStop(unitIndex);
  s.key("Enter");
  assert.deepEqual(s.actions, [{ type: "cast", unit_id: "hero", ability_id: "sleep", target_id: "orc" }]);
  assert.deepEqual(s.actions, pointerActions(sleep(), 4, 5));
}

// ---------------------------------------------------------------------------
// Cycling and canceling spend nothing.
// ---------------------------------------------------------------------------
{
  const h = new Harness(armedSpell());
  for (const key of ["ArrowRight", "ArrowDown", "]", "ArrowLeft", "ArrowUp", "["]) {
    assert.equal(h.key(key).prevented, true);
  }
  assert.deepEqual(h.actions, [], "cycling emits no intent");
  // Escape/Q/E are not map keys, so they cannot activate even with a focused stop.
  for (const key of ["Escape", "q", "e", "Tab"]) h.key(key);
  assert.deepEqual(h.actions, []);
  // Activation without a valid focus emits nothing and does not swallow Enter.
  const none = new Harness(armedSpell());
  assert.equal(none.key("Enter").prevented, false);
  assert.deepEqual(none.actions, []);
  // Empty arena: nothing to cycle to.
  const empty = new Harness(game());
  assert.equal(empty.key("ArrowRight").prevented, true);
  assert.equal(empty.focus, null);
  assert.deepEqual(empty.actions, []);
}

// ---------------------------------------------------------------------------
// Stale choices cannot dispatch an old action.
// ---------------------------------------------------------------------------
{
  const h = new Harness(moveState());
  h.focusStop(0); // (1,0)
  // Backend now says (1,0) is no longer reachable.
  h.apply(game({ reachable_tiles: [{ x: 2, y: 1 }], units: [unit("hero", 0, 0)] }));
  h.key("Enter");
  assert.deepEqual(h.actions, [], "stale tile focus never dispatches");
  assert.equal(h.focus, null);
  // Context change (armed spell) drops focus even if the tile stays legal.
  const c = new Harness(moveState());
  c.focusStop(0);
  c.apply(
    game({
      armed_action_id: "firebolt",
      ability_tiles: [{ x: 1, y: 0 }],
      reachable_tiles: [{ x: 1, y: 0 }],
      combat_actions: [action("firebolt", "spell")],
    }),
  );
  c.key("Enter");
  assert.deepEqual(c.actions, []);
  assert.equal(c.focus, null);
  // Different actor/arena also clears.
  const d = new Harness(moveState());
  d.focusStop(1);
  d.apply({ ...moveState(), selected_unit_id: "other", session_instance: "s2" } as GameState);
  d.key(" ");
  assert.deepEqual(d.actions, []);
  // Unit focus whose unit left the attackable list.
  const e = new Harness(meleeState());
  e.focusStop(1);
  e.apply({ ...meleeState(), attackable_unit_ids: [] } as GameState);
  e.key("Enter");
  assert.deepEqual(e.actions, []);
  // First key after a stale clear restarts at the first stop.
  c.apply(moveState());
  c.key("ArrowRight");
  assert.deepEqual(c.current()?.focus, { kind: "tile", x: 1, y: 0 });
  assert.equal(focusActivationTile(game({ units: [] }), { kind: "unit", id: "ghost" }), null);
}

// ---------------------------------------------------------------------------
// Held keys, playback, requests, modal dialogs and text fields cannot dispatch.
// ---------------------------------------------------------------------------
{
  const blocked: Array<[string, Partial<ArenaKeyGate>, Partial<ArenaKeyEventLike>]> = [
    ["held key", {}, { repeat: true }],
    ["pending playback", { playbackActive: true }, {}],
    ["busy playback", { busyPlayback: true }, {}],
    ["in-flight request", { pending: true }, {}],
    ["modal open", { modalOpen: true }, {}],
    ["exploring", { exploring: true }, {}],
  ];
  for (const [label, gate, event] of blocked) {
    const h = new Harness(moveState());
    h.focusStop(0);
    const before = h.focus;
    h.gate = gate;
    for (const key of ["Enter", " ", "ArrowRight", "]", "["]) h.key(key, event);
    assert.deepEqual(h.actions, [], `${label}: no dispatch`);
    assert.deepEqual(h.focus, before, `${label}: focus not moved`);
  }
  const noState = routeArenaKey({ key: "Enter" }, null, {
    state: null,
    playbackActive: false,
    busyPlayback: false,
    pending: false,
    exploring: false,
    modalOpen: false,
  });
  assert.deepEqual(noState, { preventDefault: true, focus: null, activate: null });

  const field = { closest: (selector: string) => (/input/.test(selector) ? {} : null) };
  const dialog = { closest: (selector: string) => (/dialog/.test(selector) ? {} : null) };
  const plain = { closest: () => null };
  assert.equal(isTextEntryTarget(field), true);
  assert.equal(isTextEntryTarget(plain), false);
  assert.equal(isTextEntryTarget(null), false);
  assert.equal(isTextEntryTarget({}), false);
  assert.equal(isModalTarget(dialog), true);
  assert.equal(isModalTarget(plain), false);
  for (const [label, target] of [["text field", field], ["modal dialog", dialog]] as const) {
    const h = new Harness(moveState());
    h.focusStop(0);
    const before = h.focus;
    for (const key of ["Enter", " ", "ArrowRight", "]", "["]) {
      assert.equal(h.key(key, { target }).prevented, false, `${label}: ${key} keeps its native behavior`);
    }
    assert.deepEqual(h.actions, [], `${label}: no dispatch`);
    assert.deepEqual(h.focus, before, `${label}: focus untouched`);
  }
  // A plain (non-field) map target works.
  const ok = new Harness(moveState());
  ok.focusStop(0);
  ok.key("Enter", { target: plain });
  assert.equal(ok.actions.length, 1);
}

// ---------------------------------------------------------------------------
// Pointer path is independent of keyboard focus (mouse handoff) and Tab/Q/E untouched.
// ---------------------------------------------------------------------------
{
  const h = new Harness(moveState());
  h.focusStop(0);
  h.focus = null; // mouse hover/click drops keyboard focus
  h.click(2, 1);
  assert.deepEqual(h.actions, [{ type: "move", unit_id: "hero", target: { x: 2, y: 1 } }]);
  // After the handoff the next documented key restarts at the first stop.
  h.key("ArrowRight");
  assert.deepEqual(h.current()?.focus, { kind: "tile", x: 1, y: 0 });
  // Clicking an illegal tile through the shared router is still a no-op.
  const bad = new Harness(moveState());
  bad.click(9, 9);
  assert.deepEqual(bad.actions, []);
  assert.equal(unitOnTile([unit("a", 0, 0)], 0, 0)?.id, "a");
}

console.log("arena-keyboard tests passed");

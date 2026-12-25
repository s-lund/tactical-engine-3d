import assert from "node:assert/strict";
import {
  arenaFocusKeyHint,
  buildArenaFocusStops,
  cycleArenaFocus,
  formatArenaFocusAnnouncement,
  resolveVisibleArenaFocusTarget,
  revalidateArenaFocus,
  type ArenaFocusState,
} from "./arena-focus";
import type { GameState, Unit } from "./types";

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

const tile = (x: number, y: number) => ({ kind: "tile" as const, x, y });
const walk = (state: GameState, n: number, dir: "forward" | "reverse") => {
  const out: unknown[] = [];
  let cur: ArenaFocusState | null = null;
  for (let i = 0; i < n; i += 1) {
    cur = cycleArenaFocus(cur, state, dir);
    out.push(cur?.focus ?? null);
  }
  return out;
};

// Empty list.
assert.equal(cycleArenaFocus(null, game(), "forward"), null);
assert.equal(cycleArenaFocus(null, null, "reverse"), null);
assert.deepEqual(buildArenaFocusStops(null).stops, []);

// Singleton: both directions stay put.
const single = game({ reachable_tiles: [{ x: 3, y: 1 }] });
assert.deepEqual(walk(single, 3, "forward"), [tile(3, 1), tile(3, 1), tile(3, 1)]);
assert.deepEqual(walk(single, 2, "reverse"), [tile(3, 1), tile(3, 1)]);

// Move mode: row-major order, dedupe, wrap both ways, reverse is exact reverse.
const move = game({
  reachable_tiles: [{ x: 2, y: 1 }, { x: 0, y: 1 }, { x: 1, y: 0 }, { x: 0, y: 1 }],
});
const fwd = walk(move, 4, "forward");
assert.deepEqual(fwd, [tile(1, 0), tile(0, 1), tile(2, 1), tile(1, 0)]);
assert.deepEqual(walk(move, 4, "reverse"), [tile(2, 1), tile(0, 1), tile(1, 0), tile(2, 1)]);
// Stable for a fixed state, independent of list input order.
const shuffled = game({ reachable_tiles: [{ x: 0, y: 1 }, { x: 1, y: 0 }, { x: 2, y: 1 }] });
assert.deepEqual(buildArenaFocusStops(move).stops, buildArenaFocusStops(shuffled).stops);
assert.deepEqual(buildArenaFocusStops(move), buildArenaFocusStops(move));

// Step forward then reverse returns to the same stop.
const f1 = cycleArenaFocus(null, move, "forward");
const f2 = cycleArenaFocus(f1, move, "forward");
assert.deepEqual(cycleArenaFocus(f2, move, "reverse"), f1);

// Deployment uses only deployment_targets.
const deploy = game({
  deployment_pending: true,
  deployment_targets: [{ x: 1, y: 1 }, { x: 0, y: 0 }],
  reachable_tiles: [{ x: 9, y: 9 }],
});
assert.equal(buildArenaFocusStops(deploy).mode, "deploy");
assert.deepEqual(buildArenaFocusStops(deploy).stops, [tile(0, 0), tile(1, 1)]);

// Targeting: one stop per multi-tile unit, allies + enemies, covered tiles dropped.
const ogre = unit("ogre", 5, 4, { controller: "ai", footprint_w: 2, footprint_h: 2 });
const ally = unit("ally", 1, 2);
const target = game({
  armed_action_id: "fire_bolt",
  combat_actions: [{ id: "fire_bolt", group: "spell", enabled: true }] as GameState["combat_actions"],
  units: [unit("hero", 0, 0), ally, ogre],
  attackable_unit_ids: [{ unit_id: "ogre" }, { unit_id: "ally" }, { unit_id: "ogre" }] as GameState["attackable_unit_ids"],
  ability_tiles: [{ x: 6, y: 5 }, { x: 8, y: 8 }, { x: 5, y: 4 }],
});
const targetStops = buildArenaFocusStops(target);
assert.equal(targetStops.mode, "target");
assert.deepEqual(targetStops.stops, [
  tile(8, 8),
  { kind: "unit", id: "ally" },
  { kind: "unit", id: "ogre" },
]);
assert.equal(targetStops.stops.filter((s) => s.kind === "unit" && s.id === "ogre").length, 1);
assert.deepEqual(walk(target, 4, "reverse"), [
  { kind: "unit", id: "ogre" },
  { kind: "unit", id: "ally" },
  tile(8, 8),
  { kind: "unit", id: "ogre" },
]);

// Area mode uses area_aim_tiles.
const area = game({
  armed_action_id: "fireball",
  combat_actions: [{ id: "fireball", group: "spell", enabled: true, target_filter: "area" }] as GameState["combat_actions"],
  area_aim_tiles: [{ x: 4, y: 4 }, { x: 3, y: 4 }],
  ability_tiles: [{ x: 0, y: 0 }],
});
assert.equal(buildArenaFocusStops(area).mode, "area");
assert.deepEqual(buildArenaFocusStops(area).stops, [tile(3, 4), tile(4, 4)]);

// Revalidation: changed legal list drops/keeps focus; new context clears it.
const at = cycleArenaFocus(null, move, "forward");
const shrunk = game({ reachable_tiles: [{ x: 1, y: 0 }, { x: 5, y: 5 }] });
assert.deepEqual(revalidateArenaFocus(at, buildArenaFocusStops(shrunk))?.focus, tile(1, 0));
const gone = game({ reachable_tiles: [{ x: 5, y: 5 }] });
assert.equal(revalidateArenaFocus(at, buildArenaFocusStops(gone)), null);
// After a drop, cycling restarts from the ends.
assert.deepEqual(cycleArenaFocus(at, gone, "forward")?.focus, tile(5, 5));
const moveFocus = cycleArenaFocus(null, move, "forward");
for (const changed of [
  game({ ...move, session_instance: "s2" }),
  game({ ...move, active_unit_id: "other" }),
  game({ ...move, selected_unit_id: "other" }),
  game({ ...move, armed_action_id: "x" }),
]) {
  assert.equal(revalidateArenaFocus(moveFocus, buildArenaFocusStops(changed)), null);
}
// state_revision alone (same legal list) keeps focus.
assert.notEqual(
  revalidateArenaFocus(moveFocus, buildArenaFocusStops(game({ ...move, state_revision: 7 }))),
  null,
);

// Q/E yaw: no yaw input exists; focus is world-space and unchanged by view rotation.
const rotated = { ...move, rotation_steps: 3 } as GameState;
assert.deepEqual(cycleArenaFocus(moveFocus, rotated, "forward"), cycleArenaFocus(moveFocus, move, "forward"));
assert.equal(cycleArenaFocus.length, 3);

// Visible marker & accessible cue never reveal unseen tiles or concealed units.
const visState = game({
  visible_tiles: [{ x: 1, y: 0 }, { x: 2, y: 2 }],
  units: [
    unit("hero", 0, 0),
    unit("goblin", 2, 2, { name: "Goblin Scout", controller: "ai" }),
    unit("hidden", 2, 2, { name: "Hidden Assassin", controller: "ai", concealed: true }),
    unit("unseen", 7, 7, { name: "Unseen Ogre", controller: "ai", footprint_w: 2, footprint_h: 2 }),
  ],
});
assert.deepEqual(resolveVisibleArenaFocusTarget(visState, { kind: "tile", x: 1, y: 0 }), {
  kind: "tile",
  x: 1,
  y: 0,
  w: 1,
  h: 1,
  label: "Tile (1, 0)",
});
assert.equal(resolveVisibleArenaFocusTarget(visState, { kind: "tile", x: 9, y: 9 }), null);
assert.equal(resolveVisibleArenaFocusTarget(visState, { kind: "unit", id: "hidden" }), null);
assert.equal(resolveVisibleArenaFocusTarget(visState, { kind: "unit", id: "unseen" }), null);
assert.deepEqual(resolveVisibleArenaFocusTarget(visState, { kind: "unit", id: "goblin" }), {
  kind: "unit",
  x: 2,
  y: 2,
  w: 1,
  h: 1,
  label: "Goblin Scout",
});
assert.equal(formatArenaFocusAnnouncement(visState, { kind: "tile", x: 1, y: 0 }, "deploy"), "Deploy focus: Tile (1, 0)");
assert.equal(formatArenaFocusAnnouncement(visState, { kind: "tile", x: 1, y: 0 }, "move"), "Move focus: Tile (1, 0)");
assert.equal(formatArenaFocusAnnouncement(visState, { kind: "tile", x: 1, y: 0 }, "area"), "Area aim: Tile (1, 0)");
assert.equal(formatArenaFocusAnnouncement(visState, { kind: "unit", id: "goblin" }, "target"), "Target focus: Goblin Scout");
assert.equal(formatArenaFocusAnnouncement(visState, { kind: "unit", id: "goblin" }, "move"), "Target focus: Goblin Scout");
assert.equal(formatArenaFocusAnnouncement(visState, { kind: "unit", id: "hidden" }, "target"), "");
assert.equal(formatArenaFocusAnnouncement(visState, { kind: "tile", x: 9, y: 9 }, "move"), "");
assert.match(arenaFocusKeyHint("deploy"), /Place/);
assert.match(arenaFocusKeyHint("target"), /Cancel/);
assert.match(arenaFocusKeyHint("area"), /Aim/);

console.log("arena-focus tests passed");

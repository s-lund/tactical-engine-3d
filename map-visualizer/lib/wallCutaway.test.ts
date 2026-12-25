import assert from "node:assert/strict";
import type { Unit } from "./types";
import { computeCutawayWallKeys } from "./wallCutaway";

function makeF6Supports(): Record<string, number> {
  const out: Record<string, number> = {};
  for (let y = 0; y < 12; y += 1) {
    for (let x = 0; x < 12; x += 1) {
      out[`${x},${y}`] = y <= 1 || x <= 1 ? 10 : 0;
    }
  }
  return out;
}

function makeUnit(
  id: string,
  x: number,
  y: number,
  controller: Unit["controller"] = "player",
  kind: Unit["kind"] = "fighter",
): Unit {
  return {
    id,
    name: id,
    kind,
    controller,
    position: { x, y, z: 0 },
    facing: "N",
    movement_max: 6,
    movement_remaining: 6,
    hp: 12,
    hp_max: 12,
    melee_attack: 5,
    melee_defense: 16,
    melee_damage: 6,
    armor_class: 16,
    attack_name: "Sword",
    attack_bonus: 5,
    damage_type: "slashing",
    action_available: true,
  };
}

const supports = makeF6Supports();
const units: Unit[] = [
  makeUnit("fighter-1", 4, 10, "player", "fighter"),
  makeUnit("spider-1", 4, 3, "ai", "giant_spider_natural"),
  makeUnit("cabinet", 3, 6, "scenery", "authored_object"),
];

// Yaw 0 (camera SE: +x, +z): North & West walls are behind the room -> 0 cells cut.
{
  const cut = computeCutawayWallKeys({
    supportHeights: supports,
    width: 12,
    height: 12,
    units,
    cameraX: 15.5,
    cameraZ: 15.5,
  });
  assert.equal(cut.size, 0);
}

// Yaw 1 (camera NE: +x, -z): North wall (y<=1, x>=2) cuts away; West wall (x<=1, y>=2) stays full height.
{
  const cut = computeCutawayWallKeys({
    supportHeights: supports,
    width: 12,
    height: 12,
    units,
    cameraX: 15.5,
    cameraZ: -15.5,
  });
  assert.ok(cut.has("4,1"), "North inner wall should cut at yaw 1");
  assert.ok(cut.has("4,0"), "North outer wall should cut at yaw 1");
  assert.ok(!cut.has("0,6"), "West wall should stay full height at yaw 1");
  assert.ok(!cut.has("1,8"), "West inner wall should stay full height at yaw 1");
}

// Yaw 2 (camera NW: -x, -z): Both North & West walls (and NW corner) cut away cleanly.
{
  const cut = computeCutawayWallKeys({
    supportHeights: supports,
    width: 12,
    height: 12,
    units,
    cameraX: -15.5,
    cameraZ: -15.5,
  });
  assert.ok(cut.has("4,1"));
  assert.ok(cut.has("1,6"));
  assert.ok(cut.has("0,0"), "NW corner should cut cleanly at yaw 2");
}

// Yaw 3 (camera SW: -x, +z): West wall cuts away; North wall stays full height.
{
  const cut = computeCutawayWallKeys({
    supportHeights: supports,
    width: 12,
    height: 12,
    units,
    cameraX: -15.5,
    cameraZ: 15.5,
  });
  assert.ok(cut.has("1,6"), "West wall should cut at yaw 3");
  assert.ok(cut.has("0,6"), "West outer wall should cut at yaw 3");
  assert.ok(!cut.has("6,0"), "North wall should stay full height at yaw 3");
  assert.ok(!cut.has("6,1"), "North inner wall should stay full height at yaw 3");
}

// Low 3-ft ledges (e.g. Drowned Mill bandit ledges) NEVER cut away.
{
  const lowLedges: Record<string, number> = { "4,0": 3, "5,0": 3, "4,1": 0, "5,1": 0 };
  const cut = computeCutawayWallKeys({
    supportHeights: lowLedges,
    width: 10,
    height: 10,
    units: [makeUnit("hero", 4, 2)],
    cameraX: -15.5,
    cameraZ: -15.5,
  });
  assert.equal(cut.size, 0);
}

// Cell supporting a perched unit on top of a 10-ft gallery NEVER cuts away.
{
  const perched = [makeUnit("spider-top", 4, 1, "ai", "giant_spider_natural")];
  const cut = computeCutawayWallKeys({
    supportHeights: supports,
    width: 12,
    height: 12,
    units: [...units, ...perched],
    footHeights: { "spider-top": 10 },
    cameraX: -15.5,
    cameraZ: -15.5,
  });
  assert.ok(!cut.has("4,1"), "Cell supporting perched spider must stay solid");
  assert.ok(cut.has("5,1"), "Adjacent empty wall cell still cuts away");
}

// Fog of War: hidden tiles behind a wall NEVER trigger a cutaway (zero information leak).
{
  const cut = computeCutawayWallKeys({
    supportHeights: supports,
    width: 12,
    height: 12,
    units,
    visibleTiles: [{ x: 0, y: 0 }, { x: 1, y: 0 }],
    cameraX: -15.5,
    cameraZ: -15.5,
  });
  assert.equal(cut.size, 0);
}

console.log("wallCutaway tests passed");

import assert from "node:assert/strict";
import { gridToWorld, TILE_SIZE } from "./gridCoords";
import { pickTile } from "./tilePick";

const WIDTH = 12;
const HEIGHT = 10;

/** The fixed camera's ray through a tile's top at one of the four yaws. */
function rayTo(x: number, y: number, feet: number, yaw: number) {
  const angle = Math.PI / 4 + (yaw * Math.PI) / 2;
  const direction = { x: -Math.sin(angle), y: -22 / 18, z: -Math.cos(angle) };
  const [wx, , wz] = gridToWorld(x, y, WIDTH, HEIGHT);
  const wy = (feet * TILE_SIZE) / 5;
  const back = 40;
  return {
    origin: { x: wx - direction.x * back, y: wy - direction.y * back, z: wz - direction.z * back },
    direction,
  };
}

const pick = (...args: Parameters<typeof pickTile>) => {
  const tile = pickTile(...args);
  return tile && `${tile.x},${tile.y}`;
};

// The Drowned Mill undercroft: the server names only the two 3-foot ledges.
const ledges: Record<string, number> = {};
for (let x = 0; x < WIDTH; x += 1) ledges[`${x},0`] = ledges[`${x},9`] = 3;

for (let yaw = 0; yaw < 4; yaw += 1) {
  for (let x = 0; x < WIDTH; x += 1) {
    for (let y = 0; y < HEIGHT; y += 1) {
      assert.equal(pick(rayTo(x, y, 0, yaw), WIDTH, HEIGHT), `${x},${y}`, "flat map");
      const feet = ledges[`${x},${y}`] ?? 0;
      // A ledge may hide the center of the ground tile right behind it.
      const hidden = feet === 0 && (y === 1 || y === 8);
      if (!hidden) {
        assert.equal(pick(rayTo(x, y, feet, yaw), WIDTH, HEIGHT, ledges), `${x},${y}`, `yaw ${yaw}`);
      }
    }
  }
}

assert.equal(pick(rayTo(-1, 4, 0, 0), WIDTH, HEIGHT), null);
assert.equal(pick(rayTo(WIDTH, 4, 0, 0), WIDTH, HEIGHT, ledges), null);
console.log("tilePick: ground and raised tiles picked at four yaws");

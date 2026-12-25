import { seededTileFloat } from "./seededRandom";
import type { Unit, Vec2 } from "./types";

export type TerrainSurfaceId =
  | "mud"
  | "wet_mud"
  | "dead_grass"
  | "flagstone"
  | "packed_dirt"
  | "reeds_moss";

export const SURFACE_ID_INDEX: Record<TerrainSurfaceId, number> = {
  mud: 0,
  wet_mud: 1,
  dead_grass: 2,
  flagstone: 3,
  packed_dirt: 4,
  reeds_moss: 5,
};

export const INDEX_TO_SURFACE: readonly TerrainSurfaceId[] = [
  "mud",
  "wet_mud",
  "dead_grass",
  "flagstone",
  "packed_dirt",
  "reeds_moss",
];

export interface SurfaceClassificationInput {
  width: number;
  height: number;
  isInterior: boolean;
  water: Vec2[];
  elevation: Vec2[];
  difficult: Vec2[];
  voidTiles: Vec2[];
  units: Unit[];
  supportHeights?: Record<string, number>;
}

export interface TileSurfaceCell {
  surfaceIndex: number;
  surface: TerrainSurfaceId;
  wetBoost: number;
}

/** Deterministic value noise matching the Blackmarsh biome layout (no Math.random). */
function biomeNoise(x: number, y: number, seed: number): number {
  const ix = Math.floor(x);
  const iy = Math.floor(y);
  const fx = x - ix;
  const fy = y - iy;
  const sx = fx * fx * (3 - 2 * fx);
  const sy = fy * fy * (3 - 2 * fy);
  const a = seededTileFloat(ix, iy, seed);
  const b = seededTileFloat(ix + 1, iy, seed);
  const c = seededTileFloat(ix, iy + 1, seed);
  const d = seededTileFloat(ix + 1, iy + 1, seed);
  return a + (b - a) * sx + (c - a) * sy + (a - b - c + d) * sx * sy;
}

function biomeFbm(x: number, y: number, seed: number): number {
  return (
    biomeNoise(x, y, seed) * 0.58 +
    biomeNoise(x * 2.1 + 7.3, y * 2.1 + 3.1, seed + 19) * 0.28 +
    biomeNoise(x * 4.2 + 1.7, y * 4.2 + 9.4, seed + 47) * 0.14
  );
}

/**
 * Compute deterministic surface index (0..5) and wetness boost (0..1) for every
 * tile on the battlefield. Shared by TerrainGround shader baking, surface-aware
 * footstep VFX (dust vs. mud splash), and Phase 7 surface-aware footstep SFX.
 */
export function buildSurfaceGrid(input: SurfaceClassificationInput): {
  surfaceIds: Uint8Array;
  wetBoosts: Float32Array;
} {
  const { width, height, isInterior, water, elevation, difficult, voidTiles, units, supportHeights } =
    input;
  const total = width * height;
  const surfaceIds = new Uint8Array(total);
  const wetBoosts = new Float32Array(total);

  const waterSet = new Set(water.map((t) => `${t.x},${t.y}`));
  const elevSet = new Set(elevation.map((t) => `${t.x},${t.y}`));
  const diffSet = new Set(difficult.map((t) => `${t.x},${t.y}`));

  const stoneNear = new Set<string>();
  const reedNear = new Set<string>();
  for (const u of units) {
    if (u.kind === "cracked_menhir" || u.kind === "mossy_cobble") {
      for (let dy = -1; dy <= 1; dy += 1) {
        for (let dx = -1; dx <= 1; dx += 1) {
          stoneNear.add(`${u.position.x + dx},${u.position.y + dy}`);
        }
      }
    } else if (
      u.kind === "oak_tree" ||
      u.kind === "pine_tree" ||
      u.kind === "birch_tree" ||
      u.kind === "dead_scrub"
    ) {
      for (let dy = -1; dy <= 1; dy += 1) {
        for (let dx = -1; dx <= 1; dx += 1) {
          reedNear.add(`${u.position.x + dx},${u.position.y + dy}`);
        }
      }
    }
  }
  for (const v of voidTiles) {
    for (let dy = -1; dy <= 1; dy += 1) {
      for (let dx = -1; dx <= 1; dx += 1) {
        stoneNear.add(`${v.x + dx},${v.y + dy}`);
      }
    }
  }

  const seed = width * 73 + height * 139 + (isInterior ? 911 : 17);
  const cx = (width - 1) * 0.5;
  const cy = (height - 1) * 0.5;

  for (let y = 0; y < height; y += 1) {
    for (let x = 0; x < width; x += 1) {
      const key = `${x},${y}`;
      const cellIdx = y * width + x;
      const elevated = elevSet.has(key) || (supportHeights?.[key] ?? 0) > 0;

      let surfId = 0;
      let wetBoost = 0.1;

      if (isInterior) {
        const damp = biomeFbm(x * 0.25, y * 0.25, seed + 5);
        surfId = waterSet.has(key) ? 1 : 3;
        wetBoost = waterSet.has(key) ? 0.95 : damp * 0.22;
      } else if (waterSet.has(key)) {
        surfId = 1;
        wetBoost = 0.98;
      } else if (elevated || stoneNear.has(key)) {
        surfId = 3;
        wetBoost = 0.18;
      } else if (diffSet.has(key)) {
        surfId = biomeNoise(x * 0.5, y * 0.5, seed + 33) > 0.45 ? 1 : 5;
        wetBoost = 0.72;
      } else {
        const nBiome = biomeFbm(x * 0.22, y * 0.22, seed);
        const nWet = biomeFbm(x * 0.28 + 11.4, y * 0.28 + 6.2, seed + 71);
        const normDist = Math.hypot((x - cx) / Math.max(1, cx), (y - cy) / Math.max(1, cy));
        const track = Math.abs(x - cx + Math.sin(y * 0.45) * 1.4) < 1.85;

        if (reedNear.has(key) && nBiome < 0.62) {
          surfId = 5;
          wetBoost = 0.35;
        } else if (nWet < 0.31 && normDist > 0.22) {
          surfId = 1;
          wetBoost = 0.82;
        } else if (track && nBiome > 0.32 && nBiome < 0.78) {
          surfId = 4;
          wetBoost = 0.14;
        } else if (normDist > 0.78 && nBiome < 0.55) {
          surfId = 5;
          wetBoost = 0.42;
        } else if (nBiome > 0.56) {
          surfId = 2;
          wetBoost = 0.16;
        } else if (nBiome > 0.42) {
          surfId = 4;
          wetBoost = 0.22;
        } else {
          surfId = 0;
          wetBoost = 0.46;
        }
      }

      surfaceIds[cellIdx] = surfId;
      wetBoosts[cellIdx] = Math.min(1, Math.max(0, wetBoost));
    }
  }

  return { surfaceIds, wetBoosts };
}

export function lookupTileSurface(
  surfaceIds: Uint8Array,
  width: number,
  height: number,
  x: number,
  y: number,
): TerrainSurfaceId {
  if (x < 0 || y < 0 || x >= width || y >= height) return "mud";
  const id = surfaceIds[y * width + x] ?? 0;
  return INDEX_TO_SURFACE[id] ?? "mud";
}

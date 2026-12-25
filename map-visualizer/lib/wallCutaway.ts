import { TILE_SIZE } from "./gridCoords";
import type { Unit, Vec2 } from "./types";
import { footprintTiles } from "./types";

/** Only walls at least 6 ft tall cut away; low 3-ft ledges remain solid. */
export const MIN_CUTAWAY_FEET = 6;

/** Architectural cross-section stub height in world units when cut away. */
export const CUTAWAY_WALL_HEIGHT_WORLD = 0.28 * TILE_SIZE;

export interface WallCutawayInput {
  supportHeights?: Record<string, number>;
  width: number;
  height: number;
  units: Unit[];
  footHeights?: Record<string, number>;
  visibleTiles?: Vec2[] | null;
  cameraX: number;
  cameraZ: number;
}

/**
 * Determine which tall measured-room wall cells sit between the isometric
 * camera and visible lower-floor room space / units / furniture.
 *
 * Pure geometric presentation helper:
 * - Adapts automatically across all four Q/E 90-degree camera yaws.
 * - Never cuts low ledges (< 6 ft) or cells supporting a perched unit.
 * - Strictly respects Fog of War (`visibleTiles`): hidden rooms never trigger cutaways.
 */
export function computeCutawayWallKeys(input: WallCutawayInput): Set<string> {
  const result = new Set<string>();
  const { supportHeights, width, height, units, footHeights, visibleTiles, cameraX, cameraZ } =
    input;
  if (!supportHeights) return result;

  const camLen = Math.hypot(cameraX, cameraZ);
  if (camLen < 1e-4) return result;

  // Horizontal camera view direction (pointing away from camera into the battlefield).
  const viewX = -cameraX / camLen;
  const viewZ = -cameraZ / camLen;
  const stepX = Math.abs(viewX) > 0.2 ? Math.sign(viewX) : 0;
  const stepZ = Math.abs(viewZ) > 0.2 ? Math.sign(viewZ) : 0;

  const visibleSet =
    visibleTiles == null ? null : new Set(visibleTiles.map((t) => `${t.x},${t.y}`));
  const isVisible = (x: number, y: number): boolean =>
    visibleSet === null || visibleSet.has(`${x},${y}`);

  const heightAt = (x: number, y: number): number => supportHeights[`${x},${y}`] ?? 0;

  // Cells supporting a visible perched unit stay full height so units never float.
  const perchedCells = new Set<string>();
  const lowerOccludees: { x: number; y: number; feet: number; radius: number }[] = [];

  for (const unit of units) {
    if (unit.concealed) continue;
    const isRelevant =
      unit.controller !== "scenery" || (unit.kind === "authored_object" && unit.hp > 0);
    if (!isRelevant) continue;
    const tiles = footprintTiles(unit);
    if (!tiles.some((t) => isVisible(t.x, t.y))) continue;
    const uFeet = footHeights?.[unit.id] ?? heightAt(unit.position.x, unit.position.y);
    if (uFeet >= MIN_CUTAWAY_FEET - 1) {
      for (const t of tiles) perchedCells.add(`${t.x},${t.y}`);
    } else {
      const cx = tiles.reduce((s, t) => s + t.x, 0) / tiles.length;
      const cy = tiles.reduce((s, t) => s + t.y, 0) / tiles.length;
      lowerOccludees.push({
        x: cx,
        y: cy,
        feet: uFeet,
        radius: Math.max(unit.footprint_w ?? 1, unit.footprint_h ?? 1) * 0.5,
      });
    }
  }

  // Camera-forward ray probes (thickness up to 3 tiles so 2-tile-thick masonry galleries cut cleanly).
  const probeDirs: [number, number][] = [];
  if (stepX !== 0) probeDirs.push([stepX, 0]);
  if (stepZ !== 0) probeDirs.push([0, stepZ]);
  if (stepX !== 0 && stepZ !== 0) probeDirs.push([stepX, stepZ]);

  for (const [key, feet] of Object.entries(supportHeights)) {
    if (feet < MIN_CUTAWAY_FEET) continue;
    if (perchedCells.has(key)) continue;

    const [xs, ys] = key.split(",");
    const wx = Number(xs);
    const wy = Number(ys);
    if (!Number.isFinite(wx) || !Number.isFinite(wy)) continue;

    let cut = false;

    // 1. Direct occlusion corridor behind wall toward any visible lower unit or cabinet.
    for (const occ of lowerOccludees) {
      if (occ.feet > feet - 4) continue;
      const dx = occ.x - wx;
      const dy = occ.y - wy;
      const along = dx * viewX + dy * viewZ;
      const across = Math.abs(dx * -viewZ + dy * viewX);
      if (along > 0.35 && along < 6.5 && across < 1.85 + occ.radius) {
        cut = true;
        break;
      }
    }

    // 2. Cohesive foreground room-wall strip: visible lower floor sits immediately behind wall.
    if (!cut) {
      outer: for (const [dx, dy] of probeDirs) {
        for (let step = 1; step <= 3; step += 1) {
          const bx = wx + dx * step;
          const by = wy + dy * step;
          if (bx < 0 || by < 0 || bx >= width || by >= height) break;
          if (!isVisible(bx, by)) continue;
          if (heightAt(bx, by) <= feet - 4) {
            cut = true;
            break outer;
          }
        }
      }
    }

    if (cut) {
      result.add(key);
    }
  }

  return result;
}

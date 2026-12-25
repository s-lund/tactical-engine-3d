/**
 * Deterministic generator for the 6 seamless Drowned Borderland PBR terrain
 * surfaces packed into three 3×2 WebP atlases (768×512, supersampled from
 * 512×512 per surface down to 256×256 per surface):
 *   - terrain_albedo_atlas.webp        (sRGB albedo)
 *   - terrain_normal_atlas.webp        (tangent-space normal map)
 *   - terrain_rough_height_atlas.webp  (R: roughness, G: blend height, B: wetness/cavity)
 *
 * Surface indices (row-major 3×2, bottom row = row 0 in GL UV):
 *   0: mud         1: wet_mud     2: dead_grass
 *   3: flagstone   4: packed_dirt 5: reeds_moss
 *
 * Original procedural CC0-equivalent art calibrated to docs/visual/REDESIGN_SPEC.md.
 */

import fs from "node:fs";
import { createRequire } from "node:module";
import path from "node:path";
import { fileURLToPath } from "node:url";

const __dirname = path.dirname(fileURLToPath(import.meta.url));
const ROOT = path.resolve(__dirname, "..");
const OUT_DIR = path.join(ROOT, "map-visualizer", "public", "textures", "terrain");

const require = createRequire(import.meta.url);
const sharp = require(path.join(ROOT, "map-visualizer", "node_modules", "sharp"));

const CELL = 512;
const OUT_CELL = 256;
const COLS = 3;
const ROWS = 2;
const ATLAS_W = OUT_CELL * COLS;
const ATLAS_H = OUT_CELL * ROWS;

function clamp(v, lo = 0, hi = 1) {
  return v < lo ? lo : v > hi ? hi : v;
}

function lerp(a, b, t) {
  return a + (b - a) * t;
}

function smoothstep(e0, e1, x) {
  const t = clamp((x - e0) / (e1 - e0), 0, 1);
  return t * t * (3 - 2 * t);
}

function hexToRgb(hex) {
  const n = parseInt(hex.replace("#", ""), 16);
  return [((n >> 16) & 255) / 255, ((n >> 8) & 255) / 255, (n & 255) / 255];
}

function mixRgb(a, b, t) {
  return [lerp(a[0], b[0], t), lerp(a[1], b[1], t), lerp(a[2], b[2], t)];
}

function hash2(ix, iy, seed) {
  let h = (ix * 374761393 + iy * 668265263 + seed * 2147483647) | 0;
  h = Math.imul(h ^ (h >>> 13), 1274126177);
  h ^= h >>> 16;
  return (h >>> 0) / 4294967295;
}

/** Seamless tileable value noise with integer period (px, py). */
function tileNoise2(u, v, px, py, seed) {
  const x = (((u % 1) + 1) % 1) * px;
  const y = (((v % 1) + 1) % 1) * py;
  const ix = Math.floor(x);
  const iy = Math.floor(y);
  const fx = x - ix;
  const fy = y - iy;
  const sx = fx * fx * (3 - 2 * fx);
  const sy = fy * fy * (3 - 2 * fy);
  const x0 = ix % px;
  const x1 = (ix + 1) % px;
  const y0 = iy % py;
  const y1 = (iy + 1) % py;
  const a = hash2(x0, y0, seed);
  const b = hash2(x1, y0, seed);
  const c = hash2(x0, y1, seed);
  const d = hash2(x1, y1, seed);
  return lerp(lerp(a, b, sx), lerp(c, d, sx), sy);
}

function tileNoise(u, v, period, seed) {
  return tileNoise2(u, v, period, period, seed);
}

function tileFbm(u, v, basePeriod, octaves, seed, lacunarity = 2, gain = 0.5) {
  let sum = 0;
  let amp = 0.5;
  let norm = 0;
  let period = basePeriod;
  for (let o = 0; o < octaves; o += 1) {
    sum += amp * tileNoise(u, v, period, seed + o * 97);
    norm += amp;
    period *= lacunarity;
    amp *= gain;
  }
  return sum / norm;
}

function tileRidgedFbm(u, v, basePeriod, octaves, seed) {
  let sum = 0;
  let amp = 0.5;
  let norm = 0;
  let period = basePeriod;
  for (let o = 0; o < octaves; o += 1) {
    const n = 1 - Math.abs(tileNoise(u, v, period, seed + o * 131) * 2 - 1);
    sum += amp * n * n;
    norm += amp;
    period *= 2;
    amp *= 0.5;
  }
  return sum / norm;
}

/** Anisotropic brushed strokes (grass blades, reed stalks, cart ruts). */
function tileStrokes(u, v, periodAlong, periodAcross, angleRad, seed) {
  // Periodic rotation only at multiples of 45°/90° or sheared UV so it tiles seamlessly!
  const warp = (tileFbm(u, v, 8, 3, seed + 19) - 0.5) * 0.06;
  const shear = Math.round(Math.tan(angleRad));
  const su = u + v * shear + warp;
  const sv = v + warp * 0.5;
  const a = tileNoise2(su, sv, periodAlong, periodAcross, seed);
  const b = tileNoise2(su + 0.37, sv + 0.21, periodAlong * 2, periodAcross * 2, seed + 71);
  return a * 0.6 + b * 0.4;
}

/** Staggered weathered medieval flagstone masonry (seamless). */
function ashlarFlagstone(u, v, rows, cols, seed) {
  // Subtle organic warp so joints feel hand-laid and settled, never CAD-straight.
  const wx = (tileFbm(u, v, 8, 3, seed + 11) - 0.5) * 0.022;
  const wy = (tileFbm(u, v, 8, 3, seed + 23) - 0.5) * 0.022;
  const uu = ((u + wx) % 1 + 1) % 1;
  const vv = ((v + wy) % 1 + 1) % 1;

  const ry = vv * rows;
  const rowIdx = Math.floor(ry) % rows;
  const fy = ry - Math.floor(ry);

  // Half-stone stagger per row + subtle per-row shift.
  const rowShift = (rowIdx % 2) * 0.5 + (hash2(rowIdx, 7, seed) - 0.5) * 0.22;
  const rx = (((uu + rowShift / cols) % 1) + 1) % 1 * cols;
  const colIdx = Math.floor(rx) % cols;
  const fx = rx - Math.floor(rx);

  // Irregular chipped stone edge distance.
  const chip = (tileFbm(u, v, 24, 3, seed + 53) - 0.5) * 0.055;
  const dx = Math.min(fx, 1 - fx) + chip;
  const dy = Math.min(fy, 1 - fy) + chip;
  // Rounded corners via smooth min.
  const cornerDist = Math.hypot(Math.max(0, 0.09 - dx), Math.max(0, 0.09 - dy));
  const edgeDist = Math.min(dx, dy) - Math.max(0, cornerDist - 0.055) * 0.55;

  const stoneId = hash2(colIdx, rowIdx, seed + 101);
  const stoneTilt = (hash2(colIdx, rowIdx, seed + 211) - 0.5) * 0.14;
  return { edgeDist, stoneId, stoneTilt, fx, fy };
}

const PAL = {
  peat: hexToRgb("#16130F"),
  wetEarth: hexToRgb("#2A231C"),
  mud: hexToRgb("#3E3328"),
  dryMud: hexToRgb("#5A4A39"),
  stoneDark: hexToRgb("#3A3834"),
  stone: hexToRgb("#5E5A52"),
  stoneHi: hexToRgb("#736D63"),
  moss: hexToRgb("#363D2B"),
  deadGrass: hexToRgb("#5A5D41"),
  reed: hexToRgb("#867B54"),
  water: hexToRgb("#1B2324"),
};

function generateSurface(index) {
  const albedo = new Float32Array(CELL * CELL * 3);
  const height = new Float32Array(CELL * CELL);
  const rough = new Float32Array(CELL * CELL);
  const wet = new Float32Array(CELL * CELL);

  for (let py = 0; py < CELL; py += 1) {
    const v = py / CELL;
    for (let px = 0; px < CELL; px += 1) {
      const u = px / CELL;
      const i = py * CELL + px;

      let col = PAL.mud;
      let h = 0.5;
      let r = 0.82;
      let w = 0.1;

      if (index === 0) {
        // 0: mud — rich churned borderland peat & earth, boot ruts, damp crevices
        const wx = (tileFbm(u, v, 4, 3, 101) - 0.5) * 0.14;
        const wy = (tileFbm(u, v, 4, 3, 202) - 0.5) * 0.14;
        const macro = tileFbm(u + wx, v + wy, 6, 5, 303);
        const ridge = tileRidgedFbm(u + wx * 0.6, v + wy * 0.6, 8, 4, 404);
        const ruts = tileStrokes(u, v, 8, 22, 0, 505);
        const grain = tileFbm(u, v, 32, 4, 606);

        h = clamp(macro * 0.45 + ridge * 0.25 + ruts * 0.16 + grain * 0.14);
        col = mixRgb(PAL.peat, PAL.wetEarth, smoothstep(0.18, 0.46, h));
        col = mixRgb(col, PAL.mud, smoothstep(0.42, 0.72, h));
        col = mixRgb(col, PAL.dryMud, smoothstep(0.7, 0.94, h) * 0.48);
        // Subtle moss specks in crevices
        const mossCrev = smoothstep(0.42, 0.24, macro) * smoothstep(0.62, 0.82, grain);
        col = mixRgb(col, PAL.moss, mossCrev * 0.35);

        const dampHollow = smoothstep(0.42, 0.24, macro);
        r = clamp(lerp(0.88, 0.34, dampHollow) + (grain - 0.5) * 0.1, 0.2, 0.96);
        w = dampHollow * 0.7;
      } else if (index === 1) {
        // 1: wet_mud — dark saturated peat & mirror-like shallow rainwater puddles
        const wx = (tileFbm(u, v, 4, 3, 1101) - 0.5) * 0.16;
        const wy = (tileFbm(u, v, 4, 3, 1202) - 0.5) * 0.16;
        const basin = tileFbm(u + wx, v + wy, 5, 5, 1303);
        const micro = tileFbm(u, v, 24, 4, 1404);
        const ridge = tileRidgedFbm(u + wx * 0.5, v + wy * 0.5, 10, 3, 1505);
        const puddle = smoothstep(0.54, 0.42, basin);

        const mudH = clamp(basin * 0.55 + ridge * 0.25 + micro * 0.2);
        h = clamp(lerp(mudH, 0.24, puddle * 0.94));

        const mireCol = mixRgb(PAL.peat, PAL.wetEarth, smoothstep(0.24, 0.74, mudH));
        const siltEdge = smoothstep(0.58, 0.48, basin) * smoothstep(0.38, 0.48, basin);
        const waterCol = mixRgb(PAL.peat, PAL.water, 0.55 + micro * 0.22);
        col = mixRgb(mireCol, waterCol, puddle);
        col = mixRgb(col, PAL.mud, siltEdge * 0.42);
        r = clamp(lerp(0.56, 0.08, puddle) + (micro - 0.5) * 0.05, 0.06, 0.8);
        w = clamp(0.45 + puddle * 0.55, 0, 1);
      } else if (index === 2) {
        // 2: dead_grass — matted late-autumn meadow turf, crisp directional blades over peat
        const patch = tileFbm(u, v, 6, 4, 2101);
        const bladeA = tileStrokes(u, v, 20, 64, 0, 2202);
        const bladeB = tileStrokes(u, v, 56, 22, 0.78, 2303);
        const fine = tileFbm(u, v, 40, 3, 2404);
        const blades = bladeA * 0.52 + bladeB * 0.36 + fine * 0.12;
        const grassCov = smoothstep(0.28, 0.68, patch * 0.72 + blades * 0.38);

        h = clamp(0.24 + patch * 0.3 + blades * 0.42);
        const soil = mixRgb(PAL.wetEarth, PAL.mud, patch);
        let turf = mixRgb(PAL.moss, PAL.deadGrass, smoothstep(0.28, 0.76, blades));
        turf = mixRgb(turf, PAL.reed, smoothstep(0.64, 0.9, blades * (0.65 + patch * 0.5)) * 0.72);
        col = mixRgb(soil, turf, grassCov);
        r = clamp(lerp(0.84, 0.94, grassCov) + (fine - 0.5) * 0.08, 0.7, 0.98);
        w = (1 - grassCov) * 0.22;
      } else if (index === 3) {
        // 3: flagstone — hand-laid weathered borderland stone slabs with mossy mortar
        const stone = ashlarFlagstone(u, v, 5, 4, 3101);
        const strata = tileFbm(u, v, 14, 4, 3404);
        const pit = tileRidgedFbm(u, v, 24, 3, 3505);
        const mossPatch = tileFbm(u, v, 5, 4, 3606);

        const mortar = smoothstep(0.055, 0.015, stone.edgeDist);
        const bevel = smoothstep(0.015, 0.11, stone.edgeDist);
        const shade = clamp(
          0.35 + stone.stoneId * 0.45 + (strata - 0.5) * 0.34 + (stone.fx - 0.5) * stone.stoneTilt,
          0,
          1,
        );

        let stoneCol = mixRgb(PAL.stoneDark, PAL.stone, shade);
        stoneCol = mixRgb(stoneCol, PAL.stoneHi, smoothstep(0.64, 0.92, strata * bevel) * 0.42);
        // Dirt & damp staining on lower slabs
        const grime = smoothstep(0.55, 0.85, mossPatch) * (1 - shade * 0.4);
        stoneCol = mixRgb(stoneCol, PAL.wetEarth, grime * 0.35);

        const seamMoss = smoothstep(0.14, 0.03, stone.edgeDist) * smoothstep(0.4, 0.72, mossPatch);
        const mortarCol = mixRgb(PAL.peat, PAL.moss, smoothstep(0.35, 0.75, mossPatch) * 0.65);
        col = mixRgb(stoneCol, PAL.moss, seamMoss * 0.58);
        col = mixRgb(col, mortarCol, mortar);

        const slabH = clamp(0.56 + (stone.stoneId - 0.5) * 0.12 + (strata - 0.5) * 0.14 + (pit - 0.5) * 0.08);
        h = clamp(lerp(slabH * (0.86 + 0.14 * bevel), 0.14, mortar));
        r = clamp(lerp(0.62 + (strata - 0.5) * 0.16 - bevel * 0.06, 0.92, mortar), 0.44, 0.96);
        w = mortar * 0.35 + grime * 0.15;
      } else if (index === 4) {
        // 4: packed_dirt — trodden borderland road earth with worn wheel ruts & fine soil grit
        const macro = tileFbm(u, v, 5, 5, 4101);
        const ruts = tileStrokes(u, v, 6, 16, 0, 4202);
        const grit = tileFbm(u, v, 34, 4, 4303);
        const gravelRidge = tileRidgedFbm(u, v, 20, 3, 4404);
        const gravelPatch = smoothstep(0.62, 0.86, gravelRidge) * smoothstep(0.45, 0.75, macro);

        h = clamp(0.44 + (macro - 0.5) * 0.3 + (ruts - 0.5) * 0.18 + (grit - 0.5) * 0.16 + gravelPatch * 0.16);
        col = mixRgb(PAL.wetEarth, PAL.mud, smoothstep(0.22, 0.52, h));
        col = mixRgb(col, PAL.dryMud, smoothstep(0.48, 0.82, h));
        col = mixRgb(col, PAL.stoneDark, gravelPatch * 0.35);
        r = clamp(0.84 + (grit - 0.5) * 0.12 - gravelPatch * 0.1, 0.64, 0.97);
        w = 0.08;
      } else {
        // 5: reeds_moss — fibrous marsh sedge, dark moss tufts, wet peat hollows (no bubbles!)
        const bog = tileFbm(u, v, 5, 4, 5101);
        const mossTex = tileFbm(u, v, 16, 4, 5202);
        const stalksA = tileStrokes(u, v, 14, 52, 0, 5303);
        const stalksB = tileStrokes(u, v, 44, 16, 0.78, 5404);
        const stalks = Math.max(stalksA, stalksB * 0.92);

        const mossMask = smoothstep(0.32, 0.68, bog * 0.6 + mossTex * 0.5);
        const reedMask = smoothstep(0.56, 0.82, stalks * 0.72 + bog * 0.35);

        let base = mixRgb(PAL.peat, PAL.wetEarth, smoothstep(0.16, 0.56, bog));
        base = mixRgb(base, PAL.moss, mossMask * 0.9);
        base = mixRgb(base, PAL.deadGrass, mossMask * smoothstep(0.4, 0.8, mossTex) * 0.52);
        col = mixRgb(base, PAL.reed, reedMask * 0.78);

        h = clamp(0.22 + mossMask * 0.34 + stalks * 0.34 + mossTex * 0.1);
        r = clamp(lerp(0.38, 0.92, clamp(mossMask + reedMask * 0.6, 0, 1)), 0.28, 0.96);
        w = (1 - mossMask) * 0.55;
      }

      albedo[i * 3] = clamp(col[0]);
      albedo[i * 3 + 1] = clamp(col[1]);
      albedo[i * 3 + 2] = clamp(col[2]);
      height[i] = clamp(h);
      rough[i] = clamp(r);
      wet[i] = clamp(w);
    }
  }

  // Derive seamless tangent-space normal map via Sobel filter on heightfield.
  const normals = new Float32Array(CELL * CELL * 3);
  const strength = index === 3 ? 3.6 : index === 1 ? 2.1 : 2.8;
  const sampleH = (x, y) => height[((y + CELL) % CELL) * CELL + ((x + CELL) % CELL)];

  for (let py = 0; py < CELL; py += 1) {
    for (let px = 0; px < CELL; px += 1) {
      const tl = sampleH(px - 1, py - 1);
      const t = sampleH(px, py - 1);
      const tr = sampleH(px + 1, py - 1);
      const l = sampleH(px - 1, py);
      const r = sampleH(px + 1, py);
      const bl = sampleH(px - 1, py + 1);
      const b = sampleH(px, py + 1);
      const br = sampleH(px + 1, py + 1);

      const dx = (tr + 2 * r + br - (tl + 2 * l + bl)) * strength;
      const dy = (bl + 2 * b + br - (tl + 2 * t + tr)) * strength;
      const len = Math.hypot(-dx, -dy, 1.0);
      const i = (py * CELL + px) * 3;
      normals[i] = (-dx / len) * 0.5 + 0.5;
      normals[i + 1] = (-dy / len) * 0.5 + 0.5;
      normals[i + 2] = (1.0 / len) * 0.5 + 0.5;
    }
  }

  return { albedo, normals, rough, height, wet };
}

async function main() {
  fs.mkdirSync(OUT_DIR, { recursive: true });

  const albedoBuf = Buffer.alloc(ATLAS_W * ATLAS_H * 3);
  const normalBuf = Buffer.alloc(ATLAS_W * ATLAS_H * 3);
  const roughHeightBuf = Buffer.alloc(ATLAS_W * ATLAS_H * 3);

  for (let idx = 0; idx < 6; idx += 1) {
    const col = idx % COLS;
    const row = Math.floor(idx / COLS);
    const ox = col * OUT_CELL;
    // Flip row so GL UV row 0 is at the bottom of the atlas (y = OUT_CELL..2*OUT_CELL-1).
    const oy = (ROWS - 1 - row) * OUT_CELL;
    const surface = generateSurface(idx);

    // 2x2 box-filter supersample from 512x512 -> 256x256 per cell (zero inter-cell bleed).
    for (let py = 0; py < OUT_CELL; py += 1) {
      for (let px = 0; px < OUT_CELL; px += 1) {
        let ar = 0, ag = 0, ab = 0;
        let nx = 0, ny = 0, nz = 0;
        let rr = 0, rh = 0, rw = 0;
        for (let sy = 0; sy < 2; sy += 1) {
          for (let sx = 0; sx < 2; sx += 1) {
            const si = (py * 2 + sy) * CELL + (px * 2 + sx);
            ar += surface.albedo[si * 3];
            ag += surface.albedo[si * 3 + 1];
            ab += surface.albedo[si * 3 + 2];
            nx += surface.normals[si * 3] * 2 - 1;
            ny += surface.normals[si * 3 + 1] * 2 - 1;
            nz += surface.normals[si * 3 + 2] * 2 - 1;
            rr += surface.rough[si];
            rh += surface.height[si];
            rw += surface.wet[si];
          }
        }
        const nLen = Math.hypot(nx, ny, nz) || 1;
        const di = ((oy + py) * ATLAS_W + (ox + px)) * 3;
        albedoBuf[di] = Math.round((ar * 0.25) * 255);
        albedoBuf[di + 1] = Math.round((ag * 0.25) * 255);
        albedoBuf[di + 2] = Math.round((ab * 0.25) * 255);

        normalBuf[di] = Math.round(((nx / nLen) * 0.5 + 0.5) * 255);
        normalBuf[di + 1] = Math.round(((ny / nLen) * 0.5 + 0.5) * 255);
        normalBuf[di + 2] = Math.round(((nz / nLen) * 0.5 + 0.5) * 255);

        roughHeightBuf[di] = Math.round((rr * 0.25) * 255);
        roughHeightBuf[di + 1] = Math.round((rh * 0.25) * 255);
        roughHeightBuf[di + 2] = Math.round((rw * 0.25) * 255);
      }
    }
    console.log(`Generated surface ${idx} (${["mud", "wet_mud", "dead_grass", "flagstone", "packed_dirt", "reeds_moss"][idx]})`);
  }

  const rawOpts = { raw: { width: ATLAS_W, height: ATLAS_H, channels: 3 } };
  await sharp(albedoBuf, rawOpts)
    .webp({ quality: 92, effort: 5, smartSubsample: true })
    .toFile(path.join(OUT_DIR, "terrain_albedo_atlas.webp"));
  await sharp(normalBuf, rawOpts)
    .webp({ quality: 95, effort: 5, smartSubsample: true })
    .toFile(path.join(OUT_DIR, "terrain_normal_atlas.webp"));
  await sharp(roughHeightBuf, rawOpts)
    .webp({ quality: 95, effort: 5, smartSubsample: true })
    .toFile(path.join(OUT_DIR, "terrain_rough_height_atlas.webp"));

  for (const legacy of [
    "terrain_albedo_atlas.png",
    "terrain_normal_atlas.png",
    "terrain_rough_height_atlas.png",
  ]) {
    const p = path.join(OUT_DIR, legacy);
    if (fs.existsSync(p)) fs.unlinkSync(p);
  }

  console.log(`Wrote 3 WebP PBR atlases (${ATLAS_W}x${ATLAS_H}) to ${OUT_DIR}`);
}

main().catch((err) => {
  console.error(err);
  process.exit(1);
});

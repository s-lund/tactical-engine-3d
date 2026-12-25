import * as THREE from "three";

const NOISE_SIZE = 128;

function hash2(ix: number, iy: number, seed: number): number {
  let h = (ix * 374761393 + iy * 668265263 + seed * 2147483647) | 0;
  h = Math.imul(h ^ (h >>> 13), 1274126177);
  h ^= h >>> 16;
  return (h >>> 0) / 4294967295;
}

function tileNoise(u: number, v: number, period: number, seed: number): number {
  const x = (((u % 1) + 1) % 1) * period;
  const y = (((v % 1) + 1) % 1) * period;
  const ix = Math.floor(x);
  const iy = Math.floor(y);
  const fx = x - ix;
  const fy = y - iy;
  const sx = fx * fx * (3 - 2 * fx);
  const sy = fy * fy * (3 - 2 * fy);
  const x0 = ix % period;
  const x1 = (ix + 1) % period;
  const y0 = iy % period;
  const y1 = (iy + 1) % period;
  const a = hash2(x0, y0, seed);
  const b = hash2(x1, y0, seed);
  const c = hash2(x0, y1, seed);
  const d = hash2(x1, y1, seed);
  return a + (b - a) * sx + (c - a) * sy + (a - b - c + d) * sx * sy;
}

function tileFbm(u: number, v: number, basePeriod: number, octaves: number, seed: number): number {
  let sum = 0;
  let amp = 0.5;
  let norm = 0;
  let period = basePeriod;
  for (let o = 0; o < octaves; o += 1) {
    sum += amp * tileNoise(u, v, period, seed + o * 97);
    norm += amp;
    period *= 2;
    amp *= 0.5;
  }
  return sum / norm;
}

let cachedNoiseTex: THREE.DataTexture | null = null;

/**
 * Shared deterministic seamless 128x128 tileable FBM noise LUT:
 *   R = coarse 3-octave FBM (period 4) for overcast clouds & broad mist
 *   G = finer 3-octave FBM (period 8) for secondary drifting wisps
 *   B = medium 2-octave FBM (period 6)
 */
export function getSharedSeamlessNoiseTexture(): THREE.DataTexture {
  if (cachedNoiseTex) return cachedNoiseTex;
  const data = new Uint8Array(NOISE_SIZE * NOISE_SIZE * 4);
  for (let y = 0; y < NOISE_SIZE; y += 1) {
    const v = y / NOISE_SIZE;
    for (let x = 0; x < NOISE_SIZE; x += 1) {
      const u = x / NOISE_SIZE;
      const idx = (y * NOISE_SIZE + x) * 4;
      data[idx] = Math.round(tileFbm(u, v, 4, 3, 701) * 255);
      data[idx + 1] = Math.round(tileFbm(u, v, 8, 3, 1307) * 255);
      data[idx + 2] = Math.round(tileFbm(u, v, 6, 2, 2113) * 255);
      data[idx + 3] = 255;
    }
  }
  const tex = new THREE.DataTexture(data, NOISE_SIZE, NOISE_SIZE, THREE.RGBAFormat);
  tex.wrapS = THREE.RepeatWrapping;
  tex.wrapT = THREE.RepeatWrapping;
  tex.minFilter = THREE.LinearFilter;
  tex.magFilter = THREE.LinearFilter;
  tex.colorSpace = THREE.NoColorSpace;
  tex.generateMipmaps = false;
  tex.needsUpdate = true;
  cachedNoiseTex = tex;
  return tex;
}

/**
 * Deterministic seeded PRNG & hashing utilities for visual presentation.
 * Never uses Math.random(). Seeds derive strictly from stable IDs (tile coords,
 * unit IDs, combat/playback event IDs) so ?visualQA=1 renders identical frames.
 */

const FNV_OFFSET_BASIS = 0x811c9dc5;
const FNV_PRIME = 0x01000193;

/** Deterministic 32-bit unsigned FNV-1a hash of a string. */
export function hashString(input: string): number {
  let h = FNV_OFFSET_BASIS;
  for (let i = 0; i < input.length; i += 1) {
    h ^= input.charCodeAt(i);
    h = Math.imul(h, FNV_PRIME);
  }
  return h >>> 0;
}

/** Deterministic 32-bit unsigned hash of integer tile coordinates + optional salt. */
export function hashTile(x: number, y: number, salt = 0): number {
  let h = FNV_OFFSET_BASIS ^ ((x | 0) * 374761393);
  h = Math.imul(h, FNV_PRIME);
  h ^= (y | 0) * 668265263;
  h = Math.imul(h, FNV_PRIME);
  h ^= (salt | 0) * 2147483647;
  h = Math.imul(h, FNV_PRIME);
  h ^= h >>> 13;
  h = Math.imul(h, 1274126177);
  h ^= h >>> 16;
  return h >>> 0;
}

/** Pure Mulberry32 generator returning floats in [0, 1). */
export function createSeededRng(seed: number): () => number {
  let state = seed >>> 0;
  return () => {
    state = (state + 0x6d2b79f5) >>> 0;
    let t = Math.imul(state ^ (state >>> 15), 1 | state);
    t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t;
    return ((t ^ (t >>> 14)) >>> 0) / 4294967296;
  };
}

/** Deterministic float in [0, 1) from a string key + optional salt. */
export function seededFloat(key: string, salt = 0): number {
  const seed = hashString(salt === 0 ? key : `${key}#${salt}`);
  return createSeededRng(seed)();
}

/** Deterministic float in [min, max) from a string key + optional salt. */
export function seededRange(key: string, min: number, max: number, salt = 0): number {
  return min + seededFloat(key, salt) * (max - min);
}

/** Deterministic float in [0, 1) from tile coordinates + optional salt. */
export function seededTileFloat(x: number, y: number, salt = 0): number {
  return createSeededRng(hashTile(x, y, salt))();
}

/** Pick a deterministic element from a non-empty readonly array. */
export function pickSeeded<T>(items: readonly T[], key: string, salt = 0): T {
  const idx = hashString(salt === 0 ? key : `${key}#${salt}`) % items.length;
  return items[idx];
}

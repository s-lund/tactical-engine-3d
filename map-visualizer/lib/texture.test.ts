import assert from "node:assert/strict";
import { computeSpriteNormalRgba } from "./texture";

function rgbaAt(buf: Uint8ClampedArray, width: number, x: number, y: number): [number, number, number, number] {
  const o = (y * width + x) * 4;
  return [buf[o], buf[o + 1], buf[o + 2], buf[o + 3]];
}

// 1. Transparent background stays strictly neutral (128, 128, 255, 255).
{
  const w = 16;
  const h = 16;
  const src = new Uint8ClampedArray(w * h * 4);
  const out = computeSpriteNormalRgba(src, w, h, 1);
  for (let y = 0; y < h; y += 1) {
    for (let x = 0; x < w; x += 1) {
      assert.deepEqual(rgbaAt(out, w, x, y), [128, 128, 255, 255]);
    }
  }
}

// 2. Centered opaque disc produces OpenGL tangent normals pointing outward/upward around silhouette.
{
  const w = 32;
  const h = 32;
  const src = new Uint8ClampedArray(w * h * 4);
  for (let y = 0; y < h; y += 1) {
    for (let x = 0; x < w; x += 1) {
      const dx = x - 15.5;
      const dy = y - 15.5;
      const d = Math.hypot(dx, dy);
      if (d <= 10) {
        const o = (y * w + x) * 4;
        const bright = Math.round(110 + (1 - d / 10) * 120);
        src[o] = bright;
        src[o + 1] = bright;
        src[o + 2] = bright;
        src[o + 3] = 255;
      }
    }
  }
  const out = computeSpriteNormalRgba(src, w, h, 1);
  // Left edge of sphere -> normal points LEFT (R < 128).
  const left = rgbaAt(out, w, 7, 16);
  assert.ok(left[0] < 115, `expected left R < 115, got ${left[0]}`);
  // Right edge of sphere -> normal points RIGHT (R > 128).
  const right = rgbaAt(out, w, 24, 16);
  assert.ok(right[0] > 140, `expected right R > 140, got ${right[0]}`);
  // Top edge (smaller canvas y) -> normal points UP in OpenGL +Y (G > 128).
  const top = rgbaAt(out, w, 16, 7);
  assert.ok(top[1] > 140, `expected top G > 140, got ${top[1]}`);
  // Bottom edge (larger canvas y) -> normal points DOWN in OpenGL -Y (G < 128).
  const bottom = rgbaAt(out, w, 16, 24);
  assert.ok(bottom[1] < 115, `expected bottom G < 115, got ${bottom[1]}`);
  // Center apex -> roughly facing forward (near 128, 128, 255).
  const center = rgbaAt(out, w, 16, 16);
  assert.ok(Math.abs(center[0] - 128) <= 8);
  assert.ok(Math.abs(center[1] - 128) <= 8);
  assert.ok(center[2] > 245);
}

// 3. Multi-frame sheet isolates gradients strictly inside each frame (zero cross-seam bleed).
{
  const frames = 8;
  const fw = 16;
  const w = fw * frames;
  const h = 16;
  const src = new Uint8ClampedArray(w * h * 4);
  // Fill ONLY frame 1 completely opaque white; frame 0 & frame 2 remain transparent.
  for (let y = 0; y < h; y += 1) {
    for (let x = fw; x < fw * 2; x += 1) {
      const o = (y * w + x) * 4;
      src[o] = 200;
      src[o + 1] = 200;
      src[o + 2] = 200;
      src[o + 3] = 255;
    }
  }
  const out = computeSpriteNormalRgba(src, w, h, frames);
  // Because frame 1 is uniformly filled & clamped to [fw..2*fw-1], every interior pixel has 0 gradient!
  const seamLeft = rgbaAt(out, w, fw, 8);
  const seamRight = rgbaAt(out, w, fw * 2 - 1, 8);
  assert.deepEqual(seamLeft, [128, 128, 255, 255]);
  assert.deepEqual(seamRight, [128, 128, 255, 255]);
  // Frame 0 right edge stays strictly neutral too.
  assert.deepEqual(rgbaAt(out, w, fw - 1, 8), [128, 128, 255, 255]);
}

// 4. Deterministic across repeated calls.
{
  const w = 16;
  const h = 16;
  const src = new Uint8ClampedArray(w * h * 4);
  for (let i = 0; i < w * h; i += 1) {
    src[i * 4] = (i * 37) % 255;
    src[i * 4 + 1] = (i * 53) % 255;
    src[i * 4 + 2] = (i * 71) % 255;
    src[i * 4 + 3] = i % 3 === 0 ? 0 : 255;
  }
  const a = computeSpriteNormalRgba(src, w, h, 1);
  const b = computeSpriteNormalRgba(src, w, h, 1);
  assert.deepEqual(a, b);
}

console.log("texture sprite normal map tests passed");

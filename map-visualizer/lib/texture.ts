import * as THREE from "three";

const punchedCanvasCache = new WeakMap<object, Map<number, HTMLCanvasElement>>();
const normalCanvasCache = new WeakMap<object, Map<number, HTMLCanvasElement>>();
let fallbackNormalTexture: THREE.DataTexture | null = null;

/** Neutral flat tangent-space normal (0.5, 0.5, 1.0) for fallback / tests. */
export function getFlatNormalTexture(): THREE.DataTexture {
  if (fallbackNormalTexture) return fallbackNormalTexture;
  const tex = new THREE.DataTexture(new Uint8Array([128, 128, 255, 255]), 1, 1, THREE.RGBAFormat);
  tex.colorSpace = THREE.NoColorSpace;
  tex.magFilter = THREE.LinearFilter;
  tex.minFilter = THREE.LinearFilter;
  tex.generateMipmaps = false;
  tex.needsUpdate = true;
  fallbackNormalTexture = tex;
  return tex;
}

/**
 * Pure deterministic tangent-space normal map generator from an RGBA sprite sheet.
 *
 * Combines two complementary height signals clamped strictly within each animation
 * frame so adjacent 8-direction frames never bleed gradients across seams:
 *   1. Separable blurred alpha-silhouette bevel (gives torsos, limbs, shields,
 *      and foliage smooth 3D rounded volume).
 *   2. 3x3 smoothed perceptual luminance relief (gives armor plates, cloaks,
 *      weapons, and bark tactile painterly relief under key + torch lights).
 *
 * Output follows OpenGL tangent space (+X right, +Y up for Three.js flipY=true,
 * +Z out toward camera), packed into RGBA [0..255]. Transparent pixels stay
 * flat neutral (128, 128, 255, 255) to keep linear-filtered outlines crisp.
 */
export function computeSpriteNormalRgba(
  rgba: Uint8ClampedArray,
  width: number,
  height: number,
  frameCount = 8,
): Uint8ClampedArray {
  const total = width * height;
  const out = new Uint8ClampedArray(total * 4);
  if (width <= 0 || height <= 0) return out;

  const frames = frameCount > 1 && width % frameCount === 0 ? frameCount : 1;
  const frameW = Math.floor(width / frames);

  const alphaMask = new Float32Array(total);
  const rawLuma = new Float32Array(total);
  for (let i = 0; i < total; i += 1) {
    const o = i * 4;
    const a = rgba[o + 3] / 255;
    alphaMask[i] = a;
    rawLuma[i] =
      (rgba[o] * 0.299 + rgba[o + 1] * 0.587 + rgba[o + 2] * 0.114) / 255;
  }

  // Pass 1: 2-pass separable box blur of alpha (radius 4) per frame for rounded silhouette bevel.
  const blurRadius = Math.max(1, Math.min(4, Math.floor(Math.min(frameW, height) / 8)));
  const horizBevel = new Float32Array(total);
  const bevel = new Float32Array(total);

  for (let f = 0; f < frames; f += 1) {
    const x0 = f * frameW;
    const x1 = x0 + frameW - 1;
    for (let y = 0; y < height; y += 1) {
      const row = y * width;
      for (let x = x0; x <= x1; x += 1) {
        let sum = 0;
        let count = 0;
        const lo = Math.max(x0, x - blurRadius);
        const hi = Math.min(x1, x + blurRadius);
        for (let k = lo; k <= hi; k += 1) {
          sum += alphaMask[row + k];
          count += 1;
        }
        horizBevel[row + x] = sum / count;
      }
    }
    for (let y = 0; y < height; y += 1) {
      const loY = Math.max(0, y - blurRadius);
      const hiY = Math.min(height - 1, y + blurRadius);
      const count = hiY - loY + 1;
      for (let x = x0; x <= x1; x += 1) {
        let sum = 0;
        for (let ky = loY; ky <= hiY; ky += 1) {
          sum += horizBevel[ky * width + x];
        }
        bevel[y * width + x] = sum / count;
      }
    }
  }

  // Pass 2: 3x3 opaque-weighted luminance smoothing to eliminate single-pixel noise.
  const smoothLuma = new Float32Array(total);
  for (let f = 0; f < frames; f += 1) {
    const x0 = f * frameW;
    const x1 = x0 + frameW - 1;
    for (let y = 0; y < height; y += 1) {
      const ym = y > 0 ? y - 1 : y;
      const yp = y + 1 < height ? y + 1 : y;
      for (let x = x0; x <= x1; x += 1) {
        const idx = y * width + x;
        if (alphaMask[idx] < 0.06) continue;
        const xm = x > x0 ? x - 1 : x;
        const xp = x < x1 ? x + 1 : x;
        let sum = 0;
        let wSum = 0;
        const add = (px: number, py: number, weight: number) => {
          const j = py * width + px;
          const wa = alphaMask[j] * weight;
          if (wa > 0.001) {
            sum += rawLuma[j] * wa;
            wSum += wa;
          }
        };
        add(xm, ym, 1);
        add(x, ym, 2);
        add(xp, ym, 1);
        add(xm, y, 2);
        add(x, y, 4);
        add(xp, y, 2);
        add(xm, yp, 1);
        add(x, yp, 2);
        add(xp, yp, 1);
        smoothLuma[idx] = wSum > 0.001 ? sum / wSum : rawLuma[idx];
      }
    }
  }

  // Pass 3: Frame-clamped Sobel gradient -> unit OpenGL tangent-space normal.
  for (let f = 0; f < frames; f += 1) {
    const x0 = f * frameW;
    const x1 = x0 + frameW - 1;
    for (let y = 0; y < height; y += 1) {
      const ym = y > 0 ? y - 1 : y;
      const yp = y + 1 < height ? y + 1 : y;
      const rowM = ym * width;
      const rowC = y * width;
      const rowP = yp * width;
      for (let x = x0; x <= x1; x += 1) {
        const idx = rowC + x;
        const outOff = idx * 4;
        if (alphaMask[idx] < 0.06) {
          out[outOff] = 128;
          out[outOff + 1] = 128;
          out[outOff + 2] = 255;
          out[outOff + 3] = 255;
          continue;
        }
        const xm = x > x0 ? x - 1 : x;
        const xp = x < x1 ? x + 1 : x;

        const bTL = bevel[rowM + xm];
        const bTC = bevel[rowM + x];
        const bTR = bevel[rowM + xp];
        const bML = bevel[rowC + xm];
        const bMR = bevel[rowC + xp];
        const bBL = bevel[rowP + xm];
        const bBC = bevel[rowP + x];
        const bBR = bevel[rowP + xp];

        const gxBevel = (bTR + 2 * bMR + bBR - (bTL + 2 * bML + bBL)) * 0.25;
        const gyBevel = (bBL + 2 * bBC + bBR - (bTL + 2 * bTC + bTR)) * 0.25;

        const lCenter = smoothLuma[idx];
        const sampleL = (j: number) => (alphaMask[j] >= 0.06 ? smoothLuma[j] : lCenter);
        const lTL = sampleL(rowM + xm);
        const lTC = sampleL(rowM + x);
        const lTR = sampleL(rowM + xp);
        const lML = sampleL(rowC + xm);
        const lMR = sampleL(rowC + xp);
        const lBL = sampleL(rowP + xm);
        const lBC = sampleL(rowP + x);
        const lBR = sampleL(rowP + xp);

        const gxLuma = Math.max(
          -0.48,
          Math.min(0.48, (lTR + 2 * lMR + lBR - (lTL + 2 * lML + lBL)) * 0.25),
        );
        const gyLuma = Math.max(
          -0.48,
          Math.min(0.48, (lBL + 2 * lBC + lBR - (lTL + 2 * lTC + lTR)) * 0.25),
        );

        // OpenGL tangent space (+X right, +Y up under flipY=true):
        // Height increasing to +X (right) tilts normal to -X (left);
        // Height increasing to +canvasY (down) tilts normal to +Y (up).
        const nx = -(gxBevel * 1.45 + gxLuma * 0.85);
        const ny = gyBevel * 1.45 + gyLuma * 0.85;
        const nz = 1.0;
        const invLen = 1 / Math.hypot(nx, ny, nz);

        out[outOff] = Math.max(0, Math.min(255, Math.round((nx * invLen * 0.5 + 0.5) * 255)));
        out[outOff + 1] = Math.max(0, Math.min(255, Math.round((ny * invLen * 0.5 + 0.5) * 255)));
        out[outOff + 2] = Math.max(0, Math.min(255, Math.round((nz * invLen * 0.5 + 0.5) * 255)));
        out[outOff + 3] = 255;
      }
    }
  }

  return out;
}

/**
 * Derive and cache a tangent-space normal map CanvasTexture from a punched
 * sprite sheet texture. Cached per source canvas so duplicate units reuse
 * the exact same normal pixels with zero runtime stall.
 */
export function generateSpriteNormalMap(
  punchedTexture: THREE.Texture,
  frameCount = 8,
): THREE.Texture {
  const image = punchedTexture.image as
    | HTMLImageElement
    | HTMLCanvasElement
    | ImageBitmap
    | undefined;
  if (!image || typeof document === "undefined") {
    return getFlatNormalTexture().clone();
  }

  let byFrames = normalCanvasCache.get(image);
  let cachedCanvas = byFrames?.get(frameCount);

  if (!cachedCanvas) {
    const width =
      "naturalWidth" in image
        ? image.naturalWidth || image.width
        : image.width;
    const height =
      "naturalHeight" in image
        ? image.naturalHeight || image.height
        : image.height;
    if (width <= 0 || height <= 0) {
      return getFlatNormalTexture().clone();
    }

    const srcCanvas =
      image instanceof HTMLCanvasElement ? image : document.createElement("canvas");
    if (!(image instanceof HTMLCanvasElement)) {
      srcCanvas.width = width;
      srcCanvas.height = height;
      const srcCtx = srcCanvas.getContext("2d");
      if (!srcCtx) return getFlatNormalTexture().clone();
      srcCtx.drawImage(image as CanvasImageSource, 0, 0);
    }

    const srcCtx = srcCanvas.getContext("2d");
    if (!srcCtx) return getFlatNormalTexture().clone();
    const srcFrame = srcCtx.getImageData(0, 0, width, height);
    const normalData = computeSpriteNormalRgba(srcFrame.data, width, height, frameCount);

    const outCanvas = document.createElement("canvas");
    outCanvas.width = width;
    outCanvas.height = height;
    const outCtx = outCanvas.getContext("2d");
    if (!outCtx) return getFlatNormalTexture().clone();
    const outImg = outCtx.createImageData(width, height);
    outImg.data.set(normalData);
    outCtx.putImageData(outImg, 0, 0);

    if (!byFrames) {
      byFrames = new Map();
      normalCanvasCache.set(image, byFrames);
    }
    byFrames.set(frameCount, outCanvas);
    cachedCanvas = outCanvas;
  }

  const tex = new THREE.CanvasTexture(cachedCanvas);
  tex.colorSpace = THREE.NoColorSpace;
  tex.wrapS = THREE.ClampToEdgeWrapping;
  tex.wrapT = THREE.ClampToEdgeWrapping;
  tex.magFilter = THREE.LinearFilter;
  tex.minFilter = THREE.LinearFilter;
  tex.generateMipmaps = false;
  tex.needsUpdate = true;
  return tex;
}

/**
 * Remove only the sheet *background* by flood-filling near-black pixels
 * connected to the image edges. Interior dark robe/hair pixels stay opaque.
 *
 * Naive "every dark pixel → alpha 0" punches holes through dark clothing.
 */
export function punchBlackToAlpha(
  texture: THREE.Texture,
  threshold = 16,
): THREE.Texture {
  const image = texture.image as
    | HTMLImageElement
    | HTMLCanvasElement
    | ImageBitmap
    | undefined;
  if (!image) return texture;

  let byThreshold = punchedCanvasCache.get(image);
  const cachedCanvas = byThreshold?.get(threshold);
  if (cachedCanvas) {
    const punched = texture.clone();
    punched.image = cachedCanvas;
    punched.colorSpace = THREE.SRGBColorSpace;
    punched.magFilter = THREE.LinearFilter;
    punched.minFilter = THREE.LinearFilter;
    punched.generateMipmaps = false;
    punched.needsUpdate = true;
    return punched;
  }

  const width =
    "naturalWidth" in image
      ? image.naturalWidth || image.width
      : image.width;
  const height =
    "naturalHeight" in image
      ? image.naturalHeight || image.height
      : image.height;

  const canvas = document.createElement("canvas");
  canvas.width = width;
  canvas.height = height;
  const ctx = canvas.getContext("2d");
  if (!ctx) return texture;

  ctx.drawImage(image as CanvasImageSource, 0, 0);
  const frame = ctx.getImageData(0, 0, width, height);
  const { data } = frame;

  const isKeyable = (index: number): boolean =>
    data[index] <= threshold &&
    data[index + 1] <= threshold &&
    data[index + 2] <= threshold &&
    data[index + 3] > 0;

  const visited = new Uint8Array(width * height);
  const queue = new Int32Array(width * height);
  let head = 0;
  let tail = 0;

  const enqueue = (x: number, y: number) => {
    const pixel = y * width + x;
    if (visited[pixel]) return;
    const index = pixel * 4;
    if (!isKeyable(index)) return;
    visited[pixel] = 1;
    queue[tail++] = pixel;
  };

  for (let x = 0; x < width; x += 1) {
    enqueue(x, 0);
    enqueue(x, height - 1);
  }
  for (let y = 0; y < height; y += 1) {
    enqueue(0, y);
    enqueue(width - 1, y);
  }

  while (head < tail) {
    const pixel = queue[head++];
    const x = pixel % width;
    const y = (pixel / width) | 0;

    const index = pixel * 4;
    data[index + 3] = 0;

    if (x > 0) enqueue(x - 1, y);
    if (x + 1 < width) enqueue(x + 1, y);
    if (y > 0) enqueue(x, y - 1);
    if (y + 1 < height) enqueue(x, y + 1);
  }

  ctx.putImageData(frame, 0, 0);

  if (!byThreshold) {
    byThreshold = new Map();
    punchedCanvasCache.set(image, byThreshold);
  }
  byThreshold.set(threshold, canvas);

  const punched = texture.clone();
  punched.image = canvas;
  punched.colorSpace = THREE.SRGBColorSpace;
  punched.magFilter = THREE.LinearFilter;
  punched.minFilter = THREE.LinearFilter;
  punched.generateMipmaps = false;
  punched.needsUpdate = true;
  return punched;
}

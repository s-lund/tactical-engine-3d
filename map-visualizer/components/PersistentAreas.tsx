"use client";

import { useFrame, useLoader } from "@react-three/fiber";
import { AREA_TEXTURES } from "@/lib/generated-assets";
import { Suspense, useLayoutEffect, useMemo, useRef } from "react";
import * as THREE from "three";
import { CatmullRomCurve3, Vector3, type Group, type Mesh, type ShaderMaterial } from "three";

import { gridToWorld, TILE_SIZE } from "@/lib/gridCoords";
import { LOOK } from "@/lib/look.config";
import type { AreaEffect } from "@/lib/types";
import { getVisualTime } from "@/lib/visualClock";

/** Create a linear HDR color that triggers BloomEffect (> threshold 0.9) cleanly. */
function hdrColor(hex: string, gain: number): THREE.Color {
  return new THREE.Color(hex).multiplyScalar(gain);
}

const worldAreaVertex = /* glsl */ `
varying vec3 vWorldPos;
varying vec2 vUv;
void main() {
  vUv = uv;
  vec4 wp = modelMatrix * vec4(position, 1.0);
  vWorldPos = wp.xyz;
  gl_Position = projectionMatrix * viewMatrix * wp;
}
`;

const sharedAreaNoise = /* glsl */ `
float aHash(vec2 p) {
  vec3 p3 = fract(vec3(p.xyx) * 0.1031);
  p3 += dot(p3, p3.yzx + 33.33);
  return fract((p3.x + p3.y) * p3.z);
}
float aNoise(vec2 p) {
  vec2 i = floor(p);
  vec2 f = fract(p);
  f = f * f * (3.0 - 2.0 * f);
  return mix(
    mix(aHash(i), aHash(i + vec2(1.0, 0.0)), f.x),
    mix(aHash(i + vec2(0.0, 1.0)), aHash(i + vec2(1.0, 1.0)), f.x),
    f.y
  );
}
float aFbm(vec2 p) {
  float s = 0.0;
  float a = 0.5;
  for (int i = 0; i < 4; i++) {
    s += a * aNoise(p);
    p = p * 2.04 + vec2(13.7, 29.3);
    a *= 0.5;
  }
  return s;
}
`;

/**
 * Continuous organic Fog Cloud shader: zero per-tile seams, heavily sculpted
 * multi-lobe billowing perimeter with soft directional top-left crest shading.
 */
const organicFogFragment = /* glsl */ `
varying vec3 vWorldPos;
varying vec2 vUv;
uniform float uTime;
uniform vec2 uMapSize;
uniform float uTileSize;
uniform vec2 uBoxMin;
uniform vec2 uBoxSpan;
uniform vec2 uCenterTile;
uniform vec2 uRadii;
uniform float uLayer;
uniform sampler2D uOccTex;
${sharedAreaNoise}
void main() {
  vec2 tileCoord = vWorldPos.xz / uTileSize + 0.5 * uMapSize;
  vec2 drift1 = tileCoord * 0.72 + vec2(uTime * 0.055, uTime * 0.028) + vec2(uLayer * 5.3, uLayer * 2.9);
  vec2 drift2 = tileCoord * 1.55 - vec2(uTime * 0.038, -uTime * 0.044) + vec2(uLayer * 3.1, -uLayer * 4.7);
  float lobe = aFbm(drift1);
  float puff = aFbm(drift2);
  float fine = aNoise(tileCoord * 3.1 + vec2(-uTime * 0.06, uTime * 0.05));

  // Strong multi-lobe domain warp + angular puff undulation breaks any uniform oval silhouette.
  vec2 fromC = tileCoord - uCenterTile;
  float ang = atan(fromC.y, fromC.x);
  float puffEdge = 0.14 * sin(ang * 5.0 + uLayer * 1.7 + uTime * 0.12)
                 + 0.10 * cos(ang * 8.0 - uLayer * 2.4);
  vec2 warp = vec2(lobe - 0.5, puff - 0.5) * 1.15;
  vec2 warpedTile = tileCoord + warp;

  vec2 occUv = (warpedTile - uBoxMin + vec2(1.0)) / (uBoxSpan + vec2(2.0));
  float occ = texture2D(uOccTex, clamp(occUv, vec2(0.0), vec2(1.0))).r;

  vec2 rel = (warpedTile - uCenterTile) / max(uRadii * (1.02 + puffEdge), vec2(0.8));
  float rad = length(rel);
  float radialMask = 1.0 - smoothstep(0.52, 1.14, rad);

  float occMask = smoothstep(0.14, 0.68, occ);
  float shape = radialMask * mix(occMask, 1.0, 0.28) * smoothstep(0.04, 0.38, occ);

  // Sculpt rolling density pockets & wispy outer tendrils so the fog reads airy & billowing, not solid cotton.
  float billow = lobe * 0.52 + puff * 0.34 + fine * 0.14;
  float cloudDensity = shape * smoothstep(0.24, 0.78, billow + shape * 0.34);
  if (cloudDensity < 0.015) discard;

  // Directional billow shading (warm-silver lit tops, cool damp slate crevices).
  float crest = aFbm(drift1 + vec2(-0.22, -0.22)) - lobe;
  float lit = clamp(0.32 + puff * 0.48 + crest * 1.65 + uLayer * 0.14, 0.0, 1.0);
  vec3 shadowCol = vec3(0.24, 0.28, 0.31);
  vec3 crestCol = vec3(0.72, 0.75, 0.73);
  vec3 col = mix(shadowCol, crestCol, smoothstep(0.14, 0.88, lit));

  float alpha = clamp(cloudDensity * mix(0.58, 0.42, uLayer), 0.0, 0.78);
  gl_FragColor = vec4(col, alpha);
}
`;

/**
 * Continuous circular Spirit Guardians aura: true concentric glowing sacred
 * rings + subtle rotating ethereal energy ripples around the caster (zero square corners).
 */
const organicSpiritFragment = /* glsl */ `
varying vec3 vWorldPos;
varying vec2 vUv;
uniform float uTime;
uniform vec2 uMapSize;
uniform float uTileSize;
uniform vec2 uBoxMin;
uniform vec2 uBoxSpan;
uniform vec2 uOriginTile;
uniform float uRadius;
uniform vec3 uColor;
uniform sampler2D uOccTex;
${sharedAreaNoise}
void main() {
  vec2 tileCoord = vWorldPos.xz / uTileSize + 0.5 * uMapSize;
  vec2 d = tileCoord - uOriginTile;
  float dist = length(d);
  float angle = atan(d.y, d.x);

  float swirl = aFbm(tileCoord * 1.15 + vec2(cos(uTime * 0.35) * 0.6, sin(uTime * 0.35) * 0.6));
  float ripple = sin(angle * 7.0 - uTime * 1.35) * 0.022 + (swirl - 0.5) * 0.07;
  float r = dist / max(1.0, uRadius) + ripple;

  // Softly respect room/wall clipping via occupancy texture without creating hard square corners.
  vec2 occUv = (tileCoord - uBoxMin + vec2(1.0)) / (uBoxSpan + vec2(2.0));
  float occ = texture2D(uOccTex, clamp(occUv, vec2(0.0), vec2(1.0))).r;
  float wallClip = smoothstep(0.05, 0.45, occ);

  // Soft interior radiant glow fading organically outward.
  float interior = (1.0 - smoothstep(0.25, 1.02, r)) * (0.09 + 0.09 * swirl);

  // Primary outer circular sacred ring with delicate organic shimmer.
  float outerRing = exp(-pow((r - 0.94) / 0.048, 2.0)) * (0.68 + 0.28 * sin(angle * 5.0 + uTime * 1.8));
  float outerHalo = exp(-pow((r - 0.94) / 0.14, 2.0)) * 0.22;

  // Secondary inner dashed arcane/sacred circle rotating slowly.
  float dash = smoothstep(0.15, 0.45, sin(angle * 16.0 - uTime * 0.8));
  float innerRing = exp(-pow((r - 0.60) / 0.025, 2.0)) * (0.20 + 0.28 * dash);

  // Ethereal outward wisps swirling inside the circle.
  float wispAngle = sin(angle * 4.0 + dist * 2.4 - uTime * 1.6) * 0.5 + 0.5;
  float wisps = smoothstep(0.65, 0.95, wispAngle * swirl) * smoothstep(0.18, 0.45, r) * (1.0 - smoothstep(0.82, 1.0, r)) * 0.24;

  float alpha = (interior + outerRing + outerHalo + innerRing + wisps) * wallClip;
  if (alpha < 0.008) discard;

  vec3 col = uColor * (1.0 + outerRing * 0.95 + wisps * 0.65);
  gl_FragColor = vec4(col, clamp(alpha, 0.0, 0.92));
}
`;

/**
 * Continuous rounded, wind-swept irregular Sleet Storm squall: ragged frost-encrusted
 * perimeter melting naturally into the mud + diagonal blowing sleet streaks (zero box corners).
 */
const organicSleetFragment = /* glsl */ `
varying vec3 vWorldPos;
varying vec2 vUv;
uniform float uTime;
uniform vec2 uMapSize;
uniform float uTileSize;
uniform vec2 uBoxMin;
uniform vec2 uBoxSpan;
uniform vec2 uCenterTile;
uniform vec2 uRadii;
uniform vec3 uColor;
uniform sampler2D uOccTex;
${sharedAreaNoise}
void main() {
  vec2 tileCoord = vWorldPos.xz / uTileSize + 0.5 * uMapSize;
  float frostMacro = aFbm(tileCoord * 0.85 + vec2(3.1, 7.4));
  float frostFine = aFbm(tileCoord * 2.4 - vec2(uTime * 0.09, -uTime * 0.06));
  float crystals = aNoise(tileCoord * 7.5 + vec2(11.2, 4.8));

  // Wind-driven diagonal sleet streaks sweeping continuously across the storm.
  vec2 windCoord = vec2(
    tileCoord.x * 2.6 + tileCoord.y * 1.3 + uTime * 0.95,
    tileCoord.y * 0.85 - tileCoord.x * 0.4 - uTime * 0.55
  );
  float streak = aNoise(windCoord) * 0.65 + aNoise(windCoord * 2.1 + vec2(4.2, 9.1)) * 0.35;

  // Domain-warped circular envelope creates organic ragged icy tendrils & slush borders.
  vec2 edgeWarp = vec2(frostMacro - 0.5, frostFine - 0.5) * 0.92;
  vec2 warpedTile = tileCoord + edgeWarp;

  vec2 occUv = (warpedTile - uBoxMin + vec2(1.0)) / (uBoxSpan + vec2(2.0));
  float occ = texture2D(uOccTex, clamp(occUv, vec2(0.0), vec2(1.0))).r;

  vec2 rel = (warpedTile - uCenterTile) / max(uRadii * 1.05, vec2(0.8));
  float rad = length(rel);
  float radialMask = 1.0 - smoothstep(0.58, 1.08, rad);
  float occMask = smoothstep(0.12, 0.62, occ);
  float mask = radialMask * occMask;

  // Ragged slush/frost breakup at the outer fringe.
  float ragged = mask * smoothstep(0.18, 0.72, frostMacro * 0.52 + frostFine * 0.36 + mask * 0.45);
  if (ragged < 0.015) discard;

  float rimFrost = smoothstep(0.12, 0.42, ragged) * (1.0 - smoothstep(0.42, 0.85, ragged));
  float glint = smoothstep(0.78, 0.96, crystals * frostFine) * ragged;
  float sleetBand = smoothstep(0.60, 0.92, streak) * ragged;

  vec3 iceDeep = uColor * 0.58;
  vec3 iceBright = mix(uColor * 1.35, vec3(0.92, 0.95, 0.98), 0.35);
  vec3 col = mix(iceDeep, iceBright, clamp(frostFine * 0.55 + sleetBand * 0.55 + glint * 0.8 + rimFrost * 0.25, 0.0, 1.0));

  float alpha = clamp(ragged * (0.28 + 0.28 * frostFine) + sleetBand * 0.20 + glint * 0.35, 0.0, 0.78);
  gl_FragColor = vec4(col, alpha);
}
`;

interface AreaFieldLayout {
  centerWorld: [number, number, number];
  planeW: number;
  planeH: number;
  boxMin: THREE.Vector2;
  boxSpan: THREE.Vector2;
  centerTile: THREE.Vector2;
  radii: THREE.Vector2;
  occTex: THREE.DataTexture;
}

function useAreaFieldLayout(area: AreaEffect, width: number, height: number): AreaFieldLayout {
  const layout = useMemo(() => {
    const pad = 1.4;
    let minX = Infinity;
    let maxX = -Infinity;
    let minY = Infinity;
    let maxY = -Infinity;
    for (const t of area.tiles) {
      if (t.x < minX) minX = t.x;
      if (t.x > maxX) maxX = t.x;
      if (t.y < minY) minY = t.y;
      if (t.y > maxY) maxY = t.y;
    }
    if (!Number.isFinite(minX)) {
      minX = area.origin.x;
      maxX = area.origin.x;
      minY = area.origin.y;
      maxY = area.origin.y;
    }
    const spanTilesX = maxX - minX + 1;
    const spanTilesY = maxY - minY + 1;
    const centerTileX = (minX + maxX) * 0.5 + 0.5;
    const centerTileY = (minY + maxY) * 0.5 + 0.5;
    const [cx, , cz] = gridToWorld((minX + maxX) * 0.5, (minY + maxY) * 0.5, width, height);

    // Padded (spanTilesX + 2) x (spanTilesY + 2) bilinear occupancy DataTexture.
    const tw = spanTilesX + 2;
    const th = spanTilesY + 2;
    const data = new Uint8Array(tw * th * 4);
    for (const t of area.tiles) {
      const ix = t.x - minX + 1;
      const iy = t.y - minY + 1;
      if (ix >= 0 && iy >= 0 && ix < tw && iy < th) {
        const idx = (iy * tw + ix) * 4;
        data[idx] = 255;
        data[idx + 1] = 255;
        data[idx + 2] = 255;
        data[idx + 3] = 255;
      }
    }
    const occTex = new THREE.DataTexture(data, tw, th, THREE.RGBAFormat);
    occTex.minFilter = THREE.LinearFilter;
    occTex.magFilter = THREE.LinearFilter;
    occTex.wrapS = THREE.ClampToEdgeWrapping;
    occTex.wrapT = THREE.ClampToEdgeWrapping;
    occTex.generateMipmaps = false;
    occTex.needsUpdate = true;

    return {
      centerWorld: [cx, 0, cz] as [number, number, number],
      planeW: (spanTilesX + pad * 2) * TILE_SIZE,
      planeH: (spanTilesY + pad * 2) * TILE_SIZE,
      boxMin: new THREE.Vector2(minX, minY),
      boxSpan: new THREE.Vector2(spanTilesX, spanTilesY),
      centerTile: new THREE.Vector2(centerTileX, centerTileY),
      radii: new THREE.Vector2(Math.max(1.0, spanTilesX * 0.5), Math.max(1.0, spanTilesY * 0.5)),
      occTex,
    };
  }, [area.tiles, area.origin.x, area.origin.y, width, height]);

  useLayoutEffect(() => {
    return () => {
      layout.occTex.dispose();
    };
  }, [layout]);

  return layout;
}

function FogCloudArea({
  area,
  width,
  height,
}: {
  area: AreaEffect;
  width: number;
  height: number;
}) {
  const layout = useAreaFieldLayout(area, width, height);
  const lowMat = useRef<ShaderMaterial>(null);
  const hiMat = useRef<ShaderMaterial>(null);

  const makeUniforms = (layer: number) => ({
    uTime: { value: 1.0 },
    uMapSize: { value: new THREE.Vector2(width, height) },
    uTileSize: { value: TILE_SIZE },
    uBoxMin: { value: layout.boxMin },
    uBoxSpan: { value: layout.boxSpan },
    uCenterTile: { value: layout.centerTile },
    uRadii: { value: layout.radii },
    uLayer: { value: layer },
    uOccTex: { value: layout.occTex },
  });

  const lowUniforms = useMemo(() => makeUniforms(0), [layout, width, height]); // eslint-disable-line react-hooks/exhaustive-deps
  const hiUniforms = useMemo(() => makeUniforms(1), [layout, width, height]); // eslint-disable-line react-hooks/exhaustive-deps

  useFrame(({ clock }) => {
    const t = getVisualTime(clock.elapsedTime);
    if (lowMat.current) lowMat.current.uniforms.uTime.value = t;
    if (hiMat.current) hiMat.current.uniforms.uTime.value = t;
  });

  return (
    <group position={layout.centerWorld}>
      <mesh position={[0, 0.24, 0]} rotation={[-Math.PI / 2, 0, 0]} renderOrder={78}>
        <planeGeometry args={[layout.planeW, layout.planeH]} />
        <shaderMaterial
          ref={lowMat}
          uniforms={lowUniforms}
          vertexShader={worldAreaVertex}
          fragmentShader={organicFogFragment}
          transparent
          depthWrite={false}
        />
      </mesh>
      <mesh position={[0, 0.46, 0]} rotation={[-Math.PI / 2, 0, 0]} renderOrder={80}>
        <planeGeometry args={[layout.planeW, layout.planeH]} />
        <shaderMaterial
          ref={hiMat}
          uniforms={hiUniforms}
          vertexShader={worldAreaVertex}
          fragmentShader={organicFogFragment}
          transparent
          depthWrite={false}
        />
      </mesh>
    </group>
  );
}

function SpiritGuardiansArea({
  area,
  width,
  height,
}: {
  area: AreaEffect;
  width: number;
  height: number;
}) {
  const layout = useAreaFieldLayout(area, width, height);
  const ringRef = useRef<Group>(null);
  const matRef = useRef<ShaderMaterial>(null);
  const necrotic = String(area.meta?.damage_type ?? "radiant") === "necrotic";
  const baseHex = necrotic ? LOOK.damageType.necrotic : LOOK.damageType.radiant;
  const wispCol = useMemo(() => hdrColor(baseHex, 2.2), [baseHex]);

  const radiusTiles = Math.max(1.35, Math.max(layout.radii.x, layout.radii.y) * 1.02);
  const [ox, , oz] = gridToWorld(area.origin.x, area.origin.y, width, height);

  const uniforms = useMemo(
    () => ({
      uTime: { value: 1.0 },
      uMapSize: { value: new THREE.Vector2(width, height) },
      uTileSize: { value: TILE_SIZE },
      uBoxMin: { value: layout.boxMin },
      uBoxSpan: { value: layout.boxSpan },
      uOriginTile: { value: new THREE.Vector2(area.origin.x + 0.5, area.origin.y + 0.5) },
      uRadius: { value: radiusTiles },
      uColor: { value: new THREE.Color(baseHex) },
      uOccTex: { value: layout.occTex },
    }),
    [layout, width, height, area.origin.x, area.origin.y, radiusTiles, baseHex],
  );

  useFrame(({ clock }) => {
    const t = getVisualTime(clock.elapsedTime);
    if (matRef.current) matRef.current.uniforms.uTime.value = t;
    if (ringRef.current) ringRef.current.rotation.y = t * 1.25;
  });

  const orbitR = (radiusTiles - 0.12) * TILE_SIZE;
  return (
    <group>
      <mesh
        position={[layout.centerWorld[0], 0.055, layout.centerWorld[2]]}
        rotation={[-Math.PI / 2, 0, 0]}
        renderOrder={18}
      >
        <planeGeometry args={[layout.planeW, layout.planeH]} />
        <shaderMaterial
          ref={matRef}
          uniforms={uniforms}
          vertexShader={worldAreaVertex}
          fragmentShader={organicSpiritFragment}
          transparent
          depthWrite={false}
          toneMapped={false}
        />
      </mesh>
      <group ref={ringRef} position={[ox, 0.7, oz]}>
        {[0, 1, 2, 3, 4, 5].map((idx) => {
          const angle = (idx * Math.PI) / 3;
          return (
            <mesh
              key={idx}
              position={[
                Math.cos(angle) * orbitR,
                Math.sin(idx * 1.7) * 0.22,
                Math.sin(angle) * orbitR,
              ]}
            >
              <octahedronGeometry args={[0.12, 0]} />
              <meshBasicMaterial color={wispCol} transparent opacity={0.92} toneMapped={false} />
            </mesh>
          );
        })}
      </group>
    </group>
  );
}

function SleetStormArea({
  area,
  width,
  height,
}: {
  area: AreaEffect;
  width: number;
  height: number;
}) {
  const layout = useAreaFieldLayout(area, width, height);
  const matRef = useRef<ShaderMaterial>(null);
  const flakesRef = useRef<Group>(null);
  const shardCol = useMemo(() => hdrColor(LOOK.damageType.cold, 1.7), []);

  const uniforms = useMemo(
    () => ({
      uTime: { value: 1.0 },
      uMapSize: { value: new THREE.Vector2(width, height) },
      uTileSize: { value: TILE_SIZE },
      uBoxMin: { value: layout.boxMin },
      uBoxSpan: { value: layout.boxSpan },
      uCenterTile: { value: layout.centerTile },
      uRadii: { value: layout.radii },
      uColor: { value: new THREE.Color(LOOK.damageType.cold) },
      uOccTex: { value: layout.occTex },
    }),
    [layout, width, height],
  );

  // Deterministic scattered flakes distributed organically inside the rounded storm ellipse.
  const flakes = useMemo(() => {
    const list: { x: number; z: number; phase: number; size: number }[] = [];
    const rx = layout.radii.x * TILE_SIZE * 0.88;
    const rz = layout.radii.y * TILE_SIZE * 0.88;
    for (let i = 0; i < 16; i += 1) {
      const a = i * 2.39996 + 0.5;
      const dist = Math.sqrt((i + 0.5) / 16);
      list.push({
        x: Math.cos(a) * dist * rx,
        z: Math.sin(a) * dist * rz,
        phase: (i * 0.37) % 1,
        size: 0.048 + (i % 3) * 0.015,
      });
    }
    return list;
  }, [layout.radii.x, layout.radii.y]);

  useFrame(({ clock }) => {
    const t = getVisualTime(clock.elapsedTime);
    if (matRef.current) matRef.current.uniforms.uTime.value = t;
    if (flakesRef.current) {
      flakesRef.current.children.forEach((child, idx) => {
        const f = flakes[idx];
        if (!f) return;
        const cycle = (t * 0.85 + f.phase) % 1;
        child.position.set(f.x + (cycle - 0.5) * 0.35, 0.95 - cycle * 0.88, f.z + (cycle - 0.5) * 0.2);
      });
    }
  });

  return (
    <group position={layout.centerWorld}>
      <mesh position={[0, 0.05, 0]} rotation={[-Math.PI / 2, 0, 0]} renderOrder={19}>
        <planeGeometry args={[layout.planeW, layout.planeH]} />
        <shaderMaterial
          ref={matRef}
          uniforms={uniforms}
          vertexShader={worldAreaVertex}
          fragmentShader={organicSleetFragment}
          transparent
          depthWrite={false}
          toneMapped={false}
        />
      </mesh>
      <group ref={flakesRef}>
        {flakes.map((f, i) => (
          <mesh key={i} position={[f.x, 0.45, f.z]}>
            <octahedronGeometry args={[f.size, 0]} />
            <meshBasicMaterial color={shardCol} transparent opacity={0.82} toneMapped={false} />
          </mesh>
        ))}
      </group>
    </group>
  );
}

const cloudVertex = `varying vec2 vUv; void main(){vUv=uv;gl_Position=projectionMatrix*modelViewMatrix*vec4(position,1.0);}`;

function Vines({ x, y }: { x: number; y: number }) {
  const curve = useMemo(
    () =>
      new CatmullRomCurve3(
        Array.from(
          { length: 7 },
          (_, i) => new Vector3(-0.75 + i * 0.25, 0.025, Math.sin(i * 1.6 + x + y) * 0.22),
        ),
      ),
    [x, y],
  );
  return (
    <group>
      {[0, Math.PI / 2].map((angle) => (
        <group key={angle} rotation={[0, angle, 0]}>
          <mesh>
            <tubeGeometry args={[curve, 18, 0.035, 5, false]} />
            <meshStandardMaterial color="#3c4926" roughness={0.9} />
          </mesh>
          {[-0.4, 0, 0.4].map((offset, index) => (
            <mesh
              key={offset}
              position={[offset, 0.055, Math.sin(index + x + y) * 0.2]}
              rotation={[-Math.PI / 2, 0, index * 0.9]}
              scale={[1.5, 0.65, 1]}
            >
              <circleGeometry args={[0.13, 5]} />
              <meshStandardMaterial color="#5c6937" roughness={0.85} />
            </mesh>
          ))}
        </group>
      ))}
    </group>
  );
}

export function WebStrands({ burning }: { burning: boolean }) {
  const strandCol = useMemo(
    () => (burning ? hdrColor(LOOK.palette.torch, 2.0) : new THREE.Color("#b8c0c4")),
    [burning],
  );
  const ringCol = useMemo(
    () => (burning ? hdrColor(LOOK.palette.ember, 2.2) : new THREE.Color("#9fa8ae")),
    [burning],
  );
  return (
    <group>
      {[0, Math.PI / 4, Math.PI / 2, (3 * Math.PI) / 4].map((angle) => (
        <mesh key={angle} rotation={[-Math.PI / 2, 0, angle]}>
          <planeGeometry args={[1.5, 0.018]} />
          <meshBasicMaterial
            color={strandCol}
            transparent
            opacity={burning ? 0.9 : 0.62}
            depthWrite={false}
            toneMapped={false}
          />
        </mesh>
      ))}
      {[0.23, 0.46, 0.69].map((radius) => (
        <mesh key={radius} rotation={[-Math.PI / 2, 0, 0]}>
          <ringGeometry args={[radius, radius + 0.012, 8]} />
          <meshBasicMaterial
            color={ringCol}
            transparent
            opacity={burning ? 0.88 : 0.56}
            depthWrite={false}
            toneMapped={false}
          />
        </mesh>
      ))}
    </group>
  );
}

function SilenceTile() {
  const ringCol = useMemo(() => hdrColor(LOOK.damageType.psychic, 1.35), []);
  return (
    <group>
      <mesh rotation={[-Math.PI / 2, 0, 0]}>
        <circleGeometry args={[0.68, 18]} />
        <meshBasicMaterial color="#3c2857" transparent opacity={0.14} depthWrite={false} />
      </mesh>
      <mesh rotation={[-Math.PI / 2, 0, 0]} position={[0, 0.005, 0]}>
        <ringGeometry args={[0.42, 0.48, 16]} />
        <meshBasicMaterial color={ringCol} transparent opacity={0.45} depthWrite={false} toneMapped={false} />
      </mesh>
    </group>
  );
}

function SpikeTile({ x, y }: { x: number; y: number }) {
  const spikes = useMemo(
    () =>
      [
        [-0.38, -0.32],
        [0.32, -0.36],
        [0.02, 0.04],
        [-0.3, 0.34],
        [0.36, 0.28],
      ].map(([sx, sz], i) => ({
        x: sx + (((x * 7 + y * 13 + i * 5) % 5) - 2) * 0.04,
        z: sz + (((x * 11 + y * 3 + i * 7) % 5) - 2) * 0.04,
        h: 0.22 + ((x + y + i) % 3) * 0.06,
      })),
    [x, y],
  );
  return (
    <group>
      <mesh rotation={[-Math.PI / 2, 0, 0]}>
        <circleGeometry args={[0.68, 14]} />
        <meshBasicMaterial color="#2f1c0c" transparent opacity={0.25} depthWrite={false} />
      </mesh>
      {spikes.map((s, i) => (
        <mesh key={i} position={[s.x, s.h / 2, s.z]}>
          <coneGeometry args={[0.075, s.h, 5]} />
          <meshStandardMaterial color={i % 2 === 0 ? "#5a3d1c" : "#4a5b26"} roughness={0.9} />
        </mesh>
      ))}
    </group>
  );
}

function FlamingSphereOrb({ position }: { position: [number, number, number] }) {
  const outerRef = useRef<Mesh>(null);
  const outerCol = useMemo(() => hdrColor(LOOK.palette.torch, 2.2), []);
  const coreCol = useMemo(() => hdrColor(LOOK.damageType.radiant, 2.8), []);
  const glowCol = useMemo(() => hdrColor(LOOK.palette.ember, 1.5), []);
  useFrame(({ clock }) => {
    if (outerRef.current) {
      const t = getVisualTime(clock.elapsedTime);
      const s = 1 + Math.sin(t * 5.2) * 0.07;
      outerRef.current.scale.set(s, s, s);
      outerRef.current.rotation.y = t * 1.4;
    }
  });
  return (
    <group position={[position[0], 0.58, position[2]]}>
      <mesh ref={outerRef}>
        <sphereGeometry args={[0.46, 16, 12]} />
        <meshBasicMaterial color={outerCol} transparent opacity={0.82} toneMapped={false} />
      </mesh>
      <mesh>
        <sphereGeometry args={[0.29, 14, 10]} />
        <meshBasicMaterial color={coreCol} toneMapped={false} />
      </mesh>
      <mesh position={[0, -0.52, 0]} rotation={[-Math.PI / 2, 0, 0]}>
        <circleGeometry args={[0.68, 18]} />
        <meshBasicMaterial color={glowCol} transparent opacity={0.32} depthWrite={false} toneMapped={false} />
      </mesh>
    </group>
  );
}

function GustTile() {
  const streakCol = useMemo(() => hdrColor(LOOK.damageType.thunder, 1.25), []);
  return (
    <group>
      <mesh rotation={[-Math.PI / 2, 0, 0]}>
        <circleGeometry args={[0.66, 16]} />
        <meshBasicMaterial color={LOOK.damageType.thunder} transparent opacity={0.1} depthWrite={false} />
      </mesh>
      {[-0.35, 0, 0.35].map((z) => (
        <mesh key={z} position={[0, 0.08, z]} rotation={[-Math.PI / 2, 0, 0]}>
          <planeGeometry args={[1.1, 0.04]} />
          <meshBasicMaterial color={streakCol} transparent opacity={0.5} depthWrite={false} toneMapped={false} />
        </mesh>
      ))}
    </group>
  );
}

function MoonbeamTile() {
  const beamCol = useMemo(() => hdrColor(LOOK.damageType.cold, 1.9), []);
  const discCol = useMemo(() => hdrColor(LOOK.damageType.cold, 1.35), []);
  return (
    <group>
      <mesh rotation={[-Math.PI / 2, 0, 0]}>
        <circleGeometry args={[0.68, 20]} />
        <meshBasicMaterial color={discCol} transparent opacity={0.28} depthWrite={false} toneMapped={false} />
      </mesh>
      <mesh position={[0, 1.4, 0]}>
        <cylinderGeometry args={[0.58, 0.66, 2.8, 16, 1, true]} />
        <meshBasicMaterial color={beamCol} transparent opacity={0.18} depthWrite={false} side={2} toneMapped={false} />
      </mesh>
    </group>
  );
}

function GreaseTile({ x, y }: { x: number; y: number }) {
  const seed = (x * 19 + y * 37) % 5;
  const shiftX = (seed - 2) * 0.08;
  const shiftZ = (((seed + 1) % 3) - 1) * 0.08;
  return (
    <group>
      <mesh rotation={[-Math.PI / 2, 0, 0]}>
        <circleGeometry args={[0.74, 18]} />
        <meshStandardMaterial color="#1d1610" roughness={0.14} metalness={0.15} transparent opacity={0.82} depthWrite={false} />
      </mesh>
      <mesh position={[shiftX, 0.01, shiftZ]} rotation={[-Math.PI / 2, 0, 0]}>
        <circleGeometry args={[0.54, 16]} />
        <meshStandardMaterial color="#332315" roughness={0.12} metalness={0.2} transparent opacity={0.68} depthWrite={false} />
      </mesh>
      <mesh position={[shiftX + 0.16, 0.02, shiftZ - 0.14]} rotation={[-Math.PI / 2, 0, 0]}>
        <circleGeometry args={[0.22, 12]} />
        <meshStandardMaterial color="#674e38" roughness={0.1} metalness={0.25} transparent opacity={0.44} depthWrite={false} />
      </mesh>
    </group>
  );
}

const darknessFragment = `
varying vec2 vUv; uniform float time; uniform vec2 offset; uniform vec4 edges;
float hash(vec2 p){return fract(sin(dot(p,vec2(127.1,311.7)))*43758.5453);}
float noise(vec2 p){vec2 i=floor(p),f=fract(p); f=f*f*(3.0-2.0*f);
return mix(mix(hash(i),hash(i+vec2(1,0)),f.x),mix(hash(i+vec2(0,1)),hash(i+vec2(1,1)),f.x),f.y);}
void main(){vec2 p=(vUv+offset)*1.6+vec2(-time*.04,time*.025);
float n=.55*noise(p)+.3*noise(p*2.3)+.15*noise(p*4.5);
float edge=mix(1.0,smoothstep(0.0,.32,vUv.x),edges.x)*mix(1.0,smoothstep(0.0,.32,1.0-vUv.x),edges.y)
*mix(1.0,smoothstep(0.0,.32,vUv.y),edges.z)*mix(1.0,smoothstep(0.0,.32,1.0-vUv.y),edges.w);
vec3 col=mix(vec3(.02,.01,.04),vec3(.14,.07,.24),n*n);
gl_FragColor=vec4(col,(.78+.2*n)*edge);}`;

function DarknessCloud({
  position,
  tile,
  cells,
}: {
  position: [number, number, number];
  tile: { x: number; y: number };
  cells: Set<string>;
}) {
  const material = useRef<ShaderMaterial>(null);
  const uniforms = useMemo(
    () => ({
      time: { value: 0 },
      offset: { value: [tile.x, -tile.y] },
      edges: {
        value: [
          !cells.has(`${tile.x - 1},${tile.y}`),
          !cells.has(`${tile.x + 1},${tile.y}`),
          !cells.has(`${tile.x},${tile.y + 1}`),
          !cells.has(`${tile.x},${tile.y - 1}`),
        ].map(Number),
      },
    }),
    [tile.x, tile.y, cells],
  );
  useFrame(({ clock }) => {
    if (material.current) material.current.uniforms.time.value = getVisualTime(clock.elapsedTime);
  });
  return (
    <group position={position}>
      <mesh rotation={[-Math.PI / 2, 0, 0]} renderOrder={82}>
        <planeGeometry args={[1.5, 1.5]} />
        <shaderMaterial
          ref={material}
          uniforms={uniforms}
          vertexShader={cloudVertex}
          fragmentShader={darknessFragment}
          transparent
          depthWrite={false}
        />
      </mesh>
    </group>
  );
}

function DancingLightsTile({ isOrigin }: { isOrigin: boolean }) {
  const clusterRef = useRef<Group>(null);
  const orbCol = useMemo(() => hdrColor(LOOK.damageType.radiant, 2.3), []);
  useFrame(({ clock }) => {
    if (clusterRef.current) {
      const t = getVisualTime(clock.elapsedTime);
      clusterRef.current.rotation.y = t * 1.1;
      clusterRef.current.position.y = 0.72 + Math.sin(t * 2.6) * 0.08;
    }
  });
  return (
    <group>
      <mesh rotation={[-Math.PI / 2, 0, 0]}>
        <circleGeometry args={[0.68, 16]} />
        <meshBasicMaterial
          color={LOOK.damageType.radiant}
          transparent
          opacity={isOrigin ? 0.2 : 0.09}
          depthWrite={false}
        />
      </mesh>
      {isOrigin ? (
        <group ref={clusterRef} position={[0, 0.72, 0]}>
          {[0, 1, 2, 3].map((idx) => {
            const angle = (idx * Math.PI) / 2;
            return (
              <mesh
                key={idx}
                position={[
                  Math.cos(angle) * 0.32,
                  (idx % 2) * 0.14 - 0.07,
                  Math.sin(angle) * 0.32,
                ]}
              >
                <sphereGeometry args={[0.1, 10, 8]} />
                <meshBasicMaterial color={orbCol} transparent opacity={0.95} toneMapped={false} />
              </mesh>
            );
          })}
        </group>
      ) : null}
    </group>
  );
}

function MinorIllusionTile({ mode }: { mode: string }) {
  const pulseRef = useRef<Group>(null);
  const ringCol = useMemo(() => hdrColor(LOOK.damageType.psychic, 1.35), []);
  useFrame(({ clock }) => {
    if (pulseRef.current) {
      const t = getVisualTime(clock.elapsedTime);
      const s = 1 + Math.sin(t * 3.0) * 0.05;
      pulseRef.current.scale.set(s, 1, s);
    }
  });
  if (mode === "sound") {
    return (
      <group ref={pulseRef}>
        <mesh rotation={[-Math.PI / 2, 0, 0]}>
          <circleGeometry args={[0.68, 20]} />
          <meshBasicMaterial color="#4b356e" transparent opacity={0.14} depthWrite={false} />
        </mesh>
        {[0.28, 0.46, 0.64].map((r) => (
          <mesh key={r} rotation={[-Math.PI / 2, 0, 0]} position={[0, 0.015, 0]}>
            <ringGeometry args={[r, r + 0.03, 20]} />
            <meshBasicMaterial color={ringCol} transparent opacity={0.58 - r * 0.42} depthWrite={false} toneMapped={false} />
          </mesh>
        ))}
      </group>
    );
  }
  return (
    <group>
      <mesh rotation={[-Math.PI / 2, 0, 0]}>
        <circleGeometry args={[0.68, 16]} />
        <meshBasicMaterial color="#4b356e" transparent opacity={0.2} depthWrite={false} />
      </mesh>
      <mesh position={[0, 0.56, 0]}>
        <boxGeometry args={[1.08, 1.12, 1.08]} />
        <meshBasicMaterial color={LOOK.damageType.psychic} transparent opacity={0.24} depthWrite={false} />
      </mesh>
      <mesh position={[0, 0.56, 0]}>
        <boxGeometry args={[1.1, 1.14, 1.1]} />
        <meshBasicMaterial color={ringCol} wireframe transparent opacity={0.55} toneMapped={false} />
      </mesh>
    </group>
  );
}

function SilentImageTile({ isOrigin }: { isOrigin: boolean }) {
  const veilRef = useRef<Mesh>(null);
  const ringCol = useMemo(() => hdrColor(LOOK.damageType.force, 1.35), []);
  useFrame(({ clock }) => {
    if (veilRef.current) {
      veilRef.current.position.y = 0.85 + Math.sin(getVisualTime(clock.elapsedTime) * 2.1) * 0.04;
    }
  });
  return (
    <group>
      <mesh rotation={[-Math.PI / 2, 0, 0]}>
        <circleGeometry args={[0.7, 16]} />
        <meshBasicMaterial color="#463769" transparent opacity={isOrigin ? 0.24 : 0.16} depthWrite={false} />
      </mesh>
      <mesh ref={veilRef} position={[0, 0.85, 0]}>
        <boxGeometry args={[1.38, 1.66, 1.38]} />
        <meshBasicMaterial color={LOOK.damageType.force} transparent opacity={isOrigin ? 0.18 : 0.12} depthWrite={false} />
      </mesh>
      <mesh rotation={[-Math.PI / 2, 0, 0]} position={[0, 0.015, 0]}>
        <ringGeometry args={[0.56, 0.64, 4]} />
        <meshBasicMaterial color={ringCol} transparent opacity={0.45} depthWrite={false} toneMapped={false} />
      </mesh>
    </group>
  );
}

function StinkingCloudTile({ x, y }: { x: number; y: number }) {
  const puffRef = useRef<Mesh>(null);
  useFrame(({ clock }) => {
    if (puffRef.current) {
      puffRef.current.position.y =
        0.36 + Math.sin(getVisualTime(clock.elapsedTime) * 1.5 + x + y) * 0.06;
    }
  });
  return (
    <group>
      <mesh rotation={[-Math.PI / 2, 0, 0]}>
        <circleGeometry args={[0.72, 16]} />
        <meshBasicMaterial color={LOOK.damageType.poison} transparent opacity={0.22} depthWrite={false} />
      </mesh>
      <mesh ref={puffRef} position={[0, 0.36, 0]}>
        <sphereGeometry args={[0.56, 10, 8]} />
        <meshBasicMaterial color={LOOK.damageType.acid} transparent opacity={0.22} depthWrite={false} />
      </mesh>
    </group>
  );
}

function DaylightTile({ isOrigin }: { isOrigin: boolean }) {
  const coreCol = useMemo(() => hdrColor(LOOK.damageType.radiant, 2.6), []);
  return (
    <group>
      <mesh rotation={[-Math.PI / 2, 0, 0]}>
        <circleGeometry args={[0.72, 18]} />
        <meshBasicMaterial
          color={LOOK.damageType.radiant}
          transparent
          opacity={isOrigin ? 0.24 : 0.08}
          depthWrite={false}
        />
      </mesh>
      {isOrigin && (
        <mesh position={[0, 0.85, 0]}>
          <sphereGeometry args={[0.26, 14, 12]} />
          <meshBasicMaterial color={coreCol} transparent opacity={0.95} toneMapped={false} />
        </mesh>
      )}
    </group>
  );
}

/** C5 L4–L6 3D Persistent Area VFX (Walls, Tentacles, Cloudkill, Insect Plague, Guardian, Aura of Life, Globe, Arcane Eye). */

function WallOfFireTile({ x, y }: { x: number; y: number }) {
  const flameRef = useRef<Group>(null);
  const outerCol = useMemo(() => hdrColor("#ea580c", 1.9), []);
  const coreCol = useMemo(() => hdrColor("#f97316", 2.3), []);
  const tipCol = useMemo(() => hdrColor("#fde047", 2.7), []);
  useFrame(({ clock }) => {
    if (flameRef.current) {
      const t = getVisualTime(clock.elapsedTime);
      flameRef.current.scale.y = 0.86 + Math.sin(t * 7.5 + x * 1.9 + y * 2.3) * 0.2;
      flameRef.current.rotation.y = Math.sin(t * 3.2 + x + y) * 0.14;
    }
  });
  return (
    <group>
      <mesh rotation={[-Math.PI / 2, 0, 0]}>
        <circleGeometry args={[0.72, 16]} />
        <meshBasicMaterial color="#9a3412" transparent opacity={0.5} depthWrite={false} />
      </mesh>
      <group ref={flameRef}>
        <mesh position={[-0.24, 0.72, 0.12]}>
          <coneGeometry args={[0.38, 1.44, 7]} />
          <meshBasicMaterial color={outerCol} transparent opacity={0.62} depthWrite={false} toneMapped={false} />
        </mesh>
        <mesh position={[0.22, 0.68, -0.1]}>
          <coneGeometry args={[0.36, 1.36, 7]} />
          <meshBasicMaterial color={outerCol} transparent opacity={0.6} depthWrite={false} toneMapped={false} />
        </mesh>
        <mesh position={[0, 0.92, 0]}>
          <coneGeometry args={[0.42, 1.84, 7]} />
          <meshBasicMaterial color={coreCol} transparent opacity={0.72} depthWrite={false} toneMapped={false} />
        </mesh>
        <mesh position={[0, 0.56, 0]}>
          <coneGeometry args={[0.24, 1.12, 6]} />
          <meshBasicMaterial color={tipCol} transparent opacity={0.85} depthWrite={false} toneMapped={false} />
        </mesh>
      </group>
    </group>
  );
}

function IceTile({ area, x, y }: { area: AreaEffect; x: number; y: number }) {
  const ice = useLoader(THREE.TextureLoader, AREA_TEXTURES.wall_of_ice);
  const breaches = area.meta?.breaches;
  if (Array.isArray(breaches) && breaches.some(([a, b]) => a === x && b === y)) {
    return <group>
      {[0.06, 0.24, 0.42].map((h) => (
        <mesh key={h} position={[0, h, 0]} rotation={[-Math.PI / 2, 0, h]}>
          <ringGeometry args={[0.32 + h * 0.6, 0.43 + h * 0.6, 12, 1, h * 7, 4.6]} />
          <meshBasicMaterial color="#b4edff" transparent opacity={0.85 - h} depthWrite={false} />
        </mesh>
      ))}
    </group>;
  }
  const shape = area.meta?.shape;
  const turn = shape === "ns" || (shape !== "ew" && Math.abs(x-area.origin.x) > Math.abs(y-area.origin.y));
  return (
    <group rotation={[0, turn ? Math.PI / 2 : 0, 0]}>
      <mesh position={[0, 0.76, 0]}>
        <boxGeometry args={[TILE_SIZE, 1.52, 0.52]} />
        <meshBasicMaterial map={ice} color="#c0e8ff" />
      </mesh>
      {[-0.5, 0, 0.5].map((offset, i) => {
        const height = 0.55 + ((x * 7 + y * 3 + i * 5) % 7) * 0.105;
        return <mesh key={i} position={[offset, 1.13 + height / 2, 0]} rotation={[0, 0.25, -0.14]}>
          <cylinderGeometry args={[0.02, 0.39, height, 5]} />
          <meshBasicMaterial map={ice} />
        </mesh>;
      })}
    </group>
  );
}

function WallOfStoneTile({ x, y }: { x: number; y: number }) {
  const height = 1.65 + ((x * 7 + y * 13) % 3) * 0.14;
  return (
    <group>
      <mesh position={[0, height * 0.5, 0]}>
        <boxGeometry args={[1.34, height, 1.34]} />
        <meshStandardMaterial color="#6b7280" roughness={0.92} metalness={0.05} />
      </mesh>
      <mesh position={[0, height + 0.04, 0]}>
        <boxGeometry args={[1.22, 0.1, 1.22]} />
        <meshStandardMaterial color="#9ca3af" roughness={0.85} />
      </mesh>
    </group>
  );
}

function WallOfForceTile() {
  const meshRef = useRef<Mesh>(null);
  const edgeCol = useMemo(() => hdrColor("#67e8f9", 1.85), []);
  useFrame(({ clock }) => {
    if (meshRef.current) {
      const mat = meshRef.current.material as THREE.MeshBasicMaterial;
      mat.opacity = 0.22 + Math.sin(getVisualTime(clock.elapsedTime) * 2.4) * 0.06;
    }
  });
  return (
    <group>
      <mesh ref={meshRef} position={[0, 0.92, 0]}>
        <boxGeometry args={[1.36, 1.84, 0.36]} />
        <meshBasicMaterial color="#a5f3fc" transparent opacity={0.24} depthWrite={false} />
      </mesh>
      <mesh position={[0, 0.92, 0]}>
        <boxGeometry args={[1.38, 1.86, 0.38]} />
        <meshBasicMaterial color={edgeCol} wireframe transparent opacity={0.62} toneMapped={false} />
      </mesh>
    </group>
  );
}

function WallOfThornsTile({ x, y }: { x: number; y: number }) {
  return (
    <group>
      <mesh rotation={[-Math.PI / 2, 0, 0]}>
        <circleGeometry args={[0.72, 12]} />
        <meshBasicMaterial color="#14532d" transparent opacity={0.42} depthWrite={false} />
      </mesh>
      <mesh position={[0, 0.68, 0]}>
        <boxGeometry args={[1.24, 1.36, 1.24]} />
        <meshStandardMaterial color="#1f3a25" roughness={0.95} transparent opacity={0.78} />
      </mesh>
      {[0, 1, 2, 3].map((i) => {
        const ang = (i * Math.PI) / 2 + ((x + y) % 3) * 0.4;
        return (
          <mesh key={i} position={[Math.cos(ang) * 0.34, 1.35, Math.sin(ang) * 0.34]} rotation={[0.25, ang, 0.25]}>
            <coneGeometry args={[0.1, 0.56, 5]} />
            <meshStandardMaterial color="#4d2c19" roughness={0.9} />
          </mesh>
        );
      })}
    </group>
  );
}

function BladeBarrierTile({ x, y }: { x: number; y: number }) {
  const spinRef = useRef<Group>(null);
  const glintCol = useMemo(() => hdrColor("#e2e8f0", 1.9), []);
  useFrame(({ clock }) => {
    if (spinRef.current) {
      spinRef.current.rotation.y = getVisualTime(clock.elapsedTime) * 6.5 + x + y;
    }
  });
  return (
    <group>
      <mesh rotation={[-Math.PI / 2, 0, 0]}>
        <ringGeometry args={[0.38, 0.64, 18]} />
        <meshBasicMaterial color="#94a3b8" transparent opacity={0.38} depthWrite={false} />
      </mesh>
      <group ref={spinRef} position={[0, 0.85, 0]}>
        {[0, 1, 2].map((i) => (
          <mesh key={i} rotation={[0.3 * (i - 1), (i * Math.PI * 2) / 3, 0.2]}>
            <boxGeometry args={[1.18, 0.14, 0.05]} />
            <meshBasicMaterial color={glintCol} transparent opacity={0.85} toneMapped={false} />
          </mesh>
        ))}
      </group>
    </group>
  );
}

function BlackTentaclesTile({ x, y }: { x: number; y: number }) {
  const swayRef = useRef<Group>(null);
  useFrame(({ clock }) => {
    if (swayRef.current) {
      const t = getVisualTime(clock.elapsedTime);
      swayRef.current.rotation.z = Math.sin(t * 2.8 + x * 1.3 + y) * 0.16;
      swayRef.current.rotation.x = Math.cos(t * 2.2 + y * 1.7) * 0.14;
    }
  });
  return (
    <group>
      <mesh rotation={[-Math.PI / 2, 0, 0]}>
        <circleGeometry args={[0.72, 16]} />
        <meshBasicMaterial color="#2e1065" transparent opacity={0.42} depthWrite={false} />
      </mesh>
      <group ref={swayRef}>
        {[0, 1, 2].map((i) => {
          const ang = (i * Math.PI * 2) / 3 + ((x + y) % 4) * 0.5;
          return (
            <mesh key={i} position={[Math.cos(ang) * 0.28, 0.45 + i * 0.08, Math.sin(ang) * 0.28]} rotation={[0.25, ang, 0.2]}>
              <cylinderGeometry args={[0.04, 0.11, 0.95, 6]} />
              <meshStandardMaterial color="#3b0764" emissive="#581c87" emissiveIntensity={0.4} roughness={0.7} />
            </mesh>
          );
        })}
      </group>
    </group>
  );
}

function CloudkillTile({ x, y }: { x: number; y: number }) {
  const puffRef = useRef<Mesh>(null);
  const glowCol = useMemo(() => hdrColor("#bef264", 1.35), []);
  useFrame(({ clock }) => {
    if (puffRef.current) {
      puffRef.current.position.y = 0.54 + Math.sin(getVisualTime(clock.elapsedTime) * 1.4 + x * 1.1 + y) * 0.1;
    }
  });
  return (
    <group>
      <mesh rotation={[-Math.PI / 2, 0, 0]}>
        <circleGeometry args={[0.74, 16]} />
        <meshBasicMaterial color="#65a30d" transparent opacity={0.34} depthWrite={false} />
      </mesh>
      <mesh ref={puffRef} position={[0, 0.54, 0]}>
        <sphereGeometry args={[0.66, 10, 8]} />
        <meshBasicMaterial color={glowCol} transparent opacity={0.34} depthWrite={false} toneMapped={false} />
      </mesh>
    </group>
  );
}

function InsectPlagueTile({ x, y }: { x: number; y: number }) {
  const swarmRef = useRef<Group>(null);
  useFrame(({ clock }) => {
    if (swarmRef.current) {
      swarmRef.current.rotation.y = getVisualTime(clock.elapsedTime) * 3.2 + x + y;
    }
  });
  return (
    <group>
      <mesh rotation={[-Math.PI / 2, 0, 0]}>
        <circleGeometry args={[0.7, 14]} />
        <meshBasicMaterial color="#422006" transparent opacity={0.28} depthWrite={false} />
      </mesh>
      <group ref={swarmRef} position={[0, 0.65, 0]}>
        {[0, 1, 2, 3, 4, 5].map((i) => {
          const ang = (i * Math.PI * 2) / 6;
          return (
            <mesh key={i} position={[Math.cos(ang) * 0.42, ((i % 3) - 1) * 0.24, Math.sin(ang) * 0.42]}>
              <octahedronGeometry args={[0.07, 0]} />
              <meshBasicMaterial color="#ca8a04" />
            </mesh>
          );
        })}
      </group>
    </group>
  );
}

/** The threatened ground only: the guardian itself is a figure in `state.units`. */
function GuardianOfFaithTile({ isOrigin }: { isOrigin: boolean }) {
  return (
    <mesh rotation={[-Math.PI / 2, 0, 0]}>
      <ringGeometry args={[0.52, 0.68, 20]} />
      <meshBasicMaterial color="#facc15" transparent opacity={isOrigin ? 0.55 : 0.22} depthWrite={false} />
    </mesh>
  );
}

function AuraOfLifeArea({ area, width, height }: { area: AreaEffect; width: number; height: number }) {
  const layout = useAreaFieldLayout(area, width, height);
  const matRef = useRef<ShaderMaterial>(null);
  const uniforms = useMemo(() => {
    let maxD = 1.5;
    for (const t of area.tiles) {
      const d = Math.hypot(t.x - area.origin.x, t.y - area.origin.y);
      if (d > maxD) maxD = d;
    }
    return {
      uTime: { value: 0 },
      uMapSize: { value: new THREE.Vector2(width, height) },
      uTileSize: { value: TILE_SIZE },
      uBoxMin: { value: layout.boxMin },
      uBoxSpan: { value: layout.boxSpan },
      uOriginTile: { value: new THREE.Vector2(area.origin.x + 0.5, area.origin.y + 0.5) },
      uRadius: { value: maxD + 0.45 },
      uColor: { value: hdrColor("#4ade80", 1.8) },
      uOccTex: { value: layout.occTex },
    };
  }, [area.origin.x, area.origin.y, area.tiles, height, layout.boxMin, layout.boxSpan, layout.occTex, width]);
  useFrame(({ clock }) => {
    if (matRef.current) {
      matRef.current.uniforms.uTime.value = getVisualTime(clock.elapsedTime);
    }
  });
  return (
    <mesh position={[layout.centerWorld[0], 0.055, layout.centerWorld[2]]} rotation={[-Math.PI / 2, 0, 0]}>
      <planeGeometry args={[layout.planeW, layout.planeH]} />
      <shaderMaterial
        ref={matRef}
        vertexShader={worldAreaVertex}
        fragmentShader={organicSpiritFragment}
        uniforms={uniforms}
        transparent
        depthWrite={false}
        toneMapped={false}
      />
    </mesh>
  );
}

function GlobeOfInvulnerabilityTile({ isOrigin }: { isOrigin: boolean }) {
  const domeRef = useRef<Mesh>(null);
  const ringCol = useMemo(() => hdrColor("#818cf8", 1.9), []);
  useFrame(({ clock }) => {
    if (domeRef.current) {
      domeRef.current.rotation.y = getVisualTime(clock.elapsedTime) * 0.45;
    }
  });
  return (
    <group>
      <mesh rotation={[-Math.PI / 2, 0, 0]}>
        <ringGeometry args={[0.56, 0.68, 20]} />
        <meshBasicMaterial color="#818cf8" transparent opacity={isOrigin ? 0.55 : 0.25} depthWrite={false} />
      </mesh>
      {isOrigin && (
        <mesh ref={domeRef} position={[0, 0.1, 0]}>
          <sphereGeometry args={[2.7, 20, 14, 0, Math.PI * 2, 0, Math.PI * 0.52]} />
          <meshBasicMaterial color={ringCol} wireframe transparent opacity={0.34} depthWrite={false} toneMapped={false} />
        </mesh>
      )}
    </group>
  );
}

function ArcaneEyeTile({ isOrigin }: { isOrigin: boolean }) {
  const orbRef = useRef<Mesh>(null);
  const eyeCol = useMemo(() => hdrColor("#60a5fa", 2.2), []);
  useFrame(({ clock }) => {
    if (orbRef.current) {
      orbRef.current.position.y = 1.1 + Math.sin(getVisualTime(clock.elapsedTime) * 2.5) * 0.12;
    }
  });
  return (
    <group>
      <mesh rotation={[-Math.PI / 2, 0, 0]}>
        <circleGeometry args={[0.68, 16]} />
        <meshBasicMaterial color="#60a5fa" transparent opacity={isOrigin ? 0.24 : 0.06} depthWrite={false} />
      </mesh>
      {isOrigin && (
        <mesh ref={orbRef} position={[0, 1.1, 0]}>
          <sphereGeometry args={[0.24, 14, 12]} />
          <meshBasicMaterial color={eyeCol} transparent opacity={0.92} toneMapped={false} />
        </mesh>
      )}
    </group>
  );
}

function ConjureAnimalsTile({ isOrigin }: { isOrigin: boolean }) {
  const packRef = useRef<Group>(null);
  useFrame(({ clock }) => {
    if (packRef.current) {
      packRef.current.rotation.y = getVisualTime(clock.elapsedTime) * 1.9;
    }
  });
  return (
    <group>
      <mesh rotation={[-Math.PI / 2, 0, 0]}>
        <planeGeometry args={[1.46, 1.46]} />
        <meshBasicMaterial color="#15803d" transparent opacity={isOrigin ? 0.28 : 0.16} depthWrite={false} />
      </mesh>
      <mesh rotation={[-Math.PI / 2, 0, 0]} position={[0, 0.015, 0]}>
        <ringGeometry args={[0.42, 0.52, 18]} />
        <meshBasicMaterial color="#86efac" transparent opacity={0.55} depthWrite={false} />
      </mesh>
      {isOrigin && (
        <group ref={packRef} position={[0, 0.55, 0]}>
          {[0, 1, 2, 3].map((idx) => {
            const angle = (idx * Math.PI) / 2;
            return (
              <mesh key={idx} position={[Math.cos(angle) * 0.62, Math.sin(idx * 1.4) * 0.14, Math.sin(angle) * 0.62]}>
                <coneGeometry args={[0.14, 0.34, 6]} />
                <meshBasicMaterial color="#bbf7d0" transparent opacity={0.85} />
              </mesh>
            );
          })}
        </group>
      )}
    </group>
  );
}

function WindWallTile({ x, y }: { x: number; y: number }) {
  const ribbonRef = useRef<Group>(null);
  useFrame(({ clock }) => {
    if (ribbonRef.current) {
      ribbonRef.current.position.y = 0.65 + Math.sin(getVisualTime(clock.elapsedTime) * 4.5 + x + y) * 0.12;
    }
  });
  return (
    <group>
      <mesh rotation={[-Math.PI / 2, 0, 0]}>
        <planeGeometry args={[1.46, 1.46]} />
        <meshBasicMaterial color="#0284c7" transparent opacity={0.22} depthWrite={false} />
      </mesh>
      <group ref={ribbonRef} position={[0, 0.65, 0]}>
        <mesh>
          <boxGeometry args={[1.38, 1.35, 0.22]} />
          <meshBasicMaterial color="#bae6fd" transparent opacity={0.34} depthWrite={false} />
        </mesh>
      </group>
    </group>
  );
}

function PlantGrowthTile({ x, y }: { x: number; y: number }) {
  const seed = (x * 13 + y * 29) % 4;
  return (
    <group>
      <mesh rotation={[-Math.PI / 2, 0, 0]}>
        <planeGeometry args={[1.48, 1.48]} />
        <meshBasicMaterial color="#14532d" transparent opacity={0.32} depthWrite={false} />
      </mesh>
      {[-0.36, 0, 0.36].map((ox, i) => (
        <mesh key={i} position={[ox, 0.18 + ((seed + i) % 3) * 0.06, (i - 1) * 0.24]}>
          <coneGeometry args={[0.18, 0.42, 6]} />
          <meshBasicMaterial color={i % 2 === 0 ? "#16a34a" : "#4d7c0f"} transparent opacity={0.78} />
        </mesh>
      ))}
    </group>
  );
}

function MagicCircleTile({ isOrigin }: { isOrigin: boolean }) {
  const sigilRef = useRef<Mesh>(null);
  useFrame(({ clock }) => {
    if (sigilRef.current) {
      sigilRef.current.rotation.z = getVisualTime(clock.elapsedTime) * 0.6;
    }
  });
  return (
    <group>
      <mesh rotation={[-Math.PI / 2, 0, 0]}>
        <planeGeometry args={[1.46, 1.46]} />
        <meshBasicMaterial color="#1d4ed8" transparent opacity={isOrigin ? 0.24 : 0.14} depthWrite={false} />
      </mesh>
      <mesh ref={sigilRef} rotation={[-Math.PI / 2, 0, 0]} position={[0, 0.02, 0]}>
        <ringGeometry args={[0.48, 0.58, 24]} />
        <meshBasicMaterial color="#93c5fd" transparent opacity={0.72} depthWrite={false} />
      </mesh>
      {isOrigin && (
        <mesh position={[0, 0.9, 0]}>
          <cylinderGeometry args={[0.66, 0.66, 1.8, 20, 1, true]} />
          <meshBasicMaterial color="#bfdbfe" transparent opacity={0.14} depthWrite={false} side={2} />
        </mesh>
      )}
    </group>
  );
}

function MajorImageTile({ isOrigin }: { isOrigin: boolean }) {
  const prismRef = useRef<Mesh>(null);
  useFrame(({ clock }) => {
    if (prismRef.current) {
      const t = getVisualTime(clock.elapsedTime);
      prismRef.current.rotation.y = t * 0.8;
      prismRef.current.position.y = 0.9 + Math.sin(t * 2.0) * 0.06;
    }
  });
  return (
    <group>
      <mesh rotation={[-Math.PI / 2, 0, 0]}>
        <planeGeometry args={[1.46, 1.46]} />
        <meshBasicMaterial color="#6d28d9" transparent opacity={isOrigin ? 0.3 : 0.18} depthWrite={false} />
      </mesh>
      <mesh ref={prismRef} position={[0, 0.9, 0]}>
        <boxGeometry args={[1.38, 1.8, 1.38]} />
        <meshBasicMaterial color="#c084fc" transparent opacity={isOrigin ? 0.26 : 0.14} depthWrite={false} />
      </mesh>
      <mesh rotation={[-Math.PI / 2, 0, 0]} position={[0, 0.02, 0]}>
        <ringGeometry args={[0.52, 0.62, 6]} />
        <meshBasicMaterial color="#f5d0fe" transparent opacity={0.55} depthWrite={false} />
      </mesh>
    </group>
  );
}

// ---------------------------------------------------------------------------
// Level 7–9 SRD 5.2 Persistent Zone 3D VFX
// ---------------------------------------------------------------------------

const PRISMATIC_LAYER_HEX = [
  "#ef4444", // 1 Red
  "#f97316", // 2 Orange
  "#facc15", // 3 Yellow
  "#22c55e", // 4 Green
  "#3b82f6", // 5 Blue
  "#6366f1", // 6 Indigo
  "#a855f7", // 7 Violet
] as const;

function ArcaneSwordTile() {
  const bladeRef = useRef<Group>(null);
  const glowCol = useMemo(() => hdrColor("#38bdf8", 2.0), []);
  const hiltCol = useMemo(() => hdrColor("#e0f2fe", 1.7), []);
  useFrame(({ clock }) => {
    if (bladeRef.current) {
      const t = getVisualTime(clock.elapsedTime);
      bladeRef.current.rotation.y = t * 1.9;
      bladeRef.current.position.y = 1.15 + Math.sin(t * 3.1) * 0.14;
    }
  });
  return (
    <group>
      <mesh rotation={[-Math.PI / 2, 0, 0]}>
        <ringGeometry args={[0.38, 0.56, 24]} />
        <meshBasicMaterial color={glowCol} transparent opacity={0.72} depthWrite={false} toneMapped={false} />
      </mesh>
      <group ref={bladeRef} position={[0, 1.15, 0]}>
        <mesh position={[0, 0.12, 0]}>
          <boxGeometry args={[0.14, 1.32, 0.05]} />
          <meshBasicMaterial color={glowCol} transparent opacity={0.92} toneMapped={false} />
        </mesh>
        <mesh position={[0, 0.86, 0]}>
          <coneGeometry args={[0.1, 0.28, 4]} />
          <meshBasicMaterial color={hiltCol} transparent opacity={0.95} toneMapped={false} />
        </mesh>
        <mesh position={[0, -0.42, 0]}>
          <boxGeometry args={[0.52, 0.09, 0.09]} />
          <meshBasicMaterial color={hiltCol} transparent opacity={0.92} toneMapped={false} />
        </mesh>
      </group>
    </group>
  );
}

function ConjureCelestialTile({ isOrigin }: { isOrigin: boolean }) {
  const haloRef = useRef<Mesh>(null);
  const beamCol = useMemo(() => hdrColor("#fef08a", 1.8), []);
  const coreCol = useMemo(() => hdrColor("#fffbeb", 2.2), []);
  useFrame(({ clock }) => {
    if (haloRef.current) {
      const t = getVisualTime(clock.elapsedTime);
      haloRef.current.rotation.z = t * 1.2;
      haloRef.current.position.y = 2.15 + Math.sin(t * 2.4) * 0.12;
    }
  });
  return (
    <group>
      <mesh rotation={[-Math.PI / 2, 0, 0]}>
        <circleGeometry args={[0.72, 20]} />
        <meshBasicMaterial color={beamCol} transparent opacity={isOrigin ? 0.36 : 0.22} depthWrite={false} toneMapped={false} />
      </mesh>
      {isOrigin && (
        <>
          <mesh position={[0, 1.9, 0]}>
            <cylinderGeometry args={[0.92, 1.05, 3.8, 24, 1, true]} />
            <meshBasicMaterial color={beamCol} transparent opacity={0.22} depthWrite={false} side={THREE.DoubleSide} toneMapped={false} />
          </mesh>
          <mesh ref={haloRef} position={[0, 2.15, 0]} rotation={[Math.PI / 2, 0, 0]}>
            <torusGeometry args={[0.78, 0.06, 10, 28]} />
            <meshBasicMaterial color={coreCol} transparent opacity={0.88} toneMapped={false} />
          </mesh>
        </>
      )}
    </group>
  );
}

function DelayedBlastFireballTile({ dice }: { dice: number }) {
  const orbRef = useRef<Mesh>(null);
  const ringRef = useRef<Mesh>(null);
  const coreCol = useMemo(() => hdrColor("#fb923c", 2.4), []);
  const hotCol = useMemo(() => hdrColor("#fef08a", 2.6), []);
  const chargeScale = Math.min(1.85, 0.9 + Math.max(0, dice - 12) * 0.1);
  useFrame(({ clock }) => {
    const t = getVisualTime(clock.elapsedTime);
    const pulse = 1 + Math.sin(t * 6.5) * 0.14;
    if (orbRef.current) {
      orbRef.current.scale.setScalar(chargeScale * pulse);
      orbRef.current.position.y = 0.72 + Math.sin(t * 3.0) * 0.08;
    }
    if (ringRef.current) {
      ringRef.current.scale.setScalar(0.85 + ((t * 0.9) % 1) * 0.85);
    }
  });
  return (
    <group>
      <mesh ref={ringRef} rotation={[-Math.PI / 2, 0, 0]} position={[0, 0.04, 0]}>
        <ringGeometry args={[0.42, 0.56, 24]} />
        <meshBasicMaterial color={coreCol} transparent opacity={0.7} depthWrite={false} toneMapped={false} />
      </mesh>
      <mesh ref={orbRef} position={[0, 0.72, 0]}>
        <sphereGeometry args={[0.24, 16, 14]} />
        <meshBasicMaterial color={hotCol} transparent opacity={0.96} toneMapped={false} />
      </mesh>
    </group>
  );
}

function ForcecageTile({ form }: { form: string }) {
  const isBox = form === "box";
  const cyanCol = useMemo(() => hdrColor("#67e8f9", 1.75), []);
  return (
    <group>
      <mesh rotation={[-Math.PI / 2, 0, 0]}>
        <planeGeometry args={[1.46, 1.46]} />
        <meshBasicMaterial color="#0891b2" transparent opacity={isBox ? 0.3 : 0.16} depthWrite={false} />
      </mesh>
      {isBox ? (
        <mesh position={[0, 1.05, 0]}>
          <boxGeometry args={[1.42, 2.1, 1.42]} />
          <meshBasicMaterial color={cyanCol} transparent opacity={0.22} depthWrite={false} toneMapped={false} />
        </mesh>
      ) : (
        [-0.52, 0, 0.52].map((ox, i) => (
          <mesh key={i} position={[ox, 1.05, (i % 2 === 0 ? -0.52 : 0.52)]}>
            <cylinderGeometry args={[0.035, 0.035, 2.1, 8]} />
            <meshBasicMaterial color={cyanCol} transparent opacity={0.72} toneMapped={false} />
          </mesh>
        ))
      )}
    </group>
  );
}

function ReverseGravityTile({ x, y }: { x: number; y: number }) {
  const moteRef = useRef<Group>(null);
  const gravCol = useMemo(() => hdrColor("#818cf8", 1.85), []);
  useFrame(({ clock }) => {
    if (moteRef.current) {
      const t = (getVisualTime(clock.elapsedTime) * 0.75 + ((x * 7 + y * 13) % 10) * 0.1) % 1;
      moteRef.current.position.y = 0.25 + t * 2.4;
    }
  });
  return (
    <group>
      <mesh rotation={[-Math.PI / 2, 0, 0]}>
        <planeGeometry args={[1.44, 1.44]} />
        <meshBasicMaterial color="#4f46e5" transparent opacity={0.14} depthWrite={false} />
      </mesh>
      <group ref={moteRef}>
        <mesh position={[-0.26, 0, 0.18]}>
          <octahedronGeometry args={[0.09, 0]} />
          <meshBasicMaterial color={gravCol} transparent opacity={0.82} toneMapped={false} />
        </mesh>
        <mesh position={[0.24, 0.45, -0.22]}>
          <cylinderGeometry args={[0.02, 0.02, 0.55, 6]} />
          <meshBasicMaterial color="#c4b5fd" transparent opacity={0.62} />
        </mesh>
      </group>
    </group>
  );
}

function AntimagicFieldTile({ isOrigin }: { isOrigin: boolean }) {
  const ringRef = useRef<Mesh>(null);
  const nullCol = useMemo(() => hdrColor("#94a3b8", 1.55), []);
  useFrame(({ clock }) => {
    if (ringRef.current) {
      ringRef.current.rotation.z = -getVisualTime(clock.elapsedTime) * 0.85;
    }
  });
  return (
    <group>
      <mesh rotation={[-Math.PI / 2, 0, 0]}>
        <planeGeometry args={[1.46, 1.46]} />
        <meshBasicMaterial color="#334155" transparent opacity={isOrigin ? 0.34 : 0.22} depthWrite={false} />
      </mesh>
      <mesh ref={ringRef} rotation={[-Math.PI / 2, 0, 0]} position={[0, 0.03, 0]}>
        <ringGeometry args={[0.48, 0.62, 18]} />
        <meshBasicMaterial color={nullCol} transparent opacity={0.7} depthWrite={false} toneMapped={false} />
      </mesh>
      {isOrigin && (
        <mesh position={[0, 0.1, 0]}>
          <sphereGeometry args={[2.1, 24, 14, 0, Math.PI * 2, 0, Math.PI / 2]} />
          <meshBasicMaterial color="#cbd5e1" transparent opacity={0.14} depthWrite={false} side={THREE.DoubleSide} />
        </mesh>
      )}
    </group>
  );
}

function AntipathySympathyTile({ isOrigin, mode }: { isOrigin: boolean; mode: string }) {
  const colHex = mode === "sympathy" ? "#f472b6" : "#dc2626";
  const auraCol = useMemo(() => hdrColor(colHex, 1.7), [colHex]);
  return (
    <group>
      <mesh rotation={[-Math.PI / 2, 0, 0]}>
        <planeGeometry args={[1.44, 1.44]} />
        <meshBasicMaterial color={colHex} transparent opacity={isOrigin ? 0.26 : 0.12} depthWrite={false} />
      </mesh>
      {isOrigin && (
        <mesh rotation={[-Math.PI / 2, 0, 0]} position={[0, 0.04, 0]}>
          <ringGeometry args={[0.55, 0.72, 24]} />
          <meshBasicMaterial color={auraCol} transparent opacity={0.82} depthWrite={false} toneMapped={false} />
        </mesh>
      )}
    </group>
  );
}

function EarthquakeTile({ x, y, hasFissure }: { x: number; y: number; hasFissure: boolean }) {
  const angle = ((x * 19 + y * 31) % 6) * 0.5;
  return (
    <group>
      <mesh rotation={[-Math.PI / 2, 0, 0]}>
        <planeGeometry args={[1.46, 1.46]} />
        <meshBasicMaterial color={hasFissure ? "#29180c" : "#78350f"} transparent opacity={hasFissure ? 0.68 : 0.24} depthWrite={false} />
      </mesh>
      <mesh rotation={[-Math.PI / 2, 0, angle]} position={[0, 0.02, 0]}>
        <planeGeometry args={[1.25, hasFissure ? 0.34 : 0.12]} />
        <meshBasicMaterial color={hasFissure ? "#0c0a09" : "#d97706"} transparent opacity={hasFissure ? 0.92 : 0.58} depthWrite={false} />
      </mesh>
    </group>
  );
}

function HolyAuraTile({ isOrigin }: { isOrigin: boolean }) {
  const haloRef = useRef<Mesh>(null);
  const goldCol = useMemo(() => hdrColor("#fef08a", 2.0), []);
  useFrame(({ clock }) => {
    if (haloRef.current) {
      haloRef.current.rotation.z = getVisualTime(clock.elapsedTime) * 0.95;
    }
  });
  return (
    <group>
      <mesh rotation={[-Math.PI / 2, 0, 0]}>
        <planeGeometry args={[1.44, 1.44]} />
        <meshBasicMaterial color="#eab308" transparent opacity={isOrigin ? 0.24 : 0.1} depthWrite={false} />
      </mesh>
      {isOrigin && (
        <mesh ref={haloRef} rotation={[-Math.PI / 2, 0, 0]} position={[0, 0.04, 0]}>
          <ringGeometry args={[0.58, 0.72, 32]} />
          <meshBasicMaterial color={goldCol} transparent opacity={0.85} depthWrite={false} toneMapped={false} />
        </mesh>
      )}
    </group>
  );
}

function IncendiaryCloudTile({ x, y }: { x: number; y: number }) {
  const emberRef = useRef<Group>(null);
  const emberCol = useMemo(() => hdrColor("#f97316", 2.2), []);
  useFrame(({ clock }) => {
    if (emberRef.current) {
      const t = getVisualTime(clock.elapsedTime);
      emberRef.current.position.y = 0.78 + Math.sin(t * 2.6 + x + y) * 0.18;
      emberRef.current.rotation.y = t * 0.8 + x * 0.4;
    }
  });
  return (
    <group>
      <mesh rotation={[-Math.PI / 2, 0, 0]}>
        <planeGeometry args={[1.46, 1.46]} />
        <meshBasicMaterial color="#7c2d12" transparent opacity={0.34} depthWrite={false} />
      </mesh>
      <group ref={emberRef} position={[0, 0.78, 0]}>
        <mesh>
          <dodecahedronGeometry args={[0.58, 0]} />
          <meshBasicMaterial color="#451a03" transparent opacity={0.55} depthWrite={false} />
        </mesh>
        <mesh position={[0.24, 0.26, -0.18]}>
          <octahedronGeometry args={[0.14, 0]} />
          <meshBasicMaterial color={emberCol} transparent opacity={0.9} toneMapped={false} />
        </mesh>
      </group>
    </group>
  );
}

function PrismaticWallTile({ layers, shape }: { layers: number[]; shape: string }) {
  const active = layers.length > 0 ? layers : [1, 2, 3, 4, 5, 6, 7];
  const isNs = shape === "ns";
  return (
    <group>
      <mesh rotation={[-Math.PI / 2, 0, 0]}>
        <planeGeometry args={[1.46, 1.46]} />
        <meshBasicMaterial color="#e879f9" transparent opacity={0.22} depthWrite={false} />
      </mesh>
      {active.map((layerNum, idx) => {
        const hex = PRISMATIC_LAYER_HEX[Math.max(0, Math.min(6, layerNum - 1))];
        const offset = (idx - (active.length - 1) * 0.5) * 0.085;
        return (
          <mesh
            key={layerNum}
            position={isNs ? [offset, 1.25, 0] : [0, 1.25, offset]}
          >
            <boxGeometry args={isNs ? [0.055, 2.45, 1.44] : [1.44, 2.45, 0.055]} />
            <meshBasicMaterial
              color={hdrColor(hex, 1.75)}
              transparent
              opacity={0.42}
              depthWrite={false}
              toneMapped={false}
            />
          </mesh>
        );
      })}
    </group>
  );
}

function StormOfVengeanceTile({ stage, x, y }: { stage: number; x: number; y: number }) {
  const boltRef = useRef<Mesh>(null);
  const stageColor =
    stage <= 1 ? "#818cf8" : stage === 2 ? "#84cc16" : stage === 3 ? "#38bdf8" : stage === 4 ? "#cbd5e1" : "#e0f2fe";
  const hdr = useMemo(() => hdrColor(stageColor, 1.85), [stageColor]);
  useFrame(({ clock }) => {
    if (boltRef.current) {
      const t = getVisualTime(clock.elapsedTime);
      boltRef.current.position.y = 1.65 - ((t * 2.2 + ((x * 5 + y * 11) % 7) * 0.14) % 1.45);
    }
  });
  return (
    <group>
      <mesh rotation={[-Math.PI / 2, 0, 0]}>
        <planeGeometry args={[1.46, 1.46]} />
        <meshBasicMaterial color={stageColor} transparent opacity={0.14} depthWrite={false} />
      </mesh>
      {(x + y) % 2 === 0 && (
        <mesh ref={boltRef} position={[0, 1.2, 0]}>
          <cylinderGeometry args={[0.025, 0.025, stage === 3 ? 1.4 : 0.45, 6]} />
          <meshBasicMaterial color={hdr} transparent opacity={0.72} toneMapped={false} />
        </mesh>
      )}
    </group>
  );
}

function TsunamiTile({ heightFt }: { heightFt: number }) {
  const h = Math.max(0.7, (heightFt / 300) * 2.6);
  const crestCol = useMemo(() => hdrColor("#bae6fd", 1.7), []);
  return (
    <group>
      <mesh rotation={[-Math.PI / 2, 0, 0]}>
        <planeGeometry args={[1.48, 1.48]} />
        <meshBasicMaterial color="#0369a1" transparent opacity={0.38} depthWrite={false} />
      </mesh>
      <mesh position={[0, h / 2, 0]}>
        <boxGeometry args={[1.42, h, 1.42]} />
        <meshBasicMaterial color="#0284c7" transparent opacity={0.34} depthWrite={false} />
      </mesh>
      <mesh position={[0, h + 0.06, 0]}>
        <boxGeometry args={[1.42, 0.18, 1.42]} />
        <meshBasicMaterial color={crestCol} transparent opacity={0.68} depthWrite={false} toneMapped={false} />
      </mesh>
    </group>
  );
}

function WeirdTile({ x, y }: { x: number; y: number }) {
  const wispRef = useRef<Mesh>(null);
  const dreadCol = useMemo(() => hdrColor("#c084fc", 1.9), []);
  useFrame(({ clock }) => {
    if (wispRef.current) {
      const t = getVisualTime(clock.elapsedTime);
      wispRef.current.position.y = 0.72 + Math.sin(t * 2.3 + x * 0.7 + y) * 0.2;
      wispRef.current.rotation.y = -t * 1.1;
    }
  });
  return (
    <group>
      <mesh rotation={[-Math.PI / 2, 0, 0]}>
        <planeGeometry args={[1.46, 1.46]} />
        <meshBasicMaterial color="#3b0764" transparent opacity={0.32} depthWrite={false} />
      </mesh>
      <mesh ref={wispRef} position={[0, 0.72, 0]}>
        <octahedronGeometry args={[0.24, 0]} />
        <meshBasicMaterial color={dreadCol} transparent opacity={0.62} depthWrite={false} toneMapped={false} />
      </mesh>
    </group>
  );
}

export function PersistentAreas({
  areas,
  width,
  height,
}: {
  areas: AreaEffect[];
  width: number;
  height: number;
}) {
  return (
    <>
      {areas.flatMap((area) => {
        if (area.ability_id === "fog_cloud") {
          return [<FogCloudArea key={`${area.id}:fog`} area={area} width={width} height={height} />];
        }
        if (area.ability_id === "spirit_guardians") {
          return [
            <SpiritGuardiansArea key={`${area.id}:spirit`} area={area} width={width} height={height} />,
          ];
        }
        if (area.ability_id === "aura_of_life" || area.ability_id === "natures_sanctuary") {
          return [<AuraOfLifeArea key={`${area.id}:aura_life`} area={area} width={width} height={height} />];
        }
        if (area.ability_id === "sleet_storm" || area.ability_id === "ice_storm") {
          return [<SleetStormArea key={`${area.id}:sleet`} area={area} width={width} height={height} />];
        }
        const cells = new Set(area.tiles.map((t) => `${t.x},${t.y}`));
        return area.tiles.map((tile) => {
          const [x, , z] = gridToWorld(tile.x, tile.y, width, height);
          const key = `${area.id}:${tile.x}:${tile.y}`;
          const isOrigin = tile.x === area.origin.x && tile.y === area.origin.y;
          if (area.ability_id === "darkness") {
            return <DarknessCloud key={key} position={[x, 0.38, z]} tile={tile} cells={cells} />;
          }
          if (area.ability_id === "flaming_sphere") {
            return <FlamingSphereOrb key={key} position={[x, 0, z]} />;
          }
          return (
            <group key={key} position={[x, 0.045, z]}>
              {area.ability_id === "web" ? (
                <WebStrands burning={!!area.burning_tiles?.[`${tile.x},${tile.y}`]} />
              ) : area.ability_id === "silence" ? (
                <SilenceTile />
              ) : area.ability_id === "spike_growth" ? (
                <SpikeTile x={tile.x} y={tile.y} />
              ) : area.ability_id === "gust_of_wind" ? (
                <GustTile />
              ) : area.ability_id === "moonbeam" ? (
                <MoonbeamTile />
              ) : area.ability_id === "grease" ? (
                <GreaseTile x={tile.x} y={tile.y} />
              ) : area.ability_id === "dancing_lights" ? (
                <DancingLightsTile isOrigin={isOrigin} />
              ) : area.ability_id === "minor_illusion" ? (
                <MinorIllusionTile mode={String(area.meta?.mode ?? "image")} />
              ) : area.ability_id === "silent_image" ? (
                <SilentImageTile isOrigin={isOrigin} />
              ) : area.ability_id === "stinking_cloud" ? (
                <StinkingCloudTile x={tile.x} y={tile.y} />
              ) : area.ability_id === "daylight" ? (
                <DaylightTile isOrigin={isOrigin} />
              ) : area.ability_id === "conjure_animals" ? (
                <ConjureAnimalsTile isOrigin={isOrigin} />
              ) : area.ability_id === "wind_wall" ? (
                <WindWallTile x={tile.x} y={tile.y} />
              ) : area.ability_id === "plant_growth" ? (
                <PlantGrowthTile x={tile.x} y={tile.y} />
              ) : area.ability_id === "magic_circle" ? (
                <MagicCircleTile isOrigin={isOrigin} />
              ) : area.ability_id === "major_image" ? (
                <MajorImageTile isOrigin={isOrigin} />
              ) : area.ability_id === "wall_of_fire" ? (
                <WallOfFireTile x={tile.x} y={tile.y} />
              ) : area.ability_id === "wall_of_stone" ? (
                <WallOfStoneTile x={tile.x} y={tile.y} />
              ) : area.ability_id === "wall_of_ice" ? (
                <Suspense fallback={<WallOfForceTile />}>
                  <IceTile area={area} x={tile.x} y={tile.y} />
                </Suspense>
              ) : area.ability_id === "wall_of_force" ? (
                <WallOfForceTile />
              ) : area.ability_id === "forcecage" ? (
                <ForcecageTile form={String(area.meta?.form ?? "cage")} />
              ) : area.ability_id === "arcane_sword" ? (
                <ArcaneSwordTile />
              ) : area.ability_id === "conjure_celestial" ? (
                <ConjureCelestialTile isOrigin={isOrigin} />
              ) : area.ability_id === "delayed_blast_fireball" ? (
                <DelayedBlastFireballTile dice={Number(area.meta?.dice ?? 12)} />
              ) : area.ability_id === "reverse_gravity" ? (
                <ReverseGravityTile x={tile.x} y={tile.y} />
              ) : area.ability_id === "antimagic_field" ? (
                <AntimagicFieldTile isOrigin={isOrigin} />
              ) : area.ability_id === "antipathy_sympathy" ? (
                <AntipathySympathyTile isOrigin={isOrigin} mode={String(area.meta?.mode ?? "antipathy")} />
              ) : area.ability_id === "earthquake" ? (
                <EarthquakeTile
                  x={tile.x}
                  y={tile.y}
                  hasFissure={Array.isArray(area.meta?.fissures) && (area.meta.fissures as number[][]).some((f) => f[0] === tile.x && f[1] === tile.y)}
                />
              ) : area.ability_id === "holy_aura" ? (
                <HolyAuraTile isOrigin={isOrigin} />
              ) : area.ability_id === "incendiary_cloud" ? (
                <IncendiaryCloudTile x={tile.x} y={tile.y} />
              ) : area.ability_id === "prismatic_wall" ? (
                <PrismaticWallTile
                  layers={Array.isArray(area.meta?.layers) ? (area.meta.layers as number[]) : [1, 2, 3, 4, 5, 6, 7]}
                  shape={String(area.meta?.shape ?? "ew")}
                />
              ) : area.ability_id === "storm_of_vengeance" ? (
                <StormOfVengeanceTile stage={Number(area.meta?.stage ?? 1)} x={tile.x} y={tile.y} />
              ) : area.ability_id === "tsunami" ? (
                <TsunamiTile heightFt={Number(area.meta?.height_ft ?? 300)} />
              ) : area.ability_id === "weird" ? (
                <WeirdTile x={tile.x} y={tile.y} />
              ) : area.ability_id === "wall_of_thorns" ? (
                <WallOfThornsTile x={tile.x} y={tile.y} />
              ) : area.ability_id === "blade_barrier" ? (
                <BladeBarrierTile x={tile.x} y={tile.y} />
              ) : area.ability_id === "black_tentacles" ? (
                <BlackTentaclesTile x={tile.x} y={tile.y} />
              ) : area.ability_id === "cloudkill" ? (
                <CloudkillTile x={tile.x} y={tile.y} />
              ) : area.ability_id === "insect_plague" ? (
                <InsectPlagueTile x={tile.x} y={tile.y} />
              ) : area.ability_id === "guardian_of_faith" ? (
                <GuardianOfFaithTile isOrigin={isOrigin} />
              ) : area.ability_id === "globe_of_invulnerability" ? (
                <GlobeOfInvulnerabilityTile isOrigin={isOrigin} />
              ) : area.ability_id === "arcane_eye" ? (
                <ArcaneEyeTile isOrigin={isOrigin} />
              ) : (
                <Vines x={tile.x} y={tile.y} />
              )}
            </group>
          );
        });
      })}
    </>
  );
}

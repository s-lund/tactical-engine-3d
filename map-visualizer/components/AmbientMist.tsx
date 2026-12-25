"use client";

import { useFrame } from "@react-three/fiber";
import { useEffect, useLayoutEffect, useMemo, useRef } from "react";
import * as THREE from "three";

import { GROUND_LAYER } from "@/components/LayeredRenderPass";
import { TILE_SIZE } from "@/lib/gridCoords";
import type { LookConfig } from "@/lib/look.config";
import { getSharedSeamlessNoiseTexture } from "@/lib/noiseTexture";
import type { Vec2 } from "@/lib/types";
import { getVisualTime } from "@/lib/visualClock";

const AMBIENT_MIST_VERT = /* glsl */ `
varying vec3 vWorldPos;
varying vec2 vUv;
void main() {
  vUv = uv;
  vec4 wp = modelMatrix * vec4(position, 1.0);
  vWorldPos = wp.xyz;
  gl_Position = projectionMatrix * viewMatrix * wp;
}
`;

const AMBIENT_MIST_FRAG = /* glsl */ `
varying vec3 vWorldPos;
varying vec2 vUv;

uniform float uTime;
uniform float uOpacity;
uniform vec2 uMapSize;
uniform float uTileSize;
uniform float uMarginTiles;
uniform vec3 uMistColor;
uniform vec3 uFogMistColor;
uniform float uFogMistOpacity;
uniform float uFogEnabled;
uniform sampler2D uVisTex;
uniform sampler2D uNoiseTex;

void main() {
  vec2 tileCoord = vWorldPos.xz / uTileSize + 0.5 * uMapSize;
  vec2 outside = max(max(vec2(0.0) - tileCoord, tileCoord - uMapSize), vec2(0.0));
  float borderDist = max(outside.x, outside.y);
  float worldFade = 1.0 - smoothstep(0.6, max(1.5, uMarginTiles - 0.5), borderDist);

  vec2 driftA = tileCoord * 0.06 + vec2(uTime * 0.008, uTime * 0.0035);
  vec2 driftB = tileCoord * 0.052 - vec2(uTime * 0.0045, -uTime * 0.005);
  float wisp = texture2D(uNoiseTex, driftA).r * 0.62 + texture2D(uNoiseTex, driftB).g * 0.38;
  float wispMask = smoothstep(0.32, 0.82, wisp);

  vec3 col = uMistColor;
  float alpha = wispMask * uOpacity * worldFade;

  // Darker swirling fog-of-war mist strictly over unseen (!visible) tiles.
  if (uFogEnabled > 0.5) {
    vec2 paddedUv = (tileCoord + vec2(1.0)) / (uMapSize + vec2(2.0));
    float vis = texture2D(uVisTex, paddedUv).r;
    float hiddenMask = 1.0 - smoothstep(0.18, 0.82, vis);
    float darkWisp = smoothstep(0.24, 0.78, wisp);
    float fogAlpha = hiddenMask * darkWisp * uFogMistOpacity * worldFade;
    col = mix(col, uFogMistColor, hiddenMask);
    alpha = max(alpha * (1.0 - hiddenMask * 0.7), fogAlpha);
  }

  if (alpha < 0.004) discard;
  gl_FragColor = vec4(col, alpha);
}
`;

/**
 * Thin drifting outdoor ground mist (0.08–0.12 opacity, clearly subtler and
 * lower than Fog Cloud) plus a darker slate fog veil strictly over hidden
 * Fog of War tiles.
 */
export function AmbientMist({
  width,
  height,
  look,
  visibleTiles,
}: {
  width: number;
  height: number;
  look: LookConfig;
  visibleTiles: Vec2[] | null | undefined;
}) {
  const meshRef = useRef<THREE.Mesh>(null);
  const matRef = useRef<THREE.ShaderMaterial>(null);

  const visTex = useMemo(() => {
    const pw = width + 2;
    const ph = height + 2;
    const data = new Uint8Array(pw * ph * 4);
    data.fill(255);
    const tex = new THREE.DataTexture(data, pw, ph, THREE.RGBAFormat);
    tex.minFilter = THREE.LinearFilter;
    tex.magFilter = THREE.LinearFilter;
    tex.wrapS = THREE.ClampToEdgeWrapping;
    tex.wrapT = THREE.ClampToEdgeWrapping;
    tex.generateMipmaps = false;
    return tex;
  }, [width, height]);
  useLayoutEffect(() => () => visTex.dispose(), [visTex]);

  // DataTexture and shader uniforms are imperative WebGL resources.
  /* eslint-disable react-hooks/immutability */
  useEffect(() => {
    const pw = width + 2;
    const ph = height + 2;
    const data = visTex.image.data as Uint8Array;
    if (visibleTiles == null) {
      data.fill(255);
      visTex.needsUpdate = true;
      return;
    }
    const visSet = new Set(visibleTiles.map((t) => `${t.x},${t.y}`));
    for (let py = 0; py < ph; py += 1) {
      const sy = Math.min(height - 1, Math.max(0, py - 1));
      for (let px = 0; px < pw; px += 1) {
        const sx = Math.min(width - 1, Math.max(0, px - 1));
        const vis = visSet.has(`${sx},${sy}`);
        const idx = (py * pw + px) * 4;
        data[idx] = vis ? 255 : 0;
        data[idx + 1] = vis ? 255 : 0;
        data[idx + 2] = 0;
        data[idx + 3] = 255;
      }
    }
    visTex.needsUpdate = true;
  }, [visTex, width, height, visibleTiles]);

  const uniforms = useMemo(
    () => ({
      uTime: { value: 1.0 },
      uOpacity: { value: look.ground.mist.opacity },
      uMapSize: { value: new THREE.Vector2(width, height) },
      uTileSize: { value: TILE_SIZE },
      uMarginTiles: { value: look.ground.marginTiles },
      uMistColor: { value: new THREE.Color("#6b7478") },
      uFogMistColor: { value: new THREE.Color("#161b20") },
      uFogMistOpacity: { value: look.overlays.fog.mistOpacity },
      uFogEnabled: { value: visibleTiles != null ? 1 : 0 },
      uVisTex: { value: visTex },
      uNoiseTex: { value: getSharedSeamlessNoiseTexture() },
    }),
    // eslint-disable-next-line react-hooks/exhaustive-deps
    [width, height, visTex],
  );

  useLayoutEffect(() => {
    meshRef.current?.layers.set(GROUND_LAYER);
  }, []);

  useFrame(({ clock }) => {
    if (!matRef.current) return;
    uniforms.uTime.value = getVisualTime(clock.elapsedTime);
    uniforms.uOpacity.value = look.ground.mist.opacity;
    uniforms.uMarginTiles.value = look.ground.marginTiles;
    uniforms.uFogMistOpacity.value = look.overlays.fog.mistOpacity;
    uniforms.uFogEnabled.value = visibleTiles != null ? 1 : 0;
  });
  /* eslint-enable react-hooks/immutability */

  const totalW = (width + look.ground.marginTiles * 2) * TILE_SIZE;
  const totalH = (height + look.ground.marginTiles * 2) * TILE_SIZE;
  const yHeight = look.ground.mist.heightTiles * TILE_SIZE;

  if (look.ground.mist.opacity <= 0.001 && visibleTiles == null) return null;

  return (
    <mesh
      ref={meshRef}
      position={[0, yHeight, 0]}
      rotation={[-Math.PI / 2, 0, 0]}
      renderOrder={20}
      raycast={() => {}}
    >
      <planeGeometry args={[totalW, totalH]} />
      <shaderMaterial
        ref={matRef}
        uniforms={uniforms}
        vertexShader={AMBIENT_MIST_VERT}
        fragmentShader={AMBIENT_MIST_FRAG}
        transparent
        depthWrite={false}
      />
    </mesh>
  );
}

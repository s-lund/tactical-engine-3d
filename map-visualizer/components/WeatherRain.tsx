"use client";

import { useFrame } from "@react-three/fiber";
import { useLayoutEffect, useMemo, useRef } from "react";
import * as THREE from "three";

import { SPRITE_LAYER } from "@/components/LayeredRenderPass";
import { gridToWorld, TILE_SIZE } from "@/lib/gridCoords";
import type { AmbientProfileId, LookConfig } from "@/lib/look.config";
import { seededFloat } from "@/lib/seededRandom";
import type { Vec2 } from "@/lib/types";
import { getVisualTime } from "@/lib/visualClock";

const MAX_RAIN_DROPS = 320;
const FALL_HEIGHT = 4.4;

const RAIN_VERT = /* glsl */ `
attribute vec3 aOrigin;
attribute vec3 aSeed; // x = phase, y = speed scale, z = streak length scale

uniform float uTime;
uniform vec3 uCamRight;
uniform vec2 uWindDrift;
uniform float uStreakWidth;
uniform float uStreakLength;

varying vec2 vUv;
varying float vFade;

void main() {
  vUv = uv;
  float speed = 6.2 + aSeed.y * 3.2;
  float cycle = fract(uTime * (speed / ${FALL_HEIGHT.toFixed(1)}) + aSeed.x);
  float dropY = (1.0 - cycle) * ${FALL_HEIGHT.toFixed(1)};

  // Gentle consistent borderland wind slant so streaks read naturally across all 4 Q/E yaws.
  vec3 windVec = vec3(uWindDrift.x, -1.0, uWindDrift.y);
  vec3 dirDown = normalize(windVec);
  vec3 center = aOrigin + vec3(uWindDrift.x * (cycle * 1.15), dropY, uWindDrift.y * (cycle * 1.15));

  float halfW = uStreakWidth * (0.78 + aSeed.z * 0.42);
  float len = uStreakLength * (0.75 + aSeed.z * 0.48);

  // Orient quad vertically along slanted drop direction and horizontally facing camera right.
  vec3 worldPos = center
    + uCamRight * (position.x * halfW)
    + (-dirDown) * (position.y * len);

  // Softly fade in high overhead and dissolve cleanly right at the mud surface.
  vFade = smoothstep(0.0, 0.14, cycle) * (1.0 - smoothstep(0.88, 1.0, cycle));

  gl_Position = projectionMatrix * viewMatrix * vec4(worldPos, 1.0);
}
`;

const RAIN_FRAG = /* glsl */ `
uniform vec3 uRainColor;
uniform float uOpacity;

varying vec2 vUv;
varying float vFade;

void main() {
  // Tapered rain streak: crisp thin core, soft fading tail toward top.
  float horiz = 1.0 - smoothstep(0.0, 0.5, abs(vUv.x - 0.5));
  float vert = smoothstep(0.0, 0.25, vUv.y) * (1.0 - smoothstep(0.45, 1.0, vUv.y));
  float alpha = horiz * vert * vFade * uOpacity;
  if (alpha < 0.006) discard;
  gl_FragColor = vec4(uRainColor, alpha);
}
`;

export interface WeatherRainProps {
  width: number;
  height: number;
  look: LookConfig;
  profileId: AmbientProfileId;
  visibleTiles?: Vec2[] | null;
}

/**
 * Phase 8 GPU-instanced slanted borderland rain streaks (`blackmarsh-rain` / `?tune=1`).
 *
 * Strictly deterministic pure function of `(uTime, seed)` so `?visualQA=1` produces
 * byte-identical frames. Spawns exclusively over visible tiles when Fog of War is active
 * (Readability Item 7: zero hidden-area information leaks) and renders nothing when dry.
 */
export function WeatherRain({
  width,
  height,
  look,
  profileId,
  visibleTiles,
}: WeatherRainProps) {
  const meshRef = useRef<THREE.Mesh>(null);
  const intensity =
    profileId === "interior-dim" ? 0 : Math.max(0, Math.min(1, look.weather.rainIntensity));

  const visibleKey = useMemo(() => {
    if (visibleTiles == null) return "all";
    return `${visibleTiles.length}:${visibleTiles[0]?.x ?? 0},${visibleTiles[0]?.y ?? 0}`;
  }, [visibleTiles]);

  const geometry = useMemo(() => {
    const base = new THREE.PlaneGeometry(2, 1);
    const geo = new THREE.InstancedBufferGeometry();
    geo.index = base.index;
    geo.attributes.position = base.attributes.position;
    geo.attributes.uv = base.attributes.uv;

    const tilePool: Vec2[] = [];
    if (visibleTiles != null) {
      for (const t of visibleTiles) tilePool.push(t);
    } else {
      for (let y = -1; y <= height; y += 1) {
        for (let x = -1; x <= width; x += 1) {
          tilePool.push({ x, y });
        }
      }
    }

    const origins = new Float32Array(MAX_RAIN_DROPS * 3);
    const seeds = new Float32Array(MAX_RAIN_DROPS * 3);
    const count = tilePool.length > 0 ? MAX_RAIN_DROPS : 0;

    for (let i = 0; i < count; i += 1) {
      const key = `rain:${width}x${height}:${visibleKey}:${i}`;
      const pick = Math.floor(seededFloat(`${key}:tile`) * tilePool.length);
      const tile = tilePool[Math.min(tilePool.length - 1, pick)];
      const [wx, , wz] = gridToWorld(tile.x, tile.y, width, height);
      origins[i * 3] = wx + (seededFloat(`${key}:ox`) - 0.5) * TILE_SIZE * 1.15;
      origins[i * 3 + 1] = 0;
      origins[i * 3 + 2] = wz + (seededFloat(`${key}:oz`) - 0.5) * TILE_SIZE * 1.15;
      seeds[i * 3] = seededFloat(`${key}:ph`);
      seeds[i * 3 + 1] = seededFloat(`${key}:sp`);
      seeds[i * 3 + 2] = seededFloat(`${key}:sz`);
    }

    geo.setAttribute("aOrigin", new THREE.InstancedBufferAttribute(origins, 3));
    geo.setAttribute("aSeed", new THREE.InstancedBufferAttribute(seeds, 3));
    geo.instanceCount = count;
    base.dispose();
    return geo;
  }, [width, height, visibleTiles, visibleKey]);

  const material = useMemo(
    () =>
      new THREE.ShaderMaterial({
        vertexShader: RAIN_VERT,
        fragmentShader: RAIN_FRAG,
        uniforms: {
          uTime: { value: 1.0 },
          uCamRight: { value: new THREE.Vector3(1, 0, 0) },
          uWindDrift: { value: new THREE.Vector2(0.18, 0.10) },
          uStreakWidth: { value: 0.015 },
          uStreakLength: { value: 0.56 },
          uRainColor: { value: new THREE.Color("#A8B4BC") },
          uOpacity: { value: 0.20 },
        },
        transparent: true,
        depthTest: false,
        depthWrite: false,
        toneMapped: false,
        side: THREE.DoubleSide,
      }),
    [],
  );

  const camRightScratch = useMemo(() => new THREE.Vector3(), []);
  const rainBaseTint = useMemo(() => new THREE.Color("#B4C2CA"), []);

  useLayoutEffect(() => {
    if (meshRef.current) meshRef.current.layers.set(SPRITE_LAYER);
    return () => {
      geometry.dispose();
    };
  }, [geometry]);

  useLayoutEffect(() => {
    return () => {
      material.dispose();
    };
  }, [material]);

  /* eslint-disable react-hooks/immutability */
  useFrame(({ clock, camera }) => {
    const mesh = meshRef.current;
    if (!mesh) return;
    mesh.layers.set(SPRITE_LAYER);
    const active = Math.round(MAX_RAIN_DROPS * intensity);
    geometry.instanceCount = Math.max(0, Math.min(MAX_RAIN_DROPS, active));

    camRightScratch.set(1, 0, 0).applyQuaternion(camera.quaternion).normalize();
    material.uniforms.uTime.value = getVisualTime(clock.elapsedTime);
    (material.uniforms.uCamRight.value as THREE.Vector3).copy(camRightScratch);
    material.uniforms.uOpacity.value = 0.09 + intensity * 0.15;
    (material.uniforms.uRainColor.value as THREE.Color)
      .set(look.light.key.color)
      .lerp(rainBaseTint, 0.55);
  });
  /* eslint-enable react-hooks/immutability */

  if (intensity <= 0.01) return null;

  return (
    <mesh
      ref={meshRef}
      geometry={geometry}
      material={material}
      renderOrder={14}
      frustumCulled={false}
      raycast={() => {}}
    />
  );
}

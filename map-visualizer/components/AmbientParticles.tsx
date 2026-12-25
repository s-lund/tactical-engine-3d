"use client";

import { useFrame } from "@react-three/fiber";
import { useLayoutEffect, useMemo, useRef } from "react";
import * as THREE from "three";

import { SPRITE_LAYER } from "@/components/LayeredRenderPass";
import { gridToWorld, TILE_SIZE } from "@/lib/gridCoords";
import type { AmbientProfileId, LookConfig } from "@/lib/look.config";
import { seededFloat } from "@/lib/seededRandom";
import type { AreaEffect, Unit, Vec2 } from "@/lib/types";
import { getVisualTime } from "@/lib/visualClock";

const PARTICLE_VERT = /* glsl */ `
attribute vec3 aSeed;
attribute float aKind; // 0 = ash/dust mote, 1 = marsh midge, 2 = rising fire ember
attribute float aSize;
uniform float uTime;
uniform float uPixelRatio;
uniform float uZoom;
varying float vKind;
varying float vAlpha;

void main() {
  vKind = aKind;
  vec3 pos = position;
  float phase = aSeed.x * 6.283185;
  float speed = 0.35 + aSeed.y * 0.65;

  if (aKind > 1.5) {
    // Rising glowing ember from visible torch / brazier / burning web.
    float cycle = fract(uTime * (0.28 + aSeed.y * 0.25) + aSeed.z);
    pos.y += cycle * 2.6;
    pos.x += sin(uTime * 2.1 + phase + cycle * 4.0) * 0.28;
    pos.z += cos(uTime * 1.8 + phase * 1.3 + cycle * 3.5) * 0.28;
    vAlpha = sin(cycle * 3.14159) * 0.95;
  } else if (aKind > 0.5) {
    // Marsh midge hovering tightly above water / wet mud patches.
    pos.x += sin(uTime * 1.6 * speed + phase) * 0.42;
    pos.z += cos(uTime * 1.9 * speed + phase * 1.7) * 0.42;
    pos.y += sin(uTime * 2.4 * speed + phase * 0.8) * 0.16;
    vAlpha = 0.42 + 0.25 * sin(uTime * 2.0 + phase);
  } else {
    // Drifting borderland ash / interior dust mote on slow coherent wind.
    float drift = uTime * (0.24 + aSeed.y * 0.18);
    pos.x += sin(drift + phase) * 0.95 + mod(drift * 0.35 + aSeed.z * 4.0, 4.0) - 2.0;
    pos.z += cos(drift * 0.82 + phase * 1.4) * 0.72;
    pos.y += sin(drift * 1.15 + phase * 0.7) * 0.28;
    vAlpha = 0.20 + 0.16 * sin(uTime * 0.9 + phase);
  }

  vec4 mvPos = modelViewMatrix * vec4(pos, 1.0);
  gl_Position = projectionMatrix * mvPos;
  float zoomScale = clamp(uZoom / 29.0, 0.65, 1.55);
  gl_PointSize = aSize * zoomScale * uPixelRatio;
}
`;

const PARTICLE_FRAG = /* glsl */ `
uniform vec3 uAshColor;
uniform vec3 uMidgeColor;
uniform vec3 uEmberColor;
varying float vKind;
varying float vAlpha;

void main() {
  vec2 d = gl_PointCoord - vec2(0.5);
  float r = length(d);
  if (r > 0.5) discard;
  float soft = smoothstep(0.5, 0.1, r);

  vec3 col = uAshColor;
  if (vKind > 1.5) {
    // HDR emissive ember so Bloom gives fire motes a warm halo.
    col = uEmberColor * 2.1;
  } else if (vKind > 0.5) {
    col = uMidgeColor;
  }
  gl_FragColor = vec4(col, soft * vAlpha);
}
`;

export interface AmbientParticlesProps {
  width: number;
  height: number;
  look: LookConfig;
  profileId: AmbientProfileId;
  units: Unit[];
  areas: AreaEffect[];
  waterTiles: Vec2[];
  visibleTiles?: Vec2[] | null;
  supportHeights?: Record<string, number>;
  darkWithoutLight?: boolean;
}

/**
 * Pure GPU-function living atmosphere particles (Phase 5):
 * - blackmarsh-dusk: drifting ash/pollen motes + marsh midges over water + fire embers
 * - interior-dim: floating warm dust motes + fire embers from lit torches/lanterns
 *
 * Strictly deterministic at t=1.0 under `?visualQA=1`, zero CPU loop, zero hidden-tile leaks.
 */
export function AmbientParticles({
  width,
  height,
  look,
  profileId,
  units,
  areas,
  waterTiles,
  visibleTiles,
  supportHeights,
  darkWithoutLight = false,
}: AmbientParticlesProps) {
  const pointsRef = useRef<THREE.Points>(null);

  const visibleSet = useMemo(() => {
    if (visibleTiles == null) return null;
    const set = new Set<string>();
    for (const t of visibleTiles) set.add(`${t.x},${t.y}`);
    return set;
  }, [visibleTiles]);

  const geometry = useMemo(() => {
    const isVisible = (x: number, y: number): boolean =>
      visibleSet === null || visibleSet.has(`${x},${y}`);

    const fireAnchors: [number, number, number][] = [];
    for (const u of units) {
      if (u.concealed || !isVisible(u.position.x, u.position.y)) continue;
      const hasLight = u.carried_light && Object.keys(u.carried_light).length > 0;
      if (hasLight || u.kind === "hanging_lantern") {
        const [wx, , wz] = gridToWorld(u.position.x, u.position.y, width, height);
        fireAnchors.push([wx, u.kind === "hanging_lantern" ? 1.8 : 1.0, wz]);
      }
    }
    for (const area of areas) {
      if (area.ability_id === "flaming_sphere" && isVisible(area.origin.x, area.origin.y)) {
        const [wx, , wz] = gridToWorld(area.origin.x, area.origin.y, width, height);
        fireAnchors.push([wx, 0.7, wz]);
      }
      if (area.ability_id === "web" && area.burning_tiles) {
        for (const key of Object.keys(area.burning_tiles)) {
          const [xs, ys] = key.split(",");
          const tx = Number(xs);
          const ty = Number(ys);
          if (Number.isFinite(tx) && Number.isFinite(ty) && isVisible(tx, ty)) {
            const [wx, , wz] = gridToWorld(tx, ty, width, height);
            fireAnchors.push([wx, 0.35, wz]);
          }
        }
      }
    }

    const visiblePool: Vec2[] = [];
    const isFloorTile = (x: number, y: number): boolean => (supportHeights?.[`${x},${y}`] ?? 0) <= 0;
    if (visibleSet !== null) {
      for (const t of visibleTiles ?? []) {
        if (isFloorTile(t.x, t.y)) visiblePool.push(t);
      }
    } else {
      for (let y = 0; y < height; y += 1) {
        for (let x = 0; x < width; x += 1) {
          if (isFloorTile(x, y)) visiblePool.push({ x, y });
        }
      }
    }

    const visibleWater = waterTiles.filter((t) => isVisible(t.x, t.y));
    const totalBudget = darkWithoutLight
      ? Math.min(18, Math.floor(look.juice.particles.ambientCount * 0.25))
      : Math.max(20, Math.min(140, look.juice.particles.ambientCount));

    const emberCount = fireAnchors.length > 0 ? Math.min(24, fireAnchors.length * 6) : 0;
    const midgeCount =
      profileId !== "interior-dim" && visibleWater.length > 0
        ? Math.min(18, Math.floor(totalBudget * 0.24))
        : 0;
    const ashCount = Math.max(0, totalBudget - emberCount - midgeCount);
    const total = visiblePool.length > 0 ? ashCount + midgeCount + emberCount : emberCount;

    const positions = new Float32Array(Math.max(1, total) * 3);
    const seeds = new Float32Array(Math.max(1, total) * 3);
    const kinds = new Float32Array(Math.max(1, total));
    const sizes = new Float32Array(Math.max(1, total));

    let ptr = 0;
    const push = (
      x: number,
      y: number,
      z: number,
      kind: number,
      size: number,
      key: string,
    ) => {
      positions[ptr * 3] = x;
      positions[ptr * 3 + 1] = y;
      positions[ptr * 3 + 2] = z;
      seeds[ptr * 3] = seededFloat(`${key}:s0`);
      seeds[ptr * 3 + 1] = seededFloat(`${key}:s1`);
      seeds[ptr * 3 + 2] = seededFloat(`${key}:s2`);
      kinds[ptr] = kind;
      sizes[ptr] = size;
      ptr += 1;
    };

    // 1. Drifting borderland ash / interior dust motes.
    if (visiblePool.length > 0) {
      for (let i = 0; i < ashCount; i += 1) {
        const key = `ash:${width}x${height}:${profileId}:${i}`;
        const pick = Math.floor(seededFloat(`${key}:tile`) * visiblePool.length);
        const tile = visiblePool[Math.min(visiblePool.length - 1, pick)];
        const [wx, , wz] = gridToWorld(tile.x, tile.y, width, height);
        const ox = (seededFloat(`${key}:ox`) - 0.5) * TILE_SIZE;
        const oz = (seededFloat(`${key}:oz`) - 0.5) * TILE_SIZE;
        const oy = 0.45 + seededFloat(`${key}:oy`) * 2.2;
        const size =
          profileId === "interior-dim"
            ? 1.7 + seededFloat(`${key}:sz`) * 1.4
            : 2.0 + seededFloat(`${key}:sz`) * 1.8;
        push(wx + ox, oy, wz + oz, 0, size, key);
      }

      // 2. Marsh midges over water tiles.
      for (let i = 0; i < midgeCount; i += 1) {
        const key = `midge:${width}x${height}:${i}`;
        const pick = Math.floor(seededFloat(`${key}:tile`) * visibleWater.length);
        const tile = visibleWater[Math.min(visibleWater.length - 1, pick)];
        const [wx, , wz] = gridToWorld(tile.x, tile.y, width, height);
        const ox = (seededFloat(`${key}:ox`) - 0.5) * TILE_SIZE;
        const oz = (seededFloat(`${key}:oz`) - 0.5) * TILE_SIZE;
        const oy = 0.25 + seededFloat(`${key}:oy`) * 0.55;
        push(wx + ox, oy, wz + oz, 1, 2.0 + seededFloat(`${key}:sz`) * 1.4, key);
      }
    }

    // 3. Rising glowing fire embers.
    for (let i = 0; i < emberCount; i += 1) {
      const key = `ember:${i}`;
      const [fx, fy, fz] = fireAnchors[i % fireAnchors.length];
      const ox = (seededFloat(`${key}:ox`) - 0.5) * 0.35;
      const oz = (seededFloat(`${key}:oz`) - 0.5) * 0.35;
      push(fx + ox, fy, fz + oz, 2, 2.8 + seededFloat(`${key}:sz`) * 2.2, key);
    }

    const geo = new THREE.BufferGeometry();
    geo.setAttribute("position", new THREE.BufferAttribute(positions, 3));
    geo.setAttribute("aSeed", new THREE.BufferAttribute(seeds, 3));
    geo.setAttribute("aKind", new THREE.BufferAttribute(kinds, 1));
    geo.setAttribute("aSize", new THREE.BufferAttribute(sizes, 1));
    geo.setDrawRange(0, ptr);
    return geo;
  }, [
    width,
    height,
    profileId,
    units,
    areas,
    waterTiles,
    visibleTiles,
    visibleSet,
    supportHeights,
    look.juice.particles.ambientCount,
    darkWithoutLight,
  ]);

  const material = useMemo(
    () =>
      new THREE.ShaderMaterial({
        vertexShader: PARTICLE_VERT,
        fragmentShader: PARTICLE_FRAG,
        uniforms: {
          uTime: { value: 1.0 },
          uPixelRatio: { value: 1.0 },
          uZoom: { value: 29.0 },
          uAshColor: { value: new THREE.Color(look.palette.textSecondary) },
          uMidgeColor: { value: new THREE.Color(look.palette.reed) },
          uEmberColor: { value: new THREE.Color(look.palette.ember) },
        },
        transparent: true,
        depthTest: false,
        depthWrite: false,
        toneMapped: false,
      }),
    // Uniform colors sync in useFrame.
    // eslint-disable-next-line react-hooks/exhaustive-deps
    [],
  );

  useLayoutEffect(() => {
    if (pointsRef.current) pointsRef.current.layers.set(SPRITE_LAYER);
    return () => {
      geometry.dispose();
    };
  }, [geometry]);

  useLayoutEffect(() => {
    return () => {
      material.dispose();
    };
  }, [material]);

  useFrame(({ clock, camera, gl }) => {
    const points = pointsRef.current;
    if (!points) return;
    points.layers.set(SPRITE_LAYER);
    const mat = points.material as THREE.ShaderMaterial;
    mat.uniforms.uTime.value = getVisualTime(clock.elapsedTime);
    mat.uniforms.uPixelRatio.value = Math.min(2, gl.getPixelRatio());
    if (camera instanceof THREE.OrthographicCamera) {
      mat.uniforms.uZoom.value = camera.zoom;
    }
    (mat.uniforms.uAshColor.value as THREE.Color).set(
      profileId === "interior-dim" ? look.palette.textPrimary : look.palette.textSecondary,
    );
    (mat.uniforms.uMidgeColor.value as THREE.Color).set(look.palette.reed);
    (mat.uniforms.uEmberColor.value as THREE.Color).set(look.palette.ember);
  });

  return (
    <points
      ref={pointsRef}
      geometry={geometry}
      material={material}
      renderOrder={13}
      frustumCulled={false}
      raycast={() => {}}
    />
  );
}

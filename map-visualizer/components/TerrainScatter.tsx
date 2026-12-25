"use client";

import { useFrame } from "@react-three/fiber";
import { useLayoutEffect, useMemo, useRef } from "react";
import * as THREE from "three";

import { gridToWorld, TILE_SIZE } from "@/lib/gridCoords";
import { GROUND_LAYER } from "@/components/LayeredRenderPass";
import type { AmbientProfileId, LookConfig } from "@/lib/look.config";
import { createSeededRng, hashTile, seededTileFloat } from "@/lib/seededRandom";
import type { Unit, Vec2 } from "@/lib/types";
import { footprintSize } from "@/lib/types";
import { getVisualTime } from "@/lib/visualClock";

const MAX_CLEARED_UNITS = 24;

/** Build a low crossed-blade grass/reed tuft geometry with base at y=0 and height=1. */
function makeTuftGeometry(): THREE.BufferGeometry {
  const positions: number[] = [];
  const normals: number[] = [];
  const uvs: number[] = [];

  const addBlade = (angle: number, lean: number, width: number, height: number, offsetX: number, offsetZ: number) => {
    const c = Math.cos(angle);
    const s = Math.sin(angle);
    const hw = width * 0.5;
    const tipX = offsetX + Math.sin(angle + 0.5) * lean;
    const tipZ = offsetZ + Math.cos(angle + 0.5) * lean;

    const p0: [number, number, number] = [offsetX - c * hw, 0, offsetZ - s * hw];
    const p1: [number, number, number] = [offsetX + c * hw, 0, offsetZ + s * hw];
    const p2: [number, number, number] = [tipX, height, tipZ];

    // Both sides so tufts stay visible at any Q/E camera yaw.
    positions.push(...p0, ...p1, ...p2, ...p1, ...p0, ...p2);
    for (let i = 0; i < 6; i += 1) normals.push(0, 1, 0);
    uvs.push(0, 0, 1, 0, 0.5, 1, 1, 0, 0, 0, 0.5, 1);
  };

  addBlade(0.0, 0.08, 0.12, 1.0, -0.04, 0.02);
  addBlade(1.05, 0.1, 0.11, 0.85, 0.05, -0.02);
  addBlade(2.15, 0.09, 0.1, 0.72, 0.0, 0.04);

  const geo = new THREE.BufferGeometry();
  geo.setAttribute("position", new THREE.Float32BufferAttribute(positions, 3));
  geo.setAttribute("normal", new THREE.Float32BufferAttribute(normals, 3));
  geo.setAttribute("uv", new THREE.Float32BufferAttribute(uvs, 2));
  return geo;
}

interface ScatterProps {
  width: number;
  height: number;
  look: LookConfig;
  profileId: AmbientProfileId;
  units: Unit[];
  voidTiles: Vec2[];
  waterTiles: Vec2[];
  visibleTiles: Vec2[] | null | undefined;
  supportHeights?: Record<string, number>;
}

/**
 * GPU-instanced low autumn grass tufts, reeds, and pebbles on outdoor maps.
 * Seeded deterministically from tile coordinates; vertex shader sways tips in
 * the wind (frozen in visualQA) and smoothly clears scatter within 0.35 tiles
 * of every unit's feet so silhouettes stay crisp.
 */
export function TerrainScatter({
  width,
  height,
  look,
  profileId,
  units,
  voidTiles,
  waterTiles,
  visibleTiles,
  supportHeights,
}: ScatterProps) {
  const isInterior = profileId === "interior-dim";

  const tuftGeo = useMemo(() => makeTuftGeometry(), []);
  const pebbleGeo = useMemo(() => {
    const geo = new THREE.DodecahedronGeometry(0.08, 0);
    geo.scale(1.3, 0.45, 1.0);
    geo.translate(0, 0.025, 0);
    return geo;
  }, []);

  useLayoutEffect(() => {
    return () => {
      tuftGeo.dispose();
      pebbleGeo.dispose();
    };
  }, [tuftGeo, pebbleGeo]);

  const windUniforms = useMemo(
    () => ({
      uTime: { value: 1.0 },
      uWindAmp: { value: look.ground.windAmplitudeTiles * TILE_SIZE },
      uWindHz: { value: look.ground.windHz },
      uClearRadius: { value: look.ground.scatter.clearRadiusTiles * TILE_SIZE },
      uUnitCount: { value: 0 },
      uUnitPositions: {
        value: Array.from({ length: MAX_CLEARED_UNITS }, () => new THREE.Vector2(999, 999)),
      },
    }),
    // eslint-disable-next-line react-hooks/exhaustive-deps
    [],
  );

  const tuftMaterial = useMemo(() => {
    const mat = new THREE.MeshStandardMaterial({
      color: "#ffffff",
      emissive: new THREE.Color("#222016"),
      emissiveIntensity: 0.42,
      roughness: 0.92,
      metalness: 0.0,
      side: THREE.FrontSide,
    });
    mat.onBeforeCompile = (shader) => {
      shader.uniforms.uTime = windUniforms.uTime;
      shader.uniforms.uWindAmp = windUniforms.uWindAmp;
      shader.uniforms.uWindHz = windUniforms.uWindHz;
      shader.uniforms.uClearRadius = windUniforms.uClearRadius;
      shader.uniforms.uUnitCount = windUniforms.uUnitCount;
      shader.uniforms.uUnitPositions = windUniforms.uUnitPositions;

      shader.vertexShader =
        `
        uniform float uTime;
        uniform float uWindAmp;
        uniform float uWindHz;
        uniform float uClearRadius;
        uniform int uUnitCount;
        uniform vec2 uUnitPositions[${MAX_CLEARED_UNITS}];
      ` + shader.vertexShader;

      shader.vertexShader = shader.vertexShader.replace(
        "#include <begin_vertex>",
        `#include <begin_vertex>
        vec3 instOrigin = vec3(0.0);
        #ifdef USE_INSTANCING
          instOrigin = (modelMatrix * instanceMatrix * vec4(0.0, 0.0, 0.0, 1.0)).xyz;
        #endif
        float footClear = 1.0;
        for (int i = 0; i < ${MAX_CLEARED_UNITS}; i++) {
          if (i >= uUnitCount) break;
          float d = length(instOrigin.xz - uUnitPositions[i]);
          footClear = min(footClear, smoothstep(uClearRadius * 0.55, uClearRadius * 1.15, d));
        }
        transformed *= footClear;
        float sway = sin(uTime * uWindHz * 6.283185 + instOrigin.x * 0.9 + instOrigin.z * 0.7);
        transformed.x += uv.y * uv.y * sway * uWindAmp * 2.5;
        transformed.z += uv.y * uv.y * sway * uWindAmp * 1.4;
        `,
      );
    };
    mat.customProgramCacheKey = () => "terrain-scatter-tuft-v1";
    return mat;
  }, [windUniforms]);

  const pebbleMaterial = useMemo(
    () =>
      new THREE.MeshStandardMaterial({
        color: "#ffffff",
        roughness: 0.88,
        metalness: 0.05,
      }),
    [],
  );

  useLayoutEffect(() => {
    return () => {
      tuftMaterial.dispose();
      pebbleMaterial.dispose();
    };
  }, [tuftMaterial, pebbleMaterial]);

  const { tufts, pebbles } = useMemo(() => {
    if (isInterior) return { tufts: [], pebbles: [] };

    const voidSet = new Set(voidTiles.map((t) => `${t.x},${t.y}`));
    const waterSet = new Set(waterTiles.map((t) => `${t.x},${t.y}`));
    const visibleSet =
      visibleTiles != null ? new Set(visibleTiles.map((t) => `${t.x},${t.y}`)) : null;

    const maxH = look.ground.scatter.maxHeightTiles * TILE_SIZE;
    const density = look.ground.scatter.density;
    const pad = 2;

    const paletteTuft = [
      new THREE.Color(look.palette.deadGrass).multiplyScalar(1.48),
      new THREE.Color(look.palette.reed).multiplyScalar(1.38),
      new THREE.Color(look.palette.moss).multiplyScalar(1.55),
    ];
    const palettePebble = [
      new THREE.Color(look.palette.stone).multiplyScalar(1.12),
      new THREE.Color(look.palette.dryMud).multiplyScalar(1.18),
      new THREE.Color(look.palette.stoneDark).multiplyScalar(1.25),
    ];

    const tuftList: { x: number; z: number; sx: number; sy: number; rot: number; color: THREE.Color }[] = [];
    const pebbleList: { x: number; z: number; s: number; rot: number; color: THREE.Color }[] = [];

    for (let ty = -pad; ty < height + pad; ty += 1) {
      for (let tx = -pad; tx < width + pad; tx += 1) {
        const key = `${tx},${ty}`;
        const clampedX = Math.max(0, Math.min(width - 1, tx));
        const clampedY = Math.max(0, Math.min(height - 1, ty));
        if (voidSet.has(key) || waterSet.has(key) || waterSet.has(`${clampedX},${clampedY}`)) {
          continue;
        }
        if ((supportHeights?.[key] ?? 0) > 0) continue;
        // Skip hidden tiles under Fog of War so scatter never pokes brightly through dark fog.
        if (visibleSet !== null && !visibleSet.has(key)) continue;

        const rng = createSeededRng(hashTile(tx, ty, width * 31 + height));
        const [wx, , wz] = gridToWorld(tx, ty, width, height);
        const inside = tx >= 0 && ty >= 0 && tx < width && ty < height;

        // Cluster grass/reed tufts along verge and grassier zones so central tracks stay clean.
        const edgeDist = Math.min(tx, ty, width - 1 - tx, height - 1 - ty);
        const onVerge = !inside || edgeDist <= 2;
        const tuftRolls = Math.round((onVerge ? 3 : 1) * density);
        for (let k = 0; k < tuftRolls; k += 1) {
          if (rng() > (onVerge ? 0.58 : 0.24)) continue;
          const ox = (rng() - 0.5) * TILE_SIZE * 0.86;
          const oz = (rng() - 0.5) * TILE_SIZE * 0.86;
          const hScale = maxH * (0.65 + rng() * 0.35);
          const wScale = 0.95 + rng() * 0.65;
          const colPick = paletteTuft[
            Math.floor(seededTileFloat(tx + k, ty, 503) * paletteTuft.length)
          ]
            .clone()
            .multiplyScalar(0.92 + rng() * 0.24);
          tuftList.push({
            x: wx + ox,
            z: wz + oz,
            sx: wScale,
            sy: hScale,
            rot: rng() * Math.PI * 2,
            color: colPick,
          });
        }

        if (inside && rng() < 0.08 * density) {
          const ox = (rng() - 0.5) * TILE_SIZE * 0.82;
          const oz = (rng() - 0.5) * TILE_SIZE * 0.82;
          const colPick = palettePebble[Math.floor(rng() * palettePebble.length)]
            .clone()
            .multiplyScalar(0.9 + rng() * 0.22);
          pebbleList.push({
            x: wx + ox,
            z: wz + oz,
            s: 0.65 + rng() * 0.65,
            rot: rng() * Math.PI * 2,
            color: colPick,
          });
        }
      }
    }

    return { tufts: tuftList, pebbles: pebbleList };
  }, [
    isInterior,
    width,
    height,
    voidTiles,
    waterTiles,
    visibleTiles,
    supportHeights,
    look.ground.scatter.maxHeightTiles,
    look.ground.scatter.density,
    look.palette.moss,
    look.palette.deadGrass,
    look.palette.reed,
    look.palette.stone,
    look.palette.stoneDark,
    look.palette.dryMud,
  ]);

  const tuftRef = useRef<THREE.InstancedMesh>(null);
  const pebbleRef = useRef<THREE.InstancedMesh>(null);
  const dummy = useMemo(() => new THREE.Object3D(), []);

  useLayoutEffect(() => {
    const tMesh = tuftRef.current;
    if (tMesh) {
      tMesh.layers.set(GROUND_LAYER);
      for (let i = 0; i < tufts.length; i += 1) {
        const item = tufts[i];
        dummy.position.set(item.x, 0.004, item.z);
        dummy.rotation.set(0, item.rot, 0);
        dummy.scale.set(item.sx, item.sy, item.sx);
        dummy.updateMatrix();
        tMesh.setMatrixAt(i, dummy.matrix);
        tMesh.setColorAt(i, item.color);
      }
      tMesh.count = tufts.length;
      tMesh.instanceMatrix.needsUpdate = true;
      if (tMesh.instanceColor) tMesh.instanceColor.needsUpdate = true;
    }

    const pMesh = pebbleRef.current;
    if (pMesh) {
      pMesh.layers.set(GROUND_LAYER);
      for (let i = 0; i < pebbles.length; i += 1) {
        const item = pebbles[i];
        dummy.position.set(item.x, 0.002, item.z);
        dummy.rotation.set(0, item.rot, 0);
        dummy.scale.set(item.s, item.s, item.s);
        dummy.updateMatrix();
        pMesh.setMatrixAt(i, dummy.matrix);
        pMesh.setColorAt(i, item.color);
      }
      pMesh.count = pebbles.length;
      pMesh.instanceMatrix.needsUpdate = true;
      if (pMesh.instanceColor) pMesh.instanceColor.needsUpdate = true;
    }
  }, [tufts, pebbles, dummy]);

  // Shader uniforms are imperative WebGL resources updated per frame.
  /* eslint-disable react-hooks/immutability */
  useFrame(({ clock }) => {
    windUniforms.uTime.value = getVisualTime(clock.elapsedTime);
    windUniforms.uWindAmp.value = look.ground.windAmplitudeTiles * TILE_SIZE;
    windUniforms.uWindHz.value = look.ground.windHz;
    windUniforms.uClearRadius.value = look.ground.scatter.clearRadiusTiles * TILE_SIZE;

    let count = 0;
    for (const u of units) {
      if (u.concealed || u.controller === "scenery") continue;
      if (count >= MAX_CLEARED_UNITS) break;
      const { w, h } = footprintSize(u);
      const [wx, , wz] = gridToWorld(
        u.position.x + (w - 1) / 2,
        u.position.y + (h - 1) / 2,
        width,
        height,
      );
      windUniforms.uUnitPositions.value[count].set(wx, wz);
      count += 1;
    }
    windUniforms.uUnitCount.value = count;
  });
  /* eslint-enable react-hooks/immutability */

  if (isInterior) return null;

  return (
    <group name="terrain-scatter">
      {tufts.length > 0 ? (
        <instancedMesh
          ref={tuftRef}
          args={[tuftGeo, tuftMaterial, tufts.length]}
          receiveShadow
          raycast={() => {}}
        />
      ) : null}
      {pebbles.length > 0 ? (
        <instancedMesh
          ref={pebbleRef}
          args={[pebbleGeo, pebbleMaterial, pebbles.length]}
          receiveShadow
          raycast={() => {}}
        />
      ) : null}
    </group>
  );
}

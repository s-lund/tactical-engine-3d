"use client";

import { useLayoutEffect, useMemo, useRef } from "react";
import * as THREE from "three";

import { gridToWorld, TILE_SIZE } from "@/lib/gridCoords";
import { GROUND_LAYER } from "@/components/LayeredRenderPass";
import type { Vec2 } from "@/lib/types";

const SHAFT_DEPTH = 2.0 * TILE_SIZE;
const RIM_HEIGHT = 0.08;
const RIM_THICKNESS = 0.14;

/**
 * Recessed 3D stone shaft descending into pure #000000 darkness for authored
 * no-floor `void_tiles` (e.g., Hollowbeck burial shaft in F5).
 * Replaces the flat black plane with visible depth, weathered stone walls,
 * and a subtle mossy stone rim lip.
 */
export function PitShaft({
  voidTiles,
  width,
  height,
  darkWithoutLight = false,
}: {
  voidTiles: Vec2[];
  width: number;
  height: number;
  darkWithoutLight?: boolean;
}) {
  const groupRef = useRef<THREE.Group>(null);

  const wallMaterial = useMemo(() => {
    const mat = new THREE.MeshStandardMaterial({
      color: "#57524a",
      emissive: new THREE.Color("#1d1b18"),
      emissiveIntensity: darkWithoutLight ? 0.06 : 0.55,
      roughness: 0.90,
      metalness: 0.04,
      side: THREE.DoubleSide,
    });
    mat.onBeforeCompile = (shader) => {
      shader.vertexShader =
        `varying vec3 vShaftWorld;\n` +
        shader.vertexShader.replace(
          "#include <begin_vertex>",
          `#include <begin_vertex>\nvec4 shaftWp = modelMatrix * vec4(transformed, 1.0);\nvShaftWorld = shaftWp.xyz;`,
        );
      shader.fragmentShader =
        `varying vec3 vShaftWorld;\n` +
        shader.fragmentShader.replace(
          "#include <color_fragment>",
          `#include <color_fragment>
          float depthFrac = clamp(-vShaftWorld.y / ${SHAFT_DEPTH.toFixed(2)}, 0.0, 1.0);
          // Stone masonry courses descending into the shaft abyss.
          float course = sin(vShaftWorld.y * 10.5) * 0.5 + 0.5;
          float joint = smoothstep(0.06, 0.14, fract(vShaftWorld.y * 2.2));
          float block = smoothstep(0.04, 0.1, fract((vShaftWorld.x + vShaftWorld.z) * 1.1 + floor(vShaftWorld.y * 2.2) * 0.5));
          vec3 stoneTone = mix(vec3(0.16, 0.15, 0.13), vec3(0.42, 0.40, 0.36), joint * block * (0.75 + 0.25 * course));
          diffuseColor.rgb = stoneTone * pow(1.0 - depthFrac, 1.55);
          `,
        );
      shader.fragmentShader = shader.fragmentShader.replace(
        "#include <dithering_fragment>",
        `#include <dithering_fragment>
        float abyssFade = clamp(-vShaftWorld.y / ${(SHAFT_DEPTH * 0.85).toFixed(2)}, 0.0, 1.0);
        gl_FragColor.rgb *= pow(1.0 - abyssFade, 2.0);
        `,
      );
    };
    mat.customProgramCacheKey = () => "pit-shaft-wall-v2";
    return mat;
  }, [darkWithoutLight]);

  const rimMaterial = useMemo(
    () =>
      new THREE.MeshStandardMaterial({
        color: "#524e47",
        roughness: 0.86,
        metalness: 0.05,
      }),
    [],
  );

  const abyssMaterial = useMemo(
    () => new THREE.MeshBasicMaterial({ color: "#000000", toneMapped: false }),
    [],
  );

  useLayoutEffect(() => {
    return () => {
      wallMaterial.dispose();
    };
  }, [wallMaterial]);

  useLayoutEffect(() => {
    return () => {
      rimMaterial.dispose();
      abyssMaterial.dispose();
    };
  }, [rimMaterial, abyssMaterial]);

  const segments = useMemo(() => {
    if (voidTiles.length === 0) return { walls: [], rims: [], floors: [] };
    const voidSet = new Set(voidTiles.map((t) => `${t.x},${t.y}`));
    const walls: { key: string; pos: [number, number, number]; rotY: number }[] = [];
    const rims: { key: string; pos: [number, number, number]; size: [number, number, number] }[] = [];
    const floors: { key: string; pos: [number, number, number] }[] = [];

    const half = TILE_SIZE * 0.5;
    for (const tile of voidTiles) {
      const [wx, , wz] = gridToWorld(tile.x, tile.y, width, height);
      floors.push({ key: `f:${tile.x},${tile.y}`, pos: [wx, -SHAFT_DEPTH + 0.02, wz] });

      // North edge (-Z)
      if (!voidSet.has(`${tile.x},${tile.y - 1}`)) {
        walls.push({ key: `wn:${tile.x},${tile.y}`, pos: [wx, -SHAFT_DEPTH * 0.5, wz - half], rotY: 0 });
        rims.push({
          key: `rn:${tile.x},${tile.y}`,
          pos: [wx, RIM_HEIGHT * 0.5, wz - half - RIM_THICKNESS * 0.35],
          size: [TILE_SIZE + RIM_THICKNESS, RIM_HEIGHT, RIM_THICKNESS],
        });
      }
      // South edge (+Z)
      if (!voidSet.has(`${tile.x},${tile.y + 1}`)) {
        walls.push({ key: `ws:${tile.x},${tile.y}`, pos: [wx, -SHAFT_DEPTH * 0.5, wz + half], rotY: Math.PI });
        rims.push({
          key: `rs:${tile.x},${tile.y}`,
          pos: [wx, RIM_HEIGHT * 0.5, wz + half + RIM_THICKNESS * 0.35],
          size: [TILE_SIZE + RIM_THICKNESS, RIM_HEIGHT, RIM_THICKNESS],
        });
      }
      // West edge (-X)
      if (!voidSet.has(`${tile.x - 1},${tile.y}`)) {
        walls.push({ key: `ww:${tile.x},${tile.y}`, pos: [wx - half, -SHAFT_DEPTH * 0.5, wz], rotY: Math.PI / 2 });
        rims.push({
          key: `rw:${tile.x},${tile.y}`,
          pos: [wx - half - RIM_THICKNESS * 0.35, RIM_HEIGHT * 0.5, wz],
          size: [RIM_THICKNESS, RIM_HEIGHT, TILE_SIZE + RIM_THICKNESS],
        });
      }
      // East edge (+X)
      if (!voidSet.has(`${tile.x + 1},${tile.y}`)) {
        walls.push({ key: `we:${tile.x},${tile.y}`, pos: [wx + half, -SHAFT_DEPTH * 0.5, wz], rotY: -Math.PI / 2 });
        rims.push({
          key: `re:${tile.x},${tile.y}`,
          pos: [wx + half + RIM_THICKNESS * 0.35, RIM_HEIGHT * 0.5, wz],
          size: [RIM_THICKNESS, RIM_HEIGHT, TILE_SIZE + RIM_THICKNESS],
        });
      }
    }
    return { walls, rims, floors };
  }, [voidTiles, width, height]);

  useLayoutEffect(() => {
    groupRef.current?.traverse((obj) => obj.layers.set(GROUND_LAYER));
  }, [segments]);

  if (voidTiles.length === 0) return null;

  return (
    <group ref={groupRef} name="pit-shaft">
      {segments.floors.map((f) => (
        <mesh key={f.key} position={f.pos} rotation={[-Math.PI / 2, 0, 0]} material={abyssMaterial} raycast={() => {}}>
          <planeGeometry args={[TILE_SIZE + 0.04, TILE_SIZE + 0.04]} />
        </mesh>
      ))}
      {segments.walls.map((w) => (
        <mesh key={w.key} position={w.pos} rotation={[0, w.rotY, 0]} material={wallMaterial} receiveShadow raycast={() => {}}>
          <planeGeometry args={[TILE_SIZE + 0.02, SHAFT_DEPTH]} />
        </mesh>
      ))}
      {segments.rims.map((r) => (
        <mesh key={r.key} position={r.pos} material={rimMaterial} castShadow receiveShadow raycast={() => {}}>
          <boxGeometry args={r.size} />
        </mesh>
      ))}
    </group>
  );
}

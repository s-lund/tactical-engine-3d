"use client";

import { useFrame } from "@react-three/fiber";
import { useLayoutEffect, useMemo, useRef } from "react";
import * as THREE from "three";

import { GROUND_LAYER } from "@/components/LayeredRenderPass";
import { gridToWorld, TILE_SIZE } from "@/lib/gridCoords";
import type { Unit, Vec2 } from "@/lib/types";
import { isReducedMotion, isVisualQA } from "@/lib/visualClock";
import { computeCutawayWallKeys, CUTAWAY_WALL_HEIGHT_WORLD } from "@/lib/wallCutaway";

/**
 * Lit, shadow-casting weathered stone masonry for authored 3D `support_heights_feet`
 * ledges and walls (e.g., Blackmarsh Botanical Dwellings in F6).
 *
 * Phase 8 addition: camera-facing tall walls (>= 6 ft, with no perched unit on top)
 * smoothly drop to an architectural cross-section stub across all four Q/E 90-degree
 * camera yaws so foreground masonry never obscures units or interior furniture.
 */
export function MeasuredStructures({
  supportHeights,
  width,
  height,
  units = [],
  footHeights,
  visibleTiles,
}: {
  supportHeights?: Record<string, number>;
  width: number;
  height: number;
  units?: Unit[];
  footHeights?: Record<string, number>;
  visibleTiles?: Vec2[] | null;
}) {
  const groupRef = useRef<THREE.Group>(null);
  const bodyMeshRefs = useRef<Map<string, THREE.Mesh>>(new Map());
  const capMeshRefs = useRef<Map<string, THREE.Mesh>>(new Map());
  const currentHeightsRef = useRef<Map<string, number>>(new Map());

  const entries = useMemo(() => {
    if (!supportHeights) return [];
    const list: { key: string; wx: number; wz: number; hWorld: number; feet: number }[] = [];
    for (const [key, feet] of Object.entries(supportHeights)) {
      if (feet <= 0) continue;
      const [xs, ys] = key.split(",");
      const x = Number(xs);
      const y = Number(ys);
      if (!Number.isFinite(x) || !Number.isFinite(y)) continue;
      const [wx, , wz] = gridToWorld(x, y, width, height);
      list.push({ key, wx, wz, hWorld: (feet * TILE_SIZE) / 5, feet });
    }
    return list;
  }, [supportHeights, width, height]);

  const stoneWallMaterial = useMemo(() => {
    const mat = new THREE.MeshStandardMaterial({
      color: "#ffffff",
      roughness: 0.86,
      metalness: 0.04,
    });
    mat.onBeforeCompile = (shader) => {
      shader.vertexShader =
        `varying vec3 vWallWorldPos;\nvarying vec3 vWallWorldNorm;\n` +
        shader.vertexShader.replace(
          "#include <begin_vertex>",
          `#include <begin_vertex>
          vWallWorldPos = (modelMatrix * vec4(transformed, 1.0)).xyz;
          vWallWorldNorm = normalize(mat3(modelMatrix) * objectNormal);`,
        );
      shader.fragmentShader =
        `varying vec3 vWallWorldPos;\nvarying vec3 vWallWorldNorm;\n
        float wHash(vec2 p) {
          vec3 p3 = fract(vec3(p.xyx) * 0.1031);
          p3 += dot(p3, p3.yzx + 33.33);
          return fract((p3.x + p3.y) * p3.z);
        }
        float wNoise(vec2 p) {
          vec2 i = floor(p); vec2 f = fract(p); f = f * f * (3.0 - 2.0 * f);
          return mix(mix(wHash(i), wHash(i + vec2(1.0, 0.0)), f.x),
                     mix(wHash(i + vec2(0.0, 1.0)), wHash(i + vec2(1.0, 1.0)), f.x), f.y);
        }
        ` +
        shader.fragmentShader.replace(
          "#include <color_fragment>",
          `#include <color_fragment>
          vec3 wn = abs(vWallWorldNorm);
          // Triplanar world-space coordinates for walls and stone floor tops.
          vec2 uvFace = wn.y > 0.65
            ? vWallWorldPos.xz * 0.85
            : (wn.x > wn.z ? vec2(vWallWorldPos.z, vWallWorldPos.y) : vec2(vWallWorldPos.x, vWallWorldPos.y)) * 1.1;

          // Staggered ashlar masonry courses.
          float row = floor(uvFace.y * 2.2);
          float colShift = mod(row, 2.0) * 0.5;
          vec2 cell = vec2(uvFace.x * 1.35 + colShift, uvFace.y * 2.2);
          vec2 f = fract(cell);
          float seamX = min(f.x, 1.0 - f.x);
          float seamY = min(f.y, 1.0 - f.y);
          float mortar = 1.0 - smoothstep(0.025, 0.06, min(seamX, seamY));
          float stoneRand = wHash(floor(cell));
          float grain = wNoise(uvFace * 5.5) * 0.6 + wNoise(uvFace * 14.0) * 0.4;

          vec3 stoneBase = mix(vec3(0.24, 0.23, 0.21), vec3(0.41, 0.39, 0.35), stoneRand * 0.6 + grain * 0.4);
          // Slightly warmer weathered plaster/flagstone top cap.
          if (wn.y > 0.65) {
            stoneBase *= vec3(1.08, 1.05, 0.98);
          }
          // Basal dampness & moss grime gradient near ground level (y = 0..0.9).
          float basalGrime = 1.0 - smoothstep(0.0, 0.95, vWallWorldPos.y);
          float mossPatch = smoothstep(0.45, 0.82, wNoise(vWallWorldPos.xz * 0.9 + vec2(3.1, 7.4)));
          stoneBase = mix(stoneBase, vec3(0.16, 0.18, 0.12), basalGrime * (0.45 + 0.35 * mossPatch));

          vec3 mortarCol = vec3(0.10, 0.095, 0.085);
          diffuseColor.rgb = mix(stoneBase, mortarCol, mortar * 0.85);
          `,
        );
    };
    mat.customProgramCacheKey = () => "measured-stone-wall-v1";
    return mat;
  }, []);

  const corniceMaterial = useMemo(
    () =>
      new THREE.MeshStandardMaterial({
        color: "#6b655c",
        roughness: 0.78,
        metalness: 0.05,
      }),
    [],
  );

  // Dark weathered cross-section cap when a tall foreground wall is cut away.
  const cutawayCapMaterial = useMemo(
    () =>
      new THREE.MeshStandardMaterial({
        color: "#221f1b",
        roughness: 0.92,
        metalness: 0.02,
      }),
    [],
  );

  useLayoutEffect(() => {
    return () => {
      stoneWallMaterial.dispose();
      corniceMaterial.dispose();
      cutawayCapMaterial.dispose();
    };
  }, [stoneWallMaterial, corniceMaterial, cutawayCapMaterial]);

  useLayoutEffect(() => {
    groupRef.current?.traverse((obj) => obj.layers.set(GROUND_LAYER));
  }, [entries]);

  // Keep latest props in refs so useFrame never allocates or misses camera yaw or unit position updates.
  const sceneSig = useMemo(() => {
    const unitPart = units
      .filter((u) => !u.concealed && (u.controller !== "scenery" || u.kind === "authored_object"))
      .map((u) => `${u.id}@${u.position.x},${u.position.y}:${footHeights?.[u.id] ?? 0}`)
      .join("|");
    return `${entries.length}#${visibleTiles?.length ?? -1}#${unitPart}`;
  }, [entries.length, units, footHeights, visibleTiles]);

  const inputsRef = useRef({ supportHeights, width, height, units, footHeights, visibleTiles, sceneSig });
  useLayoutEffect(() => {
    inputsRef.current = { supportHeights, width, height, units, footHeights, visibleTiles, sceneSig };
  }, [supportHeights, width, height, units, footHeights, visibleTiles, sceneSig]);

  const lastCamBucketRef = useRef<number>(Number.NaN);
  const lastSceneSigRef = useRef<string>("");
  const cutawayKeysRef = useRef<Set<string>>(new Set());

  useFrame(({ camera }, delta) => {
    if (entries.length === 0) return;
    const {
      supportHeights: sh,
      width: w,
      height: h,
      units: uList,
      footHeights: fh,
      visibleTiles: vt,
      sceneSig: sig,
    } = inputsRef.current;

    // Quantize camera azimuth bucket to ~3 deg (zero per-frame string allocation).
    const camBucket = Math.round(Math.atan2(camera.position.x, camera.position.z) * 20);
    if (camBucket !== lastCamBucketRef.current || sig !== lastSceneSigRef.current) {
      lastCamBucketRef.current = camBucket;
      lastSceneSigRef.current = sig;
      cutawayKeysRef.current = computeCutawayWallKeys({
        supportHeights: sh,
        width: w,
        height: h,
        units: uList,
        footHeights: fh,
        visibleTiles: vt,
        cameraX: camera.position.x,
        cameraZ: camera.position.z,
      });
    }

    const snap = isVisualQA() || isReducedMotion();
    const rate = snap ? 1 : Math.min(1, delta * 12);
    const cutKeys = cutawayKeysRef.current;

    for (const item of entries) {
      const body = bodyMeshRefs.current.get(item.key);
      const cap = capMeshRefs.current.get(item.key);
      if (!body || !cap) continue;

      const isCut = cutKeys.has(item.key);
      const targetH = isCut ? Math.min(item.hWorld, CUTAWAY_WALL_HEIGHT_WORLD) : item.hWorld;
      const prevH = currentHeightsRef.current.get(item.key) ?? targetH;
      const nextH = snap || Math.abs(targetH - prevH) < 0.005 ? targetH : prevH + (targetH - prevH) * rate;
      currentHeightsRef.current.set(item.key, nextH);

      const capH = 0.08;
      const bodyH = Math.max(0.08, nextH - capH);
      const fullBodyH = Math.max(0.08, item.hWorld - capH);
      const scaleY = bodyH / fullBodyH;

      body.scale.set(1, scaleY, 1);
      body.position.y = bodyH * 0.5;
      cap.position.y = bodyH + capH * 0.5;

      const showCutCap = isCut && nextH < item.hWorld * 0.65;
      cap.material = showCutCap ? cutawayCapMaterial : corniceMaterial;
      // Avoid phantom 10-ft shadows from foreground cut-away walls onto lower units.
      body.castShadow = !showCutCap;
      cap.castShadow = !showCutCap;
    }
  });

  if (entries.length === 0) return null;

  return (
    <group ref={groupRef} name="measured-structures">
      {entries.map((item) => (
        <group key={item.key} position={[item.wx, 0, item.wz]}>
          <mesh
            ref={(el) => {
              if (el) bodyMeshRefs.current.set(item.key, el);
              else bodyMeshRefs.current.delete(item.key);
            }}
            position={[0, (item.hWorld - 0.08) * 0.5, 0]}
            material={stoneWallMaterial}
            castShadow
            receiveShadow
            raycast={() => {}}
          >
            <boxGeometry args={[TILE_SIZE * 0.996, item.hWorld - 0.08, TILE_SIZE * 0.996]} />
          </mesh>
          <mesh
            ref={(el) => {
              if (el) capMeshRefs.current.set(item.key, el);
              else capMeshRefs.current.delete(item.key);
            }}
            position={[0, item.hWorld - 0.04, 0]}
            material={corniceMaterial}
            castShadow
            receiveShadow
            raycast={() => {}}
          >
            <boxGeometry args={[TILE_SIZE * 1.008, 0.08, TILE_SIZE * 1.008]} />
          </mesh>
        </group>
      ))}
    </group>
  );
}

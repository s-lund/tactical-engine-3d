"use client";

import { useLayoutEffect, useRef } from "react";
import type * as THREE from "three";

import { gridToWorld, TILE_SIZE } from "@/components/GridTiles";
import { GROUND_LAYER } from "@/components/LayeredRenderPass";
import type { Unit } from "@/lib/types";

/** Weathered oak specimen cabinet matching backend footprint and living HP. */
export function AuthoredObject({
  unit,
  width,
  height,
}: {
  unit: Unit;
  width: number;
  height: number;
}) {
  const groupRef = useRef<THREE.Group>(null);
  useLayoutEffect(() => {
    groupRef.current?.traverse((obj) => obj.layers.set(GROUND_LAYER));
  }, []);

  if (unit.hp <= 0) return null;
  const [x, , z] = gridToWorld(unit.position.x, unit.position.y, width, height);
  const w = unit.footprint_w ?? 1;
  const h = unit.footprint_h ?? 1;

  return (
    <group
      ref={groupRef}
      position={[x + ((w - 1) * TILE_SIZE) / 2, 0, z + ((h - 1) * TILE_SIZE) / 2]}
      scale={[TILE_SIZE, TILE_SIZE, TILE_SIZE]}
      userData={{ unitId: unit.id, objectGeometry: true }}
    >
      {/* Main dark weathered timber carcass */}
      <mesh position={[0, 0.55, 0]} castShadow receiveShadow>
        <boxGeometry args={[w * 0.82, 1.08, h * 0.66]} />
        <meshStandardMaterial color="#422b1b" roughness={0.86} metalness={0.04} />
      </mesh>
      {/* Top cornice ledge */}
      <mesh position={[0, 1.11, 0]} castShadow receiveShadow>
        <boxGeometry args={[w * 0.88, 0.06, h * 0.72]} />
        <meshStandardMaterial color="#332014" roughness={0.82} metalness={0.05} />
      </mesh>
      {/* Panelled double doors + tarnished brass pulls */}
      {[-1, 1].map((side) => (
        <group key={side} position={[side * w * 0.195, 0.55, h * 0.34]}>
          <mesh castShadow receiveShadow>
            <boxGeometry args={[w * 0.37, 0.94, 0.035]} />
            <meshStandardMaterial color="#5c3d25" roughness={0.78} metalness={0.04} />
          </mesh>
          <mesh position={[-side * w * 0.12, 0, 0.04]} castShadow>
            <sphereGeometry args={[0.035, 10, 10]} />
            <meshStandardMaterial color="#b38d46" roughness={0.38} metalness={0.78} />
          </mesh>
        </group>
      ))}
    </group>
  );
}

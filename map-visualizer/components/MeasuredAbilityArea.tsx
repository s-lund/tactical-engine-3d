"use client";

import { useMemo } from "react";
import * as THREE from "three";

import { LOOK } from "@/lib/look.config";
import type { Vec2 } from "@/lib/types";
import { gridToWorld, TILE_SIZE } from "./GridTiles";

/** Paint only backend effect points, at their actual world heights. */
export function MeasuredAbilityArea({
  points,
  width,
  height,
}: {
  points: (Vec2 & { height_feet: number })[];
  width: number;
  height: number;
}) {
  const border = useMemo(() => {
    const shape = new THREE.Shape();
    const outer = TILE_SIZE * 0.48;
    const inner = TILE_SIZE * 0.43;
    shape.moveTo(-outer, -outer);
    shape.lineTo(outer, -outer);
    shape.lineTo(outer, outer);
    shape.lineTo(-outer, outer);
    shape.closePath();
    const hole = new THREE.Path();
    hole.moveTo(-inner, -inner);
    hole.lineTo(-inner, inner);
    hole.lineTo(inner, inner);
    hole.lineTo(inner, -inner);
    hole.closePath();
    shape.holes.push(hole);
    return shape;
  }, []);
  return (
    <group>
      {points.map((point) => {
        const [x, , z] = gridToWorld(point.x, point.y, width, height);
        return (
          <group
            key={`${point.x},${point.y},${point.height_feet}`}
            position={[x, (point.height_feet * TILE_SIZE) / 5 + 0.05, z]}
          >
            <mesh rotation={[-Math.PI / 2, 0, 0]} raycast={() => {}}>
              <planeGeometry args={[TILE_SIZE * 0.96, TILE_SIZE * 0.96]} />
              <meshBasicMaterial
                color={LOOK.damageType.force}
                transparent
                opacity={0.14}
                depthWrite={false}
              />
            </mesh>
            <mesh rotation={[-Math.PI / 2, 0, 0]} position={[0, 0.003, 0]} raycast={() => {}}>
              <shapeGeometry args={[border]} />
              <meshBasicMaterial
                color={LOOK.damageType.force}
                transparent
                opacity={0.75}
                depthWrite={false}
              />
            </mesh>
          </group>
        );
      })}
    </group>
  );
}

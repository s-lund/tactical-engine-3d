"use client";

import { gridToWorld } from "@/components/GridTiles";
import { WebStrands } from "@/components/PersistentAreas";
import type { Unit } from "@/lib/types";
import { footprintTiles } from "@/lib/types";

/** Paint only the actual visible backend object; HP/contact belong to State. */
export function NativeWebObject({ unit, width, height }: {
  unit: Unit; width: number; height: number;
}) {
  if (unit.hp <= 0) return null;
  return <>{footprintTiles(unit).map(tile => {
    const [x, , z] = gridToWorld(tile.x, tile.y, width, height);
    return <group key={`${unit.id}:${tile.x}:${tile.y}`} position={[x, .06, z]}
      userData={{ unitId: unit.id, objectGeometry: true }}>
      <WebStrands burning={false} />
    </group>;
  })}</>;
}

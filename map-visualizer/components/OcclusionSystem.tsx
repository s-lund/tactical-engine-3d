"use client";

import { useFrame, useThree } from "@react-three/fiber";
import {
  createContext,
  useContext,
  useLayoutEffect,
  useMemo,
  useRef,
  type MutableRefObject,
  type ReactNode,
} from "react";
import * as THREE from "three";

import { ghostingSceneryIds, spriteViewRect, type ViewRect } from "@/lib/occlusion";

export type OcclusionRole = "scenery" | "unit";

interface OcclusionEntry {
  id: string;
  role: OcclusionRole;
  sprite: THREE.Object3D;
}

export interface OcclusionApi {
  register: (entry: OcclusionEntry) => void;
  unregister: (id: string) => void;
  setGhosting: (ids: Set<string>) => void;
  entries: MutableRefObject<Map<string, OcclusionEntry>>;
  /** Written every frame. SpriteBillboard reads it; never React state. */
  ghosting: MutableRefObject<Set<string>>;
}

const OcclusionContext = createContext<OcclusionApi | null>(null);

export function OcclusionProvider({ children }: { children: ReactNode }) {
  const entries = useRef(new Map<string, OcclusionEntry>());
  const ghosting = useRef(new Set<string>());

  const api = useMemo<OcclusionApi>(
    () => ({
      register: (entry) => {
        entries.current.set(entry.id, entry);
      },
      unregister: (id) => {
        entries.current.delete(id);
        ghosting.current.delete(id);
      },
      entries,
      ghosting,
      setGhosting: (ids) => {
        ghosting.current = ids;
      },
    }),
    [],
  );

  return (
    <OcclusionContext.Provider value={api}>{children}</OcclusionContext.Provider>
  );
}

/**
 * Default useFrame priority (0). A positive priority tells R3F that this
 * subscriber owns rendering, and the scene never paints unless we call
 * gl.render ourselves.
 */
export function OcclusionPass() {
  const occlusion = useOcclusion();
  const { camera } = useThree();
  const viewMatrix = useRef(new THREE.Matrix4());
  const scratch = useRef(new THREE.Vector3());

  useFrame(() => {
    if (!occlusion) return;
    viewMatrix.current.copy(camera.matrixWorldInverse);
    const scenery: { id: string; rect: ViewRect }[] = [];
    const units: { id: string; rect: ViewRect }[] = [];
    for (const entry of occlusion.entries.current.values()) {
      const { x, y, z } = entry.sprite.position;
      scratch.current.set(x, y, z).applyMatrix4(viewMatrix.current);
      const rect = spriteViewRect(
        scratch.current.x,
        scratch.current.y,
        scratch.current.z,
        entry.sprite.scale.x,
      );
      if (entry.role === "scenery") {
        scenery.push({ id: entry.id, rect });
      } else {
        units.push({ id: entry.id, rect });
      }
    }
    occlusion.setGhosting(ghostingSceneryIds(scenery, units));
  });

  return null;
}

export function useOcclusion(): OcclusionApi | null {
  return useContext(OcclusionContext);
}

/** Unregister on unmount. Call `register` from the sprite's useFrame so the R3F object exists. */
export function useOcclusionCleanup(unitId: string | undefined): OcclusionApi | null {
  const occlusion = useOcclusion();
  useLayoutEffect(() => {
    if (!occlusion || !unitId) return;
    return () => occlusion.unregister(unitId);
  }, [occlusion, unitId]);
  return occlusion;
}

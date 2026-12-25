"use client";

import { useLayoutEffect, useMemo, useRef } from "react";
import * as THREE from "three";

import { TILE_SIZE } from "@/components/GridTiles";
import type { LookConfig } from "@/lib/look.config";

interface BattleLightingProps {
  look: LookConfig;
  gridWidth: number;
  gridHeight: number;
  hasShadowCasters?: boolean;
  stateRevision?: number;
}

/**
 * World-fixed directional key light (single shadow caster for true 3D geometry)
 * plus a low cool hemisphere fill. Both lights illuminate GROUND_LAYER (0) and
 * SPRITE_LAYER (1) so world and billboards share one lighting direction and
 * stay consistent across 90-degree Q/E camera rotations.
 */
export function BattleLighting({
  look,
  gridWidth,
  gridHeight,
  hasShadowCasters = false,
  stateRevision = 0,
}: BattleLightingProps) {
  const keyRef = useRef<THREE.DirectionalLight>(null);
  const hemiRef = useRef<THREE.HemisphereLight>(null);

  const keyPos = useMemo((): [number, number, number] => {
    const az = (look.light.key.azimuthDeg * Math.PI) / 180;
    const el = (look.light.key.elevationDeg * Math.PI) / 180;
    const dist = 36;
    const horiz = Math.cos(el) * dist;
    return [Math.sin(az) * horiz, Math.sin(el) * dist, Math.cos(az) * horiz];
  }, [look.light.key.azimuthDeg, look.light.key.elevationDeg]);

  const shadowExtent = useMemo(() => {
    const span = Math.max(gridWidth, gridHeight) * TILE_SIZE;
    return Math.max(14, span * 0.72);
  }, [gridWidth, gridHeight]);

  useLayoutEffect(() => {
    const key = keyRef.current;
    if (key) {
      key.layers.enableAll();
      key.target.position.set(0, 0, 0);
      key.target.updateMatrixWorld();
      const cam = key.shadow.camera;
      cam.left = -shadowExtent;
      cam.right = shadowExtent;
      cam.top = shadowExtent;
      cam.bottom = -shadowExtent;
      cam.near = 2;
      cam.far = 96;
      cam.updateProjectionMatrix();
      key.shadow.bias = look.light.key.shadowBias;
      key.shadow.normalBias = look.light.key.shadowNormalBias;
      key.shadow.radius = 2.0;
      key.shadow.needsUpdate = true;
    }
    const hemi = hemiRef.current;
    if (hemi) {
      hemi.layers.enableAll();
    }
  }, [
    shadowExtent,
    look.light.key.shadowBias,
    look.light.key.shadowNormalBias,
    keyPos,
    hasShadowCasters,
    stateRevision,
  ]);

  return (
    <>
      <directionalLight
        ref={keyRef}
        position={keyPos}
        color={look.light.key.color}
        intensity={look.light.key.intensity}
        castShadow={hasShadowCasters}
        shadow-mapSize-width={look.light.key.shadowMapSize}
        shadow-mapSize-height={look.light.key.shadowMapSize}
      />
      <hemisphereLight
        ref={hemiRef}
        args={[look.light.hemi.sky, look.light.hemi.ground, look.light.hemi.intensity]}
      />
    </>
  );
}

"use client";

import { useFrame } from "@react-three/fiber";
import { useLayoutEffect, useMemo, useRef } from "react";
import * as THREE from "three";

import { GROUND_LAYER, SPRITE_LAYER } from "@/components/LayeredRenderPass";
import { gridToWorld, TILE_SIZE } from "@/lib/gridCoords";
import type { LookConfig } from "@/lib/look.config";
import type { PendingDecision, Unit, Vec2 } from "@/lib/types";
import { footprintSize } from "@/lib/types";
import { getVisualTime } from "@/lib/visualClock";

export interface ReactionSpotlightProps {
  decision: PendingDecision | null | undefined;
  units: Unit[];
  width: number;
  height: number;
  look: LookConfig;
  visibleTiles?: Vec2[] | null;
}

/**
 * Dramatic F7 reaction interrupt presentation on the battlefield (Phase 5):
 * - Soft 30% dark ground veil over non-involved terrain (preserves crisp clarity on spotlighted pair)
 * - Luminous tarnished-gold spotlight ring under reacting hero + rust threat ring under attacker
 * - Arched HDR threat tether linking triggering attacker -> reacting hero
 *
 * Strictly visibility-gated: never reveals a concealed/unseen trigger unit.
 */
export function ReactionSpotlight({
  decision,
  units,
  width,
  height,
  look,
  visibleTiles,
}: ReactionSpotlightProps) {
  const veilRef = useRef<THREE.Mesh>(null);
  const reactorRingRef = useRef<THREE.Mesh>(null);
  const triggerRingRef = useRef<THREE.Mesh>(null);
  const tetherRef = useRef<THREE.Mesh>(null);

  const visibleSet = useMemo(() => {
    if (visibleTiles == null) return null;
    const set = new Set<string>();
    for (const t of visibleTiles) set.add(`${t.x},${t.y}`);
    return set;
  }, [visibleTiles]);

  const pair = useMemo(() => {
    if (!decision) return null;
    const isVisibleUnit = (u: Unit): boolean =>
      !u.concealed && (visibleSet === null || visibleSet.has(`${u.position.x},${u.position.y}`));

    const reactor = units.find((u) => u.id === decision.unit_id && isVisibleUnit(u)) ?? null;
    const trigger =
      decision.trigger_unit_id && decision.trigger_unit_id !== decision.unit_id
        ? units.find((u) => u.id === decision.trigger_unit_id && isVisibleUnit(u)) ?? null
        : null;
    if (!reactor) return null;

    const unitWorld = (u: Unit): { pos: [number, number, number]; span: number } => {
      const { w, h } = footprintSize(u);
      const [wx, , wz] = gridToWorld(
        u.position.x + (w - 1) / 2,
        u.position.y + (h - 1) / 2,
        width,
        height,
      );
      return { pos: [wx, 0, wz], span: Math.max(w, h) };
    };

    return {
      reactor: unitWorld(reactor),
      trigger: trigger ? unitWorld(trigger) : null,
    };
  }, [decision, units, width, height, visibleSet]);

  const tetherGeo = useMemo(() => {
    if (!pair?.trigger) return null;
    const start = new THREE.Vector3(pair.trigger.pos[0], 0.95, pair.trigger.pos[2]);
    const end = new THREE.Vector3(pair.reactor.pos[0], 0.95, pair.reactor.pos[2]);
    const mid = start.clone().lerp(end, 0.5);
    mid.y += Math.max(0.65, start.distanceTo(end) * 0.25);
    const curve = new THREE.QuadraticBezierCurve3(start, mid, end);
    return new THREE.TubeGeometry(curve, 20, 0.032, 6, false);
  }, [pair]);

  useLayoutEffect(() => {
    if (veilRef.current) veilRef.current.layers.set(GROUND_LAYER);
    if (reactorRingRef.current) reactorRingRef.current.layers.set(GROUND_LAYER);
    if (triggerRingRef.current) triggerRingRef.current.layers.set(GROUND_LAYER);
    if (tetherRef.current) tetherRef.current.layers.set(SPRITE_LAYER);
    return () => {
      tetherGeo?.dispose();
    };
  }, [tetherGeo, pair]);

  useFrame(({ clock }) => {
    if (!pair) return;
    const t = getVisualTime(clock.elapsedTime);
    const pulse = 0.85 + 0.15 * Math.sin(t * Math.PI * 1.4);
    if (reactorRingRef.current) {
      reactorRingRef.current.layers.set(GROUND_LAYER);
      const mat = reactorRingRef.current.material as THREE.MeshBasicMaterial;
      mat.opacity = 0.88 * pulse;
    }
    if (triggerRingRef.current) {
      triggerRingRef.current.layers.set(GROUND_LAYER);
      const mat = triggerRingRef.current.material as THREE.MeshBasicMaterial;
      mat.opacity = 0.85 * pulse;
    }
    if (tetherRef.current) {
      tetherRef.current.layers.set(SPRITE_LAYER);
      const mat = tetherRef.current.material as THREE.MeshBasicMaterial;
      mat.opacity = 0.72 * pulse;
    }
    if (veilRef.current) {
      veilRef.current.layers.set(GROUND_LAYER);
    }
  });

  const reactorColor = useMemo(
    () => new THREE.Color(look.palette.selection).multiplyScalar(1.45),
    [look.palette.selection],
  );
  const triggerColor = useMemo(
    () => new THREE.Color(look.palette.threat).multiplyScalar(1.45),
    [look.palette.threat],
  );
  const tetherColor = useMemo(
    () => new THREE.Color(look.palette.threat).multiplyScalar(1.6),
    [look.palette.threat],
  );

  if (!pair) return null;

  const boardW = (width + look.ground.marginTiles * 2) * TILE_SIZE;
  const boardH = (height + look.ground.marginTiles * 2) * TILE_SIZE;
  const reactorR = (pair.reactor.span >= 2 ? 0.98 : 0.56) * TILE_SIZE;
  const triggerR = pair.trigger ? (pair.trigger.span >= 2 ? 0.98 : 0.56) * TILE_SIZE : 0;

  return (
    <group name="reaction-spotlight">
      {/* Subtle 30% ground dim veil so the reaction pair commands immediate focus */}
      <mesh
        ref={veilRef}
        position={[0, 0.028, 0]}
        rotation={[-Math.PI / 2, 0, 0]}
        renderOrder={6}
        raycast={() => {}}
      >
        <planeGeometry args={[boardW, boardH]} />
        <meshBasicMaterial
          color={look.palette.outline}
          transparent
          opacity={0.3}
          depthWrite={false}
        />
      </mesh>

      {/* Tarnished-gold spotlight ring under reacting hero */}
      <mesh
        ref={reactorRingRef}
        position={[pair.reactor.pos[0], 0.036, pair.reactor.pos[2]]}
        rotation={[-Math.PI / 2, 0, 0]}
        renderOrder={8}
        raycast={() => {}}
      >
        <ringGeometry args={[reactorR * 0.78, reactorR, 36]} />
        <meshBasicMaterial
          color={reactorColor}
          transparent
          opacity={0.9}
          depthWrite={false}
          toneMapped={false}
          side={THREE.DoubleSide}
        />
      </mesh>

      {/* Rust threat ring under triggering attacker */}
      {pair.trigger ? (
        <mesh
          ref={triggerRingRef}
          position={[pair.trigger.pos[0], 0.036, pair.trigger.pos[2]]}
          rotation={[-Math.PI / 2, 0, 0]}
          renderOrder={8}
          raycast={() => {}}
        >
          <ringGeometry args={[triggerR * 0.78, triggerR, 36]} />
          <meshBasicMaterial
            color={triggerColor}
            transparent
            opacity={0.85}
            depthWrite={false}
            toneMapped={false}
            side={THREE.DoubleSide}
          />
        </mesh>
      ) : null}

      {/* Arched threat tether linking attacker -> reacting hero */}
      {tetherGeo ? (
        <mesh
          ref={tetherRef}
          geometry={tetherGeo}
          renderOrder={13}
          raycast={() => {}}
        >
          <meshBasicMaterial
            color={tetherColor}
            transparent
            opacity={0.72}
            depthTest={false}
            depthWrite={false}
            toneMapped={false}
          />
        </mesh>
      ) : null}
    </group>
  );
}

"use client";

import { useFrame } from "@react-three/fiber";
import { useLayoutEffect, useMemo, useRef } from "react";
import * as THREE from "three";

import { GROUND_LAYER, SPRITE_LAYER } from "@/components/LayeredRenderPass";
import {
  readActiveImpactBursts,
  readActiveSlashArcs,
  readActiveStepVfx,
} from "@/lib/combatJuice";
import { TILE_SIZE } from "@/lib/gridCoords";
import type { LookConfig } from "@/lib/look.config";
import { seededFloat } from "@/lib/seededRandom";

const MAX_BURST_MOTES = 180;
const MAX_SLASH_ARCS = 8;
const MAX_STEP_RIPPLES = 24;

/**
 * Pooled GPU-instanced transient combat VFX layer (Phase 5):
 * 1. Directional melee slash arcs (tarnished gold double-arc on critical hits)
 * 2. Damage-type impact particle bursts (sparks, dust, blood/ichor, HDR magic motes)
 * 3. Surface-aware footstep puffs & wet mud puddle ripples on GROUND_LAYER
 */
export function CombatVfxLayer({ look }: { look: LookConfig }) {
  const burstMeshRef = useRef<THREE.InstancedMesh>(null);
  const rippleMeshRef = useRef<THREE.InstancedMesh>(null);
  const slashGroupRef = useRef<THREE.Group>(null);
  const slashMeshRefs = useRef<(THREE.Mesh | null)[]>([]);

  const dummy = useMemo(() => new THREE.Object3D(), []);
  const tmpColor = useMemo(() => new THREE.Color(), []);

  const slashGeo = useMemo(() => {
    // Curved crescent blade arc centered in XZ plane.
    const shape = new THREE.Shape();
    const rOuter = 0.72 * TILE_SIZE;
    const rInner = 0.46 * TILE_SIZE;
    const steps = 16;
    const span = Math.PI * 0.78;
    for (let i = 0; i <= steps; i += 1) {
      const a = -span * 0.5 + (i / steps) * span;
      const x = Math.cos(a) * rOuter;
      const y = Math.sin(a) * rOuter;
      if (i === 0) shape.moveTo(x, y);
      else shape.lineTo(x, y);
    }
    for (let i = steps; i >= 0; i -= 1) {
      const a = -span * 0.5 + (i / steps) * span;
      // Taper crescent ends to sharp points.
      const taper = Math.sin((i / steps) * Math.PI);
      const r = rOuter - (rOuter - rInner) * taper;
      shape.lineTo(Math.cos(a) * r, Math.sin(a) * r);
    }
    shape.closePath();
    return new THREE.ShapeGeometry(shape);
  }, []);

  const burstGeo = useMemo(() => new THREE.PlaneGeometry(0.11, 0.11), []);
  const burstMat = useMemo(
    () =>
      new THREE.MeshBasicMaterial({
        color: "#ffffff",
        transparent: true,
        opacity: 0.95,
        depthTest: false,
        depthWrite: false,
        toneMapped: false,
        side: THREE.DoubleSide,
      }),
    [],
  );

  const rippleGeo = useMemo(() => new THREE.RingGeometry(0.22, 0.34, 24), []);
  const rippleMat = useMemo(
    () =>
      new THREE.MeshBasicMaterial({
        color: "#ffffff",
        transparent: true,
        opacity: 0.65,
        depthWrite: false,
        side: THREE.DoubleSide,
      }),
    [],
  );

  useLayoutEffect(() => {
    if (burstMeshRef.current) burstMeshRef.current.layers.set(SPRITE_LAYER);
    if (rippleMeshRef.current) rippleMeshRef.current.layers.set(GROUND_LAYER);
    for (const m of slashMeshRefs.current) {
      m?.layers.set(SPRITE_LAYER);
    }
    return () => {
      slashGeo.dispose();
      burstGeo.dispose();
      burstMat.dispose();
      rippleGeo.dispose();
      rippleMat.dispose();
    };
  }, [slashGeo, burstGeo, burstMat, rippleGeo, rippleMat]);

  useFrame(({ camera }) => {
    const now = typeof performance !== "undefined" ? performance.now() : Date.now();
    const camYaw = Math.atan2(camera.position.x, camera.position.z);

    // 1. Directional melee slash arcs
    const arcs = readActiveSlashArcs();
    for (let i = 0; i < MAX_SLASH_ARCS; i += 1) {
      const mesh = slashMeshRefs.current[i];
      if (!mesh) continue;
      const arc = arcs[i];
      if (!arc) {
        mesh.visible = false;
        continue;
      }
      mesh.visible = true;
      mesh.layers.set(SPRITE_LAYER);
      const t = Math.min(1, Math.max(0, (now - arc.createdAtMs) / arc.durationMs));
      const mx = arc.fromX * 0.35 + arc.toX * 0.65;
      const mz = arc.fromZ * 0.35 + arc.toZ * 0.65;
      const aimAngle = Math.atan2(arc.toZ - arc.fromZ, arc.toX - arc.fromX);
      const sweep = (t - 0.35) * 0.95;
      mesh.position.set(mx, arc.heightY + 0.85, mz);
      mesh.rotation.set(-Math.PI * 0.36, -(aimAngle + sweep), 0.18);
      const scale = (arc.critical ? 1.32 : 1.0) * (0.72 + t * 0.48);
      mesh.scale.set(scale, scale, 1);
      const mat = mesh.material as THREE.MeshBasicMaterial;
      tmpColor.set(arc.color).multiplyScalar(arc.critical ? 2.1 : 1.55);
      mat.color.copy(tmpColor);
      mat.opacity = Math.sin(Math.min(1, t * 1.15) * Math.PI) * 0.92;
    }

    // 2. Impact bursts + footstep dust/droplet motes (instanced on SPRITE_LAYER)
    const burstMesh = burstMeshRef.current;
    if (burstMesh) {
      burstMesh.layers.set(SPRITE_LAYER);
      let idx = 0;

      const bursts = readActiveImpactBursts();
      for (const b of bursts) {
        const t = Math.min(1, Math.max(0, (now - b.createdAtMs) / b.durationMs));
        const baseAngle = Math.atan2(b.dirZ, b.dirX);
        const count = Math.min(b.count, MAX_BURST_MOTES - idx);
        for (let i = 0; i < count; i += 1) {
          const sk = `${b.seedKey}:${i}`;
          const spread = (seededFloat(`${sk}:a`) - 0.5) * 2.1;
          const ang = baseAngle + spread;
          const speed = (0.7 + seededFloat(`${sk}:sp`) * 1.85) * (b.critical ? 1.35 : 1.0);
          const upVel = (1.1 + seededFloat(`${sk}:u`) * 2.2) * (b.critical ? 1.25 : 1.0);
          const life = 0.65 + seededFloat(`${sk}:l`) * 0.35;
          const pt = Math.min(1, t / life);
          if (pt >= 1) continue;

          const px = b.x + Math.cos(ang) * speed * pt * 0.95;
          const pz = b.z + Math.sin(ang) * speed * pt * 0.95;
          const py = Math.max(0.06, b.y + 0.72 + upVel * pt - 2.6 * pt * pt);
          const size = (0.55 + seededFloat(`${sk}:sz`) * 0.9) * (1 - pt * 0.78) * (b.critical ? 1.3 : 1);

          dummy.position.set(px, py, pz);
          dummy.rotation.set(0, camYaw, seededFloat(`${sk}:r`) * Math.PI);
          dummy.scale.set(size, size, 1);
          dummy.updateMatrix();
          burstMesh.setMatrixAt(idx, dummy.matrix);

          const useSecondary = i % 3 === 0;
          tmpColor.set(useSecondary ? b.secondaryColor : b.color);
          // HDR boost on elemental/crit sparks so Bloom catches them cleanly.
          tmpColor.multiplyScalar((b.critical ? 1.9 : 1.45) * (1 - pt * 0.55));
          burstMesh.setColorAt(idx, tmpColor);
          idx += 1;
        }
      }

      // Surface-aware footstep particles (dry dust puffs vs wet mud droplets).
      const steps = readActiveStepVfx();
      for (const s of steps) {
        const t = Math.min(1, Math.max(0, (now - s.createdAtMs) / s.durationMs));
        const isWet = s.surface === "wet_mud";
        const moteCount = isWet ? 6 : 4;
        for (let i = 0; i < moteCount && idx < MAX_BURST_MOTES; i += 1) {
          const sk = `${s.seedKey}:${i}`;
          const ang = seededFloat(`${sk}:a`) * Math.PI * 2;
          const dist = (0.12 + seededFloat(`${sk}:d`) * (isWet ? 0.42 : 0.32)) * t;
          const arcY = isWet
            ? Math.max(0.04, 0.55 * t - 1.15 * t * t)
            : 0.06 + t * 0.28;
          const size = (isWet ? 0.55 : 0.85) * (1 - t * 0.7);
          dummy.position.set(s.x + Math.cos(ang) * dist, s.y + arcY, s.z + Math.sin(ang) * dist);
          dummy.rotation.set(0, camYaw, 0);
          dummy.scale.set(size, size, 1);
          dummy.updateMatrix();
          burstMesh.setMatrixAt(idx, dummy.matrix);
          tmpColor
            .set(isWet ? look.palette.movement : s.surface === "flagstone" ? look.palette.stone : look.palette.dryMud)
            .multiplyScalar((1 - t * 0.75) * (isWet ? 0.85 : 0.65));
          burstMesh.setColorAt(idx, tmpColor);
          idx += 1;
        }
      }

      burstMesh.count = idx;
      burstMesh.instanceMatrix.needsUpdate = true;
      if (burstMesh.instanceColor) burstMesh.instanceColor.needsUpdate = true;
    }

    // 3. Expanding wet puddle ripple rings on GROUND_LAYER
    const rippleMesh = rippleMeshRef.current;
    if (rippleMesh) {
      rippleMesh.layers.set(GROUND_LAYER);
      const steps = readActiveStepVfx();
      let rIdx = 0;
      for (const s of steps) {
        if (s.surface !== "wet_mud" || rIdx >= MAX_STEP_RIPPLES) continue;
        const t = Math.min(1, Math.max(0, (now - s.createdAtMs) / s.durationMs));
        const scale = 0.35 + t * 1.35;
        dummy.position.set(s.x, s.y + 0.02, s.z);
        dummy.rotation.set(-Math.PI / 2, 0, 0);
        dummy.scale.set(scale, scale, 1);
        dummy.updateMatrix();
        rippleMesh.setMatrixAt(rIdx, dummy.matrix);
        tmpColor.set(look.palette.movement).multiplyScalar(0.85 * (1 - t));
        rippleMesh.setColorAt(rIdx, tmpColor);
        rIdx += 1;
      }
      rippleMesh.count = rIdx;
      rippleMesh.instanceMatrix.needsUpdate = true;
      if (rippleMesh.instanceColor) rippleMesh.instanceColor.needsUpdate = true;
    }
  });

  return (
    <group name="combat-vfx-layer">
      <group ref={slashGroupRef}>
        {Array.from({ length: MAX_SLASH_ARCS }, (_, idx) => (
          <mesh
            key={idx}
            ref={(el) => {
              slashMeshRefs.current[idx] = el;
            }}
            geometry={slashGeo}
            visible={false}
            renderOrder={14}
            raycast={() => {}}
          >
            <meshBasicMaterial
              color={look.palette.textPrimary}
              transparent
              opacity={0}
              depthTest={false}
              depthWrite={false}
              toneMapped={false}
              side={THREE.DoubleSide}
            />
          </mesh>
        ))}
      </group>
      <instancedMesh
        ref={burstMeshRef}
        args={[burstGeo, burstMat, MAX_BURST_MOTES]}
        renderOrder={15}
        frustumCulled={false}
        raycast={() => {}}
      />
      <instancedMesh
        ref={rippleMeshRef}
        args={[rippleGeo, rippleMat, MAX_STEP_RIPPLES]}
        renderOrder={4}
        frustumCulled={false}
        raycast={() => {}}
      />
    </group>
  );
}

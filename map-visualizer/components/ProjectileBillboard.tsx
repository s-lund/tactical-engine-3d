"use client";

import { useFrame, useLoader, useThree } from "@react-three/fiber";
import { useLayoutEffect, useMemo, useRef } from "react";
import * as THREE from "three";

import { gridToWorld, TILE_SIZE } from "@/components/GridTiles";
import { SPRITE_LAYER } from "@/components/LayeredRenderPass";
import { sheetForProjectile } from "@/lib/assets";
import { resolveDamageTypeColor } from "@/lib/combatChoreography";
import { setMovingProjectileLight } from "@/lib/combatJuice";
import { displayFrameIndex } from "@/lib/facing";
import { LOOK, type LookConfig } from "@/lib/look.config";
import {
  COMBAT_IMPACT_HOLD_MS,
  COMBAT_WINDUP_MS,
  PROJECTILE_MS_PER_TILE,
  PROJECTILE_PULSE_FPS,
} from "@/lib/sfx";
import { punchBlackToAlpha } from "@/lib/texture";
import type { CombatOutcome, ProjectileSpec } from "@/lib/types";
import { consumePlaybackDelta, isVisualQA } from "@/lib/visualClock";

const ORB_FRAMES = 4;
const MISSILE_FRAMES = 8;
const PLANE_SIZE = 0.85;
const CHEST_Y = 0.9;
const TRAIL_MOTES = 6;

function chebyshev(
  a: { x: number; y: number },
  b: { x: number; y: number },
): number {
  return Math.max(Math.abs(a.x - b.x), Math.abs(a.y - b.y));
}

interface ProjectileBillboardProps {
  spec: ProjectileSpec;
  outcome: CombatOutcome;
  playbackId: number;
  damageType?: string;
  abilityId?: string;
  look?: LookConfig;
  /** World units the shooter and the target fly or hover above their feet heights. */
  originLift?: number;
  targetLift?: number;
  gridWidth: number;
  gridHeight: number;
  onLaunch?: () => void;
  onImpact: () => void;
  onComplete: () => void;
}

export function ProjectileBillboard({
  spec,
  outcome,
  playbackId,
  damageType,
  abilityId,
  look = LOOK,
  originLift = 0,
  targetLift = 0,
  gridWidth,
  gridHeight,
  onLaunch,
  onImpact,
  onComplete,
}: ProjectileBillboardProps) {
  const sheetUrl = sheetForProjectile(spec.asset);
  const raw = useLoader(THREE.TextureLoader, sheetUrl);
  const spriteRef = useRef<THREE.Sprite>(null);
  const materialRef = useRef<THREE.SpriteMaterial>(null);
  const trailRef = useRef<THREE.InstancedMesh>(null);
  const { camera } = useThree();
  const elapsedRef = useRef(0);
  const playbackIdRef = useRef<number | null>(null);
  const launchedRef = useRef(false);
  const impactedRef = useRef(false);
  const completedRef = useRef(false);
  const launchRef = useRef(onLaunch);
  const impactRef = useRef(onImpact);
  const completeRef = useRef(onComplete);
  const dummy = useMemo(() => new THREE.Object3D(), []);
  useLayoutEffect(() => {
    launchRef.current = onLaunch;
    impactRef.current = onImpact;
    completeRef.current = onComplete;
  }, [onLaunch, onImpact, onComplete]);

  const orb = spec.style !== "missile";
  const frameCount = orb ? ORB_FRAMES : MISSILE_FRAMES;
  const trailHex = useMemo(
    () => resolveDamageTypeColor(damageType, abilityId ?? spec.asset, look),
    [damageType, abilityId, spec.asset, look],
  );
  const trailHdrColor = useMemo(
    () => new THREE.Color(trailHex).multiplyScalar(orb ? 2.0 : 1.35),
    [trailHex, orb],
  );

  const map = useMemo(() => {
    const punched = punchBlackToAlpha(raw);
    punched.wrapS = THREE.ClampToEdgeWrapping;
    punched.wrapT = THREE.ClampToEdgeWrapping;
    punched.repeat.set(1 / frameCount, 1);
    punched.offset.set(0, 0);
    punched.needsUpdate = true;
    return punched;
  }, [raw, frameCount]);

  useLayoutEffect(() => {
    const sprite = spriteRef.current;
    if (sprite) {
      sprite.center.set(0.5, 0.5);
      sprite.layers.set(SPRITE_LAYER);
    }
    if (trailRef.current) {
      trailRef.current.layers.set(SPRITE_LAYER);
    }
    return () => {
      setMovingProjectileLight(null);
      map.dispose();
    };
  }, [map]);

  /* eslint-disable react-hooks/immutability */
  useFrame((_, delta) => {
    const sprite = spriteRef.current;
    if (!sprite) return;
    sprite.layers.set(SPRITE_LAYER);
    sprite.center.set(0.5, 0.5);

    if (playbackIdRef.current !== playbackId) {
      playbackIdRef.current = playbackId;
      elapsedRef.current = 0;
      launchedRef.current = false;
      impactedRef.current = false;
      completedRef.current = false;
    }
    const stepDelta = consumePlaybackDelta(delta);
    elapsedRef.current += stepDelta;
    const t = elapsedRef.current;

    const origin = gridToWorld(spec.origin.x, spec.origin.y, gridWidth, gridHeight);
    const target = gridToWorld(spec.target.x, spec.target.y, gridWidth, gridHeight);
    const missEnd = gridToWorld(spec.miss_end.x, spec.miss_end.y, gridWidth, gridHeight);

    const windup = COMBAT_WINDUP_MS / 1000;
    const originHeight = ((spec.origin_height_feet ?? 0) * TILE_SIZE) / 5 + originLift;
    const targetHeight = ((spec.target_height_feet ?? 0) * TILE_SIZE) / 5 + targetLift;
    const missHeight =
      ((spec.miss_end_height_feet ?? spec.target_height_feet ?? 0) * TILE_SIZE) / 5 + targetLift;
    const flight =
      Math.max(
        1,
        chebyshev(spec.origin, spec.target),
        Math.abs((spec.origin_height_feet ?? 0) - (spec.target_height_feet ?? 0)) / 5,
      ) *
      (PROJECTILE_MS_PER_TILE / 1000);
    const hold = COMBAT_IMPACT_HOLD_MS / 1000;
    const overshoot = PROJECTILE_MS_PER_TILE / 1000;

    let wx = origin[0];
    let wz = origin[2];
    let wy = originHeight;
    let visible = false;
    let inFlight = false;
    let flightProgress = 0;

    if (t < windup) {
      visible = false;
    } else if (t < windup + flight) {
      if (!launchedRef.current) {
        launchedRef.current = true;
        launchRef.current?.();
      }
      visible = true;
      inFlight = true;
      flightProgress = (t - windup) / flight;
      wx = origin[0] + (target[0] - origin[0]) * flightProgress;
      wz = origin[2] + (target[2] - origin[2]) * flightProgress;
      wy = originHeight + (targetHeight - originHeight) * flightProgress;
    } else {
      if (!impactedRef.current) {
        impactedRef.current = true;
        impactRef.current();
      }
      if (outcome === "hit") {
        visible = t < windup + flight + 0.08;
        wx = target[0];
        wz = target[2];
        wy = targetHeight;
        if (t >= windup + flight + hold && !completedRef.current) {
          completedRef.current = true;
          const done = completeRef.current;
          queueMicrotask(done);
        }
      } else {
        const ot = t - windup - flight;
        if (ot < overshoot) {
          visible = true;
          inFlight = true;
          flightProgress = 1;
          const p = ot / overshoot;
          wx = target[0] + (missEnd[0] - target[0]) * p;
          wz = target[2] + (missEnd[2] - target[2]) * p;
          wy = targetHeight + (missHeight - targetHeight) * p;
        } else {
          visible = false;
          wx = missEnd[0];
          wz = missEnd[2];
          wy = missHeight;
          if (!completedRef.current) {
            completedRef.current = true;
            const done = completeRef.current;
            queueMicrotask(done);
          }
        }
      }
    }

    sprite.visible = visible;
    sprite.position.set(wx, wy + CHEST_Y, wz);
    sprite.scale.set(PLANE_SIZE, PLANE_SIZE, 1);

    // Moving dynamic spell light illuminates mud & combatants as magic orbs fly!
    if (visible && orb && !isVisualQA()) {
      setMovingProjectileLight({
        id: `proj:${playbackId}`,
        x: wx,
        y: wy + CHEST_Y + 0.4,
        z: wz,
        color: trailHex,
        intensity: 8.5,
        distanceTiles: 4.5,
      });
    } else {
      setMovingProjectileLight(null);
    }

    // Glowing tapered trail motes behind flying projectiles.
    const trail = trailRef.current;
    if (trail) {
      trail.layers.set(SPRITE_LAYER);
      if (visible && inFlight && !isVisualQA()) {
        const camYaw = Math.atan2(camera.position.x, camera.position.z);
        const dx = target[0] - origin[0];
        const dz = target[2] - origin[2];
        const dy = targetHeight - originHeight;
        const len = Math.hypot(dx, dy, dz) || 1;
        const stepBack = orb ? 0.24 : 0.19;
        let count = 0;
        for (let i = 1; i <= TRAIL_MOTES; i += 1) {
          const lag = i * stepBack;
          if (lag > len * Math.max(0.15, flightProgress)) continue;
          const tx = wx - (dx / len) * lag;
          const ty = wy + CHEST_Y - (dy / len) * lag;
          const tz = wz - (dz / len) * lag;
          const s = (orb ? 0.24 : 0.12) * (1 - i / (TRAIL_MOTES + 1));
          dummy.position.set(tx, ty, tz);
          dummy.rotation.set(0, camYaw, 0);
          dummy.scale.set(s, s, 1);
          dummy.updateMatrix();
          trail.setMatrixAt(count, dummy.matrix);
          count += 1;
        }
        trail.count = count;
        trail.instanceMatrix.needsUpdate = true;
      } else {
        trail.count = 0;
      }
    }

    let frame = 0;
    if (orb) {
      frame = Math.floor(t * PROJECTILE_PULSE_FPS) % ORB_FRAMES;
    } else {
      frame = displayFrameIndex(spec.facing, camera.position.x, camera.position.z, wx, wz);
    }
    map.offset.x = frame / frameCount;
  });
  /* eslint-enable react-hooks/immutability */

  const hdrTint = useMemo(
    () => (orb ? new THREE.Color(1.85, 1.85, 1.85) : new THREE.Color(1, 1, 1)),
    [orb],
  );

  return (
    <group>
      <instancedMesh
        ref={trailRef}
        args={[undefined, undefined, TRAIL_MOTES]}
        renderOrder={11}
        frustumCulled={false}
        raycast={() => {}}
      >
        <planeGeometry args={[1, 1]} />
        <meshBasicMaterial
          color={trailHdrColor}
          transparent
          opacity={orb ? 0.72 : 0.48}
          depthTest={false}
          depthWrite={false}
          toneMapped={false}
          side={THREE.DoubleSide}
        />
      </instancedMesh>
      <sprite
        ref={spriteRef}
        position={[0, CHEST_Y, 0]}
        scale={[PLANE_SIZE, PLANE_SIZE, 1]}
        center={[0.5, 0.5]}
        renderOrder={12}
        visible={false}
      >
        <spriteMaterial
          ref={materialRef}
          map={map}
          color={hdrTint}
          transparent
          opacity={1}
          alphaTest={0.15}
          depthTest={false}
          depthWrite={false}
          toneMapped={false}
        />
      </sprite>
    </group>
  );
}

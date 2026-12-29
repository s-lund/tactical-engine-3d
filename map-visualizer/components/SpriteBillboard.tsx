"use client";

import { useFrame, useLoader, useThree } from "@react-three/fiber";
import { useLayoutEffect, useMemo, useRef } from "react";
import type { MutableRefObject } from "react";
import * as THREE from "three";

import { TILE_SIZE, gridToWorld } from "@/components/GridTiles";
import { DEFAULT_ORTHO_ZOOM } from "@/components/IsometricCamera";
import { GROUND_LAYER, SPRITE_LAYER } from "@/components/LayeredRenderPass";
import { useOcclusionCleanup } from "@/components/OcclusionSystem";
import { UnitStatusIcons } from "@/components/UnitStatusIcons";
import {
  sampleAttackerChoreography,
  sampleDefenderChoreography,
  sampleWalkStepBobTiles,
} from "@/lib/combatChoreography";
import { displayFrameIndex } from "@/lib/facing";
import { LOOK, type LookConfig } from "@/lib/look.config";
import { cancelStopPoint, hopDurationSec, playbackHeight } from "@/lib/movePlayback";
import {
  FOOT_CENTER_V,
  GHOST_OPACITY,
  STAND_NUDGE_SCALE,
  fadeOpacity,
} from "@/lib/occlusion";
import { hashString } from "@/lib/seededRandom";
import { FORCED_MOVE_MS } from "@/lib/sfx";
import { createSpriteLitMaterial } from "@/lib/shaders/SpriteLitMaterial";
import { easeLift } from "@/lib/unitLift";
import { generateSpriteNormalMap, punchBlackToAlpha } from "@/lib/texture";
import type {
  CombatDelivery,
  CombatOutcome,
  CombatPhase,
  Controller,
  Facing,
  MovePlayback,
  MoveStop,
  UnitEffectView,
  Vec2,
} from "@/lib/types";
import {
  consumePlaybackDelta,
  getAmbientDelta,
  getVisualTime,
  isReducedMotion,
  isVisualQA,
} from "@/lib/visualClock";

const FRAME_COUNT = 8;
/** Lower than this a creature only hovers, and the shadow alone is clear enough. */
const DROP_LINE_FROM = 0.5;
/** Legacy fallback billboard world size; active combat units read look.units.mediumHeightTiles. */
export const SPRITE_PLANE_SIZE = 2.4;
const PLANE_SIZE = SPRITE_PLANE_SIZE;
/** LayeredComposer draws SPRITE_LAYER after the grid; this is a same-pass fallback. */
export const SPRITE_RENDER_ORDER = 10;
/**
 * Re-exported from lib/occlusion (locked in docs/visualizer-invariants.md).
 */
export { STAND_NUDGE_SCALE };

// Cached radial soft blob shadow texture shared across all units.
let sharedBlobShadowTex: THREE.CanvasTexture | null = null;
function getBlobShadowTexture(): THREE.CanvasTexture {
  if (sharedBlobShadowTex) return sharedBlobShadowTex;
  const size = 128;
  const canvas = document.createElement("canvas");
  canvas.width = size;
  canvas.height = size;
  const ctx = canvas.getContext("2d");
  if (ctx) {
    const grad = ctx.createRadialGradient(
      size / 2,
      size / 2,
      size * 0.06,
      size / 2,
      size / 2,
      size * 0.5,
    );
    grad.addColorStop(0, "rgba(16, 13, 10, 0.96)");
    grad.addColorStop(0.55, "rgba(16, 13, 10, 0.52)");
    grad.addColorStop(1, "rgba(16, 13, 10, 0.0)");
    ctx.fillStyle = grad;
    ctx.fillRect(0, 0, size, size);
  }
  const tex = new THREE.CanvasTexture(canvas);
  tex.colorSpace = THREE.SRGBColorSpace;
  tex.needsUpdate = true;
  sharedBlobShadowTex = tex;
  return tex;
}

export interface CombatVisual {
  id?: number;
  origin?: Vec2 | null;
  role: "attacker" | "defender";
  phase: CombatPhase;
  outcome: CombatOutcome;
  delivery?: CombatDelivery;
  critical?: boolean;
  downedAfterHit?: boolean;
  facing: Facing;
  toward: [number, number, number];
  usePoseSheet: boolean;
}

interface SpriteBillboardProps {
  look?: LookConfig;
  controller?: Controller;
  downed?: boolean;
  dimMemory?: boolean;
  spotlightDim?: number;
  swayFoliage?: boolean;
  hpBar?: { hp: number; hpMax: number; isHostile: boolean } | null;
  effects?: UnitEffectView[];
  statusName?: string;
  invisible?: boolean;
  submerged?: boolean;
  heldUnder?: boolean;
  sheetUrl: string;
  facing: Facing;
  position: [number, number, number];
  /** World units between its standing place and its feet: flying, levitating, hovering. */
  lift?: number;
  gridWidth: number;
  gridHeight: number;
  /** Occupied footprint in backend cells. 2x2 uses the combined diamond. */
  restingW?: number;
  restingH?: number;
  playback?: MovePlayback | null;
  combat?: CombatVisual | null;
  /** World size of the sprite quad. */
  planeSize?: number;
  /** Zoomed-in sheet (trees). Hard-swap when camera.zoom > default zoom. */
  lodSheetUrl?: string;
  /** Stable backend unit id. Used to register with the occlusion pass. */
  unitId?: string;
  /** Scenery may ghost when it covers a unit. Heroes/NPCs/monsters never do. */
  occludable?: boolean;
  cancelStopRef?: MutableRefObject<MoveStop | null>;
  onPlaybackComplete?: () => void;
  onWalkStep?: (tile: Vec2, worldPos: [number, number, number], stepIndex: number) => void;
  /** Q/E camera steps. Nudge is baked into the mesh position, not only useFrame. */
  rotationSteps?: number;
}

/** Shift standing point toward the camera by center->near-vertex of the footprint. */
export function cameraWardStandNudge(
  camX: number,
  camZ: number,
  restingW: number,
  restingH: number,
): [number, number] {
  const az = Math.atan2(camX, camZ);
  const mag =
    Math.hypot(restingW * TILE_SIZE, restingH * TILE_SIZE) *
    0.5 *
    STAND_NUDGE_SCALE;
  return [Math.sin(az) * mag, Math.cos(az) * mag];
}

export function standNudgeForYawSteps(
  rotationSteps: number,
  restingW: number,
  restingH: number,
): [number, number] {
  const yaw =
    (((rotationSteps % 4) + 4) % 4) * (Math.PI / 2) + Math.PI / 4;
  return cameraWardStandNudge(Math.sin(yaw), Math.cos(yaw), restingW, restingH);
}

function yawTowardCamera(
  mesh: THREE.Object3D,
  camera: THREE.Camera,
  wx: number,
  wz: number,
): void {
  const dx = camera.position.x - wx;
  const dz = camera.position.z - wz;
  mesh.rotation.set(0, Math.atan2(dx, dz), 0);
}

export function SpriteBillboard({
  look = LOOK,
  controller = "player",
  downed = false,
  dimMemory = false,
  spotlightDim = 0,
  swayFoliage = false,
  hpBar = null,
  sheetUrl,
  facing,
  position,
  lift = 0,
  gridWidth,
  gridHeight,
  restingW = 1,
  restingH = 1,
  playback = null,
  combat = null,
  planeSize = PLANE_SIZE,
  lodSheetUrl,
  unitId,
  occludable = false,
  cancelStopRef,
  onPlaybackComplete,
  onWalkStep,
  rotationSteps = 0,
  effects = [],
  statusName = "Creature",
  invisible = false,
  submerged = false,
  heldUnder = false,
}: SpriteBillboardProps) {
  const faerie = effects.find((effect) => effect.id === "faerie_fire");
  const sheetUrls = useMemo(
    () =>
      lodSheetUrl && lodSheetUrl !== sheetUrl
        ? [sheetUrl, lodSheetUrl]
        : [sheetUrl],
    [sheetUrl, lodSheetUrl],
  );
  const loadedSheets = useLoader(THREE.TextureLoader, sheetUrls);
  const rawFar = loadedSheets[0];
  const rawNear = loadedSheets[1] ?? loadedSheets[0];
  const meshRef = useRef<THREE.Mesh>(null);
  const shadowRef = useRef<THREE.Mesh>(null);
  const dropLineRef = useRef<THREE.Mesh>(null);
  const liftGroupRef = useRef<THREE.Group>(null);
  const elevationRef = useRef<THREE.Group>(null);
  const { camera } = useThree();
  const lookRef = useRef(look);
  const playbackRef = useRef(playback);
  const combatRef = useRef(combat);
  const facingRef = useRef(facing);
  const positionRef = useRef(position);
  const liftRef = useRef(lift);
  const liftNowRef = useRef(lift);
  const planeSizeRef = useRef(planeSize);
  const restingWRef = useRef(restingW);
  const restingHRef = useRef(restingH);
  const rotationStepsRef = useRef(rotationSteps);
  const completeRef = useRef(onPlaybackComplete);
  const walkStepRef = useRef(onWalkStep);
  const cancelRef = useRef(cancelStopRef);
  const hopRef = useRef(0);
  const elapsedRef = useRef(0);
  const lastStepNotifiedRef = useRef(-1);
  const playbackIdRef = useRef<number | null>(null);
  const completedIdRef = useRef<number | null>(null);
  const forcedRef = useRef({ id: -1, elapsed: 0 });
  const combatAnimRef = useRef({ id: -1, elapsed: 0, impactStarted: false, impactElapsed: 0 });
  const waterRef = useRef<THREE.Mesh>(null);
  const occludableRef = useRef(occludable);
  const unitIdRef = useRef(unitId);
  const opacityStateRef = useRef(1.0);
  const downedRef = useRef(downed);
  const controllerRef = useRef(controller);
  const spotlightDimRef = useRef(spotlightDim);

  useLayoutEffect(() => {
    lookRef.current = look;
    playbackRef.current = playback;
    combatRef.current = combat;
    facingRef.current = facing;
    positionRef.current = position;
    liftRef.current = lift;
    planeSizeRef.current = planeSize;
    restingWRef.current = restingW;
    restingHRef.current = restingH;
    rotationStepsRef.current = rotationSteps;
    completeRef.current = onPlaybackComplete;
    walkStepRef.current = onWalkStep;
    cancelRef.current = cancelStopRef;
    occludableRef.current = occludable;
    unitIdRef.current = unitId;
    downedRef.current = downed;
    controllerRef.current = controller;
    spotlightDimRef.current = spotlightDim;
  }, [
    look,
    playback,
    combat,
    facing,
    position,
    lift,
    planeSize,
    restingW,
    restingH,
    rotationSteps,
    onPlaybackComplete,
    onWalkStep,
    cancelStopRef,
    occludable,
    unitId,
    downed,
    controller,
    spotlightDim,
  ]);
  const occlusion = useOcclusionCleanup(unitId);

  const seedHash = useMemo(() => hashString(unitId ?? sheetUrl), [unitId, sheetUrl]);
  const seedPhase = useMemo(() => (seedHash % 6283) * 0.001, [seedHash]);
  const propScaleJitter = useMemo(() => {
    if (controller !== "scenery") return 1.0;
    return 0.93 + ((seedHash % 140) / 1000);
  }, [controller, seedHash]);
  const propHueJitter = useMemo(() => {
    if (controller !== "scenery") return 0;
    return (((seedHash >>> 8) % 120) - 60) / 1000;
  }, [controller, seedHash]);

  const visualPosition = useMemo((): [number, number, number] => {
    const [nx, nz] = standNudgeForYawSteps(rotationSteps, restingW, restingH);
    const sinkY = downed ? -look.units.downed.sinkTiles * TILE_SIZE : 0;
    return [position[0] + nx, sinkY, position[2] + nz];
  }, [position, rotationSteps, restingW, restingH, downed, look.units.downed.sinkTiles]);

  useLayoutEffect(() => {
    const mesh = meshRef.current;
    if (mesh) mesh.layers.set(SPRITE_LAYER);
    const shadow = shadowRef.current;
    if (shadow) shadow.layers.set(GROUND_LAYER);
    dropLineRef.current?.layers.set(SPRITE_LAYER);
  }, []);

  const geometry = useMemo(() => {
    const geo = new THREE.PlaneGeometry(1, 1);
    // Foot line (15px of 256) at local y=0 so mesh.position y=0 is the standing point.
    geo.translate(0, 0.5 - FOOT_CENTER_V, 0);
    return geo;
  }, []);

  const mapFar = useMemo(() => {
    const punched = punchBlackToAlpha(rawFar);
    punched.wrapS = THREE.ClampToEdgeWrapping;
    punched.wrapT = THREE.ClampToEdgeWrapping;
    punched.needsUpdate = true;
    return punched;
  }, [rawFar]);

  const mapNear = useMemo(() => {
    if (!lodSheetUrl || lodSheetUrl === sheetUrl) return mapFar;
    const punched = punchBlackToAlpha(rawNear);
    punched.wrapS = THREE.ClampToEdgeWrapping;
    punched.wrapT = THREE.ClampToEdgeWrapping;
    punched.needsUpdate = true;
    return punched;
  }, [lodSheetUrl, sheetUrl, rawNear, mapFar]);

  const normalFar = useMemo(
    () => generateSpriteNormalMap(mapFar, FRAME_COUNT),
    [mapFar],
  );

  const normalNear = useMemo(
    () => (mapNear === mapFar ? normalFar : generateSpriteNormalMap(mapNear, FRAME_COUNT)),
    [mapNear, mapFar, normalFar],
  );

  const { material, uniforms } = useMemo(
    () =>
      createSpriteLitMaterial({
        map: mapFar,
        normalMap: normalFar,
        frameCount: FRAME_COUNT,
        look,
      }),
    // Recreate only if base texture changes; live look parameters update in useFrame.
    // eslint-disable-next-line react-hooks/exhaustive-deps
    [mapFar, normalFar],
  );

  useLayoutEffect(() => {
    return () => {
      geometry.dispose();
      material.dispose();
    };
  }, [geometry, material]);

  useLayoutEffect(() => {
    return () => {
      mapFar.dispose();
      if (mapNear !== mapFar) mapNear.dispose();
      normalFar.dispose();
      if (normalNear !== normalFar) normalNear.dispose();
    };
  }, [mapFar, mapNear, normalFar, normalNear]);

  const blobShadowTex = useMemo(() => getBlobShadowTexture(), []);
  const floorTintScratch = useMemo(() => new THREE.Color(), []);
  const neutralFloorTint = useMemo(() => new THREE.Color("#c8c2b8"), []);

  /* eslint-disable react-hooks/immutability */
  useFrame(({ clock }, delta) => {
    const mesh = meshRef.current;
    if (!mesh) return;
    const cfg = lookRef.current;
    const id = unitIdRef.current;
    if (occlusion && id) {
      occlusion.register({
        id,
        role: occludableRef.current ? "scenery" : "unit",
        sprite: mesh,
      });
    }

    const pb = playbackRef.current;
    const fx = combatRef.current;
    let visualFacing = fx?.facing ?? facingRef.current;
    let wx = positionRef.current[0];
    let wy = positionRef.current[1];
    let wz = positionRef.current[2];
    let scaleX = planeSizeRef.current * propScaleJitter;
    let scaleY = scaleX;
    let extraOffsetY = 0;
    let hitFlash = 0;
    const tint = "#ffffff";

    if (pb && pb.path.length >= 2) {
      if (playbackIdRef.current !== pb.id) {
        playbackIdRef.current = pb.id;
        hopRef.current = 0;
        elapsedRef.current = 0;
        lastStepNotifiedRef.current = -1;
      }
      elapsedRef.current += delta;
      let hop = hopRef.current;
      while (hop < pb.path.length - 1) {
        const from = pb.path[hop];
        const to = pb.path[hop + 1];
        const duration = hopDurationSec(from, to);
        if (elapsedRef.current < duration) break;
        elapsedRef.current -= duration;
        hop += 1;
      }
      hopRef.current = hop;

      if (hop >= pb.path.length - 1) {
        const dest = pb.path[pb.path.length - 1];
        const world = gridToWorld(dest.x, dest.y, gridWidth, gridHeight);
        wx = world[0];
        wz = world[2];
        wy =
          (playbackHeight(pb.altitudes_feet, pb.path.length - 1, 1, (wy * 5) / TILE_SIZE) *
            TILE_SIZE) /
          5;
        visualFacing = pb.facings[pb.facings.length - 1] ?? visualFacing;
        if (lastStepNotifiedRef.current < pb.path.length - 1) {
          lastStepNotifiedRef.current = pb.path.length - 1;
          walkStepRef.current?.(dest, [wx, wy, wz], pb.path.length - 1);
        }
        if (cancelRef.current) {
          cancelRef.current.current = {
            ...cancelStopPoint(pb.path, pb.altitudes_feet, pb.path.length - 1, 1),
            playback_id: pb.id,
          };
        }
        if (completedIdRef.current !== pb.id) {
          completedIdRef.current = pb.id;
          const done = completeRef.current;
          if (done) queueMicrotask(done);
        }
      } else {
        const from = pb.path[hop];
        const to = pb.path[hop + 1];
        const duration = hopDurationSec(from, to);
        const progress = duration <= 0 ? 1 : Math.min(1, elapsedRef.current / duration);
        const a = gridToWorld(from.x, from.y, gridWidth, gridHeight);
        const b = gridToWorld(to.x, to.y, gridWidth, gridHeight);
        wx = a[0] + (b[0] - a[0]) * progress;
        wz = a[2] + (b[2] - a[2]) * progress;
        wy =
          (playbackHeight(pb.altitudes_feet, hop, progress, (wy * 5) / TILE_SIZE) * TILE_SIZE) / 5;
        visualFacing = pb.facings[hop] ?? visualFacing;
        if (!isReducedMotion()) {
          extraOffsetY += sampleWalkStepBobTiles(progress) * TILE_SIZE;
        }
        if (progress >= 0.45 && lastStepNotifiedRef.current < hop) {
          lastStepNotifiedRef.current = hop;
          walkStepRef.current?.(to, [wx, wy, wz], hop);
        }
        if (cancelRef.current) {
          cancelRef.current.current = {
            ...cancelStopPoint(pb.path, pb.altitudes_feet, hop, progress),
            playback_id: pb.id,
          };
        }
      }
    } else if (cancelRef.current) {
      cancelRef.current.current = null;
    }

    if (fx) {
      const fxId = fx.id ?? 0;
      if (combatAnimRef.current.id !== fxId) {
        combatAnimRef.current = {
          id: fxId,
          elapsed: 0,
          impactStarted: fx.phase === "impact",
          impactElapsed: 0,
        };
      }
      const combatDelta = consumePlaybackDelta(delta);
      combatAnimRef.current.elapsed += combatDelta;
      if (fx.phase === "impact") {
        if (!combatAnimRef.current.impactStarted) {
          combatAnimRef.current.impactStarted = true;
          combatAnimRef.current.impactElapsed = 0;
        } else {
          combatAnimRef.current.impactElapsed += combatDelta;
        }
      }

      if (fx.role === "defender" && fx.origin) {
        if (forcedRef.current.id !== fxId) forcedRef.current = { id: fxId, elapsed: 0 };
        forcedRef.current.elapsed += combatDelta;
        const progress = Math.min(1, forcedRef.current.elapsed / (FORCED_MOVE_MS / 1000));
        const a = gridToWorld(fx.origin.x, fx.origin.y, gridWidth, gridHeight);
        wx = a[0] + (wx - a[0]) * progress;
        wz = a[2] + (wz - a[2]) * progress;
      }

      const dx = fx.toward[0] - positionRef.current[0];
      const dz = fx.toward[2] - positionRef.current[2];
      const length = Math.hypot(dx, dz) || 1;
      const nxDir = dx / length;
      const nzDir = dz / length;
      const perpX = -nzDir;
      const perpZ = nxDir;

      if (!isVisualQA()) {
        const motion =
          fx.role === "attacker"
            ? sampleAttackerChoreography({
                elapsedSec: combatAnimRef.current.elapsed,
                delivery: fx.delivery ?? "melee",
                usePoseSheet: fx.usePoseSheet,
                look: cfg,
              })
            : fx.phase === "impact"
              ? sampleDefenderChoreography({
                  impactElapsedSec: combatAnimRef.current.impactElapsed,
                  outcome: fx.outcome,
                  critical: Boolean(fx.critical),
                  downed: Boolean(fx.downedAfterHit),
                  sidestepSign: ((seedHash + fxId) & 1) === 0 ? 1 : -1,
                  usePoseSheet: fx.usePoseSheet,
                  look: cfg,
                })
              : null;

        if (motion) {
          wx += (nxDir * motion.alongTiles + perpX * motion.perpTiles) * TILE_SIZE;
          wz += (nzDir * motion.alongTiles + perpZ * motion.perpTiles) * TILE_SIZE;
          extraOffsetY += motion.verticalTiles * TILE_SIZE;
          scaleX *= motion.scaleX;
          scaleY *= motion.scaleY;
          hitFlash = motion.hitFlash;
        }
      }
    } else {
      combatAnimRef.current.id = -1;
    }

    // Seeded idle vertical breathing for living combatants (disabled in visualQA).
    const tVis = getVisualTime(clock.elapsedTime);
    if (!isVisualQA() && !downedRef.current && controllerRef.current !== "scenery") {
      const period = Math.max(0.8, cfg.units.breathePeriodSec);
      const breath = Math.sin((tVis / period) * Math.PI * 2 + seedPhase);
      scaleY *= 1 + breath * cfg.units.breatheAmp;
    }

    const [nx, nz] = standNudgeForYawSteps(
      rotationStepsRef.current,
      restingWRef.current,
      restingHRef.current,
    );
    const visWx = wx + nx;
    const visWz = wz + nz;
    const sinkY = downedRef.current ? -cfg.units.downed.sinkTiles * TILE_SIZE : 0;

    mesh.layers.set(SPRITE_LAYER);
    if (waterRef.current) {
      waterRef.current.layers.set(SPRITE_LAYER);
      waterRef.current.rotation.z += getAmbientDelta(delta) * 0.3;
      const pulse = 1 + 0.1 * Math.sin(tVis * 5);
      waterRef.current.scale.set(pulse, pulse, 1);
    }
    liftNowRef.current = isReducedMotion()
      ? liftRef.current
      : easeLift(liftNowRef.current, liftRef.current, delta);
    const up = liftNowRef.current;
    if (liftGroupRef.current) liftGroupRef.current.position.y = up;
    mesh.position.set(visWx, sinkY + extraOffsetY, visWz);
    if (dropLineRef.current) {
      dropLineRef.current.visible = up >= DROP_LINE_FROM;
      dropLineRef.current.position.set(wx, up / 2, wz);
      dropLineRef.current.scale.set(1, Math.max(up, 0.001), 1);
    }
    if (elevationRef.current) elevationRef.current.position.y = wy;
    mesh.scale.set(scaleX, scaleY, 1);
    yawTowardCamera(mesh, camera, visWx, visWz);

    // Directional elliptical blob shadow on GROUND_LAYER (offset away from world key light).
    if (shadowRef.current) {
      const span = Math.max(restingWRef.current, restingHRef.current);
      const baseR =
        (span >= 2 ? cfg.units.blobShadow.large : cfg.units.blobShadow.small) * TILE_SIZE;
      const keyAz = (cfg.light.key.azimuthDeg * Math.PI) / 180;
      const offDist = baseR * 0.24;
      shadowRef.current.layers.set(GROUND_LAYER);
      shadowRef.current.position.set(
        wx - Math.sin(keyAz) * offDist,
        0.016,
        wz - Math.cos(keyAz) * offDist,
      );
      shadowRef.current.rotation.set(-Math.PI / 2, 0, -keyAz);
      // Smaller the higher somebody is, as light from above has it.
      const shrink =
        (downedRef.current ? 1.12 : 1.0) * (up > 0 ? Math.max(0.5, Math.min(1, 1.1 - up * 0.08)) : 1);
      shadowRef.current.scale.set(baseR * 1.9 * shrink, baseR * 2.35 * shrink, 1);
      const sMat = shadowRef.current.material as THREE.MeshBasicMaterial;
      sMat.opacity =
        cfg.units.blobShadow.opacity *
        (invisible && !faerie ? 0.35 : 1) *
        (downedRef.current ? 0.65 : 1);
    }

    const frame = displayFrameIndex(visualFacing, camera.position.x, camera.position.z, wx, wz);
    const lodThreshold = Math.max(DEFAULT_ORTHO_ZOOM, cfg.units.defaultOrthoZoom) * 1.05;
    const zoomedIn =
      Boolean(lodSheetUrl) &&
      camera instanceof THREE.OrthographicCamera &&
      camera.zoom > lodThreshold;
    const activeMap = zoomedIn ? mapNear : mapFar;
    const activeNormal = zoomedIn ? normalNear : normalFar;

    // Update lit billboard shader uniforms.
    uniforms.uSpriteMap.value = activeMap;
    uniforms.uNormalMap.value = activeNormal;
    uniforms.uSpriteNormalStrength.value = cfg.spriteNormals.enabled
      ? cfg.spriteNormals.strength
      : 0;
    uniforms.uFrameIndex.value = frame;
    uniforms.uTime.value = tVis;
    uniforms.uWindSwayAmp.value = swayFoliage ? cfg.ground.windAmplitudeTiles * 1.6 : 0;
    uniforms.uWindSwayHz.value = cfg.ground.windHz;
    uniforms.uSeedPhase.value = seedPhase;
    uniforms.uTint.value.set(tint);
    uniforms.uOutlinePx.value = cfg.units.outlinePx;
    uniforms.uOutlineAlpha.value = cfg.units.outlineAlpha;
    uniforms.uOutlineColor.value.set(cfg.palette.outline);
    uniforms.uTeamRimColor.value.set(cfg.palette.threat);
    uniforms.uTeamRimAmount.value = controllerRef.current === "ai" ? cfg.units.teamRimAmount : 0;
    uniforms.uLightFloor.value = cfg.light.spriteLightFloor;
    // Gently harmonize sprite ambient floor tint with the active lighting profile (moonlight / storm / dusk).
    floorTintScratch.set(cfg.light.key.color).lerp(neutralFloorTint, 0.65);
    uniforms.uFloorTint.value.copy(floorTintScratch);
    uniforms.uDowned.value = downedRef.current ? 1 : 0;
    uniforms.uDownedDesat.value = cfg.units.downed.desat;
    uniforms.uDownedDarken.value = cfg.units.downed.darken;
    uniforms.uSubmerged.value = submerged ? 1 : 0;
    uniforms.uHeldUnder.value = heldUnder ? 1 : 0;
    uniforms.uFaerieActive.value = faerie ? 1 : 0;
    if (faerie) {
      const fHex =
        faerie.color === "green"
          ? cfg.damageType.acid
          : faerie.color === "blue"
            ? cfg.damageType.cold
            : cfg.damageType.psychic;
      uniforms.uFaerieColor.value.set(fHex);
    }
    uniforms.uDimMemory.value = dimMemory ? 1 : 0;
    uniforms.uFogTint.value.set(cfg.overlays.fog.hiddenTint);
    uniforms.uHueJitter.value = propHueJitter;
    uniforms.uIsScenery.value = controllerRef.current === "scenery" ? 1 : 0;
    uniforms.uHitFlash.value = hitFlash;
    uniforms.uSpotlightDim.value = spotlightDimRef.current;

    const fadeId = unitIdRef.current;
    if (occludableRef.current && fadeId) {
      const ghosting = occlusion?.ghosting.current.has(fadeId) ?? false;
      opacityStateRef.current = isVisualQA()
        ? ghosting
          ? GHOST_OPACITY
          : 1
        : fadeOpacity(opacityStateRef.current, ghosting, delta);
    } else {
      opacityStateRef.current = invisible && !faerie ? 0.45 : 1;
    }
    uniforms.uOpacity.value = opacityStateRef.current;
  });
  /* eslint-enable react-hooks/immutability */

  const showBlobShadow = controller !== "scenery";

  return (
    <group ref={elevationRef} position={[0, position[1], 0]}>
      {showBlobShadow ? (
        <mesh
          ref={shadowRef}
          position={[position[0], 0.016, position[2]]}
          rotation={[-Math.PI / 2, 0, 0]}
          renderOrder={2}
          raycast={() => {}}
        >
          <planeGeometry args={[1, 1]} />
          <meshBasicMaterial
            map={blobShadowTex}
            transparent
            opacity={look.units.blobShadow.opacity}
            depthWrite={false}
          />
        </mesh>
      ) : null}
      {showBlobShadow ? (
        // From the ground up to the feet, or nobody could tell whose tile a flyer is over.
        <mesh ref={dropLineRef} visible={false} renderOrder={SPRITE_RENDER_ORDER - 1} raycast={() => {}}>
          <cylinderGeometry args={[0.014, 0.014, 1, 6]} />
          <meshBasicMaterial
            color={look.palette.movement}
            transparent
            opacity={0.5}
            depthWrite={false}
          />
        </mesh>
      ) : null}
      <group ref={liftGroupRef} position={[0, lift, 0]}>
        <mesh
          ref={meshRef}
          userData={{ unitId, spriteSheet: sheetUrl }}
          geometry={geometry}
          material={material}
          position={visualPosition}
          scale={[planeSize * propScaleJitter, planeSize * propScaleJitter, 1]}
          renderOrder={SPRITE_RENDER_ORDER}
          raycast={() => {}}
        >
          <UnitStatusIcons effects={effects} name={statusName} hpBar={hpBar} />
          {submerged && (
            <mesh
              ref={waterRef}
              position={[0, heldUnder ? 0.72 : 0.37, 0.01]}
              rotation={[-Math.PI / 2, 0, 0]}
              renderOrder={SPRITE_RENDER_ORDER + 1}
              raycast={() => {}}
            >
              <ringGeometry args={[0.2, 0.225, 24, 1, 0.15, 5.6]} />
              <meshBasicMaterial
                color={look.damageType.cold}
                transparent
                opacity={0.8}
                depthTest={false}
                side={THREE.DoubleSide}
              />
            </mesh>
          )}
        </mesh>
      </group>
    </group>
  );
}

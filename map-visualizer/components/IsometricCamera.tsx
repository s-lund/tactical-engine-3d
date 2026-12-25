"use client";

import { useFrame, useThree } from "@react-three/fiber";
import { useEffect, useLayoutEffect, useRef, type RefObject } from "react";
import * as THREE from "three";

import type { CameraProjectionSnapshot } from "@/components/DamageNumbers";
import { sampleCameraJuice } from "@/lib/combatJuice";
import { LOOK, type LookConfig } from "@/lib/look.config";
import { isReducedMotion, isVisualQA } from "@/lib/visualClock";

const DISTANCE = 22;
const ELEVATION = 18;

/** Matches default combat framing zoom from look.config.ts. Local presentation only. */
export const DEFAULT_ORTHO_ZOOM = LOOK.units.defaultOrthoZoom;
export const MIN_ORTHO_ZOOM = 16;
export const MAX_ORTHO_ZOOM = 88;
/** Pixel-delta scale. Wheel up (negative deltaY) zooms in. */
const WHEEL_ZOOM_SENSITIVITY = 0.0016;
const LARGE_BOARD_BILLBOARD_CLEARANCE = 6;

interface IsometricCameraProps {
  /** Integer steps; each step is 90°. */
  rotationSteps: number;
  enabled?: boolean;
  controlsInset?: number;
  largeBoardSpan?: number;
  baseOrthoZoom?: number;
  look?: LookConfig;
  /** Visible active combatant world XZ for turn-start smart pan (null if hidden/concealed!). */
  focusWorldXZ?: [number, number] | null;
  /** Reaction interrupt focus midpoint XZ + subtle focus framing (F7). */
  reactionFocusXZ?: [number, number] | null;
  /** Session/arena reset key so pan returns cleanly to origin on new encounter. */
  resetKey?: string;
  /** Shared projection snapshot for world-to-screen floating combat numbers. */
  projectionRef?: RefObject<CameraProjectionSnapshot>;
}

function wheelDeltaPixels(event: WheelEvent): number {
  if (event.deltaMode === WheelEvent.DOM_DELTA_LINE) {
    return event.deltaY * 16;
  }
  if (event.deltaMode === WheelEvent.DOM_DELTA_PAGE) {
    return event.deltaY * 800;
  }
  return event.deltaY;
}

export function clampOrthoZoom(value: number, minimum = MIN_ORTHO_ZOOM): number {
  return Math.min(MAX_ORTHO_ZOOM, Math.max(minimum, value));
}

function readUrlZoom(): number | null {
  if (typeof window === "undefined") return null;
  const raw = new URLSearchParams(window.location.search).get("zoom");
  if (raw == null || raw === "") return null;
  const parsed = Number(raw);
  return Number.isFinite(parsed) ? clampOrthoZoom(parsed) : null;
}

function targetYawForSteps(rotationSteps: number): number {
  return (((rotationSteps % 4) + 4) % 4) * (Math.PI / 2) + Math.PI / 4;
}

function shortestAngleDiff(from: number, to: number): number {
  let diff = ((to - from + Math.PI) % (Math.PI * 2)) - Math.PI;
  if (diff < -Math.PI) diff += Math.PI * 2;
  return diff;
}

/**
 * Orthographic isometric camera with Phase 5 direction:
 * - Smooth 300ms ease-in-out Q/E 90-degree yaw orbit (snaps in visualQA / fixed QA zoom)
 * - Visibility-safe turn-start smart pan when active actor sits outside central 60% safe zone
 * - Squared-trauma XY screen shake (zero camera roll) + crit +6% zoom punch-in
 * - Preserves fixed-camera QA (`?zoom=...` / `?visualQA=1`) lookAt(0,0,0) contract verbatim
 */
export function IsometricCamera({
  rotationSteps,
  enabled = true,
  controlsInset = 0,
  largeBoardSpan,
  baseOrthoZoom = DEFAULT_ORTHO_ZOOM,
  look = LOOK,
  focusWorldXZ = null,
  reactionFocusXZ = null,
  resetKey = "",
  projectionRef,
}: IsometricCameraProps) {
  const { camera, gl, size } = useThree();
  const narrowScale = Math.min(1, Math.max(1, size.width - 96) / 800);
  const layoutScale =
    (narrowScale * size.height) /
    Math.max(1, size.height + Math.max(0, controlsInset - 200));
  const projectedHeight =
    largeBoardSpan == null
      ? 0
      : (largeBoardSpan * ELEVATION) / Math.hypot(DISTANCE, ELEVATION) +
        LARGE_BOARD_BILLBOARD_CLEARANCE;
  const defaultZoom =
    projectedHeight > 0 && layoutScale > 0
      ? Math.min(
          baseOrthoZoom,
          Math.max(1, size.height - 32) / (projectedHeight * layoutScale),
        )
      : baseOrthoZoom;

  const initialUrlZoom = readUrlZoom();
  const fixedUrlZoom = useRef(initialUrlZoom);
  const zoomRef = useRef<number | null>(initialUrlZoom);
  const cameraRef = useRef(camera);
  const currentYawRef = useRef(targetYawForSteps(rotationSteps));
  const panCurrentRef = useRef<[number, number]>([0, 0]);
  const panTargetRef = useRef<[number, number]>([0, 0]);
  const lastFocusKeyRef = useRef<string>("");
  const lastResetKeyRef = useRef<string>(resetKey);

  // Reusable scratch vectors (zero per-frame heap allocation).
  const rightVecRef = useRef(new THREE.Vector3());
  const upVecRef = useRef(new THREE.Vector3());
  const projVecRef = useRef(new THREE.Vector3());

  useLayoutEffect(() => {
    cameraRef.current = camera;
  }, [camera]);

  // Reset pan when encounter/arena resets.
  useEffect(() => {
    if (lastResetKeyRef.current !== resetKey) {
      lastResetKeyRef.current = resetKey;
      panCurrentRef.current = [0, 0];
      panTargetRef.current = [0, 0];
      lastFocusKeyRef.current = "";
    }
  }, [resetKey]);

  // Turn-start smart pan (only if visible active actor sits outside central safeAreaFraction).
  useEffect(() => {
    if (isVisualQA() || isReducedMotion() || fixedUrlZoom.current != null) {
      panTargetRef.current = [0, 0];
      panCurrentRef.current = [0, 0];
      return;
    }
    if (reactionFocusXZ) {
      panTargetRef.current = [reactionFocusXZ[0], reactionFocusXZ[1]];
      return;
    }
    if (!focusWorldXZ) return;
    const key = `${focusWorldXZ[0].toFixed(2)},${focusWorldXZ[1].toFixed(2)}`;
    if (key === lastFocusKeyRef.current) return;
    lastFocusKeyRef.current = key;

    const cam = cameraRef.current;
    if (!(cam instanceof THREE.OrthographicCamera)) return;
    const v = projVecRef.current.set(focusWorldXZ[0], 0.8, focusWorldXZ[1]);
    v.project(cam);
    const safeLimit = Math.max(0.25, Math.min(0.9, look.juice.camera.safeAreaFraction));
    if (Math.abs(v.x) > safeLimit || Math.abs(v.y) > safeLimit) {
      // Gently pull toward the actor without leaving the arena center completely behind.
      panTargetRef.current = [focusWorldXZ[0] * 0.55, focusWorldXZ[1] * 0.55];
    }
  }, [focusWorldXZ, reactionFocusXZ, look.juice.camera.safeAreaFraction]);

  useEffect(() => {
    const el = gl.domElement;
    const onWheel = (event: WheelEvent) => {
      event.preventDefault();
      const next =
        (zoomRef.current ?? defaultZoom) *
        Math.exp(-wheelDeltaPixels(event) * WHEEL_ZOOM_SENSITIVITY);
      zoomRef.current = clampOrthoZoom(next, Math.min(MIN_ORTHO_ZOOM, defaultZoom));
      const cam = cameraRef.current;
      if (cam instanceof THREE.OrthographicCamera) {
        cam.zoom = zoomRef.current * layoutScale;
        cam.updateProjectionMatrix();
      }
    };
    el.addEventListener("wheel", onWheel, { passive: false });
    return () => {
      el.removeEventListener("wheel", onWheel);
    };
  }, [defaultZoom, gl, layoutScale]);

  useFrame(({ camera }, delta) => {
    if (!enabled) return;
    if (!(camera instanceof THREE.OrthographicCamera)) return;

    const dt = Math.min(0.1, Math.max(0, delta));
    const fixedCamera = fixedUrlZoom.current != null || isVisualQA() || isReducedMotion();

    // 1. Q/E 90-degree yaw orbit tween (instant in visualQA / fixed QA / reduced motion).
    const targetYaw = targetYawForSteps(rotationSteps);
    if (fixedCamera || look.juice.camera.rotateMs <= 0) {
      currentYawRef.current = targetYaw;
    } else {
      const diff = shortestAngleDiff(currentYawRef.current, targetYaw);
      if (Math.abs(diff) < 0.0008) {
        currentYawRef.current = targetYaw;
      } else {
        const rate = 1 - Math.exp((-dt * 1000 * 6.5) / Math.max(80, look.juice.camera.rotateMs));
        currentYawRef.current += diff * rate;
      }
    }
    const yaw = currentYawRef.current;

    // 2. Smooth pan toward visible active actor or reaction focus pair.
    if (fixedCamera) {
      // Deterministic framing: keep origin for fixed QA, or shift reaction pair cleanly above F7 card.
      if (reactionFocusXZ && fixedUrlZoom.current == null) {
        panCurrentRef.current = [
          reactionFocusXZ[0] * 0.55 + Math.sin(yaw) * 1.15,
          reactionFocusXZ[1] * 0.55 + Math.cos(yaw) * 1.15,
        ];
      } else {
        panCurrentRef.current = [0, 0];
      }
    } else {
      const rx = reactionFocusXZ
        ? reactionFocusXZ[0] * 0.55 + Math.sin(yaw) * 1.15
        : panTargetRef.current[0];
      const rz = reactionFocusXZ
        ? reactionFocusXZ[1] * 0.55 + Math.cos(yaw) * 1.15
        : panTargetRef.current[1];
      const panRate = 1 - Math.exp((-dt * 1000 * 5.2) / Math.max(100, look.juice.camera.panMs));
      panCurrentRef.current[0] += (rx - panCurrentRef.current[0]) * panRate;
      panCurrentRef.current[1] += (rz - panCurrentRef.current[1]) * panRate;
    }

    // 3. Squared-trauma XY screen shake (zero camera roll!) + crit punch-in zoom.
    const { offsetPxX, offsetPxY, zoomMultiplier } = sampleCameraJuice(dt, look);
    const reactionZoom = reactionFocusXZ && fixedUrlZoom.current == null ? 1.08 : 1.0;
    const baseZoom = (zoomRef.current ?? defaultZoom) * layoutScale;
    const finalZoom = baseZoom * zoomMultiplier * reactionZoom;

    const targetX = panCurrentRef.current[0];
    const targetZ = panCurrentRef.current[1];

    camera.position.set(
      targetX + Math.sin(yaw) * DISTANCE,
      ELEVATION,
      targetZ + Math.cos(yaw) * DISTANCE,
    );
    camera.lookAt(targetX, 0, targetZ);

    if (offsetPxX !== 0 || offsetPxY !== 0) {
      const worldPerPx = 1 / Math.max(1, finalZoom);
      camera.updateMatrixWorld();
      rightVecRef.current.setFromMatrixColumn(camera.matrixWorld, 0);
      upVecRef.current.setFromMatrixColumn(camera.matrixWorld, 1);
      const sx = offsetPxX * worldPerPx;
      const sy = offsetPxY * worldPerPx;
      camera.position.addScaledVector(rightVecRef.current, sx);
      camera.position.addScaledVector(upVecRef.current, sy);
      camera.lookAt(
        targetX + rightVecRef.current.x * sx + upVecRef.current.x * sy,
        rightVecRef.current.y * sx + upVecRef.current.y * sy,
        targetZ + rightVecRef.current.z * sx + upVecRef.current.z * sy,
      );
    }

    if (camera.zoom !== finalZoom) {
      camera.zoom = finalZoom;
      camera.updateProjectionMatrix();
    }
    camera.updateMatrixWorld();

    if (projectionRef?.current) {
      projectionRef.current.matrixWorldInverse.copy(camera.matrixWorldInverse);
      projectionRef.current.projectionMatrix.copy(camera.projectionMatrix);
      projectionRef.current.width = size.width;
      projectionRef.current.height = size.height;
      projectionRef.current.ready = true;
    }
  });

  return null;
}

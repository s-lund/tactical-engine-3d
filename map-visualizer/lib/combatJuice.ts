/**
 * Centralized presentation-only combat juice state (Phase 5).
 *
 * Drives squared-trauma camera shake, crit zoom punch-in, short impact flash lights,
 * live moving projectile lights, directional slash/burst VFX, surface step puffs,
 * floating combat numbers, and persistent decals without inventing game rules.
 *
 * Zero Math.random(); disabled cleanly under `?visualQA=1` and Reduce Motion.
 */

import type { LookConfig } from "./look.config";
import type { DecalTraceKind } from "./combatChoreography";
import { seededFloat } from "./seededRandom";
import type { TerrainSurfaceId } from "./terrainSurface";
import { isReducedMotion, isVisualQA } from "./visualClock";

export interface DynamicFlashLight {
  id: string;
  x: number;
  y: number;
  z: number;
  color: string;
  intensity: number;
  distanceTiles: number;
  createdAtMs: number;
  durationMs: number;
}

export interface MovingProjectileLight {
  id: string;
  x: number;
  y: number;
  z: number;
  color: string;
  intensity: number;
  distanceTiles: number;
}

export interface FloatingCombatNumber {
  id: string;
  text: string;
  sublabel?: string;
  worldX: number;
  worldY: number;
  worldZ: number;
  color: string;
  critical: boolean;
  kind: "damage" | "partyHurt" | "heal" | "miss" | "save";
  createdAtMs: number;
  /** Stamped on the first painted animation frame so load/frame hitches never eat visibility. */
  firstRenderedAtMs: number | null;
  durationMs: number;
  fadeMs: number;
  risePx: number;
  jitterX: number;
  stackIndex: number;
}

export interface SlashArcEvent {
  id: string;
  fromX: number;
  fromZ: number;
  toX: number;
  toZ: number;
  heightY: number;
  color: string;
  critical: boolean;
  createdAtMs: number;
  durationMs: number;
}

export interface ImpactBurstEvent {
  id: string;
  x: number;
  y: number;
  z: number;
  dirX: number;
  dirZ: number;
  color: string;
  secondaryColor: string;
  count: number;
  critical: boolean;
  seedKey: string;
  createdAtMs: number;
  durationMs: number;
}

export interface StepVfxEvent {
  id: string;
  x: number;
  y: number;
  z: number;
  surface: TerrainSurfaceId;
  seedKey: string;
  createdAtMs: number;
  durationMs: number;
}

export interface PersistentDecalRecord {
  id: string;
  x: number;
  z: number;
  tileX: number;
  tileY: number;
  kind: DecalTraceKind;
  radiusTiles: number;
  rotationRad: number;
  variant: number;
  createdAtMs: number;
  /** True for pre-existing aftermath traces (F9 / reload) so age starts settled. */
  settled: boolean;
  /** Optional growing pool duration (e.g. 1200ms on newly downed foe). */
  growMs: number;
}

interface CameraPunchState {
  active: boolean;
  elapsedSec: number;
  peakZoom: number;
}

let trauma = 0;
let shakeClockSec = 0;
const critPunch: CameraPunchState = { active: false, elapsedSec: 0, peakZoom: 0 };

let movingProjectileLight: MovingProjectileLight | null = null;
const flashLights: DynamicFlashLight[] = [];
const floatingNumbers: FloatingCombatNumber[] = [];
const slashArcs: SlashArcEvent[] = [];
const impactBursts: ImpactBurstEvent[] = [];
const stepVfxEvents: StepVfxEvent[] = [];
const liveDecals: PersistentDecalRecord[] = [];
let decalArenaKey = "";

const numberListeners = new Set<() => void>();
const decalListeners = new Set<() => void>();
let numberVersion = 0;
let decalVersion = 0;

function nowMs(): number {
  return typeof performance !== "undefined" ? performance.now() : Date.now();
}

function notifyNumbers(): void {
  numberVersion += 1;
  for (const fn of numberListeners) fn();
}

function notifyDecals(): void {
  decalVersion += 1;
  for (const fn of decalListeners) fn();
}

/** Deterministic smooth 1D value noise for zero-roll trauma camera shake. */
function smoothNoise1D(x: number, seed: number): number {
  const i = Math.floor(x);
  const f = x - i;
  const s = f * f * (3 - 2 * f);
  const a = seededFloat(`shake:${seed}:${i}`) * 2 - 1;
  const b = seededFloat(`shake:${seed}:${i + 1}`) * 2 - 1;
  return a + (b - a) * s;
}

export function addCameraTrauma(amount: number): void {
  if (isReducedMotion() || amount <= 0) return;
  trauma = Math.min(1, trauma + amount);
}

export function triggerCritZoomPunch(look: LookConfig): void {
  if (isReducedMotion() || look.juice.camera.critZoom <= 0) return;
  critPunch.active = true;
  critPunch.elapsedSec = 0;
  critPunch.peakZoom = look.juice.camera.critZoom;
}

/**
 * Advance camera shake + crit punch-in by deltaSec and return pixel XY offset
 * (zero roll!) plus multiplicative zoom factor. Always exact (0, 0, 1) under
 * `?visualQA=1` or Reduce Motion.
 */
export function sampleCameraJuice(
  deltaSec: number,
  look: LookConfig,
): { offsetPxX: number; offsetPxY: number; zoomMultiplier: number } {
  if (isReducedMotion() || isVisualQA()) {
    trauma = 0;
    critPunch.active = false;
    return { offsetPxX: 0, offsetPxY: 0, zoomMultiplier: 1 };
  }

  const dt = Math.min(0.1, Math.max(0, deltaSec));
  let offsetPxX = 0;
  let offsetPxY = 0;

  if (trauma > 0.0001) {
    shakeClockSec += dt * 26;
    const mag = trauma * trauma * look.juice.shake.maxOffsetPx;
    offsetPxX = smoothNoise1D(shakeClockSec, 11) * mag;
    offsetPxY = smoothNoise1D(shakeClockSec + 17.3, 29) * mag;
    trauma = Math.max(0, trauma - look.juice.shake.decayPerSec * dt);
  }

  let zoomMultiplier = 1;
  if (critPunch.active) {
    critPunch.elapsedSec += dt;
    const tMs = critPunch.elapsedSec * 1000;
    if (tMs < 120) {
      const p = tMs / 120;
      zoomMultiplier = 1 + critPunch.peakZoom * (1 - (1 - p) * (1 - p));
    } else if (tMs < 520) {
      const p = (tMs - 120) / 400;
      const ease = 1 - p * p * (3 - 2 * p);
      zoomMultiplier = 1 + critPunch.peakZoom * ease;
    } else {
      critPunch.active = false;
      zoomMultiplier = 1;
    }
  }

  return { offsetPxX, offsetPxY, zoomMultiplier };
}

export function resetCameraJuice(): void {
  trauma = 0;
  shakeClockSec = 0;
  critPunch.active = false;
  critPunch.elapsedSec = 0;
}

export function setMovingProjectileLight(light: MovingProjectileLight | null): void {
  movingProjectileLight = light;
}

export function getMovingProjectileLight(): MovingProjectileLight | null {
  return movingProjectileLight;
}

export function pushImpactFlashLight(params: Omit<DynamicFlashLight, "createdAtMs">): void {
  if (isVisualQA()) return;
  flashLights.push({ ...params, createdAtMs: nowMs() });
  if (flashLights.length > 6) flashLights.shift();
}

export function readActiveFlashLights(): DynamicFlashLight[] {
  const now = nowMs();
  for (let i = flashLights.length - 1; i >= 0; i -= 1) {
    if (now - flashLights[i].createdAtMs > flashLights[i].durationMs) {
      flashLights.splice(i, 1);
    }
  }
  return flashLights;
}

export function pushSlashArc(params: Omit<SlashArcEvent, "createdAtMs">): void {
  if (isVisualQA()) return;
  slashArcs.push({ ...params, createdAtMs: nowMs() });
  if (slashArcs.length > 10) slashArcs.shift();
}

export function readActiveSlashArcs(): SlashArcEvent[] {
  const now = nowMs();
  for (let i = slashArcs.length - 1; i >= 0; i -= 1) {
    if (now - slashArcs[i].createdAtMs > slashArcs[i].durationMs) {
      slashArcs.splice(i, 1);
    }
  }
  return slashArcs;
}

export function pushImpactBurst(params: Omit<ImpactBurstEvent, "createdAtMs">): void {
  if (isVisualQA()) return;
  impactBursts.push({ ...params, createdAtMs: nowMs() });
  if (impactBursts.length > 12) impactBursts.shift();
}

export function readActiveImpactBursts(): ImpactBurstEvent[] {
  const now = nowMs();
  for (let i = impactBursts.length - 1; i >= 0; i -= 1) {
    if (now - impactBursts[i].createdAtMs > impactBursts[i].durationMs) {
      impactBursts.splice(i, 1);
    }
  }
  return impactBursts;
}

export function pushStepVfx(params: Omit<StepVfxEvent, "createdAtMs">): void {
  if (isVisualQA()) return;
  stepVfxEvents.push({ ...params, createdAtMs: nowMs() });
  if (stepVfxEvents.length > 24) stepVfxEvents.shift();
}

export function readActiveStepVfx(): StepVfxEvent[] {
  const now = nowMs();
  for (let i = stepVfxEvents.length - 1; i >= 0; i -= 1) {
    if (now - stepVfxEvents[i].createdAtMs > stepVfxEvents[i].durationMs) {
      stepVfxEvents.splice(i, 1);
    }
  }
  return stepVfxEvents;
}

export function pushFloatingNumber(
  params: Omit<FloatingCombatNumber, "createdAtMs" | "firstRenderedAtMs" | "jitterX" | "stackIndex"> & {
    seedKey: string;
    jitterPx: number;
  },
): void {
  if (isVisualQA()) return;
  const now = nowMs();
  // Prune expired entries first (respecting firstRenderedAtMs + 5s background-tab safety cap).
  for (let i = floatingNumbers.length - 1; i >= 0; i -= 1) {
    const item = floatingNumbers[i];
    const expired =
      item.firstRenderedAtMs != null
        ? now - item.firstRenderedAtMs > item.durationMs
        : now - item.createdAtMs > item.durationMs + 5000;
    if (expired) {
      floatingNumbers.splice(i, 1);
    }
  }
  // Vertical stacking if another active number is within 0.75 world units.
  let stackIndex = 0;
  for (const existing of floatingNumbers) {
    const refTime = existing.firstRenderedAtMs ?? existing.createdAtMs;
    if (
      Math.hypot(existing.worldX - params.worldX, existing.worldZ - params.worldZ) < 0.75 &&
      now - refTime < existing.durationMs * 0.65
    ) {
      stackIndex = Math.max(stackIndex, existing.stackIndex + 1);
    }
  }
  const jitterX = (seededFloat(`num:${params.seedKey}`) * 2 - 1) * params.jitterPx;
  floatingNumbers.push({
    id: params.id,
    text: params.text,
    sublabel: params.sublabel,
    worldX: params.worldX,
    worldY: params.worldY,
    worldZ: params.worldZ,
    color: params.color,
    critical: params.critical,
    kind: params.kind,
    createdAtMs: now,
    firstRenderedAtMs: null,
    durationMs: params.durationMs,
    fadeMs: params.fadeMs,
    risePx: params.risePx,
    jitterX,
    stackIndex,
  });
  if (floatingNumbers.length > 20) floatingNumbers.shift();
  notifyNumbers();
}

export function pruneAndGetFloatingNumbers(stampFirstRender = false): readonly FloatingCombatNumber[] {
  const now = nowMs();
  let changed = false;
  for (let i = floatingNumbers.length - 1; i >= 0; i -= 1) {
    const item = floatingNumbers[i];
    if (stampFirstRender && item.firstRenderedAtMs == null) {
      item.firstRenderedAtMs = now;
    }
    const expired =
      item.firstRenderedAtMs != null
        ? now - item.firstRenderedAtMs > item.durationMs
        : now - item.createdAtMs > item.durationMs + 5000;
    if (expired) {
      floatingNumbers.splice(i, 1);
      changed = true;
    }
  }
  if (changed) notifyNumbers();
  return floatingNumbers;
}

export function subscribeFloatingNumbers(listener: () => void): () => void {
  numberListeners.add(listener);
  return () => {
    numberListeners.delete(listener);
  };
}

export function getFloatingNumbersVersion(): number {
  return numberVersion;
}

export function syncDecalArena(arenaKey: string): void {
  if (decalArenaKey === arenaKey) return;
  decalArenaKey = arenaKey;
  liveDecals.length = 0;
  floatingNumbers.length = 0;
  slashArcs.length = 0;
  impactBursts.length = 0;
  stepVfxEvents.length = 0;
  flashLights.length = 0;
  movingProjectileLight = null;
  resetCameraJuice();
  notifyNumbers();
  notifyDecals();
}

export function pushPersistentDecal(
  record: Omit<PersistentDecalRecord, "createdAtMs">,
  maxCap: number,
): void {
  if (liveDecals.some((d) => d.id === record.id)) return;
  liveDecals.push({
    ...record,
    createdAtMs: nowMs(),
  });
  const cap = Math.max(1, maxCap);
  while (liveDecals.length > cap) {
    liveDecals.shift();
  }
  notifyDecals();
}

export function getLiveDecals(): readonly PersistentDecalRecord[] {
  return liveDecals;
}

export function subscribeLiveDecals(listener: () => void): () => void {
  decalListeners.add(listener);
  return () => {
    decalListeners.delete(listener);
  };
}

export function getLiveDecalsVersion(): number {
  return decalVersion;
}

export function clearAllCombatJuice(): void {
  decalArenaKey = "";
  liveDecals.length = 0;
  floatingNumbers.length = 0;
  slashArcs.length = 0;
  impactBursts.length = 0;
  stepVfxEvents.length = 0;
  flashLights.length = 0;
  movingProjectileLight = null;
  resetCameraJuice();
  notifyNumbers();
  notifyDecals();
}

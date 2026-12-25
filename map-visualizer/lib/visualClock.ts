/**
 * Central deterministic presentation clock and Visual QA / Reduce Motion state.
 *
 * When `?visualQA=1` is present:
 * - presentation time is frozen at VISUAL_QA_FROZEN_TIME (1.0 s),
 * - ambient deltas return 0,
 * - screen shake, hit-stop, torch flicker, grain stepping, idle bobbing, and SFX are disabled.
 */

export const VISUAL_QA_FROZEN_TIME = 1.0;

let qaOverride: boolean | null = null;
let reducedMotion = false;
let hitStopRemainingSec = 0;

const listeners = new Set<() => void>();

function emit(): void {
  for (const listener of listeners) {
    listener();
  }
}

function readSearchFlag(name: string, search?: string): boolean {
  const raw =
    search !== undefined
      ? search
      : typeof window !== "undefined"
        ? window.location.search
        : "";
  if (!raw) return false;
  const value = new URLSearchParams(raw).get(name);
  return value === "1" || value === "true";
}

/** True when `?visualQA=1` is active (or overridden in tests). */
export function isVisualQA(search?: string): boolean {
  if (qaOverride !== null && search === undefined) return qaOverride;
  return readSearchFlag("visualQA", search);
}

/** True when `?tune=1` is present in the URL. */
export function isTuneMode(search?: string): boolean {
  return readSearchFlag("tune", search);
}

/** Test-only helper to force Visual QA mode in non-browser assertions. */
export function setVisualQAOverride(value: boolean | null): void {
  qaOverride = value;
  emit();
}

/** True when user enabled Reduce Motion (or system prefers-reduced-motion) or visualQA is active. */
export function isReducedMotion(): boolean {
  if (isVisualQA()) return true;
  if (reducedMotion) return true;
  if (typeof window !== "undefined" && typeof window.matchMedia === "function") {
    return window.matchMedia("(prefers-reduced-motion: reduce)").matches;
  }
  return false;
}

export function getReducedMotionSetting(): boolean {
  return reducedMotion;
}

export function setReducedMotion(value: boolean): void {
  if (reducedMotion === value) return;
  reducedMotion = value;
  emit();
}

export function subscribeVisualClock(listener: () => void): () => void {
  listeners.add(listener);
  return () => {
    listeners.delete(listener);
  };
}

/**
 * Presentation time for shaders and ambient animations (pure function of time).
 * Frozen at 1.0 s in `?visualQA=1`.
 */
export function getVisualTime(elapsedSeconds: number): number {
  return isVisualQA() ? VISUAL_QA_FROZEN_TIME : elapsedSeconds;
}

/**
 * Ambient animation delta. Returns 0 in `?visualQA=1`.
 */
export function getAmbientDelta(deltaSeconds: number): number {
  return isVisualQA() ? 0 : deltaSeconds;
}

/**
 * Trigger a playback-only hit-stop pause (never freezes ambient rendering).
 * Ignored under `?visualQA=1` or Reduce Motion.
 */
export function triggerHitStop(durationMs: number): void {
  if (isReducedMotion() || durationMs <= 0) return;
  hitStopRemainingSec = Math.max(hitStopRemainingSec, durationMs / 1000);
}

/**
 * Consume playback-clock delta while respecting active hit-stop.
 * Ambient animation continues untouched.
 */
export function consumePlaybackDelta(deltaSeconds: number): number {
  if (hitStopRemainingSec <= 0) return deltaSeconds;
  if (deltaSeconds <= hitStopRemainingSec) {
    hitStopRemainingSec -= deltaSeconds;
    return 0;
  }
  const remainder = deltaSeconds - hitStopRemainingSec;
  hitStopRemainingSec = 0;
  return remainder;
}

export function resetHitStop(): void {
  hitStopRemainingSec = 0;
}

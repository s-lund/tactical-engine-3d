/**
 * Phase 7 — Spatial & Surface-Aware Web Audio Soundscape Engine.
 *
 * Layered Foley Web Audio engine pairing curated Mixkit Free & OpenGameArt CC0
 * WAV combat, shield, armor, elemental magic, and surface footstep recordings with
 * the procedural overcast marsh wind, interior stone chamber tone, water drips,
 * and visible torch/brazier crackle ambience beds.
 *
 * Strict invariants:
 * - Zero external network dependencies at runtime (local /sfx/*.wav + Web Audio).
 * - Strictly silent in `?visualQA=1` and when muted or tab hidden.
 * - Strictly zero audio for concealed/unseen actors (callers gate by visibility).
 * - Zero console errors when AudioContext is blocked or unavailable.
 */

import {
  planCombatImpactAudio,
  planFootstepAudio,
  planMeleeWindupAudio,
  planProjectileLaunchAudio,
  SFX_SAMPLE_URLS,
  type CombatImpactAudioParams,
  type FootstepAudioParams,
  type MeleeWindupAudioParams,
  type ProjectileLaunchAudioParams,
  type SamplePlayLayer,
  type SfxSampleId,
} from "./combatAudioProfile";
import { LOOK, resolveLookConfig, subscribeLookConfig, type AmbientProfileId } from "./look.config";
import { seededFloat } from "./seededRandom";
import { isVisualQA } from "./visualClock";

const PREFS_STORAGE_KEY = "tactical-audio-prefs-v1";

export interface AudioPrefsSnapshot {
  muted: boolean;
  masterVolume: number;
  sfxVolume: number;
  ambienceVolume: number;
  unlocked: boolean;
}

let prefs: AudioPrefsSnapshot = {
  muted: LOOK.audio.muted,
  masterVolume: LOOK.audio.masterVolume,
  sfxVolume: LOOK.audio.sfxVolume,
  ambienceVolume: LOOK.audio.ambienceVolume,
  unlocked: false,
};
let prefsLoaded = false;
let prefsListenersRegistered = false;

const prefListeners = new Set<() => void>();

function notifyPrefs(): void {
  for (const fn of prefListeners) fn();
}

function clamp01(v: number): number {
  return Math.min(1, Math.max(0, Number.isFinite(v) ? v : 0));
}

function loadPrefsOnce(): void {
  if (prefsLoaded || typeof window === "undefined") return;
  prefsLoaded = true;
  try {
    const raw = window.localStorage.getItem(PREFS_STORAGE_KEY);
    if (raw) {
      const parsed = JSON.parse(raw) as Partial<AudioPrefsSnapshot>;
      prefs = {
        ...prefs,
        muted: typeof parsed.muted === "boolean" ? parsed.muted : prefs.muted,
        masterVolume:
          typeof parsed.masterVolume === "number"
            ? clamp01(parsed.masterVolume)
            : prefs.masterVolume,
        sfxVolume:
          typeof parsed.sfxVolume === "number" ? clamp01(parsed.sfxVolume) : prefs.sfxVolume,
        ambienceVolume:
          typeof parsed.ambienceVolume === "number"
            ? clamp01(parsed.ambienceVolume)
            : prefs.ambienceVolume,
      };
    }
  } catch {
    /* localStorage is optional */
  }
}

function savePrefs(): void {
  if (typeof window === "undefined") return;
  try {
    window.localStorage.setItem(
      PREFS_STORAGE_KEY,
      JSON.stringify({
        muted: prefs.muted,
        masterVolume: prefs.masterVolume,
        sfxVolume: prefs.sfxVolume,
        ambienceVolume: prefs.ambienceVolume,
      }),
    );
  } catch {
    /* localStorage is optional */
  }
}

// --- Web Audio graph state ---
let audioCtx: AudioContext | null = null;
let masterGain: GainNode | null = null;
let sfxGain: GainNode | null = null;
let ambienceGain: GainNode | null = null;
let noiseBuffer: AudioBuffer | null = null;
const decodedSamples = new Map<SfxSampleId, AudioBuffer>();
const samplePromises = new Map<SfxSampleId, Promise<AudioBuffer | null>>();

// Continuous procedural ambience nodes (kept intact — overcast wind, chamber tone, fire crackle).
interface AmbienceBed {
  windSrc: AudioBufferSourceNode;
  windFilter: BiquadFilterNode;
  windGain: GainNode;
  roomSrc: AudioBufferSourceNode;
  roomFilter: BiquadFilterNode;
  roomGain: GainNode;
  fireSrc: AudioBufferSourceNode;
  fireFilter: BiquadFilterNode;
  fireGain: GainNode;
  rainSrc: AudioBufferSourceNode;
  rainFilter: BiquadFilterNode;
  rainGain: GainNode;
  lfo: OscillatorNode;
  lfoGain: GainNode;
}
let ambienceBed: AmbienceBed | null = null;
let lastAmbienceProfile: AmbientProfileId = "blackmarsh-dusk";
let lastAmbienceFire = false;
let lastAmbienceActive = false;
let dripTimerId: number | null = null;

function effectiveVolumes(): { master: number; sfx: number; ambience: number; muted: boolean } {
  const cfg = resolveLookConfig().audio;
  const muted = isVisualQA() || prefs.muted || cfg.muted;
  return {
    muted,
    master: muted ? 0 : clamp01(prefs.masterVolume),
    sfx: clamp01(prefs.sfxVolume),
    ambience: clamp01(prefs.ambienceVolume),
  };
}

function syncGainNodes(): void {
  if (!audioCtx || !masterGain || !sfxGain || !ambienceGain) return;
  const now = audioCtx.currentTime;
  const hidden = typeof document !== "undefined" && document.hidden;
  const vol = effectiveVolumes();
  const targetMaster = hidden || vol.muted ? 0 : vol.master;
  masterGain.gain.setTargetAtTime(targetMaster, now, 0.04);
  sfxGain.gain.setTargetAtTime(vol.sfx, now, 0.04);
  ambienceGain.gain.setTargetAtTime(vol.ambience, now, 0.08);
}

function createDeterministicNoiseBuffer(ctx: AudioContext, seconds = 4): AudioBuffer {
  const length = Math.max(1, Math.floor(ctx.sampleRate * seconds));
  const buffer = ctx.createBuffer(1, length, ctx.sampleRate);
  const data = buffer.getChannelData(0);
  // Seeded LCG white noise (zero Math.random).
  let state = 0x51a7b3cd;
  for (let i = 0; i < length; i += 1) {
    state = (Math.imul(state, 1664525) + 1013904223) >>> 0;
    data[i] = (state / 0xffffffff) * 2 - 1;
  }
  return buffer;
}

function ensureAudioContext(): AudioContext | null {
  if (typeof window === "undefined" || isVisualQA()) return null;
  if (audioCtx) return audioCtx;
  const Ctor =
    window.AudioContext ??
    (window as unknown as { webkitAudioContext?: typeof AudioContext }).webkitAudioContext;
  if (!Ctor) return null;
  try {
    const ctx = new Ctor();
    const m = ctx.createGain();
    const s = ctx.createGain();
    const a = ctx.createGain();
    s.connect(m);
    a.connect(m);
    m.connect(ctx.destination);
    audioCtx = ctx;
    masterGain = m;
    sfxGain = s;
    ambienceGain = a;
    noiseBuffer = createDeterministicNoiseBuffer(ctx, 4);
    syncGainNodes();
    return ctx;
  } catch {
    return null;
  }
}

function loadSample(ctx: AudioContext, id: SfxSampleId): Promise<AudioBuffer | null> {
  const cached = decodedSamples.get(id);
  if (cached) return Promise.resolve(cached);
  const inflight = samplePromises.get(id);
  if (inflight) return inflight;

  const p = fetch(SFX_SAMPLE_URLS[id])
    .then((res) => (res.ok ? res.arrayBuffer() : null))
    .then((buf) => (buf ? ctx.decodeAudioData(buf) : null))
    .then((decoded) => {
      if (decoded) decodedSamples.set(id, decoded);
      return decoded;
    })
    .catch(() => null)
    .finally(() => {
      samplePromises.delete(id);
    });
  samplePromises.set(id, p);
  return p;
}

function preloadSamples(ctx: AudioContext): void {
  for (const key of Object.keys(SFX_SAMPLE_URLS) as SfxSampleId[]) {
    if (!decodedSamples.has(key) && !samplePromises.has(key)) {
      void loadSample(ctx, key);
    }
  }
}

function ensureAmbienceBed(ctx: AudioContext): AmbienceBed | null {
  if (ambienceBed) return ambienceBed;
  if (!ambienceGain || !noiseBuffer) return null;

  // 1. Overcast marsh wind bed (slow LFO modulated bandpass).
  const windSrc = ctx.createBufferSource();
  windSrc.buffer = noiseBuffer;
  windSrc.loop = true;
  const windFilter = ctx.createBiquadFilter();
  windFilter.type = "bandpass";
  windFilter.frequency.value = 260;
  windFilter.Q.value = 1.6;
  const windGain = ctx.createGain();
  windGain.gain.value = 0;

  const lfo = ctx.createOscillator();
  lfo.type = "sine";
  lfo.frequency.value = 0.14;
  const lfoGain = ctx.createGain();
  lfoGain.gain.value = 95;
  lfo.connect(lfoGain);
  lfoGain.connect(windFilter.frequency);

  windSrc.connect(windFilter);
  windFilter.connect(windGain);
  windGain.connect(ambienceGain);

  // 2. Interior stone chamber room tone (low hushed rumble).
  const roomSrc = ctx.createBufferSource();
  roomSrc.buffer = noiseBuffer;
  roomSrc.loop = true;
  const roomFilter = ctx.createBiquadFilter();
  roomFilter.type = "lowpass";
  roomFilter.frequency.value = 145;
  const roomGain = ctx.createGain();
  roomGain.gain.value = 0;
  roomSrc.connect(roomFilter);
  roomFilter.connect(roomGain);
  roomGain.connect(ambienceGain);

  // 3. Torch / brazier / burning web crackle layer.
  const fireSrc = ctx.createBufferSource();
  fireSrc.buffer = noiseBuffer;
  fireSrc.loop = true;
  const fireFilter = ctx.createBiquadFilter();
  fireFilter.type = "bandpass";
  fireFilter.frequency.value = 1650;
  fireFilter.Q.value = 2.4;
  const fireGain = ctx.createGain();
  fireGain.gain.value = 0;
  fireSrc.connect(fireFilter);
  fireFilter.connect(fireGain);
  fireGain.connect(ambienceGain);

  // 4. Steady overcast rain patter layer (blackmarsh-rain profile only).
  const rainSrc = ctx.createBufferSource();
  rainSrc.buffer = noiseBuffer;
  rainSrc.loop = true;
  const rainFilter = ctx.createBiquadFilter();
  rainFilter.type = "bandpass";
  rainFilter.frequency.value = 1850;
  rainFilter.Q.value = 0.7;
  const rainGain = ctx.createGain();
  rainGain.gain.value = 0;
  rainSrc.connect(rainFilter);
  rainFilter.connect(rainGain);
  rainGain.connect(ambienceGain);

  windSrc.start();
  roomSrc.start();
  fireSrc.start();
  rainSrc.start();
  lfo.start();

  ambienceBed = {
    windSrc,
    windFilter,
    windGain,
    roomSrc,
    roomFilter,
    roomGain,
    fireSrc,
    fireFilter,
    fireGain,
    rainSrc,
    rainFilter,
    rainGain,
    lfo,
    lfoGain,
  };
  return ambienceBed;
}

function applyAmbienceTargets(): void {
  if (!audioCtx || !ambienceBed) return;
  const now = audioCtx.currentTime;
  const vol = effectiveVolumes();
  const active =
    lastAmbienceActive && !vol.muted && !(typeof document !== "undefined" && document.hidden);
  const isInterior = lastAmbienceProfile === "interior-dim";
  const isRain = lastAmbienceProfile === "blackmarsh-rain";

  const windLevel = active ? (isInterior ? 0.015 : isRain ? 0.095 : 0.085) : 0;
  const roomLevel = active ? (isInterior ? 0.095 : 0.02) : 0;
  const fireLevel = active && lastAmbienceFire ? 0.045 : 0;
  const rainLevel = active && isRain ? 0.065 : 0;

  ambienceBed.windGain.gain.setTargetAtTime(windLevel, now, 0.35);
  ambienceBed.roomGain.gain.setTargetAtTime(roomLevel, now, 0.35);
  ambienceBed.fireGain.gain.setTargetAtTime(fireLevel, now, 0.25);
  ambienceBed.rainGain.gain.setTargetAtTime(rainLevel, now, 0.35);
}

function scheduleInteriorDrip(): void {
  if (typeof window === "undefined" || dripTimerId != null) return;
  let dripCount = 0;
  dripTimerId = window.setInterval(() => {
    if (
      !lastAmbienceActive ||
      lastAmbienceProfile !== "interior-dim" ||
      !audioCtx ||
      audioCtx.state !== "running" ||
      !ambienceGain ||
      effectiveVolumes().muted ||
      document.hidden
    ) {
      return;
    }
    dripCount += 1;
    if (seededFloat(`drip:${dripCount}`) < 0.45) return;
    const now = audioCtx.currentTime;
    const osc = audioCtx.createOscillator();
    const gain = audioCtx.createGain();
    const pan = createPanner(audioCtx, (seededFloat(`dripPan:${dripCount}`) - 0.5) * 0.9);
    const freq = 980 + seededFloat(`dripF:${dripCount}`) * 460;
    osc.type = "sine";
    osc.frequency.setValueAtTime(freq, now);
    osc.frequency.exponentialRampToValueAtTime(freq * 1.45, now + 0.065);
    gain.gain.setValueAtTime(0.0001, now);
    gain.gain.linearRampToValueAtTime(0.032, now + 0.01);
    gain.gain.exponentialRampToValueAtTime(0.0001, now + 0.14);
    osc.connect(gain);
    connectOutput(gain, pan, ambienceGain);
    osc.start(now);
    osc.stop(now + 0.16);
  }, 4200);
}

function createPanner(ctx: AudioContext, panX: number): StereoPannerNode | null {
  if (typeof ctx.createStereoPanner !== "function") return null;
  const panner = ctx.createStereoPanner();
  panner.pan.value = Math.max(-0.68, Math.min(0.68, Number.isFinite(panX) ? panX : 0));
  return panner;
}

function connectOutput(node: AudioNode, panner: StereoPannerNode | null, dest: AudioNode): void {
  if (panner) {
    node.connect(panner);
    panner.connect(dest);
  } else {
    node.connect(dest);
  }
}

/** Register passive user-gesture unlock + tab visibility sync (idempotent). */
export function initAudioLifecycle(): void {
  if (typeof window === "undefined" || prefsListenersRegistered) return;
  prefsListenersRegistered = true;
  loadPrefsOnce();

  // Sync runtime overrides from ?tune=1 Leva panel.
  subscribeLookConfig(() => {
    const cfg = resolveLookConfig().audio;
    prefs = {
      ...prefs,
      muted: cfg.muted,
      masterVolume: clamp01(cfg.masterVolume),
      sfxVolume: clamp01(cfg.sfxVolume),
      ambienceVolume: clamp01(cfg.ambienceVolume),
    };
    syncGainNodes();
    applyAmbienceTargets();
    notifyPrefs();
  });

  if (isVisualQA()) return;

  const unlock = () => {
    const ctx = ensureAudioContext();
    if (!ctx) return;
    const markUnlocked = () => {
      if (!prefs.unlocked) {
        prefs = { ...prefs, unlocked: true };
        notifyPrefs();
      }
      preloadSamples(ctx);
      ensureAmbienceBed(ctx);
      syncGainNodes();
      applyAmbienceTargets();
      scheduleInteriorDrip();
    };
    if (ctx.state === "suspended") {
      void ctx.resume().then(markUnlocked).catch(() => {
        /* ignore blocked resume */
      });
    } else {
      markUnlocked();
    }
  };

  window.addEventListener("pointerdown", unlock, { passive: true });
  window.addEventListener("keydown", unlock, { passive: true });
  document.addEventListener("visibilitychange", () => {
    syncGainNodes();
    applyAmbienceTargets();
  });
}

export function subscribeAudioPrefs(listener: () => void): () => void {
  loadPrefsOnce();
  prefListeners.add(listener);
  return () => {
    prefListeners.delete(listener);
  };
}

export function getAudioPrefsSnapshot(): AudioPrefsSnapshot {
  loadPrefsOnce();
  return prefs;
}

export function setAudioMuted(muted: boolean): void {
  loadPrefsOnce();
  if (prefs.muted === muted) return;
  prefs = { ...prefs, muted };
  savePrefs();
  syncGainNodes();
  applyAmbienceTargets();
  notifyPrefs();
}

export function toggleAudioMute(): void {
  loadPrefsOnce();
  setAudioMuted(!prefs.muted);
}

export function setAudioVolumes(patch: {
  masterVolume?: number;
  sfxVolume?: number;
  ambienceVolume?: number;
}): void {
  loadPrefsOnce();
  prefs = {
    ...prefs,
    masterVolume:
      patch.masterVolume !== undefined ? clamp01(patch.masterVolume) : prefs.masterVolume,
    sfxVolume: patch.sfxVolume !== undefined ? clamp01(patch.sfxVolume) : prefs.sfxVolume,
    ambienceVolume:
      patch.ambienceVolume !== undefined ? clamp01(patch.ambienceVolume) : prefs.ambienceVolume,
  };
  savePrefs();
  syncGainNodes();
  applyAmbienceTargets();
  notifyPrefs();
}

/** Update biome ambience + visible torch crackle layer smoothly. */
export function syncAmbience(
  profileId: AmbientProfileId,
  hasVisibleFire: boolean,
  active: boolean,
): void {
  lastAmbienceProfile = profileId;
  lastAmbienceFire = hasVisibleFire;
  lastAmbienceActive = active;
  if (audioCtx && audioCtx.state === "running") {
    ensureAmbienceBed(audioCtx);
    applyAmbienceTargets();
  }
}

function canEmitSfx(): boolean {
  if (typeof window === "undefined" || isVisualQA()) return false;
  if (effectiveVolumes().muted) return false;
  const ctx = audioCtx;
  return Boolean(ctx && ctx.state === "running" && sfxGain);
}

function scheduleDecodedBuffer(
  ctx: AudioContext,
  buf: AudioBuffer,
  gainVal: number,
  rate: number,
  panX: number,
  delaySec: number,
): void {
  if (!sfxGain || ctx.state !== "running") return;
  const src = ctx.createBufferSource();
  src.buffer = buf;
  src.playbackRate.value = Math.max(0.5, Math.min(2.0, rate));
  const gain = ctx.createGain();
  gain.gain.value = Math.max(0, Math.min(1.5, gainVal));
  const pan = createPanner(ctx, panX);
  src.connect(gain);
  connectOutput(gain, pan, sfxGain);
  src.start(ctx.currentTime + Math.max(0, delaySec));
}

function playLayers(layers: readonly SamplePlayLayer[], panX: number): void {
  if (!canEmitSfx() || !audioCtx || layers.length === 0) return;
  const ctx = audioCtx;
  for (const layer of layers) {
    const delaySec = layer.delaySec ?? 0;
    const cached = decodedSamples.get(layer.sampleId);
    if (cached) {
      scheduleDecodedBuffer(ctx, cached, layer.gain, layer.rate, panX, delaySec);
    } else {
      const requestedAt = performance.now();
      void loadSample(ctx, layer.sampleId).then((buf) => {
        // Play once decoded if still fresh (< 400 ms) so first-click hits use real Foley, not oscillators.
        if (!buf || !canEmitSfx() || performance.now() - requestedAt > 400) return;
        scheduleDecodedBuffer(ctx, buf, layer.gain, layer.rate, panX, delaySec);
      });
    }
  }
}

function playTone(params: {
  type?: OscillatorType;
  freqStart: number;
  freqEnd: number;
  duration: number;
  peakGain: number;
  attack?: number;
  panX: number;
  delaySec?: number;
}): void {
  if (!audioCtx || !sfxGain) return;
  const now = audioCtx.currentTime + (params.delaySec ?? 0);
  const osc = audioCtx.createOscillator();
  osc.type = params.type ?? "triangle";
  osc.frequency.setValueAtTime(Math.max(25, params.freqStart), now);
  osc.frequency.exponentialRampToValueAtTime(
    Math.max(25, params.freqEnd),
    now + params.duration,
  );
  const gain = audioCtx.createGain();
  const attack = params.attack ?? 0.008;
  gain.gain.setValueAtTime(0.0001, now);
  gain.gain.linearRampToValueAtTime(params.peakGain, now + attack);
  gain.gain.exponentialRampToValueAtTime(0.0001, now + params.duration);
  const pan = createPanner(audioCtx, params.panX);
  osc.connect(gain);
  connectOutput(gain, pan, sfxGain);
  osc.start(now);
  osc.stop(now + params.duration + 0.02);
}

function playFilteredNoiseClick(panX: number): void {
  if (!audioCtx || !sfxGain || !noiseBuffer) return;
  const now = audioCtx.currentTime;
  const src = audioCtx.createBufferSource();
  src.buffer = noiseBuffer;
  src.loop = true;
  const filter = audioCtx.createBiquadFilter();
  filter.type = "bandpass";
  filter.Q.value = 2.0;
  filter.frequency.setValueAtTime(950, now);
  filter.frequency.exponentialRampToValueAtTime(420, now + 0.035);
  const gain = audioCtx.createGain();
  gain.gain.setValueAtTime(0.0001, now);
  gain.gain.linearRampToValueAtTime(0.06, now + 0.002);
  gain.gain.exponentialRampToValueAtTime(0.0001, now + 0.035);
  const pan = createPanner(audioCtx, panX);
  src.connect(filter);
  filter.connect(gain);
  connectOutput(gain, pan, sfxGain);
  src.start(now);
  src.stop(now + 0.05);
}

/** Play projectile launch sound (Fire Bolt roar, bowstring twang, frost shard, arcane cast). */
export function playProjectileLaunchSfx(params: ProjectileLaunchAudioParams): void {
  const layers = planProjectileLaunchAudio(params);
  playLayers(layers, params.panX ?? 0);
}

/** Play subtle melee weapon swing anticipation whoosh at start of melee windup. */
export function playMeleeWindupSfx(params: MeleeWindupAudioParams): void {
  const layers = planMeleeWindupAudio(params);
  playLayers(layers, params.panX ?? 0);
}

/** Play layered material-aware & spell-aware combat impact Foley SFX. */
export function playCombatImpactSfx(params: CombatImpactAudioParams): void {
  const layers = planCombatImpactAudio(params);
  playLayers(layers, params.panX ?? 0);
}

/** Play real Foley surface-aware footstep SFX (strictly for visible moving units). */
export function playFootstepSfx(params: FootstepAudioParams): void {
  const layers = planFootstepAudio(params);
  playLayers(layers, params.panX ?? 0);
}

/** Subtle dark-iron & parchment UI feedback clicks, spell ready cues, and reaction chimes. */
export function playUiSfx(
  kind: "arm" | "arm_spell" | "click" | "end_turn" | "reaction" | "confirm",
): void {
  if (!canEmitSfx()) return;
  if (kind === "arm") {
    playLayers([{ sampleId: "weapon_unsheathe", gain: 0.22, rate: 1.06 }], 0);
  } else if (kind === "arm_spell") {
    // Soft arcane shimmer when preparing a spell/cantrip (never a metallic sword unsheathe).
    playLayers([{ sampleId: "spell_arcane_cast", gain: 0.16, rate: 1.28 }], 0);
  } else if (kind === "reaction") {
    // Tense iron alert chime when reaction interrupt pauses combat.
    playTone({ type: "triangle", freqStart: 523.25, freqEnd: 518, duration: 0.34, peakGain: 0.14, panX: 0 });
    playTone({ type: "sine", freqStart: 698.46, freqEnd: 690, duration: 0.36, peakGain: 0.1, panX: 0, delaySec: 0.07 });
  } else if (kind === "end_turn") {
    playTone({ type: "triangle", freqStart: 220, freqEnd: 165, duration: 0.22, peakGain: 0.12, panX: 0 });
  } else if (kind === "confirm") {
    playTone({ type: "triangle", freqStart: 330, freqEnd: 440, duration: 0.14, peakGain: 0.1, panX: 0 });
  } else {
    playFilteredNoiseClick(0);
  }
}

/** Explicit unlock helper for audition tools (?soundtest=1) when clicked directly. */
export function unlockAudioNow(): void {
  if (typeof window === "undefined" || isVisualQA()) return;
  const ctx = ensureAudioContext();
  if (!ctx) return;
  const ready = () => {
    if (!prefs.unlocked) {
      prefs = { ...prefs, unlocked: true };
      notifyPrefs();
    }
    preloadSamples(ctx);
    ensureAmbienceBed(ctx);
    syncGainNodes();
    applyAmbienceTargets();
    scheduleInteriorDrip();
  };
  if (ctx.state === "suspended") {
    void ctx.resume().then(ready).catch(() => {});
  } else {
    ready();
  }
}

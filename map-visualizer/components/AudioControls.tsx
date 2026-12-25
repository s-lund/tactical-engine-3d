"use client";

import { useRef, useState, useSyncExternalStore } from "react";

import {
  getAudioPrefsSnapshot,
  setAudioVolumes,
  subscribeAudioPrefs,
  toggleAudioMute,
} from "@/lib/audioEngine";
import {
  getReducedMotionSetting,
  setReducedMotion,
  subscribeVisualClock,
} from "@/lib/visualClock";

/**
 * Compact textured CRPG Audio Mute / Volume + Reduce Motion control (Phases 5, 6 & 7).
 * Popover uses fixed viewport coordinates anchored from the toggle button so parent
 * scroll containers never clip the Reduce Motion checkbox.
 */
export function AudioControls() {
  const [open, setOpen] = useState(false);
  const [popoverPos, setPopoverPos] = useState<{ left: number; top: number }>({
    left: 220,
    top: 48,
  });
  const gearRef = useRef<HTMLButtonElement>(null);

  const prefs = useSyncExternalStore(
    subscribeAudioPrefs,
    getAudioPrefsSnapshot,
    () => ({
      muted: false,
      masterVolume: 0.7,
      sfxVolume: 0.8,
      ambienceVolume: 0.35,
      unlocked: false,
    }),
  );
  const reducedMotion = useSyncExternalStore(
    subscribeVisualClock,
    getReducedMotionSetting,
    () => false,
  );

  const togglePopover = () => {
    if (!open && gearRef.current) {
      const rect = gearRef.current.getBoundingClientRect();
      const clampedLeft = Math.max(12, Math.min(window.innerWidth - 244, rect.left));
      setPopoverPos({ left: clampedLeft, top: rect.bottom + 8 });
    }
    setOpen((v) => !v);
  };

  return (
    <div className="relative flex items-center gap-1">
      <button
        type="button"
        aria-label={prefs.muted ? "Unmute audio" : "Mute audio"}
        aria-pressed={prefs.muted}
        title={prefs.muted ? "Unmute soundscape" : "Mute soundscape"}
        onClick={() => toggleAudioMute()}
        className="crpg-btn flex h-7 w-7 items-center justify-center text-[#E2D6BC]"
      >
        {prefs.muted ? (
          <svg
            viewBox="0 0 20 20"
            className="h-3.5 w-3.5"
            fill="none"
            stroke="currentColor"
            strokeWidth="1.7"
          >
            <path d="M3 8h3l4-3.5v11L6 12H3V8z" />
            <path d="M13 7l4 6M17 7l-4 6" />
          </svg>
        ) : (
          <svg
            viewBox="0 0 20 20"
            className="h-3.5 w-3.5"
            fill="none"
            stroke="currentColor"
            strokeWidth="1.7"
          >
            <path d="M3 8h3l4-3.5v11L6 12H3V8z" />
            <path d="M13.5 6.8a4.5 4.5 0 010 6.4M15.8 4.8a7.4 7.4 0 010 10.4" />
          </svg>
        )}
      </button>

      <button
        ref={gearRef}
        type="button"
        aria-label="Audio and motion settings"
        aria-expanded={open}
        title="Audio & motion settings"
        onClick={togglePopover}
        className="crpg-btn flex h-7 w-7 items-center justify-center text-xs font-semibold text-[#B0A287]"
      >
        ⚙
      </button>

      {open ? (
        <div
          role="dialog"
          aria-label="Audio and motion preferences"
          style={{ left: `${popoverPos.left}px`, top: `${popoverPos.top}px` }}
          className="crpg-panel fixed z-50 w-56 overflow-hidden text-xs text-[#E2D6BC]"
        >
          <div className="crpg-hairline-top" />
          <div className="p-3">
            <div className="mb-2 flex items-center justify-between border-b border-[#3A3128] pb-1.5">
              <span className="crpg-display text-xs font-bold tracking-[0.06em] uppercase text-[#C9A24A]">
                Sound &amp; Motion
              </span>
              <button
                type="button"
                onClick={() => setOpen(false)}
                aria-label="Close audio settings"
                className="text-[#B0A287] hover:text-[#E2D6BC]"
              >
                ×
              </button>
            </div>

            <label className="mb-2 block">
              <div className="mb-0.5 flex justify-between text-[#B0A287]">
                <span>Master</span>
                <span className="tabular-nums text-[#E2D6BC]">
                  {Math.round(prefs.masterVolume * 100)}%
                </span>
              </div>
              <input
                type="range"
                min={0}
                max={100}
                value={Math.round(prefs.masterVolume * 100)}
                onChange={(e) =>
                  setAudioVolumes({ masterVolume: Number(e.target.value) / 100 })
                }
                className="w-full accent-[#C9A24A]"
              />
            </label>

            <label className="mb-2 block">
              <div className="mb-0.5 flex justify-between text-[#B0A287]">
                <span>Combat SFX</span>
                <span className="tabular-nums text-[#E2D6BC]">
                  {Math.round(prefs.sfxVolume * 100)}%
                </span>
              </div>
              <input
                type="range"
                min={0}
                max={100}
                value={Math.round(prefs.sfxVolume * 100)}
                onChange={(e) =>
                  setAudioVolumes({ sfxVolume: Number(e.target.value) / 100 })
                }
                className="w-full accent-[#C9A24A]"
              />
            </label>

            <label className="mb-2.5 block">
              <div className="mb-0.5 flex justify-between text-[#B0A287]">
                <span>Ambience</span>
                <span className="tabular-nums text-[#E2D6BC]">
                  {Math.round(prefs.ambienceVolume * 100)}%
                </span>
              </div>
              <input
                type="range"
                min={0}
                max={100}
                value={Math.round(prefs.ambienceVolume * 100)}
                onChange={(e) =>
                  setAudioVolumes({ ambienceVolume: Number(e.target.value) / 100 })
                }
                className="w-full accent-[#C9A24A]"
              />
            </label>

            <label className="flex cursor-pointer items-center justify-between gap-2 border-t border-[#3A3128] pt-2 text-[#E2D6BC]">
              <span>Reduce motion</span>
              <input
                type="checkbox"
                checked={reducedMotion}
                onChange={(e) => setReducedMotion(e.target.checked)}
                className="accent-[#C9A24A]"
              />
            </label>
          </div>
        </div>
      ) : null}
    </div>
  );
}

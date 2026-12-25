"use client";

import { useEffect, useState, useSyncExternalStore } from "react";

import {
  getReducedMotionSetting,
  setReducedMotion,
  subscribeVisualClock,
} from "@/lib/visualClock";

/**
 * Compact "?" Help & Controls overlay (Phase 6).
 * Replaces always-visible tutorial text with an on-demand dark-iron reference sheet
 * including keyboard shortcuts, action-economy legend, and Reduce Motion toggle.
 */
export function HelpControl() {
  const [open, setOpen] = useState(false);
  const reducedMotion = useSyncExternalStore(
    subscribeVisualClock,
    getReducedMotionSetting,
    () => false,
  );

  useEffect(() => {
    if (!open) return;
    const onKey = (e: KeyboardEvent) => {
      if (e.key === "Escape") {
        e.stopPropagation();
        setOpen(false);
      }
    };
    window.addEventListener("keydown", onKey, true);
    return () => window.removeEventListener("keydown", onKey, true);
  }, [open]);

  return (
    <>
      <button
        type="button"
        aria-label="Combat help and shortcuts"
        aria-expanded={open}
        title="Combat help & shortcuts"
        onClick={() => setOpen((v) => !v)}
        className="crpg-btn flex h-7 w-7 items-center justify-center text-xs font-bold text-[#C9A24A]"
      >
        ?
      </button>

      {open ? (
        <div
          role="dialog"
          aria-label="Combat controls and legend"
          onClick={(e) => {
            if (e.target === e.currentTarget) setOpen(false);
          }}
          className="fixed inset-0 z-50 flex items-center justify-center bg-[#0D0B0A]/65 p-4"
        >
          <div className="crpg-panel w-full max-w-md overflow-hidden">
            <div className="crpg-hairline-top" />
            <div className="p-4">
              <div className="flex items-center justify-between border-b border-[#3A3128] pb-2">
                <h2 className="crpg-display text-lg font-bold tracking-[0.06em] text-[#C9A24A]">
                  Tactical Controls
                </h2>
                <button
                  type="button"
                  aria-label="Close help"
                  onClick={() => setOpen(false)}
                  className="crpg-btn px-2 py-0.5 text-xs text-[#B0A287]"
                >
                  ×
                </button>
              </div>

              <dl className="mt-3 space-y-2 text-[13px] leading-snug text-[#E2D6BC]">
                <div className="flex justify-between gap-4 border-b border-[#3A3128]/50 pb-1.5">
                  <dt className="font-semibold text-[#C9A24A]">Camera</dt>
                  <dd className="text-right text-[#B0A287]">
                    <kbd className="crpg-inset px-1.5 py-0.5 text-[11px] text-[#E2D6BC]">Q</kbd> /{" "}
                    <kbd className="crpg-inset px-1.5 py-0.5 text-[11px] text-[#E2D6BC]">E</kbd> rotate · Scroll zoom
                  </dd>
                </div>
                <div className="flex justify-between gap-4 border-b border-[#3A3128]/50 pb-1.5">
                  <dt className="font-semibold text-[#C9A24A]">Move &amp; Target</dt>
                  <dd className="text-right text-[#B0A287]">
                    Click pale-steel ground to walk · Hover an enemy for hit % &amp; damage · Left-click in-range foe to attack with equipped weapon ·{" "}
                    <kbd className="crpg-inset px-1.5 py-0.5 text-[11px] text-[#E2D6BC]">Esc</kbd> or right-click empty ground cancels
                  </dd>
                </div>
                <div className="flex justify-between gap-4 border-b border-[#3A3128]/50 pb-1.5">
                  <dt className="font-semibold text-[#C9A24A]">Economy</dt>
                  <dd className="text-right text-[#B0A287]">
                    <span className="text-[#C9A24A]">◆</span> Action ·{" "}
                    <span className="text-[#E0A95C]">◇</span> Bonus ·{" "}
                    <span className="text-[#A9C2CC]">▲</span> Reaction
                  </dd>
                </div>
                <div className="flex justify-between gap-4 pb-1">
                  <dt className="font-semibold text-[#C9A24A]">Battlefield</dt>
                  <dd className="text-right text-[#B0A287]">
                    Right-click any creature (or left-click an out-of-range foe) to inspect HP &amp; active conditions
                  </dd>
                </div>
              </dl>

              <div className="mt-3 flex items-center justify-between border-t border-[#3A3128] pt-3 text-xs">
                <label className="flex cursor-pointer items-center gap-2 text-[#E2D6BC]">
                  <input
                    type="checkbox"
                    checked={reducedMotion}
                    onChange={(e) => setReducedMotion(e.target.checked)}
                    className="accent-[#C9A24A]"
                  />
                  <span>Reduce motion (disables screen shake, hit-stop &amp; camera pan)</span>
                </label>
              </div>
            </div>
          </div>
        </div>
      ) : null}
    </>
  );
}

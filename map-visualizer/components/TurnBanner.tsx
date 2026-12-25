"use client";

import { useEffect, useRef, useState } from "react";

import type { LookConfig } from "@/lib/look.config";
import type { Side } from "@/lib/types";
import { isVisualQA } from "@/lib/visualClock";

interface BannerSpec {
  id: number;
  title: string;
  subtitle?: string;
  tone: "gold" | "threat";
}

/**
 * Non-blocking upper-third Turn & Round banner (Phase 5):
 * - Alegreya SC 40px sweeping over 900ms with hairline tarnished-gold / rust rules
 * - Hidden under `?visualQA=1`, during pre-combat deployment, and on initial load frame
 */
export function TurnBanner({
  roundNumber,
  activeSide,
  activeUnitName,
  deploymentPending,
  sessionKey,
  look,
}: {
  roundNumber: number;
  activeSide: Side;
  activeUnitName?: string | null;
  deploymentPending: boolean;
  sessionKey: string;
  look: LookConfig;
}) {
  const [banner, setBanner] = useState<BannerSpec | null>(null);
  const prevRef = useRef<{ sessionKey: string; round: number; side: Side } | null>(null);
  const seqRef = useRef(0);

  useEffect(() => {
    if (isVisualQA() || deploymentPending || roundNumber <= 0) {
      prevRef.current = { sessionKey, round: roundNumber, side: activeSide };
      return;
    }
    const prev = prevRef.current;
    prevRef.current = { sessionKey, round: roundNumber, side: activeSide };
    if (!prev || prev.sessionKey !== sessionKey) {
      return;
    }

    let next: BannerSpec | null = null;
    if (roundNumber > prev.round) {
      seqRef.current += 1;
      next = {
        id: seqRef.current,
        title: `Round ${roundNumber}`,
        subtitle: activeSide === "enemy" ? "Enemy Turn" : activeUnitName ?? "Your Turn",
        tone: activeSide === "enemy" ? "threat" : "gold",
      };
    } else if (activeSide !== prev.side) {
      seqRef.current += 1;
      next = {
        id: seqRef.current,
        title: activeSide === "enemy" ? "Enemy Turn" : "Your Turn",
        subtitle: activeSide === "player" && activeUnitName ? activeUnitName : undefined,
        tone: activeSide === "enemy" ? "threat" : "gold",
      };
    }

    if (!next) return;
    const rafId = window.requestAnimationFrame(() => setBanner(next));
    const timer = window.setTimeout(() => {
      setBanner((curr) => (curr?.id === next.id ? null : curr));
    }, 950);
    return () => {
      window.cancelAnimationFrame(rafId);
      window.clearTimeout(timer);
    };
  }, [roundNumber, activeSide, activeUnitName, deploymentPending, sessionKey]);

  if (!banner) return null;

  const accent = banner.tone === "threat" ? look.palette.threat : look.palette.selection;

  return (
    <div
      data-testid="turn-banner"
      aria-live="polite"
      className="pointer-events-none fixed inset-x-0 top-[16%] z-30 flex flex-col items-center justify-center select-none"
    >
      <div
        className="flex flex-col items-center px-10 py-3"
        style={{
          background:
            "linear-gradient(90deg, rgba(21,18,15,0) 0%, rgba(21,18,15,0.84) 22%, rgba(21,18,15,0.84) 78%, rgba(21,18,15,0) 100%)",
        }}
      >
        <div
          className="mb-1.5 h-px w-64"
          style={{
            background: `linear-gradient(90deg, transparent, ${accent}, transparent)`,
          }}
        />
        <div
          className="tracking-[0.12em] uppercase"
          style={{
            fontFamily: "var(--font-display), Georgia, serif",
            fontWeight: 800,
            fontSize: "38px",
            lineHeight: 1.05,
            color: banner.tone === "threat" ? look.palette.partyHurt : look.palette.textPrimary,
            textShadow: "0 2px 10px rgba(13,11,10,0.95), 0 0 2px #0D0B0A",
          }}
        >
          {banner.title}
        </div>
        {banner.subtitle ? (
          <div
            className="mt-0.5 tracking-[0.16em] uppercase"
            style={{
              fontFamily: "var(--font-ui), sans-serif",
              fontWeight: 600,
              fontSize: "13px",
              color: look.palette.textSecondary,
              textShadow: "0 1px 4px rgba(13,11,10,0.95)",
            }}
          >
            {banner.subtitle}
          </div>
        ) : null}
        <div
          className="mt-1.5 h-px w-64"
          style={{
            background: `linear-gradient(90deg, transparent, ${accent}, transparent)`,
          }}
        />
      </div>
    </div>
  );
}

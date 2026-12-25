"use client";

import { useEffect, useRef, useState } from "react";

import type { CombatLogEntry } from "@/lib/types";

interface CombatLogPanelProps {
  storyLines?: string[];
  entries: CombatLogEntry[];
  className?: string;
  collapsible?: boolean;
}

/**
 * Collapsible faded painted-CRPG Combat Log (Phase 6).
 * Defaults to expanded (compact height) so combat roll messages remain readable
 * immediately, with one-click collapse to reclaim upper-right battlefield space.
 */
export function CombatLogPanel({
  storyLines = [],
  entries,
  className = "",
  collapsible = false,
}: CombatLogPanelProps) {
  const [collapsed, setCollapsed] = useState(false);
  const endRef = useRef<HTMLDivElement>(null);
  useEffect(() => {
    if (!collapsed) {
      endRef.current?.scrollIntoView({ block: "end" });
    }
  }, [storyLines.length, entries.length, collapsed]);

  const empty = storyLines.length === 0 && entries.length === 0;
  const totalCount = storyLines.length + entries.length;

  return (
    <div
      data-testid="story-log"
      className={`crpg-panel flex w-full flex-col overflow-hidden transition-opacity ${
        collapsed
          ? "max-w-[11rem] opacity-85 hover:opacity-100"
          : collapsible
            ? "max-h-48 min-h-0 max-w-[20.5rem] opacity-[0.88] hover:opacity-100"
            : "max-h-56 min-h-24 max-w-lg"
      } ${className}`}
    >
      <div className="flex items-center justify-between gap-2 border-b border-[#3A3128]/80 px-2.5 py-1">
        <span className="crpg-display text-[11px] font-bold tracking-[0.1em] uppercase text-[#C9A24A]">
          Log{" "}
          {totalCount > 0 ? (
            <span className="font-sans text-[10px] font-normal tabular-nums text-[#B0A287]">
              ({totalCount})
            </span>
          ) : null}
        </span>
        {collapsible ? (
          <button
            type="button"
            aria-expanded={!collapsed}
            aria-label={collapsed ? "Expand combat log" : "Collapse combat log"}
            onClick={() => setCollapsed((v) => !v)}
            className="rounded-[2px] px-1.5 py-0.5 text-[11px] text-[#B0A287] hover:text-[#E2D6BC] focus-visible:outline-2 focus-visible:outline-[#C9A24A]"
          >
            {collapsed ? "▸" : "▾"}
          </button>
        ) : null}
      </div>

      {!collapsed ? (
        <div className="crpg-scroll min-h-0 flex-1 overflow-y-auto px-2.5 py-1.5 text-[12.5px] leading-[1.38] tabular-nums">
          {empty ? (
            <div className="text-[#8E816A]">No entries yet.</div>
          ) : null}
          {storyLines.map((line, index) => (
            <div
              key={`story-${index}-${line.slice(0, 24)}`}
              className="border-b border-[#3A3128]/35 py-1 text-[#B0A287] last:border-b-0"
            >
              {line}
            </div>
          ))}
          {entries.map((entry) => (
            <div
              key={entry.seq}
              data-testid="combat-log-line"
              className="whitespace-pre-line border-b border-[#3A3128]/35 py-1 text-[#E2D6BC] last:border-b-0"
            >
              {entry.text}
            </div>
          ))}
          <div ref={endRef} />
        </div>
      ) : null}
    </div>
  );
}

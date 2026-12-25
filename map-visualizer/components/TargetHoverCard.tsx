"use client";

import { useEffect, useMemo, useRef, useState, type RefObject } from "react";
import * as THREE from "three";

import type { CameraProjectionSnapshot } from "@/components/DamageNumbers";
import { resolveDamageTypeColor } from "@/lib/combatChoreography";
import type { LookConfig } from "@/lib/look.config";
import {
  buildTargetPreviewSummary,
  clampHoverCardPosition,
  type TargetPreviewBadge,
} from "@/lib/targetPreview";
import type { AttackableUnit, Unit } from "@/lib/types";

export interface TargetHoverCardProps {
  unit: Unit | null;
  preview: AttackableUnit | null;
  worldPos: [number, number, number] | null;
  armed: boolean;
  isArea?: boolean;
  projectionRef: RefObject<CameraProjectionSnapshot>;
  look: LookConfig;
}

const CARD_EST_WIDTH = 248;
const CARD_EST_HEIGHT = 136;

function toneColor(tone: "high" | "medium" | "low" | "heal" | "neutral"): string {
  switch (tone) {
    case "high":
    case "heal":
      return "#8DB07A";
    case "medium":
      return "#E6C26E";
    case "low":
      return "#E08A68";
    default:
      return "#E2D6BC";
  }
}

function badgeClass(tone: TargetPreviewBadge["tone"]): string {
  switch (tone) {
    case "positive":
      return "border-[#5B774D] bg-[#1E2A1A]/95 text-[#A9CC95]";
    case "negative":
      return "border-[#983F2B] bg-[#301511]/95 text-[#F1B2A0]";
    case "warn":
      return "border-[#8D6B33] bg-[#2D2212]/95 text-[#E8C57B]";
    default:
      return "border-[#5E5245] bg-[#1E1A16]/95 text-[#D2C5AC]";
  }
}

/**
 * World-anchored XCOM-style tactical hover breakdown (P9.2).
 * Projects through the live orthographic camera across all 4 Q/E yaws,
 * strictly driven by backend-authoritative `AttackableUnit` fields.
 */
export function TargetHoverCard({
  unit,
  preview,
  worldPos,
  armed,
  isArea = false,
  projectionRef,
  look,
}: TargetHoverCardProps) {
  const cardRef = useRef<HTMLDivElement>(null);
  const vecRef = useRef(new THREE.Vector3());
  const [coords, setCoords] = useState<{ key: string; left: number; top: number } | null>(null);

  const summary = useMemo(
    () => (preview ? buildTargetPreviewSummary(preview) : null),
    [preview],
  );
  const activeKey =
    unit && preview && worldPos
      ? `${unit.id}:${preview.attack_name ?? ""}:${worldPos[0].toFixed(2)},${worldPos[1].toFixed(2)},${worldPos[2].toFixed(2)}`
      : null;

  useEffect(() => {
    if (!activeKey || !worldPos) return;
    let rafId = 0;

    const update = () => {
      const proj = projectionRef.current;
      if (!proj?.ready) {
        rafId = window.requestAnimationFrame(update);
        return;
      }
      const v = vecRef.current;
      v.set(worldPos[0], worldPos[1] + 1.15, worldPos[2]);
      v.applyMatrix4(proj.matrixWorldInverse);
      v.applyMatrix4(proj.projectionMatrix);

      const anchorX = (v.x * 0.5 + 0.5) * proj.width;
      const anchorY = (-v.y * 0.5 + 0.5) * proj.height;
      const rect = cardRef.current?.getBoundingClientRect();
      const cardW = rect?.width ? Math.ceil(rect.width) : CARD_EST_WIDTH;
      const cardH = rect?.height ? Math.ceil(rect.height) : CARD_EST_HEIGHT;

      const clamped = clampHoverCardPosition(
        anchorX,
        anchorY,
        cardW,
        cardH,
        proj.width,
        proj.height,
      );
      setCoords((prev) =>
        prev && prev.key === activeKey && prev.left === clamped.left && prev.top === clamped.top
          ? prev
          : { key: activeKey, left: clamped.left, top: clamped.top },
      );
      rafId = window.requestAnimationFrame(update);
    };

    rafId = window.requestAnimationFrame(update);
    return () => {
      if (rafId) window.cancelAnimationFrame(rafId);
    };
  }, [activeKey, worldPos, projectionRef]);

  if (!unit || !preview || !summary || !worldPos || !activeKey) return null;
  const visibleCoords = coords && coords.key === activeKey ? coords : null;

  const dmgColor = summary.damageType
    ? resolveDamageTypeColor(summary.damageType, undefined, look)
    : look.palette.textPrimary;
  const hpPct =
    unit.hp_max > 0 ? Math.max(0, Math.min(100, (100 * unit.hp) / unit.hp_max)) : 0;

  return (
    <div
      ref={cardRef}
      role="status"
      aria-live="off"
      data-testid="target-hover-card"
      data-target-id={unit.id}
      className="crpg-panel pointer-events-none absolute z-30 w-[15.75rem] overflow-hidden select-none text-xs shadow-2xl"
      style={{
        left: visibleCoords ? `${visibleCoords.left}px` : "-9999px",
        top: visibleCoords ? `${visibleCoords.top}px` : "-9999px",
        visibility: visibleCoords ? "visible" : "hidden",
      }}
    >
      <div className="crpg-hairline-top" />
      <div className="px-3 py-2">
        {/* Target header + HP bar */}
        <div className="flex items-baseline justify-between gap-2">
          <span className="crpg-display truncate text-[13px] font-bold tracking-[0.04em] text-[#F4E6C6]">
            {unit.name}
          </span>
          <span className="shrink-0 text-[11px] font-semibold tabular-nums text-[#C8BBA1]">
            HP {unit.hp}/{unit.hp_max}
          </span>
        </div>
        <div className="mt-1 h-1 w-full overflow-hidden rounded-[1px] bg-[#171310]">
          <div
            className="h-full transition-all"
            style={{
              width: `${hpPct}%`,
              backgroundColor: unit.controller === "ai" ? "#B8492F" : "#6D9660",
            }}
          />
        </div>

        {/* Action label + big XCOM probability readout */}
        <div className="mt-2 flex items-center justify-between gap-2 border-t border-[#4B3F32]/75 pt-2">
          <div className="min-w-0">
            <div className="truncate text-[11px] font-semibold uppercase tracking-[0.08em] text-[#C9A24A]">
              {summary.actionName}
            </div>
            {summary.rollSummary ? (
              <div className="mt-0.5 text-[11px] tabular-nums text-[#D5C9B0]">
                {summary.rollSummary}
              </div>
            ) : null}
          </div>
          <div className="shrink-0 text-right leading-none">
            <div
              data-testid="target-hover-chance"
              className="crpg-display text-[22px] font-extrabold tabular-nums tracking-[0.02em]"
              style={{ color: toneColor(summary.primaryTone) }}
            >
              {summary.primaryNumber}
            </div>
            <div className="mt-0.5 text-[9px] font-bold uppercase tracking-[0.1em] text-[#B0A287]">
              {summary.primaryCaption}
            </div>
          </div>
        </div>

        {/* Damage / Heal potential row */}
        {summary.effectLine || summary.rangeLabel ? (
          <div className="mt-1.5 flex items-center justify-between gap-2 rounded-[2px] border border-[#3E342A]/90 bg-[#14110E]/80 px-2 py-1">
            <div className="flex min-w-0 items-center gap-1.5">
              {summary.damageType ? (
                <span
                  aria-hidden="true"
                  className="h-2 w-2 shrink-0 rounded-full"
                  style={{ backgroundColor: dmgColor }}
                />
              ) : null}
              <span className="truncate font-semibold text-[#E8DCC4]">
                {summary.effectLine ?? summary.rangeLabel}
              </span>
            </div>
            {summary.rangeLabel ? (
              <span
                data-testid="target-hover-damage-range"
                className="shrink-0 font-bold tabular-nums text-[#F4E6C6]"
              >
                {summary.rangeLabel}
              </span>
            ) : null}
          </div>
        ) : null}

        {/* Adv / Disadv / Cover / Sneak / Resistance / Vulnerability badges */}
        {summary.badges.length > 0 ? (
          <div className="mt-1.5 flex flex-wrap gap-1">
            {summary.badges.map((badge) => (
              <span
                key={badge.id}
                className={`rounded-[2px] border px-1.5 py-0.5 text-[10px] font-semibold leading-none ${badgeClass(badge.tone)}`}
              >
                {badge.label}
              </span>
            ))}
          </div>
        ) : null}

        {/* Crisp control hint */}
        <div className="mt-1.5 flex items-center justify-between border-t border-[#3A3128]/60 pt-1 text-[10px] text-[#9E917A]">
          <span>
            {isArea
              ? "Click Confirm to cast"
              : armed
                ? summary.mode === "heal" || summary.mode === "utility"
                  ? "Click to cast"
                  : "Click to strike"
                : "Left-click to attack"}
          </span>
          <span>Right-click: inspect</span>
        </div>
      </div>
    </div>
  );
}

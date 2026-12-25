"use client";

import { useEffect, useRef, useState } from "react";

import { CharacterPortrait } from "@/components/CharacterPortrait";
import { portraitForKind } from "@/lib/assets";
import type { GameState } from "@/lib/types";

/**
 * Top-center Portrait-Medallion Initiative Ribbon (Phase 6).
 * Preserves `region[aria-label="Initiative order"]`, `aria-current="step"`,
 * round & active-turn readout, and zero hidden-actor leaks.
 */
export function InitiativeOrder({
  state,
  inline = false,
}: {
  state: GameState;
  inline?: boolean;
}) {
  const list = useRef<HTMLOListElement>(null);
  useEffect(() => {
    list.current
      ?.querySelector('[aria-current="step"]')
      ?.scrollIntoView({ block: "nearest", inline: "center" });
  }, [state.active_unit_id]);

  if (!state.initiative_order?.length) return null;

  const activeEntry = state.initiative_order.find(
    (u) => u.unit_id === state.active_unit_id,
  );
  const unitsById = new Map(state.units.map((u) => [u.id, u]));

  return (
    <section
      aria-label="Initiative order"
      className={`crpg-panel pointer-events-auto min-w-0 overflow-hidden ${
        inline
          ? "max-w-full"
          : "absolute left-1/2 top-2.5 z-20 max-w-[min(48rem,calc(100vw-15rem))] -translate-x-1/2"
      }`}
    >
      <div className="crpg-hairline-top" />
      <div className="px-2.5 py-1.5">
        <div className="mb-1 flex items-center justify-between gap-3">
          <p className="crpg-display truncate text-[12px] font-bold tracking-[0.08em] text-[#C9A24A]">
            {state.round_number ? `Round ${state.round_number}` : "Initiative"}
            {" · "}
            <span className="text-[#E2D6BC]">
              {activeEntry
                ? `${activeEntry.name}'s turn`
                : state.initiative_ties?.length
                  ? "Choose tied heroes"
                  : "Combat ended"}
            </span>
          </p>
        </div>

        <ol
          ref={list}
          className="crpg-scroll flex items-end gap-1.5 overflow-x-auto pb-0.5 pt-1"
        >
          {state.initiative_order.map((entry) => {
            const isActive = entry.unit_id === state.active_unit_id;
            const unit = unitsById.get(entry.unit_id);
            const isVisibleUnit = Boolean(unit && !unit.concealed);
            const portraitUrl =
              isVisibleUnit && unit ? portraitForKind(unit.kind) : null;
            const isEnemy = entry.controller === "ai";
            const isDown = Boolean(entry.downed || entry.inactive);
            const hpPct =
              isVisibleUnit && unit && unit.hp_max > 0
                ? Math.max(0, Math.min(100, (100 * unit.hp) / unit.hp_max))
                : null;
            const initials = entry.name
              .split(/\s+/)
              .slice(0, 2)
              .map((w) => w[0] ?? "")
              .join("")
              .toUpperCase();

            return (
              <li
                key={entry.unit_id}
                aria-current={isActive ? "step" : undefined}
                title={`${entry.name} · Initiative ${entry.count} (Roll ${entry.rolls.join(" / ")})${entry.surprised ? " · Surprised" : ""}`}
                className={`relative flex w-14 shrink-0 flex-col items-center rounded-[2px] border px-1 pb-1 pt-1 transition-transform ${
                  isActive
                    ? "border-[#C9A24A] bg-[#2D2212]/90 shadow-[0_0_0_1px_rgba(201,162,74,0.55)]"
                    : isEnemy
                      ? "border-[#7E3424] bg-[#1D1310]/85"
                      : "border-[#4A3D2F] bg-[#161310]/85"
                } ${isDown ? "opacity-45 grayscale" : ""}`}
              >
                {isActive ? (
                  <span
                    aria-hidden="true"
                    className="absolute -top-1.5 left-1/2 -translate-x-1/2 text-[9px] leading-none text-[#C9A24A]"
                  >
                    ▼
                  </span>
                ) : null}

                <div
                  className={`relative h-10 w-10 overflow-hidden rounded-[2px] border bg-[#120E0B] ${
                    isActive
                      ? "border-[#C9A24A]"
                      : isEnemy
                        ? "border-[#9C3E2A]/80"
                        : "border-[#657982]/75"
                  }`}
                >
                  {portraitUrl && unit ? (
                    <CharacterPortrait kind={unit.kind} name={entry.name} />
                  ) : (
                    <div
                      className={`crpg-display flex h-full w-full items-center justify-center text-xs font-bold ${
                        isEnemy ? "text-[#D97864]" : "text-[#A9C2CC]"
                      }`}
                    >
                      {initials}
                    </div>
                  )}
                  <span className="absolute right-0 top-0 rounded-bl-[2px] bg-[#120E0B]/90 px-1 text-[9px] font-bold tabular-nums leading-tight text-[#E2D6BC]">
                    {entry.count}
                  </span>
                  {entry.downed ? (
                    <span className="absolute inset-x-0 bottom-0 bg-[#120E0B]/90 py-0.5 text-center text-[8px] font-bold uppercase tracking-wider text-[#D9CDB1]">
                      Down
                    </span>
                  ) : hpPct != null ? (
                    <div
                      aria-hidden="true"
                      className="absolute inset-x-0 bottom-0 h-[3px] bg-[#120E0B]/90"
                    >
                      <div
                        className="h-full"
                        style={{
                          width: `${hpPct}%`,
                          backgroundColor: isDown
                            ? "#5F5647"
                            : isEnemy
                              ? "#B8492F"
                              : "#9E2A1F",
                        }}
                      />
                    </div>
                  ) : null}
                </div>

                <span
                  className={`mt-0.5 w-full truncate text-center text-[10px] font-semibold leading-tight ${
                    isActive
                      ? "text-[#F4E6C6]"
                      : isEnemy
                        ? "text-[#E19886]"
                        : "text-[#D9CDB1]"
                  }`}
                >
                  {entry.name}
                </span>
              </li>
            );
          })}
        </ol>
      </div>
    </section>
  );
}

/**
 * Compact floating bottom-center Initiative Tie breaker (Phase 6).
 * Preserves exact `Move <name> earlier` and `Confirm turn order` controls.
 */
export function InitiativeTie({
  ids,
  state,
  busy,
  error,
  onConfirm,
}: {
  ids: string[];
  state: GameState;
  busy: boolean;
  error: string | null;
  onConfirm: (ids: string[]) => void;
}) {
  const [order, setOrder] = useState(ids);
  return (
    <section
      aria-label="Order tied heroes"
      className="crpg-panel pointer-events-auto absolute bottom-3 left-1/2 z-30 w-[min(46rem,calc(100vw-7rem))] -translate-x-1/2 overflow-hidden text-sm"
    >
      <div className="crpg-hairline-top" />
      <div className="px-5 py-3.5">
        <h2 className="crpg-display text-base font-bold tracking-[0.06em] text-[#C9A24A]">
          Choose the order of tied heroes
        </h2>
        <p className="mt-0.5 text-xs text-[#B0A287]">
          These heroes rolled the same Initiative. Their order stays fixed for this fight.
        </p>
        <ol className="mt-2.5 flex flex-wrap items-center gap-2.5">
          {order.map((id, i) => {
            const name = state.initiative_order?.find((u) => u.unit_id === id)?.name ?? id;
            return (
              <li
                key={id}
                className="crpg-inset flex items-center gap-2 px-3 py-1.5 text-sm text-[#E2D6BC]"
              >
                <span className="font-bold tabular-nums text-[#C9A24A]">{i + 1}.</span>
                <span>{name}</span>
                <button
                  type="button"
                  disabled={busy || i === 0}
                  aria-label={`Move ${name} earlier`}
                  className="crpg-btn px-2 py-0.5 text-xs disabled:opacity-30"
                  onClick={() => {
                    const next = [...order];
                    [next[i - 1], next[i]] = [next[i], next[i - 1]];
                    setOrder(next);
                  }}
                >
                  ↑
                </button>
              </li>
            );
          })}
          <li className="ml-auto">
            <button
              type="button"
              disabled={busy}
              onClick={() => onConfirm(order)}
              className="crpg-btn-gold crpg-display px-4 py-2 text-sm font-bold tracking-[0.06em] disabled:opacity-50"
            >
              Confirm turn order
            </button>
          </li>
        </ol>
        {error ? (
          <p
            role="alert"
            className="mt-2 rounded-[2px] border border-[#B8492F] bg-[#2D1410] px-3 py-1.5 text-xs text-[#F3B6A6]"
          >
            {error}
          </p>
        ) : null}
      </div>
    </section>
  );
}

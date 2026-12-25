"use client";

import { useEffect, useRef, useState } from "react";

import { knownAbilityIcon } from "@/lib/assets";
import type { GameState, PendingDecision } from "@/lib/types";
import { useModalDialog } from "@/lib/useModalDialog";

function ShieldEmblem() {
  return (
    <svg
      aria-hidden="true"
      viewBox="0 0 32 32"
      className="h-7 w-7 text-[#C9A24A]"
      fill="none"
      stroke="currentColor"
      strokeWidth="1.8"
    >
      <path d="M16 3L6 7.5v7.8c0 6.3 4.3 11.4 10 13.7 5.7-2.3 10-7.4 10-13.7V7.5L16 3z" />
      <path d="M16 7.5v16M10.5 13h11" strokeOpacity="0.6" />
    </svg>
  );
}

/**
 * Styled painted-CRPG decision / reaction interrupt card (Phases 5 & 6).
 *
 * - Reaction interrupts with a visible trigger_unit_id anchor near the lower third with a
 *   transparent backdrop so the 3D ReactionSpotlight remains unobstructed.
 * - Alert: Initiative Swap decisions ALSO anchor compactly at the bottom with a transparent
 *   backdrop so the player can inspect party formation & top Initiative ribbon while choosing.
 */
export function CombatDecision({
  decision,
  state,
  busy,
  error,
  onChoose,
  onMenu,
}: {
  decision: PendingDecision;
  state: GameState;
  busy: boolean;
  error: string | null;
  onChoose: (option: string, allocations: Record<string, number>) => void;
  onMenu?: () => void;
}) {
  const dialog = useRef<HTMLDialogElement>(null);
  const [amounts, setAmounts] = useState<Record<string, number>>(() =>
    Object.fromEntries(decision.allocations.map((row) => [row.unit_id, row.recommended])),
  );
  useModalDialog(dialog);
  // This opens unasked, often while Enter is still down from the attack. Focus the
  // dialog, not its first option, so that key cannot spend anything.
  useEffect(() => dialog.current?.focus(), []);

  const allocationUnit = decision.label.includes("Spell") ? "selections" : "HP";
  const total = Object.values(amounts).reduce((sum, amount) => sum + amount, 0);
  const valid =
    decision.allocations.length === 0 ||
    (total > 0 &&
      total <= decision.pool &&
      decision.allocations.every(
        (row) =>
          Number.isInteger(amounts[row.unit_id]) &&
          amounts[row.unit_id] >= 0 &&
          amounts[row.unit_id] <= row.maximum,
      ));
  const mapChoice = decision.options.filter((option) => option.target).length > 2;
  const choices = new Map(
    decision.options
      .filter((option) => option.target)
      .map((option) => [`${option.target!.x},${option.target!.y}`, option]),
  );

  const icon = knownAbilityIcon(decision.icon);
  const reactor = state.units.find((u) => u.id === decision.unit_id) ?? null;
  const trigger =
    decision.trigger_unit_id && decision.trigger_unit_id !== decision.unit_id
      ? state.units.find((u) => u.id === decision.trigger_unit_id && !u.concealed) ?? null
      : null;
  const labelLower = decision.label.toLowerCase();
  const isInitiativeSwap =
    labelLower.includes("initiative swap") ||
    labelLower.startsWith("alert:");
  const isReactionInterrupt =
    Boolean(trigger) && !mapChoice && decision.allocations.length === 0;
  const anchorBottomClear =
    (isReactionInterrupt || isInitiativeSwap) &&
    !mapChoice &&
    decision.allocations.length === 0;
  const isReactionCost = decision.detail.toLowerCase().includes("reaction");
  const isActorStrikeRider =
    labelLower.includes("open hand") ||
    labelLower.includes("stunning strike") ||
    labelLower.includes("eldritch smite") ||
    labelLower.includes("divine smite") ||
    labelLower.includes("brutal strike") ||
    labelLower.includes("cunning strike") ||
    labelLower.includes("lifedrinker") ||
    labelLower.includes("fire's burn") ||
    labelLower.includes("frost's chill") ||
    labelLower.includes("hill's tumble") ||
    labelLower.includes("giant ancestry");

  return (
    <dialog
      ref={dialog}
      tabIndex={-1}
      aria-labelledby="combat-decision-title"
      onCancel={(event) => event.preventDefault()}
      className={`crpg-panel ${
        anchorBottomClear
          ? "mx-auto mb-[4.75rem] mt-auto backdrop:bg-transparent"
          : "m-auto backdrop:bg-[#0D0B0A]/55"
      } max-h-[82vh] w-[min(36rem,92vw)] overflow-y-auto p-0`}
      style={{ fontFamily: "var(--font-ui), sans-serif" }}
    >
      <div className="crpg-hairline-top" />

      <div className={anchorBottomClear ? "p-4" : "p-5"}>
        <div className="flex items-start gap-3.5">
          <div className="flex h-12 w-12 shrink-0 items-center justify-center rounded-[2px] border border-[#5A4A38] bg-[#16120E] shadow-inner">
            {icon ? (
              <span
                aria-hidden="true"
                className="h-11 w-11 rounded-[1px] bg-cover bg-center"
                style={{ backgroundImage: `url(${icon})` }}
              />
            ) : (
              <ShieldEmblem />
            )}
          </div>

          <div className="min-w-0 flex-1">
            <div className="flex flex-wrap items-center justify-between gap-2">
              <h2
                id="combat-decision-title"
                className="crpg-display text-xl font-bold tracking-[0.04em] text-[#E2D6BC]"
              >
                {decision.label}
              </h2>
              {isReactionCost ? (
                <span className="rounded-[2px] border border-[#C9A24A]/60 bg-[#2A2217] px-2 py-0.5 text-[11px] font-bold tracking-[0.1em] uppercase text-[#C9A24A]">
                  ▲ Reaction Interrupt
                </span>
              ) : isInitiativeSwap ? (
                <span className="rounded-[2px] border border-[#C9A24A]/60 bg-[#2A2217] px-2 py-0.5 text-[11px] font-bold tracking-[0.1em] uppercase text-[#C9A24A]">
                  Initiative
                </span>
              ) : null}
            </div>

            {trigger && reactor ? (
              <p className="mt-1 text-xs font-medium tracking-[0.04em] text-[#B0A287]">
                {isActorStrikeRider ? (
                  <>
                    <span className="font-semibold text-[#C9A24A]">{reactor.name}</span>
                    {" strikes "}
                    <span className="font-semibold text-[#D0503A]">{trigger.name}</span>
                  </>
                ) : (
                  <>
                    <span className="font-semibold text-[#D0503A]">{trigger.name}</span>
                    {" strikes "}
                    <span className="font-semibold text-[#C9A24A]">{reactor.name}</span>
                  </>
                )}
              </p>
            ) : null}
          </div>
        </div>

        <p className="mt-2.5 text-sm leading-relaxed text-[#E2D6BC]/92">
          {decision.detail}
        </p>

        {decision.allocations.map((row) => (
          <label
            key={row.unit_id}
            className="mt-3.5 flex items-center justify-between gap-4 border-t border-[#3A3128]/70 pt-3 text-sm"
          >
            <span>
              {row.name}{" "}
              <span className="text-xs text-[#B0A287]">
                (up to {row.maximum} {allocationUnit})
              </span>
            </span>
            <input
              type="number"
              min={0}
              max={row.maximum}
              step={1}
              value={amounts[row.unit_id]}
              disabled={busy}
              onChange={(event) =>
                setAmounts({ ...amounts, [row.unit_id]: Number(event.target.value) })
              }
              className="crpg-inset w-20 px-2 py-1.5 text-right tabular-nums text-[#E2D6BC] focus-visible:outline-2 focus-visible:outline-[#C9A24A]"
            />
          </label>
        ))}

        {decision.allocations.length > 0 ? (
          <p className="mt-2.5 text-xs font-medium tabular-nums text-[#B0A287]">
            Allocate {total} / {decision.pool} {allocationUnit}
          </p>
        ) : null}

        {error ? (
          <p
            role="alert"
            className="mt-3 rounded-[2px] border border-[#B8492F] bg-[#2D1410] px-3 py-2 text-sm text-[#F3B6A6]"
          >
            {error}
          </p>
        ) : null}

        {mapChoice ? (
          <div className="mt-4">
            <p className="mb-2 text-xs text-[#B0A287]">
              North ↑ · Choose a highlighted destination. Gold marks your position.
            </p>
            <div
              className="mx-auto grid max-w-80 gap-px bg-[#3A3128] p-px"
              style={{ gridTemplateColumns: `repeat(${state.width}, minmax(0, 1fr))` }}
            >
              {Array.from({ length: state.width * state.height }, (_, index) => {
                const x = index % state.width;
                const y = Math.floor(index / state.width);
                const option = choices.get(`${x},${y}`);
                const unit = state.units.find(
                  (u) => u.position.x === x && u.position.y === y,
                );
                return option ? (
                  <button
                    key={index}
                    title={option.label}
                    aria-label={option.label}
                    disabled={busy}
                    className="aspect-square bg-[#527380] hover:bg-[#A9C2CC] focus-visible:bg-[#A9C2CC]"
                    onClick={() => onChoose(option.id, {})}
                  />
                ) : (
                  <span
                    key={index}
                    title={unit?.name}
                    className={`aspect-square ${
                      unit?.id === decision.unit_id
                        ? "bg-[#C9A24A]"
                        : unit?.controller === "ai"
                          ? "bg-[#B8492F]"
                          : "bg-[#15120F]"
                    }`}
                  />
                );
              })}
            </div>
          </div>
        ) : null}

        <div className="mt-4 flex flex-wrap items-center justify-between gap-2 border-t border-[#3A3128] pt-3.5">
          <div className="flex flex-wrap gap-2">
            {decision.options
              .filter((option) => !mapChoice || !option.target)
              .map((option) => {
                const isSkip = option.id === "skip";
                return (
                  <button
                    key={option.id}
                    disabled={busy || (!isSkip && !valid)}
                    onClick={() => onChoose(option.id, isSkip ? {} : amounts)}
                    className={
                      isSkip
                        ? "crpg-btn px-3.5 py-2 text-sm font-medium text-[#B0A287] disabled:opacity-40"
                        : "crpg-btn-gold px-4 py-2 text-sm font-semibold disabled:opacity-40"
                    }
                  >
                    {option.label}
                  </button>
                );
              })}
          </div>
          {onMenu ? (
            <button
              type="button"
              disabled={busy}
              onClick={onMenu}
              className="crpg-btn px-3 py-1.5 text-xs text-[#B0A287] disabled:opacity-40"
            >
              Menu
            </button>
          ) : null}
        </div>
      </div>
    </dialog>
  );
}

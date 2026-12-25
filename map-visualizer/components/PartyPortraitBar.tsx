"use client";

import { CharacterPortrait } from "@/components/CharacterPortrait";
import { HitPointMaximumLoss } from "./HitPointMaximumLoss";
import { knownAbilityIcon, portraitForKind } from "@/lib/assets";
import type { PartyMemberView, Unit } from "@/lib/types";
import type { LevelUpView } from "@/lib/frame";

interface PartyPortraitBarProps {
  party: PartyMemberView[];
  units?: Unit[];
  activeUnitId?: string | null;
  selectedId: string | null;
  selectable: boolean;
  busy: boolean;
  onSelect: (unitId: string) => void;
  advancement?: LevelUpView[];
  onAdvance?: (unitId: string) => void;
}

/**
 * Refined Left Party Portrait Column (Phase 6):
 * 3:4 painted busts in hammered-iron frames, tarnished-gold active/selected trim,
 * crimson HP bar with tabular HP readout, compact condition & concentration badges,
 * action/bonus readiness pips, and grayscale downed treatment.
 */
export function PartyPortraitBar({
  party,
  units = [],
  activeUnitId = null,
  selectedId,
  selectable,
  busy,
  onSelect,
  advancement,
  onAdvance,
}: PartyPortraitBarProps) {
  if (party.length === 0) return null;
  const compact = party.length > 4;
  const unitsById = new Map(units.map((u) => [u.id, u]));

  return (
    <nav
      aria-label="Party"
      className="crpg-scroll pointer-events-auto absolute left-3 top-2.5 z-30 flex max-h-[calc(100dvh-2rem)] flex-col gap-2 overflow-y-auto pr-1"
    >
      {party.map((member) => {
        const selected = member.id === selectedId;
        const isActiveTurn = member.id === activeUnitId;
        const hpPct =
          member.hp_max > 0
            ? Math.max(0, Math.min(100, (100 * member.hp) / member.hp_max))
            : 0;
        const hasArt = Boolean(portraitForKind(member.kind));
        const progress = advancement?.find((item) => item.unit_id === member.id);
        const unit = unitsById.get(member.id);
        const concentrating = Boolean(unit?.concentrating_ability);
        const visibleEffects = (unit?.effects ?? []).slice(0, 3);

        return (
          <div key={member.id} className="relative shrink-0">
            <button
              type="button"
              disabled={busy || !selectable}
              aria-label={`${member.name} portrait`}
              aria-pressed={selected}
              title={`${member.name} · HP ${member.hp}/${member.hp_max}${concentrating ? ` · Concentrating (${unit?.concentrating_ability?.replace(/_/g, " ")})` : ""}`}
              onClick={() => onSelect(member.id)}
              className={`group relative ${compact ? "w-16" : "w-[4.75rem]"} overflow-hidden rounded-[2px] border bg-[#14110E] text-left shadow-[0_4px_14px_rgba(8,6,4,0.68)] transition-colors focus-visible:outline-2 focus-visible:outline-[#C9A24A] disabled:cursor-default ${
                selected
                  ? "border-[#C9A24A] shadow-[0_0_0_1px_rgba(201,162,74,0.65),0_4px_16px_rgba(0,0,0,0.75)]"
                  : isActiveTurn
                    ? "border-[#9C7C38]"
                    : "border-[#4A3D2F] hover:border-[#8D7348]"
              } ${member.downed ? "grayscale" : ""}`}
            >
              {/* Top forged brass trim */}
              <div
                aria-hidden="true"
                className="pointer-events-none absolute inset-x-0 top-0 z-10 h-[2px]"
                style={{
                  background: selected
                    ? "linear-gradient(90deg, #8B6E30, #E5C169, #8B6E30)"
                    : "linear-gradient(90deg, transparent, rgba(164,132,82,0.45), transparent)",
                }}
              />

              {hasArt ? (
                <div className={compact ? "h-20 w-full" : "h-[6.25rem] w-full"}>
                  <CharacterPortrait kind={member.kind} name={member.name} />
                </div>
              ) : (
                <div
                  className={`crpg-display flex ${compact ? "h-20" : "h-[6.25rem]"} items-center justify-center px-1 text-center text-[11px] font-bold text-[#E2D6BC]`}
                >
                  {member.name}
                </div>
              )}

              {/* Subtle Action / Bonus readiness pips in top-left corner */}
              {!member.downed &&
              (member.action_available != null || member.bonus_available != null) ? (
                <div
                  aria-hidden="true"
                  className="pointer-events-none absolute left-1 top-1 z-10 flex items-center gap-0.5 rounded-[1px] bg-[#120E0B]/80 px-1 py-0.5 text-[9px] leading-none"
                >
                  {member.action_available != null ? (
                    <span
                      className={
                        member.action_available ? "text-[#C9A24A]" : "text-[#4D4438]"
                      }
                    >
                      ◆
                    </span>
                  ) : null}
                  {member.bonus_available != null ? (
                    <span
                      className={
                        member.bonus_available ? "text-[#E0A95C]" : "text-[#4D4438]"
                      }
                    >
                      ◇
                    </span>
                  ) : null}
                </div>
              ) : null}

              {/* Concentration & condition micro-badges in top-right corner */}
              {!member.downed && (concentrating || visibleEffects.length > 0) ? (
                <div
                  aria-hidden="true"
                  className="pointer-events-none absolute right-1 top-1 z-10 flex flex-col items-end gap-0.5"
                >
                  {concentrating ? (
                    <span
                      title={`Concentrating: ${unit?.concentrating_ability?.replace(/_/g, " ")}`}
                      className="flex h-4 w-4 items-center justify-center rounded-[1px] border border-[#C9A24A] bg-[#2C200E]/90 text-[9px] font-bold leading-none text-[#F4E6C6]"
                    >
                      C
                    </span>
                  ) : null}
                  {visibleEffects.map((eff) => {
                    const icon = knownAbilityIcon(eff.icon ?? eff.id);
                    return icon ? (
                      <span
                        key={eff.id}
                        className="flex h-4 w-4 items-center justify-center overflow-hidden rounded-[1px] border border-[#5A4A38] bg-[#120E0B]/90"
                      >
                        {/* eslint-disable-next-line @next/next/no-img-element */}
                        <img
                          src={icon}
                          alt=""
                          width={14}
                          height={14}
                          className="h-3.5 w-3.5 object-contain brightness-125"
                        />
                      </span>
                    ) : (
                      <span
                        key={eff.id}
                        className="rounded-[1px] border border-[#5A4A38] bg-[#16130F]/90 px-0.5 text-[8px] font-bold uppercase text-[#C9A24A]"
                      >
                        {eff.label.slice(0, 2)}
                      </span>
                    );
                  })}
                </div>
              ) : null}

              {/* Bottom nameplate + crimson HP bar */}
              <div
                aria-hidden="true"
                className="pointer-events-none absolute inset-x-0 bottom-0 z-10 bg-gradient-to-t from-[#100C09]/95 via-[#100C09]/78 to-transparent px-1 pb-1 pt-3"
              >
                <div className="flex items-baseline justify-between gap-1 text-[10px] leading-none">
                  <span className="truncate font-semibold text-[#E2D6BC]">
                    {member.name}
                  </span>
                  <span className="shrink-0 font-bold tabular-nums text-[#E2D6BC]">
                    {member.downed ? "DOWN" : `${member.hp}/${member.hp_max}`}
                  </span>
                </div>
                <div className="mt-1 h-[4px] w-full overflow-hidden rounded-[1px] bg-[#120E0B] ring-1 ring-[#3A3128]/80">
                  <div
                    className="h-full transition-[width] duration-150"
                    style={{
                      width: `${hpPct}%`,
                      background: member.downed
                        ? "#5F5647"
                        : hpPct <= 35
                          ? "linear-gradient(90deg, #7E1A12, #D0503A)"
                          : "linear-gradient(90deg, #6E1A14, #A72B21)",
                    }}
                  />
                </div>
              </div>
            </button>

            {(member.hp_max_reduction ?? 0) > 0 ? (
              <div className="crpg-inset mt-0.5 w-[4.75rem] px-1 py-0.5">
                <HitPointMaximumLoss reduction={member.hp_max_reduction} compact />
              </div>
            ) : null}

            {progress ? (
              <button
                type="button"
                disabled={busy}
                onClick={() => onAdvance?.(member.id)}
                aria-label={
                  progress.ready
                    ? progress.target_level > progress.current_level
                      ? `Level up ${member.name}`
                      : `Character choices for ${member.name}`
                    : `Progression for ${member.name}`
                }
                title={
                  progress.ready
                    ? progress.target_level > progress.current_level
                      ? `Level ${progress.target_level} ready`
                      : "Optional character choices available"
                    : `${progress.xp} XP`
                }
                className={`mt-0.5 block w-[4.75rem] rounded-[2px] border px-1 py-0.5 text-[10px] font-semibold tracking-wide transition-colors ${
                  progress.ready
                    ? "crpg-btn-gold text-[#F4E6C6]"
                    : "border-[#3A3128] bg-[#16130F]/90 text-[#B0A287] hover:border-[#6A5640]"
                }`}
              >
                {progress.ready
                  ? progress.target_level > progress.current_level
                    ? "↑ Level up"
                    : "Choices"
                  : `Lv ${progress.current_level}`}
              </button>
            ) : null}
          </div>
        );
      })}
    </nav>
  );
}

"use client";

import { useLayoutEffect, useRef, useState, useSyncExternalStore, type ReactNode } from "react";

import { EMPTY_AREA_ABILITIES } from "@/lib/empty-area-abilities";
import type {
  CombatActionView,
  CombatLogEntry,
  MoveInfoView,
  Side,
  Unit,
  UnitEffectView,
} from "@/lib/types";
import { AudioControls } from "@/components/AudioControls";
import { CombatLogPanel } from "@/components/CombatLogPanel";
import { CharacterPortrait } from "@/components/CharacterPortrait";
import { HelpControl } from "@/components/HelpOverlay";
import { HitPointMaximumLoss } from "./HitPointMaximumLoss";
import { knownAbilityIcon, portraitForKind } from "@/lib/assets";

import {
  CombatActionCard,
  CombatActionDrawer,
  CombatActionTabs,
  type CombatPanelPreferences,
} from "@/components/CombatActionBrowser";
import { CombatWeaponSets } from "@/components/CombatWeaponSets";
import type { EquipmentRow } from "@/lib/equipment";

const compactHUDQuery = "(max-width: 639px)";
function subscribeCompactHUD(callback: () => void) {
  const query = window.matchMedia(compactHUDQuery);
  query.addEventListener("change", callback);
  return () => query.removeEventListener("change", callback);
}
function readCompactHUD() {
  return window.matchMedia(compactHUDQuery).matches;
}
function serverCompactHUD() {
  return false;
}

interface BattleHUDProps {
  selectedId?: string;
  equipment?: EquipmentRow;
  onSwitchWeapon: (index: number) => void;
  onHandAction?: (actionId: string) => void;
  onControlsHeight: (height: number) => void;
  reservedHeight: number;
  initiative?: ReactNode;
  supplies?: ReactNode;
  topRightExtra?: ReactNode;
  movementControl?: ReactNode;
  areaReady?: boolean;
  castSlotChoices?: number[];
  castSlotLevel?: number | null;
  castTargetLimit?: number;
  castRequiresConfirmation?: boolean;
  onPickSlot?: (slot: 1 | 2 | 3 | 4 | 5 | 6 | 7 | 8 | 9) => void;
  aimHeightFeet?: number | null;
  onChangeAimHeight?: (heightFeet: number) => void;
  conditionChoices?: string[];
  onPickCondition?: (condition: "blinded" | "deafened") => void;
  movementRemaining: number | null;
  movementMax: number | null;
  actionAvailable: boolean;
  extraAction?: boolean;
  bonusAvailable: boolean | null;
  reactionAvailable?: boolean | null;
  toHitLabel: string | null;
  sneakHint: boolean;
  hp: number | null;
  hpMax: number | null;
  selectedName: string | null;
  divineOrder: string | null;
  selectedEffects: UnitEffectView[];
  inspected: Unit | null;
  targeting: boolean;
  targetingLabel: string | null;
  moveInfo: MoveInfoView | null;
  combatActions: CombatActionView[];
  combatLog?: CombatLogEntry[];
  showCombatLog?: boolean;
  hasWorldSidebar?: boolean;
  armedActionId: string | null;
  selectedTargetCount: number;
  activeSide: Side | null;
  busy: boolean;
  moving: boolean;
  fighting: boolean;
  canCancel: boolean;
  error: string | null;
  hasPartyBar?: boolean;
  onArmAttack: (actionId: string) => void;
  onArmSpell: (actionId: string) => void;
  onConfirmCast: (color?: "blue" | "green" | "violet") => void;
  onDash: (actionId: string) => void;
  onDodge: (actionId: string) => void;
  onDisengage: (actionId: string) => void;
  onHide: (actionId: string) => void;
  onSearch: (actionId: string) => void;
  onEscape?: () => void;
  onPickSkill?: (skill: string) => void;
  skillChoices?: string[];
  onCancelTargeting: () => void;
  onCancelMove: () => void;
  onEndTurn: () => void;
  onRotateCcw: () => void;
  onRotateCw: () => void;
  onMenu?: () => void;
  showEndTurn?: boolean;
  autoEndTurnNotice?: string | null;
  quietCast?: boolean;
  title?: string;
}

export function BattleHUD({
  selectedId,
  equipment,
  onSwitchWeapon,
  onHandAction,
  onControlsHeight,
  reservedHeight,
  initiative,
  supplies,
  topRightExtra,
  movementControl,
  areaReady = false,
  castSlotChoices = [],
  castSlotLevel,
  castTargetLimit = 1,
  castRequiresConfirmation = false,
  onPickSlot,
  aimHeightFeet,
  onChangeAimHeight,
  conditionChoices = [],
  onPickCondition,
  movementRemaining,
  movementMax,
  actionAvailable,
  extraAction = false,
  bonusAvailable,
  reactionAvailable = null,
  toHitLabel,
  sneakHint,
  hp,
  hpMax,
  selectedName,
  divineOrder,
  selectedEffects,
  inspected,
  targeting,
  targetingLabel,
  moveInfo,
  combatActions,
  combatLog = [],
  showCombatLog = false,
  hasWorldSidebar = false,
  armedActionId,
  selectedTargetCount,
  activeSide,
  busy,
  moving,
  fighting,
  canCancel,
  error,
  hasPartyBar = false,
  onArmAttack,
  onArmSpell,
  onConfirmCast,
  onDash,
  onDodge,
  onDisengage,
  onHide,
  onSearch,
  onEscape,
  onPickSkill,
  skillChoices = [],
  onCancelTargeting,
  onCancelMove,
  onEndTurn,
  onRotateCcw,
  onRotateCw,
  onMenu,
  showEndTurn = true,
  autoEndTurnNotice = null,
  quietCast = false,
  title = "Player team sandbox",
}: BattleHUDProps) {
  const controlsRef = useRef<HTMLDivElement>(null);
  const compactHUD = useSyncExternalStore(
    subscribeCompactHUD,
    readCompactHUD,
    serverCompactHUD,
  );
  const [showMobileLog, setShowMobileLog] = useState(false);
  const [panelPreferences, setPanelPreferences] = useState<CombatPanelPreferences>({});

  useLayoutEffect(() => {
    const node = controlsRef.current;
    if (!node) return;
    const observer = new ResizeObserver(() =>
      onControlsHeight(Math.ceil(node.getBoundingClientRect().height) + 20),
    );
    observer.observe(node);
    return () => observer.disconnect();
  }, [onControlsHeight]);

  const attackActions = combatActions.filter((item) => item.group === "attack");
  const dispatch = (action: CombatActionView) => {
    const handlers = {
      attack: onArmAttack,
      spell: onArmSpell,
      dash: onDash,
      dodge: onDodge,
      disengage: onDisengage,
      hide: onHide,
      search: onSearch,
      escape: () => onEscape?.(),
    };
    handlers[action.group](action.id);
  };

  const blessArmed = armedActionId === "bless";
  const areaArmed =
    combatActions.find((action) => action.id === armedActionId)?.target_filter ===
    "area";
  const emptyAreaAllowed = armedActionId != null && EMPTY_AREA_ABILITIES.has(armedActionId);
  const charmMultiple = !blessArmed && (castRequiresConfirmation || castTargetLimit > 1);
  const guidanceArmed = armedActionId === "guidance";
  const armedAction = combatActions.find((item) => item.id === armedActionId) ?? null;
  const inspectedEffects = inspected?.effects ?? [];

  const moveCur = moveInfo?.remaining ?? movementRemaining;
  const moveCap = moveInfo?.maximum ?? movementMax;
  const hpPct =
    hp != null && hpMax != null && hpMax > 0
      ? Math.max(0, Math.min(100, (100 * hp) / hpMax))
      : 0;
  const segmentCount = moveCap != null && moveCap > 0 ? Math.min(10, Math.ceil(moveCap)) : 0;

  return (
    <div className="pointer-events-none absolute inset-0 z-10 overflow-hidden">
      {/* Subtle top & bottom gradient scrims over full-bleed 3D battlefield */}
      <div
        aria-hidden="true"
        className="crpg-scrim-top pointer-events-none absolute inset-x-0 top-0 h-20"
      />
      <div
        aria-hidden="true"
        className="crpg-scrim-bottom pointer-events-none absolute inset-x-0 bottom-0 h-28"
      />

      {/* Top 3-zone bar: left compact utility + center Initiative ribbon + right collapsible Combat Log */}
      <div
        className={`relative z-20 flex flex-col items-start justify-between gap-2 p-2.5 sm:flex-row sm:gap-3 ${
          hasPartyBar ? "pl-[6rem]" : ""
        } ${hasWorldSidebar ? "sm:pr-[25rem]" : ""}`}
        style={{ maxHeight: `calc(100dvh - ${Math.min(reservedHeight, 260) + 12}px)` }}
      >
        {/* Top-left: compact scenario title + Audio / Help / Menu + contextual inspector/supplies */}
        <div className="pointer-events-auto flex w-full shrink-0 flex-col gap-1.5 sm:w-auto sm:max-w-[14.5rem]">
          <div className="crpg-panel flex flex-col gap-1.5 px-2.5 py-1.5">
            <h1 className="crpg-display text-[13px] font-bold leading-tight tracking-[0.06em] text-[#E2D6BC]">
              {title}
            </h1>
            <div className="flex items-center gap-1">
              <AudioControls />
              <HelpControl />
              {onMenu ? (
                <button
                  type="button"
                  onClick={onMenu}
                  className="crpg-btn ml-auto h-7 px-2.5 text-xs font-semibold text-[#E2D6BC]"
                >
                  Menu
                </button>
              ) : null}
            </div>
          </div>

          {supplies}

          {/* Contextual enemy / unit inspector (only when actively inspecting) */}
          {inspected ? (
            <div className="crpg-panel flex gap-2.5 p-2.5 text-xs">
              {portraitForKind(inspected.kind) ? (
                <div className="h-16 w-12 shrink-0 overflow-hidden rounded-[2px] border border-[#5A4A38] bg-[#120E0B]">
                  <CharacterPortrait kind={inspected.kind} name={inspected.name} />
                </div>
              ) : null}
              <div className="min-w-0 flex-1">
                <div className="crpg-display truncate text-sm font-bold text-[#E2D6BC]">
                  Inspecting {inspected.name}
                </div>
                <div className="mt-0.5 font-semibold tabular-nums text-[#D9CDB1]">
                  HP {inspected.hp} / {inspected.hp_max}
                </div>
                <HitPointMaximumLoss reduction={inspected.hp_max_reduction} />
                {inspectedEffects.length > 0 ? (
                  <ul className="mt-1 space-y-0.5 text-[#8DB07A]">
                    {inspectedEffects.map((effect) => (
                      <li key={effect.id}>
                        <EffectLine effect={effect} />
                      </li>
                    ))}
                  </ul>
                ) : null}
                <p className="mt-1 text-[11px] leading-snug text-[#B0A287]">
                  {inspected.controller === "ai"
                    ? "Left-click in range to attack · Right-click any creature to inspect."
                    : "Right-click empty ground to dismiss."}
                </p>
              </div>
            </div>
          ) : null}

          {error ? (
            <div
              role="alert"
              className="rounded-[2px] border border-[#B8492F] bg-[#2D1410]/95 px-2.5 py-1.5 text-xs text-[#F3B6A6] shadow-lg"
            >
              {error}
            </div>
          ) : null}
        </div>

        {/* Top-center: Portrait-Medallion Initiative Ribbon (or compact side turn chip if diagnostic side-turn) */}
        <div className="flex min-w-0 flex-1 justify-center">
          {initiative ??
            (!quietCast && activeSide ? (
              <div className="crpg-panel pointer-events-auto px-3 py-1 text-xs">
                <span className="crpg-display font-bold tracking-[0.08em] text-[#C9A24A]">
                  Turn:{" "}
                </span>
                <span className="font-semibold text-[#E2D6BC]">
                  {activeSide === "player" ? "Player" : "Enemy"}
                </span>
              </div>
            ) : null)}
        </div>

        {/* Top-right: Contextual round controls + collapsible faded Combat Log */}
        {showCombatLog || topRightExtra ? (
          <div className="pointer-events-auto flex w-full shrink-0 flex-col items-end gap-2 sm:w-auto">
            {topRightExtra}
            {showCombatLog ? (
              <>
                {compactHUD ? (
                  <button
                    type="button"
                    aria-expanded={showMobileLog}
                    aria-controls="battle-combat-log"
                    onClick={() => setShowMobileLog((open) => !open)}
                    className="crpg-btn px-3 py-1 text-xs font-semibold text-[#E2D6BC]"
                  >
                    Log
                  </button>
                ) : null}
                {!compactHUD || showMobileLog ? (
                  <div id="battle-combat-log" className="w-full sm:w-auto">
                    <CombatLogPanel entries={combatLog} collapsible />
                  </div>
                ) : null}
              </>
            ) : null}
          </div>
        ) : null}
      </div>

      {/* Bottom-center floating painted-CRPG Command Dock */}
      <div
        className={`pointer-events-none absolute bottom-2.5 right-3 z-20 flex justify-center ${
          hasPartyBar ? "left-[6rem]" : "left-3"
        }`}
      >
        <div
          ref={controlsRef}
          data-testid="combat-controls"
          className="pointer-events-auto flex w-full max-w-[66rem] flex-col"
        >
          {/* Expandable Actions / Abilities / Spells drawer opens cleanly upward above the dock */}
          {selectedName ? (
            <CombatActionDrawer
              heroId={selectedId ?? selectedName}
              actions={combatActions}
              armedActionId={armedActionId}
              busy={busy}
              onAction={dispatch}
              preferences={panelPreferences}
              setPreferences={setPanelPreferences}
            />
          ) : null}

          {selectedName && movementControl ? (
            <div className="mb-1.5">{movementControl}</div>
          ) : null}

          {autoEndTurnNotice ? (
            <div
              role="status"
              data-testid="unconscious-auto-skip-notice"
              className="crpg-panel mb-1.5 flex items-center justify-between gap-3 px-3 py-1.5 text-xs text-[#F4E6C6]"
            >
              <span>{autoEndTurnNotice}</span>
              <span className="shrink-0 font-semibold uppercase tracking-[0.08em] text-[#C9A24A]">
                Advancing turn…
              </span>
            </div>
          ) : null}

          <div className="crpg-panel overflow-hidden">
            <div className="crpg-hairline-top" />

            {/* Pinned Armed Action / Targeting confirmation strip (always outside scrollable spell list) */}
            {selectedName && armedAction ? (
              <div
                aria-label="Armed action"
                className="flex flex-wrap items-center gap-2 border-b border-[#6A5640]/80 bg-[#271E12]/90 px-3 py-1.5 text-xs text-[#F4E6C6]"
              >
                <strong className="crpg-display text-sm font-bold tracking-[0.04em] text-[#C9A24A]">
                  {armedAction.label}
                </strong>
                <span className="text-[#E2D6BC]">
                  {areaArmed
                    ? areaReady
                      ? "Review the highlighted area, then Confirm."
                      : "Click a tile to preview the area."
                    : guidanceArmed
                      ? selectedTargetCount
                        ? "Choose a skill for Guidance."
                        : "Click an ally or yourself, then choose a skill."
                      : targetingLabel}
                </span>
                {toHitLabel ? (
                  <span className="rounded-[2px] border border-[#C9A24A]/50 bg-[#1B140C] px-1.5 py-0.5 text-[11px] font-semibold tabular-nums text-[#E8C56E]">
                    {toHitLabel}
                  </span>
                ) : null}
                {sneakHint ? (
                  <span className="text-[11px] font-semibold text-[#C9A24A]">
                    Gold ring: Sneak Attack
                  </span>
                ) : null}
                {castSlotChoices.length > 1 ? (
                  <label className="flex items-center gap-1.5 text-xs text-[#E2D6BC]">
                    <span>Spell slot</span>
                    <select
                      aria-label="Spell slot"
                      value={castSlotLevel ?? 1}
                      disabled={busy}
                      onChange={(event) =>
                        onPickSlot?.(Number(event.target.value) as 1 | 2 | 3 | 4 | 5 | 6 | 7 | 8 | 9)
                      }
                      className="crpg-inset h-8 px-2 text-xs text-[#E2D6BC]"
                    >
                      {castSlotChoices.map((slot) => (
                        <option key={slot} value={slot} className="bg-[#15120F]">
                          Level {slot}
                        </option>
                      ))}
                    </select>
                  </label>
                ) : null}
                {aimHeightFeet != null && areaReady ? (
                  <div
                    aria-label="Fireball aim height"
                    className="flex items-center gap-1.5"
                  >
                    <span className="tabular-nums">Aim elevation: {aimHeightFeet} ft</span>
                    <button
                      type="button"
                      disabled={busy || aimHeightFeet < 5}
                      aria-label="Aim 5 feet lower"
                      onClick={() => onChangeAimHeight?.(aimHeightFeet - 5)}
                      className="crpg-btn h-8 px-2.5 text-xs disabled:opacity-45"
                    >
                      −5 ft
                    </button>
                    <button
                      type="button"
                      disabled={busy}
                      aria-label="Aim 5 feet higher"
                      onClick={() => onChangeAimHeight?.(aimHeightFeet + 5)}
                      className="crpg-btn h-8 px-2.5 text-xs disabled:opacity-45"
                    >
                      +5 ft
                    </button>
                  </div>
                ) : null}
                {charmMultiple ? (
                  <span className="text-xs text-[#E8C56E]">
                    Choose up to {castTargetLimit} eligible{" "}
                    {castTargetLimit === 1 ? "creature" : "creatures"}, then Confirm.
                  </span>
                ) : null}
                {armedActionId === "faerie_fire" ? (
                  (["blue", "green", "violet"] as const).map((color) => (
                    <button
                      key={color}
                      type="button"
                      disabled={busy || !areaReady || selectedTargetCount < 1}
                      onClick={() => onConfirmCast(color)}
                      className="crpg-btn-gold h-8 px-2.5 text-xs font-semibold disabled:opacity-45"
                    >
                      Cast {color} outline
                    </button>
                  ))
                ) : blessArmed ||
                  armedActionId === "turn_undead" ||
                  areaArmed ||
                  charmMultiple ? (
                  <button
                    type="button"
                    disabled={
                      busy ||
                      (!emptyAreaAllowed && selectedTargetCount < 1) ||
                      (areaArmed && !areaReady)
                    }
                    onClick={() => onConfirmCast()}
                    className="crpg-btn-gold h-8 px-3 text-xs font-semibold disabled:opacity-45"
                  >
                    {emptyAreaAllowed
                      ? "Confirm area"
                      : `Confirm (${selectedTargetCount}${blessArmed ? `/${castTargetLimit}` : ""})`}
                  </button>
                ) : null}
                {conditionChoices.map((condition) => (
                  <button
                    key={condition}
                    type="button"
                    disabled={busy}
                    onClick={() =>
                      onPickCondition?.(condition as "blinded" | "deafened")
                    }
                    className="crpg-btn-gold h-8 px-3 text-xs font-semibold disabled:opacity-45"
                  >
                    Cast: {condition === "blinded" ? "Blinded" : "Deafened"}
                  </button>
                ))}
                {guidanceArmed && selectedTargetCount >= 1 ? (
                  <div className="crpg-scroll flex max-h-24 max-w-xs flex-wrap gap-1 overflow-y-auto">
                    {skillChoices.map((skill) => (
                      <button
                        key={skill}
                        type="button"
                        disabled={busy}
                        onClick={() => onPickSkill?.(skill)}
                        className="crpg-btn-gold px-1.5 py-0.5 text-[10.5px] disabled:opacity-45"
                      >
                        {skill.replace(/_/g, " ")}
                      </button>
                    ))}
                  </div>
                ) : null}
                <button
                  type="button"
                  disabled={busy}
                  onClick={onCancelTargeting}
                  className="crpg-btn ml-auto h-8 px-3 text-xs font-semibold text-[#E2D6BC] disabled:opacity-45"
                >
                  Cancel
                </button>
              </div>
            ) : null}

            {/* Main Compact Dock Row */}
            {selectedName ? (
              <div className="flex flex-wrap items-center gap-2.5 px-2.5 py-2">
                {/* 1. Active Unit Mini-Card: Name, HP bar, Segmented Movement, Action/Bonus/Reaction Pips */}
                <div className="crpg-inset flex min-w-[13.5rem] max-w-[17rem] flex-col gap-1 px-2.5 py-1.5 text-xs">
                  <div className="flex items-baseline justify-between gap-2">
                    <span className="crpg-display truncate text-[14px] font-bold tracking-[0.04em] text-[#E8DCC3]">
                      {selectedName}
                    </span>
                    <span className="shrink-0 text-[11px] font-bold tabular-nums text-[#E2D6BC]">
                      HP {hp == null ? "—" : `${hp}/${hpMax ?? 0}`}
                    </span>
                  </div>

                  {/* Thin crimson HP bar */}
                  <div
                    aria-hidden="true"
                    className="h-[4px] w-full overflow-hidden rounded-[1px] bg-[#100C09]"
                  >
                    <div
                      className="h-full transition-[width] duration-150"
                      style={{
                        width: `${hpPct}%`,
                        background:
                          hpPct <= 35
                            ? "linear-gradient(90deg, #7E1A12, #D0503A)"
                            : "linear-gradient(90deg, #6E1A14, #A72B21)",
                      }}
                    />
                  </div>

                  {/* Segmented Movement Bar */}
                  {moveCur != null && moveCap != null ? (
                    <div className="flex items-center gap-1.5 pt-0.5">
                      <div
                        aria-hidden="true"
                        className="flex flex-1 items-center gap-[2px]"
                      >
                        {segmentCount > 0
                          ? Array.from({ length: segmentCount }, (_, idx) => {
                              const threshold = ((idx + 1) / segmentCount) * moveCap;
                              const prevThreshold = (idx / segmentCount) * moveCap;
                              const filled = moveCur >= threshold - 0.05;
                              const partial = !filled && moveCur > prevThreshold + 0.05;
                              return (
                                <span
                                  key={idx}
                                  className="h-[5px] flex-1 rounded-[1px]"
                                  style={{
                                    backgroundColor: filled
                                      ? "#A9C2CC"
                                      : partial
                                        ? "rgba(169, 194, 204, 0.45)"
                                        : "rgba(90, 74, 56, 0.35)",
                                  }}
                                />
                              );
                            })
                          : null}
                      </div>
                      <span className="shrink-0 text-[10.5px] font-semibold tabular-nums text-[#A9C2CC]">
                        Move {formatMp(moveCur)}/{formatMp(moveCap)}
                      </span>
                    </div>
                  ) : null}

                  {/* Action ◆ / Bonus ◇ / Reaction ▲ pips (preserves exact 'Action: ready' text for QA) */}
                  <div className="flex flex-wrap items-center gap-x-2.5 gap-y-0.5 text-[11px] leading-tight">
                    <span className="inline-flex items-center gap-1">
                      <span
                        aria-hidden="true"
                        className={actionAvailable ? "text-[#C9A24A]" : "text-[#5F5647]"}
                      >
                        ◆
                      </span>
                      <span
                        className={
                          actionAvailable ? "font-semibold text-[#E2D6BC]" : "text-[#7A6F5D]"
                        }
                      >
                        Action: {actionAvailable ? "ready" : "spent"}
                      </span>
                    </span>
                    {bonusAvailable != null ? (
                      <span className="inline-flex items-center gap-1">
                        <span
                          aria-hidden="true"
                          className={bonusAvailable ? "text-[#E0A95C]" : "text-[#5F5647]"}
                        >
                          ◇
                        </span>
                        <span
                          className={
                            bonusAvailable ? "text-[#D9CDB1]" : "text-[#7A6F5D]"
                          }
                        >
                          Bonus: {bonusAvailable ? "ready" : "spent"}
                        </span>
                      </span>
                    ) : null}
                    {reactionAvailable != null ? (
                      <span
                        title={reactionAvailable ? "Reaction ready" : "Reaction spent"}
                        className="inline-flex items-center gap-0.5"
                      >
                        <span
                          aria-hidden="true"
                          className={reactionAvailable ? "text-[#A9C2CC]" : "text-[#5F5647]"}
                        >
                          ▲
                        </span>
                        <span
                          className={
                            reactionAvailable ? "text-[#A9C2CC]" : "text-[#7A6F5D]"
                          }
                        >
                          React
                        </span>
                      </span>
                    ) : null}
                  </div>

                  {/* Compact extra tags (Action Surge, Divine Order, active effects, combat state) */}
                  {extraAction ||
                  divineOrder ||
                  selectedEffects.length > 0 ||
                  moving ||
                  fighting ? (
                    <div className="mt-0.5 flex flex-wrap items-center gap-x-2 gap-y-0.5 border-t border-[#3A3128]/60 pt-1 text-[10.5px]">
                      {extraAction ? (
                        <span className="font-semibold text-[#E0A95C]">
                          Action Surge ready
                        </span>
                      ) : null}
                      {divineOrder ? (
                        <span className="text-[#B0A287]">
                          {divineOrder === "protector" ? "Protector" : divineOrder}
                        </span>
                      ) : null}
                      {selectedEffects.length > 0 ? (
                        <SelectedEffects effects={selectedEffects} compact={compactHUD} />
                      ) : null}
                      {moving ? (
                        <span className="text-[#A9C2CC]">
                          {canCancel ? "Moving — Esc stops" : "Enemy moving…"}
                        </span>
                      ) : null}
                      {fighting ? (
                        <span className="text-[#E0A95C]">Combat…</span>
                      ) : null}
                    </div>
                  ) : null}
                </div>

                {/* 2. Weapon Attack Slots + Category Tabs (Actions / Abilities / Spells) + Weapon Sets */}
                <div className="flex min-w-0 flex-1 flex-wrap items-center gap-2">
                  {attackActions.length > 0 ? (
                    <div aria-label="Weapon attacks" className="flex items-center gap-1.5">
                      {attackActions.map((action) => (
                        <CombatActionCard
                          key={action.id}
                          action={action}
                          armed={armedActionId === action.id}
                          busy={busy}
                          compact
                          onClick={() => onArmAttack(action.id)}
                        />
                      ))}
                    </div>
                  ) : null}

                  <CombatActionTabs
                    heroId={selectedId ?? selectedName}
                    actions={combatActions}
                    busy={busy}
                    preferences={panelPreferences}
                    setPreferences={setPanelPreferences}
                  />

                  <CombatWeaponSets
                    equipment={equipment}
                    busy={busy}
                    onSwitch={onSwitchWeapon}
                    onHandAction={onHandAction}
                  />
                </div>

                {/* 3. Right Utility Cluster: Cancel Move, Q/E Camera Rotate, Forged Rust End Turn */}
                <div className="ml-auto flex shrink-0 items-center gap-1.5">
                  {canCancel ? (
                    <button
                      type="button"
                      onClick={onCancelMove}
                      className="crpg-btn h-10 px-2.5 text-xs font-semibold text-[#A9C2CC]"
                    >
                      Cancel move (Esc)
                    </button>
                  ) : null}

                  <div className="flex items-center gap-1">
                    <button
                      type="button"
                      aria-label="Rotate CCW (Q)"
                      title="Rotate camera counter-clockwise (Q)"
                      onClick={onRotateCcw}
                      className="crpg-btn flex h-10 items-center justify-center gap-1 px-2.5 text-xs font-semibold text-[#D9CDB1]"
                    >
                      <span aria-hidden="true">↺</span>
                      <span>Q</span>
                    </button>
                    <button
                      type="button"
                      aria-label="Rotate CW (E)"
                      title="Rotate camera clockwise (E)"
                      onClick={onRotateCw}
                      className="crpg-btn flex h-10 items-center justify-center gap-1 px-2.5 text-xs font-semibold text-[#D9CDB1]"
                    >
                      <span aria-hidden="true">↻</span>
                      <span>E</span>
                    </button>
                  </div>

                  {showEndTurn ? (
                    <button
                      type="button"
                      disabled={busy || activeSide !== "player"}
                      onClick={onEndTurn}
                      className="crpg-btn-rust crpg-display h-11 px-4 text-sm font-bold tracking-[0.06em] disabled:opacity-45"
                    >
                      End Turn
                    </button>
                  ) : null}
                </div>
              </div>
            ) : (
              /* Fallback compact dock when no unit is selected */
              <div className="flex flex-wrap items-center justify-between gap-2 px-3 py-2">
                <span className="text-xs text-[#B0A287]">
                  {targeting
                    ? targetingLabel ?? "Choose a target."
                    : activeSide === "enemy"
                      ? "Enemy turn in progress…"
                      : "Select a hero portrait or tile to act."}
                </span>
                <div className="flex items-center gap-1.5">
                  <button
                    type="button"
                    aria-label="Rotate CCW (Q)"
                    onClick={onRotateCcw}
                    className="crpg-btn flex h-9 items-center justify-center gap-1 px-2.5 text-xs font-semibold text-[#D9CDB1]"
                  >
                    <span aria-hidden="true">↺</span>
                    <span>Q</span>
                  </button>
                  <button
                    type="button"
                    aria-label="Rotate CW (E)"
                    onClick={onRotateCw}
                    className="crpg-btn flex h-9 items-center justify-center gap-1 px-2.5 text-xs font-semibold text-[#D9CDB1]"
                  >
                    <span aria-hidden="true">↻</span>
                    <span>E</span>
                  </button>
                  {showEndTurn ? (
                    <button
                      type="button"
                      disabled={busy || activeSide !== "player"}
                      onClick={onEndTurn}
                      className="crpg-btn-rust crpg-display h-9 px-4 text-xs font-bold tracking-[0.06em] disabled:opacity-45"
                    >
                      End Turn
                    </button>
                  ) : null}
                </div>
              </div>
            )}
          </div>
        </div>
      </div>
    </div>
  );
}

function formatMp(value: number): string {
  return Number.isInteger(value) ? String(value) : value.toFixed(1);
}

function remnantLabel(effect: UnitEffectView): string | null {
  if (effect.remaining_rounds == null) return null;
  if (effect.id === "guiding_bolt") {
    return effect.remaining_rounds === 1
      ? "this side"
      : `${effect.remaining_rounds} sides`;
  }
  const n = effect.remaining_rounds;
  return `${n} ${n === 1 ? "round" : "rounds"}`;
}

function SelectedEffects({
  effects,
  compact,
}: {
  effects: UnitEffectView[];
  compact: boolean;
}) {
  const list = (
    <ul className="inline-flex flex-wrap items-center gap-1.5">
      {effects.map((effect) => (
        <li
          key={effect.id}
          className="rounded-[2px] border border-[#4A3D2F] bg-[#16120E]/90 px-1.5 py-0.5 text-[10.5px] text-[#8DB07A]"
        >
          <EffectLine effect={effect} />
        </li>
      ))}
    </ul>
  );
  if (compact) {
    return (
      <details>
        <summary className="cursor-pointer text-[10.5px] font-semibold text-[#8DB07A]">
          Effects ({effects.length})
        </summary>
        {list}
      </details>
    );
  }
  return list;
}

function EffectLine({ effect }: { effect: UnitEffectView }) {
  const icon = knownAbilityIcon(effect.icon ?? effect.id);
  const remnant = remnantLabel(effect);
  return (
    <span className="inline-flex items-center gap-1">
      {icon ? (
        // eslint-disable-next-line @next/next/no-img-element
        <img
          src={icon}
          alt=""
          width={14}
          height={14}
          className="h-3.5 w-3.5 brightness-[1.4] contrast-[1.12]"
        />
      ) : null}
      <span>
        {effect.label}
        {effect.detail ? ` · ${effect.detail}` : ""}
        {remnant ? ` · ${remnant}` : ""}
      </span>
    </span>
  );
}

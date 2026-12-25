"use client";

import { useState, type Dispatch, type SetStateAction } from "react";
import type { CombatActionView } from "@/lib/types";
import { iconForAbility } from "@/lib/assets";

export type CombatBrowserPanel = "Actions" | "Abilities" | "Spells";
export type CombatPanelPreferences = Record<
  string,
  { panel: CombatBrowserPanel | null; level: number | null }
>;

function ActionGlyphFallback({ group }: { group: CombatActionView["group"] }) {
  if (group === "attack") {
    return (
      <svg viewBox="0 0 24 24" aria-hidden="true" className="h-5 w-5 text-[#C9A24A]" fill="none" stroke="currentColor" strokeWidth="1.6">
        <path d="M5 19l5-5m0 0l9-9-2-1-9 9m2 1l2 2m-6-6l-2 2" />
      </svg>
    );
  }
  if (group === "spell") {
    return (
      <svg viewBox="0 0 24 24" aria-hidden="true" className="h-5 w-5 text-[#C9A24A]" fill="none" stroke="currentColor" strokeWidth="1.5">
        <path d="M12 3l2.2 6.2L20 12l-5.8 2.8L12 21l-2.2-6.2L4 12l5.8-2.8L12 3z" />
      </svg>
    );
  }
  return (
    <svg viewBox="0 0 24 24" aria-hidden="true" className="h-5 w-5 text-[#A9C2CC]" fill="none" stroke="currentColor" strokeWidth="1.6">
      <circle cx="12" cy="12" r="6" />
      <path d="M12 8v4l3 2" />
    </svg>
  );
}

/**
 * Compute active category groups and active panel state for a hero.
 */
export function resolveCombatBrowserState(
  heroId: string,
  actions: CombatActionView[],
  preferences: CombatPanelPreferences,
) {
  const preference = preferences[heroId] ?? { panel: null, level: null };
  const groups: Record<CombatBrowserPanel, CombatActionView[]> = {
    Actions: actions.filter(
      (action) => action.group !== "spell" && action.group !== "attack",
    ),
    Abilities: actions.filter(
      (action) => action.group === "spell" && action.category !== "spell",
    ),
    Spells: actions.filter((action) => action.category === "spell"),
  };
  const panel =
    preference.panel && groups[preference.panel].length ? preference.panel : null;
  const levels = [
    ...new Set(
      groups.Spells.flatMap((action) =>
        action.spell_level == null ? [] : [action.spell_level],
      ),
    ),
  ].sort((a, b) => a - b);
  const level =
    preference.level != null && levels.includes(preference.level)
      ? preference.level
      : null;
  const visible = panel
    ? groups[panel].filter(
        (action) =>
          panel !== "Spells" || level == null || action.spell_level === level,
      )
    : [];
  const caster = groups.Spells.length > 0;
  return { preference, groups, panel, levels, level, visible, caster };
}

/**
 * Expandable Actions / Abilities / Spells drawer panel (renders cleanly above the dock).
 * Preserves `region[aria-label="${panel} panel"]`, `combobox[aria-label="Spell level filter"]`,
 * `Close panel`, per-hero filter memory, and bounded scrolling at 1280x720 & 1440x900.
 */
export function CombatActionDrawer({
  heroId,
  actions,
  armedActionId,
  busy,
  onAction,
  preferences,
  setPreferences,
}: {
  preferences: CombatPanelPreferences;
  setPreferences: Dispatch<SetStateAction<CombatPanelPreferences>>;
  heroId: string;
  actions: CombatActionView[];
  armedActionId: string | null;
  busy: boolean;
  onAction: (action: CombatActionView) => void;
}) {
  const { preference, panel, levels, level, visible } = resolveCombatBrowserState(
    heroId,
    actions,
    preferences,
  );
  if (!panel) return null;

  const update = (patch: Partial<CombatPanelPreferences[string]>) =>
    setPreferences((previous) => ({
      ...previous,
      [heroId]: { ...preference, ...patch },
    }));

  return (
    <section
      id="combat-action-panel"
      aria-label={`${panel} panel`}
      className={`crpg-panel mb-1.5 overflow-hidden ${panel === "Spells" ? "w-full" : "w-full max-w-4xl"}`}
    >
      <div className="crpg-hairline-top" />
      <div className="p-2.5">
        <div className="mb-2 flex flex-wrap items-center gap-2 border-b border-[#3A3128]/80 pb-1.5 text-xs text-[#B0A287]">
          <strong className="crpg-display mr-1 text-sm font-bold tracking-[0.06em] text-[#C9A24A]">
            {panel}
          </strong>
          {panel === "Spells" ? (
            <>
              <label className="flex items-center gap-1.5 text-xs text-[#E2D6BC]">
                <span>Spell level</span>
                <select
                  aria-label="Spell level filter"
                  value={level ?? "all"}
                  disabled={busy}
                  onChange={(event) =>
                    update({
                      level:
                        event.target.value === "all"
                          ? null
                          : Number(event.target.value),
                    })
                  }
                  className="crpg-inset px-2 py-1 text-xs text-[#E2D6BC] focus-visible:outline-2 focus-visible:outline-[#C9A24A]"
                >
                  <option value="all" className="bg-[#15120F]">
                    All
                  </option>
                  {levels.map((value) => (
                    <option key={value} value={value} className="bg-[#15120F]">
                      {value === 0 ? "Cantrips" : `Level ${value}`}
                    </option>
                  ))}
                </select>
              </label>
              {levels.length > 1 && (
                <div className="flex flex-wrap items-center gap-1" role="group" aria-label="Spell level quick filter">
                  <button
                    type="button"
                    disabled={busy}
                    onClick={() => update({ level: null })}
                    className={`rounded border px-2 py-0.5 text-[11px] transition-colors ${
                      level == null
                        ? "border-[#C9A24A] bg-[#C9A24A]/20 text-[#F4E6C1]"
                        : "border-[#3A3128] bg-[#15120F]/80 text-[#B0A287] hover:border-[#6A5A45] hover:text-[#E2D6BC]"
                    }`}
                  >
                    All
                  </button>
                  {levels.map((value) => (
                    <button
                      key={value}
                      type="button"
                      disabled={busy}
                      onClick={() => update({ level: value })}
                      className={`rounded border px-2 py-0.5 text-[11px] transition-colors ${
                        level === value
                          ? "border-[#C9A24A] bg-[#C9A24A]/20 text-[#F4E6C1]"
                          : "border-[#3A3128] bg-[#15120F]/80 text-[#B0A287] hover:border-[#6A5A45] hover:text-[#E2D6BC]"
                      }`}
                    >
                      {value === 0 ? "C" : `L${value}`}
                    </button>
                  ))}
                </div>
              )}
              <span className="hidden text-[11px] text-[#B0A287] lg:inline">
                Filter by level; choose a slot after arming.
              </span>
            </>
          ) : null}
          <button
            type="button"
            onClick={() => update({ panel: null })}
            className="crpg-btn ml-auto px-2.5 py-1 text-xs font-medium text-[#E2D6BC]"
          >
            Close panel
          </button>
        </div>

        <div
          className={`crpg-scroll grid max-h-36 gap-1.5 overflow-y-auto overscroll-contain pr-1 ${
            panel === "Spells"
              ? "grid-cols-2 md:grid-cols-4 xl:grid-cols-5"
              : "grid-cols-2 md:grid-cols-3 xl:grid-cols-4"
          }`}
        >
          {visible.map((action) => (
            <CombatActionCard
              key={action.id}
              action={action}
              armed={armedActionId === action.id}
              busy={busy}
              onClick={() => onAction(action)}
            />
          ))}
        </div>
      </div>
    </section>
  );
}

/**
 * Category tab triggers (`Actions N`, `Abilities N`, `Spells N`) inside the compact dock.
 */
export function CombatActionTabs({
  heroId,
  actions,
  busy,
  preferences,
  setPreferences,
}: {
  preferences: CombatPanelPreferences;
  setPreferences: Dispatch<SetStateAction<CombatPanelPreferences>>;
  heroId: string;
  actions: CombatActionView[];
  busy: boolean;
}) {
  const { preference, groups, panel, caster } = resolveCombatBrowserState(
    heroId,
    actions,
    preferences,
  );
  const update = (patch: Partial<CombatPanelPreferences[string]>) =>
    setPreferences((previous) => ({
      ...previous,
      [heroId]: { ...preference, ...patch },
    }));

  return (
    <div data-caster={caster} className="flex items-center gap-1.5">
      {(Object.keys(groups) as CombatBrowserPanel[])
        .filter((key) => groups[key].length)
        .map((key) => {
          const isOpen = panel === key;
          return (
            <button
              key={key}
              type="button"
              aria-expanded={isOpen}
              aria-controls="combat-action-panel"
              disabled={busy}
              onClick={() => update({ panel: isOpen ? null : key })}
              className={`flex h-11 items-center gap-1.5 rounded-[2px] border px-3 text-xs font-semibold tracking-[0.04em] transition-colors focus-visible:outline-2 focus-visible:outline-[#C9A24A] disabled:opacity-55 ${
                isOpen
                  ? "border-[#C9A24A] bg-[#362814] text-[#F4E6C6] shadow-[inset_0_1px_0_rgba(244,214,148,0.28)]"
                  : "crpg-btn text-[#E2D6BC]"
              }`}
            >
              <span className="crpg-display text-[13px] font-bold">{key}</span>{" "}
              <span
                className={`rounded-[1px] px-1 py-0.5 text-[10px] font-bold tabular-nums ${
                  isOpen
                    ? "bg-[#C9A24A]/20 text-[#F4E6C6]"
                    : "bg-[#120E0B]/70 text-[#B0A287]"
                }`}
              >
                {groups[key].length}
              </span>
            </button>
          );
        })}
    </div>
  );
}

/**
 * Framed painted-icon action/spell slot card (Phase 6).
 * Zero blue links: replaces blue "Details" link with rich hover tooltip + subtle
 * bone/gold disclosure button preserving `button[aria-label="Details: ${action.label}"]`.
 */
export function CombatActionCard({
  action,
  armed,
  busy,
  onClick,
  compact = false,
}: {
  action: CombatActionView;
  armed: boolean;
  busy: boolean;
  onClick: () => void;
  compact?: boolean;
}) {
  const [details, setDetails] = useState(false);
  const icon = action.icon ? iconForAbility(action.icon) : null;
  const unavailable = busy || !action.enabled;

  return (
    <div
      className={`min-w-0 rounded-[2px] border transition-colors ${
        armed
          ? "border-[#C9A24A] bg-[#362713]/95 shadow-[inset_0_1px_0_rgba(244,214,148,0.28)]"
          : "border-[#4A3D2F] bg-[#181410]/90 hover:border-[#7B6549]"
      }`}
    >
      <div className="flex items-stretch">
        <button
          type="button"
          aria-label={action.label}
          aria-pressed={armed}
          aria-disabled={unavailable}
          title={[action.label, action.cost, action.detail, action.description, action.reason]
            .filter(Boolean)
            .join(" — ")}
          onClick={() => {
            if (!unavailable) onClick();
          }}
          className={`flex min-w-0 flex-1 items-center gap-2 rounded-[2px] p-1.5 text-left focus-visible:outline-2 focus-visible:outline-[#C9A24A] ${
            unavailable ? "opacity-55" : "hover:bg-[#241D16]/75"
          }`}
        >
          {/* Framed 44x44 / 40x40 painted icon socket */}
          <span
            className={`flex ${compact ? "h-10 w-10" : "h-11 w-11"} shrink-0 items-center justify-center overflow-hidden rounded-[2px] border bg-[#120E0B] shadow-inner ${
              armed ? "border-[#C9A24A]" : "border-[#5A4A38]"
            }`}
          >
            {icon ? (
              // eslint-disable-next-line @next/next/no-img-element
              <img
                src={icon}
                alt=""
                className="h-full w-full object-cover brightness-[1.25] contrast-[1.08]"
              />
            ) : (
              <ActionGlyphFallback group={action.group} />
            )}
          </span>

          <span className="min-w-0 flex-1 text-xs leading-tight">
            <span className="block truncate font-semibold text-[#E8DCC3]">
              {action.label}
            </span>
            {action.cost ? (
              <span className="mt-0.5 block truncate text-[10.5px] font-medium text-[#C9A24A]">
                {action.cost}
              </span>
            ) : null}
            {action.detail ? (
              <span className="block truncate text-[10.5px] tabular-nums text-[#B0A287]">
                {action.detail}
              </span>
            ) : null}
            {action.reason ? (
              <span className="block truncate text-[10.5px] text-[#C98878]">
                {action.reason}
              </span>
            ) : null}
          </span>
        </button>

        {action.description ? (
          <button
            type="button"
            aria-label={`Details: ${action.label}`}
            aria-expanded={details}
            title={action.description}
            onClick={() => setDetails((value) => !value)}
            className={`flex w-6 shrink-0 items-center justify-center border-l border-[#3A3128]/70 text-[11px] font-bold transition-colors focus-visible:outline-2 focus-visible:outline-[#C9A24A] ${
              details
                ? "bg-[#2C2214] text-[#C9A24A]"
                : "text-[#9C8F76] hover:bg-[#231C15] hover:text-[#E2D6BC]"
            }`}
          >
            {details ? "−" : "i"}
          </button>
        ) : null}
      </div>

      {details && action.description ? (
        <p className="border-t border-[#3A3128]/70 bg-[#120E0B]/70 px-2 py-1.5 text-[11.5px] leading-snug text-[#D9CDB1]">
          {action.description}
        </p>
      ) : null}
    </div>
  );
}

"use client";

import type { EquipmentRow } from "@/lib/equipment";

/**
 * Painted-CRPG Weapon-Set Toggle & Draw/Stow/Shield controls (Phase 6).
 * Preserves exact accessible labels (`Active|Switch to weapon set N: ...`) and W6/W7 behavior.
 */
export function CombatWeaponSets({
  equipment,
  busy,
  onSwitch,
  onHandAction,
}: {
  equipment?: EquipmentRow;
  busy: boolean;
  onSwitch: (index: number) => void;
  onHandAction?: (actionId: string) => void;
}) {
  if (!equipment) return null;
  const names = new Map(
    Object.values(equipment.options)
      .flat()
      .map((item) => [item.id, item.name]),
  );
  const handActions = equipment.combat_hand_actions ?? [];
  const switchCostTag = equipment.switch_cost === "free" ? "Free" : "Action";

  return (
    <div
      aria-label="Combat weapon sets"
      className="flex max-w-md flex-col gap-1 text-xs"
    >
      <div className="flex gap-1">
        {equipment.equipped.weapon_sets.map((set, index) => {
          const active = equipment.equipped.active_set === index;
          const contents =
            [set.main_hand, set.off_hand]
              .filter(Boolean)
              .map((id) => names.get(id!) ?? id)
              .join(" + ") || "Empty hands";
          return (
            <button
              key={index}
              type="button"
              aria-pressed={active}
              aria-label={`${active ? "Active" : "Switch to"} weapon set ${index + 1}: ${contents}`}
              aria-disabled={active || busy || !equipment.can_switch}
              onClick={() => {
                if (!active && !busy && equipment.can_switch) onSwitch(index);
              }}
              className={`max-w-40 rounded-[2px] border px-2 py-1 text-left transition-colors focus-visible:outline-2 focus-visible:outline-[#C9A24A] ${
                active
                  ? "border-[#C9A24A] bg-[#342613] text-[#F4E6C6]"
                  : "crpg-btn text-[#E2D6BC]"
              } ${!active && (busy || !equipment.can_switch) ? "opacity-55" : ""}`}
            >
              <span className="block text-[10.5px] font-semibold text-[#C9A24A]">
                Set {index + 1}
                {active ? " · Active" : ` · ${switchCostTag}`}
              </span>
              <span className="block truncate text-[11px]" title={contents}>
                {contents}
              </span>
            </button>
          );
        })}
      </div>

      {handActions.length > 0 && onHandAction ? (
        <details className="crpg-inset px-2 py-1">
          <summary className="cursor-pointer text-[11px] font-medium text-[#E2D6BC]">
            Draw / Stow / Shield
            {equipment.free_weapon_available ? " · 1 Free" : " · Action"}
          </summary>
          <div className="mt-1 flex flex-wrap gap-1">
            {handActions.map((act) => (
              <button
                key={act.id}
                type="button"
                disabled={busy || !act.enabled}
                title={act.reason ?? undefined}
                onClick={() => onHandAction(act.id)}
                className="crpg-btn px-2 py-0.5 text-[11px] text-[#E2D6BC] disabled:opacity-40"
              >
                {act.label}
              </button>
            ))}
          </div>
        </details>
      ) : null}

      {busy || equipment.switch_reason || equipment.switch_note ? (
        <span className="text-[11px] text-[#B0A287]">
          {busy
            ? "Wait for the current action to finish."
            : equipment.switch_reason ?? equipment.switch_note}
        </span>
      ) : null}
    </div>
  );
}

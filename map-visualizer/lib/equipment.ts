export interface CombatHandAction {
  id: string;
  label: string;
  cost: "free" | "action";
  enabled: boolean;
  reason?: string | null;
}

export interface EquipmentRow {
  id: string; name: string; weight: number; capacity: number;
  cargo?: string[];
  armor_class?: number; attack_name?: string;
  equipped: { active_set: number; weapon_sets: { main_hand: string | null; off_hand: string | null }[]; [key: string]: unknown };
  carried: { id: string; name: string; qty: number; weight: number; quality?: "dax" | null; charges?: number | null }[];
  options: Record<string, { id: string; name: string; untrained?: boolean; timing?: string }[]>;
  can_manage: boolean; can_switch: boolean; switch_note: string;
  switch_reason?: string | null;
  switch_cost?: "free" | "action" | "none";
  free_weapon_available?: boolean;
  armor_warnings?: string[];
  armor_timing_note?: string;
  combat_hand_actions?: CombatHandAction[];
}
export interface LootSource { id: string; label: string; items: { id: string; name: string; qty: number; weight: number }[] }

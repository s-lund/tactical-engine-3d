export interface CombatHandAction {
  id: string;
  label: string;
  cost: "free" | "action";
  enabled: boolean;
  reason?: string | null;
}

export interface CarriedItemRow {
  id: string;
  name: string;
  qty: number;
  weight: number;
  quality?: "dax" | null;
  instance_id?: string | null;
  category?: string;
  slot?: string | null;
  rarity?: string;
  base_gp?: number;
  sell_gp?: number | null;
  icon_key?: string;
  icon_url?: string | null;
  description?: string;
  stats_lines?: string[];
  magic?: boolean;
  identified?: boolean;
  requires_attunement?: boolean;
  attuned?: boolean;
  can_attune?: boolean;
  attune_reason?: string | null;
  charges?: number | null;
  max_charges?: number | null;
  consumable?: boolean;
  can_use?: boolean;
  equipped?: boolean;
  equipped_in?: string[];
  acquired_round?: number;
  acquired_seq?: number;
  model_status?: string;
  shader_fx?: Record<string, unknown>;
  mesh_ref?: Record<string, unknown>;
}

export interface EquipmentRow {
  id: string; name: string; weight: number; capacity: number;
  cargo?: string[];
  armor_class?: number; attack_name?: string;
  equipped: { active_set: number; weapon_sets: { main_hand: string | null; off_hand: string | null }[]; [key: string]: unknown };
  carried: CarriedItemRow[];
  options: Record<string, { id: string; name: string; untrained?: boolean; timing?: string }[]>;
  can_manage: boolean; can_switch: boolean; switch_note: string;
  switch_reason?: string | null;
  switch_cost?: "free" | "action" | "none";
  free_weapon_available?: boolean;
  armor_warnings?: string[];
  armor_timing_note?: string;
  combat_hand_actions?: CombatHandAction[];
  attuned_count?: number;
  max_attunement_slots?: number;
  can_identify_spell?: boolean;
  equipped_visual?: Record<string, unknown>;
}
export interface LootSource { id: string; label: string; items: { id: string; name: string; qty: number; weight: number }[] }

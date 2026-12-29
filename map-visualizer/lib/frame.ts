import type { CreatureSize, UnitKind } from "./types";

export type AbilityName =
  | "strength"
  | "dexterity"
  | "constitution"
  | "intelligence"
  | "wisdom"
  | "charisma";

export type ScoreMethod = "class_array" | "standard" | "point_buy";

export interface CatalogChoice {
  id: string;
  name: string;
  selectable?: boolean;
  reason?: string | null;
}

export interface SpeciesCatalog {
  id: string;
  name: string;
  speed_feet: number;
  sizes: CreatureSize[];
  darkvision_feet: number;
  lineages: CatalogChoice[];
  ancestries: CatalogChoice[];
  ancestry_label: string;
}

export interface BackgroundCatalog {
  id: string;
  name: string;
  abilities: AbilityName[];
  feat: string;
  feat_name: string;
  feat_wired: boolean;
  skills: string[];
  tool: string;
  tool_name: string;
  equipment_a: string[];
  equipment_a_names: string[];
  equipment_b_gp: number;
}

export interface ClassCatalog {
  mastery_count?: number;
  mastery_options?: string[];
  mastery_recommended?: string[];
  id: string;
  name: string;
  selectable: boolean;
  reason?: string | null;
  hit_die: number;
  standard_array: number[];
  suggested_scores: Record<string, number>;
  skill_count: number;
  skill_list: string[];
  equipment_packages: string[];
  equipment_details?: { id: string; items: string[]; gold_gp: number }[];
  cantrip_count: number;
  prepare_count: number;
  live_cantrips: string[];
  live_prepared: string[];
  divine_orders: CatalogChoice[];
  primal_orders: CatalogChoice[];
  fighting_styles: CatalogChoice[];
  magic_missile_split: boolean;
  default_loadout_id: string;
  suggested_kind?: UnitKind;
  expertise_count?: number;
}

export type MagicInitiateList = "cleric" | "druid" | "wizard";
export type MagicInitiateAbility = "intelligence" | "wisdom" | "charisma";

export interface MagicInitiateGrant {
  spell_list: MagicInitiateList;
  ability: MagicInitiateAbility;
  cantrips: string[];
  level_1_spell: string;
}

export interface MagicInitiateListCatalog {
  spell_list: MagicInitiateList;
  label: string;
  default_ability: MagicInitiateAbility;
  abilities: MagicInitiateAbility[];
  cantrips: SpellChoiceView["options"];
  level_1_spells: SpellChoiceView["options"];
  recommended: MagicInitiateGrant;
}

export interface CharacterOptions {
  rogue_languages?: string[];
  abilities: AbilityName[];
  skills: string[];
  keen_senses_skills?: string[];
  score_methods: CatalogChoice[];
  point_buy_points: number;
  point_buy_costs: Record<string, number>;
  standard_array: number[];
  languages: string[];
  species: SpeciesCatalog[];
  backgrounds: BackgroundCatalog[];
  classes: ClassCatalog[];
  magic_initiate_options?: Record<string, MagicInitiateListCatalog>;
}

export interface CharacterDraft {
  rogue_language?: string;
  mastery_weapons?: string[] | null;
  appearance_kind?: UnitKind | null;
  art_prompt?: string;
  name: string;
  species_id: string;
  lineage?: string | null;
  size: CreatureSize;
  background_id: string;
  background_asi: {
    mode: "plus2_plus1" | "plus1_all";
    plus2?: AbilityName | null;
    plus1?: AbilityName | null;
  };
  origin_feat?: string | null;
  class_id: string;
  score_method: ScoreMethod;
  scores?: Record<string, number> | null;
  scores_edited?: boolean;
  skills: string[];
  class_skills?: string[];
  expertise_skills?: string[];
  keen_senses_skill?: string | null;
  languages: string[];
  class_equipment: "A" | "B" | "C";
  background_equipment: "A" | "B";
  cantrips: string[];
  prepared: string[];
  spellbook?: string[];
  granted_abilities: string[];
  loadout_id: string;
  divine_order: string;
  primal_order: string;
  fighting_style: string;
  subclass: string;
  magic_missile_split: boolean;
  magic_initiate?: MagicInitiateGrant | null;
}

export interface SpellSelection {
  cantrips: string[];
  prepared: string[];
  spellbook: string[];
  savant?: string[];
  land?: string[];
  warrior_cantrips?: string[];
}

export interface LevelUpView {
  unit_id: string;
  name: string;
  class_id: string;
  current_level: number;
  target_level: number;
  revision: number;
  xp: number;
  next_level_xp: number | null;
  ready: boolean;
  can_confirm: boolean;
  reason: string | null;
  gains: string[];
  spells: SpellChoiceView | null;
  choices: { id: string; label: string; count: number; options: string[]; recommended: string[]; optional?: boolean; requires_option?: string | null }[];
  limitations: string[];
}

export interface SpellChoiceView {
  unit_id: string;
  name: string;
  class_id: string;
  level: number;
  revision: number;
  context: string;
  cantrip_count: number;
  prepare_count: number;
  spellbook_count: number;
  savant_count?: number;
  savant_options?: string[];
  land_options?: string[];
  warrior_options?: string[];
  always_prepared?: string[];
  always_prepared_options?: SpellChoiceView['options'];
  land_spells?: Record<string, SpellChoiceView['options']>;
  options: { id: string; label: string; level: number; description: string; limitation?: string | null }[];
  recommended: SpellSelection;
  current: SpellSelection | null;
  rules: string;
  editable_fields: (keyof SpellSelection)[];
}

export interface CharacterRecord {
  art_prompt?: string;
  id: string;
  name: string;
  class_level?: number;
  xp?: number;
  stash?: { id: string; name: string; type: string }[];
  species_id: string;
  lineage?: string | null;
  class_id: string;
  kind: UnitKind;
  hp: number;
  hp_max: number;
  strength: number;
  dexterity: number;
  constitution: number;
  intelligence: number;
  wisdom: number;
  charisma: number;
  background_id?: string;
  skills?: string[];
  expertise_skills?: string[];
  tools?: string[];
  languages?: string[];
  origin_feat?: string;
  fighting_style?: string;
  divine_order?: string;
  primal_order?: string;
  subclass?: string;
  level_four_feat?: string;
  advancement_feats?: Record<string, string>;
  level_choices?: Record<string, string>;
  magical_discoveries?: string[];
  mastery_weapons?: string[];
  metamagic_choices?: string[];
  hunters_prey?: string;
  lore_skills?: string[];
  gold_gp?: number;
  carried?: { id: string; name: string; qty: number }[];
  equipped?: { armor: string | null; shield: boolean; weapon: string | null };
  spell_selection?: SpellSelection | null;
  magic_initiate?: MagicInitiateGrant[];
}

export interface ScenarioView {
  id: string;
  title: string;
  kind: "adventure" | "sandbox";
  summary: string;
  playable: boolean;
}

export interface SaveSummary {
  id: string;
  title: string;
  scenario_id: string;
  scenario_title: string;
  party_names: string[];
  updated_at: string;
  party_id?: string | null;
  party_name?: string | null;
  unavailable_reason?: string | null;
}

export interface SavedParty {
  id: string;
  name: string;
  members: CharacterRecord[];
  money_cp: number;
  inventory: Record<string, number>;
  item_names: Record<string, string>;
  wand_charges: number;
  wand_bearer_id?: string | null;
  revision: number;
  active_save_id: string | null;
  adventure_history: string[];
  road_progress?: Record<string, unknown> | null;
  updated_at: string;
}

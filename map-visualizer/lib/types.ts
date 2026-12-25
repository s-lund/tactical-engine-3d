/**
 * Tactical wire types migrated onto `generated-api.ts`, plus UI-only
 * presentation types and local geometry/playback helpers.
 *
 * Pydantic fields with defaults are emitted as optional (`?:`) in OpenAPI;
 * `RequireKeys` derives tighter runtime-guaranteed compatibility types
 * directly from `generated-api.ts` without duplicating field definitions.
 */

import type { EquipmentRow, LootSource } from "./equipment";
import type { LevelUpView, SpellChoiceView } from "./frame";
import type {
  CombatPlayback as GeneratedCombatPlayback,
  CombatTargetResult as GeneratedCombatTargetResult,
  GameState as GeneratedGameState,
  ImpactSpec as GeneratedImpactSpec,
  InventoryItemView as GeneratedInventoryItemView,
  MovePlayback as GeneratedMovePlayback,
  PendingDecisionView as GeneratedPendingDecisionView,
  ProjectileSpec as GeneratedProjectileSpec,
  ReachableRouteView as GeneratedReachableRouteView,
  SiteMapEdgeView as GeneratedSiteMapEdgeView,
  SiteMapNodeView as GeneratedSiteMapNodeView,
  SiteMapView as GeneratedSiteMapView,
  Unit as GeneratedUnit,
  Vec2,
  WorldPromptView as GeneratedWorldPromptView,
  WorldQuestView,
  WorldView as GeneratedWorldView,
} from "./generated-api";

type RequireKeys<T, K extends keyof T> = Omit<T, K> & Required<Pick<T, K>>;

// --- Wire Types (re-exported directly from generated-api.ts) ---
export type {
  AcceptDefeatOffer,
  AreaEffect,
  AttackableUnit,
  Cardinal,
  CombatActionView,
  CombatDelivery,
  CombatLogEntry,
  CombatLogKind,
  CombatOutcome,
  Controller,
  CreatureSize,
  DeathSaveCallout,
  DialogueOptionView,
  DialogueView,
  EncounterKind,
  Facing,
  FlightMoveView,
  GameAction,
  ImpactStyle,
  ImplicitEffectView,
  InitiativeEntry,
  MoveInfoView,
  NpcReactionView,
  PartyMemberView,
  ProjectileStyle,
  QuestObjectiveView,
  SessionMode,
  Side,
  SiteMapRevealView,
  StashItem,
  StashView,
  UnitEffectView,
  UnitKind,
  Vec2,
  Vec3,
  WandView,
  WorldActionView,
  WorldExitView,
  WorldQuestView,
} from "./generated-api";

// --- Derived Compatibility Wire Types (tightened from generated-api.ts) ---
export type Unit = RequireKeys<
  GeneratedUnit,
  | "facing"
  | "movement_max"
  | "movement_remaining"
  | "hp_max"
  | "hp"
  | "melee_attack"
  | "melee_defense"
  | "melee_damage"
>;

export type CombatTargetResult = RequireKeys<GeneratedCombatTargetResult, "damage">;

export type ProjectileSpec = RequireKeys<GeneratedProjectileSpec, "style" | "asset" | "facing">;

export type ImpactSpec = RequireKeys<GeneratedImpactSpec, "style" | "asset">;

export type MovePlayback = RequireKeys<GeneratedMovePlayback, "facings" | "cancellable">;

export type CombatPlayback = Omit<
  RequireKeys<GeneratedCombatPlayback, "attacker_facing" | "defender_facing" | "cancellable">,
  "projectile" | "impact" | "target_results"
> & {
  projectile?: ProjectileSpec | null;
  impact?: ImpactSpec | null;
  target_results?: CombatTargetResult[];
};

export type Playback = MovePlayback | CombatPlayback;

export type PendingDecision = RequireKeys<
  GeneratedPendingDecisionView,
  "options" | "allocations" | "pool"
>;

export type ReachableRouteView = RequireKeys<GeneratedReachableRouteView, "path">;

export type SiteMapNodeView = RequireKeys<
  GeneratedSiteMapNodeView,
  "art_source" | "art_x" | "art_y" | "art_width" | "art_height"
> & {
  image_url?: string | null;
};

export type SiteMapEdgeView = RequireKeys<GeneratedSiteMapEdgeView, "via">;

export type SiteMapView = Omit<
  RequireKeys<GeneratedSiteMapView, "reveals" | "art">,
  "nodes" | "edges"
> & {
  nodes: SiteMapNodeView[];
  edges: SiteMapEdgeView[];
  art_url?: string | null;
  aspect_ratio?: number;
  marker_size?: number;
};

export type InventoryItemView = RequireKeys<GeneratedInventoryItemView, "qty">;

export type WorldPromptView = RequireKeys<GeneratedWorldPromptView, "options" | "cancel_action_id">;

export type WorldView = Omit<
  RequireKeys<
    GeneratedWorldView,
    "log" | "exits" | "actions" | "flags" | "quests" | "party_conditions"
  >,
  "inventory" | "site_map" | "utility_prompt" | "equipment" | "loot_sources" | "wand" | "stashes"
> & {
  inventory: InventoryItemView[];
  site_map?: SiteMapView | null;
  utility_prompt?: WorldPromptView | null;
  equipment?: EquipmentRow[];
  loot_sources?: LootSource[];
  wand?: (Omit<NonNullable<GeneratedWorldView["wand"]>, "actions"> & {
    actions: NonNullable<NonNullable<GeneratedWorldView["wand"]>["actions"]>;
  }) | null;
  stashes?: (Omit<NonNullable<GeneratedWorldView["stashes"]>[number], "items" | "actions"> & {
    items: NonNullable<NonNullable<GeneratedWorldView["stashes"]>[number]["items"]>;
    actions: NonNullable<NonNullable<GeneratedWorldView["stashes"]>[number]["actions"]>;
  })[];
};

export type GameState = Omit<
  RequireKeys<GeneratedGameState, "active_side" | "reachable_tiles" | "selected_unit_id">,
  | "units"
  | "pending_decision"
  | "reachable_routes"
  | "playback"
  | "move_playback"
  | "world"
  | "spell_choices"
  | "advancement"
> & {
  units: Unit[];
  pending_decision?: PendingDecision | null;
  reachable_routes?: Record<string, ReachableRouteView>;
  playback?: Playback | null;
  move_playback?: MovePlayback | null;
  world?: WorldView | null;
  spell_choices?: SpellChoiceView[];
  advancement?: LevelUpView[];
};

export type QuestView = WorldQuestView;

// --- UI-Only Presentation & Local Camera/Animation Types ---
export type SpritePose = "idle" | "attack" | "defend" | "hit" | "downed";
export type CombatPhase = "windup" | "impact";

export interface FlightPoint extends Vec2 {
  height_feet: number;
}

export type MoveStop = Vec2 & { height_feet?: number; playback_id?: number };

// --- Local Presentation Helpers ---
export function footprintSize(unit: Pick<Unit, "footprint_w" | "footprint_h">): {
  w: number;
  h: number;
} {
  return { w: unit.footprint_w ?? 1, h: unit.footprint_h ?? 1 };
}

export function footprintTiles(unit: Unit): Vec2[] {
  const { w, h } = footprintSize(unit);
  const tiles: Vec2[] = [];
  for (let dy = 0; dy < h; dy += 1) {
    for (let dx = 0; dx < w; dx += 1) {
      tiles.push({ x: unit.position.x + dx, y: unit.position.y + dy });
    }
  }
  return tiles;
}

export function activePlayback(state: GameState | null): Playback | null {
  if (!state) return null;
  if (state.playback) return state.playback;
  if (state.move_playback) {
    return { ...state.move_playback, kind: "move" };
  }
  return null;
}

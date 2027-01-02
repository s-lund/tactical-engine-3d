/**
 * Campaign and regional arc wire types migrated onto `generated-api.ts`,
 * plus UI-only room-map selection state and helper.
 *
 * Pilot family: Regional arc actions and views (`RegionalArcsView`,
 * `RegionalArcIntent`, `Arc*`, `*ArcView`).
 */

import type { DistrictPresentation } from "./district-presentation";
import type { EquipmentRow } from "./equipment";
import type { CharacterRecord, LevelUpView, SpellChoiceView } from "./frame";
import type {
  ArcScrollRow as GeneratedArcScrollRow,
  ArcShutterRow as GeneratedArcShutterRow,
  CampaignSummary as GeneratedCampaignSummary,
  CampaignView as GeneratedCampaignView,
  LegacyArcView as GeneratedLegacyArcView,
  QuietMovementView as GeneratedQuietMovementView,
  QuietObjectAttack as GeneratedQuietObjectAttack,
  RavenArcView as GeneratedRavenArcView,
  RegionalArcsView as GeneratedRegionalArcsView,
  ShopOffer as GeneratedShopOffer,
  ShopSale as GeneratedShopSale,
  ShopView as GeneratedShopView,
  View as GeneratedView,
  campaign_api_models__Choice,
} from "./generated-api";
import type { GameState, Unit } from "./types";

type RequireKeys<T, K extends keyof T> = Omit<T, K> & Required<Pick<T, K>>;

// --- Regional Arc Wire Types (pilot family from generated-api.ts) ---
export type {
  ActiveArc,
  ArcActionButton,
  ArcAdapterErrorDetail,
  ArcCampStatus,
  ArcClockRow,
  ArcCombatBanner,
  ArcCombatMode,
  ArcEntryCommand,
  ArcFactionRow,
  ArcKnowledgeRow,
  ArcLargeForceRow,
  ArcLaunchIntent,
  ArcLaunchIntentSpec,
  ArcName,
  ArcOptionView,
  ArcPortraitView,
  ArcSignalRow,
  ArcSlice,
  ArcStartCombatParams,
  ArcTarget,
  ArcWitnessReportRow,
  BordersArcView,
  DragonMountainArcView,
  OstrobardArcView,
  RegionalArcIntent,
  SmokingBayArcView,
  VasanArcView,
  WesternWildsArcView,
  SouthernFrontierArcView,
  GreywoodsShireArcView,
  NortheastWildsArcView,
  CastleIntrigueArcView,
} from "./generated-api";

// --- Derived Regional Arc Compatibility Types ---
export type ArcShutterRow = RequireKeys<GeneratedArcShutterRow, "heroes_on_cooldown">;
export type ArcScrollRow = RequireKeys<GeneratedArcScrollRow, "eligible_heroes">;

export type LegacyArcView = Omit<GeneratedLegacyArcView, "shutters" | "scroll_shop"> & {
  shutters: ArcShutterRow[];
  scroll_shop: ArcScrollRow[];
};

export type RavenArcView = RequireKeys<
  GeneratedRavenArcView,
  "kinkaris_resolution" | "slave_revolt_tier"
>;

export type RegionalArcsView = Omit<GeneratedRegionalArcsView, "legacy" | "raven"> & {
  legacy?: LegacyArcView | null;
  raven?: RavenArcView | null;
};

// --- Campaign & Quiet-Movement Wire Types (from generated-api.ts) ---
export type {
  CampaignChoice,
  CampaignIntent,
  CampaignManualSave,
  ObjectAttackIntent,
  QuietDestination,
  QuietMoveAction,
  QuietMoveTarget,
  QuietPendingView,
  QuietWebApproach,
} from "./generated-api";

export type QuietObjectAttack = Omit<GeneratedQuietObjectAttack, "operation"> & {
  operation: Omit<GeneratedQuietObjectAttack["operation"], "attack"> & {
    attack: NonNullable<GeneratedQuietObjectAttack["operation"]["attack"]>;
  };
};

export type QuietMovementView = Omit<GeneratedQuietMovementView, "game" | "object_attacks"> & {
  game: GameState;
  object_attacks?: QuietObjectAttack[];
};

export type CampaignSummary = RequireKeys<
  GeneratedCampaignSummary,
  "hero_names" | "interrupted_combat"
>;

export type CampaignShopOffer = Omit<GeneratedShopOffer, "quality"> & { quality: "dax" | null };
export type CampaignShopSale = Omit<GeneratedShopSale, "quality"> & { quality: "dax" | null };
export type CampaignShopView = Omit<GeneratedShopView, "offers" | "sales" | "buyback"> & {
  offers: CampaignShopOffer[];
  sales: CampaignShopSale[];
  buyback?: CampaignShopOffer[];
};

type CampaignInnerView = Omit<
  RequireKeys<GeneratedView, "documents" | "containers">,
  "shop" | "pending_check" | "actions"
> & {
  actions: (campaign_api_models__Choice & {
    id: string;
    label: { id: string; text: string };
    confirmation: { id: string; text: string } | null;
    hero_required: boolean;
    room_map?: boolean;
  })[];
  shop: CampaignShopView | null;
  pending_check: (Omit<RequireKeys<NonNullable<GeneratedView["pending_check"]>, "id">, "options"> & {
    options: ("use" | "skip")[];
  }) | null;
};

export type CampaignView = Omit<
  GeneratedCampaignView,
  | "view"
  | "maps"
  | "scene"
  | "party"
  | "equipment"
  | "advancement"
  | "spell_choices"
  | "combat"
  | "object_round"
  | "quiet_cast"
  | "regional_arcs"
  | "quiet_movement"
  | "merchant"
> &
  Omit<DistrictPresentation, "view"> & {
    view: DistrictPresentation["view"] & CampaignInnerView;
    party: { record: CharacterRecord; unit: Unit; resources: { label: string; value: string }[] }[];
    equipment: EquipmentRow[];
    advancement: LevelUpView[];
    spell_choices: SpellChoiceView[];
    combat: GameState | null;
    object_round?: (Omit<NonNullable<GeneratedCampaignView["object_round"]>, "game"> & {
      game: GameState;
    }) | null;
    quiet_cast?: (Omit<NonNullable<GeneratedCampaignView["quiet_cast"]>, "game"> & {
      game: GameState;
    }) | null;
    quiet_movement?: QuietMovementView | null;
    regional_arcs?: RegionalArcsView | null;
    merchant?: CampaignShopView | null;
  };

// --- UI-Only Room Map Selection State & Campaign Helpers ---
export interface RoomMapSelection {
  room: string;
  hero?: string;
  action?: string;
}

/** Clear stale Room map UI state whenever a campaign enters combat, an active round, or leaves exploration. */
export function nextRoomMapSelection(
  current: RoomMapSelection | null,
  next: Pick<CampaignView, "combat"> & {
    view: Pick<CampaignView["view"], "mode">;
    object_round?: CampaignView["object_round"];
    quiet_cast?: CampaignView["quiet_cast"];
  },
): RoomMapSelection | null {
  if (next.combat || next.object_round || next.quiet_cast || next.view.mode !== "explore") {
    return null;
  }
  return current;
}

/** True when a campaign carries an active tactical arena, object round, or quiet-cast arena. */
export function campaignHasActiveArena(
  campaign: Pick<CampaignView, "combat" | "object_round" | "quiet_cast"> | null | undefined,
): boolean {
  if (!campaign) return false;
  return Boolean(campaign.quiet_cast?.game ?? campaign.object_round?.game ?? campaign.combat);
}

/** Version fields used to reject stale or retired-incarnation campaign snapshots. */
export type CampaignVersionCursor = Pick<
  CampaignView,
  "id" | "revision" | "session_instance" | "state_revision"
>;

/**
 * Return true if `next` comes from a retired backend incarnation or trails
 * `current`'s revision within the same incarnation.
 */
export function isCampaignResponseStale(
  current: CampaignVersionCursor | null,
  next: CampaignVersionCursor | null,
  retiredSessions?: ReadonlySet<string>,
): boolean {
  if (!next) return current !== null;
  if (next.session_instance && retiredSessions?.has(next.session_instance)) {
    return true;
  }
  if (!current) return false;
  const currentIncarnation = current.session_instance ?? "";
  const nextIncarnation = next.session_instance ?? "";
  if (currentIncarnation && nextIncarnation && currentIncarnation !== nextIncarnation) {
    return false;
  }
  const currentStateRev = current.state_revision;
  const nextStateRev = next.state_revision;
  if (typeof currentStateRev === "number" && typeof nextStateRev === "number") {
    if (nextStateRev < currentStateRev) return true;
    if (nextStateRev > currentStateRev) return false;
  }
  if (current.id === next.id && next.revision < current.revision) {
    return true;
  }
  return false;
}

export interface CampaignTransitionInput {
  campaign: CampaignView | null;
  roomMap: RoomMapSelection | null;
}

export interface CampaignTransitionResult extends CampaignTransitionInput {
  applied: boolean;
}

/**
 * Safely apply an incoming campaign response, rejecting stale/retired snapshots
 * and clearing stale room-map UI state when entering combat or leaving exploration.
 */
export function applyCampaignTransition(
  current: CampaignTransitionInput,
  next: CampaignView,
  retiredSessions?: ReadonlySet<string>,
): CampaignTransitionResult {
  if (isCampaignResponseStale(current.campaign, next, retiredSessions)) {
    return {
      applied: false,
      campaign: current.campaign,
      roomMap: current.roomMap,
    };
  }
  return {
    applied: true,
    campaign: next,
    roomMap: nextRoomMapSelection(current.roomMap, next),
  };
}

export type HealingCostKind = "free" | "slot" | "potion";

export interface HealingCostPresentation {
  kind: HealingCostKind;
  badge: string;
  /** Remaining slots/cost summary projected directly from the backend unit. */
  detail: string | null;
}

type HealServiceRow = Pick<CampaignView["services"][number], "id" | "label" | "enabled" | "reason" | "intent">;
type PartySlotUnit = {
  unit: {
    id: string;
    spell_slots_1?: number;
    spell_slots_1_max?: number;
    spell_slots_2?: number;
    spell_slots_2_max?: number;
    spell_slots_3?: number;
    spell_slots_3_max?: number;
    spell_slots_4?: number;
    spell_slots_4_max?: number;
    spell_slots_5?: number;
    spell_slots_5_max?: number;
    spell_slots_6?: number;
    spell_slots_6_max?: number;
    spell_slots_7?: number;
    spell_slots_7_max?: number;
    spell_slots_8?: number;
    spell_slots_8_max?: number;
    spell_slots_9?: number;
    spell_slots_9_max?: number;
  };
};

function remainingSlotsForRank(
  unit: PartySlotUnit["unit"] | undefined,
  rank: 1 | 2 | 3 | 4 | 5 | 6 | 7 | 8 | 9,
): { remaining: number; max: number | null } | null {
  if (!unit) return null;
  const remaining = unit[`spell_slots_${rank}`];
  if (typeof remaining !== "number") return null;
  const max = unit[`spell_slots_${rank}_max`];
  return { remaining, max: typeof max === "number" ? max : null };
}

/**
 * Pure presentation projection of a backend `type: "heal"` service row.
 * Distinguishes free casts, paid spell-slot ranks (1–9), and potions using
 * only the server-supplied intent, id, label, and caster slot counts.
 */
export function describeHealingServiceCost(
  row: HealServiceRow,
  party: readonly PartySlotUnit[],
): HealingCostPresentation | null {
  const { intent } = row;
  if (intent.type !== "heal") return null;
  if (intent.ability.startsWith("potion_")) {
    return { kind: "potion", badge: "Potion", detail: "1 potion · 1 round" };
  }
  const isFree =
    intent.slot_level == null &&
    (row.id.endsWith(":free") || /\(Free cast\)$/i.test(row.label));
  if (isFree) {
    return { kind: "free", badge: "Free cast", detail: "No slot spent · 1 round" };
  }
  const rank = intent.slot_level;
  if (rank != null) {
    const caster = party.find((member) => member.unit.id === intent.hero)?.unit;
    const slots = remainingSlotsForRank(caster, rank);
    const detail = slots
      ? `${slots.remaining}${slots.max != null ? `/${slots.max}` : ""} L${rank} left · 1 round`
      : `Spends L${rank} slot · 1 round`;
    return { kind: "slot", badge: `Level ${rank} slot`, detail };
  }
  return { kind: "slot", badge: "Spell slot", detail: row.enabled ? "Spends 1 slot · 1 round" : null };
}

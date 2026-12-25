import assert from "node:assert/strict";
import { formatApiErrorDetail } from "./api";
import type {
  ApiRoutes,
  ArcAdapterErrorDetail,
  CombatRequest,
  HTTPValidationError,
  IntentRequest,
  PartyCreateRequest,
  PartyRenameRequest,
  SaveRequest,
  ValidationError,
} from "./generated-api";
import type {
  ArcActionButton,
  ArcCombatBanner,
  BordersArcView,
  CampaignIntent,
  CampaignManualSave,
  CampaignSummary,
  CampaignView,
  ObjectAttackIntent,
  QuietMoveAction,
  QuietMoveTarget,
  QuietMovementView,
  RegionalArcIntent,
  RegionalArcsView,
} from "./campaign";
import { nextRoomMapSelection, type RoomMapSelection } from "./campaign";
import {
  activePlayback,
  footprintSize,
  footprintTiles,
  type CombatPlayback,
  type GameAction,
  type GameState,
  type MovePlayback,
  type Playback,
  type Unit,
} from "./types";

// ---------------------------------------------------------------------------
// 1. Discriminated unions & exhaustive helpers
// ---------------------------------------------------------------------------

function describePlayback(playback: Playback): string {
  switch (playback.kind) {
    case "move":
      return `move:${playback.id}:${playback.unit_id}:${playback.path.length}`;
    case "combat":
      return `combat:${playback.id}:${playback.attacker_id}->${playback.defender_id}:${playback.outcome}`;
  }
}

function describeQuietTarget(target: QuietMoveTarget): string {
  switch (target.kind) {
    case "ground":
      return `ground:${target.x},${target.y},${target.z}`;
    case "flight":
      return `flight:${target.x},${target.y}@${target.height_feet}`;
  }
}

function describeObjectAttack(attack: ObjectAttackIntent): string {
  switch (attack.kind) {
    case "held_weapon":
      return `weapon:${attack.attack_id ?? "default"}`;
    case "unarmed":
      return "unarmed";
    case "spell":
      return `spell:${attack.ability_id}:${attack.slot_level}`;
  }
}

function describeQuietMoveAction(action: QuietMoveAction): string {
  switch (action.type) {
    case "decide":
      return `decide:${action.decision_id}:${action.option_id}`;
    case "settle_move":
      return "settle_move";
    case "settle_combat":
      return "settle_combat";
    case "cancel_move":
      return `cancel_move:${action.stop.x},${action.stop.y}`;
    case "flight_cancel":
      return `flight_cancel:${action.stop.x},${action.stop.y}@${action.stop.height_feet}`;
  }
}

function describeRegionalOrCoreIntent(intent: CampaignIntent): string {
  switch (intent.type) {
    case "regional_arc":
      return `arc:${intent.arc}:${intent.method}`;
    case "travel":
      return `travel:${intent.route}`;
    case "quiet_move_begin":
      return `qmove_begin:${intent.hero}:${describeQuietTarget(intent.target)}`;
    case "quiet_move_continue":
      return `qmove_cont:${intent.transaction_id}@r${intent.movement_revision}`;
    default:
      return `intent:${intent.type}`;
  }
}

function describeActionTag(action: GameAction): string {
  switch (action.type) {
    case "move":
      return `move:${action.unit_id}:${action.target.x},${action.target.y}`;
    case "flight_move":
      return `flight_move:${action.unit_id}@${action.target.height_feet}`;
    case "cast":
      return `cast:${action.ability_id}:s${action.slot_level ?? 0}`;
    case "attack":
      return `attack:${action.unit_id}->${action.target_id}`;
    case "decide":
      return `decide:${action.decision_id}`;
    default:
      return `action:${action.type}`;
  }
}

// ---------------------------------------------------------------------------
// 2. Pilot family: Regional arc views, actions, intents & error envelope
// ---------------------------------------------------------------------------

const regionalAction: ArcActionButton = {
  id: "btn.bm.travel.0912",
  label: "Travel to Hex 0912",
  arc: "borders",
  method: "travel_regional",
  params: { leg_id: "leg.bm.0913_to_0912" },
  enabled: true,
  reason: null,
  category: "travel",
  variant: "travel",
};

const regionalIntent: RegionalArcIntent = {
  type: "regional_arc",
  arc: regionalAction.arc,
  method: regionalAction.method,
  params: regionalAction.params,
};

const bordersView: BordersArcView = {
  slice: "slice1",
  location_id: "hex.0913",
  location_name: "Greyhill Watch",
  description: "Low stone watchtower above the marsh road.",
  scene_url: "/scenes/borders.webp",
  map_url: "/maps/borders.webp",
  portraits: [{ id: "npc.captain", name: "Captain Vey", role: "Warden", url: "/portraits/vey.webp" }],
  party_xp: 900,
  party_gp: 120,
  elapsed_rounds: 12,
  quests: { q_patrol: "active" },
  encounters: {},
  factions: [
    {
      faction_id: "watch",
      name: "March Wardens",
      leader: null, // nullable leader field
      reputation: 1,
      tier: "neutral",
      price_multiplier: 1.0,
      known: true,
    },
  ],
  knowledge: [],
  witness_reports: [],
  clocks: [],
  signals: [],
  large_forces: [],
  camp: {
    rations_days: 4,
    water_days: 4,
    tiny_hut_active: false,
    rope_trick_active: false,
    alarm_active: false,
    alarm_mode: null,
    goodberries_available: 0,
    create_food_active: false,
    last_camp_shelter: null,
    last_camp_note: null,
  },
  travel_legs: [regionalAction],
  local_exits: [],
  actions: [regionalAction],
  messages: [],
  can_advance_slice2: false,
};

const activeBanner: ArcCombatBanner = {
  arc: "borders",
  encounter_id: "enc.bm.ambush",
  title: "Road Ambush",
  can_retreat_bluff: true,
  can_withdraw: false,
  sunlight_active: true,
  coven_ward_active: false,
};

const regionalArcs: RegionalArcsView = {
  active_arc: "borders",
  party_min_level: 3,
  party_max_level: 3,
  at_castle_hub: false,
  castle_location: "loc.blackmarsh.castle",
  available_arcs: [
    {
      id: "arc.borders",
      arc: "borders",
      slice: "slice1",
      title: "Borders of the March",
      subtitle: "Hex patrol and watchtowers",
      level_band: [3, 5],
      map_url: "/maps/borders.webp",
      started: true,
      active: true,
    },
  ],
  hub_hooks: [],
  borders: bordersView,
  legacy: null,
  raven: null,
  vasan: null,
  smoking_bay: null,
  ostrobard: null,
  dragon_mountain: null,
  active_combat: activeBanner,
};

assert.equal(describeRegionalOrCoreIntent(regionalIntent), "arc:borders:travel_regional");
assert.equal(regionalArcs.borders?.factions[0].leader, null);
assert.equal(regionalArcs.active_combat?.arc, "borders");

// ---------------------------------------------------------------------------
// 3. Tactical GameState, Unit, Playback envelopes & required/nullable fields
// ---------------------------------------------------------------------------

const sampleUnit: Unit = {
  id: "hero-1",
  name: "Veyra",
  kind: "fighter",
  controller: "player",
  position: { x: 2, y: 3, z: 0 },
  facing: "E",
  movement_max: 6,
  movement_remaining: 4,
  hp_max: 28,
  hp: 24,
  melee_attack: 5,
  melee_defense: 16,
  melee_damage: 8,
  footprint_w: 2,
  footprint_h: 1,
  spiritual_weapon_x: null,
  spiritual_weapon_y: null,
};

assert.deepEqual(footprintSize(sampleUnit), { w: 2, h: 1 });
assert.deepEqual(footprintTiles(sampleUnit), [
  { x: 2, y: 3 },
  { x: 3, y: 3 },
]);

const moveEnvelope: MovePlayback = {
  kind: "move",
  id: 11,
  unit_id: "hero-1",
  path: [
    { x: 2, y: 3 },
    { x: 3, y: 3 },
  ],
  facings: ["E", "E"],
  cancellable: true,
  altitudes_feet: [0, 0],
  height_cancel_required: false,
};

const combatEnvelope: CombatPlayback = {
  kind: "combat",
  id: 12,
  attacker_id: "hero-1",
  defender_id: "goblin-1",
  attacker_facing: "E",
  defender_facing: "W",
  outcome: "hit",
  damage: 9,
  damage_type: "slashing",
  cancellable: false,
  delivery: "melee",
  projectile: null,
  impact: null,
  d20: 17,
  d20_total: 22,
  target_ac: 14,
  save_ability: null,
  save_dc: null,
  save_success: null,
  target_results: [
    {
      unit_id: "goblin-1",
      damage: 9,
      outcome: "hit",
      critical: false,
      save_success: null,
      downed: false,
    },
  ],
};

assert.equal(describePlayback(moveEnvelope), "move:11:hero-1:2");
assert.equal(describePlayback(combatEnvelope), "combat:12:hero-1->goblin-1:hit");

const stateWithCombatPlayback: GameState = {
  width: 12,
  height: 12,
  units: [sampleUnit],
  selected_unit_id: "hero-1",
  reachable_tiles: [{ x: 2, y: 4 }],
  active_side: "player",
  state_revision: 42,
  session_instance: "inc-abc",
  playback_epoch: "epoch-7",
  visible_tiles: null, // explicitly nullable
  playback: combatEnvelope,
  move_playback: moveEnvelope,
};

assert.equal(activePlayback(null), null);
assert.equal(activePlayback(stateWithCombatPlayback)?.kind, "combat", "playback takes precedence over move_playback");

const stateWithLegacyMovePlayback: GameState = {
  width: 12,
  height: 12,
  units: [sampleUnit],
  selected_unit_id: null,
  reachable_tiles: [],
  active_side: "player",
  move_playback: moveEnvelope,
};
assert.equal(activePlayback(stateWithLegacyMovePlayback)?.kind, "move");
assert.equal(activePlayback(stateWithLegacyMovePlayback)?.id, 11);

// ---------------------------------------------------------------------------
// 4. Request/response envelopes, revisions & route contract checks
// ---------------------------------------------------------------------------

const castAction: GameAction = {
  type: "cast",
  unit_id: "hero-1",
  ability_id: "fire_bolt",
  target_id: "goblin-1",
  slot_level: null,
  target: null,
};
assert.equal(describeActionTag(castAction), "cast:fire_bolt:s0");

const intentReq: IntentRequest = {
  revision: 9,
  intent: regionalIntent,
};
const combatReq: CombatRequest = {
  revision: 9,
  action: castAction,
  playback_id: combatEnvelope.id,
  playback_epoch: stateWithCombatPlayback.playback_epoch,
};
const saveReq: SaveRequest = { name: "Checkpoint", revision: 9 };
const partyCreateReq: PartyCreateRequest = { name: "Vanguard", character_ids: ["hero-1"] };
const partyRenameReq: PartyRenameRequest = { name: "Iron Vanguard", revision: 2 };

// Compile-time verification against ApiRoutes
type _IntentRouteReq = ApiRoutes["/campaigns/{instance_id}/intent"]["POST"]["request"];
type _CombatRouteReq = ApiRoutes["/campaigns/{instance_id}/combat"]["POST"]["request"];
type _SaveRouteReq = ApiRoutes["/campaigns/{instance_id}/saves"]["POST"]["request"];
type _PartyCreateRouteReq = ApiRoutes["/parties"]["POST"]["request"];
type _PartyRenameRouteReq = ApiRoutes["/parties/{party_id}"]["PATCH"]["request"];

const _checkedIntentReq: _IntentRouteReq = intentReq;
const _checkedCombatReq: _CombatRouteReq = combatReq;
const _checkedSaveReq: _SaveRouteReq = saveReq;
const _checkedPartyCreateReq: _PartyCreateRouteReq = partyCreateReq;
const _checkedPartyRenameReq: _PartyRenameRouteReq = partyRenameReq;
assert.equal(_checkedIntentReq.revision, 9);
assert.equal(_checkedCombatReq.playback_epoch, "epoch-7");
assert.equal(_checkedSaveReq.name, "Checkpoint");
assert.equal(_checkedPartyCreateReq.character_ids[0], "hero-1");
assert.equal(_checkedPartyRenameReq.revision, 2);

// Quiet movement unions
const groundTarget: QuietMoveTarget = { kind: "ground", x: 1, y: 2, z: 0, support_feet: 0 };
const flightTarget: QuietMoveTarget = { kind: "flight", x: 1, y: 2, height_feet: 20 };
assert.equal(describeQuietTarget(groundTarget), "ground:1,2,0");
assert.equal(describeQuietTarget(flightTarget), "flight:1,2@20");

const objAttack: ObjectAttackIntent = { kind: "spell", ability_id: "fire_bolt", slot_level: 0 };
assert.equal(describeObjectAttack(objAttack), "spell:fire_bolt:0");

const quietCancel: QuietMoveAction = { type: "flight_cancel", stop: flightTarget };
assert.equal(describeQuietMoveAction(quietCancel), "flight_cancel:1,2@20");

const quietMoveView: QuietMovementView = {
  encounter_id: "enc.herbarium",
  location: "loc.bmb.herbarium",
  hero: "hero-1",
  heroes: ["hero-1"],
  game: stateWithLegacyMovePlayback,
  destinations: [{ target: groundTarget, cost_squares: 2, duration_rounds: 0 }],
  object_attacks: [
    {
      action: "act.door",
      label: "Break Door",
      target: "door-1",
      operation: { hero_id: "hero-1", object_id: "door-1", attack: objAttack },
    },
  ],
  pending: {
    transaction_id: "tx-1",
    movement_revision: 3,
    hero: "hero-1",
    completed_cost_squares: 2,
    elapsed_rounds: 0,
    finished: false,
  },
};
assert.equal(quietMoveView.pending?.movement_revision, 3);

// Campaign summary & manual save types
const summary: CampaignSummary = {
  id: "camp-1",
  party_id: null,
  party_name: "Vanguard",
  hero_names: ["Veyra"],
  revision: 9,
  mode: "explore",
  interrupted_combat: false,
  unavailable_reason: null,
};
const manualSave: CampaignManualSave = {
  id: "save-1",
  name: "Before Gate",
  created_at: "2026-12-18T12:00:00Z",
  party_name: "Vanguard",
  location: "Greyhill Watch",
  mode: "explore",
  unavailable_reason: null,
};
assert.equal(summary.party_id, null);
assert.equal(manualSave.unavailable_reason, null);

// Room map UI helper stays cleanly typed against generated CampaignView shape
const roomSel: RoomMapSelection = { room: "camp-1:loc.bmb.herbarium", hero: "hero-1" };
const minimalExploreSlice: Pick<CampaignView, "combat"> & { view: Pick<CampaignView["view"], "mode"> } = {
  combat: null,
  view: { mode: "explore" },
};
assert.deepEqual(nextRoomMapSelection(roomSel, minimalExploreSlice), roomSel);
assert.equal(
  nextRoomMapSelection(roomSel, { combat: stateWithCombatPlayback, view: { mode: "combat" } }),
  null,
);

// ---------------------------------------------------------------------------
// 5. Error envelopes (string, HTTPValidationError, ArcAdapterErrorDetail)
// ---------------------------------------------------------------------------

const validationError: HTTPValidationError = {
  detail: [
    { loc: ["body", "revision"], msg: "Field required", type: "missing" } satisfies ValidationError,
    { loc: ["body", "intent"], msg: "Invalid intent type", type: "union_tag_invalid" } satisfies ValidationError,
  ],
};
const arcError: ArcAdapterErrorDetail = {
  arc: "borders",
  code: "invalid_leg",
  http_status: 409,
  message: "Travel leg is currently blocked.",
  method: "travel_regional",
};

assert.equal(formatApiErrorDetail("Revision mismatch"), "Revision mismatch");
assert.equal(
  formatApiErrorDetail(validationError.detail),
  "Field required; Invalid intent type",
);
assert.equal(formatApiErrorDetail(arcError), "Travel leg is currently blocked.");
assert.equal(formatApiErrorDetail(undefined, "Fallback error"), "Fallback error");

console.log("api contract assertions passed");

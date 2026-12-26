import assert from "node:assert/strict";
import fs from "node:fs";
import path from "node:path";
import {
  autoSkipTurnKey,
  buildCampaignActionDispatch,
  buildPlaybackAckEnvelope,
  hasPendingDecision,
  isHiddenMovePlayback,
  isStaleSessionVersion,
  nextScreenAfterCreditsDismiss,
  playbackEnvelopeKey,
  resolveDisplayedArena,
  selectDisplayedGame,
  selectNextArenaPreservingDecision,
  shouldAcceptGameState,
  shouldAcceptPlaybackAck,
  shouldCommitReloadRestore,
  shouldInvalidateReloadRestoreOnNavigate,
  type ArenaSelectionTrigger,
} from "./arena-selection";
import {
  applyCampaignTransition,
  campaignHasActiveArena,
  isCampaignResponseStale,
  nextRoomMapSelection,
  type CampaignView,
  type RoomMapSelection,
} from "./campaign";
import type { CombatPlayback, GameState, MovePlayback, PendingDecision, Unit } from "./types";

function makeUnit(overrides: Partial<Unit> & Pick<Unit, "id" | "position">): Unit {
  return {
    name: overrides.id,
    kind: "fighter",
    controller: "player",
    side: "player",
    facing: "south",
    movement_max: 6,
    movement_remaining: 6,
    hp_max: 20,
    hp: 20,
    melee_attack: 5,
    melee_defense: 14,
    melee_damage: 6,
    ...overrides,
  } as Unit;
}

function makeGame(overrides: Partial<GameState> = {}): GameState {
  return {
    grid_width: 10,
    grid_height: 10,
    mode: "combat",
    active_side: "player",
    reachable_tiles: [],
    selected_unit_id: "hero-1",
    units: [makeUnit({ id: "hero-1", position: { x: 2, y: 2 } })],
    session_instance: "inc-1",
    state_revision: 1,
    playback_epoch: "epoch-a",
    ...overrides,
  } as GameState;
}

function makeCampaign(overrides: Partial<CampaignView> = {}): CampaignView {
  return {
    id: "camp-1",
    revision: 10,
    session_instance: "inc-1",
    state_revision: 1,
    view: {
      mode: "explore",
      location: "loc.bm.harbor",
      documents: [],
      containers: [],
      actions: [],
      shop: null,
      pending_check: null,
    },
    party: [],
    equipment: [],
    advancement: [],
    spell_choices: [],
    combat: null,
    object_round: null,
    quiet_cast: null,
    quiet_movement: null,
    room_map_available: false,
    ...overrides,
  } as CampaignView;
}

function makeMovePlayback(overrides: Partial<MovePlayback> = {}): MovePlayback {
  return {
    kind: "move",
    id: 7,
    unit_id: "hero-1",
    path: [
      { x: 2, y: 2 },
      { x: 3, y: 2 },
    ],
    facings: ["east", "east"],
    cancellable: true,
    ...overrides,
  } as MovePlayback;
}

function makeCombatPlayback(overrides: Partial<CombatPlayback> = {}): CombatPlayback {
  return {
    kind: "combat",
    id: 9,
    attacker_id: "hero-1",
    attacker_facing: "east",
    defender_facing: "west",
    cancellable: false,
    ...overrides,
  } as CombatPlayback;
}

function makeQuietMovement(game: GameState, hasPending = true): NonNullable<CampaignView["quiet_movement"]> {
  return {
    encounter_id: "enc-quiet",
    location: "loc.bm.harbor",
    destinations: [],
    hero: "hero-1",
    heroes: ["hero-1"],
    game,
    pending: hasPending
      ? {
          completed_cost_squares: 0,
          elapsed_rounds: 0,
          finished: false,
          hero: "hero-1",
          movement_revision: 1,
          transaction_id: "qm-tx-1",
        }
      : null,
  };
}

const ALL_TRIGGERS: ArenaSelectionTrigger[] = [
  "initial_load",
  "campaign_update",
  "refresh",
  "resume",
];

// 1. Consistent displayed-arena precedence across initial_load, campaign_update, refresh, and resume
{
  const quietCastGame = makeGame({ scenario_id: "quiet_cast_arena", state_revision: 4 });
  const objectRoundGame = makeGame({ scenario_id: "object_round_arena", state_revision: 3 });
  const combatGame = makeGame({ scenario_id: "regional_combat_arena", state_revision: 2 });
  const quietMoveGame = makeGame({ scenario_id: "quiet_move_arena", mode: "explore", state_revision: 1 });
  const standaloneGame = makeGame({ scenario_id: "drowned_mill", state_revision: 1 });

  for (const trigger of ALL_TRIGGERS) {
    // quiet_cast wins over object_round, combat, quiet_movement, and standalone
    const castSel = resolveDisplayedArena({
      trigger,
      campaign: makeCampaign({
        quiet_cast: { transaction_id: "tx-c", round_revision: 2, game: quietCastGame } as CampaignView["quiet_cast"],
        object_round: { transaction_id: "tx-o", round_revision: 1, game: objectRoundGame } as CampaignView["object_round"],
        combat: combatGame,
        quiet_movement: makeQuietMovement(quietMoveGame, true),
      }),
      standaloneGame,
    });
    assert.equal(castSel.source, "quiet_cast", `${trigger}: quiet_cast precedence`);
    assert.equal(castSel.game, quietCastGame);
    assert.equal(castSel.showArena, true);
    assert.equal(castSel.showCampaignHud, false);
    assert.equal(castSel.isQuietRoomCandidate, false);

    // object_round wins over combat and standalone (including on menu refresh!)
    const objSel = resolveDisplayedArena({
      trigger,
      campaign: makeCampaign({
        object_round: { transaction_id: "tx-o", round_revision: 1, game: objectRoundGame } as CampaignView["object_round"],
        combat: combatGame,
      }),
      standaloneGame,
    });
    assert.equal(objSel.source, "object_round", `${trigger}: object_round precedence`);
    assert.equal(objSel.game, objectRoundGame);
    assert.equal(objSel.showArena, true);
    assert.equal(objSel.showCampaignHud, false);

    // campaign.combat (regional combat) wins over standalone
    const combatSel = resolveDisplayedArena({
      trigger,
      campaign: makeCampaign({
        combat: combatGame,
        regional_arcs: {
          active_combat: { arc: "smoking_bay", mode: "tactical" },
        } as unknown as CampaignView["regional_arcs"],
      }),
      standaloneGame,
    });
    assert.equal(combatSel.source, "campaign_combat", `${trigger}: campaign_combat precedence`);
    assert.equal(combatSel.game, combatGame);
    assert.equal(combatSel.showArena, true);
    assert.equal(combatSel.showCampaignHud, false);

    // Quiet movement stays in QuietRoom — never hijacks BattleScene or falls back to standalone
    const quietSel = resolveDisplayedArena({
      trigger,
      campaign: makeCampaign({
        combat: null,
        quiet_movement: makeQuietMovement(quietMoveGame, true),
      }),
      standaloneGame,
    });
    assert.equal(quietSel.source, "none", `${trigger}: quiet_movement stays out of BattleScene`);
    assert.equal(quietSel.game, null);
    assert.equal(quietSel.showArena, false);
    assert.equal(quietSel.showCampaignHud, true);
    assert.equal(quietSel.isQuietRoomCandidate, true);

    // Active campaign without arena shows CampaignHUD even if a stale standalone game exists
    const hubSel = resolveDisplayedArena({
      trigger,
      campaign: makeCampaign({ combat: null, room_map_available: false, quiet_movement: null }),
      standaloneGame,
    });
    assert.equal(hubSel.source, "none");
    assert.equal(hubSel.game, null);
    assert.equal(hubSel.showCampaignHud, true);
    assert.equal(hubSel.isQuietRoomCandidate, false);
  }
}

// 2. Standalone game scenario_id gating on load/refresh/resume vs direct enter/debug_init
{
  const blankGame = makeGame({ scenario_id: "" });
  const sandboxGame = makeGame({ scenario_id: "sandbox" });
  const exploreGame = makeGame({ scenario_id: "drowned_mill", mode: "explore" });

  for (const trigger of ALL_TRIGGERS) {
    assert.equal(resolveDisplayedArena({ trigger, campaign: null, standaloneGame: blankGame }).game, null);
    assert.equal(selectDisplayedGame(null, sandboxGame, trigger), sandboxGame);
    const exploreSel = resolveDisplayedArena({ trigger, campaign: null, standaloneGame: exploreGame });
    assert.equal(exploreSel.source, "standalone");
    assert.equal(exploreSel.game, exploreGame);
    assert.equal(exploreSel.showArena, false, "Explore mode must not paint the 3D battle arena");
  }

  assert.equal(
    resolveDisplayedArena({ trigger: "standalone_enter", campaign: null, standaloneGame: blankGame }).game,
    blankGame,
  );
  assert.equal(
    resolveDisplayedArena({ trigger: "debug_init", campaign: null, standaloneGame: blankGame }).game,
    blankGame,
  );
  assert.equal(
    resolveDisplayedArena({
      trigger: "refresh",
      campaign: null,
      standaloneGame: blankGame,
      requireStandaloneScenario: false,
    }).game,
    blankGame,
  );
}

// 3. Pending decisions never get dropped on selection or stale-revision updates
{
  const decision = { id: "dec-1", options: [], allocations: [], pool: [] } as unknown as PendingDecision;
  const currentGame = makeGame({ state_revision: 5, pending_decision: decision });
  const currentCampaign = makeCampaign({
    id: "camp-1",
    revision: 12,
    state_revision: 5,
    session_instance: "inc-1",
    combat: currentGame,
  });
  const currentSel = resolveDisplayedArena({ trigger: "campaign_update", campaign: currentCampaign });
  assert.equal(currentSel.hasPendingDecision, true);
  assert.equal(hasPendingDecision(currentCampaign), true);

  // Stale state_revision must be ignored, preserving dec-1
  const staleStateRev = makeCampaign({
    id: "camp-1",
    revision: 13,
    state_revision: 4,
    session_instance: "inc-1",
    combat: makeGame({ state_revision: 4, pending_decision: null }),
  });
  const kept1 = selectNextArenaPreservingDecision(currentSel, {
    trigger: "refresh",
    campaign: staleStateRev,
  });
  assert.equal(kept1, currentSel);
  assert.equal(kept1.game?.pending_decision?.id, "dec-1");

  // Stale campaign revision at equal state_revision must be ignored
  const staleCampRev = makeCampaign({
    id: "camp-1",
    revision: 11,
    state_revision: 5,
    session_instance: "inc-1",
    combat: makeGame({ state_revision: 5, pending_decision: null }),
  });
  const kept2 = selectNextArenaPreservingDecision(currentSel, {
    trigger: "campaign_update",
    campaign: staleCampRev,
  });
  assert.equal(kept2, currentSel);
  assert.equal(kept2.game?.pending_decision?.id, "dec-1");

  // Retired incarnation must be ignored
  const retired = new Set(["old-inc"]);
  const retiredResp = makeCampaign({
    id: "camp-1",
    revision: 99,
    state_revision: 99,
    session_instance: "old-inc",
    combat: makeGame({ session_instance: "old-inc", state_revision: 99, pending_decision: null }),
  });
  const kept3 = selectNextArenaPreservingDecision(
    currentSel,
    { trigger: "refresh", campaign: retiredResp },
    retired,
  );
  assert.equal(kept3, currentSel);

  // Newer revision legitimately replaces and resolves the pending decision
  const newer = makeCampaign({
    id: "camp-1",
    revision: 13,
    state_revision: 6,
    session_instance: "inc-1",
    combat: makeGame({ state_revision: 6, pending_decision: null }),
  });
  const advanced = selectNextArenaPreservingDecision(currentSel, {
    trigger: "campaign_update",
    campaign: newer,
  });
  assert.equal(advanced.game?.state_revision, 6);
  assert.equal(advanced.hasPendingDecision, false);

  // Standalone stale revision & retired-incarnation guard on both campaign_update and refresh
  const standaloneCurrent = resolveDisplayedArena({
    trigger: "standalone_enter",
    campaign: null,
    standaloneGame: makeGame({ scenario_id: "sandbox", session_instance: "inc-2", state_revision: 8, pending_decision: decision }),
  });
  const standaloneStale = selectNextArenaPreservingDecision(standaloneCurrent, {
    trigger: "campaign_update",
    campaign: null,
    standaloneGame: makeGame({ scenario_id: "sandbox", session_instance: "inc-2", state_revision: 7, pending_decision: null }),
  });
  assert.equal(standaloneStale, standaloneCurrent);
  assert.equal(standaloneStale.hasPendingDecision, true);

  const standaloneRefreshStale = selectNextArenaPreservingDecision(standaloneCurrent, {
    trigger: "refresh",
    campaign: null,
    standaloneGame: makeGame({ scenario_id: "sandbox", session_instance: "inc-2", state_revision: 6, pending_decision: null }),
  });
  assert.equal(standaloneRefreshStale, standaloneCurrent, "Stale standalone refresh must preserve pending_decision");

  const standaloneRefreshRetired = selectNextArenaPreservingDecision(
    standaloneCurrent,
    {
      trigger: "refresh",
      campaign: null,
      standaloneGame: makeGame({ scenario_id: "sandbox", session_instance: "old-inc", state_revision: 99, pending_decision: null }),
    },
    retired,
  );
  assert.equal(standaloneRefreshRetired, standaloneCurrent, "Retired standalone refresh must be rejected");

  // Cross-mode retired-incarnation guards (campaign <-> standalone)
  const crossStandaloneRetired = selectNextArenaPreservingDecision(
    currentSel,
    {
      trigger: "refresh",
      campaign: null,
      standaloneGame: makeGame({ scenario_id: "sandbox", session_instance: "old-inc", state_revision: 99 }),
    },
    retired,
  );
  assert.equal(crossStandaloneRetired, currentSel, "Retired standalone response cannot overwrite active campaign");

  const crossCampaignRetired = selectNextArenaPreservingDecision(
    standaloneCurrent,
    {
      trigger: "refresh",
      campaign: retiredResp,
    },
    retired,
  );
  assert.equal(crossCampaignRetired, standaloneCurrent, "Retired campaign response cannot overwrite active standalone arena");
}

// 4. Playback envelopes & stale/duplicate/cross-epoch ack rejection
{
  const moveGame = makeGame({ playback_epoch: "ep-1", move_playback: makeMovePlayback({ id: 42 }) });
  const moveKey = playbackEnvelopeKey(moveGame);
  assert.equal(moveKey, "ep-1:move:42");

  const settleEnv = buildPlaybackAckEnvelope(moveGame, "settle_move");
  assert.ok(settleEnv);
  assert.equal(settleEnv.playbackId, 42);
  assert.equal(settleEnv.playbackEpoch, "ep-1");
  assert.equal(shouldAcceptPlaybackAck(moveGame, settleEnv, null, null), true);
  assert.equal(shouldAcceptPlaybackAck(moveGame, settleEnv, moveKey, null), false, "Ignored move must not settle");
  assert.equal(shouldAcceptPlaybackAck(moveGame, settleEnv, null, moveKey), false, "In-flight settle must deduplicate");

  // Duplicate cancel_move and flight_cancel acks must be blocked when ignored or already in-flight
  const cancelEnv = buildPlaybackAckEnvelope(moveGame, "cancel_move");
  assert.ok(cancelEnv);
  assert.equal(shouldAcceptPlaybackAck(moveGame, cancelEnv, null, null), true);
  assert.equal(shouldAcceptPlaybackAck(moveGame, cancelEnv, moveKey, null), false, "Double-Escape cancel_move must be blocked once ignored");
  assert.equal(shouldAcceptPlaybackAck(moveGame, cancelEnv, null, moveKey), false, "In-flight cancel_move must deduplicate");

  const flightCancelEnv = buildPlaybackAckEnvelope(moveGame, "flight_cancel");
  assert.ok(flightCancelEnv);
  assert.equal(shouldAcceptPlaybackAck(moveGame, flightCancelEnv, null, null), true);
  assert.equal(shouldAcceptPlaybackAck(moveGame, flightCancelEnv, moveKey, null), false, "Double-Escape flight_cancel must be blocked once ignored");
  assert.equal(shouldAcceptPlaybackAck(moveGame, flightCancelEnv, null, moveKey), false, "In-flight flight_cancel must deduplicate");

  // Wrong action kind rejected
  assert.equal(buildPlaybackAckEnvelope(moveGame, "settle_combat"), null);

  // Delayed ack from previous playback_id rejected
  const nextMoveGame = makeGame({ playback_epoch: "ep-1", move_playback: makeMovePlayback({ id: 43 }) });
  assert.equal(shouldAcceptPlaybackAck(nextMoveGame, settleEnv, null, null), false, "Old playback_id must not settle next segment");

  // Delayed ack from previous playback_epoch rejected even with identical numeric playback_id!
  const nextEpochGame = makeGame({ playback_epoch: "ep-2", move_playback: makeMovePlayback({ id: 42 }) });
  assert.equal(shouldAcceptPlaybackAck(nextEpochGame, settleEnv, null, null), false, "Old playback_epoch must not settle new arena");

  // Combat playback envelope
  const combatGame = makeGame({ playback_epoch: "ep-3", playback: makeCombatPlayback({ id: 5 }) });
  const combatEnv = buildPlaybackAckEnvelope(combatGame, "settle_combat");
  assert.ok(combatEnv);
  assert.equal(combatEnv.key, "ep-3:combat:5");
  assert.equal(buildPlaybackAckEnvelope(combatGame, "cancel_move"), null);
  assert.equal(shouldAcceptPlaybackAck(combatGame, combatEnv, null, null), true);

  // Hidden/concealed move playback triggers immediate settle
  assert.equal(isHiddenMovePlayback(moveGame), false);
  const concealedGame = makeGame({
    move_playback: makeMovePlayback({ unit_id: "rogue-1" }),
    units: [makeUnit({ id: "rogue-1", position: { x: 1, y: 1 }, concealed: true })],
  });
  assert.equal(isHiddenMovePlayback(concealedGame), true);
  const absentGame = makeGame({
    move_playback: makeMovePlayback({ unit_id: "ghost-9" }),
    units: [makeUnit({ id: "hero-1", position: { x: 2, y: 2 } })],
  });
  assert.equal(isHiddenMovePlayback(absentGame), true);

  // Missing playback_epoch still builds a deterministic key without literal "undefined"
  const legacyMoveGame = makeGame({ playback_epoch: undefined, move_playback: makeMovePlayback({ id: 1 }) });
  assert.equal(playbackEnvelopeKey(legacyMoveGame), ":move:1");
}

// 5. Campaign action dispatch & auto-skip turn keys
{
  const combatCamp = makeCampaign({ combat: makeGame() });
  const moveAction = { type: "settle_move" } as const;
  assert.deepEqual(buildCampaignActionDispatch(combatCamp, moveAction, 4, "ep-1"), {
    kind: "combat",
    action: moveAction,
    playbackId: 4,
    playbackEpoch: "ep-1",
  });

  const objCamp = makeCampaign({
    object_round: { transaction_id: "obj-tx", round_revision: 3, game: makeGame() } as CampaignView["object_round"],
  });
  assert.deepEqual(buildCampaignActionDispatch(objCamp, moveAction, 5, "ep-2"), {
    kind: "intent",
    intent: {
      type: "object_round_continue",
      transaction_id: "obj-tx",
      round_revision: 3,
      action: moveAction,
      playback_id: 5,
      playback_epoch: "ep-2",
    },
  });

  const castCamp = makeCampaign({
    quiet_cast: { transaction_id: "cast-tx", round_revision: 7, game: makeGame() } as CampaignView["quiet_cast"],
    object_round: { transaction_id: "obj-tx", round_revision: 3, game: makeGame() } as CampaignView["object_round"],
  });
  assert.deepEqual(buildCampaignActionDispatch(castCamp, moveAction, 6, "ep-3"), {
    kind: "intent",
    intent: {
      type: "quiet_cast_continue",
      transaction_id: "cast-tx",
      round_revision: 7,
      action: moveAction,
      playback_id: 6,
      playback_epoch: "ep-3",
    },
  });

  const autoGame = makeGame({ auto_end_turn: true, round_number: 2, active_unit_id: "hero-1", state_revision: 14 });
  assert.equal(autoSkipTurnKey(autoGame, { busyPlayback: false, pending: false }), "inc-1:2:hero-1:14");
  assert.equal(autoSkipTurnKey(autoGame, { busyPlayback: true, pending: false }), null);
  assert.equal(autoSkipTurnKey(autoGame, { busyPlayback: false, pending: true }), null);
  assert.equal(autoSkipTurnKey(autoGame, { busyPlayback: false, pending: false, campaignAcceptDefeat: true }), null);
  assert.equal(autoSkipTurnKey(autoGame, { busyPlayback: false, pending: false, visualQa: true }), null);
  assert.equal(
    autoSkipTurnKey(
      makeGame({ auto_end_turn: true, pending_decision: { id: "d", options: [], allocations: [], pool: [] } as unknown as PendingDecision }),
      { busyPlayback: false, pending: false },
    ),
    null,
  );
}

// 6. Session version & campaign helper invariants
{
  const cursor = { incarnation: "inc-2", revision: 5, retiredIncarnations: new Set(["inc-1"]) };
  assert.equal(isStaleSessionVersion(cursor, "inc-1", 99), true);
  assert.equal(isStaleSessionVersion(cursor, "inc-2", 4), true);
  assert.equal(isStaleSessionVersion(cursor, "inc-2", 5), false);
  assert.equal(isStaleSessionVersion(cursor, "inc-2", 6), false);
  assert.equal(isStaleSessionVersion(cursor, "inc-3", 0), false);
  assert.equal(isStaleSessionVersion(null, "inc-1", 0), false);

  const curState = makeGame({ session_instance: "inc-2", state_revision: 5 });
  assert.equal(shouldAcceptGameState(curState, makeGame({ session_instance: "inc-1", state_revision: 99 }), new Set(["inc-1"])), false);
  assert.equal(shouldAcceptGameState(curState, makeGame({ session_instance: "inc-2", state_revision: 4 })), false);
  assert.equal(shouldAcceptGameState(curState, makeGame({ session_instance: "inc-2", state_revision: 5 })), true);
  assert.equal(shouldAcceptGameState(curState, makeGame({ session_instance: "inc-3", state_revision: 0 })), true);

  assert.equal(campaignHasActiveArena(makeCampaign({ combat: null })), false);
  assert.equal(campaignHasActiveArena(makeCampaign({ combat: makeGame() })), true);
  assert.equal(
    campaignHasActiveArena(makeCampaign({ object_round: { transaction_id: "t", round_revision: 1, game: makeGame() } as CampaignView["object_round"] })),
    true,
  );
  assert.equal(
    campaignHasActiveArena(makeCampaign({ quiet_cast: { transaction_id: "t", round_revision: 1, game: makeGame() } as CampaignView["quiet_cast"] })),
    true,
  );

  const openRoom: RoomMapSelection = { room: "camp-1:loc.bm.harbor", hero: "h1", action: "act1" };
  assert.equal(
    nextRoomMapSelection(openRoom, {
      combat: null,
      view: { mode: "explore" },
      object_round: { transaction_id: "t", round_revision: 1, game: makeGame() } as CampaignView["object_round"],
    }),
    null,
    "Entering object_round must clear stale room-map UI state",
  );
  assert.equal(
    nextRoomMapSelection(openRoom, {
      combat: null,
      view: { mode: "explore" },
      quiet_cast: { transaction_id: "t", round_revision: 1, game: makeGame() } as CampaignView["quiet_cast"],
    }),
    null,
    "Entering quiet_cast must clear stale room-map UI state",
  );

  const campV1 = makeCampaign({ id: "camp-1", revision: 10, state_revision: 5, session_instance: "inc-1" });
  const campStale = makeCampaign({ id: "camp-1", revision: 9, state_revision: 5, session_instance: "inc-1" });
  const campNew = makeCampaign({ id: "camp-1", revision: 11, state_revision: 6, session_instance: "inc-1", combat: makeGame({ state_revision: 6 }) });
  assert.equal(isCampaignResponseStale(campV1, campStale), true);
  assert.equal(isCampaignResponseStale(campV1, campNew), false);

  const rejected = applyCampaignTransition({ campaign: campV1, roomMap: openRoom }, campStale);
  assert.equal(rejected.applied, false);
  assert.equal(rejected.campaign, campV1);
  assert.deepEqual(rejected.roomMap, openRoom);

  const applied = applyCampaignTransition({ campaign: campV1, roomMap: openRoom }, campNew);
  assert.equal(applied.applied, true);
  assert.equal(applied.campaign, campNew);
  assert.equal(applied.roomMap, null);

  const retiredCamp = makeCampaign({ id: "camp-1", revision: 99, state_revision: 99, session_instance: "old-inc", combat: makeGame({ session_instance: "old-inc" }) });
  const rejectedRetired = applyCampaignTransition(
    { campaign: campV1, roomMap: openRoom },
    retiredCamp,
    new Set(["old-inc"]),
  );
  assert.equal(rejectedRetired.applied, false, "Retired incarnation campaign must be rejected");
  assert.equal(rejectedRetired.campaign, campV1);
  assert.deepEqual(rejectedRetired.roomMap, openRoom, "Rejected retired campaign must preserve roomMap");
}

// 9. StartupCredits dismissal and reload-restore guards (TKT-24 Timing A & B regressions)
{
  assert.equal(nextScreenAfterCreditsDismiss("play"), "play", "Already-restored play screen must survive Continue");
  assert.equal(nextScreenAfterCreditsDismiss("create"), "create", "Create draft screen must survive Continue");
  assert.equal(nextScreenAfterCreditsDismiss("party"), "party", "Party draft screen must survive Continue");
  assert.equal(nextScreenAfterCreditsDismiss("menu"), "menu");
  assert.equal(nextScreenAfterCreditsDismiss("load"), "menu");

  // Timing A: restore finishes after Continue left the user on menu (generation unchanged)
  assert.equal(
    shouldCommitReloadRestore({
      cancelled: false,
      restoreGeneration: 0,
      currentRestoreGeneration: 0,
      currentScreen: "menu",
    }),
    true,
  );
  // Timing B: restore completes while screen is already play
  assert.equal(
    shouldCommitReloadRestore({
      cancelled: false,
      restoreGeneration: 0,
      currentRestoreGeneration: 0,
      currentScreen: "play",
    }),
    true,
  );
  // Explicit returnToMenu / enterPlay / enterCampaign bumps generation -> blocked
  assert.equal(
    shouldCommitReloadRestore({
      cancelled: false,
      restoreGeneration: 0,
      currentRestoreGeneration: 1,
      currentScreen: "menu",
    }),
    false,
  );
  // Explicit navigation to a sub-screen (e.g. scenario/load/parties) -> blocked
  assert.equal(
    shouldCommitReloadRestore({
      cancelled: false,
      restoreGeneration: 0,
      currentRestoreGeneration: 0,
      currentScreen: "scenario",
    }),
    false,
  );
  // Cancelled effect -> blocked
  assert.equal(
    shouldCommitReloadRestore({
      cancelled: true,
      restoreGeneration: 0,
      currentRestoreGeneration: 0,
      currentScreen: "menu",
    }),
    false,
  );

  // Navigating to "parties" (and other sub-screens) invalidates reload-restore generation
  for (const sub of ["parties", "load", "create", "scenario", "party", "save"]) {
    assert.equal(
      shouldInvalidateReloadRestoreOnNavigate(sub),
      true,
      `Navigating to ${sub} must invalidate reload-restore generation`,
    );
    assert.equal(
      shouldCommitReloadRestore({
        cancelled: false,
        restoreGeneration: 0,
        currentRestoreGeneration: 0,
        currentScreen: sub,
      }),
      false,
    );
  }
  assert.equal(shouldInvalidateReloadRestoreOnNavigate("menu"), false);
  assert.equal(shouldInvalidateReloadRestoreOnNavigate("play"), false);

  // Verify useSessionRestoration.ts handleStartGame uses navigateScreen("parties")
  const hookSrc = fs.readFileSync(
    path.resolve(process.cwd(), "app/hooks/useSessionRestoration.ts"),
    "utf8",
  );
  assert.match(hookSrc, /navigateScreen\("parties"\)/);
  assert.doesNotMatch(hookSrc, /setScreen\("parties"\)/);
}

console.log("Arena selection, playback envelope, and stale-revision assertions passed");

/**
 * Single authoritative pure selector for the displayed tactical arena across
 * initial load, campaign updates, menu refreshes, resumes, and standalone entry.
 *
 * Pure read-only projection over backend-supplied `CampaignView` and `GameState`:
 * never invents reachability, occupancy, turns, decisions, or playback state.
 */

import { isCampaignResponseStale, type CampaignIntent, type CampaignView } from "./campaign";
import type { GameAction, GameState, Playback } from "./types";
import { activePlayback } from "./types";

export type ArenaSelectionTrigger =
  | "initial_load"
  | "campaign_update"
  | "refresh"
  | "resume"
  | "standalone_enter"
  | "debug_init";

export type ArenaSourceKind =
  | "quiet_cast"
  | "object_round"
  | "campaign_combat"
  | "standalone"
  | "none";

export interface DisplayedArenaInput {
  trigger: ArenaSelectionTrigger;
  campaign: CampaignView | null;
  standaloneGame?: GameState | null;
  /**
   * When true and no campaign is active, only display `standaloneGame` if it
   * carries a non-empty `scenario_id`. Defaults to `true` for `initial_load`,
   * `refresh`, and `resume`, and `false` for `standalone_enter` / `debug_init`.
   */
  requireStandaloneScenario?: boolean;
}

export interface DisplayedArenaSelection {
  source: ArenaSourceKind;
  game: GameState | null;
  campaign: CampaignView | null;
  trigger: ArenaSelectionTrigger;
  playback: Playback | null;
  playbackKey: string | null;
  /** True when a campaign has a quiet-room surface and no active combat/cast/object arena. */
  isQuietRoomCandidate: boolean;
  /** True when the displayed game holds an unresolved backend `pending_decision`. */
  hasPendingDecision: boolean;
  /** True when the displayed game is a non-explore tactical arena view. */
  showArena: boolean;
  /** True when an active campaign renders the hub/HUD instead of an arena. */
  showCampaignHud: boolean;
}

export interface SessionVersionCursor {
  incarnation: string;
  revision: number;
  retiredIncarnations?: ReadonlySet<string>;
}

export interface PlaybackAckEnvelope {
  actionType: "settle_move" | "settle_combat" | "cancel_move" | "flight_cancel";
  playbackId: number;
  playbackEpoch: string | null;
  key: string;
}

export type CampaignActionDispatch =
  | { kind: "intent"; intent: CampaignIntent }
  | {
      kind: "combat";
      action: GameAction;
      playbackId?: number | null;
      playbackEpoch?: string | null;
    };

/**
 * Stable composite key for deduplicating settle/cancel playback acknowledgments
 * within a single backend `playback_epoch`.
 */
export function playbackEnvelopeKey(game: GameState | null): string | null {
  const playback = activePlayback(game);
  if (!playback) return null;
  return `${game?.playback_epoch ?? ""}:${playback.kind}:${playback.id}`;
}

/**
 * Derive the single displayed tactical arena from backend state.
 *
 * Precedence is identical across `initial_load`, `campaign_update`, `refresh`,
 * and `resume`:
 *   1. Active campaign `quiet_cast.game`
 *   2. Active campaign `object_round.game`
 *   3. Active campaign `combat`
 *   4. Otherwise `null` when a campaign is active (never falls back to
 *      `quiet_movement.game` or a stale standalone arena)
 *   5. Standalone `GameState` when no campaign is active (requiring a non-empty
 *      `scenario_id` on restore/refresh/resume unless explicitly overridden)
 */
export function resolveDisplayedArena(input: DisplayedArenaInput): DisplayedArenaSelection {
  const { trigger, campaign } = input;
  const standaloneGame = input.standaloneGame ?? null;

  let source: ArenaSourceKind = "none";
  let game: GameState | null = null;

  if (campaign) {
    if (campaign.quiet_cast?.game) {
      source = "quiet_cast";
      game = campaign.quiet_cast.game;
    } else if (campaign.object_round?.game) {
      source = "object_round";
      game = campaign.object_round.game;
    } else if (campaign.combat) {
      source = "campaign_combat";
      game = campaign.combat;
    }
  } else if (standaloneGame) {
    const requireScenario =
      input.requireStandaloneScenario ??
      (trigger !== "standalone_enter" && trigger !== "debug_init");
    if (!requireScenario || Boolean(standaloneGame.scenario_id)) {
      source = "standalone";
      game = standaloneGame;
    }
  }

  const playback = activePlayback(game);
  const playbackKey = playbackEnvelopeKey(game);
  const isQuietRoomCandidate =
    Boolean(campaign) &&
    source === "none" &&
    Boolean(
      campaign?.quiet_movement?.pending ||
        campaign?.room_map_available ||
        campaign?.quiet_movement,
    );

  return {
    source,
    game,
    campaign,
    trigger,
    playback,
    playbackKey,
    isQuietRoomCandidate,
    hasPendingDecision: Boolean(game?.pending_decision),
    showArena: Boolean(game) && game?.mode !== "explore",
    showCampaignHud: Boolean(campaign) && source === "none",
  };
}

/** Convenience accessor returning just the displayed `GameState | null`. */
export function selectDisplayedGame(
  campaign: CampaignView | null,
  standaloneGame: GameState | null = null,
  trigger: ArenaSelectionTrigger = "campaign_update",
): GameState | null {
  return resolveDisplayedArena({ trigger, campaign, standaloneGame }).game;
}

/**
 * Determine whether an incoming response header `(nextIncarnation, nextRevision)`
 * is stale relative to the current observed cursor.
 */
export function isStaleSessionVersion(
  cursor: SessionVersionCursor | null,
  nextIncarnation: string,
  nextRevision: number,
): boolean {
  if (!cursor) return false;
  if (nextIncarnation && cursor.retiredIncarnations?.has(nextIncarnation)) {
    return true;
  }
  if (cursor.incarnation === nextIncarnation && Number.isFinite(nextRevision)) {
    return nextRevision < cursor.revision;
  }
  return false;
}

/**
 * Guard standalone `GameState` updates against retired backend incarnations or
 * older `state_revision` numbers within the same incarnation.
 */
export function shouldAcceptGameState(
  current: GameState | null,
  next: GameState | null,
  retiredSessions?: ReadonlySet<string>,
): boolean {
  if (!next) return false;
  if (next.session_instance && retiredSessions?.has(next.session_instance)) {
    return false;
  }
  if (!current) return true;
  if (
    current.session_instance &&
    next.session_instance &&
    current.session_instance === next.session_instance
  ) {
    const currentRev = current.state_revision ?? -1;
    const nextRev = next.state_revision ?? 0;
    if (nextRev < currentRev) return false;
  }
  return true;
}

/**
 * Build the authoritative playback ack envelope from the displayed state,
 * or `null` when no matching playback is active.
 */
export function buildPlaybackAckEnvelope(
  game: GameState | null,
  actionType: PlaybackAckEnvelope["actionType"],
): PlaybackAckEnvelope | null {
  const playback = activePlayback(game);
  if (!playback) return null;
  if ((actionType === "cancel_move" || actionType === "flight_cancel") && playback.kind !== "move") {
    return null;
  }
  if (actionType === "settle_combat" && playback.kind !== "combat") {
    return null;
  }
  if (actionType === "settle_move" && playback.kind !== "move") {
    return null;
  }
  const key = playbackEnvelopeKey(game);
  if (!key) return null;
  return {
    actionType,
    playbackId: playback.id,
    playbackEpoch: game?.playback_epoch ?? null,
    key,
  };
}

/**
 * Reject duplicate, ignored, in-flight, or mismatched-epoch playback acks so a
 * delayed acknowledgment can never settle another segment or arena.
 */
export function shouldAcceptPlaybackAck(
  displayedGame: GameState | null,
  envelope: PlaybackAckEnvelope | null,
  ignoredKey: string | null,
  settlingKey: string | null,
): boolean {
  if (!displayedGame || !envelope) return false;
  const activeKey = playbackEnvelopeKey(displayedGame);
  if (!activeKey || activeKey !== envelope.key) return false;
  // Block duplicate settle OR duplicate cancel_move / flight_cancel acks once ignored or in-flight.
  if (ignoredKey === envelope.key || settlingKey === envelope.key) return false;
  const playback = activePlayback(displayedGame);
  if (!playback) return false;
  if (playback.id !== envelope.playbackId) return false;
  const activeEpoch = displayedGame.playback_epoch ?? null;
  if (activeEpoch !== envelope.playbackEpoch) return false;
  return true;
}

/**
 * True when an active move playback belongs to a unit that is absent or
 * concealed on the grid (no billboard will fire completion, so settle promptly).
 */
export function isHiddenMovePlayback(game: GameState | null): boolean {
  const playback = activePlayback(game);
  if (playback?.kind !== "move" || !game) return false;
  return !game.units.some((unit) => unit.id === playback.unit_id && !unit.concealed);
}

/**
 * Decide whether a campaign action routes to `quiet_cast_continue`,
 * `object_round_continue`, or `POST /campaigns/{id}/combat`, preserving
 * `playback_id` and `playback_epoch` on the wire envelope.
 */
export function buildCampaignActionDispatch(
  campaign: CampaignView,
  action: GameAction,
  expectedPlaybackId?: number | null,
  expectedPlaybackEpoch?: string | null,
): CampaignActionDispatch {
  if (campaign.quiet_cast) {
    return {
      kind: "intent",
      intent: {
        type: "quiet_cast_continue",
        transaction_id: campaign.quiet_cast.transaction_id,
        round_revision: campaign.quiet_cast.round_revision,
        action,
        playback_id: expectedPlaybackId,
        playback_epoch: expectedPlaybackEpoch,
      },
    };
  }
  if (campaign.object_round) {
    return {
      kind: "intent",
      intent: {
        type: "object_round_continue",
        transaction_id: campaign.object_round.transaction_id,
        round_revision: campaign.object_round.round_revision,
        action,
        playback_id: expectedPlaybackId,
        playback_epoch: expectedPlaybackEpoch,
      },
    };
  }
  return {
    kind: "combat",
    action,
    playbackId: expectedPlaybackId,
    playbackEpoch: expectedPlaybackEpoch,
  };
}

/**
 * Compute the deduplication key for auto-advancing an unconscious (0 HP) hero turn,
 * or `null` when auto-end-turn is blocked by playback, pending decisions, defeat, or QA mode.
 */
export function autoSkipTurnKey(
  game: GameState | null,
  options: {
    busyPlayback: boolean;
    pending: boolean;
    campaignAcceptDefeat?: boolean;
    visualQa?: boolean;
  },
): string | null {
  if (
    !game?.auto_end_turn ||
    options.busyPlayback ||
    options.pending ||
    game.mode === "explore" ||
    game.pending_decision ||
    game.accept_defeat ||
    options.campaignAcceptDefeat ||
    options.visualQa
  ) {
    return null;
  }
  return `${game.session_instance ?? ""}:${game.round_number ?? 0}:${game.active_unit_id ?? ""}:${game.state_revision ?? 0}`;
}

/**
 * True when the displayed arena exposes an unresolved backend `pending_decision`.
 */
export function hasPendingDecision(
  campaign: CampaignView | null,
  standaloneGame: GameState | null = null,
): boolean {
  return resolveDisplayedArena({
    trigger: "campaign_update",
    campaign,
    standaloneGame,
  }).hasPendingDecision;
}

/**
 * Preserve an existing `pending_decision` snapshot if an out-of-order stale
 * response is ignored; otherwise return the authoritative next arena selection.
 */
export function selectNextArenaPreservingDecision(
  current: DisplayedArenaSelection,
  incoming: DisplayedArenaInput,
  retiredSessions?: ReadonlySet<string>,
): DisplayedArenaSelection {
  if (incoming.campaign && current.campaign) {
    if (isCampaignResponseStale(current.campaign, incoming.campaign, retiredSessions)) {
      return current;
    }
  } else if (incoming.campaign && !current.campaign) {
    const nextInst = incoming.campaign.session_instance;
    if (nextInst && retiredSessions?.has(nextInst)) {
      return current;
    }
  } else if (!incoming.campaign && current.campaign) {
    const nextInst = incoming.standaloneGame?.session_instance;
    if (nextInst && retiredSessions?.has(nextInst)) {
      return current;
    }
  } else if (!incoming.campaign && !current.campaign && incoming.standaloneGame && current.game) {
    if (!shouldAcceptGameState(current.game, incoming.standaloneGame, retiredSessions)) {
      return current;
    }
  }
  return resolveDisplayedArena(incoming);
}

/**
 * Determine which screen stays visible when StartupCredits is dismissed.
 * Preserves in-progress setup (`create`/`party`) and an already-restored
 * active play session (`play`) instead of kicking the player back to `menu`.
 */
export function nextScreenAfterCreditsDismiss<S extends string>(current: S): S | "menu" {
  if (current === "create" || current === "party" || current === "play") {
    return current;
  }
  return "menu";
}

/**
 * True when navigating to `target` should invalidate any in-flight background
 * tab-reload session restoration (every sub-screen such as `parties`, `load`,
 * `create`, `scenario`, `party`, and `save`, while leaving `menu` / `play`
 * eligible to finish restoration).
 */
export function shouldInvalidateReloadRestoreOnNavigate(target: string): boolean {
  return target !== "menu" && target !== "play";
}

/**
 * Guard background tab-reload session restoration against explicit user
 * navigation (e.g. `returnToMenu`, `enterPlay`, or opening a menu sub-screen),
 * while allowing StartupCredits dismissal to complete restoration cleanly.
 */
export function shouldCommitReloadRestore(args: {
  cancelled: boolean;
  restoreGeneration: number;
  currentRestoreGeneration: number;
  currentScreen: string;
}): boolean {
  if (args.cancelled) return false;
  if (args.restoreGeneration !== args.currentRestoreGeneration) return false;
  return args.currentScreen === "menu" || args.currentScreen === "play";
}

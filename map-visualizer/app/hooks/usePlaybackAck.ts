"use client";

import { useCallback, useEffect, useRef, type RefObject } from "react";
import {
  autoSkipTurnKey,
  buildPlaybackAckEnvelope,
  isHiddenMovePlayback,
  playbackEnvelopeKey,
  shouldAcceptPlaybackAck,
} from "@/lib/arena-selection";
import { getReducedMotionSetting, isVisualQA } from "@/lib/visualClock";
import { activePlayback, type GameAction, type GameState, type MoveStop, type Playback } from "@/lib/types";

export interface UsePlaybackAckOptions {
  state: GameState | null;
  pending: boolean;
  campaignAcceptDefeat?: boolean;
  selectedName?: string | null;
  runAction: (
    action: GameAction,
    expectedPlaybackId?: number | null,
    expectedPlaybackEpoch?: string | null,
  ) => void;
}

export interface PlaybackAckControls {
  playback: Playback | null;
  playbackKey: string | null;
  moving: boolean;
  fighting: boolean;
  busyPlayback: boolean;
  canCancel: boolean;
  cancelStopRef: RefObject<MoveStop | null>;
  autoSkipKey: string | null;
  autoEndTurnNotice: string | null;
  markAutoSkipped: (key: string | null) => void;
  resetGuards: () => void;
  handlePlaybackComplete: () => void;
  handleCancelMove: () => void;
}

/**
 * Playback acknowledgment lifecycle enforcing `playback_id` + `playback_epoch`
 * deduplication, hidden-actor immediate settlement, move cancellation, and
 * unconscious-hero auto-end-turn timing.
 */
export function usePlaybackAck(options: UsePlaybackAckOptions): PlaybackAckControls {
  const { state, pending, campaignAcceptDefeat, selectedName, runAction } = options;

  const cancelStopRef = useRef<MoveStop | null>(null);
  const ignoreCompleteRef = useRef<string | null>(null);
  const settlingRef = useRef<string | null>(null);
  const autoSkippedKeyRef = useRef<string | null>(null);

  const playback = activePlayback(state);
  const playbackKey = playbackEnvelopeKey(state);
  const moving = playback?.kind === "move";
  const fighting = playback?.kind === "combat";
  const busyPlayback = moving || fighting;
  const canCancel = playback?.kind === "move" && playback.cancellable;

  const resetGuards = useCallback(() => {
    ignoreCompleteRef.current = null;
    settlingRef.current = null;
  }, []);

  const markAutoSkipped = useCallback((key: string | null) => {
    if (key) autoSkippedKeyRef.current = key;
  }, []);

  const handlePlaybackComplete = useCallback(() => {
    const actionType = playback?.kind === "combat" ? "settle_combat" : "settle_move";
    const envelope = buildPlaybackAckEnvelope(state, actionType);
    if (
      !shouldAcceptPlaybackAck(
        state,
        envelope,
        ignoreCompleteRef.current,
        settlingRef.current,
      ) ||
      !envelope
    ) {
      return;
    }
    settlingRef.current = envelope.key;
    if (envelope.actionType === "settle_combat") {
      runAction({ type: "settle_combat" }, envelope.playbackId, envelope.playbackEpoch);
      return;
    }
    runAction({ type: "settle_move" }, envelope.playbackId, envelope.playbackEpoch);
  }, [playback?.kind, state, runAction]);

  // Hidden/concealed actors have no billboard to emit animation completion.
  useEffect(() => {
    if (isHiddenMovePlayback(state)) {
      handlePlaybackComplete();
    }
  }, [state, handlePlaybackComplete]);

  const handleCancelMove = useCallback(() => {
    if (playback?.kind !== "move" || !playback.cancellable) return;
    const stop =
      cancelStopRef.current?.playback_id === playback.id
        ? cancelStopRef.current
        : { ...playback.path[0], height_feet: playback.altitudes_feet?.[0] };
    if (!stop) return;
    const actionType =
      playback.height_cancel_required && typeof stop.height_feet === "number"
        ? "flight_cancel"
        : "cancel_move";
    const envelope = buildPlaybackAckEnvelope(state, actionType);
    if (
      !shouldAcceptPlaybackAck(
        state,
        envelope,
        ignoreCompleteRef.current,
        settlingRef.current,
      ) ||
      !envelope
    ) {
      return;
    }
    ignoreCompleteRef.current = envelope.key;
    settlingRef.current = envelope.key;
    if (actionType === "flight_cancel" && typeof stop.height_feet === "number") {
      runAction(
        {
          type: "flight_cancel",
          stop: { x: stop.x, y: stop.y, height_feet: stop.height_feet },
        },
        envelope.playbackId,
        envelope.playbackEpoch,
      );
      return;
    }
    runAction(
      { type: "cancel_move", stop: { x: stop.x, y: stop.y } },
      envelope.playbackId,
      envelope.playbackEpoch,
    );
  }, [playback, state, runAction]);

  const autoSkipKey = autoSkipTurnKey(state, {
    busyPlayback,
    pending,
    campaignAcceptDefeat,
    visualQa: isVisualQA(),
  });

  useEffect(() => {
    if (!autoSkipKey || autoSkippedKeyRef.current === autoSkipKey) return;
    const delayMs = getReducedMotionSetting() ? 650 : 1200;
    const timer = window.setTimeout(() => {
      if (autoSkippedKeyRef.current === autoSkipKey) return;
      autoSkippedKeyRef.current = autoSkipKey;
      runAction({ type: "end_turn" });
    }, delayMs);
    return () => {
      window.clearTimeout(timer);
    };
  }, [autoSkipKey, runAction]);

  const autoEndTurnNotice = autoSkipKey
    ? state?.death_save_callout?.text || `${selectedName ?? "Hero"} is unconscious at 0 HP.`
    : null;

  return {
    playback,
    playbackKey,
    moving,
    fighting,
    busyPlayback,
    canCancel,
    cancelStopRef,
    autoSkipKey,
    autoEndTurnNotice,
    markAutoSkipped,
    resetGuards,
    handlePlaybackComplete,
    handleCancelMove,
  };
}

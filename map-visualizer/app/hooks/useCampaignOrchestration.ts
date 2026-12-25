"use client";

import { useCallback, useEffect, useRef, useState } from "react";
import {
  fetchActiveCampaign,
  fetchGameState,
  sendAction,
  sendCampaignCombat,
  sendCampaignIntent,
} from "@/lib/api";
import {
  buildCampaignActionDispatch,
  resolveDisplayedArena,
  selectNextArenaPreservingDecision,
  type DisplayedArenaSelection,
} from "@/lib/arena-selection";
import {
  applyCampaignTransition,
  type CampaignIntent,
  type CampaignView,
  type RoomMapSelection,
} from "@/lib/campaign";
import type { GameAction, GameState } from "@/lib/types";

export interface UseCampaignOrchestrationOptions {
  /** Called on action failure so playback acknowledgment guards can reset cleanly. */
  onActionError?: () => void;
  /** Called when entering standalone play or a campaign so menu refresh counters advance. */
  onEnterPlay?: () => void;
}

export interface CampaignOrchestration {
  arena: DisplayedArenaSelection;
  campaign: CampaignView | null;
  state: GameState | null;
  roomMap: RoomMapSelection | null;
  setRoomMap: (next: RoomMapSelection | null) => void;
  error: string | null;
  setError: (next: string | null) => void;
  pending: boolean;
  levelNotice: string | null;
  setLevelNotice: (next: string | null) => void;
  advancingId: string | null;
  setAdvancingId: (next: string | null) => void;
  conceding: boolean;
  setConceding: (next: boolean) => void;
  applyCampaign: (next: CampaignView) => boolean;
  applyRestoreSnapshot: (
    expedition: CampaignView | null,
    standaloneGame: GameState | null,
  ) => DisplayedArenaSelection;
  applyRefreshSnapshot: (
    currentCampaign: CampaignView | null,
    currentGame: GameState | null,
  ) => DisplayedArenaSelection;
  applyDebugInit: (next: GameState) => DisplayedArenaSelection;
  enterPlay: (next: GameState) => void;
  enterCampaign: (next: CampaignView) => void;
  runAction: (
    action: GameAction,
    expectedPlaybackId?: number | null,
    expectedPlaybackEpoch?: string | null,
  ) => void;
  runCampaignIntent: (intent: CampaignIntent) => void;
}

const EMPTY_ARENA: DisplayedArenaSelection = resolveDisplayedArena({
  trigger: "initial_load",
  campaign: null,
  standaloneGame: null,
});

function incarnationOf(selection: DisplayedArenaSelection): string | null | undefined {
  return selection.campaign?.session_instance ?? selection.game?.session_instance;
}

function recordRetiredSession(
  retired: Set<string>,
  previousIncarnation: string | null | undefined,
  nextIncarnation: string | null | undefined,
): void {
  if (previousIncarnation && nextIncarnation && previousIncarnation !== nextIncarnation) {
    retired.add(previousIncarnation);
  }
}

/**
 * Campaign response handling, stale-revision protection, single displayed-arena
 * selection, and action/intent dispatch preserving `SessionTransport`'s queue.
 */
export function useCampaignOrchestration(
  options: UseCampaignOrchestrationOptions = {},
): CampaignOrchestration {
  const [arena, setArena] = useState<DisplayedArenaSelection>(EMPTY_ARENA);
  const [roomMap, setRoomMap] = useState<RoomMapSelection | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [levelNotice, setLevelNotice] = useState<string | null>(null);
  const [advancingId, setAdvancingId] = useState<string | null>(null);
  const [conceding, setConceding] = useState(false);
  // Requests in flight. Not useTransition: its pending flag clears in a later,
  // low-priority render, so the map showed the result but still dropped keys.
  // Each request ends in the same render that displays its result.
  const [requests, setRequests] = useState(0);
  const pending = requests > 0;

  const retiredSessionsRef = useRef<Set<string>>(new Set());
  const arenaRef = useRef<DisplayedArenaSelection>(EMPTY_ARENA);
  // Monotonic epoch incremented on mode transitions (campaign <-> standalone, enter, debug init)
  // so late in-flight responses from the previous mode cannot overwrite the newly active arena.
  const modeEpochRef = useRef(0);
  const onActionErrorRef = useRef(options.onActionError);
  const onEnterPlayRef = useRef(options.onEnterPlay);

  useEffect(() => {
    onActionErrorRef.current = options.onActionError;
  }, [options.onActionError]);

  useEffect(() => {
    onEnterPlayRef.current = options.onEnterPlay;
  }, [options.onEnterPlay]);

  /**
   * Synchronously evaluate and commit an arena transition outside React state
   * updaters so `arenaRef.current` and `retiredSessionsRef.current` remain
   * consistent and React state updaters stay pure under Strict Mode.
   */
  const commitSelectedArena = useCallback(
    (
      next: DisplayedArenaSelection,
      previous: DisplayedArenaSelection,
      options?: { bumpEpochOnModeChange?: boolean },
    ): DisplayedArenaSelection => {
      if (next === previous) {
        return previous;
      }
      recordRetiredSession(
        retiredSessionsRef.current,
        incarnationOf(previous),
        incarnationOf(next),
      );
      if (
        options?.bumpEpochOnModeChange &&
        (Boolean(previous.campaign) !== Boolean(next.campaign) ||
          previous.campaign?.id !== next.campaign?.id)
      ) {
        modeEpochRef.current += 1;
      }
      arenaRef.current = next;
      setArena(next);
      return next;
    },
    [],
  );

  const applyCampaign = useCallback(
    (next: CampaignView): boolean => {
      const prev = arenaRef.current;
      const check = applyCampaignTransition(
        { campaign: prev.campaign, roomMap: null },
        next,
        retiredSessionsRef.current,
      );
      if (!check.applied || !check.campaign) {
        return false;
      }
      const nextArena = resolveDisplayedArena({
        trigger: "campaign_update",
        campaign: check.campaign,
      });
      commitSelectedArena(nextArena, prev);
      setRoomMap((current) =>
        applyCampaignTransition(
          { campaign: prev.campaign, roomMap: current },
          next,
          retiredSessionsRef.current,
        ).roomMap,
      );
      return true;
    },
    [commitSelectedArena],
  );

  const applyRestoreSnapshot = useCallback(
    (expedition: CampaignView | null, standaloneGame: GameState | null): DisplayedArenaSelection => {
      const prev = arenaRef.current;
      const chosen = selectNextArenaPreservingDecision(
        prev,
        { trigger: "initial_load", campaign: expedition, standaloneGame },
        retiredSessionsRef.current,
      );
      if (chosen !== prev) {
        commitSelectedArena(chosen, prev, { bumpEpochOnModeChange: true });
      }
      if (expedition) {
        setRoomMap((current) =>
          applyCampaignTransition(
            { campaign: prev.campaign, roomMap: current },
            expedition,
            retiredSessionsRef.current,
          ).roomMap,
        );
      }
      return chosen;
    },
    [commitSelectedArena],
  );

  const applyRefreshSnapshot = useCallback(
    (currentCampaign: CampaignView | null, currentGame: GameState | null): DisplayedArenaSelection => {
      const prev = arenaRef.current;
      // Always route refreshes (including standalone!) through the staleness &
      // pending-decision guard so a stale refresh cannot regress revision or drop decisions.
      const chosen = selectNextArenaPreservingDecision(
        prev,
        { trigger: "refresh", campaign: currentCampaign, standaloneGame: currentGame },
        retiredSessionsRef.current,
      );
      if (chosen !== prev) {
        commitSelectedArena(chosen, prev, { bumpEpochOnModeChange: true });
      }
      if (currentCampaign) {
        setRoomMap((current) =>
          applyCampaignTransition(
            { campaign: prev.campaign, roomMap: current },
            currentCampaign,
            retiredSessionsRef.current,
          ).roomMap,
        );
      } else if (chosen !== prev && !chosen.campaign) {
        setRoomMap(null);
      }
      return chosen;
    },
    [commitSelectedArena],
  );

  const applyDebugInit = useCallback(
    (next: GameState): DisplayedArenaSelection => {
      const prev = arenaRef.current;
      const selection = resolveDisplayedArena({
        trigger: "debug_init",
        campaign: null,
        standaloneGame: next,
      });
      modeEpochRef.current += 1;
      commitSelectedArena(selection, prev);
      setRoomMap(null);
      setError(null);
      return selection;
    },
    [commitSelectedArena],
  );

  const enterPlay = useCallback(
    (next: GameState) => {
      onEnterPlayRef.current?.();
      modeEpochRef.current += 1;
      const prev = arenaRef.current;
      const selection = resolveDisplayedArena({
        trigger: "standalone_enter",
        campaign: null,
        standaloneGame: next,
      });
      commitSelectedArena(selection, prev);
      setConceding(false);
      setLevelNotice(null);
      setRoomMap(null);
      setError(null);
    },
    [commitSelectedArena],
  );

  const enterCampaign = useCallback(
    (next: CampaignView) => {
      onEnterPlayRef.current?.();
      modeEpochRef.current += 1;
      const prev = arenaRef.current;
      const selection = resolveDisplayedArena({
        trigger: "resume",
        campaign: next,
      });
      commitSelectedArena(selection, prev);
      setConceding(false);
      setRoomMap((current) =>
        applyCampaignTransition(
          { campaign: prev.campaign, roomMap: current },
          next,
          retiredSessionsRef.current,
        ).roomMap,
      );
      setError(null);
    },
    [commitSelectedArena],
  );

  const campaign = arena.campaign;

  const runAction = useCallback(
    (
      action: GameAction,
      expectedPlaybackId?: number | null,
      expectedPlaybackEpoch?: string | null,
    ) => {
      const startEpoch = modeEpochRef.current;
      const activeCampaign = arenaRef.current.campaign;
      setRequests((count) => count + 1);
      void (async () => {
        try {
          if (activeCampaign) {
            const dispatch = buildCampaignActionDispatch(
              activeCampaign,
              action,
              expectedPlaybackId,
              expectedPlaybackEpoch,
            );
            const updated =
              dispatch.kind === "intent"
                ? await sendCampaignIntent(activeCampaign, dispatch.intent)
                : await sendCampaignCombat(
                    activeCampaign,
                    dispatch.action,
                    dispatch.playbackId,
                    dispatch.playbackEpoch,
                  );
            if (modeEpochRef.current !== startEpoch) return;
            applyCampaign(updated);
            setError(null);
            return;
          }
          const next = await sendAction(action, expectedPlaybackId, expectedPlaybackEpoch);
          if (modeEpochRef.current !== startEpoch) return;
          const prev = arenaRef.current;
          const chosen = selectNextArenaPreservingDecision(
            prev,
            {
              trigger: "campaign_update",
              campaign: null,
              standaloneGame: next,
              requireStandaloneScenario: false,
            },
            retiredSessionsRef.current,
          );
          if (chosen !== prev) {
            commitSelectedArena(chosen, prev);
          }
          setError(null);
          if (action.type === "level_up") {
            setAdvancingId(null);
            const hero = next.advancement?.find((item) => item.unit_id === action.unit_id);
            setLevelNotice(`${hero?.name ?? "Character"}: level ${action.target_level} choices applied.`);
          }
        } catch (err) {
          if (modeEpochRef.current !== startEpoch) return;
          onActionErrorRef.current?.();
          setError(err instanceof Error ? err.message : "Action failed");
          try {
            if (activeCampaign) {
              const current = await fetchActiveCampaign();
              if (modeEpochRef.current !== startEpoch) return;
              if (current) applyCampaign(current);
            } else {
              const recovered = await fetchGameState();
              if (modeEpochRef.current !== startEpoch) return;
              const prev = arenaRef.current;
              const chosen = selectNextArenaPreservingDecision(
                prev,
                {
                  trigger: "refresh",
                  campaign: null,
                  standaloneGame: recovered,
                  requireStandaloneScenario: false,
                },
                retiredSessionsRef.current,
              );
              if (chosen !== prev) {
                commitSelectedArena(chosen, prev);
              }
            }
          } catch {
            /* Preserve the actionable original error. */
          }
        } finally {
          setRequests((count) => count - 1);
        }
      })();
    },
    [applyCampaign, commitSelectedArena],
  );

  const runCampaignIntent = useCallback(
    (intent: CampaignIntent) => {
      const activeCampaign = arenaRef.current.campaign;
      if (!activeCampaign) return;
      const startEpoch = modeEpochRef.current;
      setRequests((count) => count + 1);
      void (async () => {
        try {
          const updated = await sendCampaignIntent(activeCampaign, intent);
          if (modeEpochRef.current !== startEpoch) return;
          applyCampaign(updated);
          setError(null);
        } catch (err) {
          if (modeEpochRef.current !== startEpoch) return;
          setError(err instanceof Error ? err.message : "Could not complete that action.");
          try {
            const current = await fetchActiveCampaign();
            if (modeEpochRef.current !== startEpoch) return;
            if (current) applyCampaign(current);
          } catch {
            /* Keep original error. */
          }
        } finally {
          setRequests((count) => count - 1);
        }
      })();
    },
    [applyCampaign],
  );

  return {
    arena,
    campaign,
    state: arena.game,
    roomMap,
    setRoomMap,
    error,
    setError,
    pending,
    levelNotice,
    setLevelNotice,
    advancingId,
    setAdvancingId,
    conceding,
    setConceding,
    applyCampaign,
    applyRestoreSnapshot,
    applyRefreshSnapshot,
    applyDebugInit,
    enterPlay,
    enterCampaign,
    runAction,
    runCampaignIntent,
  };
}

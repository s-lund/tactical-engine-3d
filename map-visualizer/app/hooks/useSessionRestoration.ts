"use client";

import { startTransition as restoreTransition, useCallback, useEffect, useRef, useState } from "react";
import {
  createCampaign,
  createParty,
  fetchActiveCampaign,
  fetchCampaignManualSaves,
  fetchCampaigns,
  fetchCharacters,
  fetchGameState,
  fetchParties,
  fetchSaves,
  fetchScenarios,
  importPartySave,
  initGame,
  loadCampaignManualSave,
  loadSave,
  previewCampaignHandover,
  renameParty,
  resumeCampaign,
  setLiveCombatAutosave,
  saveCampaignGame,
  startGame,
  startPartyAdventure,
  writeSave,
} from "@/lib/api";
import {
  nextScreenAfterCreditsDismiss,
  shouldCommitReloadRestore,
  shouldInvalidateReloadRestoreOnNavigate,
  type DisplayedArenaSelection,
} from "@/lib/arena-selection";
import type { CampaignManualSave, CampaignSummary, CampaignView } from "@/lib/campaign";
import type { CharacterRecord, SaveSummary, SavedParty, ScenarioView } from "@/lib/frame";
import type { HandoverPreview, ResumeRequest } from "@/lib/generated-api";
import type { CampaignSaveProblem } from "@/components/CampaignSaves";
import type { GameState } from "@/lib/types";

export type FrameScreen =
  | "save"
  | "menu"
  | "load"
  | "create"
  | "scenario"
  | "party"
  | "parties"
  | "play";

export interface UseSessionRestorationOptions {
  search: string;
  query: string;
  debugBoot: boolean;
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
  setError: (next: string | null) => void;
  setLevelNotice: (next: string | null) => void;
  setConceding: (next: boolean) => void;
  onResetInspection?: () => void;
}

export interface SessionRestoration {
  screen: FrameScreen;
  setScreen: (next: FrameScreen | ((current: FrameScreen) => FrameScreen)) => void;
  createReturn: FrameScreen;
  setCreateReturn: (next: FrameScreen) => void;
  booting: boolean;
  setupRestored: boolean;
  creditsDismissedForSearch: string | null;
  dismissStartupCredits: () => void;
  saves: SaveSummary[];
  scenarios: ScenarioView[];
  characters: CharacterRecord[];
  setCharacters: (next: CharacterRecord[] | ((current: CharacterRecord[]) => CharacterRecord[])) => void;
  partyIds: string[];
  setPartyIds: (next: string[] | ((current: string[]) => string[])) => void;
  parties: SavedParty[];
  partyName: string;
  setPartyName: (next: string) => void;
  scenarioId: string | null;
  setScenarioId: (next: string | null) => void;
  campaignSaves: CampaignSummary[];
  manualSaves: CampaignManualSave[];
  frameError: string | null;
  setFrameError: (next: string | null) => void;
  frameBusy: boolean;
  saveBusy: boolean;
  saveNotice: string | null;
  setSaveNotice: (next: string | null) => void;
  resetPartyDraft: () => void;
  invalidateMenuRefresh: () => void;
  refreshMenu: () => Promise<void>;
  returnToMenu: () => void;
  handleCampaignLoad: (id: string, request: ResumeRequest) => Promise<void>;
  handleLiveCombatAutosave: (id: string, enabled: boolean) => Promise<void>;
  campaignPendingId: string | null;
  campaignProblem: CampaignSaveProblem | null;
  clearCampaignProblem: () => void;
  handleLoadSave: (saveId: string) => Promise<void>;
  handleStartGame: () => Promise<void>;
  handleSaveGame: () => Promise<void>;
  handleSaveCampaignGame: (campaign: CampaignView, name: string) => Promise<boolean>;
  handleLoadManualSave: (saveId: string, recovery?: "default" | "precombat") => Promise<void>;
  handleDepartParty: (party: SavedParty, scenario: string) => Promise<void>;
  handoverParty: SavedParty | null;
  handoverPreview: HandoverPreview | null;
  handoverWandBearer: string | null;
  handoverBusy: boolean;
  handoverError: string | null;
  selectHandoverWandBearer: (heroId: string) => Promise<void>;
  confirmHandover: () => Promise<void>;
  cancelHandover: () => void;
  handleRenameParty: (party: SavedParty, name: string) => Promise<void>;
  handleContinueFromMenu: (campaign: CampaignView | null, state: GameState | null) => void;
  toggleParty: (characterId: string) => void;
}

/**
 * Menu/setup persistence, active session restoration on tab reload, debug boot
 * initialization, save/load flows, and generation-guarded menu refreshes.
 */
export function useSessionRestoration(
  options: UseSessionRestorationOptions,
): SessionRestoration {
  const {
    search,
    query,
    debugBoot,
    applyRestoreSnapshot,
    applyRefreshSnapshot,
    applyDebugInit,
    enterPlay,
    enterCampaign,
    setError,
    setLevelNotice,
    setConceding,
    onResetInspection,
  } = options;

  const [booting, setBooting] = useState(debugBoot);
  const [creditsDismissedForSearch, setCreditsDismissedForSearch] = useState<string | null>(null);
  const [screen, setScreen] = useState<FrameScreen>(debugBoot ? "play" : "menu");
  const [createReturn, setCreateReturn] = useState<FrameScreen>("menu");
  const [saves, setSaves] = useState<SaveSummary[]>([]);
  const [scenarios, setScenarios] = useState<ScenarioView[]>([]);
  const [characters, setCharacters] = useState<CharacterRecord[]>([]);
  const [partyIds, setPartyIds] = useState<string[]>([]);
  const [parties, setParties] = useState<SavedParty[]>([]);
  const [partyName, setPartyName] = useState("");
  const [scenarioId, setScenarioId] = useState<string | null>(null);
  const [campaignSaves, setCampaignSaves] = useState<CampaignSummary[]>([]);
  const [campaignPendingId, setCampaignPendingId] = useState<string | null>(null);
  const [campaignProblem, setCampaignProblem] = useState<CampaignSaveProblem | null>(null);
  const clearCampaignProblem = useCallback(() => setCampaignProblem(null), []);
  const [manualSaves, setManualSaves] = useState<CampaignManualSave[]>([]);
  const [setupRestored, setSetupRestored] = useState(false);
  const [frameError, setFrameError] = useState<string | null>(null);
  const [frameMutating, setFrameMutating] = useState(false);
  const [menuRefreshing, setMenuRefreshing] = useState(false);
  const [saveBusy, setSaveBusy] = useState(false);
  const [saveNotice, setSaveNotice] = useState<string | null>(null);
  const [handoverParty, setHandoverParty] = useState<SavedParty | null>(null);
  const [handoverPreview, setHandoverPreview] = useState<HandoverPreview | null>(null);
  const [handoverWandBearer, setHandoverWandBearer] = useState<string | null>(null);
  const [handoverBusy, setHandoverBusy] = useState(false);
  const [handoverError, setHandoverError] = useState<string | null>(null);

  const menuGenerationRef = useRef(0);
  // Dedicated generation for background tab-reload restore so dismissing
  // StartupCredits (or its accompanying menu refresh) never cancels an
  // in-flight active-game restore, while explicit navigation does.
  const restoreGenerationRef = useRef(0);
  const screenRef = useRef<FrameScreen>(debugBoot ? "play" : "menu");
  const skipPendingInitRef = useRef(false);
  const createdPartyRef = useRef<SavedParty | null>(null);
  const onResetInspectionRef = useRef(onResetInspection);

  useEffect(() => {
    onResetInspectionRef.current = onResetInspection;
  }, [onResetInspection]);

  useEffect(() => {
    screenRef.current = screen;
  }, [screen]);

  const navigateScreen = useCallback(
    (next: FrameScreen | ((current: FrameScreen) => FrameScreen)) => {
      const resolved = typeof next === "function" ? next(screenRef.current) : next;
      if (shouldInvalidateReloadRestoreOnNavigate(resolved)) {
        restoreGenerationRef.current += 1;
      }
      screenRef.current = resolved;
      setScreen(resolved);
    },
    [],
  );

  const frameBusy = frameMutating || menuRefreshing;

  const resetPartyDraft = useCallback(() => {
    createdPartyRef.current = null;
  }, []);

  const invalidateMenuRefresh = useCallback(() => {
    menuGenerationRef.current += 1;
    restoreGenerationRef.current += 1;
    setMenuRefreshing(false);
    setFrameError(null);
    setBooting(false);
  }, []);

  // Restore saved party setup across reloads when not in debug boot.
  useEffect(() => {
    restoreTransition(() => {
      if (!debugBoot) {
        try {
          const saved = JSON.parse(sessionStorage.getItem("party-setup-v1") || "null");
          if (saved && Array.isArray(saved.partyIds)) {
            setScenarioId(saved.scenarioId ?? null);
            setPartyName(typeof saved.partyName === "string" ? saved.partyName : "");
            setPartyIds(saved.partyIds.filter((id: unknown) => typeof id === "string").slice(0, 4));
            if (saved.screen === "create" || saved.screen === "party") {
              screenRef.current = saved.screen;
              setScreen(saved.screen);
              setCreateReturn("party");
            }
          }
        } catch {
          /* Storage is optional. */
        }
      }
      setSetupRestored(true);
    });
  }, [debugBoot]);

  // Persist active-game marker or in-progress party setup in tab sessionStorage.
  useEffect(() => {
    if (!setupRestored || debugBoot) return;
    try {
      if (screen === "play") {
        sessionStorage.removeItem("party-setup-v1");
        sessionStorage.setItem("tactical-active-game", "1");
      } else {
        sessionStorage.setItem(
          "party-setup-v1",
          JSON.stringify({ scenarioId, partyIds, partyName, screen }),
        );
      }
    } catch {
      /* Storage is optional. */
    }
  }, [setupRestored, debugBoot, scenarioId, partyIds, partyName, screen]);

  // Restore active campaign or standalone game when refreshing a running tab.
  // Uses dedicated `restoreGenerationRef` so StartupCredits dismissal does NOT
  // cancel an in-flight restore (Timing A), while explicit navigation (`returnToMenu`,
  // `enterPlay`, `enterCampaign`, or opening a menu sub-screen) invalidates it.
  useEffect(() => {
    if (debugBoot) return;
    try {
      if (sessionStorage.getItem("tactical-active-game") !== "1") return;
    } catch {
      return;
    }
    let cancelled = false;
    const restoreGeneration = restoreGenerationRef.current;
    void Promise.all([fetchGameState(), fetchActiveCampaign()])
      .then(([current, expedition]) => {
        if (
          !shouldCommitReloadRestore({
            cancelled,
            restoreGeneration,
            currentRestoreGeneration: restoreGenerationRef.current,
            currentScreen: screenRef.current,
          })
        ) {
          return;
        }
        const selection = applyRestoreSnapshot(expedition, current);
        if (selection.campaign || selection.game) {
          screenRef.current = "play";
          setScreen("play");
        }
      })
      .catch((err) => {
        if (
          shouldCommitReloadRestore({
            cancelled,
            restoreGeneration,
            currentRestoreGeneration: restoreGenerationRef.current,
            currentScreen: screenRef.current,
          })
        ) {
          setFrameError(err instanceof Error ? err.message : "Could not restore the live game.");
        }
      });
    return () => {
      cancelled = true;
    };
  }, [debugBoot, applyRestoreSnapshot]);

  // Debug boot loop (?check= / ?adventure=).
  useEffect(() => {
    let cancelled = false;
    if (!debugBoot) {
      return () => {
        cancelled = true;
      };
    }
    (async () => {
      while (!cancelled) {
        try {
          const next = await initGame(
            typeof window !== "undefined" ? window.location.search : query,
          );
          if (!cancelled && !skipPendingInitRef.current) {
            applyDebugInit(next);
            screenRef.current = "play";
            setScreen("play");
            setBooting(false);
          }
          return;
        } catch (err) {
          if (!cancelled) {
            setError(err instanceof Error ? err.message : "Failed to init game");
            setBooting(true);
          }
          await new Promise((resolve) => setTimeout(resolve, 1000));
        }
      }
    })();
    return () => {
      cancelled = true;
    };
  }, [search, debugBoot, query, applyDebugInit, setError]);

  const refreshMenu = useCallback(async () => {
    const generation = ++menuGenerationRef.current;
    setMenuRefreshing(true);
    setCampaignProblem(null);
    try {
      const [
        nextSaves,
        nextScenarios,
        nextCharacters,
        nextParties,
        currentGame,
        expeditions,
        currentCampaign,
        namedSaves,
      ] = await Promise.all([
        fetchSaves(),
        fetchScenarios(),
        fetchCharacters(),
        fetchParties(),
        fetchGameState(),
        fetchCampaigns(),
        fetchActiveCampaign(),
        fetchCampaignManualSaves(),
      ]);
      if (generation !== menuGenerationRef.current) return;
      setSaves(nextSaves);
      setScenarios(nextScenarios);
      setCharacters(nextCharacters);
      setParties(nextParties);
      setCampaignSaves(expeditions);
      setManualSaves(namedSaves);
      applyRefreshSnapshot(currentCampaign, currentGame);
      setPartyIds((current) =>
        current.filter((id) => nextCharacters.some((hero) => hero.id === id)),
      );
    } catch (err) {
      if (generation !== menuGenerationRef.current) return;
      setParties([]);
      setFrameError(err instanceof Error ? err.message : "Failed to load menu");
    } finally {
      if (generation === menuGenerationRef.current) setMenuRefreshing(false);
    }
  }, [applyRefreshSnapshot]);

  const enterStandalonePlay = useCallback(
    (next: GameState) => {
      invalidateMenuRefresh();
      enterPlay(next);
      screenRef.current = "play";
      setScreen("play");
      setSaveNotice(next.party_notice ?? null);
    },
    [invalidateMenuRefresh, enterPlay],
  );

  const enterCampaignPlay = useCallback(
    (next: CampaignView) => {
      invalidateMenuRefresh();
      enterCampaign(next);
      screenRef.current = "play";
      setScreen("play");
    },
    [invalidateMenuRefresh, enterCampaign],
  );

  const returnToMenu = useCallback(() => {
    restoreGenerationRef.current += 1;
    setLevelNotice(null);
    setConceding(false);
    try {
      sessionStorage.removeItem("tactical-active-game");
    } catch {
      /* Optional storage. */
    }
    skipPendingInitRef.current = true;
    screenRef.current = "menu";
    setScreen("menu");
    setBooting(false);
    setError(null);
    setSaveNotice(null);
    onResetInspectionRef.current?.();
    void refreshMenu();
  }, [refreshMenu, setLevelNotice, setConceding, setError]);

  const handleCampaignLoad = useCallback(
    async (id: string, request: ResumeRequest) => {
      setFrameMutating(true);
      setCampaignPendingId(id);
      setFrameError(null);
      setCampaignProblem(null);
      try {
        enterCampaignPlay(await resumeCampaign(id, request));
      } catch (err) {
        setCampaignProblem({ id, message: err instanceof Error ? err.message : "Could not resume expedition." });
        try {
          // A refused choice may be stale; list what the backend offers now.
          setCampaignSaves(await fetchCampaigns());
        } catch {
          /* Keep the original error and the listed choices. */
        }
      } finally {
        setCampaignPendingId(null);
        setFrameMutating(false);
      }
    },
    [enterCampaignPlay],
  );

  const handleLiveCombatAutosave = useCallback(
    async (id: string, enabled: boolean) => {
      setFrameMutating(true);
      setCampaignPendingId(id);
      setFrameError(null);
      setCampaignProblem(null);
      try {
        const next = await setLiveCombatAutosave(id, enabled);
        setCampaignSaves((rows) => rows.map((row) => (row.id === id ? next : row)));
      } catch (err) {
        setCampaignProblem({ id, message: err instanceof Error ? err.message : "Could not change autosave." });
      } finally {
        setCampaignPendingId(null);
        setFrameMutating(false);
      }
    },
    [],
  );

  const handleLoadSave = useCallback(
    async (saveId: string) => {
      setFrameMutating(true);
      setFrameError(null);
      try {
        const summary = saves.find((save) => save.id === saveId);
        enterStandalonePlay(
          await (summary && !summary.party_id ? importPartySave(saveId) : loadSave(saveId)),
        );
      } catch (err) {
        setFrameError(err instanceof Error ? err.message : "Could not load save");
      } finally {
        setFrameMutating(false);
      }
    },
    [enterStandalonePlay, saves],
  );

  const handleStartGame = useCallback(async () => {
    if (partyIds.length === 0 || (scenarioId !== "sandbox" && !partyName.trim())) {
      setFrameError("Choose heroes and give your party a name.");
      return;
    }
    setFrameMutating(true);
    setFrameError(null);
    try {
      if (scenarioId === "sandbox") {
        enterStandalonePlay(await startGame(scenarioId, partyIds));
      } else {
        const party = createdPartyRef.current ?? (await createParty(partyName, partyIds));
        createdPartyRef.current = party;
        if (scenarioId === "blackmarsh_opening") {
          enterCampaignPlay(await createCampaign(party));
        } else if (scenarioId) {
          enterStandalonePlay(await startPartyAdventure(party, scenarioId));
        } else {
          await refreshMenu();
          navigateScreen("parties");
        }
        createdPartyRef.current = null;
      }
    } catch (err) {
      setFrameError(err instanceof Error ? err.message : "Could not start");
    } finally {
      setFrameMutating(false);
    }
  }, [enterStandalonePlay, enterCampaignPlay, scenarioId, partyIds, partyName, refreshMenu, navigateScreen]);

  const handleSaveGame = useCallback(async () => {
    setSaveBusy(true);
    try {
      await writeSave();
      setSaveNotice("Saved.");
      setError(null);
    } catch (err) {
      setSaveNotice(null);
      setError(err instanceof Error ? err.message : "Could not save");
    } finally {
      setSaveBusy(false);
    }
  }, [setError]);

  const handleSaveCampaignGame = useCallback(
    async (campaign: CampaignView, name: string): Promise<boolean> => {
      if (frameBusy) return false;
      setFrameMutating(true);
      setFrameError(null);
      try {
        const saved = await saveCampaignGame(campaign, name);
        setManualSaves((rows) => [saved, ...rows]);
        return true;
      } catch (err) {
        setFrameError(err instanceof Error ? err.message : "Could not save game");
        return false;
      } finally {
        setFrameMutating(false);
      }
    },
    [frameBusy],
  );

  const handleLoadManualSave = useCallback(
    async (saveId: string, recovery: "default" | "precombat" = "default") => {
      if (frameBusy) return;
      setFrameMutating(true);
      setFrameError(null);
      try {
        enterCampaignPlay(await loadCampaignManualSave(saveId, recovery));
      } catch (err) {
        setFrameError(err instanceof Error ? err.message : "Could not load save");
      } finally {
        setFrameMutating(false);
      }
    },
    [frameBusy, enterCampaignPlay],
  );

  const partyNeedsHandover = useCallback((party: SavedParty): boolean => {
    if (party.money_cp % 100 !== 0) return true;
    if (Object.values(party.inventory ?? {}).some((qty) => qty > 0)) return true;
    if ((party.wand_charges ?? 0) > 0 || Boolean(party.wand_bearer_id)) return true;
    if (party.road_progress) return true;
    if (party.adventure_history.includes("drowned_mill") || party.adventure_history.includes("hollowbeck")) {
      return true;
    }
    if (party.members.length > 0 && party.members.every((member) => member.hp <= 0)) return true;
    return false;
  }, []);

  const openHandover = useCallback(async (party: SavedParty) => {
    setHandoverParty(party);
    setHandoverPreview(null);
    setHandoverError(null);
    setHandoverBusy(true);
    const initialBearer = party.wand_bearer_id ?? null;
    setHandoverWandBearer(initialBearer);
    try {
      const preview = await previewCampaignHandover(party, initialBearer);
      setHandoverPreview(preview);
      setHandoverWandBearer(preview.wand?.bearer_id ?? initialBearer);
    } catch (err) {
      setHandoverError(err instanceof Error ? err.message : "Could not load handover preview.");
    } finally {
      setHandoverBusy(false);
    }
  }, []);

  const selectHandoverWandBearer = useCallback(
    async (heroId: string) => {
      if (!handoverParty) return;
      setHandoverWandBearer(heroId);
      setHandoverBusy(true);
      setHandoverError(null);
      try {
        const preview = await previewCampaignHandover(handoverParty, heroId);
        setHandoverPreview(preview);
      } catch (err) {
        setHandoverError(err instanceof Error ? err.message : "Could not update wand bearer.");
      } finally {
        setHandoverBusy(false);
      }
    },
    [handoverParty],
  );

  const cancelHandover = useCallback(() => {
    setHandoverParty(null);
    setHandoverPreview(null);
    setHandoverWandBearer(null);
    setHandoverError(null);
    setHandoverBusy(false);
  }, []);

  const confirmHandover = useCallback(async () => {
    if (!handoverParty || handoverBusy) return;
    setHandoverBusy(true);
    setHandoverError(null);
    try {
      const campaignView = await createCampaign(handoverParty, {
        wand_bearer_id: handoverWandBearer ?? undefined,
      });
      setHandoverParty(null);
      setHandoverPreview(null);
      setHandoverWandBearer(null);
      enterCampaignPlay(campaignView);
    } catch (err) {
      await refreshMenu();
      setHandoverError(err instanceof Error ? err.message : "Could not start the campaign.");
    } finally {
      setHandoverBusy(false);
    }
  }, [handoverParty, handoverBusy, handoverWandBearer, enterCampaignPlay, refreshMenu]);

  const handleDepartParty = useCallback(
    async (party: SavedParty, scenario: string) => {
      if (scenario === "blackmarsh_opening" && partyNeedsHandover(party)) {
        await openHandover(party);
        return;
      }
      setFrameMutating(true);
      setFrameError(null);
      try {
        if (scenario === "blackmarsh_opening") {
          enterCampaignPlay(await createCampaign(party));
        } else {
          enterStandalonePlay(await startPartyAdventure(party, scenario));
        }
      } catch (err) {
        await refreshMenu();
        setFrameError(err instanceof Error ? err.message : "Could not start adventure");
      } finally {
        setFrameMutating(false);
      }
    },
    [enterCampaignPlay, enterStandalonePlay, openHandover, partyNeedsHandover, refreshMenu],
  );

  const handleRenameParty = useCallback(
    async (party: SavedParty, name: string) => {
      setFrameMutating(true);
      setFrameError(null);
      try {
        await renameParty(party, name);
        await refreshMenu();
      } catch (err) {
        setFrameError(err instanceof Error ? err.message : "Could not rename party");
      } finally {
        setFrameMutating(false);
      }
    },
    [refreshMenu],
  );

  const handleContinueFromMenu = useCallback(
    (campaign: CampaignView | null, state: GameState | null) => {
      if (campaign) {
        enterCampaignPlay(campaign);
      } else if (state?.scenario_id) {
        void fetchGameState()
          .then(enterStandalonePlay)
          .catch((err) =>
            setFrameError(err instanceof Error ? err.message : "Could not continue"),
          );
      }
    },
    [enterCampaignPlay, enterStandalonePlay],
  );

  const dismissStartupCredits = useCallback(() => {
    setCreditsDismissedForSearch(search);
    if (!debugBoot) {
      const next = nextScreenAfterCreditsDismiss(screenRef.current);
      screenRef.current = next;
      setScreen(next);
      // Do NOT bump restoreGenerationRef here: dismissing credits during a reload
      // must let the in-flight active-game restore finish (Timing A), and an
      // already-restored play screen stays on "play" (Timing B).
      if (next !== "play") {
        void refreshMenu();
      }
    }
  }, [search, debugBoot, refreshMenu]);

  const toggleParty = useCallback((characterId: string) => {
    createdPartyRef.current = null;
    setPartyIds((current) => {
      if (current.includes(characterId)) {
        return current.filter((id) => id !== characterId);
      }
      if (current.length >= 4) return current;
      return [...current, characterId];
    });
  }, []);

  return {
    screen,
    setScreen: navigateScreen,
    createReturn,
    setCreateReturn,
    booting,
    setupRestored,
    creditsDismissedForSearch,
    dismissStartupCredits,
    saves,
    scenarios,
    characters,
    setCharacters,
    partyIds,
    setPartyIds,
    parties,
    partyName,
    setPartyName,
    scenarioId,
    setScenarioId,
    campaignSaves,
    manualSaves,
    frameError,
    setFrameError,
    frameBusy,
    saveBusy,
    saveNotice,
    setSaveNotice,
    resetPartyDraft,
    invalidateMenuRefresh,
    refreshMenu,
    returnToMenu,
    handleCampaignLoad,
    handleLiveCombatAutosave,
    campaignPendingId,
    campaignProblem,
    clearCampaignProblem,
    handleLoadSave,
    handleStartGame,
    handleSaveGame,
    handleSaveCampaignGame,
    handleLoadManualSave,
    handleDepartParty,
    handoverParty,
    handoverPreview,
    handoverWandBearer,
    handoverBusy,
    handoverError,
    selectHandoverWandBearer,
    confirmHandover,
    cancelHandover,
    handleRenameParty,
    handleContinueFromMenu,
    toggleParty,
  };
}

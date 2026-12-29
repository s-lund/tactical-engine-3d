"use client";

import {
  Suspense,
  lazy,
  useCallback,
  useEffect,
  useMemo,
  useRef,
  useState,
  useSyncExternalStore,
  type CSSProperties,
} from "react";
import { useSearchParams } from "next/navigation";
import { useLoader } from "@react-three/fiber";
import * as THREE from "three";
import {
  getLookStoreVersion,
  resolveArenaAmbientProfile,
  resolveLookConfig,
  subscribeLookConfig,
} from "@/lib/look.config";
import { isTuneMode, isVisualQA } from "@/lib/visualClock";
import { BattleHUD } from "@/components/BattleHUD";
import { FlightMovement } from "@/components/FlightMovement";
import { CampaignHUD } from "@/components/CampaignHUD";
import { CampaignHandoverModal } from "@/components/CampaignHandoverModal";
import { ArcCombatOverlayBanner } from "@/components/RegionalArcPanels";
import { QuietRoom } from "@/components/QuietRoom";
import { CampaignManualSaves, CampaignSaveGame } from "@/components/CampaignManualSaves";
import { CampaignSaves } from "@/components/CampaignSaves";
import { CombatDecision } from "@/components/CombatDecision";
import { SpellChoicesPanel } from "@/components/SpellChoicesPanel";
import { LevelUpPanel } from "@/components/LevelUpPanel";
import { BattleScene } from "@/components/BattleScene";
import { preloadTerrainAtlases } from "@/components/TerrainGround";
import { CharacterCreator } from "@/components/CharacterCreator";
import { LoadGame } from "@/components/LoadGame";
import { LocationViewport } from "@/components/LocationViewport";
import { MainMenu } from "@/components/MainMenu";
import { PartyPortraitBar } from "@/components/PartyPortraitBar";
import { InitiativeOrder, InitiativeTie } from "@/components/Initiative";
import { PartySelect } from "@/components/PartySelect";
import { SavedParties } from "@/components/SavedParties";
import { ScenarioSelect } from "@/components/ScenarioSelect";
import { StartupCredits } from "@/components/StartupCredits";
import { WorldHUD } from "@/components/WorldHUD";
import { locationArtUrl, sheetForKind } from "@/lib/assets";
import { playUiSfx } from "@/lib/audioEngine";
import { adventureIdFromSearch, checkIdFromSearch } from "@/lib/api";
import type { SpritePose } from "@/lib/types";
import { activePlayback } from "@/lib/types";
import {
  useArenaInput,
  useCampaignOrchestration,
  usePlaybackAck,
  useSessionRestoration,
} from "@/app/hooks";

const LookTuningPanel = lazy(() =>
  import("@/components/LookTuningPanel").then((mod) => ({ default: mod.LookTuningPanel })),
);
const SoundTestDrawer = lazy(() =>
  import("@/components/SoundTestDrawer").then((mod) => ({ default: mod.SoundTestDrawer })),
);

function readDebugPose(search: string): SpritePose | null {
  const value = new URLSearchParams(search).get("pose");
  if (value === "attack" || value === "defend" || value === "hit" || value === "downed") {
    return value;
  }
  return null;
}

function readProjectileCheck(): boolean {
  if (typeof window === "undefined") return false;
  return checkIdFromSearch(window.location.search) === "projectile";
}

export default function Home() {
  return (
    <Suspense
      fallback={
        <div className="flex h-dvh items-center justify-center bg-zinc-950 text-zinc-400">
          Connecting to engine…
        </div>
      }
    >
      <HomeClient />
    </Suspense>
  );
}

function HomeClient() {
  const searchParams = useSearchParams();
  const search = searchParams.toString();
  const query = search ? `?${search}` : "";
  const debugBoot = Boolean(checkIdFromSearch(query) || adventureIdFromSearch(query));
  const tuneMode = isTuneMode(query);
  const soundTestMode = searchParams.get("soundtest") === "1" && !isVisualQA();
  const debugPose = readDebugPose(search);
  const lookVersion = useSyncExternalStore(subscribeLookConfig, getLookStoreVersion, () => 0);

  const [controlsHeight, setControlsHeight] = useState(144);
  const projectileCheckStep = useRef(0);
  const [projectileCheckReady, setProjectileCheckReady] = useState(false);

  // Ref bridges break hook ordering cycles cleanly without writing refs during render.
  const resetPlaybackGuardsRef = useRef<() => void>(() => {});
  const invalidateMenuRefreshRef = useRef<() => void>(() => {});
  const resetInspectionRef = useRef<() => void>(() => {});

  const onActionError = useCallback(() => resetPlaybackGuardsRef.current(), []);
  const onEnterPlay = useCallback(() => invalidateMenuRefreshRef.current(), []);
  const onResetInspection = useCallback(() => resetInspectionRef.current(), []);

  const orchestration = useCampaignOrchestration({
    onActionError,
    onEnterPlay,
  });

  const {
    arena,
    campaign,
    state,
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
    applyRestoreSnapshot,
    applyRefreshSnapshot,
    applyDebugInit,
    enterPlay,
    enterCampaign,
    runAction,
    runCampaignIntent,
  } = orchestration;

  const session = useSessionRestoration({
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
  });

  const {
    screen,
    setScreen,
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
  } = session;

  const selectedUnitName = state?.units.find((unit) => unit.id === state.selected_unit_id)?.name ?? null;
  const playbackAck = usePlaybackAck({
    state,
    pending,
    campaignAcceptDefeat: Boolean(campaign?.view.accept_defeat),
    selectedName: selectedUnitName,
    runAction,
  });

  const {
    playback,
    moving,
    fighting,
    busyPlayback,
    canCancel,
    cancelStopRef,
    autoSkipKey,
    autoEndTurnNotice,
    markAutoSkipped,
    resetGuards: resetPlaybackGuards,
    handlePlaybackComplete,
    handleCancelMove,
  } = playbackAck;

  const exploring = state?.mode === "explore";
  const adventure = Boolean(state?.world || campaign);
  const objectRound = campaign?.object_round;
  const quietCast = campaign?.quiet_cast;
  const quietCastLabel = quietCast?.game.combat_actions?.find(
    (action) => action.id === quietCast.ability_id,
  )?.label;

  const arenaInput = useArenaInput({
    search,
    state,
    playback,
    busyPlayback,
    exploring,
    quietCast: Boolean(quietCast),
    objectRound: Boolean(objectRound),
    runAction,
    setError,
    onCancelMove: handleCancelMove,
    pending,
    modalOpen: Boolean(
      advancingId ||
        state?.spell_choices?.length ||
        state?.pending_decision ||
        state?.initiative_ties?.length,
    ),
  });

  const {
    rotationSteps,
    setRotationSteps,
    rotateCcw,
    rotateCw,
    flightHeight,
    setFlightHeight,
    setInspectedId,
    inspected,
    selected,
    combatActions,
    armedActionId,
    targeting,
    targetingLabel,
    toHitLabel,
    handleTileClick,
    handleTileRightClick,
    handlePortraitSelect,
    focusedStop,
    arenaFocusMode,
    handleMapKeyDown,
    handleMapPointerActivity,
  } = arenaInput;

  useEffect(() => {
    resetPlaybackGuardsRef.current = resetPlaybackGuards;
  }, [resetPlaybackGuards]);

  useEffect(() => {
    invalidateMenuRefreshRef.current = invalidateMenuRefresh;
  }, [invalidateMenuRefresh]);

  useEffect(() => {
    resetInspectionRef.current = () => setInspectedId(null);
  }, [setInspectedId]);

  const arenaProfileId = useMemo(
    () =>
      resolveArenaAmbientProfile(state, {
        campaignLocation: campaign?.view.location,
        search: query,
      }),
    [state, campaign?.view.location, query],
  );
  const uiLook = useMemo(() => {
    void lookVersion;
    return resolveLookConfig({ profileId: arenaProfileId, search: query }).ui;
  }, [arenaProfileId, query, lookVersion]);

  useEffect(() => {
    preloadTerrainAtlases();
  }, []);

  useEffect(() => {
    const party = state?.party ?? [];
    if (!party.length) return;
    const urls = Array.from(new Set(party.map((member) => sheetForKind(member.kind, "idle"))));
    useLoader.preload(THREE.TextureLoader, urls);
  }, [state?.party]);

  useEffect(() => {
    if (!readProjectileCheck()) return;
    const timer = window.setTimeout(() => setProjectileCheckReady(true), 2200);
    return () => window.clearTimeout(timer);
  }, []);

  useEffect(() => {
    if (!readProjectileCheck() || !projectileCheckReady || !state || booting || pending) return;
    if (activePlayback(state)) return;
    if (projectileCheckStep.current >= 9) return;
    if (state.selected_unit_id !== "mage-1") {
      projectileCheckStep.current += 1;
      runAction({ type: "select", unit_id: "mage-1" });
      return;
    }
    if (state.armed_action_id !== "fire_bolt") {
      projectileCheckStep.current += 1;
      runAction({ type: "arm", unit_id: "mage-1", action_id: "fire_bolt" });
      return;
    }
    const attackable = state.attackable_unit_ids ?? [];
    if (attackable.length === 0) return;
    projectileCheckStep.current = 9;
    runAction({
      type: "cast",
      unit_id: "mage-1",
      ability_id: "fire_bolt",
      target_id: attackable[0].unit_id,
    });
  }, [state, booting, pending, projectileCheckReady, runAction]);

  const attackable = state?.attackable_unit_ids ?? [];
  const actionAvailable = selected?.action_available ?? false;
  const exploreArt = exploring ? locationArtUrl(state?.world?.location_art) : null;
  const showStartupCredits = creditsDismissedForSearch !== search;

  if (showStartupCredits) {
    return (
      <div className="relative h-dvh w-full overflow-hidden bg-zinc-950">
        <StartupCredits ready={setupRestored} onContinue={dismissStartupCredits} />
      </div>
    );
  }

  if (screen !== "play") {
    return (
      <div className="relative h-dvh w-full overflow-hidden bg-zinc-950">
        {handoverParty ? (
          <CampaignHandoverModal
            preview={handoverPreview}
            wandBearerId={handoverWandBearer}
            busy={handoverBusy}
            error={handoverError}
            onSelectWandBearer={(heroId) => {
              void selectHandoverWandBearer(heroId);
            }}
            onCancel={cancelHandover}
            onConfirm={() => {
              void confirmHandover();
            }}
          />
        ) : screen === "parties" ? (
          <SavedParties
            parties={parties}
            scenarios={scenarios}
            busy={frameBusy}
            error={frameError}
            onBack={() => {
              setFrameError(null);
              setScreen("menu");
            }}
            onCreate={() => {
              setScenarioId(null);
              setPartyIds([]);
              setPartyName("");
              resetPartyDraft();
              setScreen("party");
            }}
            onResume={(id) => {
              void handleLoadSave(id);
            }}
            onDepart={handleDepartParty}
            onRename={handleRenameParty}
          />
        ) : null}
        {screen === "load" ? (
          <LoadGame
            campaigns={
              <>
                <CampaignManualSaves
                  rows={manualSaves}
                  busy={frameBusy}
                  onLoad={(id) => {
                    void handleLoadManualSave(id);
                  }}
                  onLoadPrecombat={(id) => {
                    void handleLoadManualSave(id, "precombat");
                  }}
                />
                {campaignSaves.length ? (
                  <CampaignSaves
                    rows={campaignSaves}
                    busy={frameBusy}
                    onResume={handleCampaignLoad}
                    onAutosave={handleLiveCombatAutosave}
                    pendingId={campaignPendingId}
                    problem={campaignProblem}
                    activeCombatId={campaign?.combat ? campaign.id : undefined}
                    onContinue={campaign ? () => handleContinueFromMenu(campaign, state) : undefined}
                  />
                ) : null}
              </>
            }
            saves={saves}
            busy={frameBusy}
            error={frameError}
            onBack={() => {
              setFrameError(null);
              clearCampaignProblem();
              setScreen("menu");
            }}
            onLoad={(saveId) => {
              void handleLoadSave(saveId);
            }}
          />
        ) : null}
        {screen === "create" ? (
          <CharacterCreator
            onBack={() => {
              setFrameError(null);
              setScreen(createReturn);
            }}
            onCreated={(record) => {
              setCharacters((current) =>
                current.some((hero) => hero.id === record.id) ? current : [...current, record],
              );
              if (createReturn === "party") {
                resetPartyDraft();
                setPartyIds((current) =>
                  current.includes(record.id) || current.length >= 4 ? current : [...current, record.id],
                );
              }
              setScreen(createReturn);
            }}
          />
        ) : null}
        {screen === "scenario" ? (
          <ScenarioSelect
            scenarios={scenarios}
            busy={frameBusy}
            error={frameError}
            onBack={() => {
              setFrameError(null);
              setScreen("menu");
            }}
            onPick={(id) => {
              setScenarioId(id);
              setPartyIds([]);
              setPartyName("");
              resetPartyDraft();
              setFrameError(null);
              setScreen("party");
            }}
          />
        ) : null}
        {screen === "party" ? (
          <PartySelect
            characters={characters}
            selectedIds={partyIds}
            partyName={partyName}
            onNameChange={
              scenarioId === "sandbox"
                ? undefined
                : (name) => {
                    setPartyName(name);
                    resetPartyDraft();
                  }
            }
            startLabel={scenarioId === "sandbox" ? "Start" : scenarioId ? "Save party and start" : "Save party"}
            busy={frameBusy}
            error={frameError}
            onBack={() => {
              setFrameError(null);
              setScreen(scenarioId ? "scenario" : "parties");
            }}
            onToggle={toggleParty}
            onCreate={() => {
              setCreateReturn("party");
              setScreen("create");
            }}
            onStart={() => {
              void handleStartGame();
            }}
          />
        ) : null}
        {screen === "save" && campaign ? (
          <CampaignSaveGame
            busy={frameBusy}
            error={frameError}
            onBack={() => {
              setFrameError(null);
              setScreen("menu");
            }}
            onSave={(name) => handleSaveCampaignGame(campaign, name)}
          />
        ) : null}
        {screen === "menu" ? (
          <MainMenu
            busy={frameBusy}
            onSave={
              campaign
                ? () => {
                    setFrameError(null);
                    setScreen("save");
                  }
                : undefined
            }
            onContinue={
              campaign || state?.scenario_id
                ? () => handleContinueFromMenu(campaign, state)
                : undefined
            }
            onParties={() => {
              setFrameError(null);
              void refreshMenu();
              setScreen("parties");
            }}
            hasSaves={saves.length > 0 || campaignSaves.length > 0 || manualSaves.length > 0}
            error={frameError}
            onLoad={() => {
              setFrameError(null);
              setScreen("load");
            }}
            onCreate={() => {
              setCreateReturn("menu");
              setScreen("create");
            }}
            onNewGame={() => {
              setFrameError(null);
              setScreen("scenario");
            }}
          />
        ) : null}
      </div>
    );
  }

  if (arena.showCampaignHud && campaign) {
    const movement = campaign.quiet_movement;
    const room = `${campaign.id}:${campaign.view.location}`;
    if (movement?.pending || (arena.isQuietRoomCandidate && roomMap?.room === room)) {
      return (
        <QuietRoom
          key={room}
          campaign={campaign}
          initial={movement ?? null}
          initialHero={roomMap?.hero}
          initialAction={roomMap?.action}
          busy={pending}
          error={error}
          rotationSteps={rotationSteps}
          onIntent={runCampaignIntent}
          onClose={() => setRoomMap(null)}
          onRotate={setRotationSteps}
        />
      );
    }
    return (
      <CampaignHUD
        data={campaign}
        busy={pending}
        error={error}
        onIntent={runCampaignIntent}
        onMenu={returnToMenu}
        onRoomMap={
          campaign.room_map_available || movement
            ? (hero, action) => setRoomMap({ room, hero, action })
            : undefined
        }
      />
    );
  }

  const arcCombatBanner =
    campaign?.combat && campaign.regional_arcs?.active_combat ? (
      <div className="flex flex-col items-end gap-1.5">
        <ArcCombatOverlayBanner
          banner={campaign.regional_arcs.active_combat}
          busy={pending || busyPlayback}
          onRetreat={() =>
            runCampaignIntent({
              type: "regional_arc",
              arc: campaign.regional_arcs!.active_combat!.arc,
              method: "retreat_active_combat",
              params: {},
            })
          }
        />
        {campaign.combat.underwater && (
          <div
            data-underwater-combat-badge
            className="crpg-panel border border-teal-600/80 bg-[#0b2024]/95 px-2.5 py-1 text-[11px] text-teal-100"
          >
            Underwater Combat ({campaign.combat.underwater_depth_feet ?? 0} ft) · Fire Resistance · Piercing/Swim favored (SRD 5.2 p. 16)
          </div>
        )}
      </div>
    ) : null;

  const battleSupplies =
    campaign?.combat && (campaign.services.length > 0 || arcCombatBanner) ? (
      <div className="flex flex-col items-end gap-2">
        {arcCombatBanner}
        {campaign.services.length > 0 && (
          <details className="crpg-panel crpg-scroll max-h-[45dvh] max-w-xs self-start overflow-y-auto p-2.5 text-xs text-[#E2D6BC]">
            <summary className="crpg-display cursor-pointer text-[12px] font-bold tracking-[0.06em] text-[#C9A24A]">
              Light &amp; supplies
            </summary>
            {campaign.services.map((service) => (
              <div key={service.id} className="mt-2">
                <button
                  disabled={pending || busyPlayback || !service.enabled}
                  className="crpg-btn px-2 py-1 text-xs disabled:opacity-40"
                  onClick={() => runCampaignIntent(service.intent)}
                >
                  {service.label}
                </button>
                {service.reason && <p className="mt-1 text-[11px] text-[#B0A287]">{service.reason}</p>}
              </div>
            ))}
          </details>
        )}
      </div>
    ) : null;

  const roundControls =
    quietCast || objectRound ? (
      <>
        {quietCast && (
          <section
            aria-label={quietCastLabel ?? "Spell casting"}
            className="crpg-panel flex gap-2 p-2.5 text-sm"
          >
            <button
              disabled={pending || busyPlayback || !quietCast.can_finish}
              className="crpg-btn-gold px-3 py-1.5 text-xs font-semibold disabled:opacity-40"
              onClick={() =>
                runCampaignIntent({
                  type: "quiet_cast_finish",
                  transaction_id: quietCast.transaction_id,
                  round_revision: quietCast.round_revision,
                })
              }
            >
              Finish cast
            </button>
            <button
              disabled={pending || busyPlayback || !quietCast.can_cancel}
              className="crpg-btn px-3 py-1.5 text-xs disabled:opacity-40"
              onClick={() =>
                runCampaignIntent({
                  type: "quiet_cast_cancel",
                  transaction_id: quietCast.transaction_id,
                  round_revision: quietCast.round_revision,
                })
              }
            >
              Cancel cast
            </button>
          </section>
        )}
        {objectRound && (
          <section aria-label="Action round" className="crpg-panel max-w-xs p-3 text-sm">
            <p className="mb-2 text-xs text-[#E2D6BC]">
              {objectRound.remaining_strikes > 0
                ? `${objectRound.remaining_strikes} attack remains.`
                : "Action spent."}
            </p>
            <button
              disabled={pending || busyPlayback || !objectRound.can_finish}
              className="crpg-btn-gold px-3 py-1.5 text-xs font-semibold disabled:opacity-40"
              onClick={() =>
                runCampaignIntent({
                  type: "object_round_finish",
                  transaction_id: objectRound.transaction_id,
                  round_revision: objectRound.round_revision,
                })
              }
            >
              {objectRound.remaining_strikes > 0 ? "Skip remaining attack and finish" : "Finish action round"}
            </button>
          </section>
        )}
      </>
    ) : null;

  const isCampaignDefeat = Boolean(campaign?.combat && campaign.view.accept_defeat);
  const defeatLabel = isCampaignDefeat
    ? campaign!.view.accept_defeat!.label.text
    : !campaign && state?.mode === "combat" && state.accept_defeat
      ? state.accept_defeat.label
      : null;
  const defeatConfirmation = defeatLabel
    ? isCampaignDefeat
      ? campaign!.view.accept_defeat!.confirmation?.text ?? ""
      : state!.accept_defeat!.confirmation
    : "";
  const defeatPrompt = isCampaignDefeat
    ? "Every hero is down. You may keep ending turns, or concede this fight."
    : state?.save_id || saves.length > 0
      ? "Every hero is down. You may keep ending turns, open Menu to load a save, or concede this fight."
      : "Every hero is down. You may keep ending turns, or concede this fight.";

  const advancingView = state?.advancement?.find((item) => item.unit_id === advancingId);
  const advancingMember = state?.party?.find((item) => item.id === advancingId);

  return (
    <div
      className="combat-ui-root relative h-dvh w-full overflow-hidden bg-[#0E0D0C]"
      data-ui-theme={uiLook.panelStyle}
      style={
        {
          "--crpg-panel-opacity": String(uiLook.panelOpacity),
          "--crpg-grain-opacity": String(uiLook.grainOpacity),
          "--crpg-scrim-opacity": String(uiLook.scrimOpacity),
        } as CSSProperties
      }
    >
      {(() => {
        const showFloatingRound = Boolean(
          (state?.deployment_pending || state?.initiative_ties?.length || exploring) && roundControls,
        );
        const showFloatingSupplies = Boolean(
          (state?.deployment_pending || state?.initiative_ties?.length) && battleSupplies,
        );
        if (!showFloatingRound && !showFloatingSupplies) return null;
        return (
          <div
            data-testid="floating-top-right-controls"
            className="pointer-events-auto absolute right-3 top-3 z-30 flex flex-col items-end gap-2"
          >
            {showFloatingRound ? roundControls : null}
            {showFloatingSupplies ? battleSupplies : null}
          </div>
        );
      })()}
      {defeatLabel && (
        <section
          aria-label="Defeat"
          className={`crpg-panel absolute left-1/2 ${isCampaignDefeat ? "top-[5.5rem]" : "top-20"} z-30 w-[min(24rem,calc(100%-2rem))] -translate-x-1/2 overflow-hidden text-sm`}
        >
          <div className="crpg-hairline-top" />
          <div className="p-4">
            <p className="mb-3 leading-6 text-[#E2D6BC]">{conceding ? defeatConfirmation : defeatPrompt}</p>
            <div className="flex gap-2">
              {conceding ? (
                <>
                  <button
                    disabled={pending || busyPlayback}
                    className="crpg-btn-rust px-3 py-1.5 text-xs font-semibold disabled:opacity-40"
                    onClick={() => {
                      setConceding(false);
                      if (isCampaignDefeat) runCampaignIntent({ type: "accept_defeat", confirmed: true });
                      else runAction({ type: "accept_defeat", confirmed: true });
                    }}
                  >
                    Confirm
                  </button>
                  <button
                    disabled={pending || busyPlayback}
                    className="crpg-btn px-3 py-1.5 text-xs disabled:opacity-40"
                    onClick={() => setConceding(false)}
                  >
                    Cancel
                  </button>
                </>
              ) : (
                <button
                  disabled={pending || busyPlayback}
                  className="crpg-btn-rust px-3 py-1.5 text-xs font-semibold disabled:opacity-40"
                  onClick={() => setConceding(true)}
                >
                  {defeatLabel}
                </button>
              )}
            </div>
          </div>
        </section>
      )}
      {levelNotice && (
        <div
          role="status"
          className="crpg-panel absolute right-4 top-4 z-50 flex items-center gap-4 px-4 py-2.5 text-sm text-[#F4E6C6]"
        >
          {levelNotice}
          <button
            aria-label="Dismiss level-up notification"
            className="text-[#B0A287] hover:text-[#E2D6BC]"
            onClick={() => setLevelNotice(null)}
          >
            ×
          </button>
        </div>
      )}
      {advancingView && advancingMember && (
        <LevelUpPanel
          key={`${advancingView.unit_id}:${advancingView.current_level}:${advancingView.revision}`}
          view={advancingView}
          kind={advancingMember.kind}
          busy={pending || booting || busyPlayback}
          error={error}
          onClose={() => {
            setAdvancingId(null);
            setError(null);
          }}
          onConfirm={(selection, choices) =>
            runAction({
              type: "level_up",
              unit_id: advancingView.unit_id,
              target_level: advancingView.target_level,
              revision: advancingView.revision,
              selection,
              choices,
            })
          }
        />
      )}
      {!advancingId && state?.spell_choices?.[0] && (
        <SpellChoicesPanel
          key={`${state.spell_choices[0].unit_id}:${state.spell_choices[0].revision}:${state.spell_choices[0].level}`}
          view={state.spell_choices[0]}
          busy={pending || booting || busyPlayback}
          error={error}
          onConfirm={(selection) =>
            runAction({
              type: "spell_choices",
              unit_id: state.spell_choices![0].unit_id,
              revision: state.spell_choices![0].revision,
              selection,
            })
          }
        />
      )}
      {exploring ? (
        <LocationViewport artUrl={exploreArt} dark={state?.world?.dark_without_light} />
      ) : arena.showArena && state ? (
        <div className="absolute inset-0">
          <BattleScene
            controlsInset={0}
            campaignLocation={campaign?.view.location}
            state={state}
            rotationSteps={rotationSteps}
            debugPose={debugPose}
            targeting={targeting}
            cancelStopRef={cancelStopRef}
            onPlaybackComplete={handlePlaybackComplete}
            onTileClick={handleTileClick}
            onTileRightClick={handleTileRightClick}
            onMapKeyDown={handleMapKeyDown}
            onMapPointerActivity={handleMapPointerActivity}
            focusedStop={focusedStop}
            focusMode={arenaFocusMode}
            movementTiles={
              flightHeight == null || !state.flight_moves?.length
                ? undefined
                : state.flight_moves.filter((move) => move.height_feet === flightHeight)
            }
          />
        </div>
      ) : (
        <div className="flex h-full items-center justify-center text-zinc-400">
          {booting ? "Connecting to engine…" : "Backend unavailable"}
        </div>
      )}

      {state?.world ? (
        <WorldHUD
          controlsHeight={state.deployment_pending ? 144 : controlsHeight}
          world={state.world}
          busy={pending || booting || busyPlayback}
          combat={state.mode === "combat"}
          combatLog={state.combat_log ?? []}
          canSave={Boolean(state.can_save)}
          saveBusy={saveBusy}
          saveNotice={saveNotice}
          onSave={() => {
            if (busyPlayback || saveBusy) return;
            void handleSaveGame();
          }}
          onMenu={() => {
            if (!pending && !busyPlayback) returnToMenu();
          }}
          onWorldAction={(actionId) => {
            if (busyPlayback) return;
            setSaveNotice(null);
            runAction({ type: "world", action_id: actionId });
          }}
        />
      ) : null}

      {exploring && error ? (
        <div className="pointer-events-none absolute left-24 top-3 z-30 rounded border border-red-800 bg-red-950/80 px-3 py-2 text-sm text-red-200">
          {error}
        </div>
      ) : null}

      {state?.party && state.party.length > 0 ? (
        <PartyPortraitBar
          party={state.party}
          units={state.units}
          activeUnitId={state.active_unit_id}
          advancement={state.advancement}
          onAdvance={(unitId) => {
            setError(null);
            setLevelNotice(null);
            setAdvancingId(unitId);
          }}
          selectedId={state.selected_unit_id}
          selectable={!exploring && !busyPlayback && !objectRound && (!quietCast || targeting)}
          busy={pending || booting || busyPlayback}
          onSelect={handlePortraitSelect}
        />
      ) : null}

      {state && !exploring && !!state.initiative_ties?.length && <InitiativeOrder state={state} />}
      {state?.pending_decision && (
        <CombatDecision
          key={state.pending_decision.id}
          decision={state.pending_decision}
          state={state}
          onMenu={campaign && !objectRound ? returnToMenu : undefined}
          busy={pending || booting}
          error={error}
          onChoose={(option, allocations) =>
            runAction({
              type: "decide",
              decision_id: state.pending_decision!.id,
              option_id: option,
              allocations,
            })
          }
        />
      )}
      {state?.initiative_ties?.length ? (
        <InitiativeTie
          key={state.initiative_ties[0].join(",")}
          ids={state.initiative_ties[0]}
          state={state}
          busy={pending || booting}
          error={error}
          onConfirm={(unitIds) => runAction({ type: "initiative_order", unit_ids: unitIds })}
        />
      ) : state?.deployment_pending ? (
        <section
          aria-label="Party deployment"
          className="crpg-panel pointer-events-auto absolute bottom-3 left-1/2 z-30 w-[min(46rem,calc(100vw-7.5rem))] -translate-x-1/2 overflow-hidden text-sm"
        >
          <div className="crpg-hairline-top" />
          <div className="flex flex-wrap items-center justify-between gap-4 px-5 py-3">
            <div className="min-w-0 flex-1">
              <div className="flex flex-wrap items-baseline gap-2.5">
                <h2 className="crpg-display text-base font-bold tracking-[0.06em] text-[#C9A24A]">
                  Place your party
                </h2>
                {selected ? (
                  <span className="rounded-[2px] border border-[#C9A24A]/55 bg-[#2A2012] px-2 py-0.5 text-xs font-semibold text-[#F4E6C6]">
                    Placing {selected.name}
                  </span>
                ) : (
                  <span className="text-xs text-[#B0A287]">
                    Select a party member, or keep this formation.
                  </span>
                )}
              </div>
              <p className="mt-1 text-xs leading-relaxed text-[#D9CDB1]">
                Select a hero or portrait, then click an amber tile to place them or an ally to swap. On the map, ←/→ or [/] cycles tiles, Enter places, Esc clears focus, and Q/E rotates the view.
              </p>
              {error ? (
                <p
                  role="alert"
                  className="mt-1.5 rounded-[2px] border border-[#B8492F] bg-[#2D1410] px-2.5 py-1 text-xs text-[#F3B6A6]"
                >
                  {error}
                </p>
              ) : null}
            </div>
            <div className="flex shrink-0 items-center gap-2">
              <button
                type="button"
                disabled={pending || booting}
                onClick={() => {
                  playUiSfx("confirm");
                  runAction({ type: "confirm_deployment" });
                }}
                className="crpg-btn-gold crpg-display px-5 py-2.5 text-sm font-bold tracking-[0.06em] disabled:opacity-50"
              >
                Confirm formation
              </button>
              {campaign ? (
                <button
                  type="button"
                  disabled={pending || booting}
                  onClick={returnToMenu}
                  className="crpg-btn px-3.5 py-2 text-xs font-semibold disabled:opacity-40"
                >
                  Menu
                </button>
              ) : null}
            </div>
          </div>
        </section>
      ) : !exploring ? (
        <BattleHUD
          selectedId={selected?.id}
          quietCast={!!quietCast}
          equipment={
            quietCast
              ? undefined
              : (campaign?.equipment ?? state?.world?.equipment)?.find((row) => row.id === selected?.id)
          }
          onControlsHeight={setControlsHeight}
          reservedHeight={controlsHeight}
          onSwitchWeapon={(index) => {
            if (busyPlayback || exploring || !selected) return;
            setInspectedId(null);
            setSaveNotice(null);
            if (campaign) {
              runCampaignIntent({ type: "switch_weapons", hero: selected.id, preset: index as 0 | 1 });
            } else {
              runAction({ type: "world", action_id: `gear:switch:${selected.id}:${index}` });
            }
          }}
          onHandAction={
            !campaign
              ? (actionId) => {
                  if (busyPlayback || exploring || !selected) return;
                  setInspectedId(null);
                  setSaveNotice(null);
                  runAction({ type: "world", action_id: actionId });
                }
              : undefined
          }
          initiative={state?.initiative_order?.length ? <InitiativeOrder state={state} inline /> : undefined}
          supplies={battleSupplies}
          topRightExtra={roundControls}
          movementRemaining={quietCast ? null : selected?.movement_remaining ?? null}
          movementControl={
            !quietCast && selected && (state?.flight_moves?.length ?? 0) > 0 ? (
              <FlightMovement
                actor={selected}
                moves={state?.flight_moves ?? []}
                feet={state?.foot_heights_feet?.[selected.id] ?? 0}
                height={flightHeight}
                disabled={busyPlayback || pending || targeting}
                onHeight={setFlightHeight}
                onMoveHere={(move) =>
                  runAction({
                    type: "flight_move",
                    unit_id: selected.id,
                    target: { x: move.x, y: move.y, height_feet: move.height_feet },
                  })
                }
              />
            ) : null
          }
          movementMax={quietCast ? null : selected?.movement_max ?? null}
          actionAvailable={actionAvailable}
          extraAction={selected?.extra_action ?? false}
          bonusAvailable={selected ? selected.bonus_available ?? true : null}
          reactionAvailable={selected ? selected.reaction_available ?? true : null}
          toHitLabel={toHitLabel}
          sneakHint={
            targeting &&
            attackable.some(
              (item) =>
                item.sneak_applied === true ||
                (item.implicit_effects ?? []).some((effect) => effect.id === "sneak_attack"),
            )
          }
          hp={selected?.hp ?? null}
          hpMax={selected?.hp_max ?? null}
          selectedName={selected?.name ?? null}
          divineOrder={selected?.divine_order ?? null}
          selectedEffects={selected?.effects ?? []}
          inspected={inspected}
          targeting={targeting}
          targetingLabel={targetingLabel}
          moveInfo={state?.move_info ?? null}
          combatActions={combatActions}
          combatLog={state?.combat_log ?? []}
          showCombatLog={!state?.world}
          hasWorldSidebar={Boolean(state?.world)}
          armedActionId={armedActionId}
          selectedTargetCount={state?.selected_target_ids?.length ?? 0}
          skillChoices={state?.skill_choices ?? []}
          areaReady={!!state?.area_target}
          castSlotChoices={state?.cast_slot_choices ?? []}
          castSlotLevel={state?.cast_slot_level}
          aimHeightFeet={armedActionId === "fireball" ? state?.status_aim_height_feet : null}
          onChangeAimHeight={(heightFeet) => {
            if (
              pending ||
              booting ||
              busyPlayback ||
              exploring ||
              !selected ||
              armedActionId !== "fireball" ||
              !state?.area_target
            ) {
              return;
            }
            runAction({
              type: "cast",
              unit_id: selected.id,
              ability_id: "fireball",
              target: state.area_target,
              target_height_feet: heightFeet,
            });
          }}
          castTargetLimit={state?.cast_target_limit}
          castRequiresConfirmation={state?.cast_requires_confirmation}
          onPickSlot={(slot) => {
            if (!selected || !armedActionId) return;
            runAction({ type: "cast", unit_id: selected.id, ability_id: armedActionId, slot_level: slot });
          }}
          conditionChoices={state?.condition_choices ?? []}
          onPickCondition={(condition) => {
            if (!selected || !state?.selected_target_ids?.[0]) return;
            runAction({
              type: "cast",
              unit_id: selected.id,
              ability_id: "blindness_deafness",
              target_id: state.selected_target_ids[0],
              condition,
            });
          }}
          activeSide={state?.active_side ?? null}
          busy={pending || booting || busyPlayback}
          moving={moving}
          fighting={fighting}
          canCancel={canCancel}
          error={error}
          hasPartyBar={(state?.party?.length ?? 0) > 0}
          onArmAttack={(actionId) => {
            if (busyPlayback || exploring || !selected) return;
            const action = combatActions.find((item) => item.id === actionId);
            if (!action?.enabled) return;
            setInspectedId(null);
            setError(null);
            if (armedActionId === actionId) {
              playUiSfx("click");
              runAction({ type: "arm", unit_id: selected.id, action_id: null });
              return;
            }
            const labelLower = `${action.label} ${selected.attack_name ?? ""} ${selected.damage_type ?? ""}`.toLowerCase();
            const isSpellLike =
              action.group === "spell" ||
              labelLower.includes("fire bolt") ||
              labelLower.includes("starry wisp") ||
              labelLower.includes("flame") ||
              labelLower.includes("frost") ||
              labelLower.includes("spell") ||
              ["fire", "cold", "radiant", "necrotic", "lightning", "thunder", "force", "psychic", "acid"].includes(
                (selected.damage_type ?? "").toLowerCase(),
              );
            const isBlunt = (selected.damage_type ?? "").toLowerCase().includes("bludgeon");
            playUiSfx(isSpellLike ? "arm_spell" : isBlunt ? "click" : "arm");
            runAction({ type: "arm", unit_id: selected.id, action_id: actionId });
          }}
          onArmSpell={(actionId) => {
            if (busyPlayback || exploring || !selected) return;
            const action = combatActions.find((item) => item.id === actionId);
            if (!action?.enabled || action.group !== "spell") return;
            setInspectedId(null);
            setError(null);
            if (actionId === "thaumaturgy") {
              runAction({ type: "cast", unit_id: selected.id, ability_id: "thaumaturgy" });
              return;
            }
            if (action.target_filter === "none" || action.target_filter === "self") {
              runAction({ type: "cast", unit_id: selected.id, ability_id: actionId });
              return;
            }
            if (armedActionId === actionId) {
              playUiSfx("click");
              runAction({ type: "arm", unit_id: selected.id, action_id: null });
              return;
            }
            playUiSfx("arm_spell");
            runAction({ type: "arm", unit_id: selected.id, action_id: actionId });
          }}
          onConfirmCast={(color) => {
            if (busyPlayback || exploring || !selected) return;
            if (
              !armedActionId ||
              !(
                state?.cast_requires_confirmation ||
                combatActions.find((action) => action.id === armedActionId)?.target_filter === "area" ||
                (state?.cast_target_limit ?? 1) > 1 ||
                ["bless", "charm_person", "animal_friendship"].includes(armedActionId)
              )
            ) {
              return;
            }
            runAction({
              type: "cast",
              unit_id: selected.id,
              ability_id: armedActionId,
              confirm: true,
              ...(color ? { effect_color: color } : {}),
            });
          }}
          onPickSkill={(skill) => {
            if (busyPlayback || exploring || !selected) return;
            if (armedActionId !== "guidance") return;
            const targetId = state?.selected_target_ids?.[0];
            if (!targetId) return;
            setError(null);
            runAction({
              type: "cast",
              unit_id: selected.id,
              ability_id: "guidance",
              target_id: targetId,
              skill,
            });
          }}
          onDash={(actionId) => {
            if (busyPlayback || exploring || !selected) return;
            const action = combatActions.find((item) => item.id === actionId);
            if (!action?.enabled || action.group !== "dash") return;
            setInspectedId(null);
            setError(null);
            runAction({ type: "dash", unit_id: selected.id });
          }}
          onDodge={(actionId) => {
            if (busyPlayback || exploring || !selected) return;
            const action = combatActions.find((item) => item.id === actionId);
            if (!action?.enabled || action.group !== "dodge") return;
            setInspectedId(null);
            setError(null);
            runAction({ type: "dodge", unit_id: selected.id });
          }}
          onDisengage={(actionId) => {
            if (busyPlayback || exploring || !selected) return;
            const action = combatActions.find((item) => item.id === actionId);
            if (!action?.enabled || action.group !== "disengage") return;
            setInspectedId(null);
            setError(null);
            runAction({ type: "disengage", unit_id: selected.id });
          }}
          onHide={(actionId) => {
            if (busyPlayback || exploring || !selected) return;
            const action = combatActions.find((item) => item.id === actionId);
            if (!action?.enabled || action.group !== "hide") return;
            setInspectedId(null);
            setError(null);
            if (actionId === "cunning_hide") {
              runAction({ type: "cunning_hide", unit_id: selected.id });
              return;
            }
            runAction({
              type: "hide",
              unit_id: selected.id,
              primal_knowledge: actionId === "hide_strength",
            });
          }}
          onSearch={(actionId) => {
            if (busyPlayback || exploring || !selected) return;
            const action = combatActions.find((item) => item.id === actionId);
            if (!action?.enabled || action.group !== "search") return;
            setInspectedId(null);
            setError(null);
            runAction({
              type: "search",
              unit_id: selected.id,
              primal_knowledge: actionId === "search_strength",
            });
          }}
          onEscape={() => {
            if (
              busyPlayback ||
              exploring ||
              !selected ||
              !combatActions.some((a) => a.id === "escape" && a.enabled)
            ) {
              return;
            }
            setError(null);
            runAction({ type: "escape", unit_id: selected.id });
          }}
          onCancelTargeting={() => {
            if (!selected) return;
            setError(null);
            runAction({ type: "arm", unit_id: selected.id, action_id: null });
          }}
          onCancelMove={handleCancelMove}
          onEndTurn={() => {
            if (busyPlayback || exploring) return;
            markAutoSkipped(autoSkipKey);
            playUiSfx("end_turn");
            setConceding(false);
            runAction({ type: "end_turn" });
          }}
          onRotateCcw={rotateCcw}
          onRotateCw={rotateCw}
          onMenu={
            objectRound || quietCast
              ? undefined
              : () => {
                  if (!pending && !busyPlayback) returnToMenu();
                }
          }
          showEndTurn={!exploring && !objectRound && !quietCast}
          autoEndTurnNotice={autoEndTurnNotice}
          title={
            campaign
              ? "Blackmarsh"
              : adventure
                ? (state?.world?.title ?? "Adventure")
                : "Player team sandbox"
          }
        />
      ) : null}
      {tuneMode ? (
        <Suspense fallback={null}>
          <LookTuningPanel />
        </Suspense>
      ) : null}
      {soundTestMode ? (
        <Suspense fallback={null}>
          <SoundTestDrawer />
        </Suspense>
      ) : null}
    </div>
  );
}

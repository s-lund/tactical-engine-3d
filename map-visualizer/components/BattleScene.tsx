"use client";

import { Canvas } from "@react-three/fiber";
import { Suspense, useCallback, useEffect, useMemo, useRef, useState } from "react";
import type { KeyboardEvent, MutableRefObject, RefObject } from "react";
import * as THREE from "three";

import { AmbientParticles } from "@/components/AmbientParticles";
import { AuthoredObject } from "@/components/AuthoredObject";
import { BattleDecals } from "@/components/BattleDecals";
import { BattleLighting } from "@/components/BattleLighting";
import { CombatVfxLayer } from "@/components/CombatVfxLayer";
import {
  createCameraProjectionSnapshot,
  DamageNumbers,
  type CameraProjectionSnapshot,
} from "@/components/DamageNumbers";
import { DynamicLightPool } from "@/components/DynamicLightPool";
import { GridTiles, TILE_SIZE, gridToWorld } from "@/components/GridTiles";
import { ImpactVfx } from "@/components/ImpactVfx";
import { IsometricCamera } from "@/components/IsometricCamera";
import { LayeredComposer } from "@/components/LayeredComposer";
import { MeasuredAbilityArea } from "@/components/MeasuredAbilityArea";
import { NativeWebObject } from "@/components/NativeWebObject";
import { OcclusionPass, OcclusionProvider } from "@/components/OcclusionSystem";
import { PersistentAreas } from "@/components/PersistentAreas";
import { ProjectileBillboard } from "@/components/ProjectileBillboard";
import { ReactionSpotlight } from "@/components/ReactionSpotlight";
import { SceneReadiness } from "@/components/SceneReadiness";
import { SpriteBillboard } from "@/components/SpriteBillboard";
import type { CombatVisual } from "@/components/SpriteBillboard";
import { TargetHoverCard } from "@/components/TargetHoverCard";
import { TurnBanner } from "@/components/TurnBanner";
import { WeatherRain } from "@/components/WeatherRain";
import { arenaGroundUrl, hasPoseSheet, sheetForKind, trunkSheetForKind } from "@/lib/assets";
import {
  arenaFocusKeyHint,
  formatArenaFocusAnnouncement,
  resolveVisibleArenaFocusTarget,
  type ArenaFocus,
  type ArenaFocusMode,
  type VisibleArenaFocusTarget,
} from "@/lib/arena-focus";
import {
  initAudioLifecycle,
  playCombatImpactSfx,
  playFootstepSfx,
  playMeleeWindupSfx,
  playProjectileLaunchSfx,
  playUiSfx,
  syncAmbience,
} from "@/lib/audioEngine";
import {
  resolveCreatureTraceKind,
  resolveDamageTypeColor,
} from "@/lib/combatChoreography";
import {
  addCameraTrauma,
  pushFloatingNumber,
  pushImpactBurst,
  pushImpactFlashLight,
  pushPersistentDecal,
  pushSlashArc,
  pushStepVfx,
  syncDecalArena,
  triggerCritZoomPunch,
} from "@/lib/combatJuice";
import { resolveArenaAmbientProfile, type AmbientProfileId, type LookConfig } from "@/lib/look.config";
import { seededFloat } from "@/lib/seededRandom";
import { formatDeathSaveCallout } from "@/lib/targetPreview";
import {
  COMBAT_TOTAL_MS,
  COMBAT_WINDUP_MS,
  FORCED_HOLD_MS,
  FORCED_MOVE_MS,
} from "@/lib/sfx";
import { buildSurfaceGrid, lookupTileSurface } from "@/lib/terrainSurface";
import type {
  CombatPlayback,
  CombatPhase,
  CombatTargetResult,
  GameState,
  MovePlayback,
  MoveStop,
  Playback,
  SpritePose,
  Unit,
  Vec2,
} from "@/lib/types";
import { activePlayback, footprintSize, footprintTiles } from "@/lib/types";
import { unitFootY, unitLift } from "@/lib/unitLift";
import { useLookConfig } from "@/lib/useLookConfig";
import { isVisualQA, triggerHitStop } from "@/lib/visualClock";

interface BattleSceneProps {
  controlsInset?: number;
  campaignLocation?: string | null;
  state: GameState;
  rotationSteps: number;
  debugPose?: SpritePose | null;
  targeting?: boolean;
  onTileClick: (x: number, y: number) => void;
  onTileRightClick?: (x: number, y: number) => void;
  /** Keyboard map keys (TKT-121); active only while the map element has focus. */
  onMapKeyDown?: (event: KeyboardEvent<HTMLDivElement>) => void;
  /** Mouse hover/click hands control back to the pointer (drops keyboard focus). */
  onMapPointerActivity?: () => void;
  /** Revalidated keyboard focus stop (TKT-121); TKT-122 renders marker & cue. */
  focusedStop?: ArenaFocus | null;
  focusMode?: ArenaFocusMode;
  cancelStopRef: MutableRefObject<MoveStop | null>;
  movementTiles?: Vec2[];
  onPlaybackComplete: () => void;
}

const SWAYING_FOLIAGE_KINDS = new Set([
  "oak_tree",
  "birch_tree",
  "pine_tree",
  "round_shrub",
  "thorny_hedge",
  "dead_scrub",
]);

function stereoPanForWorldXZ(
  wx: number,
  wz: number,
  rotationSteps: number,
  gridSpan: number,
): number {
  const yaw = (((rotationSteps % 4) + 4) % 4) * (Math.PI / 2) + Math.PI / 4;
  const screenRight = Math.cos(yaw) * wx - Math.sin(yaw) * wz;
  const halfWorld = Math.max(1, gridSpan * TILE_SIZE * 0.5);
  return Math.max(-0.65, Math.min(0.65, (screenRight / halfWorld) * 0.65));
}

function unitPose(
  unit: Unit,
  playback: Playback | null,
  phase: CombatPhase,
  debugPose: SpritePose | null | undefined,
): SpritePose {
  if (debugPose && unit.controller !== "scenery") return debugPose;
  if (
    (unit.conditions ?? []).some(
      (condition) => condition === "unconscious" || condition === "prone",
    ) &&
    playback?.kind !== "combat"
  ) {
    return "downed";
  }
  if (unit.hp <= 0) {
    if (
      playback?.kind === "combat" &&
      unit.id === playback.defender_id &&
      phase !== "windup"
    ) {
      return playback.outcome === "hit" ? "hit" : "defend";
    }
    return "downed";
  }
  if (playback?.kind !== "combat") return "idle";
  if (unit.id === playback.attacker_id) return "attack";
  if (unit.id === playback.defender_id) {
    if (phase === "windup") return "idle";
    return playback.outcome === "hit" ? "hit" : "defend";
  }
  return "idle";
}

function SceneContents({
  controlsInset,
  state,
  rotationSteps,
  debugPose,
  targeting = false,
  movementTiles,
  onTileClick,
  onTileRightClick,
  cancelStopRef,
  onPlaybackComplete,
  look,
  profileId,
  arenaKey,
  projectionRef,
  hoveredTile,
  onHoverTile,
  keyboardFocus,
}: BattleSceneProps & {
  look: LookConfig;
  profileId: AmbientProfileId;
  arenaKey: string;
  projectionRef: RefObject<CameraProjectionSnapshot>;
  hoveredTile: Vec2 | null;
  onHoverTile: (tile: Vec2 | null) => void;
  keyboardFocus: VisibleArenaFocusTarget | null;
}) {
  const playback = activePlayback(state);
  const moving = playback?.kind === "move";
  const fighting = playback?.kind === "combat";
  const busy = moving || fighting;
  const [combatPhase, setCombatPhase] = useState<CombatPhase>("windup");
  const combatId = playback?.kind === "combat" ? playback.id : null;
  const [phaseCombatId, setPhaseCombatId] = useState(combatId);
  if (phaseCombatId !== combatId) {
    setPhaseCombatId(combatId);
    setCombatPhase("windup");
  }
  const combatOutcome = playback?.kind === "combat" ? playback.outcome : "miss";
  const forcedMotion = playback?.kind === "combat" && !!playback.defender_origin;
  const projectile =
    playback?.kind === "combat" &&
    playback.delivery === "projectile" &&
    playback.projectile
      ? playback.projectile
      : null;
  const impact =
    playback?.kind === "combat" && playback.impact && combatPhase === "impact"
      ? playback.impact
      : null;

  const visibleTileSet = useMemo(() => {
    if (state.visible_tiles == null) return null;
    const set = new Set<string>();
    for (const t of state.visible_tiles) set.add(`${t.x},${t.y}`);
    return set;
  }, [state.visible_tiles]);

  const isTileVisible = useCallback(
    (x: number, y: number): boolean =>
      visibleTileSet === null || visibleTileSet.has(`${x},${y}`),
    [visibleTileSet],
  );

  const worlds = useMemo(() => {
    const map = new Map<string, [number, number, number]>();
    for (const unit of state.units) {
      const { w, h } = footprintSize(unit);
      map.set(
        unit.id,
        gridToWorld(
          unit.position.x + (w - 1) / 2,
          unit.position.y + (h - 1) / 2,
          state.width,
          state.height,
        ),
      );
    }
    return map;
  }, [state.units, state.width, state.height]);

  const liftOf = (id: string | null | undefined): number => {
    const unit = id ? state.units.find((u) => u.id === id) : undefined;
    return unit ? unitLift(unit, state.foot_heights_feet?.[unit.id] ?? 0) : 0;
  };

  const surfaceIds = useMemo(() => {
    return buildSurfaceGrid({
      width: state.width,
      height: state.height,
      isInterior: profileId === "interior-dim",
      water: state.water_tiles ?? [],
      elevation: state.elevation_tiles ?? [],
      difficult: state.difficult_tiles ?? [],
      voidTiles: state.void_tiles ?? [],
      units: state.units,
      supportHeights: state.support_heights_feet,
    }).surfaceIds;
  }, [
    state.width,
    state.height,
    profileId,
    state.water_tiles,
    state.elevation_tiles,
    state.difficult_tiles,
    state.void_tiles,
    state.units,
    state.support_heights_feet,
  ]);

  const impactedPlaybackRef = useRef<number | null>(null);
  const stateRef = useRef(state);
  const lookRef = useRef(look);
  const worldsRef = useRef(worlds);
  const rotRef = useRef(rotationSteps);
  useEffect(() => {
    stateRef.current = state;
    lookRef.current = look;
    worldsRef.current = worlds;
    rotRef.current = rotationSteps;
  }, [state, look, worlds, rotationSteps]);

  const triggerCombatImpact = useCallback(
    (cb: CombatPlayback) => {
      if (impactedPlaybackRef.current === cb.id) return;
      impactedPlaybackRef.current = cb.id;

      const curState = stateRef.current;
      const curLook = lookRef.current;
      const curWorlds = worldsRef.current;
      const unitsById = new Map(curState.units.map((u) => [u.id, u]));
      const attacker = unitsById.get(cb.attacker_id) ?? null;
      const primaryDefender = unitsById.get(cb.defender_id) ?? null;

      const results: CombatTargetResult[] =
        cb.target_results && cb.target_results.length > 0
          ? cb.target_results
          : primaryDefender
            ? [
                {
                  unit_id: primaryDefender.id,
                  damage: cb.damage,
                  heal: cb.heal ?? 0,
                  damage_type: cb.damage_type ?? "",
                  outcome: cb.outcome,
                  critical: Boolean(cb.critical),
                  save_success: cb.save_success,
                  downed: primaryDefender.hp <= 0,
                },
              ]
            : [];

      const visibleResults = results.filter((res) => {
        const u = unitsById.get(res.unit_id);
        return Boolean(u && !u.concealed && isTileVisible(u.position.x, u.position.y));
      });
      const anyVisibleTarget = visibleResults.length > 0;
      const impactTargetTile = cb.impact?.target ?? cb.projectile?.target ?? primaryDefender?.position;
      const impactTileVisible =
        impactTargetTile != null && isTileVisible(impactTargetTile.x, impactTargetTile.y);
      if (!anyVisibleTarget && !impactTileVisible) {
        return; // Strict Readability Item 7: zero VFX/shake/audio leak for hidden combat.
      }

      const isHit = cb.outcome === "hit" || visibleResults.some((r) => r.damage > 0 || (r.heal ?? 0) > 0);
      const isCrit = Boolean(cb.critical);
      const isBigSpell =
        (cb.impact?.tiles?.length ?? 0) >= 6 || visibleResults.length >= 2;
      const isHeal = (cb.heal ?? 0) > 0 || cb.delivery === "heal";
      const isForced = Boolean(cb.defender_origin);
      const dmgColor = resolveDamageTypeColor(cb.damage_type, cb.ability_id, curLook);

      // 1. Hit-stop + trauma camera shake + crit punch-in.
      if (isHit && !isHeal && !isForced && (cb.damage > 0 || visibleResults.some((r) => r.damage > 0))) {
        triggerHitStop(isCrit ? curLook.juice.critHitStopMs : curLook.juice.hitStopMs);
        const traumaAmt = isBigSpell
          ? curLook.juice.shake.bigSpell
          : isCrit
            ? curLook.juice.shake.crit
            : curLook.juice.shake.hit;
        addCameraTrauma(traumaAmt);
        if (isCrit) {
          triggerCritZoomPunch(curLook);
        }
      }

      // 2. Melee slash arc + directional burst + flash light.
      const attackerWorld = attacker ? curWorlds.get(attacker.id) : null;
      const defenderWorld = primaryDefender ? curWorlds.get(primaryDefender.id) : null;
      const primaryY = primaryDefender
        ? unitFootY(primaryDefender, curState.foot_heights_feet)
        : 0;

      if (cb.delivery === "melee" && attackerWorld && defenderWorld && !isForced) {
        pushSlashArc({
          id: `slash:${cb.id}`,
          fromX: attackerWorld[0],
          fromZ: attackerWorld[2],
          toX: defenderWorld[0],
          toZ: defenderWorld[2],
          heightY: primaryY,
          color: isCrit ? curLook.palette.selection : dmgColor,
          critical: isCrit,
          durationMs: isCrit ? 260 : 190,
        });
      }

      if (impactTargetTile && impactTileVisible && (isCrit || cb.delivery !== "melee")) {
        const [ix, , iz] = gridToWorld(
          impactTargetTile.x,
          impactTargetTile.y,
          curState.width,
          curState.height,
        );
        pushImpactFlashLight({
          id: `flash:${cb.id}`,
          x: ix,
          y: primaryY + 1.35,
          z: iz,
          color: isCrit ? curLook.palette.selection : dmgColor,
          intensity: isBigSpell ? 15 : isCrit ? 12 : 9.5,
          distanceTiles: isBigSpell ? 6.5 : 4.5,
          durationMs: isBigSpell ? 220 : 140,
        });
      }

      // 3. Per-target bursts, floating numbers, and persistent decals.
      for (let i = 0; i < visibleResults.length; i += 1) {
        const res = visibleResults[i];
        const target = unitsById.get(res.unit_id);
        if (!target) continue;
        const tw = curWorlds.get(target.id);
        if (!tw) continue;
        const ty = unitFootY(target, curState.foot_heights_feet);
        const { w, h } = footprintSize(target);
        const span = Math.max(w, h);
        const dirX = attackerWorld ? tw[0] - attackerWorld[0] : 0;
        const dirZ = attackerWorld ? tw[2] - attackerWorld[2] : 1;
        const resDmgType = (res.damage_type || cb.damage_type || "").toLowerCase();
        const resColor = resolveDamageTypeColor(resDmgType, cb.ability_id, curLook);
        const traceKind = resolveCreatureTraceKind(target.creature_type, target.kind);
        const traceColor =
          traceKind === "bone"
            ? "#C5BCA7"
            : traceKind === "ichor"
              ? curLook.palette.ichor
              : traceKind === "debris"
                ? "#7C6348"
                : curLook.palette.bloodFresh;

        // Impact burst particles on damage or heal (include result index `i` for multi-hit playbacks like Flurry/Eldritch Blast).
        if (res.damage > 0) {
          pushImpactBurst({
            id: `burst:${cb.id}:${i}:${target.id}`,
            x: tw[0],
            y: ty,
            z: tw[2],
            dirX,
            dirZ,
            color: res.critical ? curLook.palette.selection : resColor,
            secondaryColor: traceColor,
            count: res.critical ? 26 : isBigSpell ? 18 : 14,
            critical: Boolean(res.critical),
            seedKey: `burst:${cb.id}:${i}:${target.id}`,
            durationMs: res.critical ? 420 : 320,
          });
        } else if ((res.heal ?? 0) > 0) {
          pushImpactBurst({
            id: `healburst:${cb.id}:${i}:${target.id}`,
            x: tw[0],
            y: ty,
            z: tw[2],
            dirX: 0,
            dirZ: 0,
            color: curLook.palette.heal,
            secondaryColor: curLook.damageType.radiant,
            count: 14,
            critical: false,
            seedKey: `heal:${cb.id}:${i}:${target.id}`,
            durationMs: 420,
          });
        }

        // Floating combat numbers (Alegreya SC 800).
        const numberY = ty + (span >= 2 ? 2.55 : 1.78);
        if ((res.heal ?? 0) > 0) {
          pushFloatingNumber({
            id: `num:${cb.id}:${i}:${target.id}:heal`,
            text: `+${res.heal}`,
            worldX: tw[0],
            worldY: numberY,
            worldZ: tw[2],
            color: curLook.palette.heal,
            critical: false,
            kind: "heal",
            durationMs: curLook.juice.numbers.durationMs,
            fadeMs: curLook.juice.numbers.fadeMs,
            risePx: curLook.juice.numbers.risePx,
            jitterPx: curLook.juice.numbers.jitterPx,
            seedKey: `${cb.id}:${i}:${target.id}:heal`,
          });
        } else if (res.damage > 0) {
          const isPartyHurt = target.controller === "player";
          pushFloatingNumber({
            id: `num:${cb.id}:${i}:${target.id}:dmg`,
            text: res.critical ? `${res.damage}!` : `${res.damage}`,
            sublabel: res.save_success ? "SAVED · HALF" : res.critical ? "CRIT" : undefined,
            worldX: tw[0],
            worldY: numberY,
            worldZ: tw[2],
            color: res.critical
              ? curLook.palette.selection
              : isPartyHurt
                ? curLook.palette.partyHurt
                : curLook.palette.textPrimary,
            critical: Boolean(res.critical),
            kind: isPartyHurt ? "partyHurt" : "damage",
            durationMs: curLook.juice.numbers.durationMs + (res.critical ? 150 : 0),
            fadeMs: curLook.juice.numbers.fadeMs,
            risePx: curLook.juice.numbers.risePx,
            jitterPx: curLook.juice.numbers.jitterPx,
            seedKey: `${cb.id}:${i}:${target.id}:dmg`,
          });
        } else if (res.outcome === "miss" || res.save_success) {
          pushFloatingNumber({
            id: `num:${cb.id}:${i}:${target.id}:miss`,
            text: res.save_success ? "SAVED" : "MISS",
            worldX: tw[0],
            worldY: numberY,
            worldZ: tw[2],
            color: curLook.palette.textSecondary,
            critical: false,
            kind: res.save_success ? "save" : "miss",
            durationMs: Math.round(curLook.juice.numbers.durationMs * 0.85),
            fadeMs: curLook.juice.numbers.fadeMs,
            risePx: Math.round(curLook.juice.numbers.risePx * 0.8),
            jitterPx: curLook.juice.numbers.jitterPx,
            seedKey: `${cb.id}:${i}:${target.id}:miss`,
          });
        }

        // Persistent battlefield decals (creature-type + elemental traces, FIFO cap 64).
        if (res.damage > 0) {
          const dSeed = `decal:${cb.id}:${i}:${target.id}`;
          const len = Math.hypot(dirX, dirZ) || 1;
          const off = (res.downed ? 0.14 : 0.34) * TILE_SIZE;
          pushPersistentDecal(
            {
              id: `${dSeed}:trace`,
              x: tw[0] + (dirX / len) * off + (seededFloat(`${dSeed}:ox`) - 0.5) * 0.25 * TILE_SIZE,
              z: tw[2] + (dirZ / len) * off + (seededFloat(`${dSeed}:oz`) - 0.5) * 0.25 * TILE_SIZE,
              tileX: target.position.x,
              tileY: target.position.y,
              kind: traceKind,
              radiusTiles: (res.downed ? 0.96 : res.critical ? 0.72 : 0.56) * span,
              rotationRad: Math.atan2(dirZ, dirX) + (seededFloat(`${dSeed}:rot`) - 0.5) * 0.8,
              variant: res.downed ? 0 : Math.floor(seededFloat(`${dSeed}:var`) * 4),
              settled: false,
              growMs: res.downed ? 1200 : 180,
            },
            curLook.juice.decals.max,
          );

          if (resDmgType.includes("fire")) {
            pushPersistentDecal(
              {
                id: `${dSeed}:scorch`,
                x: tw[0],
                z: tw[2],
                tileX: target.position.x,
                tileY: target.position.y,
                kind: "scorch",
                radiusTiles: (isBigSpell ? 1.15 : 0.82) * span,
                rotationRad: seededFloat(`${dSeed}:frot`) * Math.PI * 2,
                variant: Math.floor(seededFloat(`${dSeed}:fvar`) * 2) * 2,
                settled: false,
                growMs: 220,
              },
              curLook.juice.decals.max,
            );
          } else if (resDmgType.includes("cold")) {
            pushPersistentDecal(
              {
                id: `${dSeed}:frost`,
                x: tw[0],
                z: tw[2],
                tileX: target.position.x,
                tileY: target.position.y,
                kind: "frost",
                radiusTiles: 0.85 * span,
                rotationRad: seededFloat(`${dSeed}:crot`) * Math.PI * 2,
                variant: 1,
                settled: false,
                growMs: 240,
              },
              curLook.juice.decals.max,
            );
          } else if (resDmgType.includes("acid") || resDmgType.includes("poison")) {
            pushPersistentDecal(
              {
                id: `${dSeed}:acid`,
                x: tw[0],
                z: tw[2],
                tileX: target.position.x,
                tileY: target.position.y,
                kind: "acid",
                radiusTiles: 0.72 * span,
                rotationRad: seededFloat(`${dSeed}:arot`) * Math.PI * 2,
                variant: 0,
                settled: false,
                growMs: 260,
              },
              curLook.juice.decals.max,
            );
          }
        }
      }

      // 4. Spatial layered Web Audio SFX (visibility-gated).
      if (!isForced) {
        const panWorld = defenderWorld ?? (impactTargetTile ? gridToWorld(impactTargetTile.x, impactTargetTile.y, curState.width, curState.height) : [0, 0, 0]);
        const panX = stereoPanForWorldXZ(
          panWorld[0],
          panWorld[2],
          rotRef.current,
          Math.max(curState.width, curState.height),
        );
        const anyDowned = visibleResults.some((r) => r.downed);
        playCombatImpactSfx({
          outcome: isHit ? "hit" : "miss",
          delivery: cb.delivery,
          damageType: cb.damage_type || attacker?.damage_type,
          abilityId: cb.ability_id,
          attackName: cb.attack_name || attacker?.attack_name,
          isBigSpell,
          critical: isCrit,
          heal: cb.heal,
          downed: anyDowned,
          d20Total: cb.d20_total,
          targetAc: cb.target_ac,
          creatureType: primaryDefender?.creature_type,
          unitKind: primaryDefender?.kind,
          defenderArmorCategory: primaryDefender?.armor_category,
          defenderConditions: primaryDefender?.conditions,
          defenderClassKit: primaryDefender?.class_kit,
          panX,
          seedKey: `combat:${cb.id}`,
        });
      }
    },
    [isTileVisible],
  );

  const triggerImpactRef = useRef(triggerCombatImpact);
  const completeRef = useRef(onPlaybackComplete);
  useEffect(() => {
    triggerImpactRef.current = triggerCombatImpact;
    completeRef.current = onPlaybackComplete;
  }, [triggerCombatImpact, onPlaybackComplete]);

  useEffect(() => {
    if (combatId == null || projectile) {
      return;
    }
    const cb = playback?.kind === "combat" ? playback : null;
    if (cb && !forcedMotion && cb.delivery === "melee") {
      const attacker = stateRef.current.units.find((u) => u.id === cb.attacker_id) ?? null;
      if (attacker && !attacker.concealed && isTileVisible(attacker.position.x, attacker.position.y)) {
        const aw = worldsRef.current.get(attacker.id);
        playMeleeWindupSfx({
          damageType: cb.damage_type || attacker.damage_type,
          attackName: cb.attack_name || attacker.attack_name,
          abilityId: cb.ability_id,
          panX: aw
            ? stereoPanForWorldXZ(
                aw[0],
                aw[2],
                rotRef.current,
                Math.max(stateRef.current.width, stateRef.current.height),
              )
            : 0,
          seedKey: `windup:${cb.id}`,
        });
      }
    }
    const impactTimer = window.setTimeout(() => {
      setCombatPhase("impact");
      if (cb) triggerImpactRef.current(cb);
    }, forcedMotion ? FORCED_MOVE_MS : COMBAT_WINDUP_MS);
    const doneTimer = window.setTimeout(() => {
      completeRef.current();
    }, forcedMotion ? FORCED_MOVE_MS + FORCED_HOLD_MS : COMBAT_TOTAL_MS);
    return () => {
      window.clearTimeout(impactTimer);
      window.clearTimeout(doneTimer);
    };
    // Trigger strictly once per combatId; callbacks read via refs so state refreshes cannot cancel impact.
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [combatId, Boolean(projectile)]);

  const handleWalkStep = useCallback(
    (unit: Unit, tile: Vec2, worldPos: [number, number, number], stepIndex: number) => {
      if (unit.concealed || !isTileVisible(tile.x, tile.y)) return;
      const surface = lookupTileSurface(surfaceIds, state.width, state.height, tile.x, tile.y);
      const seedKey = `${unit.id}:${tile.x},${tile.y}:${stepIndex}`;
      pushStepVfx({
        id: `step:${seedKey}:${performance.now()}`,
        x: worldPos[0],
        y: worldPos[1],
        z: worldPos[2],
        surface,
        seedKey,
        durationMs: surface === "wet_mud" ? 420 : 280,
      });
      const panX = stereoPanForWorldXZ(
        worldPos[0],
        worldPos[2],
        rotRef.current,
        Math.max(state.width, state.height),
      );
      playFootstepSfx({
        surface,
        armorCategory: unit.armor_category,
        unitKind: unit.kind,
        panX,
        seedKey,
      });
    },
    [isTileVisible, surfaceIds, state.width, state.height],
  );

  const selected = state.units.find((unit) => unit.id === state.selected_unit_id) ?? null;
  const activeUnit = state.units.find((unit) => unit.id === state.active_unit_id) ?? null;
  const attackableIds = new Set(
    (state.attackable_unit_ids ?? []).map((item) => item.unit_id),
  );
  const directAttackableTiles =
    !busy && !state.deployment_pending
      ? state.units
          .filter(
            (unit) =>
              !unit.concealed &&
              attackableIds.has(unit.id) &&
              (targeting || unit.controller === "ai"),
          )
          .flatMap(footprintTiles)
      : [];
  const hoveredDirectTargetTiles =
    !targeting && !busy && !state.deployment_pending && hoveredTile != null
      ? state.units
          .filter(
            (unit) =>
              !unit.concealed &&
              unit.controller === "ai" &&
              attackableIds.has(unit.id) &&
              footprintTiles(unit).some(
                (t) => t.x === hoveredTile.x && t.y === hoveredTile.y,
              ),
          )
          .flatMap(footprintTiles)
      : [];
  const attackableTiles = targeting
    ? state.units
        .filter((unit) => attackableIds.has(unit.id))
        .flatMap(footprintTiles)
    : hoveredDirectTargetTiles;
  const blessedTiles = state.units
    .filter((unit) =>
      (unit.effects ?? []).some(
        (effect) =>
          effect.id === "bless" && !effect.label.startsWith("Concentrating"),
      ),
    )
    .flatMap(footprintTiles);
  const wardedTiles = state.units
    .filter((unit) =>
      (unit.effects ?? []).some(
        (effect) =>
          effect.id === "shield_of_faith" &&
          !effect.label.startsWith("Concentrating"),
      ),
    )
    .flatMap(footprintTiles);
  const markedTiles = state.units
    .filter((unit) =>
      (unit.effects ?? []).some((effect) => effect.id === "guiding_bolt"),
    )
    .flatMap(footprintTiles);
  const sneakTiles = targeting
    ? state.units
        .filter((unit) =>
          (state.attackable_unit_ids ?? []).some(
            (item) =>
              item.unit_id === unit.id &&
              (item.sneak_applied === true ||
                (item.implicit_effects ?? []).some(
                  (effect) => effect.id === "sneak_attack",
                )),
          ),
        )
        .flatMap(footprintTiles)
    : [];
  const pickedIds = new Set(
    (state.attackable_unit_ids ?? [])
      .filter((item) => item.selected)
      .map((item) => item.unit_id),
  );
  const pickedTiles = state.units
    .filter((unit) => pickedIds.has(unit.id))
    .flatMap(footprintTiles);
  const allyTarget = (state.attackable_unit_ids ?? []).some((item) =>
    state.units.some(
      (unit) => unit.id === item.unit_id && unit.controller === "player",
    ),
  );
  const paintedReachable =
    busy || targeting ? [] : (movementTiles ?? state.reachable_tiles);
  const paintedStrike = busy
    ? []
    : [...(state.strike_tiles ?? []), ...(state.area_aim_tiles ?? [])];
  const measuredAbility = busy ? [] : (state.ability_points ?? []);
  const paintedAbility = busy ? [] : (state.ability_tiles ?? []);
  const interactive: Vec2[] = [];
  if (state.deployment_pending && !busy) {
    interactive.push(...(state.deployment_targets ?? []));
  }
  if (!busy) {
    for (const unit of state.units) {
      if (unit.controller === "player" || unit.controller === "ai") {
        interactive.push(...footprintTiles(unit));
      }
    }
    if (targeting) {
      interactive.push(...attackableTiles);
      interactive.push(...paintedAbility);
    } else {
      interactive.push(...paintedReachable);
    }
  }

  const impactTiles =
    impact && playback?.kind === "combat"
      ? (
          impact.points ??
          (impact.tiles?.length
            ? impact.tiles
            : playback.target_ids && playback.target_ids.length > 0
              ? playback.target_ids.map((unitId) => {
                  const unit = state.units.find((item) => item.id === unitId);
                  return unit?.position ?? impact.target;
                })
              : [impact.target]
          ).map((tile) => ({
            ...tile,
            height_feet: impact.target_height_feet ?? 0,
          }))
        )
      : [];

  const movePlayback: MovePlayback | null =
    playback?.kind === "move" ? playback : null;

  const mediumPlaneSize = look.units.mediumHeightTiles * TILE_SIZE;
  const hasRaised3DGeometry =
    Object.values(state.support_heights_feet ?? {}).some((h) => h > 0) ||
    state.units.some((u) => u.kind === "authored_object" && u.hp > 0);

  // Visibility-safe turn-start smart pan target (NEVER pan toward hidden/concealed enemies!).
  const focusWorldXZ = useMemo((): [number, number] | null => {
    if (!activeUnit || activeUnit.concealed) return null;
    if (!isTileVisible(activeUnit.position.x, activeUnit.position.y)) return null;
    const w = worlds.get(activeUnit.id);
    return w ? [w[0], w[2]] : null;
  }, [activeUnit, isTileVisible, worlds]);

  // Reaction interrupt focus midpoint + spotlighted unit set (F7).
  const decision = state.pending_decision ?? null;
  const spotlightInvolvedIds = useMemo(() => {
    if (!decision) return null;
    const set = new Set<string>([decision.unit_id]);
    if (decision.trigger_unit_id) set.add(decision.trigger_unit_id);
    return set;
  }, [decision]);

  const reactionFocusXZ = useMemo((): [number, number] | null => {
    if (!decision) return null;
    const reactor = state.units.find(
      (u) => u.id === decision.unit_id && !u.concealed && isTileVisible(u.position.x, u.position.y),
    );
    if (!reactor) return null;
    const rw = worlds.get(reactor.id);
    if (!rw) return null;
    const trigger =
      decision.trigger_unit_id && decision.trigger_unit_id !== decision.unit_id
        ? state.units.find(
            (u) =>
              u.id === decision.trigger_unit_id &&
              !u.concealed &&
              isTileVisible(u.position.x, u.position.y),
          )
        : null;
    const tw = trigger ? worlds.get(trigger.id) : null;
    if (tw) {
      return [(rw[0] + tw[0]) * 0.5, (rw[2] + tw[2]) * 0.5];
    }
    return [rw[0], rw[2]];
  }, [decision, state.units, isTileVisible, worlds]);

  return (
    <>
      <color attach="background" args={[look.palette.edgeVoid]} />
      <BattleLighting
        look={look}
        gridWidth={state.width}
        gridHeight={state.height}
        hasShadowCasters={hasRaised3DGeometry}
        stateRevision={state.state_revision ?? 0}
      />
      <DynamicLightPool state={state} look={look} profileId={profileId} />
      <IsometricCamera
        rotationSteps={rotationSteps}
        controlsInset={controlsInset}
        baseOrthoZoom={look.units.defaultOrthoZoom}
        look={look}
        focusWorldXZ={focusWorldXZ}
        reactionFocusXZ={reactionFocusXZ}
        resetKey={arenaKey}
        projectionRef={projectionRef}
        largeBoardSpan={
          Math.max(state.width, state.height) > 15
            ? (state.width + state.height) * TILE_SIZE * Math.SQRT1_2
            : undefined
        }
      />
      <LayeredComposer look={look} has3DGeometry={hasRaised3DGeometry} />
      <MeasuredAbilityArea
        points={measuredAbility}
        width={state.width}
        height={state.height}
      />
      <PersistentAreas
        areas={state.areas ?? []}
        width={state.width}
        height={state.height}
      />
      <BattleDecals
        units={state.units}
        combatLog={state.combat_log ?? []}
        width={state.width}
        height={state.height}
        look={look}
        visibleTiles={state.visible_tiles}
      />
      <ReactionSpotlight
        decision={decision}
        units={state.units}
        width={state.width}
        height={state.height}
        look={look}
        visibleTiles={state.visible_tiles}
      />
      <CombatVfxLayer look={look} />
      <AmbientParticles
        width={state.width}
        height={state.height}
        look={look}
        profileId={profileId}
        units={state.units}
        areas={state.areas ?? []}
        waterTiles={state.water_tiles ?? []}
        visibleTiles={state.visible_tiles}
        supportHeights={state.support_heights_feet}
        darkWithoutLight={Boolean(state.world?.dark_without_light)}
      />
      <WeatherRain
        width={state.width}
        height={state.height}
        look={look}
        profileId={profileId}
        visibleTiles={state.visible_tiles}
      />
      <GridTiles
        width={state.width}
        height={state.height}
        look={look}
        profileId={profileId}
        units={state.units}
        selectedUnit={selected}
        activeUnit={activeUnit}
        supportHeights={state.support_heights_feet}
        footHeights={state.foot_heights_feet}
        reachable={paintedReachable}
        reachableRoutes={state.reachable_routes}
        movementRemaining={selected?.movement_remaining}
        strike={paintedStrike}
        attackable={attackableTiles}
        ability={measuredAbility.length ? [] : paintedAbility}
        water={state.water_tiles ?? []}
        elevation={state.elevation_tiles ?? []}
        cover={state.cover_tiles ?? []}
        difficult={state.difficult_tiles ?? []}
        voidTiles={state.void_tiles ?? []}
        darkWithoutLight={Boolean(state.world?.dark_without_light)}
        visibleTiles={state.visible_tiles}
        discoveredTiles={state.discovered_tiles ?? []}
        deployment={
          targeting || !state.show_deployment_zone
            ? []
            : (state.deployment_tiles ?? [])
        }
        blessed={blessedTiles}
        warded={wardedTiles}
        marked={markedTiles}
        sneak={sneakTiles}
        picked={pickedTiles}
        interactive={interactive}
        crosshairTiles={directAttackableTiles}
        targeting={targeting}
        allyTarget={allyTarget}
        armedActionId={state.armed_action_id}
        groundTextureUrl={arenaGroundUrl(state.world)}
        onHoverTile={onHoverTile}
        keyboardFocus={keyboardFocus}
        onTileClick={(x, y) => {
          if (busy) return;
          onTileClick(x, y);
        }}
        onTileRightClick={(x, y) => {
          if (busy) return;
          onTileRightClick?.(x, y);
        }}
      />
      <OcclusionProvider>
        {state.units.map((unit) => {
          if (unit.concealed) return null;
          if (unit.kind === "monster_web") {
            return (
              <NativeWebObject
                key={unit.id}
                unit={unit}
                width={state.width}
                height={state.height}
              />
            );
          }
          if (unit.kind === "authored_object") {
            return (
              <AuthoredObject
                key={unit.id}
                unit={unit}
                width={state.width}
                height={state.height}
              />
            );
          }
          const pose = unitPose(unit, playback, combatPhase, debugPose);
          const world = worlds.get(unit.id) ?? [0, 0, 0];
          let combat: CombatVisual | null = null;
          if (playback?.kind === "combat") {
            if (unit.id === playback.attacker_id) {
              combat = {
                role: "attacker",
                id: playback.id,
                phase: combatPhase,
                outcome: playback.outcome,
                delivery: playback.delivery,
                critical: Boolean(playback.critical),
                facing: playback.attacker_facing,
                toward: worlds.get(playback.defender_id) ?? world,
                usePoseSheet: hasPoseSheet(unit.kind, "attack"),
              };
            } else if (unit.id === playback.defender_id) {
              combat = {
                role: "defender",
                id: playback.id,
                origin: playback.defender_origin,
                phase: combatPhase,
                outcome: playback.outcome,
                delivery: playback.delivery,
                critical: Boolean(playback.critical),
                downedAfterHit: unit.hp <= 0,
                facing: playback.defender_facing,
                toward: worlds.get(playback.attacker_id) ?? world,
                usePoseSheet: hasPoseSheet(
                  unit.kind,
                  playback.outcome === "hit" ? "hit" : "defend",
                ),
              };
            }
          }
          const { w, h } = footprintSize(unit);
          const span = Math.max(w, h);
          const basePlaneSize =
            unit.kind === "huge_boulder"
              ? mediumPlaneSize * (1 + 0.28 * (span - 1))
              : unit.kind === "oak_tree"
                ? mediumPlaneSize * 1.58
                : unit.kind === "birch_tree" || unit.kind === "pine_tree"
                  ? mediumPlaneSize * 1.38
                  : unit.kind === "familiar_owl"
                    ? mediumPlaneSize * 0.72
                    : span >= 2
                      ? mediumPlaneSize * look.units.largeHeightFactor
                      : mediumPlaneSize;
          const conds = unit.conditions ?? [];
          const planeSize = conds.includes("enlarged")
            ? mediumPlaneSize * (span >= 2 ? 1.85 : 1.25)
            : conds.includes("reduced")
              ? basePlaneSize * 0.75
              : basePlaneSize;
          const footFeet = state.foot_heights_feet?.[unit.id] ?? 0;
          const lift = unitLift(unit, footFeet);
          const position: [number, number, number] = [
            world[0],
            world[1] + (footFeet * TILE_SIZE) / 5,
            world[2],
          ];

          const isDowned =
            unit.controller !== "scenery" &&
            (unit.hp <= 0 ||
              conds.includes("unconscious") ||
              conds.includes("prone"));

          const dimMemory =
            unit.controller === "scenery" &&
            visibleTileSet !== null &&
            footprintTiles(unit).every((t) => !visibleTileSet.has(`${t.x},${t.y}`));

          const spotlightDim =
            spotlightInvolvedIds != null && !spotlightInvolvedIds.has(unit.id) ? 0.3 : 0;

          const unitHovered =
            hoveredTile != null &&
            footprintTiles(unit).some(
              (t) => t.x === hoveredTile.x && t.y === hoveredTile.y,
            );
          const showHpBar =
            unit.controller !== "scenery" &&
            unit.hp > 0 &&
            (unitHovered ||
              (targeting && attackableIds.has(unit.id)) ||
              (unit.controller === "ai" && unit.hp < unit.hp_max));
          const hpBar = showHpBar
            ? {
                hp: unit.hp,
                hpMax: unit.hp_max,
                isHostile: unit.controller === "ai",
              }
            : null;

          const unitMovePlayback =
            movePlayback?.unit_id === unit.id
              ? movePlayback
              : movePlayback?.companions?.[unit.id]
                ? {
                    ...movePlayback,
                    unit_id: unit.id,
                    path: movePlayback.companions[unit.id],
                    cancellable: false,
                  }
                : null;

          return (
            <group key={unit.id}>
              {lift > 0 && conds.includes("levitate") ? (
                <group position={[world[0], 0.04, world[2]]}>
                  <mesh rotation={[-Math.PI / 2, 0, 0]}>
                    <circleGeometry args={[0.42, 20]} />
                    <meshBasicMaterial
                      color={look.palette.peat}
                      transparent
                      opacity={0.45}
                      depthWrite={false}
                    />
                  </mesh>
                  <mesh position={[0, 0.01, 0]} rotation={[-Math.PI / 2, 0, 0]}>
                    <ringGeometry args={[0.44, 0.56, 24]} />
                    <meshBasicMaterial
                      color={look.damageType.force}
                      transparent
                      opacity={0.75}
                      depthWrite={false}
                    />
                  </mesh>
                </group>
              ) : null}
              {unit.kind === "unseen_servant" ? (
                <mesh
                  position={[world[0], 0.05, world[2]]}
                  rotation={[-Math.PI / 2, 0, 0]}
                >
                  <ringGeometry args={[0.38, 0.5, 24]} />
                  <meshBasicMaterial
                    color={look.palette.movement}
                    transparent
                    opacity={0.55}
                    depthWrite={false}
                  />
                </mesh>
              ) : null}
              <Suspense fallback={<group userData={{ assetPending: true }} />}>
                <SpriteBillboard
                  look={look}
                  controller={unit.controller}
                  downed={isDowned}
                  dimMemory={dimMemory}
                  spotlightDim={spotlightDim}
                  swayFoliage={
                    profileId !== "interior-dim" && SWAYING_FOLIAGE_KINDS.has(unit.kind)
                  }
                  hpBar={hpBar}
                  unitId={unit.id}
                  effects={unit.effects ?? []}
                  statusName={unit.name}
                  invisible={conds.includes("invisible")}
                  submerged={unit.submerged}
                  heldUnder={conds.includes("drowning")}
                  occludable={unit.controller === "scenery"}
                  sheetUrl={sheetForKind(unit.kind, pose)}
                  lodSheetUrl={trunkSheetForKind(unit.kind)}
                  facing={unit.facing}
                  position={position}
                  lift={lift}
                  rotationSteps={rotationSteps}
                  gridWidth={state.width}
                  gridHeight={state.height}
                  restingW={w}
                  restingH={h}
                  planeSize={planeSize}
                  playback={unitMovePlayback}
                  combat={combat}
                  cancelStopRef={
                    movePlayback?.unit_id === unit.id ? cancelStopRef : undefined
                  }
                  onWalkStep={
                    unitMovePlayback
                      ? (tile, wp, stepIdx) => handleWalkStep(unit, tile, wp, stepIdx)
                      : undefined
                  }
                  onPlaybackComplete={
                    movePlayback?.unit_id === unit.id
                      ? onPlaybackComplete
                      : undefined
                  }
                />
              </Suspense>
            </group>
          );
        })}
        {state.units.map((unit) => {
          if (
            unit.spiritual_weapon_x == null ||
            unit.spiritual_weapon_y == null
          ) {
            return null;
          }
          const spiritWorld = gridToWorld(
            unit.spiritual_weapon_x,
            unit.spiritual_weapon_y,
            state.width,
            state.height,
          );
          return (
            <Suspense
              key={`${unit.id}-spiritual-weapon`}
              fallback={<group userData={{ assetPending: true }} />}
            >
              <SpriteBillboard
                look={look}
                controller="player"
                unitId={`${unit.id}-spiritual-weapon`}
                sheetUrl={sheetForKind("spiritual_weapon")}
                facing={unit.facing}
                position={[
                  spiritWorld[0],
                  spiritWorld[1] + TILE_SIZE * 0.28,
                  spiritWorld[2],
                ]}
                rotationSteps={rotationSteps}
                gridWidth={state.width}
                gridHeight={state.height}
                planeSize={mediumPlaneSize * 0.72}
              />
            </Suspense>
          );
        })}
        <Suspense fallback={<group userData={{ assetPending: true }} />}>
          {projectile && combatId != null && playback?.kind === "combat" ? (
            <ProjectileBillboard
              spec={projectile}
              outcome={combatOutcome}
              playbackId={combatId}
              damageType={playback.damage_type}
              abilityId={playback.ability_id}
              look={look}
              gridWidth={state.width}
              gridHeight={state.height}
              originLift={liftOf(playback.attacker_id)}
              targetLift={liftOf(playback.defender_id)}
              onLaunch={() => {
                if (isTileVisible(projectile.origin.x, projectile.origin.y)) {
                  const [ox, , oz] = gridToWorld(
                    projectile.origin.x,
                    projectile.origin.y,
                    state.width,
                    state.height,
                  );
                  const launcher = state.units.find((u) => u.id === playback.attacker_id) ?? null;
                  playProjectileLaunchSfx({
                    style: projectile.style,
                    damageType: playback.damage_type || launcher?.damage_type,
                    abilityId: playback.ability_id,
                    attackName: playback.attack_name || launcher?.attack_name,
                    panX: stereoPanForWorldXZ(
                      ox,
                      oz,
                      rotRef.current,
                      Math.max(state.width, state.height),
                    ),
                    seedKey: `launch:${combatId}`,
                  });
                }
              }}
              onImpact={() => {
                setCombatPhase("impact");
                triggerCombatImpact(playback);
              }}
              onComplete={onPlaybackComplete}
            />
          ) : null}
          {impact && combatId != null
            ? impactTiles.map((tile, index) => (
                <ImpactVfx
                  key={`${combatId}-${tile.x}-${tile.y}-${index}`}
                  style={impact.style}
                  asset={impact.asset}
                  x={tile.x}
                  y={tile.y}
                  heightFeet={tile.height_feet}
                  gridWidth={state.width}
                  gridHeight={state.height}
                  playbackId={combatId}
                />
              ))
            : null}
        </Suspense>
        <OcclusionPass />
      </OcclusionProvider>
    </>
  );
}

export function BattleScene(props: BattleSceneProps) {
  const profileId = resolveArenaAmbientProfile(props.state, {
    campaignLocation: props.campaignLocation,
  });
  const look = useLookConfig({ profileId });
  const projectionRef = useRef<CameraProjectionSnapshot>(createCameraProjectionSnapshot());
  const [hoveredTile, setHoveredTile] = useState<Vec2 | null>(null);

  const arenaKey = [
    props.state.session_instance ?? "",
    props.state.world?.encounter_id ?? "",
    props.state.world?.location_id ?? "",
    `${props.state.width}x${props.state.height}`,
  ].join("|");

  // Reset decals & transient juice cleanly on encounter / arena change.
  useEffect(() => {
    syncDecalArena(arenaKey);
  }, [arenaKey]);

  // Phase 7 audio lifecycle + biome ambience & visible fire crackle sync.
  const hasVisibleFire = useMemo(() => {
    if (props.state.world?.dark_without_light) return false;
    const vis =
      props.state.visible_tiles == null
        ? null
        : new Set(props.state.visible_tiles.map((t) => `${t.x},${t.y}`));
    const isVis = (x: number, y: number) => vis === null || vis.has(`${x},${y}`);
    for (const u of props.state.units) {
      if (u.concealed || !isVis(u.position.x, u.position.y)) continue;
      if (u.kind === "hanging_lantern" || (u.carried_light && Object.keys(u.carried_light).length > 0)) {
        return true;
      }
    }
    for (const a of props.state.areas ?? []) {
      if (a.ability_id === "flaming_sphere" && isVis(a.origin.x, a.origin.y)) return true;
      if (a.ability_id === "web" && a.burning_tiles) {
        for (const key of Object.keys(a.burning_tiles)) {
          const [xs, ys] = key.split(",");
          if (isVis(Number(xs), Number(ys))) return true;
        }
      }
    }
    return false;
  }, [props.state.units, props.state.areas, props.state.visible_tiles, props.state.world?.dark_without_light]);

  useEffect(() => {
    initAudioLifecycle();
    syncAmbience(profileId, hasVisibleFire, true);
    return () => {
      syncAmbience(profileId, false, false);
    };
  }, [profileId, hasVisibleFire]);

  // Reaction interrupt metallic chime sting when a new decision interrupts combat.
  const lastDecisionIdRef = useRef<number | null>(null);
  useEffect(() => {
    const id = props.state.pending_decision?.id ?? null;
    if (id != null && id !== lastDecisionIdRef.current) {
      lastDecisionIdRef.current = id;
      playUiSfx("reaction");
    } else if (id == null) {
      lastDecisionIdRef.current = null;
    }
  }, [props.state.pending_decision?.id]);

  // Death Saving Throw floating callout above unconscious / reviving hero (P9.1).
  const lastDeathSaveSeqRef = useRef<number | null>(null);
  useEffect(() => {
    const callout = props.state.death_save_callout ?? null;
    if (!callout || callout.seq === lastDeathSaveSeqRef.current) return;
    lastDeathSaveSeqRef.current = callout.seq;
    if (isVisualQA()) return;
    const unit = props.state.units.find((u) => u.id === callout.unit_id);
    if (!unit || unit.concealed) return;
    const { w, h } = footprintSize(unit);
    const [wx, , wz] = gridToWorld(
      unit.position.x + (w - 1) / 2,
      unit.position.y + (h - 1) / 2,
      props.state.width,
      props.state.height,
    );
    const footY = unitFootY(unit, props.state.foot_heights_feet);
    const formatted = formatDeathSaveCallout(callout);
    const color =
      formatted.tone === "gold"
        ? look.palette.selection
        : formatted.tone === "heal"
          ? look.palette.heal
          : formatted.tone === "hurt"
            ? look.palette.partyHurt
            : look.palette.textSecondary;
    pushFloatingNumber({
      id: `deathsave:${callout.seq}:${callout.unit_id}`,
      text: formatted.text,
      sublabel: formatted.sublabel,
      worldX: wx,
      worldY: footY + 2.45,
      worldZ: wz,
      color,
      critical: formatted.critical,
      kind: formatted.tone === "heal" ? "heal" : formatted.tone === "hurt" ? "partyHurt" : "save",
      durationMs: formatted.durationMs,
      fadeMs: 360,
      risePx: 26,
      jitterPx: 0,
      seedKey: `deathsave:${callout.seq}`,
    });
    if (callout.outcome === "revived" || callout.outcome === "stable") {
      playUiSfx("confirm");
    } else if (callout.outcome === "died" || callout.outcome === "critical_failure") {
      playUiSfx("reaction");
    }
  }, [
    props.state.death_save_callout,
    props.state.units,
    props.state.width,
    props.state.height,
    props.state.foot_heights_feet,
    look.palette.selection,
    look.palette.heal,
    look.palette.partyHurt,
    look.palette.textSecondary,
  ]);

  const activeUnit = props.state.units.find((u) => u.id === props.state.active_unit_id) ?? null;
  const playbackActive = Boolean(activePlayback(props.state));
  const isAreaArmed = Boolean(
    props.state.armed_action_id &&
      (props.state.combat_actions ?? []).find((a) => a.id === props.state.armed_action_id)
        ?.target_filter === "area",
  );
  const hoveredTarget = useMemo(() => {
    if (
      !hoveredTile ||
      playbackActive ||
      props.state.deployment_pending ||
      props.state.pending_decision
    ) {
      return null;
    }
    const attackables = props.state.attackable_unit_ids ?? [];
    if (attackables.length === 0) return null;
    const byId = new Map(attackables.map((item) => [item.unit_id, item]));
    const visSet =
      props.state.visible_tiles == null
        ? null
        : new Set(props.state.visible_tiles.map((t) => `${t.x},${t.y}`));
    const occupants = props.state.units.filter(
      (unit) =>
        !unit.concealed &&
        byId.has(unit.id) &&
        footprintTiles(unit).some(
          (t) => t.x === hoveredTile.x && t.y === hoveredTile.y,
        ) &&
        (visSet === null || visSet.has(`${unit.position.x},${unit.position.y}`)),
    );
    const targetUnit = occupants[0] ?? null;
    if (!targetUnit) return null;
    const preview = byId.get(targetUnit.id) ?? null;
    if (!preview) return null;
    // Unarmed default preview only applies to hostile targets with equipped weapon.
    if (!props.state.armed_action_id && targetUnit.controller !== "ai") return null;
    const { w, h } = footprintSize(targetUnit);
    const [wx, , wz] = gridToWorld(
      targetUnit.position.x + (w - 1) / 2,
      targetUnit.position.y + (h - 1) / 2,
      props.state.width,
      props.state.height,
    );
    const wy = unitFootY(targetUnit, props.state.foot_heights_feet);
    return {
      unit: targetUnit,
      preview,
      worldPos: [wx, wy, wz] as [number, number, number],
    };
  }, [
    hoveredTile,
    playbackActive,
    props.state.deployment_pending,
    props.state.pending_decision,
    props.state.attackable_unit_ids,
    props.state.visible_tiles,
    props.state.units,
    props.state.armed_action_id,
    props.state.width,
    props.state.height,
    props.state.foot_heights_feet,
  ]);

  const visibleFocus = useMemo(
    () => resolveVisibleArenaFocusTarget(props.state, props.focusedStop ?? null),
    [props.state, props.focusedStop],
  );
  const focusMode: ArenaFocusMode = props.focusMode ?? "none";
  const focusAnnouncement = useMemo(
    () => formatArenaFocusAnnouncement(props.state, props.focusedStop ?? null, focusMode),
    [props.state, props.focusedStop, focusMode],
  );

  return (
    <div
      className="absolute inset-0 focus-visible:outline focus-visible:outline-2 focus-visible:-outline-offset-2 focus-visible:outline-[#C9A55C]"
      tabIndex={0}
      role="group"
      aria-label="Battle map. Arrow keys or brackets move between legal choices, Enter selects, Escape cancels."
      data-testid="battle-map"
      onKeyDown={props.onMapKeyDown}
      onPointerMove={props.onMapPointerActivity}
      onPointerDown={props.onMapPointerActivity}
    >
      <Canvas
        orthographic
        flat
        shadows="percentage"
        camera={{
          position: [22, 18, 22],
          near: 0.1,
          far: 200,
          zoom: look.units.defaultOrthoZoom,
        }}
        gl={{
          antialias: false,
          alpha: false,
          preserveDrawingBuffer: true,
          toneMapping: THREE.NoToneMapping,
        }}
        dpr={[1, look.renderer.dprMax]}
        style={{ width: "100%", height: "100%", display: "block", outline: "none" }}
      >
        <SceneContents
          {...props}
          look={look}
          profileId={profileId}
          arenaKey={arenaKey}
          projectionRef={projectionRef}
          hoveredTile={hoveredTile}
          onHoverTile={setHoveredTile}
          keyboardFocus={visibleFocus}
        />
        <SceneReadiness
          state={props.state}
          yaw={props.rotationSteps}
          defaultZoom={look.units.defaultOrthoZoom}
        />
      </Canvas>
      <div
        role="status"
        aria-live="polite"
        aria-atomic="true"
        data-testid="arena-focus-announcement"
        className="sr-only"
      >
        {focusAnnouncement}
      </div>
      {visibleFocus && focusAnnouncement ? (
        <div
          data-testid="arena-focus-cue"
          className="pointer-events-none fixed left-1/2 top-32 z-30 flex -translate-x-1/2 items-center gap-3 rounded-[2px] border border-[#C9A24A]/65 bg-[#16130F]/92 px-3 py-1.5 text-xs shadow-[0_6px_20px_rgba(0,0,0,0.55)]"
        >
          <span className="font-semibold tracking-[0.02em] text-[#EDE5D2]">
            {focusAnnouncement}
          </span>
          <span className="hidden text-[11px] text-[#B0A287] sm:inline">
            {arenaFocusKeyHint(focusMode)}
          </span>
        </div>
      ) : null}
      <DamageNumbers projectionRef={projectionRef} look={look} />
      <TargetHoverCard
        unit={hoveredTarget?.unit ?? null}
        preview={hoveredTarget?.preview ?? null}
        worldPos={hoveredTarget?.worldPos ?? null}
        armed={Boolean(props.state.armed_action_id)}
        isArea={isAreaArmed}
        projectionRef={projectionRef}
        look={look}
      />
      <TurnBanner
        roundNumber={props.state.round_number ?? 0}
        activeSide={props.state.active_side}
        activeUnitName={activeUnit && !activeUnit.concealed ? activeUnit.name : null}
        deploymentPending={Boolean(props.state.deployment_pending)}
        sessionKey={arenaKey}
        look={look}
      />
    </div>
  );
}

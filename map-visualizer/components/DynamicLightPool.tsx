"use client";

import { useFrame } from "@react-three/fiber";
import { useLayoutEffect, useMemo, useRef } from "react";
import * as THREE from "three";

import {
  getMovingProjectileLight,
  readActiveFlashLights,
} from "@/lib/combatJuice";
import { gridToWorld, TILE_SIZE } from "@/components/GridTiles";
import type { AmbientProfileId, LookConfig } from "@/lib/look.config";
import { hashString } from "@/lib/seededRandom";
import type { GameState } from "@/lib/types";
import { activePlayback } from "@/lib/types";
import { getVisualTime } from "@/lib/visualClock";

const POOL_SIZE = 8;

interface CandidateLight {
  id: string;
  priority: number;
  x: number;
  y: number;
  z: number;
  color: string;
  intensity: number;
  distance: number;
  decay: number;
  flicker: boolean;
}

function areaLightSpec(
  abilityId: string,
  meta: Record<string, unknown> | undefined,
  look: LookConfig,
): { color: string; intensity: number; distanceTiles: number; flicker: boolean } | null {
  switch (abilityId) {
    case "spirit_guardians": {
      const dmg = String(meta?.damage_type ?? "radiant");
      return {
        color: dmg === "necrotic" ? look.damageType.necrotic : look.damageType.radiant,
        intensity: 6.5,
        distanceTiles: 5.5,
        flicker: true,
      };
    }
    case "flaming_sphere":
      return {
        color: look.palette.torch,
        intensity: look.light.torch.intensity * 1.15,
        distanceTiles: look.light.torch.distanceTiles,
        flicker: true,
      };
    case "daylight":
      return {
        color: look.damageType.radiant,
        intensity: 9.0,
        distanceTiles: 7.5,
        flicker: false,
      };
    case "dancing_lights":
      return {
        color: look.damageType.radiant,
        intensity: 5.0,
        distanceTiles: 4.5,
        flicker: true,
      };
    case "moonbeam":
      return {
        color: look.damageType.cold,
        intensity: 6.0,
        distanceTiles: 4.5,
        flicker: false,
      };
    case "sleet_storm":
    case "ice_storm":
      return {
        color: look.damageType.cold,
        intensity: 4.2,
        distanceTiles: 5.0,
        flicker: false,
      };
    case "wall_of_fire":
      return {
        color: look.damageType.fire,
        intensity: 7.5,
        distanceTiles: 6.0,
        flicker: true,
      };
    case "guardian_of_faith":
      return {
        color: look.damageType.radiant,
        intensity: 6.8,
        distanceTiles: 5.0,
        flicker: true,
      };
    case "aura_of_life":
      return {
        color: "#4ade80",
        intensity: 5.5,
        distanceTiles: 6.0,
        flicker: false,
      };
    case "globe_of_invulnerability":
    case "wall_of_force":
      return {
        color: look.damageType.force,
        intensity: 5.2,
        distanceTiles: 4.5,
        flicker: false,
      };
    case "arcane_eye":
      return {
        color: "#60a5fa",
        intensity: 4.0,
        distanceTiles: 3.5,
        flicker: true,
      };
    case "cloudkill":
      return {
        color: look.damageType.poison,
        intensity: 3.8,
        distanceTiles: 5.0,
        flicker: false,
      };
    default:
      return null;
  }
}

/**
 * Fixed-size pool of <= 8 non-shadow-casting dynamic point lights for torches,
 * lanterns, burning webs, luminous spells, and combat impacts.
 *
 * Strict anti-leak invariant: when `state.visible_tiles` is active, lights on
 * unseen tiles are omitted entirely so hidden areas are never illuminated.
 */
export function DynamicLightPool({
  state,
  look,
  profileId,
}: {
  state: GameState;
  look: LookConfig;
  profileId: AmbientProfileId;
}) {
  const lightRefs = useRef<(THREE.PointLight | null)[]>([]);

  const visibleSet = useMemo(() => {
    if (state.visible_tiles == null) return null;
    const set = new Set<string>();
    for (const tile of state.visible_tiles) {
      set.add(`${tile.x},${tile.y}`);
    }
    return set;
  }, [state.visible_tiles]);

  const candidates = useMemo((): CandidateLight[] => {
    const isVisibleTile = (x: number, y: number): boolean =>
      visibleSet === null || visibleSet.has(`${x},${y}`);

    const list: CandidateLight[] = [];
    const tileDist = look.light.torch.distanceTiles * TILE_SIZE;

    // 1. Active playback projectile / impact flash light (highest priority).
    const playback = activePlayback(state);
    if (playback?.kind === "combat") {
      const targetTile = playback.impact?.target ?? playback.projectile?.target;
      if (targetTile && isVisibleTile(targetTile.x, targetTile.y)) {
        const [wx, , wz] = gridToWorld(targetTile.x, targetTile.y, state.width, state.height);
        list.push({
          id: `playback:${playback.id}`,
          priority: 100,
          x: wx,
          y: 1.4,
          z: wz,
          color: look.palette.ember,
          intensity: 9.0,
          distance: 5 * TILE_SIZE,
          decay: 2,
          flicker: false,
        });
      }
    }

    // 2. Luminous persistent spell areas (and burning web tiles).
    for (const area of state.areas ?? []) {
      if (area.ability_id === "web" && area.burning_tiles) {
        const keys = Object.keys(area.burning_tiles);
        for (const key of keys) {
          const [xs, ys] = key.split(",");
          const tx = Number(xs);
          const ty = Number(ys);
          if (!Number.isFinite(tx) || !Number.isFinite(ty) || !isVisibleTile(tx, ty)) continue;
          const [wx, , wz] = gridToWorld(tx, ty, state.width, state.height);
          list.push({
            id: `webburn:${area.id}:${key}`,
            priority: 85,
            x: wx,
            y: 0.9,
            z: wz,
            color: look.palette.torch,
            intensity: look.light.torch.intensity * 0.85,
            distance: tileDist,
            decay: look.light.torch.decay,
            flicker: true,
          });
        }
        continue;
      }
      const spec = areaLightSpec(area.ability_id, area.meta, look);
      if (!spec) continue;
      if (!isVisibleTile(area.origin.x, area.origin.y)) continue;
      const [wx, , wz] = gridToWorld(area.origin.x, area.origin.y, state.width, state.height);
      list.push({
        id: `area:${area.id}`,
        priority: 80,
        x: wx,
        y: 1.5,
        z: wz,
        color: spec.color,
        intensity: spec.intensity,
        distance: spec.distanceTiles * TILE_SIZE,
        decay: 2,
        flicker: spec.flicker,
      });
    }

    // 3. Visible units carrying light, hanging lanterns, burning objects, or faerie fire.
    for (const unit of state.units) {
      if (unit.concealed) continue;
      if (!isVisibleTile(unit.position.x, unit.position.y)) continue;
      const hasCarriedLight =
        unit.carried_light && Object.keys(unit.carried_light).length > 0;
      const isLantern = unit.kind === "hanging_lantern";
      if (hasCarriedLight || isLantern) {
        const [wx, , wz] = gridToWorld(unit.position.x, unit.position.y, state.width, state.height);
        list.push({
          id: `torch:${unit.id}`,
          priority: 70,
          x: wx,
          y: isLantern ? 2.1 : 1.35,
          z: wz,
          color: look.light.torch.color,
          intensity: look.light.torch.intensity,
          distance: tileDist,
          decay: look.light.torch.decay,
          flicker: true,
        });
      }
      const faerie = (unit.effects ?? []).find((e) => e.id === "faerie_fire");
      if (faerie) {
        const [wx, , wz] = gridToWorld(unit.position.x, unit.position.y, state.width, state.height);
        list.push({
          id: `faerie:${unit.id}`,
          priority: 55,
          x: wx,
          y: 1.2,
          z: wz,
          color:
            faerie.color === "green"
              ? look.damageType.acid
              : faerie.color === "blue"
                ? look.damageType.cold
                : look.damageType.psychic,
          intensity: 3.5,
          distance: 3.5 * TILE_SIZE,
          decay: 2,
          flicker: false,
        });
      }
    }

    // 4. Visible backend bright-light cluster (e.g. Sacred Weapon / Light spell).
    const brightVisible = (state.bright_light_tiles ?? []).filter((t) =>
      isVisibleTile(t.x, t.y),
    );
    if (brightVisible.length > 0 && list.length < look.light.maxDynamicLights) {
      let sx = 0;
      let sy = 0;
      for (const t of brightVisible) {
        sx += t.x;
        sy += t.y;
      }
      const cx = sx / brightVisible.length;
      const cy = sy / brightVisible.length;
      const [wx, , wz] = gridToWorld(cx, cy, state.width, state.height);
      list.push({
        id: "bright-cluster",
        priority: 45,
        x: wx,
        y: 1.8,
        z: wz,
        color: look.damageType.radiant,
        intensity: 5.0,
        distance: 5.5 * TILE_SIZE,
        decay: 2,
        flicker: false,
      });
    }

    // 5. Warm wall-sconce pools in naturally lit interior-dim rooms (never fake lights in dark_without_light rooms).
    if (profileId === "interior-dim" && !state.world?.dark_without_light && list.length < 2) {
      const anchors: [number, number][] = [
        [Math.floor(state.width * 0.25), Math.floor(state.height * 0.72)],
        [Math.floor(state.width * 0.75), Math.floor(state.height * 0.28)],
      ];
      for (let i = 0; i < anchors.length; i += 1) {
        const [ax, ay] = anchors[i];
        if (!isVisibleTile(ax, ay)) continue;
        const [wx, , wz] = gridToWorld(ax, ay, state.width, state.height);
        list.push({
          id: `interior-sconce:${i}`,
          priority: 25,
          x: wx,
          y: 2.4,
          z: wz,
          color: look.light.torch.color,
          intensity: look.light.torch.intensity * 0.72,
          distance: (look.light.torch.distanceTiles + 1.5) * TILE_SIZE,
          decay: look.light.torch.decay,
          flicker: true,
        });
      }
    }

    // 6. Outdoor night profile: warm party camp-torch pool when no carried torch/spell light is active
    //    (strictly attached to a visible player hero, never illuminating hidden tiles or dark_without_light rooms).
    if (profileId === "night" && !state.world?.dark_without_light && list.length === 0) {
      const leader = state.units.find(
        (u) =>
          u.controller === "player" &&
          u.hp > 0 &&
          !u.concealed &&
          isVisibleTile(u.position.x, u.position.y),
      );
      if (leader) {
        const [wx, , wz] = gridToWorld(leader.position.x, leader.position.y, state.width, state.height);
        list.push({
          id: `night-camp-torch:${leader.id}`,
          priority: 25,
          x: wx,
          y: 1.55,
          z: wz,
          color: look.light.torch.color,
          intensity: look.light.torch.intensity * 0.82,
          distance: look.light.torch.distanceTiles * TILE_SIZE,
          decay: look.light.torch.decay,
          flicker: true,
        });
      }
    }

    list.sort((a, b) => b.priority - a.priority || a.id.localeCompare(b.id));
    return list.slice(0, Math.min(POOL_SIZE, look.light.maxDynamicLights));
  }, [state, look, profileId, visibleSet]);

  useLayoutEffect(() => {
    for (const light of lightRefs.current) {
      light?.layers.enableAll();
    }
  }, []);

  useFrame(({ clock }) => {
    const t = getVisualTime(clock.elapsedTime);
    const flickerAmt = look.light.torch.flickerAmount;
    const flickerSpd = look.light.torch.flickerSpeed;
    const jitter = look.light.torch.jitterTiles * TILE_SIZE;
    const now = typeof performance !== "undefined" ? performance.now() : Date.now();

    // Prepend live transient combat lights (moving projectile + 100ms impact flashes)
    // within the strict <= 8 dynamic point light budget.
    const livePrefix: CandidateLight[] = [];
    const projLight = getMovingProjectileLight();
    if (projLight) {
      livePrefix.push({
        id: projLight.id,
        priority: 120,
        x: projLight.x,
        y: projLight.y,
        z: projLight.z,
        color: projLight.color,
        intensity: projLight.intensity,
        distance: projLight.distanceTiles * TILE_SIZE,
        decay: 2,
        flicker: false,
      });
    }
    const flashes = readActiveFlashLights();
    for (const f of flashes) {
      const p = Math.min(1, Math.max(0, (now - f.createdAtMs) / Math.max(1, f.durationMs)));
      livePrefix.push({
        id: f.id,
        priority: 115,
        x: f.x,
        y: f.y,
        z: f.z,
        color: f.color,
        intensity: f.intensity * (1 - p),
        distance: f.distanceTiles * TILE_SIZE,
        decay: 2,
        flicker: false,
      });
    }

    const activeCount = Math.min(POOL_SIZE, look.light.maxDynamicLights);
    for (let i = 0; i < POOL_SIZE; i += 1) {
      const light = lightRefs.current[i];
      if (!light) continue;
      const spec =
        i < livePrefix.length
          ? livePrefix[i]
          : i < activeCount
            ? candidates[i - livePrefix.length]
            : undefined;
      if (!spec) {
        light.visible = false;
        light.intensity = 0;
        continue;
      }
      light.visible = true;
      light.color.set(spec.color);
      light.distance = spec.distance;
      light.decay = spec.decay;

      if (spec.flicker) {
        const phase = (hashString(spec.id) % 1000) * 0.01;
        const wave =
          Math.sin(t * flickerSpd + phase) * 0.6 +
          Math.sin(t * flickerSpd * 2.13 + phase * 1.7) * 0.4;
        light.intensity = spec.intensity * (1 + wave * flickerAmt);
        const jx = Math.sin(t * flickerSpd * 0.8 + phase) * jitter;
        const jz = Math.cos(t * flickerSpd * 0.93 + phase * 1.3) * jitter;
        light.position.set(spec.x + jx, spec.y, spec.z + jz);
      } else {
        light.intensity = spec.intensity;
        light.position.set(spec.x, spec.y, spec.z);
      }
    }
  });

  return (
    <group name="dynamic-light-pool">
      {Array.from({ length: POOL_SIZE }, (_, idx) => (
        <pointLight
          key={idx}
          ref={(el) => {
            lightRefs.current[idx] = el;
          }}
          visible={idx < candidates.length}
          intensity={0}
          distance={1}
          decay={2}
          castShadow={false}
        />
      ))}
    </group>
  );
}

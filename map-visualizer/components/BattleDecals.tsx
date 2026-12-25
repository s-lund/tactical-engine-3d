"use client";

import { useFrame } from "@react-three/fiber";
import { useLayoutEffect, useMemo, useRef, useSyncExternalStore } from "react";
import * as THREE from "three";

import { GROUND_LAYER } from "@/components/LayeredRenderPass";
import { resolveCreatureTraceKind, type DecalTraceKind } from "@/lib/combatChoreography";
import {
  getLiveDecals,
  getLiveDecalsVersion,
  subscribeLiveDecals,
  type PersistentDecalRecord,
} from "@/lib/combatJuice";
import { gridToWorld, TILE_SIZE } from "@/lib/gridCoords";
import type { LookConfig } from "@/lib/look.config";
import { seededFloat } from "@/lib/seededRandom";
import type { CombatLogEntry, Unit, Vec2 } from "@/lib/types";
import { footprintSize } from "@/lib/types";
import { isVisualQA } from "@/lib/visualClock";

/**
 * Generates a deterministic painted 4x2 decal shape atlas (CanvasTexture):
 *   Col 0: Organic pooling splatter (blood / ichor)
 *   Col 1: Directional spray streaks (slashing / piercing hits)
 *   Col 2: Bone shards & grave dust scatter (undead)
 *   Col 3: Scorch / soot crater & splinter burst (fire / acid / frost / debris)
 * Row 0 & Row 1 provide two distinct seeded shape variants per column.
 */
let cachedDecalAtlas: THREE.CanvasTexture | null = null;
function getDecalAtlasTexture(): THREE.CanvasTexture {
  if (cachedDecalAtlas) return cachedDecalAtlas;
  const cols = 4;
  const rows = 2;
  const cell = 128;
  const canvas = document.createElement("canvas");
  canvas.width = cols * cell;
  canvas.height = rows * cell;
  const ctx = canvas.getContext("2d");
  if (ctx) {
    ctx.clearRect(0, 0, canvas.width, canvas.height);

    const drawPool = (ox: number, oy: number, seed: number) => {
      const cx = ox + cell * 0.5;
      const cy = oy + cell * 0.5;
      const lobes = 11;
      for (let i = 0; i < lobes; i += 1) {
        const ang = (i / lobes) * Math.PI * 2 + seededFloat(`p:${seed}:${i}:a`) * 0.45;
        const dist = (0.04 + seededFloat(`p:${seed}:${i}:d`) * 0.22) * cell;
        const r = (0.14 + seededFloat(`p:${seed}:${i}:r`) * 0.16) * cell;
        const px = cx + Math.cos(ang) * dist;
        const py = cy + Math.sin(ang) * dist;
        const grad = ctx.createRadialGradient(px, py, r * 0.15, px, py, r);
        grad.addColorStop(0, "rgba(255,255,255,0.92)");
        grad.addColorStop(0.68, "rgba(255,255,255,0.72)");
        grad.addColorStop(1, "rgba(255,255,255,0)");
        ctx.fillStyle = grad;
        ctx.beginPath();
        ctx.arc(px, py, r, 0, Math.PI * 2);
        ctx.fill();
      }
      // Small surrounding satellite droplets.
      for (let i = 0; i < 14; i += 1) {
        const ang = seededFloat(`pd:${seed}:${i}:a`) * Math.PI * 2;
        const dist = (0.28 + seededFloat(`pd:${seed}:${i}:d`) * 0.18) * cell;
        const r = (0.018 + seededFloat(`pd:${seed}:${i}:r`) * 0.03) * cell;
        ctx.fillStyle = "rgba(255,255,255,0.82)";
        ctx.beginPath();
        ctx.arc(cx + Math.cos(ang) * dist, cy + Math.sin(ang) * dist, r, 0, Math.PI * 2);
        ctx.fill();
      }
    };

    const drawSpray = (ox: number, oy: number, seed: number) => {
      const cx = ox + cell * 0.5;
      const cy = oy + cell * 0.5;
      for (let i = 0; i < 16; i += 1) {
        const ang = (seededFloat(`s:${seed}:${i}:a`) - 0.5) * 1.45;
        const dist = (0.06 + seededFloat(`s:${seed}:${i}:d`) * 0.36) * cell;
        const rx = (0.04 + seededFloat(`s:${seed}:${i}:rx`) * 0.09) * cell;
        const ry = (0.018 + seededFloat(`s:${seed}:${i}:ry`) * 0.035) * cell;
        ctx.save();
        ctx.translate(cx + Math.cos(ang) * dist, cy + Math.sin(ang) * dist);
        ctx.rotate(ang);
        ctx.fillStyle = `rgba(255,255,255,${0.55 + seededFloat(`s:${seed}:${i}:o`) * 0.38})`;
        ctx.beginPath();
        ctx.ellipse(0, 0, rx, ry, 0, 0, Math.PI * 2);
        ctx.fill();
        ctx.restore();
      }
    };

    const drawBones = (ox: number, oy: number, seed: number) => {
      const cx = ox + cell * 0.5;
      const cy = oy + cell * 0.5;
      // Soft dusty grave base.
      const grad = ctx.createRadialGradient(cx, cy, cell * 0.05, cx, cy, cell * 0.44);
      grad.addColorStop(0, "rgba(215,210,200,0.48)");
      grad.addColorStop(0.7, "rgba(190,185,175,0.22)");
      grad.addColorStop(1, "rgba(180,175,165,0)");
      ctx.fillStyle = grad;
      ctx.beginPath();
      ctx.arc(cx, cy, cell * 0.44, 0, Math.PI * 2);
      ctx.fill();
      // Distinct pale bone splinters / rib fragments.
      for (let i = 0; i < 12; i += 1) {
        const ang = seededFloat(`b:${seed}:${i}:a`) * Math.PI * 2;
        const dist = (0.05 + seededFloat(`b:${seed}:${i}:d`) * 0.34) * cell;
        const len = (0.08 + seededFloat(`b:${seed}:${i}:l`) * 0.14) * cell;
        const w = (0.02 + seededFloat(`b:${seed}:${i}:w`) * 0.022) * cell;
        const rot = seededFloat(`b:${seed}:${i}:rot`) * Math.PI;
        ctx.save();
        ctx.translate(cx + Math.cos(ang) * dist, cy + Math.sin(ang) * dist);
        ctx.rotate(rot);
        ctx.fillStyle = "rgba(255,252,242,0.92)";
        ctx.fillRect(-len * 0.5, -w * 0.5, len, w);
        // Knobbed bone ends.
        ctx.beginPath();
        ctx.arc(-len * 0.48, 0, w * 0.72, 0, Math.PI * 2);
        ctx.arc(len * 0.48, 0, w * 0.72, 0, Math.PI * 2);
        ctx.fill();
        ctx.restore();
      }
    };

    const drawScorch = (ox: number, oy: number, seed: number) => {
      const cx = ox + cell * 0.5;
      const cy = oy + cell * 0.5;
      const core = ctx.createRadialGradient(cx, cy, cell * 0.04, cx, cy, cell * 0.46);
      core.addColorStop(0, "rgba(255,255,255,0.95)");
      core.addColorStop(0.45, "rgba(255,255,255,0.68)");
      core.addColorStop(0.8, "rgba(255,255,255,0.22)");
      core.addColorStop(1, "rgba(255,255,255,0)");
      ctx.fillStyle = core;
      ctx.beginPath();
      ctx.arc(cx, cy, cell * 0.46, 0, Math.PI * 2);
      ctx.fill();
      // Radial soot/crystalline streaks.
      for (let i = 0; i < 18; i += 1) {
        const ang = (i / 18) * Math.PI * 2 + seededFloat(`sc:${seed}:${i}:a`) * 0.3;
        const len = (0.22 + seededFloat(`sc:${seed}:${i}:l`) * 0.24) * cell;
        const w = (0.02 + seededFloat(`sc:${seed}:${i}:w`) * 0.03) * cell;
        ctx.save();
        ctx.translate(cx, cy);
        ctx.rotate(ang);
        ctx.fillStyle = "rgba(255,255,255,0.45)";
        ctx.beginPath();
        ctx.moveTo(0, -w);
        ctx.lineTo(len, 0);
        ctx.lineTo(0, w);
        ctx.closePath();
        ctx.fill();
        ctx.restore();
      }
    };

    for (let row = 0; row < rows; row += 1) {
      const oy = row * cell;
      drawPool(0 * cell, oy, 100 + row * 31);
      drawSpray(1 * cell, oy, 200 + row * 31);
      drawBones(2 * cell, oy, 300 + row * 31);
      drawScorch(3 * cell, oy, 400 + row * 31);
    }
  }
  const tex = new THREE.CanvasTexture(canvas);
  tex.colorSpace = THREE.SRGBColorSpace;
  tex.magFilter = THREE.LinearFilter;
  tex.minFilter = THREE.LinearMipmapLinearFilter;
  tex.generateMipmaps = true;
  tex.needsUpdate = true;
  cachedDecalAtlas = tex;
  return tex;
}

const DECAL_VERT = /* glsl */ `
attribute vec4 aUvRect;
attribute vec4 aTintAlpha;
varying vec2 vUv;
varying vec4 vTintAlpha;

void main() {
  vUv = aUvRect.xy + uv * aUvRect.zw;
  vTintAlpha = aTintAlpha;
  vec4 worldPosition = modelMatrix * instanceMatrix * vec4(position, 1.0);
  gl_Position = projectionMatrix * viewMatrix * worldPosition;
}
`;

const DECAL_FRAG = /* glsl */ `
uniform sampler2D uAtlas;
varying vec2 vUv;
varying vec4 vTintAlpha;

void main() {
  vec4 tex = texture2D(uAtlas, vUv);
  float alpha = tex.a * vTintAlpha.a;
  if (alpha < 0.02) discard;
  gl_FragColor = vec4(tex.rgb * vTintAlpha.rgb, alpha);
}
`;

function columnForKind(kind: DecalTraceKind, variant: number): number {
  switch (kind) {
    case "blood":
    case "ichor":
      return variant % 2 === 0 ? 0 : 1;
    case "bone":
    case "debris":
      return 2;
    case "scorch":
    case "frost":
    case "acid":
    case "ash":
      return 3;
  }
}

/**
 * Derive deterministic baseline aftermath decals from authoritative backend state
 * (downed/wounded combatants & fire/cold spell kills in combat_log). Guarantees
 * F9 and mid-battle save reloads immediately show settled traces, strictly gated
 * by `visible_tiles` so hidden actors never leak traces.
 */
function deriveAftermathDecals(
  units: Unit[],
  combatLog: CombatLogEntry[],
  width: number,
  height: number,
  liveUnitTiles: Set<string>,
): PersistentDecalRecord[] {
  const derived: PersistentDecalRecord[] = [];
  const fireLoggedNames = new Set<string>();
  const coldLoggedNames = new Set<string>();
  for (const line of combatLog) {
    const low = line.text.toLowerCase();
    if (line.target && (low.includes("fire") || low.includes("burn") || low.includes("flame"))) {
      fireLoggedNames.add(line.target.toLowerCase());
    }
    if (line.target && (low.includes("cold") || low.includes("frost") || low.includes("ice"))) {
      coldLoggedNames.add(line.target.toLowerCase());
    }
  }

  for (const unit of units) {
    if (unit.controller === "scenery" || unit.concealed) continue;
    const isDowned = unit.hp <= 0 || Boolean(unit.dead);
    const isWounded = unit.hp > 0 && unit.hp < unit.hp_max;
    if (!isDowned && !isWounded) continue;
    const tileKey = `${unit.position.x},${unit.position.y}`;
    if (liveUnitTiles.has(`${unit.id}:${tileKey}`)) continue;

    const { w, h } = footprintSize(unit);
    const cx = unit.position.x + (w - 1) / 2;
    const cy = unit.position.y + (h - 1) / 2;
    const [wx, , wz] = gridToWorld(cx, cy, width, height);
    const span = Math.max(w, h);
    const traceKind = resolveCreatureTraceKind(unit.creature_type, unit.kind);
    const seed = `aftermath:${unit.id}:${unit.position.x},${unit.position.y}`;

    if (isDowned) {
      // Main settled pool under fallen combatant.
      derived.push({
        id: `${seed}:pool`,
        x: wx + (seededFloat(`${seed}:ox`) - 0.5) * 0.2 * TILE_SIZE,
        z: wz + (seededFloat(`${seed}:oz`) - 0.5) * 0.2 * TILE_SIZE,
        tileX: unit.position.x,
        tileY: unit.position.y,
        kind: traceKind,
        radiusTiles: (1.08 + seededFloat(`${seed}:r`) * 0.22) * span,
        rotationRad: seededFloat(`${seed}:rot`) * Math.PI * 2,
        variant: 0,
        createdAtMs: 0,
        settled: true,
        growMs: 0,
      });
      // Companion spray trace radiating outward so it reads clearly beside the body.
      derived.push({
        id: `${seed}:spray`,
        x: wx + (seededFloat(`${seed}:sx`) - 0.5) * 0.85 * TILE_SIZE,
        z: wz + (seededFloat(`${seed}:sz`) - 0.5) * 0.85 * TILE_SIZE,
        tileX: unit.position.x,
        tileY: unit.position.y,
        kind: traceKind,
        radiusTiles: (0.72 + seededFloat(`${seed}:sr`) * 0.2) * span,
        rotationRad: seededFloat(`${seed}:srot`) * Math.PI * 2,
        variant: 1,
        createdAtMs: 0,
        settled: true,
        growMs: 0,
      });
    } else if (isWounded) {
      // Distinct wound splatter slightly offset toward the camera/flank so it reads cleanly.
      const flank = unit.kind.includes("spider") ? 0.55 : 0.42;
      derived.push({
        id: `${seed}:wound`,
        x: wx + (seededFloat(`${seed}:wx`) - 0.35) * flank * span * TILE_SIZE,
        z: wz + (seededFloat(`${seed}:wz`) - 0.25) * flank * span * TILE_SIZE,
        tileX: unit.position.x,
        tileY: unit.position.y,
        kind: traceKind,
        radiusTiles: (0.76 + seededFloat(`${seed}:wr`) * 0.2) * span,
        rotationRad: seededFloat(`${seed}:wrot`) * Math.PI * 2,
        variant: unit.kind.includes("spider") ? 0 : 1,
        createdAtMs: 0,
        settled: true,
        growMs: 0,
      });
    }

    const nameKey = unit.name.toLowerCase();
    if (fireLoggedNames.has(nameKey)) {
      // Push scorch BEFORE bones/blood so pale bone fragments remain visible atop charred soot.
      derived.unshift({
        id: `${seed}:scorch`,
        x: wx,
        z: wz,
        tileX: unit.position.x,
        tileY: unit.position.y,
        kind: "scorch",
        radiusTiles: 1.38 * span,
        rotationRad: seededFloat(`${seed}:frot`) * Math.PI * 2,
        variant: 0,
        createdAtMs: 0,
        settled: true,
        growMs: 0,
      });
    } else if (coldLoggedNames.has(nameKey)) {
      derived.unshift({
        id: `${seed}:frost`,
        x: wx,
        z: wz,
        tileX: unit.position.x,
        tileY: unit.position.y,
        kind: "frost",
        radiusTiles: 1.15 * span,
        rotationRad: seededFloat(`${seed}:crot`) * Math.PI * 2,
        variant: 1,
        createdAtMs: 0,
        settled: true,
        growMs: 0,
      });
    }
  }

  return derived;
}

export interface BattleDecalsProps {
  units: Unit[];
  combatLog: CombatLogEntry[];
  width: number;
  height: number;
  look: LookConfig;
  visibleTiles?: Vec2[] | null;
}

export function BattleDecals({
  units,
  combatLog,
  width,
  height,
  look,
  visibleTiles,
}: BattleDecalsProps) {
  const decalsVersion = useSyncExternalStore(
    subscribeLiveDecals,
    getLiveDecalsVersion,
    () => 0,
  );
  const meshRef = useRef<THREE.InstancedMesh>(null);
  const maxCap = Math.max(16, look.juice.decals.max);

  const visibleSet = useMemo(() => {
    if (visibleTiles == null) return null;
    const set = new Set<string>();
    for (const t of visibleTiles) set.add(`${t.x},${t.y}`);
    return set;
  }, [visibleTiles]);

  const combinedDecals = useMemo(() => {
    void decalsVersion;
    const live = getLiveDecals();
    const liveKeys = new Set(live.map((d) => `${d.tileX},${d.tileY}`));
    const aftermath = deriveAftermathDecals(units, combatLog, width, height, liveKeys);
    const merged: PersistentDecalRecord[] = [];
    for (const d of aftermath) {
      if (visibleSet === null || visibleSet.has(`${d.tileX},${d.tileY}`)) {
        merged.push(d);
      }
    }
    for (const d of live) {
      if (visibleSet === null || visibleSet.has(`${d.tileX},${d.tileY}`)) {
        merged.push(d);
      }
    }
    return merged.slice(-maxCap);
  }, [decalsVersion, units, combatLog, width, height, visibleSet, maxCap]);

  const atlas = useMemo(() => getDecalAtlasTexture(), []);

  const geometry = useMemo(() => {
    const geo = new THREE.PlaneGeometry(1, 1);
    const uvRects = new Float32Array(maxCap * 4);
    const tintAlphas = new Float32Array(maxCap * 4);
    geo.setAttribute("aUvRect", new THREE.InstancedBufferAttribute(uvRects, 4));
    geo.setAttribute("aTintAlpha", new THREE.InstancedBufferAttribute(tintAlphas, 4));
    return geo;
  }, [maxCap]);

  const material = useMemo(
    () =>
      new THREE.ShaderMaterial({
        vertexShader: DECAL_VERT,
        fragmentShader: DECAL_FRAG,
        uniforms: {
          uAtlas: { value: atlas },
        },
        transparent: true,
        depthWrite: false,
        polygonOffset: true,
        polygonOffsetFactor: -2,
      }),
    [atlas],
  );

  useLayoutEffect(() => {
    const mesh = meshRef.current;
    if (mesh) mesh.layers.set(GROUND_LAYER);
    return () => {
      geometry.dispose();
      material.dispose();
    };
  }, [geometry, material]);

  const dummy = useMemo(() => new THREE.Object3D(), []);
  const colorA = useMemo(() => new THREE.Color(), []);
  const colorB = useMemo(() => new THREE.Color(), []);

  useFrame(() => {
    const mesh = meshRef.current;
    if (!mesh) return;
    mesh.layers.set(GROUND_LAYER);

    const uvAttr = geometry.getAttribute("aUvRect") as THREE.InstancedBufferAttribute;
    const tintAttr = geometry.getAttribute("aTintAlpha") as THREE.InstancedBufferAttribute;
    const now = typeof performance !== "undefined" ? performance.now() : Date.now();
    const drySec = Math.max(1, look.juice.decals.bloodDryingSec);
    const frostSec = Math.max(2, look.juice.decals.frostFadeSec);
    const qa = isVisualQA();

    let count = 0;
    for (let i = 0; i < combinedDecals.length && count < maxCap; i += 1) {
      const rec = combinedDecals[i];
      const ageSec = rec.settled || qa ? drySec + 1 : Math.max(0, (now - rec.createdAtMs) / 1000);

      // Transient frost fades out cleanly over frostFadeSec.
      let alpha = 0.86;
      if (rec.kind === "frost") {
        if (!rec.settled && ageSec >= frostSec) continue;
        alpha = rec.settled ? 0.55 : 0.72 * (1 - ageSec / frostSec);
      }

      // Fade oldest decals gently when approaching the 64 cap.
      if (combinedDecals.length > maxCap * 0.85 && i < 6) {
        alpha *= 0.45 + (i / 6) * 0.55;
      }

      // Growing pool animation on newly downed targets.
      const growT =
        rec.growMs > 0 && !rec.settled && !qa
          ? Math.min(1, (ageSec * 1000) / rec.growMs)
          : 1;
      const scale = rec.radiusTiles * TILE_SIZE * (0.45 + 0.55 * (1 - (1 - growT) * (1 - growT)));

      // Tint color by creature/element type + blood drying curve.
      if (rec.kind === "blood") {
        const dryT = Math.min(1, ageSec / drySec);
        colorA.set(look.palette.bloodFresh);
        colorB.set(look.palette.bloodDried);
        colorA.lerp(colorB, dryT);
        alpha *= 0.92;
      } else if (rec.kind === "ichor") {
        // Olive spider ichor lifted subtly so it reads clearly against dark mud.
        colorA.set(look.palette.ichor);
        colorB.set("#6B7D34");
        colorA.lerp(colorB, 0.45);
        alpha *= 0.94;
      } else if (rec.kind === "bone") {
        colorA.set("#DDD3BC");
        alpha *= 0.94;
      } else if (rec.kind === "debris") {
        colorA.set("#7A6146");
        alpha *= 0.88;
      } else if (rec.kind === "ash") {
        colorA.set("#4A4846");
        alpha *= 0.62;
      } else if (rec.kind === "scorch") {
        // Soot scorch with subtle warm ember glow in first 4 seconds.
        const emberT = rec.settled || qa ? 0.22 : Math.max(0, 1 - ageSec / 4.0);
        colorA.set("#120F0D");
        colorB.set(look.palette.ember);
        colorA.lerp(colorB, emberT * 0.48);
        alpha *= 0.88;
      } else if (rec.kind === "frost") {
        colorA.set(look.damageType.cold);
      } else {
        // acid / poison
        colorA.set(look.damageType.acid).multiplyScalar(0.75);
        alpha *= 0.78;
      }

      const col = columnForKind(rec.kind, rec.variant);
      const row = Math.floor(rec.variant / 2) % 2;
      uvAttr.setXYZW(count, col * 0.25, row * 0.5, 0.25, 0.5);
      tintAttr.setXYZW(count, colorA.r, colorA.g, colorA.b, alpha);

      dummy.position.set(rec.x, 0.0135 + count * 0.00008, rec.z);
      dummy.rotation.set(-Math.PI / 2, 0, rec.rotationRad);
      dummy.scale.set(scale, scale, 1);
      dummy.updateMatrix();
      mesh.setMatrixAt(count, dummy.matrix);
      count += 1;
    }

    mesh.count = count;
    mesh.instanceMatrix.needsUpdate = true;
    uvAttr.needsUpdate = true;
    tintAttr.needsUpdate = true;
  });

  return (
    <instancedMesh
      ref={meshRef}
      args={[geometry, material, maxCap]}
      renderOrder={2}
      frustumCulled={false}
      raycast={() => {}}
    />
  );
}

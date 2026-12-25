"use client";

import { useFrame, useLoader } from "@react-three/fiber";
import { Suspense, useEffect, useLayoutEffect, useMemo, useRef } from "react";
import * as THREE from "three";

import { GROUND_LAYER } from "@/components/LayeredRenderPass";
import { gridToWorld, TILE_SIZE } from "@/lib/gridCoords";
import type { AmbientProfileId, LookConfig } from "@/lib/look.config";
import { getSharedSeamlessNoiseTexture } from "@/lib/noiseTexture";
import {
  createTerrainBakeMaterial,
  createTerrainGroundMaterial,
} from "@/lib/shaders/TerrainGroundShader";
import { buildSurfaceGrid } from "@/lib/terrainSurface";
import type { Unit, Vec2 } from "@/lib/types";
import { footprintSize } from "@/lib/types";
import { getVisualTime } from "@/lib/visualClock";

const ALBEDO_ATLAS_URL = "/textures/terrain/terrain_albedo_atlas.webp";
const NORMAL_ATLAS_URL = "/textures/terrain/terrain_normal_atlas.webp";
const ROUGH_HEIGHT_ATLAS_URL = "/textures/terrain/terrain_rough_height_atlas.webp";

export function preloadTerrainAtlases(): void {
  if (typeof window === "undefined") return;
  useLoader.preload(THREE.TextureLoader, [
    ALBEDO_ATLAS_URL,
    NORMAL_ATLAS_URL,
    ROUGH_HEIGHT_ATLAS_URL,
  ]);
}

/** Pick ability overlay accent hex from armed ability ID using look.damageType. */
export function abilityOverlayColor(
  armedActionId: string | null | undefined,
  look: LookConfig,
): string {
  const id = (armedActionId ?? "").toLowerCase();
  if (id.includes("fire") || id.includes("burning") || id.includes("flame") || id.includes("heat")) {
    return look.damageType.fire;
  }
  if (id.includes("cold") || id.includes("sleet") || id.includes("ice") || id.includes("frost")) {
    return look.damageType.cold;
  }
  if (id.includes("radiant") || id.includes("spirit") || id.includes("daylight") || id.includes("guiding") || id.includes("sacred")) {
    return look.damageType.radiant;
  }
  if (id.includes("acid")) return look.damageType.acid;
  if (id.includes("poison") || id.includes("stinking")) return look.damageType.poison;
  if (id.includes("lightning") || id.includes("shock")) return look.damageType.lightning;
  if (id.includes("thunder") || id.includes("shatter")) return look.damageType.thunder;
  if (id.includes("necrotic") || id.includes("vampiric") || id.includes("chill")) {
    return look.damageType.necrotic;
  }
  if (id.includes("fog") || id.includes("web") || id.includes("grease") || id.includes("darkness")) {
    return look.damageType.neutral;
  }
  return look.damageType.force;
}

/** Soft radial AO decal texture generated once for scenery prop grounding. */
function makePropAoTexture(): THREE.CanvasTexture {
  const size = 128;
  const canvas = document.createElement("canvas");
  canvas.width = size;
  canvas.height = size;
  const ctx = canvas.getContext("2d");
  if (ctx) {
    const grad = ctx.createRadialGradient(
      size / 2,
      size / 2,
      size * 0.08,
      size / 2,
      size / 2,
      size * 0.5,
    );
    grad.addColorStop(0, "rgba(18, 15, 11, 0.92)");
    grad.addColorStop(0.55, "rgba(18, 15, 11, 0.48)");
    grad.addColorStop(1, "rgba(18, 15, 11, 0.0)");
    ctx.fillStyle = grad;
    ctx.fillRect(0, 0, size, size);
  }
  const tex = new THREE.CanvasTexture(canvas);
  tex.colorSpace = THREE.SRGBColorSpace;
  tex.needsUpdate = true;
  return tex;
}

function PropGroundDecals({
  units,
  width,
  height,
  opacity,
  visibleSet,
}: {
  units: Unit[];
  width: number;
  height: number;
  opacity: number;
  visibleSet: Set<string> | null;
}) {
  const aoTex = useMemo(() => makePropAoTexture(), []);
  useLayoutEffect(() => () => aoTex.dispose(), [aoTex]);

  const props = useMemo(() => {
    return units.filter(
      (u) =>
        u.controller === "scenery" &&
        !u.concealed &&
        u.kind !== "monster_web" &&
        u.kind !== "authored_object",
    );
  }, [units]);

  const meshRef = useRef<THREE.InstancedMesh>(null);
  const dummy = useMemo(() => new THREE.Object3D(), []);

  useLayoutEffect(() => {
    const mesh = meshRef.current;
    if (!mesh) return;
    mesh.layers.set(GROUND_LAYER);
    let idx = 0;
    for (const prop of props) {
      const { w, h } = footprintSize(prop);
      const cx = prop.position.x + (w - 1) / 2;
      const cy = prop.position.y + (h - 1) / 2;
      const [wx, , wz] = gridToWorld(cx, cy, width, height);
      const radius = Math.max(w, h) * TILE_SIZE * 0.92;
      const hidden =
        visibleSet !== null && !visibleSet.has(`${prop.position.x},${prop.position.y}`);
      const scale = hidden ? radius * 0.85 : radius;
      dummy.position.set(wx, 0.012, wz);
      dummy.rotation.set(-Math.PI / 2, 0, 0);
      dummy.scale.set(scale, scale, 1);
      dummy.updateMatrix();
      mesh.setMatrixAt(idx, dummy.matrix);
      idx += 1;
    }
    mesh.count = idx;
    mesh.instanceMatrix.needsUpdate = true;
  }, [props, width, height, visibleSet, dummy]);

  if (props.length === 0) return null;

  return (
    <instancedMesh
      ref={meshRef}
      args={[undefined, undefined, Math.max(1, props.length)]}
      renderOrder={1}
      raycast={() => {}}
    >
      <planeGeometry args={[1, 1]} />
      <meshBasicMaterial
        map={aoTex}
        transparent
        opacity={opacity}
        depthWrite={false}
        polygonOffset
        polygonOffsetFactor={-1}
      />
    </instancedMesh>
  );
}

function PaintedTileLoader({
  url,
  onReady,
}: {
  url: string;
  onReady: (tex: THREE.Texture) => void;
}) {
  const loaded = useLoader(THREE.TextureLoader, url);
  useEffect(() => {
    const cloned = loaded.clone();
    cloned.wrapS = THREE.RepeatWrapping;
    cloned.wrapT = THREE.RepeatWrapping;
    cloned.colorSpace = THREE.SRGBColorSpace;
    cloned.magFilter = THREE.LinearFilter;
    cloned.minFilter = THREE.LinearMipmapLinearFilter;
    cloned.generateMipmaps = true;
    cloned.needsUpdate = true;
    onReady(cloned);
    return () => {
      cloned.dispose();
    };
  }, [loaded, onReady]);
  return null;
}

export interface TerrainGroundProps {
  width: number;
  height: number;
  look: LookConfig;
  profileId: AmbientProfileId;
  units: Unit[];
  reachable: Vec2[];
  deployment: Vec2[];
  ability: Vec2[];
  cover: Vec2[];
  water: Vec2[];
  elevation: Vec2[];
  difficult: Vec2[];
  voidTiles: Vec2[];
  visibleTiles: Vec2[] | null | undefined;
  discoveredTiles: Vec2[];
  supportHeights?: Record<string, number>;
  hoveredTile: Vec2 | null;
  hoverInteractive: boolean;
  hasSelection: boolean;
  armedActionId?: string | null;
  groundTextureUrl?: string | null;
}

export function TerrainGround({
  width,
  height,
  look,
  profileId,
  units,
  reachable,
  deployment,
  ability,
  cover,
  water,
  elevation,
  difficult,
  voidTiles,
  visibleTiles,
  discoveredTiles,
  supportHeights,
  hoveredTile,
  hoverInteractive,
  hasSelection,
  armedActionId,
  groundTextureUrl,
}: TerrainGroundProps) {
  const [rawAlbedo, rawNormal, rawRoughHeight] = useLoader(THREE.TextureLoader, [
    ALBEDO_ATLAS_URL,
    NORMAL_ATLAS_URL,
    ROUGH_HEIGHT_ATLAS_URL,
  ]);

  const atlases = useMemo(() => {
    const prep = (src: THREE.Texture, isSrgb: boolean) => {
      const tex = src.clone();
      tex.wrapS = THREE.ClampToEdgeWrapping;
      tex.wrapT = THREE.ClampToEdgeWrapping;
      tex.colorSpace = isSrgb ? THREE.SRGBColorSpace : THREE.NoColorSpace;
      tex.magFilter = THREE.LinearFilter;
      tex.minFilter = THREE.LinearMipmapLinearFilter;
      tex.generateMipmaps = true;
      tex.anisotropy = 4;
      tex.needsUpdate = true;
      return tex;
    };
    return {
      albedo: prep(rawAlbedo, true),
      normal: prep(rawNormal, false),
      roughHeight: prep(rawRoughHeight, false),
    };
  }, [rawAlbedo, rawNormal, rawRoughHeight]);

  useLayoutEffect(() => {
    return () => {
      atlases.albedo.dispose();
      atlases.normal.dispose();
      atlases.roughHeight.dispose();
    };
  }, [atlases]);

  // Fallback 1×1 dummy texture when no painted adventure tile URL is set.
  const dummyPaintedTex = useMemo(() => {
    const data = new Uint8Array([64, 54, 44, 255]);
    const tex = new THREE.DataTexture(data, 1, 1, THREE.RGBAFormat);
    tex.colorSpace = THREE.SRGBColorSpace;
    tex.needsUpdate = true;
    return tex;
  }, []);
  useLayoutEffect(() => () => dummyPaintedTex.dispose(), [dummyPaintedTex]);

  const paintedTexRef = useRef<{ url: string; tex: THREE.Texture } | null>(null);
  const paintedVersionRef = useRef(0);
  const surfaceVersionRef = useRef(0);
  const lastBakeKeyRef = useRef("");
  const isInterior = profileId === "interior-dim";

  const bakeTargets = useMemo(() => {
    const opts: THREE.RenderTargetOptions = {
      minFilter: THREE.LinearMipmapLinearFilter,
      magFilter: THREE.LinearFilter,
      format: THREE.RGBAFormat,
      type: THREE.UnsignedByteType,
      generateMipmaps: true,
      depthBuffer: false,
      stencilBuffer: false,
    };
    const albedoRough = new THREE.WebGLRenderTarget(768, 768, opts);
    const normalPuddle = new THREE.WebGLRenderTarget(768, 768, opts);
    albedoRough.texture.wrapS = THREE.ClampToEdgeWrapping;
    albedoRough.texture.wrapT = THREE.ClampToEdgeWrapping;
    albedoRough.texture.colorSpace = THREE.NoColorSpace;
    normalPuddle.texture.wrapS = THREE.ClampToEdgeWrapping;
    normalPuddle.texture.wrapT = THREE.ClampToEdgeWrapping;
    normalPuddle.texture.colorSpace = THREE.NoColorSpace;
    const quadGeo = new THREE.PlaneGeometry(2, 2);
    const quadCam = new THREE.OrthographicCamera(-1, 1, 1, -1, 0, 1);
    const quadScene = new THREE.Scene();
    return { albedoRough, normalPuddle, quadGeo, quadCam, quadScene };
  }, []);

  useLayoutEffect(() => {
    return () => {
      bakeTargets.albedoRough.dispose();
      bakeTargets.normalPuddle.dispose();
      bakeTargets.quadGeo.dispose();
    };
  }, [bakeTargets]);

  // 1. Per-tile surface metadata DataTexture (NearestFilter):
  //    R = surface ID 0..5, G = wetness boost, B = void cutout, A = deployment slot
  const surfaceMap = useMemo(() => {
    const data = new Uint8Array(width * height * 4);
    const tex = new THREE.DataTexture(data, width, height, THREE.RGBAFormat);
    tex.minFilter = THREE.NearestFilter;
    tex.magFilter = THREE.NearestFilter;
    tex.wrapS = THREE.ClampToEdgeWrapping;
    tex.wrapT = THREE.ClampToEdgeWrapping;
    tex.generateMipmaps = false;
    return tex;
  }, [width, height]);
  useLayoutEffect(() => () => surfaceMap.dispose(), [surfaceMap]);

  // 2. Padded (width+2 x height+2) bilinear isoline field DataTexture:
  //    R = reachable, G = deployment, B = ability/AoE, A = cover
  const rangeTex = useMemo(() => {
    const pw = width + 2;
    const ph = height + 2;
    const data = new Uint8Array(pw * ph * 4);
    const tex = new THREE.DataTexture(data, pw, ph, THREE.RGBAFormat);
    tex.minFilter = THREE.LinearFilter;
    tex.magFilter = THREE.LinearFilter;
    tex.wrapS = THREE.ClampToEdgeWrapping;
    tex.wrapT = THREE.ClampToEdgeWrapping;
    tex.generateMipmaps = false;
    return tex;
  }, [width, height]);
  useLayoutEffect(() => () => rangeTex.dispose(), [rangeTex]);

  // 3. Padded (width+2 x height+2) bilinear Fog of War visibility DataTexture:
  //    R = currently visible, G = discovered terrain memory
  const visTex = useMemo(() => {
    const pw = width + 2;
    const ph = height + 2;
    const data = new Uint8Array(pw * ph * 4);
    const tex = new THREE.DataTexture(data, pw, ph, THREE.RGBAFormat);
    tex.minFilter = THREE.LinearFilter;
    tex.magFilter = THREE.LinearFilter;
    tex.wrapS = THREE.ClampToEdgeWrapping;
    tex.wrapT = THREE.ClampToEdgeWrapping;
    tex.generateMipmaps = false;
    return tex;
  }, [width, height]);
  useLayoutEffect(() => () => visTex.dispose(), [visTex]);

  // 4. Padded (width+2 x height+2) bilinear reflective water mask DataTexture (R = water_tiles).
  const waterTex = useMemo(() => {
    const pw = width + 2;
    const ph = height + 2;
    const data = new Uint8Array(pw * ph * 4);
    const tex = new THREE.DataTexture(data, pw, ph, THREE.RGBAFormat);
    tex.minFilter = THREE.LinearFilter;
    tex.magFilter = THREE.LinearFilter;
    tex.wrapS = THREE.ClampToEdgeWrapping;
    tex.wrapT = THREE.ClampToEdgeWrapping;
    tex.generateMipmaps = false;
    return tex;
  }, [width, height]);
  useLayoutEffect(() => () => waterTex.dispose(), [waterTex]);

  // DataTextures and shader uniforms are imperative WebGL GPU buffers, not React state.
  /* eslint-disable react-hooks/immutability */
  // Populate uSurfaceMap from shared deterministic surface classifier.
  useEffect(() => {
    const data = surfaceMap.image.data as Uint8Array;
    const voidSet = new Set(voidTiles.map((t) => `${t.x},${t.y}`));
    const deploySet = new Set(deployment.map((t) => `${t.x},${t.y}`));
    const { surfaceIds, wetBoosts } = buildSurfaceGrid({
      width,
      height,
      isInterior,
      water,
      elevation,
      difficult,
      voidTiles,
      units,
      supportHeights,
    });

    for (let y = 0; y < height; y += 1) {
      for (let x = 0; x < width; x += 1) {
        const key = `${x},${y}`;
        const cellIdx = y * width + x;
        const idx = cellIdx * 4;
        data[idx] = Math.round((surfaceIds[cellIdx] / 5) * 255);
        data[idx + 1] = Math.round(wetBoosts[cellIdx] * 255);
        data[idx + 2] = voidSet.has(key) ? 255 : 0;
        data[idx + 3] = deploySet.has(key) ? 255 : 0;
      }
    }
    surfaceMap.needsUpdate = true;
    surfaceVersionRef.current += 1;
  }, [
    surfaceMap,
    width,
    height,
    water,
    elevation,
    difficult,
    voidTiles,
    deployment,
    supportHeights,
    units,
    isInterior,
  ]);

  // Populate uRangeTex (padded by 1 border texel of 0 so contours always close cleanly at map borders).
  useEffect(() => {
    const pw = width + 2;
    const data = rangeTex.image.data as Uint8Array;
    data.fill(0);

    const mark = (tiles: Vec2[], channel: 0 | 1 | 2 | 3) => {
      for (const t of tiles) {
        if (t.x < 0 || t.y < 0 || t.x >= width || t.y >= height) continue;
        const idx = ((t.y + 1) * pw + (t.x + 1)) * 4;
        data[idx + channel] = 255;
      }
    };
    mark(reachable, 0);
    mark(deployment, 1);
    mark(ability, 2);
    mark(cover, 3);
    rangeTex.needsUpdate = true;
  }, [rangeTex, width, height, reachable, deployment, ability, cover]);

  // Populate uVisTex (padded by 1 border texel replicating edge visibility).
  const visibleSet = useMemo(() => {
    if (visibleTiles == null) return null;
    const set = new Set<string>();
    for (const t of visibleTiles) set.add(`${t.x},${t.y}`);
    return set;
  }, [visibleTiles]);

  useEffect(() => {
    const pw = width + 2;
    const ph = height + 2;
    const data = visTex.image.data as Uint8Array;
    if (visibleSet === null) {
      data.fill(255);
      visTex.needsUpdate = true;
      return;
    }
    const discSet = new Set<string>();
    for (const t of discoveredTiles) discSet.add(`${t.x},${t.y}`);

    for (let py = 0; py < ph; py += 1) {
      const sy = Math.min(height - 1, Math.max(0, py - 1));
      for (let px = 0; px < pw; px += 1) {
        const sx = Math.min(width - 1, Math.max(0, px - 1));
        const key = `${sx},${sy}`;
        const vis = visibleSet.has(key);
        const disc = vis || discSet.has(key);
        const idx = (py * pw + px) * 4;
        data[idx] = vis ? 255 : 0;
        data[idx + 1] = disc ? 255 : 0;
        data[idx + 2] = 0;
        data[idx + 3] = 255;
      }
    }
    visTex.needsUpdate = true;
  }, [visTex, width, height, visibleSet, discoveredTiles]);

  // Populate uWaterTex (replicates edge water cells so flooded rooms/rivers flow naturally into edgeVoid).
  useEffect(() => {
    const pw = width + 2;
    const ph = height + 2;
    const data = waterTex.image.data as Uint8Array;
    if (water.length === 0) {
      data.fill(0);
      waterTex.needsUpdate = true;
      return;
    }
    const waterSet = new Set(water.map((t) => `${t.x},${t.y}`));
    for (let py = 0; py < ph; py += 1) {
      const sy = Math.min(height - 1, Math.max(0, py - 1));
      for (let px = 0; px < pw; px += 1) {
        const sx = Math.min(width - 1, Math.max(0, px - 1));
        const has = waterSet.has(`${sx},${sy}`);
        const idx = (py * pw + px) * 4;
        data[idx] = has ? 255 : 0;
        data[idx + 1] = 0;
        data[idx + 2] = 0;
        data[idx + 3] = 255;
      }
    }
    waterTex.needsUpdate = true;
  }, [waterTex, width, height, water]);

  // Offscreen static PBR bake material (re-runs only when map surface or terrain look knobs change).
  const { material: bakeMaterial, uniforms: bakeUniforms } = useMemo(
    () =>
      createTerrainBakeMaterial({
        albedoAtlas: atlases.albedo,
        normalAtlas: atlases.normal,
        roughHeightAtlas: atlases.roughHeight,
        surfaceMap,
        paintedTileMap: dummyPaintedTex,
        width,
        height,
        look,
      }),
    // eslint-disable-next-line react-hooks/exhaustive-deps
    [atlases, surfaceMap, dummyPaintedTex, width, height],
  );

  useLayoutEffect(() => {
    const quad = new THREE.Mesh(bakeTargets.quadGeo, bakeMaterial);
    bakeTargets.quadScene.add(quad);
    lastBakeKeyRef.current = "";
    return () => {
      bakeTargets.quadScene.remove(quad);
      bakeMaterial.dispose();
    };
  }, [bakeTargets, bakeMaterial]);

  // Create lean runtime CSM PBR terrain material sampling the baked maps.
  const { material, uniforms } = useMemo(
    () =>
      createTerrainGroundMaterial({
        bakedAlbedoRough: bakeTargets.albedoRough.texture,
        bakedNormalPuddle: bakeTargets.normalPuddle.texture,
        noiseTex: getSharedSeamlessNoiseTexture(),
        surfaceMap,
        rangeTex,
        visTex,
        waterTex,
        width,
        height,
        look,
      }),
    // Only recreate material if map dimensions or base targets change; look values update in useFrame.
    // eslint-disable-next-line react-hooks/exhaustive-deps
    [bakeTargets, surfaceMap, rangeTex, visTex, waterTex, width, height],
  );

  useLayoutEffect(() => {
    return () => {
      material.dispose();
    };
  }, [material]);

  const meshRef = useRef<THREE.Mesh>(null);
  useLayoutEffect(() => {
    if (meshRef.current) meshRef.current.layers.set(GROUND_LAYER);
  }, []);

  // Run one-time offscreen bake when static terrain inputs change, then sync cheap per-frame uniforms.
  useFrame(({ gl, clock }) => {
    const matchedPainted =
      groundTextureUrl && paintedTexRef.current?.url === groundTextureUrl
        ? paintedTexRef.current.tex
        : null;
    const waitingForPainted = Boolean(groundTextureUrl && !matchedPainted);
    const hasPainted = Boolean(matchedPainted);
    const bakeKey = [
      surfaceVersionRef.current,
      hasPainted ? paintedVersionRef.current : 0,
      width,
      height,
      isInterior ? 1 : 0,
      look.ground.marginTiles,
      look.ground.textureRepeatTiles,
      look.ground.borderWarpTiles,
      look.ground.borderBlendTiles,
      look.ground.macroVariation[0],
      look.ground.macroVariation[1],
      look.ground.puddleRoughness,
      look.palette.edgeVoid,
    ].join("|");

    if (!waitingForPainted && bakeKey !== lastBakeKeyRef.current) {
      lastBakeKeyRef.current = bakeKey;
      bakeUniforms.uMapSize.value.set(width, height);
      bakeUniforms.uMarginTiles.value = look.ground.marginTiles;
      bakeUniforms.uTexRepeatTiles.value = look.ground.textureRepeatTiles;
      bakeUniforms.uBorderWarpTiles.value = look.ground.borderWarpTiles;
      bakeUniforms.uBorderBlendTiles.value = look.ground.borderBlendTiles;
      bakeUniforms.uMacroVar.value.set(
        look.ground.macroVariation[0],
        look.ground.macroVariation[1],
      );
      bakeUniforms.uPuddleRoughness.value = look.ground.puddleRoughness;
      bakeUniforms.uIsInterior.value = isInterior ? 1 : 0;
      bakeUniforms.uEdgeVoidColor.value.set(look.palette.edgeVoid);
      if (matchedPainted) {
        bakeUniforms.uPaintedTileMap.value = matchedPainted;
        bakeUniforms.uHasPaintedTile.value = 1;
      } else {
        bakeUniforms.uPaintedTileMap.value = dummyPaintedTex;
        bakeUniforms.uHasPaintedTile.value = 0;
      }

      const prevTarget = gl.getRenderTarget();
      const prevAutoClear = gl.autoClear;
      gl.autoClear = true;

      bakeUniforms.uBakePass.value = 0;
      gl.setRenderTarget(bakeTargets.albedoRough);
      gl.render(bakeTargets.quadScene, bakeTargets.quadCam);

      bakeUniforms.uBakePass.value = 1;
      gl.setRenderTarget(bakeTargets.normalPuddle);
      gl.render(bakeTargets.quadScene, bakeTargets.quadCam);

      gl.setRenderTarget(prevTarget);
      gl.autoClear = prevAutoClear;
    }

    uniforms.uTime.value = getVisualTime(clock.elapsedTime);
    uniforms.uMarginTiles.value = look.ground.marginTiles;
    uniforms.uCloudStrength.value = look.light.cloudShadowStrength;
    uniforms.uCloudSpeed.value = look.light.cloudShadowSpeed;
    uniforms.uFogEnabled.value = visibleTiles != null ? 1 : 0;
    uniforms.uHasWater.value = water.length > 0 ? 1 : 0;
    uniforms.uIsInterior.value = isInterior ? 1 : 0;
    uniforms.uPuddleRoughness.value = look.ground.puddleRoughness;
    uniforms.uWaterRippleSpeed.value = look.water.rippleSpeed;
    uniforms.uWaterReflectivity.value = look.water.reflectivity;
    uniforms.uWeatherRipple.value = look.weather.rippleStrength;
    uniforms.uWeatherWetness.value = look.weather.wetnessBoost;

    uniforms.uEdgeVoidColor.value.set(look.palette.edgeVoid);
    uniforms.uWaterColor.value.set(look.palette.water);
    uniforms.uSkyReflectColor.value.set(look.light.hemi.sky);
    uniforms.uMoveColor.value.set(look.palette.movement);
    uniforms.uSelectionColor.value.set(look.palette.selection);
    uniforms.uAbilityColor.value.set(abilityOverlayColor(armedActionId, look));
    uniforms.uCoverColor.value.set(look.palette.stone);
    uniforms.uFogTint.value.set(look.overlays.fog.hiddenTint);

    uniforms.uMoveOutlineW.value = look.overlays.moveOutlineWidthTiles;
    uniforms.uMoveFillAlpha.value = look.overlays.moveFillAlpha;
    uniforms.uMoveEdgeBand.value = look.overlays.moveEdgeBandTiles;
    uniforms.uGridWidth.value = look.overlays.gridWidthTiles;
    uniforms.uGridOpacitySelecting.value = look.overlays.gridOpacitySelecting;
    uniforms.uGridOpacityCursor.value = look.overlays.gridOpacityCursor;
    uniforms.uGridCursorRadius.value = look.overlays.gridCursorRadiusTiles;
    uniforms.uHasSelection.value = hasSelection ? 1 : 0;
    if (hoveredTile) {
      uniforms.uHoverTile.value.set(hoveredTile.x, hoveredTile.y);
    } else {
      uniforms.uHoverTile.value.set(-10, -10);
    }
    uniforms.uHoverInteractive.value = hoverInteractive ? 1 : 0;

    uniforms.uFogHiddenVal.value = look.overlays.fog.hiddenValue;
    uniforms.uFogHiddenDesat.value = look.overlays.fog.hiddenDesat;
    uniforms.uFogHiddenMax.value = look.overlays.fog.hiddenMaxBrightness;
    uniforms.uFogEdgeSoft.value = look.overlays.fog.edgeSoftnessTiles;
  });
  /* eslint-enable react-hooks/immutability */

  const totalW = (width + look.ground.marginTiles * 2) * TILE_SIZE;
  const totalH = (height + look.ground.marginTiles * 2) * TILE_SIZE;

  const handlePaintedReady = useMemo(
    () => (tex: THREE.Texture) => {
      if (!groundTextureUrl) return;
      paintedTexRef.current = { url: groundTextureUrl, tex };
      paintedVersionRef.current += 1;
    },
    [groundTextureUrl],
  );

  return (
    <group name="terrain-ground-root">
      {groundTextureUrl ? (
        <Suspense fallback={<group userData={{ assetPending: true }} />}>
          <PaintedTileLoader url={groundTextureUrl} onReady={handlePaintedReady} />
        </Suspense>
      ) : null}
      <mesh
        ref={meshRef}
        position={[0, 0, 0]}
        rotation={[-Math.PI / 2, 0, 0]}
        material={material}
        receiveShadow
        raycast={() => {}}
      >
        <planeGeometry args={[totalW, totalH, 32, 32]} />
      </mesh>
      <PropGroundDecals
        units={units}
        width={width}
        height={height}
        opacity={look.ground.propAoOpacity}
        visibleSet={visibleSet}
      />
    </group>
  );
}

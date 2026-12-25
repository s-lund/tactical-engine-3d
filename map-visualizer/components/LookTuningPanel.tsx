"use client";

import { button, folder, Leva, useControls } from "leva";
import { useEffect, useState } from "react";
import {
  AMBIENT_PROFILES,
  LOOK,
  LOOK_PRESETS,
  resetLookOverrides,
  serializeLookOverrides,
  setLookValueByPath,
  setRuntimePreset,
  setRuntimeProfile,
  type AmbientProfileId,
} from "@/lib/look.config";

interface FrameStats {
  fps: number;
  avgMs: number;
  p95Ms: number;
}

function FrameTimeReadout() {
  const [stats, setStats] = useState<FrameStats>({ fps: 0, avgMs: 0, p95Ms: 0 });

  useEffect(() => {
    let rafId = 0;
    let last = performance.now();
    const samples: number[] = [];
    let lastPublish = last;

    const tick = (now: number) => {
      const dt = now - last;
      last = now;
      if (dt > 0 && dt < 250) {
        samples.push(dt);
        if (samples.length > 60) samples.shift();
      }
      if (now - lastPublish >= 250 && samples.length > 0) {
        lastPublish = now;
        const avg = samples.reduce((sum, v) => sum + v, 0) / samples.length;
        const sorted = [...samples].sort((a, b) => a - b);
        const p95 = sorted[Math.min(sorted.length - 1, Math.floor(sorted.length * 0.95))];
        setStats({
          fps: avg > 0 ? Math.round(1000 / avg) : 0,
          avgMs: Number(avg.toFixed(1)),
          p95Ms: Number(p95.toFixed(1)),
        });
      }
      rafId = window.requestAnimationFrame(tick);
    };

    rafId = window.requestAnimationFrame(tick);
    return () => window.cancelAnimationFrame(rafId);
  }, []);

  return (
    <div
      data-testid="tune-frame-stats"
      className="pointer-events-none fixed bottom-3 left-3 z-[9999] border border-[#3A3128] bg-[#15120F]/90 px-2.5 py-1.5 font-mono text-xs tabular-nums text-[#D9CDB1]"
    >
      {stats.fps} fps · avg {stats.avgMs} ms · p95 {stats.p95Ms} ms
    </div>
  );
}

function liveHandler<T>(path: string) {
  return (value: T, _inputPath: string, context?: { initial?: boolean }) => {
    if (context?.initial) return;
    setLookValueByPath(path, value);
  };
}

export function LookTuningPanel() {
  const [notice, setNotice] = useState<string | null>(null);

  useControls("Drowned Borderland", {
    preset: {
      value: "default",
      options: Object.keys(LOOK_PRESETS),
      onChange: (value: string, _p: string, ctx?: { initial?: boolean }) => {
        if (ctx?.initial) return;
        setRuntimePreset(value === "default" ? null : value);
      },
    },
    ambientProfile: {
      value: "auto",
      options: ["auto", ...(Object.keys(AMBIENT_PROFILES) as AmbientProfileId[])],
      onChange: (value: string, _p: string, ctx?: { initial?: boolean }) => {
        if (ctx?.initial) return;
        setRuntimeProfile(value === "auto" ? null : (value as AmbientProfileId));
      },
    },
    "Copy config": button(() => {
      const text = serializeLookOverrides();
      if (typeof navigator !== "undefined" && navigator.clipboard?.writeText) {
        void navigator.clipboard.writeText(text).then(
          () => setNotice("Copied LOOK_OVERRIDES to clipboard."),
          () => {
            console.info(text);
            setNotice("Clipboard blocked — dumped LOOK_OVERRIDES to console.");
          },
        );
      } else {
        console.info(text);
        setNotice("Dumped LOOK_OVERRIDES to console.");
      }
    }),
    "Reset overrides": button(() => {
      resetLookOverrides();
      setNotice("Reset all live look overrides.");
    }),
    "Phase 1 · Renderer & Light": folder(
      {
        toneMapping: {
          value: LOOK.renderer.toneMapping,
          options: ["AGX", "ACES_FILMIC"],
          onChange: liveHandler<string>("renderer.toneMapping"),
        },
        exposure: {
          value: LOOK.renderer.exposure,
          min: 0.4,
          max: 1.8,
          step: 0.01,
          onChange: liveHandler<number>("renderer.exposure"),
        },
        dprMax: {
          value: LOOK.renderer.dprMax,
          min: 1,
          max: 2,
          step: 0.05,
          onChange: liveHandler<number>("renderer.dprMax"),
        },
        keyColor: {
          value: LOOK.light.key.color,
          onChange: liveHandler<string>("light.key.color"),
        },
        keyIntensity: {
          value: LOOK.light.key.intensity,
          min: 0,
          max: 4,
          step: 0.05,
          onChange: liveHandler<number>("light.key.intensity"),
        },
        keyAzimuthDeg: {
          value: LOOK.light.key.azimuthDeg,
          min: 0,
          max: 360,
          step: 1,
          onChange: liveHandler<number>("light.key.azimuthDeg"),
        },
        keyElevationDeg: {
          value: LOOK.light.key.elevationDeg,
          min: 10,
          max: 85,
          step: 1,
          onChange: liveHandler<number>("light.key.elevationDeg"),
        },
        hemiSky: {
          value: LOOK.light.hemi.sky,
          onChange: liveHandler<string>("light.hemi.sky"),
        },
        hemiGround: {
          value: LOOK.light.hemi.ground,
          onChange: liveHandler<string>("light.hemi.ground"),
        },
        hemiIntensity: {
          value: LOOK.light.hemi.intensity,
          min: 0,
          max: 2,
          step: 0.02,
          onChange: liveHandler<number>("light.hemi.intensity"),
        },
        torchIntensity: {
          value: LOOK.light.torch.intensity,
          min: 0,
          max: 30,
          step: 0.5,
          onChange: liveHandler<number>("light.torch.intensity"),
        },
        torchDistance: {
          value: LOOK.light.torch.distanceTiles,
          min: 2,
          max: 12,
          step: 0.5,
          onChange: liveHandler<number>("light.torch.distanceTiles"),
        },
        spriteLightFloor: {
          value: LOOK.light.spriteLightFloor,
          min: 0.1,
          max: 1.0,
          step: 0.02,
          onChange: liveHandler<number>("light.spriteLightFloor"),
        },
        cloudShadowStrength: {
          value: LOOK.light.cloudShadowStrength,
          min: 0,
          max: 0.5,
          step: 0.01,
          onChange: liveHandler<number>("light.cloudShadowStrength"),
        },
      },
      { collapsed: true },
    ),
    "Phase 1 · Post-Processing": folder(
      {
        aoEnabled: {
          value: LOOK.post.ao.enabled,
          onChange: liveHandler<boolean>("post.ao.enabled"),
        },
        aoRadius: {
          value: LOOK.post.ao.radiusTiles,
          min: 0.1,
          max: 2,
          step: 0.05,
          onChange: liveHandler<number>("post.ao.radiusTiles"),
        },
        aoIntensity: {
          value: LOOK.post.ao.intensity,
          min: 0,
          max: 5,
          step: 0.1,
          onChange: liveHandler<number>("post.ao.intensity"),
        },
        bloomThreshold: {
          value: LOOK.post.bloom.threshold,
          min: 0.5,
          max: 2.0,
          step: 0.05,
          onChange: liveHandler<number>("post.bloom.threshold"),
        },
        bloomIntensity: {
          value: LOOK.post.bloom.intensity,
          min: 0,
          max: 2,
          step: 0.05,
          onChange: liveHandler<number>("post.bloom.intensity"),
        },
        saturation: {
          value: LOOK.post.grade.saturation,
          min: 0.2,
          max: 1.4,
          step: 0.02,
          onChange: liveHandler<number>("post.grade.saturation"),
        },
        contrast: {
          value: LOOK.post.grade.contrast,
          min: 0,
          max: 0.4,
          step: 0.01,
          onChange: liveHandler<number>("post.grade.contrast"),
        },
        blackLift: {
          value: LOOK.post.grade.blackLift,
          min: 0,
          max: 0.08,
          step: 0.002,
          onChange: liveHandler<number>("post.grade.blackLift"),
        },
        shadowTint: {
          value: LOOK.post.grade.shadowTint,
          onChange: liveHandler<string>("post.grade.shadowTint"),
        },
        shadowTintAmt: {
          value: LOOK.post.grade.shadowTintAmt,
          min: 0,
          max: 0.4,
          step: 0.01,
          onChange: liveHandler<number>("post.grade.shadowTintAmt"),
        },
        highlightTint: {
          value: LOOK.post.grade.highlightTint,
          onChange: liveHandler<string>("post.grade.highlightTint"),
        },
        highlightTintAmt: {
          value: LOOK.post.grade.highlightTintAmt,
          min: 0,
          max: 0.4,
          step: 0.01,
          onChange: liveHandler<number>("post.grade.highlightTintAmt"),
        },
        vignetteOffset: {
          value: LOOK.post.vignette.offset,
          min: 0.1,
          max: 0.8,
          step: 0.02,
          onChange: liveHandler<number>("post.vignette.offset"),
        },
        vignetteDarkness: {
          value: LOOK.post.vignette.darkness,
          min: 0,
          max: 1.0,
          step: 0.02,
          onChange: liveHandler<number>("post.vignette.darkness"),
        },
        grainOpacity: {
          value: LOOK.post.grain.opacity,
          min: 0,
          max: 0.2,
          step: 0.005,
          onChange: liveHandler<number>("post.grain.opacity"),
        },
      },
      { collapsed: true },
    ),
    "Phase 2 · Ground & World": folder(
      {
        textureRepeatTiles: {
          value: LOOK.ground.textureRepeatTiles,
          min: 1,
          max: 6,
          step: 0.25,
          onChange: liveHandler<number>("ground.textureRepeatTiles"),
        },
        borderWarpTiles: {
          value: LOOK.ground.borderWarpTiles,
          min: 0,
          max: 0.8,
          step: 0.02,
          onChange: liveHandler<number>("ground.borderWarpTiles"),
        },
        borderBlendTiles: {
          value: LOOK.ground.borderBlendTiles,
          min: 0.05,
          max: 0.6,
          step: 0.02,
          onChange: liveHandler<number>("ground.borderBlendTiles"),
        },
        propAoOpacity: {
          value: LOOK.ground.propAoOpacity,
          min: 0,
          max: 0.9,
          step: 0.02,
          onChange: liveHandler<number>("ground.propAoOpacity"),
        },
        puddleRoughness: {
          value: LOOK.ground.puddleRoughness,
          min: 0.02,
          max: 0.5,
          step: 0.02,
          onChange: liveHandler<number>("ground.puddleRoughness"),
        },
        mistOpacity: {
          value: LOOK.ground.mist.opacity,
          min: 0,
          max: 0.35,
          step: 0.01,
          onChange: liveHandler<number>("ground.mist.opacity"),
        },
        windAmplitudeTiles: {
          value: LOOK.ground.windAmplitudeTiles,
          min: 0,
          max: 0.08,
          step: 0.002,
          onChange: liveHandler<number>("ground.windAmplitudeTiles"),
        },
      },
      { collapsed: true },
    ),
    "Phase 3 · Overlays & Fog": folder(
      {
        moveOutlineWidth: {
          value: LOOK.overlays.moveOutlineWidthTiles,
          min: 0.02,
          max: 0.14,
          step: 0.005,
          onChange: liveHandler<number>("overlays.moveOutlineWidthTiles"),
        },
        moveFillAlpha: {
          value: LOOK.overlays.moveFillAlpha,
          min: 0,
          max: 0.25,
          step: 0.01,
          onChange: liveHandler<number>("overlays.moveFillAlpha"),
        },
        gridOpacitySelecting: {
          value: LOOK.overlays.gridOpacitySelecting,
          min: 0,
          max: 0.35,
          step: 0.01,
          onChange: liveHandler<number>("overlays.gridOpacitySelecting"),
        },
        gridOpacityCursor: {
          value: LOOK.overlays.gridOpacityCursor,
          min: 0,
          max: 0.5,
          step: 0.01,
          onChange: liveHandler<number>("overlays.gridOpacityCursor"),
        },
        fogHiddenValue: {
          value: LOOK.overlays.fog.hiddenValue,
          min: 0.05,
          max: 0.4,
          step: 0.01,
          onChange: liveHandler<number>("overlays.fog.hiddenValue"),
        },
        fogHiddenDesat: {
          value: LOOK.overlays.fog.hiddenDesat,
          min: 0.3,
          max: 1.0,
          step: 0.02,
          onChange: liveHandler<number>("overlays.fog.hiddenDesat"),
        },
        fogEdgeSoftness: {
          value: LOOK.overlays.fog.edgeSoftnessTiles,
          min: 0.1,
          max: 0.5,
          step: 0.02,
          onChange: liveHandler<number>("overlays.fog.edgeSoftnessTiles"),
        },
        fogMistOpacity: {
          value: LOOK.overlays.fog.mistOpacity,
          min: 0,
          max: 0.5,
          step: 0.02,
          onChange: liveHandler<number>("overlays.fog.mistOpacity"),
        },
      },
      { collapsed: true },
    ),
    "Phase 4 · Units": folder(
      {
        defaultOrthoZoom: {
          value: LOOK.units.defaultOrthoZoom,
          min: 18,
          max: 44,
          step: 1,
          onChange: liveHandler<number>("units.defaultOrthoZoom"),
        },
        mediumHeightTiles: {
          value: LOOK.units.mediumHeightTiles,
          min: 1.0,
          max: 2.0,
          step: 0.05,
          onChange: liveHandler<number>("units.mediumHeightTiles"),
        },
        largeHeightFactor: {
          value: LOOK.units.largeHeightFactor,
          min: 1.2,
          max: 2.2,
          step: 0.05,
          onChange: liveHandler<number>("units.largeHeightFactor"),
        },
        outlinePx: {
          value: LOOK.units.outlinePx,
          min: 0,
          max: 3.5,
          step: 0.1,
          onChange: liveHandler<number>("units.outlinePx"),
        },
        outlineAlpha: {
          value: LOOK.units.outlineAlpha,
          min: 0,
          max: 1,
          step: 0.05,
          onChange: liveHandler<number>("units.outlineAlpha"),
        },
        teamRimAmount: {
          value: LOOK.units.teamRimAmount,
          min: 0,
          max: 0.4,
          step: 0.02,
          onChange: liveHandler<number>("units.teamRimAmount"),
        },
        blobShadowOpacity: {
          value: LOOK.units.blobShadow.opacity,
          min: 0,
          max: 0.9,
          step: 0.02,
          onChange: liveHandler<number>("units.blobShadow.opacity"),
        },
        breatheAmp: {
          value: LOOK.units.breatheAmp,
          min: 0,
          max: 0.04,
          step: 0.002,
          onChange: liveHandler<number>("units.breatheAmp"),
        },
      },
      { collapsed: true },
    ),
    "Phase 5 · Combat Juice": folder(
      {
        hitStopMs: {
          value: LOOK.juice.hitStopMs,
          min: 0,
          max: 160,
          step: 5,
          onChange: liveHandler<number>("juice.hitStopMs"),
        },
        critHitStopMs: {
          value: LOOK.juice.critHitStopMs,
          min: 0,
          max: 240,
          step: 5,
          onChange: liveHandler<number>("juice.critHitStopMs"),
        },
        shakeMaxPx: {
          value: LOOK.juice.shake.maxOffsetPx,
          min: 0,
          max: 14,
          step: 0.5,
          onChange: liveHandler<number>("juice.shake.maxOffsetPx"),
        },
        critZoom: {
          value: LOOK.juice.camera.critZoom,
          min: 0,
          max: 0.14,
          step: 0.01,
          onChange: liveHandler<number>("juice.camera.critZoom"),
        },
      },
      { collapsed: true },
    ),
    "Phase 6 · UI Chrome": folder(
      {
        panelStyle: {
          value: LOOK.ui.panelStyle,
          options: ["smoked-vellum", "borderland-stone"],
          onChange: liveHandler<string>("ui.panelStyle"),
        },
        panelOpacity: {
          value: LOOK.ui.panelOpacity,
          min: 0.65,
          max: 0.98,
          step: 0.01,
          onChange: liveHandler<number>("ui.panelOpacity"),
        },
        grainOpacity: {
          value: LOOK.ui.grainOpacity,
          min: 0,
          max: 0.35,
          step: 0.01,
          onChange: liveHandler<number>("ui.grainOpacity"),
        },
        scrimOpacity: {
          value: LOOK.ui.scrimOpacity,
          min: 0,
          max: 0.95,
          step: 0.02,
          onChange: liveHandler<number>("ui.scrimOpacity"),
        },
      },
      { collapsed: true },
    ),
    "Phase 7 · Audio": folder(
      {
        masterVolume: {
          value: LOOK.audio.masterVolume,
          min: 0,
          max: 1,
          step: 0.05,
          onChange: liveHandler<number>("audio.masterVolume"),
        },
        ambienceVolume: {
          value: LOOK.audio.ambienceVolume,
          min: 0,
          max: 1,
          step: 0.05,
          onChange: liveHandler<number>("audio.ambienceVolume"),
        },
        muted: {
          value: LOOK.audio.muted,
          onChange: liveHandler<boolean>("audio.muted"),
        },
      },
      { collapsed: true },
    ),
    "Phase 8 · Weather, Water & Normals": folder(
      {
        rainIntensity: {
          value: LOOK.weather.rainIntensity,
          min: 0,
          max: 1,
          step: 0.05,
          onChange: liveHandler<number>("weather.rainIntensity"),
        },
        rippleStrength: {
          value: LOOK.weather.rippleStrength,
          min: 0,
          max: 1,
          step: 0.05,
          onChange: liveHandler<number>("weather.rippleStrength"),
        },
        wetnessBoost: {
          value: LOOK.weather.wetnessBoost,
          min: 0,
          max: 1,
          step: 0.05,
          onChange: liveHandler<number>("weather.wetnessBoost"),
        },
        waterRippleSpeed: {
          value: LOOK.water.rippleSpeed,
          min: 0,
          max: 1.5,
          step: 0.05,
          onChange: liveHandler<number>("water.rippleSpeed"),
        },
        waterReflectivity: {
          value: LOOK.water.reflectivity,
          min: 0,
          max: 1,
          step: 0.05,
          onChange: liveHandler<number>("water.reflectivity"),
        },
        spriteNormalsEnabled: {
          value: LOOK.spriteNormals.enabled,
          onChange: liveHandler<boolean>("spriteNormals.enabled"),
        },
        spriteNormalsStrength: {
          value: LOOK.spriteNormals.strength,
          min: 0,
          max: 1.5,
          step: 0.05,
          onChange: liveHandler<number>("spriteNormals.strength"),
        },
      },
      { collapsed: true },
    ),
  });

  useEffect(() => {
    if (!notice) return;
    const id = window.setTimeout(() => setNotice(null), 2600);
    return () => window.clearTimeout(id);
  }, [notice]);

  return (
    <>
      <Leva collapsed={false} oneLineLabels flat />
      <FrameTimeReadout />
      {notice ? (
        <div
          role="status"
          className="fixed bottom-12 left-3 z-[9999] border border-[#C9A24A] bg-[#15120F]/95 px-3 py-1.5 text-xs text-[#D9CDB1]"
        >
          {notice}
        </div>
      ) : null}
    </>
  );
}

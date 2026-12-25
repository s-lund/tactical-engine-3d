"use client";

import { useProgress } from "@react-three/drei";
import { useFrame, useThree } from "@react-three/fiber";
import { N8AOPostPass } from "n8ao";
import {
  BloomEffect,
  EffectComposer,
  EffectPass,
  Pass,
  SMAAEffect,
  SMAAPreset,
  ToneMappingEffect,
  ToneMappingMode,
  VignetteEffect,
} from "postprocessing";
import { useEffect, useRef } from "react";
import * as THREE from "three";

import { TILE_SIZE } from "@/components/GridTiles";
import { GROUND_LAYER, SPRITE_LAYER } from "@/components/LayeredRenderPass";
import type { LookConfig } from "@/lib/look.config";
import { GrimGradeEffect } from "@/lib/shaders/GrimGradeEffect";
import { getVisualTime, isVisualQA } from "@/lib/visualClock";

/**
 * Pass 1: Renders only GROUND_LAYER (0) into the composer's HDR inputBuffer
 * along with its depth texture so N8AO sees ground, walls, pits, and 3D props
 * without ever darkening vertical sprite billboard quads.
 */
class GroundLayerPass extends Pass {
  readonly bgColor = new THREE.Color("#0E0D0C");

  constructor(scene: THREE.Scene, camera: THREE.Camera) {
    super("GroundLayerPass", scene, camera);
    this.needsSwap = false;
  }

  override render(
    renderer: THREE.WebGLRenderer,
    inputBuffer: THREE.WebGLRenderTarget,
  ): void {
    const prevAutoClear = renderer.autoClear;
    const prevBackground = this.scene.background;

    this.scene.background = this.bgColor;
    renderer.autoClear = true;
    this.camera.layers.set(GROUND_LAYER);
    renderer.setRenderTarget(this.renderToScreen ? null : inputBuffer);
    renderer.render(this.scene, this.camera);

    this.scene.background = prevBackground;
    renderer.autoClear = prevAutoClear;
  }
}

/**
 * Pass 3: Renders only SPRITE_LAYER (1) on top of the AO-shaded ground buffer.
 * Clears depth only (never color) and nulls scene.background so WebGLBackground
 * cannot overwrite the ground layer.
 */
class SpriteLayerPass extends Pass {
  constructor(scene: THREE.Scene, camera: THREE.Camera) {
    super("SpriteLayerPass", scene, camera);
    this.needsSwap = false;
  }

  override render(
    renderer: THREE.WebGLRenderer,
    inputBuffer: THREE.WebGLRenderTarget,
  ): void {
    const prevAutoClear = renderer.autoClear;
    const prevBackground = this.scene.background;

    this.scene.background = null;
    renderer.autoClear = false;
    renderer.setRenderTarget(this.renderToScreen ? null : inputBuffer);
    renderer.clear(false, true, false);
    this.camera.layers.set(SPRITE_LAYER);
    renderer.render(this.scene, this.camera);

    this.scene.background = prevBackground;
    renderer.autoClear = prevAutoClear;
    this.camera.layers.enable(GROUND_LAYER);
    this.camera.layers.enable(SPRITE_LAYER);
  }
}

interface ComposerBundle {
  composer: EffectComposer;
  groundPass: GroundLayerPass;
  aoPass: N8AOPostPass | null;
  spritePass: SpriteLayerPass;
  bloomEffect: BloomEffect;
  toneMappingEffect: ToneMappingEffect;
  grimGradeEffect: GrimGradeEffect;
  vignetteEffect: VignetteEffect;
  smaaEffect: SMAAEffect;
}

/**
 * Unified Drowned Borderland post-processing composer replacing bare LayeredRenderPass.
 *
 * Pass chain (priority 1, before SceneReadiness at priority 2):
 *   1. GroundLayerPass (layer 0 -> HDR HalfFloat buffer + depth)
 *   2. N8AOPostPass (ground/3D-only AO, deterministic frame=0 in visualQA)
 *   3. SpriteLayerPass (clear depth -> layer 1 billboards & HDR VFX)
 *   4. EffectPass (Mipmap Bloom > 0.9 -> ToneMapping AgX/ACES -> GrimGrade + 24fps grain -> Vignette)
 *   5. EffectPass (SMAA anti-aliasing -> screen)
 */
export function LayeredComposer({
  look,
  has3DGeometry = true,
}: {
  look: LookConfig;
  has3DGeometry?: boolean;
}) {
  const { gl, scene, camera, size } = useThree();
  const lookRef = useRef(look);
  const has3DRef = useRef(has3DGeometry);
  const bundleRef = useRef<ComposerBundle | null>(null);
  const syncedSizeRef = useRef<{ w: number; h: number }>({ w: 0, h: 0 });
  const hasRenderedOnceRef = useRef(false);

  useEffect(() => {
    lookRef.current = look;
    has3DRef.current = has3DGeometry;
  }, [look, has3DGeometry]);

  // WebGLRenderer toneMapping/exposure and EffectComposer passes are imperative GPU resources.
  /* eslint-disable react-hooks/immutability */
  useEffect(() => {
    const initial = lookRef.current;
    gl.toneMapping = THREE.NoToneMapping;
    gl.toneMappingExposure = initial.renderer.exposure;
    gl.outputColorSpace = THREE.SRGBColorSpace;

    const composer = new EffectComposer(gl, {
      frameBufferType: THREE.HalfFloatType,
      multisampling: 0,
      depthBuffer: true,
      stencilBuffer: false,
    });

    const groundPass = new GroundLayerPass(scene, camera);
    groundPass.bgColor.set(initial.palette.edgeVoid);
    composer.addPass(groundPass);

    let aoPass: N8AOPostPass | null = null;
    if (has3DRef.current) {
      try {
        const candidate = new N8AOPostPass(scene, camera, size.width, size.height);
        candidate.autosetGamma = false;
        candidate.configuration.gammaCorrection = false;
        candidate.configuration.halfRes = initial.post.ao.halfRes;
        candidate.configuration.aoSamples = 6;
        candidate.configuration.denoiseSamples = 4;
        candidate.configuration.denoiseIterations = 1;
        candidate.configuration.depthMips = false;
        candidate.configuration.aoRadius = initial.post.ao.radiusTiles * TILE_SIZE;
        candidate.configuration.distanceFalloff = initial.post.ao.distanceFalloff;
        candidate.configuration.intensity = initial.post.ao.intensity;
        candidate.configuration.color = new THREE.Color(initial.palette.peat);
        candidate.configuration.accumulate = false;
        candidate.enabled = false;
        composer.addPass(candidate);
        aoPass = candidate;
      } catch {
        aoPass = null;
      }
    }

    const spritePass = new SpriteLayerPass(scene, camera);
    composer.addPass(spritePass);

    const bloomEffect = new BloomEffect({
      mipmapBlur: true,
      levels: 4,
      resolutionScale: 0.35,
      luminanceThreshold: initial.post.bloom.threshold,
      luminanceSmoothing: initial.post.bloom.smoothing,
      intensity: initial.post.bloom.intensity,
      radius: 0.65,
    });

    const toneMappingEffect = new ToneMappingEffect({
      mode:
        initial.renderer.toneMapping === "ACES_FILMIC"
          ? ToneMappingMode.ACES_FILMIC
          : ToneMappingMode.AGX,
    });

    const grimGradeEffect = new GrimGradeEffect({
      saturation: initial.post.grade.saturation,
      contrast: initial.post.grade.contrast,
      blackLift: initial.post.grade.blackLift,
      shadowTint: initial.post.grade.shadowTint,
      shadowTintAmt: initial.post.grade.shadowTintAmt,
      highlightTint: initial.post.grade.highlightTint,
      highlightTintAmt: initial.post.grade.highlightTintAmt,
      grainOpacity: initial.post.grain.opacity,
      grainSeed: Math.floor(1.0 * initial.post.grain.fps),
    });

    const vignetteEffect = new VignetteEffect({
      eskil: false,
      offset: initial.post.vignette.offset,
      darkness: initial.post.vignette.darkness,
    });

    const gradePass = new EffectPass(
      camera,
      bloomEffect,
      toneMappingEffect,
      grimGradeEffect,
      vignetteEffect,
    );
    composer.addPass(gradePass);

    const smaaEffect = new SMAAEffect({ preset: SMAAPreset.LOW });
    const smaaPass = new EffectPass(camera, smaaEffect);
    composer.addPass(smaaPass);

    composer.setSize(size.width, size.height, false);
    syncedSizeRef.current = { w: size.width, h: size.height };

    const bundle: ComposerBundle = {
      composer,
      groundPass,
      aoPass,
      spritePass,
      bloomEffect,
      toneMappingEffect,
      grimGradeEffect,
      vignetteEffect,
      smaaEffect,
    };
    bundleRef.current = bundle;

    return () => {
      bundleRef.current = null;
      composer.dispose();
      bloomEffect.dispose();
      toneMappingEffect.dispose();
      grimGradeEffect.dispose();
      vignetteEffect.dispose();
      smaaEffect.dispose();
      aoPass?.dispose();
    };
    // Rebuild composer only when WebGL context, scene, camera, or 3D AO topology changes.
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [gl, scene, camera, has3DGeometry]);

  // WebGLRenderer toneMapping/exposure and EffectComposer passes are imperative GPU resources.
  /* eslint-disable react-hooks/immutability */
  useEffect(() => {
    const bundle = bundleRef.current;
    if (!bundle) return;
    bundle.composer.setSize(size.width, size.height, false);
    bundle.aoPass?.setSize(size.width, size.height);
    syncedSizeRef.current = { w: size.width, h: size.height };
  }, [size.width, size.height]);

  // Runs at priority 1 so R3F skips auto-render and SceneReadiness (priority 2) runs after.
  useFrame(({ clock, size: frameSize }, delta) => {
    const bundle = bundleRef.current;
    if (!bundle) return;
    // Let initial cold-mount texture fetches finish before blocking the main thread on first-frame shader compiles.
    if (!hasRenderedOnceRef.current && useProgress.getState().active) {
      return;
    }
    hasRenderedOnceRef.current = true;
    if (
      syncedSizeRef.current.w !== frameSize.width ||
      syncedSizeRef.current.h !== frameSize.height
    ) {
      bundle.composer.setSize(frameSize.width, frameSize.height, false);
      bundle.aoPass?.setSize(frameSize.width, frameSize.height);
      syncedSizeRef.current = { w: frameSize.width, h: frameSize.height };
    }
    const cfg = lookRef.current;

    gl.toneMapping = THREE.NoToneMapping;
    gl.toneMappingExposure = cfg.renderer.exposure;
    bundle.groundPass.bgColor.set(cfg.palette.edgeVoid);

    if (bundle.aoPass) {
      const loading = useProgress.getState().active;
      const aoActive = !loading && cfg.post.ao.enabled && has3DRef.current;
      bundle.aoPass.enabled = aoActive;
      if (aoActive) {
        bundle.aoPass.configuration.aoRadius = cfg.post.ao.radiusTiles * TILE_SIZE;
        bundle.aoPass.configuration.intensity = cfg.post.ao.intensity;
        bundle.aoPass.configuration.distanceFalloff = cfg.post.ao.distanceFalloff;
        bundle.aoPass.configuration.halfRes = cfg.post.ao.halfRes;
        bundle.aoPass.configuration.color.set(cfg.palette.peat);
        if (isVisualQA()) {
          // Freeze N8AO blue-noise frame jitter so repeated visualQA shots are bit-identical.
          (bundle.aoPass as unknown as { frame: number }).frame = 0;
        }
      }
    }

    bundle.bloomEffect.intensity = cfg.post.bloom.intensity;
    bundle.bloomEffect.luminanceMaterial.threshold = cfg.post.bloom.threshold;
    bundle.bloomEffect.luminanceMaterial.smoothing = cfg.post.bloom.smoothing;

    const desiredMode =
      cfg.renderer.toneMapping === "ACES_FILMIC"
        ? ToneMappingMode.ACES_FILMIC
        : ToneMappingMode.AGX;
    if (bundle.toneMappingEffect.mode !== desiredMode) {
      bundle.toneMappingEffect.mode = desiredMode;
    }

    const t = getVisualTime(clock.elapsedTime);
    const fps = Math.max(1, cfg.post.grain.fps);
    bundle.grimGradeEffect.sync({
      saturation: cfg.post.grade.saturation,
      contrast: cfg.post.grade.contrast,
      blackLift: cfg.post.grade.blackLift,
      shadowTint: cfg.post.grade.shadowTint,
      shadowTintAmt: cfg.post.grade.shadowTintAmt,
      highlightTint: cfg.post.grade.highlightTint,
      highlightTintAmt: cfg.post.grade.highlightTintAmt,
      grainOpacity: cfg.post.grain.opacity,
      grainSeed: Math.floor(t * fps),
    });

    bundle.vignetteEffect.offset = cfg.post.vignette.offset;
    bundle.vignetteEffect.darkness = cfg.post.vignette.darkness;

    bundle.composer.render(delta);
  }, 1);
  /* eslint-enable react-hooks/immutability */

  return null;
}

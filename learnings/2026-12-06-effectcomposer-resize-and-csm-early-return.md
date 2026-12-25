# EffectComposer Resize & CSM Early-Return Determinism Pitfalls

**Context:** Milestone 2 (Phases 1–4 — "The Living Battlefield") replaced bare `LayeredRenderPass` with a unified `postprocessing` `EffectComposer` (`LayeredComposer.tsx`) and a `three-custom-shader-material` PBR terrain shader (`TerrainGroundShader.ts`).

## 1. Never `return;` early inside a `CustomShaderMaterial` `main()`

- **Symptom:** Running `?visualQA=1` pixel-identity checks failed on outer void pixels after adding an early `if (borderDist >= uMarginTiles + 0.25) { ...; return; }` optimization inside CSM's fragment `main()`.
- **Root cause:** `three-custom-shader-material` inlines the user's fragment `main()` body *above* Three.js's standard PBR lighting and `#include <dithering_fragment>` chunks inside the same `void main()`. An early `return;` skips Three.js's `gl_FragColor` assignment entirely, leaving outer fragments uninitialized.
- **Fix:** Always use an `if / else` branch inside CSM `main()` instead of `return;` so Three's downstream lighting and post-lighting chunks always run and assign `gl_FragColor`.

## 2. Pass `updateStyle = false` to `EffectComposer.setSize` and reset `SceneReadiness` on resize

- **Symptom:** On F1 (formation deployment, where `controlsHeight` transitions from `0 → 144 px` as the bottom formation bar mounts), run 1 and run 2 differed by a ~35 px vertical canvas shift while UI pixels were identical.
- **Root cause:** `postprocessing`'s `EffectComposer.setSize(width, height)` forwards `updateStyle` (default `true`) to `THREE.WebGLRenderer.setSize`, writing an inline pixel height onto `<canvas style="height: ...">` that fought R3F's `height: 100%` container resize. Additionally, `SceneReadiness` did not reset its 2-frame settle counter when `size.width x size.height` changed.
- **Fix:** Pass `composer.setSize(w, h, false)` in `LayeredComposer.tsx`, sync FBO dimensions inside `useFrame` before `composer.render(delta)` whenever `size` changes, and reset `SceneReadiness`'s settle counter whenever `${size.width}x${size.height}` changes.

## 3. Lock canvas inset to `144` when `deployment_pending` is true

- **Symptom:** Even after fixing `EffectComposer.setSize`, F1 still occasionally shifted by exactly `36 px` vertically between cold and warm runs.
- **Root cause:** While `state` was still loading during initial boot (`state?.deployment_pending` was `undefined`), `<BattleHUD>` mounted briefly and its `ResizeObserver` updated `controlsHeight` from `144` to `72`. When `state.deployment_pending === true` arrived, `<BattleHUD>` unmounted and `<section aria-label="Party deployment" className="min-h-36">` (`144 px` tall) mounted without resetting `controlsHeight`, leaving `<div style={{ bottom: controlsHeight }}>` at `72 px` (`(828 - 756) / 2 = 36 px` vertical shift).
- **Fix:** Derive `state.deployment_pending ? 144 : controlsHeight` directly in `map-visualizer/app/page.tsx` for the arena wrapper, `BattleScene.controlsInset`, and `WorldHUD.controlsHeight`.

## 4. Pre-bake static terrain PBR & avoid `DoubleSide` normal flips on dual-wound blades

- **Symptom:** Running the full 4-neighbor height-blended PBR terrain shader (`textureGrad` + multi-octave FBM) every frame cost ~290 ms/frame under SwiftShader, stalling Playwright's 10 s `page.screenshot()` and 5 s cold-mount `f4-lighting` readiness checks. Separately, instanced grass tufts rendered as dark pepper specks.
- **Root cause:** Static ground albedo/normal/roughness/puddles never change per frame once the map loads; evaluating them every frame wastes 1.3M fragment evaluations per tick. For grass tufts, emitting both triangle winding orders in geometry *and* setting `side: THREE.DoubleSide` caused Three.js to negate `(0, +1, 0)` normals to `(0, -1, 0)` on back-facing blades, receiving zero sky/key light.
- **Fix:** Bake static terrain PBR once per map/tune-change into two `768×768` `WebGLRenderTarget`s (`TerrainGroundShader.ts` / `TerrainGround.tsx`), replace per-pixel mist/cloud FBM with a shared `128×128` seamless noise `DataTexture`, hide unused `DynamicLightPool` point lights (`visible={idx < candidates.length}`), parallelize `[sheetUrl, lodSheetUrl]` in `SpriteBillboard.tsx`, and use `side: THREE.FrontSide` on dual-wound grass blades. SwiftShader frame times dropped ~4.8× (F1 `936.7 ms → 194.6 ms`, F2 `911.1 ms → 193.5 ms`, F6 `734.9 ms → 362.5 ms`).

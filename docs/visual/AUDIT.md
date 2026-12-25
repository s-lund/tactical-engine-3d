# Combat Visual Redesign — Render Pipeline & State Audit

**Date:** 2026-12-06  
**Scope:** Pre-redesign baseline audit of `map-visualizer` (Next.js 16.3.0 / React 19.2.8 / Three 0.185.1 / R3F 9.7.0 / Drei 10.7.8) and `engine-backend` (FastAPI / Pydantic).  
**Reference:** `docs/visual/REDESIGN_SPEC.md` (Phase 0).

---

## 1. Canvas & Renderer Setup

- **Component:** `map-visualizer/components/BattleScene.tsx` (lines 499–514)
- **Camera:** Orthographic (`camera={{ position: [22, 18, 22], near: 0.1, far: 200, zoom: DEFAULT_ORTHO_ZOOM }}`), controlled by `IsometricCamera.tsx` (`DISTANCE = 22`, `ELEVATION = 18`, `DEFAULT_ORTHO_ZOOM = 24`, `MIN_ORTHO_ZOOM = 16`, `MAX_ORTHO_ZOOM = 88`, yaw = `(((rotationSteps % 4) + 4) % 4) * (Math.PI / 2) + Math.PI / 4`, lookAt `[0, 0, 0]`).
- **WebGLRenderer flags:** `gl={{ antialias: false, alpha: false, preserveDrawingBuffer: true }}`, `dpr={1}`.
- **Color space & Tone mapping (current):** Three 0.185 defaults to `SRGBColorSpace` output and `ACESFilmicToneMapping` on R3F's `<Canvas>` unless `flat` is set; however, almost every material currently sets `toneMapped={false}`, effectively bypassing tone mapping. No shadows are enabled (`shadows` prop omitted on `<Canvas>`).
- **Lighting (current):** Single `<ambientLight intensity={1} />` and `<color attach="background" args={["#18181b"]} />`. No directional lights, hemisphere lights, or point lights exist.
- **Viewport mounting (current):** `map-visualizer/app/page.tsx:985` mounts `BattleScene` in `<div className="absolute inset-x-0 top-0" style={{ bottom: controlsHeight }}>`, shrinking the canvas above the bottom control bar, while `IsometricCamera.tsx:68` compensates with `layoutScale`.

---

## 2. `LayeredRenderPass` vs. `EffectComposer` Integration (Primary Phase 1 Risk)

### How `LayeredRenderPass` works today
`map-visualizer/components/LayeredRenderPass.tsx` registers `useFrame(..., 1)`, which opts out of R3F auto-render and executes two manual `gl.render(scene, camera)` calls:
1. **Pass 0 (`GROUND_LAYER = 0`):** `gl.autoClear = true`, renders terrain tiles, overlays, `AuthoredObject`, raised `support_heights_feet` boxes, `PersistentAreas`, `MeasuredAbilityArea`, `NativeWebObject`, `TacticalVisibility`.
2. **Depth clear + Pass 1 (`SPRITE_LAYER = 1`):** sets `scene.background = null` (preventing Three's `WebGLBackground` from clearing Pass 0 color), `gl.autoClear = false`, `gl.clear(false, true, false)` (depth only), and renders `SpriteBillboard`, `ProjectileBillboard`, and `ImpactVfx`.
3. Restores `scene.background`, `gl.autoClear`, and enables layers 0 & 1 on `camera`.

**Critical downstream dependency:** `map-visualizer/components/SceneReadiness.tsx` runs at **`useFrame(..., 2)`** strictly after rendering to publish `data-scene-ready`, `data-zoom`, `data-yaw`, `data-sprites-mounted`, `data-playback`, and `data-viewport` onto the `<canvas>`.

### Integration Architecture for Milestone 2 (Phases 1–4)
`@react-three/postprocessing`'s `<EffectComposer>` defaults to `renderPriority = 1` with a single internal `RenderPass`, which would collide with `LayeredRenderPass` and lose the ground-below-legs guarantee.

**Chosen approach — Unified `LayeredComposer` (`postprocessing` `EffectComposer` at priority `1`):**
1. Set `<Canvas flat shadows="percentage" dpr={[1, look.renderer.dprMax]} ...>` so the renderer uses `THREE.NoToneMapping` and `THREE.SRGBColorSpace` (eliminating double tone mapping).
2. Remove bare `LayeredRenderPass` and replace it with a custom `postprocessing` `Pass` sequence inside a single `EffectComposer` (`frameBufferType={THREE.HalfFloatType}`, `multisampling={0}`, `renderPriority={1}`):
   - **Pass A (`GROUND_LAYER` RenderPass):** renders layer `0` (continuous PBR ground, isoline overlays, fog of war, decals, scatter, blob shadows, 3D walls/cabinets/ledges, pit shafts) into the HDR buffer + depth texture.
   - **Pass B (Ground-Only `N8AO`):** consumes Pass A's depth buffer *before* depth clear so 3D walls, cabinets, ledges, and rocks receive clean AO without haloing flat sprite quads. *(Ortho verification gate in Phase 1: if `n8ao` exhibits orthographic depth banding on Three 0.185, toggle `look.post.ao.enabled = false` and rely on Phase 2 prop AO decals, wall basal grime, and Phase 4 contact blob shadows.)*
   - **Pass C (Depth Clear + `SPRITE_LAYER` RenderPass):** clears depth only (`ClearPass(false, true, false)` or inline `renderer.clearDepth()`), nulls `scene.background`, and renders layer `1` (lit yaw billboards, HDR emissive spell VFX, projectiles, impact bursts, ambient particles) directly into the same HDR buffer.
   - **Pass D (`EffectPass` chain):** `Bloom` (mipmapBlur, threshold `0.9`, HDR emissives > `1.0` only) → `ToneMapping` (`AGX` if supported, else `ACES_FILMIC`) → custom `GrimGradeEffect` (display-range `0..1` desat/S-curve/split-tone/black-lift) → `Vignette` → `Noise` (24 fps stepped grain, frozen in `visualQA=1`) → `SMAA`.
3. `SceneReadiness` remains at `useFrame(..., 2)` and continues publishing all QA attributes unchanged.

---

## 3. Material Inventory

| Scene Element | File | Current Material | Target Redesign Material |
|---|---|---|---|
| Sandbox ground tiles | `GridTiles.tsx:608` | Per-tile `planeGeometry` + `meshBasicMaterial` (`#3f3f46`/`#52525b`, `#78716c` occupied) | Single subdivided continuous ground mesh with `three-custom-shader-material` (`CSM`) over `MeshStandardMaterial` (6 CC0 PBR surfaces + puddles + isolines + fog + edge fade) |
| Adventure ground tiles (25 rooms) | `GridTiles.tsx:213` (`GroundAlbedo`) | Single `planeGeometry` + `meshBasicMaterial` (`toneMapped={false}`) | Wrapped in the same lit `CSM` PBR ground shader (preserves room albedo while gaining lighting, shadows, puddles, edge fade, isolines, and Fog of War) |
| Raised ledges / 3D measured platforms | `GridTiles.tsx:581` | `boxGeometry` + `meshBasicMaterial` (`#343038`) | Triplanar world-space weathered stone/plaster `MeshStandardMaterial` + basal grime gradient, `castShadow`/`receiveShadow` |
| Authored 3D objects (cabinets) | `AuthoredObject.tsx:16` | `boxGeometry`/`sphereGeometry` + `meshStandardMaterial` | Enhanced wood roughness/normal + brass accents, `castShadow`/`receiveShadow` |
| Units & scenery billboards | `SpriteBillboard.tsx:435` | `meshBasicMaterial` (`punchBlackToAlpha`, `alphaTest={0.15}`, `depthTest={false}`, `toneMapped={false}`, `onBeforeCompile` for `faerie_fire` & `submerged`) | `CSM` lit `MeshLambertMaterial`/`MeshStandardMaterial` (roughness 1, 50°-tilted half-Lambert normal, `spriteLightFloor`, screen-space ink outline, team rim, hit flash, downed desat, tree wind sway) |
| Persistent spell areas (14+ types) | `PersistentAreas.tsx` | `meshBasicMaterial` meshes + custom `shaderMaterial` for `fog_cloud` & `darkness` | HDR emissives (`toneMapped={false}`, intensity > 1.0) on luminous spells (`spirit_guardians`, `flaming_sphere`, `daylight`, `dancing_lights`, `moonbeam`, `sleet_storm`) + pooled dynamic point lights |
| Projectiles & impacts | `ProjectileBillboard.tsx`, `ImpactVfx.tsx` | `spriteMaterial` / `meshBasicMaterial` (`depthTest={false}`, `toneMapped={false}`) | HDR emissive boost + moving projectile light + 100ms impact flash light + damage-type burst particles |
| Fog of war & void shafts | `TacticalVisibility.tsx` | Per-tile `planeGeometry` + `meshBasicMaterial` (`#080b10` opacity `0.52`/`0.97`, `#030407`) | Ground-shader `uVisTex` desat/darken/tint + dark fog mist layer; recessed 3D stone pit walls for `void_tiles` |
| Overlays (reach, strike, deploy, hover) | `GridTiles.tsx:588–977`, `MeasuredAbilityArea.tsx` | Hundreds of per-tile `planeGeometry` & `ShapeGeometry` `meshBasicMaterial` quads/rings | Ground-shader bilinear `DataTexture` isolines (`uRangeTex`), cursor-proximity grid lines, rust corner brackets, backend path ribbon, pulsing gold active ring |

---

## 4. Current Overlay Mechanics

- **Coordinate transform:** `gridToWorld(x, y, width, height)` in `GridTiles.tsx:984` maps tile `(x, y)` center to `[(x - (width - 1)/2) * 1.5, 0, (y - (height - 1)/2) * 1.5]` (`TILE_SIZE = 1.5`).
- **UV mapping for Phase 3 `DataTexture` fields:** Because tile `(0, 0)` spans `[-width*TILE_SIZE/2, -(width-2)*TILE_SIZE/2]`, tile `(x, y)` center maps cleanly to texel center `(x + 0.5, y + 0.5) / (width, height)` via:
  ```glsl
  vec2 tileUV(vec2 worldXZ) {
    return (worldXZ / uTile + 0.5 * uMapSize) / uMapSize;
  }
  ```
  *(Exact verification: for `width = 15`, tile `x = 0` has `worldX = -7 * 1.5`, so `worldX / 1.5 + 7.5 = 0.5`, yielding `u = 0.5 / 15` — exact texel 0 center! For `x = 7`, `worldX = 0`, `u = 7.5 / 15 = 0.5` — exact center tile texel!)*
- **Picking (`GroundPointerTracker`, `GridTiles.tsx:103`):** Intersects pointer ray against `Y = 0` ground plane (or declared `support_heights_feet` planes in measured rooms), never per-tile or billboard meshes. **Preserved untouched.**
- **Overlay sources:** `reachable_tiles`, `strike_tiles`, `attackable_unit_ids`, `ability_tiles`, `ability_points`, `area_aim_tiles`, `deployment_tiles`, `show_deployment_zone`, `water_tiles`, `elevation_tiles`, `cover_tiles`, `bright_light_tiles`, `dim_light_tiles`, `void_tiles`, `visible_tiles`, `discovered_tiles`.

---

## 5. `/game/state` Schema & Minimal Presentation Pass-Through Plan

### Already serialized by `engine-backend/models.py`
- **Tile lists:** `width`, `height`, `water_tiles`, `elevation_tiles`, `cover_tiles`, `void_tiles`, `visible_tiles`, `discovered_tiles`, `bright_light_tiles`, `dim_light_tiles`, `support_heights_feet`, `foot_heights_feet`, `reachable_tiles`, `strike_tiles`, `deployment_tiles`, `deployment_targets`, `ability_tiles`, `ability_points`, `area_aim_tiles`.
- **Unit fields ALREADY serialized on backend `Unit` (just need TS declarations in `lib/types.ts`):**
  - `creature_type: str` (`"humanoid"`, `"undead"`, `"beast"`, `"object"`, `"fey"`, `"plant"`, etc. — line 356 of `models.py`)
  - `reaction_available: bool` (line 321 of `models.py`)
  - `damage_type: str` (line 328 of `models.py`)
  - `carried_light: dict` (line 262 of `models.py`)
  - `size: CreatureSize` (line 314 of `models.py`)
- **Playback events ALREADY serialized (`models.py:526–608`):**
  - `MovePlayback`: `id`, `unit_id`, `path`, `facings`, `cancellable`, `companions`, `altitudes_feet`, `height_cancel_required`.
  - `CombatPlayback`: `id`, `attacker_id`, `defender_id`, `attacker_facing`, `defender_facing`, `outcome` (`"hit"|"miss"`), `damage`, `critical`, `heal`, `delivery`, `projectile`, `impact`, `d20`, `d20_total`, `target_ac`, `advantage`, `disadvantage`, `attack_name`, `ability_id`, `save_ability`, `save_dc`, `save_success`, `target_ids`, `defender_origin`, `defender_origin_height_feet`.
- **Pathfinding (`engine-backend/pathfinding.py:25–66`):** `GameSession._reachable` already stores `dict[tuple[int, int], PathResult]` where each `PathResult` has `.cost`, `.path`, and `.facings`. **Important discovery:** `_preferred_route` optimizes straight-line deviation *per goal tile*, so routes do not form a single spanning tree — walking single parent pointers could diverge from the real executed walk. Passing through the exact `PathResult` (`cost` + `path`) per reachable tile guarantees 100% fidelity to `MovePlayback.path`.

### Minimal Presentation-Only Backend Additions Needed (Each Covered by Pytest)
| Milestone | Field | Location | Purpose |
|---|---|---|---|
| **Milestone 2 (Ph 2)** | `difficult_tiles: list[Vec2]` | `GameState` (`to_state`) | Already computed in `GameSession._move_layers`; maps difficult terrain to wet mud surface |
| **Milestone 2 (Ph 2)** | `tile_surfaces: dict[str, str]`, `arena_biome: str` | `GameState` | Optional per-tile surface hints + ambient profile hint (`blackmarsh-dusk` / `interior-dim`) |
| **Milestone 2 (Ph 3)** | `reachable_routes: dict[str, ReachableRouteView]` (`cost`, `path`) | `GameState` | Exact backend route & cost for hovered path preview ribbon (F8); zero client pathfinding |
| **Milestone 3 (Ph 5)** | `damage_type: str`, `target_results: list[CombatTargetResult]` | `PendingCombat` / `CombatPlayback` | Per-target damage/heal/crit/type/downed for multi-target AoE numbers, flashes, and elemental decals |
| **Milestone 3 (Ph 5)** | `trigger_unit_id: str | None` | `PendingDecisionView` | Identifies attacking unit during Shield / OA / Counterspell / Feather Fall interrupt (F7 framing) |

---

## 6. Animation Clocks & Nondeterminism Audit

Current animation/randomness sources that must be routed through `lib/visualClock.ts` and `lib/seededRandom.ts`:
1. `PersistentAreas.tsx`: `useFrame(({ clock }) => ...)` drives `Fog Cloud`, `Darkness`, `FlamingSphereOrb`, `DancingLightsTile`, `MinorIllusionTile`, `SilentImageTile`, `SpiritGuardiansTile`, `SleetStormTile`, `StinkingCloudTile`. Under `?visualQA=1`, all must read `getVisualTime(clock.elapsedTime)` (`1.0` when frozen).
2. `SpriteBillboard.tsx`: `_.clock.elapsedTime` drives submerged water ring ripple (`line 372`), and `delta` drives move playback / occlusion fade. Under `?visualQA=1`, ambient ripple/breathing freezes at `t = 1.0`.
3. `ImpactVfx.tsx`: `clock.elapsedTime` drives impact expansion/fade.
4. `BattleScene.tsx:126–132`: `window.setTimeout` drives melee combat windup/total settlement (`COMBAT_WINDUP_MS`, `COMBAT_TOTAL_MS`).
5. `lib/sfx.ts:21`: uses `Math.random()` to pick hit/miss WAV variants and plays audio unconditionally. **Fixed in Phase 0:** muted under `?visualQA=1`, deterministic seeded variant picking.
6. `engine-backend/game.py:380`: `GameSession.__init__` defaults to unseeded `random.Random()`, which randomizes sandbox goblin/skeleton scatter (`pick_warband_tiles`) on every `POST /game/init`. **Fixed in Phase 0:** visual QA fixtures (`visual_f1`..`visual_f9`) seed `self.rng` deterministically so every capture has identical unit and scenery placement.

---

## 7. Existing `?check=` Catalog & Mapping to F1–F9

Existing demos in `engine-backend/demo_catalog.py` cover 25 `SPECIAL_DEMOS` (portrait/sprite checks like `wight`, `downed`, `projectile`, `bandit`, `kessel`) and 78 `ABILITY_DEMOS` (e.g. `c5`, `wave_d2`, `fire_bolt`, `sneak_preview`, `hide`).

To guarantee 100% deterministic, zero-flakiness captures across all 9 visual fixtures, Phase 0 registers dedicated fixed-seed visual fixtures (`visual_f1` through `visual_f9`) in `game_demos.py` / `demo_catalog.py`:

| ID | Fixture Query | Composition |
|---|---|---|
| **F1** | `?check=visual_f1&visualQA=1` | Seeded sandbox pre-combat 3×3 formation deployment (`deployment_pending=True`, south approach, 4 heroes, 6 goblins, 3 skeletons, boulders/trees/shrubs) |
| **F2** | `?check=visual_f2&visualQA=1` | Seeded L5 combat with active `spirit_guardians` + `sleet_storm` areas on board; Playwright opens Spells panel |
| **F3** | `?check=visual_f2&yaw=1&visualQA=1` | F2 rotated 90° East (`yaw=1`), Spells panel open |
| **F4** | `?check=visual_f4&visualQA=1` | Seeded outdoor Blackmarsh combat with active `fog_cloud` persistent area alongside outdoor mist |
| **F5** | `?check=visual_f5&visualQA=1` | Seeded shared-sight combat (`visible_tiles` + `discovered_tiles`) with `huge_boulder` LOS shadows and a Hollowbeck `void_tiles` shaft |
| **F6** | `?check=visual_f6&visualQA=1` | Seeded Botanical Dwellings measured room (`support_heights_feet` raised ledges, `AuthoredObject` wooden cabinet, 2×2 `giant_spider_natural`, `monster_web`, `interior-dim` context) |
| **F7** | `?check=visual_f7&visualQA=1` | Seeded combat paused on an active `Shield` `PendingDecisionView` triggered by an attacking goblin against the Mage |
| **F8** | `?check=visual_f8&visualQA=1` | Seeded active-turn combat with Fighter selected and open corridor; Playwright hovers reachable tile 4+ tiles away |
| **F9** | `?check=visual_f9&visualQA=1` | Seeded combat aftermath with downed goblin, downed burial skeleton, injured Giant Spider, injured Fighter, and populated combat log |

---

## 8. Milestone Integration Risks & Mitigations

1. **React 19.2.8 + R3F 9.7.0 + Three 0.185.1 Package Stack:** Tested explicitly during Phase 0 npm install and verified against `tsc --noEmit` and `eslint --max-warnings 0`.
2. **`LayeredRenderPass` ↔ `EffectComposer` + `N8AO` Ortho Compatibility:** Single custom `LayeredComposer` at priority 1; `N8AO` evaluated on Pass 0 depth buffer with clean config fallback (`ao.enabled = false`).
3. **Existing Browser QA Regressions (`scripts/verify.py --browser`):** `scripts/qa_canvas.py` currently hardcodes `zoom = 24` and non-full-bleed layout. Updated dynamically in lockstep at Phases 4 and 6; accessible DOM roles (`End Turn`, `<Hero> portrait`, `Actions/Abilities/Spells` tabs) preserved throughout.
4. **Asset Validation Pipeline (`scripts/validate_assets.py`, `decode_assets.cjs`):** New CC0 PBR ground textures (Phase 2) and CC0 SFX (Phase 7) live under `map-visualizer/public/textures/` and `map-visualizer/public/sfx/`, logged in root `ASSETS.md`, keeping `assets_index.json` sprite manifests 100% clean.
5. **No Hidden-Info Leakage (Readability Item 7):** Visibility mask multiplies *after* dynamic point-light accumulation; point-light pool excludes non-visible emitters; camera auto-pan and SFX skip unseen/concealed actors.

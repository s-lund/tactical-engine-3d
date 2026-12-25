# Milestone 5 (Phase 8) — Depth Polish & Cross-Adventure Floor Check Learnings

Date: 7 December 2026

## 1. Live visual checks caught three defects unit tests could not see
- **Isometric rain-streak projection over dark Fog of War shadows (`WeatherRain.tsx`):** Even though rain drops only spawned above visible playable tiles, spawning them at `FALL_HEIGHT = 11.5` world units caused upper streaks to project diagonally upward across dark LOS shadow rays. Lowering `FALL_HEIGHT` to `4.4` with finer width (`0.015`) and gentler wind drift (`1.15`) kept rain tightly grounded over visible wet terrain with zero fog-shadow bleed.
- **Outer-margin grass tufts on flooded edges (`TerrainScatter.tsx`):** `TerrainGround.tsx` replicates edge `water_tiles` into the outer margin so flooded rivers and undercrofts flow naturally into `edgeVoid`, while `TerrainScatter.tsx` originally checked raw out-of-bounds `(tx, ty)` against `waterSet`. On Drowned Mill Kessel Undercroft, grass tufts spawned on the 2-tile outer water margin. Clamping `(tx, ty)` to `[0..width-1, 0..height-1]` for the `waterSet` check cleanly eliminated floating tufts.
- **Rectangular border seam on outdoor wrapped painted floors (`TerrainGroundShader.ts`):** `edgeFadeIn` used an unwarped axis-aligned smoothstep (`-0.15..0.45`), which looked sharp indoors (Undercroft, Mine M4) but left a visible square box border on Hollowbeck Desecrated Row (`desecrated_row_tile.png`). Switching outdoor wrapped floors (`uIsInterior < 0.5`) to domain-warped organic feathering (`-0.75..1.45`) blended the painted cemetery ground seamlessly into the surrounding procedural grass/peat margin while keeping indoor room perimeters architectural.

## 2. Sprite normal maps without runtime stalls or seam bleeding
- Deriving tangent-space normals directly from each punched 8-frame sheet in `map-visualizer/lib/texture.ts` (`computeSpriteNormalRgba`) requires clamping both the separable silhouette bevel blur and the 3×3 smoothed luminance Sobel strictly within each `frameWidth` slice; otherwise adjacent 8-direction frames bleed false horizontal slopes across frame borders.
- Transparent background pixels stay neutral `(128, 128, 255)` so linear filtering never perturbs the crisp `1.5 px` outer ink outline, and caching the normal canvas per punched `HTMLCanvasElement` in a `WeakMap` makes duplicate combatants/props free.

## 3. Camera-facing measured-room wall cutaway across Q/E yaws
- Separating geometric cutaway logic into pure `map-visualizer/lib/wallCutaway.ts` allowed exact verification across all four 90° camera yaws (`yaw 0..3`), low 3-ft ledges (never cut, preserving Drowned Mill bandit ledges), perched-unit support tiles (never cut under a unit's feet), and Fog of War visibility (hidden rooms never trigger cutaways).
- Disabling `castShadow` on cut-away foreground walls avoids phantom 10-ft shadows falling across lower-floor combatants after foreground masonry drops to its dark architectural cross-section stub.

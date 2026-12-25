# Third-Party & Generated Visual/Audio Assets

All external and procedural media committed for the Drowned Borderland visual
redesign are logged below with license status. Rules content remains governed by
`NOTICE` (SRD 5.2, CC-BY-4.0).

## Terrain PBR Atlases (Phase 2)

| Asset | Source | License | Notes |
|---|---|---|---|
| `map-visualizer/public/textures/terrain/terrain_albedo_atlas.webp` | Original deterministic generator (`scripts/generate_terrain_pbr.mjs`) | CC0 / Project original | 3×2 seamless 768×512 (2× supersampled from 512×512/cell) PBR albedo atlas (`mud`, `wet_mud`, `dead_grass`, `flagstone`, `packed_dirt`, `reeds_moss`). |
| `map-visualizer/public/textures/terrain/terrain_normal_atlas.webp` | Original deterministic generator (`scripts/generate_terrain_pbr.mjs`) | CC0 / Project original | Tangent-space normal maps derived via Sobel heightfield filter and re-normalized after supersampling. |
| `map-visualizer/public/textures/terrain/terrain_rough_height_atlas.webp` | Original deterministic generator (`scripts/generate_terrain_pbr.mjs`) | CC0 / Project original | Packed R = roughness, G = heightfield blend mask, B = wetness mask. |

## Combat, Magic & Footstep Foley Soundscape (Phase 5 & Phase 7)

| Asset | Source | License | Notes |
|---|---|---|---|
| `map-visualizer/public/sfx/*.wav` (Mixkit set) | Mixkit Free SFX (see `map-visualizer/public/sfx/LICENSE.txt` for every clip ID & URL) | Mixkit Sound Effects Free License | Curated, trimmed, peak-normalized 16-bit 44.1 kHz mono WAVs for blunt/pierce/slash flesh & armor impacts, oak/iron/arcane shield blocks, bow releases, elemental magic (fire cast/hit/fireball, radiant, cold, lightning, heal, buff, necrotic), body/bone collapses, and mud/earth/stone footsteps. |
| `map-visualizer/public/sfx/hit_bite.wav`, `spell_acid.wav`, `chainmail_step.wav` | OpenGameArt "RPG Sound Pack" by artisticdude (https://opengameart.org/content/rpg-sound-pack) | CC0 1.0 Universal (Public Domain) | Beast bite impact, acid/poison splash, and subtle chainmail armor movement layer. |
| Procedural ambience beds (`map-visualizer/lib/audioEngine.ts`) | Project original | CC0 / Project original | Deterministic overcast marsh wind, steady rain drizzle (`blackmarsh-rain`), interior stone chamber tone, stereo water drips, visible torch/lantern crackle, and UI chimes. |
| Procedural Decal Atlas (`map-visualizer/components/BattleDecals.tsx`) | Project original | CC0 / Project original | Runtime 512×256 seeded CanvasTexture decal sheet (blood/ichor pools, slash sprays, bone shards, scorch/frost craters). |
| Procedural Sprite Normal Maps (`map-visualizer/lib/texture.ts`) | Project original | CC0 / Project original | Cached deterministic OpenGL tangent-space normal maps derived per frame from punched sprite sheets (silhouette bevel + smoothed luminance Sobel relief) for `SpriteLitMaterial`. |
| `map-visualizer/public/textures/ui/panel_grain.png` | Project original (deterministic seeded LCG multi-octave grain) | CC0 / Project original | Seamless 128×128 tileable painted-iron / parchment UI panel surface grain texture (replaces runtime SVG filter for zero compositor overhead). |

## Typography (Phase 5 & Phase 6)

| Asset | Source | License | Notes |
|---|---|---|---|
| *Alegreya SC* (weights 700, 800) | Google Fonts (`next/font/google`, Huerta Tipográfica — https://fonts.google.com/specimen/Alegreya+SC) | SIL Open Font License 1.1 (OFL) | Display serif small-caps for banners, floating combat numbers, and panel/decision headers. |
| *Alegreya Sans* (weights 400, 500, 700) | Google Fonts (`next/font/google`, Huerta Tipográfica — https://fonts.google.com/specimen/Alegreya+Sans) | SIL Open Font License 1.1 (OFL) | UI body and tabular-numeral typography (`--font-ui`). |

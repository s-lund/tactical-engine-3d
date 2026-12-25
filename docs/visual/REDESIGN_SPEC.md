# Combat Visual Redesign — "Drowned Borderland"

**Scope:** `map-visualizer` (Next.js / React Three Fiber) combat presentation. Backend changes only where explicitly allowed (presentation pass-through fields).
**Baseline:** Combat System & Map One-Pager, Dec 6, 2026.
**Goal:** Move the combat view from "functional debug grid" to a gritty, lit, living battlefield that matches the tone of the existing painted 3:4 portraits, without losing any gameplay readability or breaking the stateless-renderer architecture.

---

## 0. How to use this document

**For Sven (the human):**
- Give the agent this whole file, then say: *"Execute Phase N of combat-visual-redesign.md."* One phase per session/PR.
- You are not expected to describe taste. Whenever a choice is subjective, the agent must show you 2–3 labelled variants side by side (see §5.3). You answer like *"B, but a bit darker"*. That is enough.
- After each phase, review the before/after comparison image and the readability checklist (§3). If something feels off but you can't say why, say exactly that; the agent must then propose variants.

**For the agent:**
- Read §1–§5 before every phase. They are binding. Phase sections (§6) contain tasks, starting values and acceptance criteria.
- All numeric values are **starting points**, centralized in `look.config.ts` (§4.3) and tunable live (§4.4). Do not hard-code look values anywhere else.
- If you hit an integration problem that would need a larger refactor than the phase implies, **stop and report options** instead of improvising.

### Approved Execution Decisions (Dec 6, 2026)

1. **5 Judgeable Milestones:** `[Phase 0]` → `[Phases 1+2+3+4: The Living Battlefield]` → `[Phases 5+7: Combat Feel & Soundscape]` → `[Phase 6: Full-Bleed Painted-CRPG UI]` → `[Phase 8: Depth Polish]`. Each bundled milestone is implemented in small, verified commits and reviewed together with A|B|C presets in `look.config.ts`.
2. **Existing Painted Adventure Ground Tiles (Phase 2):** Use the 6-surface CC0 PBR terrain shader on outdoor/sandbox maps, and wrap the 25 existing painted Drowned Mill / Hollowbeck room textures inside the same lit PBR/puddle/edge-fade/fog/isoline shader. Re-evaluate a full Drowned Mill & Hollowbeck terrain overhaul after reviewing the new terrain.
3. **Browser QA Harness Sync (Phases 4 & 6):** Dynamically update `scripts/qa_canvas.py` in lockstep when default zoom (Phase 4) and full-bleed viewport layout (Phase 6) change, keeping all 8 browser regressions in `scripts/verify.py --browser` green throughout.
4. **Git-Tracked Spec:** This document is tracked at `docs/visual/REDESIGN_SPEC.md` alongside `docs/visual/AUDIT.md`.

---

## 1. Context (what exists today)

- **Architecture:** Python/FastAPI is 100% authoritative for grid math, LOS, rules, AI, RNG. The visualizer is a **stateless presentation client** reading `GET /game/state` (tiles, overlays, playback, HUD) and posting `POST /game/action`. This must stay true. The frontend never computes rules, ranges, paths, hit chances or visibility.
- **Camera:** orthographic isometric, 4×90° yaw rotation (Q/E), scroll zoom. World-XZ overlays, Y=0 ground-plane pointer raycasting, billboards never steal clicks.
- **Rendering:** custom `LayeredRenderPass` so rings stay beneath sprite feet. Procedural GLSL area VFX (14+ types: Fog Cloud, Web, Entangle, Darkness, Grease, Moonbeam, Spirit Guardians, Sleet Storm…). Projectile & impact playback. Tree occlusion.
- **Units:** vertical yaw-only 8-direction billboards, foot-anchored, 5 poses (`idle`, `attack`, `defend`, `hit`, `downed`), 1×1 and 2×2 footprints.
- **Maps:** gray checkerboard tiles; props sit on tan tile squares; black cells mask tiles outside party LOS; authored 3D measured rooms (Blackmarsh Botanical Dwellings) render as flat dark boxes; Hollowbeck has an authored no-floor shaft.
- **UI:** web-dashboard style (system sans font, rounded cards, blue "Details" links), large bottom drawer, text log top-right, 3:4 painted portraits left.
- **QA:** Playwright captures at 1440×900 against isolated backend `127.0.0.1:8089` and frontend `127.0.0.1:3089`; `?check=...` diagnostic fixtures.
- **Setting:** Blackmarsh (CC-BY-4.0, Robert S. Conley), SRD 5.2.

**The core diagnosis:** the portraits already look right. The map, units and UI are in two other styles. Everything below pulls them toward the portraits.

---

## 2. Art direction

### 2.1 Mood (read this to calibrate every decision)

> Late autumn in a drowned borderland. The sky is a low, overcast lid; the light is weak, warm and sideways, as if the sun is about to give up. The ground is wet peat, black mud, rotting reeds and cold stone. Torchlight is precious and small. Colour has been drained out of the world; **the only clean colours belong to magic, blood and the player's own intent.** When steel hits flesh, the world pauses for a heartbeat, and the ground remembers it afterwards.

### 2.2 Pillars

1. **Light is scarce, so it matters.** One weak key light, dark ambient, small warm pools. Spells and fire *light the scene*.
2. **The world is muted; information is coloured.** Environment saturation is low. Saturated colour is reserved for gameplay signals (selection, movement, threat, spells, blood, healing).
3. **Every hit leaves a mark.** Impact feedback (hit-stop, flash, shake, numbers) plus persistent traces (blood, scorch, corpses).
4. **Readability beats mood.** If atmosphere and legibility conflict, legibility wins. Always.

### 2.3 Reference games (for the agent's internal calibration, not to copy assets)

| Reference | What to take from it |
|---|---|
| **Battle Brothers** | Closest structural match: muted painted terrain, readable units standing on it, minimal overlays, grim tone. |
| **Darkest Dungeon** | Heavy ink outlines, vignette, torchlight as mood, impactful hit framing. |
| **Wartales** | Warm/cool contrast, mud and overcast palette, grounded low-fantasy look. |
| **Baldur's Gate 3 / Pathfinder WotR (turn-based)** | Overlay language: movement range as a clean outline, path line with cost, no filled tile carpets. |

Do **not** copy any assets, UI layouts or iconography from these games.

### 2.4 Palette

All colours are sRGB hex. Use them via `look.config.ts`, never inline.

**Environment (muted)**

| Token | Hex | Use |
|---|---|---|
| `peat` | `#16130F` | Deepest ground shadow; the scene's "black". |
| `wetEarth` | `#2A231C` | Base dark ground. |
| `mud` | `#3E3328` | Main mud tone. |
| `dryMud` | `#5A4A39` | Raised/dry ground, paths. |
| `stoneDark` | `#3F3D39` | Shadowed stone. |
| `stone` | `#66625A` | Lit stone. |
| `moss` | `#39402E` | Dark vegetation. |
| `deadGrass` | `#5D6043` | Grass. |
| `reed` | `#8A7F57` | Straw, reeds, dry highlights. |
| `water` | `#1E2A2C` | Murky water / puddles. |
| `edgeVoid` | `#0E0D0C` | Fade target beyond the playable area. |

**Signal colours (saturated, gameplay only)**

| Token | Hex | Use |
|---|---|---|
| `selection` | `#C9A24A` | Active unit, active portrait, deployment zone (tarnished gold). |
| `movement` | `#A9C2CC` | Movement range outline, path line (pale steel). |
| `threat` | `#B8492F` | Strike tiles, hostile hover, attack targeting (rust). |
| `bloodFresh` / `bloodDried` | `#7E1A12` / `#4A120D` | Blood decals. |
| `heal` | `#8DB07A` | Healing numbers/effects. |
| `torch` / `ember` | `#E08A3C` / `#FF6A1A` | Fire light, embers. |
| `partyHurt` | `#D0503A` | Damage numbers on party members. |

**Spell damage types (desaturated, still the most colourful things on screen)**

| Type | Hex | Type | Hex |
|---|---|---|---|
| radiant | `#F0D27A` | psychic | `#A58BC9` |
| fire | `#E07A34` | lightning | `#C9D8F0` |
| cold | `#A3C6D3` | acid | `#9BB04A` |
| necrotic | `#7FA06A` | poison | `#6F8F3A` |
| force | `#B9A8E0` | thunder | `#8FA3B8` |
| neutral (fog, web, grease, darkness) | `#8A8F8C` | | |

**UI**

| Token | Hex | Use |
|---|---|---|
| `panel` | `#15120F` (88% opacity) | Panel background. |
| `panelBorder` | `#3A3128` | 1px border. |
| `panelHighlight` | `#5A4A38` (30%) | 1px inner top highlight. |
| `textPrimary` | `#D9CDB1` | Bone. Main text. |
| `textSecondary` | `#9C8F76` | Labels, secondary info. |
| `textDisabled` | `#5F5647` | Spent/unavailable. |

### 2.5 Typography

- **Display:** *Alegreya SC* (Google Fonts, OFL) for headers, banners, damage numbers, turn announcements. Weights 700/800.
- **Body/UI:** *Alegreya Sans* (Google Fonts, OFL) for all UI text. 400/500/700.
- Load via `next/font/google`. Use `font-variant-numeric: tabular-nums` for all numbers in the HUD.
- Sizes at 1440×900: body 14px, small 12px, panel headers 18px small caps, banners 40px.

### 2.6 Hard don'ts

- No pure `#000000` (except inside pits/shafts) and no pure `#FFFFFF` (except the 1-frame hit flash).
- No saturated cyan/blue anywhere in the scene or UI. No blue hyperlinks.
- No rounded "web card" panels (max radius 2px). No drop-shadow-heavy floating cards.
- No glow/bloom on non-magical things. No bloom on UI.
- No lens flare, no chromatic aberration, no heavy depth of field (it fights the tactical read).
- No filled tile carpets for ranges. The grid is never the most visible thing on screen.
- No `Math.random()` in rendering code. All variation is seeded (§4.2).
- No rules logic in the frontend. No visual that leaks hidden information (§3, item 7).

---

## 3. Readability contract (checked on every screenshot, every phase)

The agent must evaluate each fixture screenshot against this list and include the results in the phase report.

1. The **active unit** is identifiable in under 1 second.
2. The **movement boundary** is identifiable without hovering.
3. **Every unit** is distinguishable from the ground and props (silhouette contrast).
4. **Hidden areas** (outside party LOS) are obviously hidden, yet terrain memory is faintly legible.
5. **Nothing in the environment** is brighter or more saturated than the gameplay signals and spell effects.
6. **Enemies vs. allies** can be told apart at default zoom.
7. **No information leak:** no camera pan, light, sound, particle or decal reveals anything the backend did not send as visible.
8. **No pure black voids** around the map; the world fades out, it does not end.
9. **UI text** is legible at 1440×900 (contrast ≥ 4.5:1 for body text against its panel).

---

## 4. Engineering ground rules

### 4.1 Architecture

- The visualizer stays stateless. Everything here is a pure function of `/game/state` + local presentation time.
- **Allowed backend changes:** adding *presentation-only, read-only* fields that the rules engine has already computed (e.g. `is_crit`, `damage_total`, `damage_type`, `creature_type`, a per-tile `surface` tag, a `path_parent` / `reachable_routes` pointer for reachable tiles). Each must have a backend test. The backend test suite must stay green. No new rules logic in the frontend to compensate for missing fields: if data is missing, add the pass-through field or degrade gracefully.
- Cosmetic light sources (braziers, spell lights) never change what is visible. Fog-of-war darkness always wins over cosmetic light.

### 4.2 Determinism and Visual QA mode

- Add a URL flag `?visualQA=1` that:
  - freezes presentation time at `t = 1.0` (uniform `uTime` and any JS animation clock),
  - disables screen shake, hit-stop, torch flicker, grain animation and idle bobbing,
  - uses fixed seeds for all variation.
- **All ambient animation must be a pure function of `(time, seed)`** (GPU-side or deterministic JS), so freezing time yields identical frames. No stateful particle simulations that drift between runs.
- Seeds derive from stable IDs: tile coordinates for terrain/scatter, unit IDs for unit phase offsets, event IDs for decals and number jitter.

### 4.3 `look.config.ts` (single source of truth)

All look parameters live in one typed module, grouped as in Appendix A. Components read from it; the tuning panel writes overrides to it at runtime.

Support **named presets** (`LOOK_PRESETS: Record<string, DeepPartial<Look>>`) and select one via `?look=<name>`. Variants for Sven's review (§5.3) are presets.

Support **ambient profiles** per map (presentation only), keyed by map/encounter ID with a default:
- `blackmarsh-dusk` (default outdoor): warm low key light, cool ambient, ground mist, ash/midges particles.
- `interior-dim` (Botanical Dwellings, rooms): no sun, warm lamp key from authored light points, darker ambient, dust motes.
- `night` (Phase 8): cold moon key, very dark ambient, torches dominate.
- `blackmarsh-rain` (Phase 8): rain streaks, puddle ripples, darker overcast sky, wetter roughness.

### 4.4 Live tuning panel

- Add `leva` (MIT). Show the panel only with `?tune=1`. Expose every `look.config` value, grouped by phase.
- Add a "Copy config" button that dumps the current overrides as a TS object, so Sven can paste tuned values back into `look.config.ts`.
- Include a frame-time readout in tune mode.

### 4.5 Performance budget (1440×900, mid-range GPU, DPR capped at 1.75)

- 60 fps target; full post stack ≤ 4 ms; ≤ 8 dynamic point lights (no point-light shadows); exactly one shadow-casting light.
- Instancing for scatter, decals and particles. Decal cap 64 (oldest fade out).
- Measure before/after each phase and report.

### 4.6 Licensing

- Code dependencies: MIT/BSD/Apache-2.0 only. Fonts: OFL. Textures/sounds committed to the repo: **CC0 only** (ambientCG, Poly Haven, Kenney). Record every external asset (source URL, licence) in `ASSETS.md` next to the existing NOTICE.

---

## 5. Workflow for every milestone

### 5.1 Steps

1. **Read** §1–§5 and the phase sections.
2. **Baseline:** capture all visual fixtures (§5.2) on the current build → `docs/visual/phase-N/before/`.
3. **Implement** the milestone. Keep commits small; each commit leaves the app working.
4. **Capture** the same fixtures → `docs/visual/phase-N/after/`, using `?visualQA=1`.
5. **Compose** a labelled side-by-side comparison image per fixture (before | after) → `docs/visual/phase-N/compare/`.
6. **Self-critique:** look at every after-screenshot yourself. Run the readability contract (§3). Fix failures before reporting.
7. **Variants** for subjective choices (§5.3).
8. **Report** (§5.4).

### 5.2 Visual fixture set

Map each of these to a deterministic `?check=...` fixture. Capture at 1440×900 with Playwright, 0 console errors required.

| ID | Scene | What it stresses |
|---|---|---|
| F1 | Pre-combat 3×3 formation deployment | Deployment zone, portraits, overview |
| F2 | Spirit Guardians + Sleet Storm, spell drawer open | Spell VFX, lighting from magic, UI drawer |
| F3 | F2 rotated 90° (E) | Rotation consistency of lighting/shadows |
| F4 | Fog Cloud persistent field | Mist shader vs. ambient mist |
| F5 | Shared sight with boulder LOS shadows + Hollowbeck shaft | Fog of war, pit rendering |
| F6 | Measured room, 2×2 Giant Spiders, 3D structure | Large units, walls, interior profile |
| F7 | Shield reaction decision pause | Interrupt presentation |
| F8 | Mid-move hover: hero selected, cursor on a reachable tile 4+ tiles away | Movement outline, path preview |
| F9 | Combat aftermath: at least one downed enemy, several hits taken | Persistent traces (blood, corpses) |

### 5.3 Variant protocol (how Sven makes taste decisions)

- For any subjective parameter group (grade, fog darkness, unit scale, outline weight, UI panel style…), create **2–3 presets that differ meaningfully** (not 5% steps). Example: *A = restrained, B = recommended, C = bold.*
- Render the same fixture with each preset, compose one labelled image (A | B | C), and ask Sven to pick. Always state which one you recommend and why in one sentence.
- Apply the choice to the base config, delete the losing presets.

### 5.4 Phase report format

```
## Phase N report
- What changed (bullets, ≤10)
- Comparison images: docs/visual/phase-N/compare/*.png
- Readability contract: F1..F9 × items 1–9 → pass/fail table, notes on any fail
- Performance: frame time before/after, post stack cost
- Variants awaiting decision: <image path> + recommendation
- New backend presentation fields (if any) + tests
- Open issues / risks for later phases
```

---

## 6. Phases

Dependency order: **0 → 1 → 2 → 3 → 4 → 5 → 6**, plus **7** and **8** (grouped into the 5 approved review milestones above). Phase 3 depends on the ground shader from Phase 2.

### Phase 0 — Audit and foundations
- `docs/visual/AUDIT.md`, `docs/visual/REDESIGN_SPEC.md`
- `map-visualizer/lib/look.config.ts` (Appendix A + Phase 7/8 config blocks, `?look=`, ambient profiles)
- `?tune=1` live tuning panel + "Copy config" + frame-time readout
- `?visualQA=1` deterministic presentation clock & seeded RNG (`lib/visualClock.ts`, `lib/seededRandom.ts`)
- Hide Next.js dev indicator (`devIndicators: false`)
- Deterministic F1–F9 fixtures + `scripts/visual-capture.ts` + baseline in `docs/visual/phase-0/before/`

### Phase 1 — Light, tone and post-processing
- Unified `EffectComposer` + `LayeredScenePass` (`GROUND_LAYER` → Ground-only `N8AO` or contact-AO fallback → clear depth → `SPRITE_LAYER`) → Mipmap `Bloom` → `ToneMapping` (AgX/ACES, no double tone-mapping) → `GrimGrade` → `Vignette` → 24fps `Noise` → `SMAA`.
- World-fixed key `DirectionalLight` (38° elevation, upper-left azimuth, 2048 PCF shadows, true 3D casters only) + low `HemisphereLight`.
- Dynamic point-light pool (cap 8, no shadows): `FlickerLight` for braziers/lanterns/carried torches/burning webs + spell area/projectile/impact lights, visibility-gated.
- Ambient profiles `blackmarsh-dusk` and `interior-dim`.

### Phase 2 — Ground, terrain and world edge
- Continuous subdivided ground plane (playable + 6-tile margin fading to `edgeVoid`), CSM over `MeshStandardMaterial`.
- 6 CC0 1K PBR tiling surfaces (mud, wet mud/puddle, dead grass, flagstone, packed dirt, reeds/moss) with domain-warped organic height-blended borders, macro albedo variation, wet specular puddles, overcast cloud-shadow drift; existing painted adventure room tiles wrapped in the same lit/puddle/fog/isoline shader.
- Remove tan prop squares → soft prop ground AO decals; seeded prop variation + tree/foliage wind sway; instanced ground scatter clearing 0.35 tile around unit feet; recessed 3D Hollowbeck shaft; triplanar weathered stone/plaster measured walls/ledges; thin ambient marsh mist.

### Phase 3 — Overlays, grid and fog of war
- World-XZ bilinear `DataTexture` isoline fields in ground shader: pale-steel movement outline + faint edge band, tarnished-gold deployment zone + slot brackets, cursor-local fading grid lines, hover lift + ticks, damage-type AoE previews.
- Rust corner brackets for `strike_tiles`, pulsing tarnished-gold active unit ring, exact backend `reachable_routes` path preview ribbon with footstep dots & cost badge (`4 / 6`).
- Soft-edged atmospheric Fog of War (85% desat, 22% value, `#121416` tint, ≤ 40% clamp, `±0.35` tile edge, dim terrain-memory props, dark fog mist strictly over unseen tiles, lights never brightening hidden tiles).

### Phase 4 — Units: scale, light, outline, grounding, idle life
- Heroic scale & default zoom (medium 80–110 px tall at 1440×900, large 2×2 `1.7×`), synced dynamically with `scripts/qa_canvas.py`.
- CSM lit billboard shader: 50° upward-tilted normal + half-Lambert wrap lighting + `spriteLightFloor` (0.55) for Q/E brightness parity, screen-space `1.5 px` `#0D0B0A` ink outline with 15% hostile rust rim, directional blob shadows, seeded idle breathing, grim downed/corpse staging, hover/recent-hit HP bars, restyled status badges, lit billboard trees.

### Phase 5 — Combat feel ("juice")
- Presentation-only backend pass-through: `CombatPlayback.damage_type`, `CombatPlayback.target_results`, `PendingDecisionView.trigger_unit_id`.
- Procedural pose choreography (melee anticipation/lunge/hold/return, ranged recoil, hit white flash + knockback, miss perpendicular sidestep, downed slump + growing pool, surface-aware step bob + dust/mud splashes).
- Playback-clock hit-stop (70ms / 120ms crit), squared-trauma screen shake (max 6px, Reduce motion toggle), floating *Alegreya SC* damage numbers, 64-cap instanced persistent traces (creature-type blood/bone/ichor/debris + fire scorch + cold frost), damage-type impact bursts + flash lights, visibility-safe camera pan + 300ms Q/E yaw tween + crit punch-in, turn/round banners, reaction interrupt spotlighting + styled card, GPU-instanced ambient particles.

### Phase 6 — UI reskin and layout
- Full-bleed 100% map viewport (≥ 80% unobstructed) with top/bottom dark gradient scrims; `qa_canvas.py` synced.
- *Alegreya SC* + *Alegreya Sans* (`next/font/google`), tabular numerals, `#15120F` 88% `feTurbulence` panels (`radius ≤ 2px`), zero blue / zero system fonts.
- Top-center portrait medallion Initiative ribbon, refined left party column with crimson HP bars/conditions/concentration, compact bottom-center action bar (mini card with segmented movement + Action ◆ / Bonus ◇ / Reaction ▲ pips, weapon-set toggle, 48×48 framed painted icons in Actions/Abilities/Spells tabs, rich tooltips replacing "Details" links), iron/rust End Turn, collapsible faded Combat Log, "?" Help + Reduce motion overlay, accessible focus states, ≥ 4.5:1 body contrast.

### Phase 7 — Spatial & surface-aware soundscape
- Web Audio sound manager (CC0 SFX logged in `ASSETS.md`), volume + mute + `?visualQA=1` silent.
- Hooked to playback events, damage types, surface-aware footsteps (mud squelch vs. stone), UI clicks, ambient loops (`blackmarsh-dusk`, `interior-dim`), positional torch crackle. Zero audio from hidden actors.

### Phase 8 — Depth polish
- Generated sprite normal maps blended into `SpriteLitMaterial`.
- Weather & lighting profiles: `blackmarsh-rain` (rain streaks, puddle ripples, drenched roughness) and `night` (moonlight, dominant torches).
- Reflective animated water shader for `water_tiles`.
- Camera-facing measured-room wall cutaway when walls obscure units.

---

## Appendix A — `look.config.ts` starting values

See `map-visualizer/lib/look.config.ts` for the live strongly-typed canonical source of truth.

## Appendix B — Shader sketches

- `GrimGradeEffect`: `map-visualizer/lib/shaders/GrimGradeEffect.ts`
- Ground isolines & fog of war: `map-visualizer/lib/shaders/TerrainGroundShader.ts`

## Appendix C — Quick checklist per milestone

- [ ] Read §1–§5
- [ ] Baseline captured (F1–F9)
- [ ] All look values in `look.config.ts`, tunable via `?tune=1`
- [ ] visualQA captures pixel-identical across two runs
- [ ] Comparison images composed
- [ ] Readability contract table filled
- [ ] Performance measured
- [ ] Variants presented (where the phase asks for them) with a recommendation
- [ ] No rules logic added to the frontend; any new backend fields are presentation-only and tested
- [ ] New assets logged in `ASSETS.md` (CC0/OFL/MIT only)
- [ ] 0 console errors, 0 page errors, 0 HTTP 4xx/5xx in captures

# Model 5 Player Classes — Dwarf Paladin & Halfling Woodland Druid

Commissioned in the 6-model parallel asset pipeline to close two missing SRD 5.2 class appearances (`paladin` currently falling back to `fighter`, `druid` currently falling back to `cleric` in `engine-backend/srd/character.py::CLASS_KIND`) and two missing SRD playable species (`dwarf`, `halfling`).

**Status (2026-12-17):** **COMPLETE — ALL 10 SHEETS (`idle`, `attack`, `defend`, `hit`, `downed` × 2 heroes) + BOTH `384x512` PORTRAITS PASS CHECK A.** Every sheet built with `build_sheet.py --no-public-copy`, verified `PASS` with `check_sheet.py`, and visually inspected via `read_file` across all 10 contact sheets, all 20 `1_SW` / `7_SE` raw frames, comparative height strip, and both portraits.

---

## Delivery Summary & Check A Verification Matrix

| Asset | Pose | Target Height | Void Seeds | `check_sheet.py` | Contact + `1_SW`/`7_SE` Inspection |
|---|---|---:|---|---|---|
| `dwarf_paladin` | `idle` | `186` | none | **PASS** | Inspected via `read_file` — spotless |
| `dwarf_paladin` | `attack` | `186` | none | **PASS** | Inspected via `read_file` — compact `1_SW`/`2_W`/`6_E` fixed |
| `dwarf_paladin` | `defend` | `186` | none | **PASS** | Inspected via `read_file` — compact `0_S`/`1_SW` fixed |
| `dwarf_paladin` | `hit` | `186` | none | **PASS** | Inspected via `read_file` — `1_SW` regenerated from left-only refs |
| `dwarf_paladin` | `downed` | `96` | none | **PASS** | Inspected via `read_file` — seamless 8-dir supine rotation |
| `dwarf_paladin` | `portrait` | `384x512` | N/A | N/A (RGB) | Inspected via `read_file` — dark painted chapel backdrop |
| `woodland_druid` | `idle` | `176` | `idle_void_seeds.json` (`2_W`, `6_E`) | **PASS** | Inspected via `read_file` — staff-leg pockets cleared |
| `woodland_druid` | `attack` | `176` | none | **PASS** | Inspected via `read_file` — compact two-handed `0_S`/`1_SW` fixed |
| `woodland_druid` | `defend` | `176` | none | **PASS** | Inspected via `read_file` — spotless 8-dir staff guard |
| `woodland_druid` | `hit` | `176` | `hit_void_seeds.json` (`0_S`, `1_SW`, `2_W`, `4_N`) | **PASS** | Inspected via `read_file` — staff-arm pockets cleared |
| `woodland_druid` | `downed` | `96` | none | **PASS** | Inspected via `read_file` — seamless 8-dir supine rotation |
| `woodland_druid` | `portrait` | `384x512` | N/A | N/A (RGB) | Inspected via `read_file` — dark painted woodland twilight backdrop |

---

## 1. `dwarf_paladin` (Medium `1x1`, `--target-height 186`, `downed --target-height 96`)

### Identity Lock & Landmarks
- **Identity:** Broad-shouldered, stout, short-legged medieval Dwarf Paladin. Bareheaded with stern weathered brow, swept-back chestnut-brown hair streaked with iron-gray (no helmet), thick triple-braided chestnut-iron beard bound with dull iron rings tucked over heavy dull-steel riveted chainmail hauberk and sleeves. Weathered split medieval tabard: **parchment-cream on his anatomical RIGHT** (viewer's left when facing S) and **dark iron-blue on his anatomical LEFT** (viewer's right when facing S). Hammered dull-steel spaulders, worn dark leather war-belt with tarnished steel buckle and right-hip pouch, heavy iron-shod dark brown boots planted squarely.
- **Strict Handedness:** Forged dull-steel one-handed medieval warhammer in **anatomical RIGHT hand**; pointed iron-bound wooden medieval kite shield bearing an austere weathered bronze sunburst emblem with steel boss on **anatomical LEFT forearm**. Grimdark photoreal PBR, ~40° elevated isometric camera, pure `#000000` void, zero glow.
- **South Source Landmarks (`dwarf_paladin_0_S.png`, `1024x1024`):**
  - Foreground vertical extent: `y = 116..962` (`11.3%..93.9%`); crown ~11.3%, shoulders ~24%, belt ~50%, lowest sole ~93.9%.
  - Packed `256x256` cell (`--target-height 186`): `bbox=(38, 55, 178, 241)`, width `140`, height `186`, foot gap `15` (noticeably stockier/shorter than human `fighter` at `210` while bold and crisp on gray tiles).

### Prompts & Repair Notes
- **Idle:** Solo `0_S` calibrated for style/camera against `fighter_0_S.png` and `cleric_0_S.png`, then 2x2 Left+Back (`1_SW, 2_W, 3_NW, 4_N`) and Right+Anchor (`7_SE, 6_E, 5_NE, 0_S`) turnarounds.
- **Attack:** Solo `attack_0_S` committed right-hand downward warhammer strike with shield pulled aside, then Left+Back & Right 2x2 turnarounds. Repaired `2_W`, `3_NW`, `1_SW`, and `6_E` with compact narrow boot footprints directly beneath hips so `foot_contact_x` and `center x` stay centered within `check_sheet.py` tolerances.
- **Defend:** Solo `defend_0_S` raised sunburst kite-shield brace over sternum, then Left+Back & Right 2x2 turnarounds. Repaired `0_S` and `1_SW` with warhammer held upright tucked tightly near right shoulder and level boots (clearing `center x` from `78` into tolerance and sharpening 45° SW facing).
- **Hit:** Solo `hit_0_S` torso recoil / grimace / jarred shield & warhammer, then Left+Back & Right 2x2 turnarounds. During raw-frame visual inspection, caught slight rightward gaze on `hit_1_SW.png` and regenerated `hit_1_SW` using left-only references (`dwarf_paladin_1_SW.png`, `dwarf_paladin_2_W.png`) for strict bottom-left facing.
- **Downed:** Solo `downed_0_S` supine on implied flat ground plane (crown South, boots North, shield viewer's left, warhammer viewer's right, matching `human_female_cleric_downed` 0_S), then Left+Back & Right 2x2 clockwise supine turnarounds stitched at `--target-height 96`.
- **Portrait:** 3:4 painted CRPG party-bar bust from `dwarf_paladin_0_S.png` against dark weathered stone chapel backdrop, downsampled via LANCZOS to `384x512` RGB.

---

## 2. `woodland_druid` (Small `1x1`, `--target-height 176`, `downed --target-height 96`)

### Identity Lock & Landmarks
- **Identity:** Compact, sturdy weathered adult Halfling Woodland Druid (Small `1x1` proportions — noticeably shorter and lighter-framed than human fighter and dwarf paladin). Bareheaded (no hood pulled up), messy windblown auburn hair, keen weathered earthy face, subtle small halfling ears tucked into hair. Layered moss-brown boiled hide armor (stitched leather cuirass and forearm bracers over dark charcoal-brown linen tunic), draped lichen-olive rough wool cloak fastened at collarbone with a carved bone-and-holly brooch, practical worn leather belt with dried herb bundles and small canvas herb pouch, earth-brown trousers, sturdy soft-soled woodland leather boots planted squarely.
- **Strict Handedness:** Gnarled dark oak quarterstaff topped with coarse twine-bound dry deer antlers gripped in **anatomical RIGHT hand** (antler tips slightly above head height, staff ferrule above boot-sole height); **anatomical LEFT hand empty** (except two-handed parrying/overhead strike grips in defend/attack). Grimdark photoreal PBR, ~40° elevated isometric camera, pure `#000000` void, zero glow, zero runes or green magic haze.
- **South Source Landmarks (`woodland_druid_0_S.png`, `1024x1024`):**
  - Foreground vertical extent: `y = 82..966` (`8.0%..94.3%`); antler top ~8.0%, crown ~13.5%, shoulders ~28%, belt ~52%, staff ferrule ~89%, lowest boot sole ~94.3%.
  - Packed `256x256` cell (`--target-height 176`): `bbox=(44, 65, 158, 241)`, width `114`, height `176`, foot gap `15`.

### Prompts, Void Seeds & Repair Notes
- **Idle:** Solo `0_S`, Left+Back & Right turnarounds (`2_W, 4_N, 5_NE, 6_E`), plus dedicated 3-diagonal repair grid (`1_SW, 3_NW, 7_SE`) after rejecting attempt-1 misaligned diagonals. Applied `assets/sprites/characters/player/woodland_druid/idle_void_seeds.json` (`2_W` at `[0.3984, 0.6543]`, `6_E` at `[0.5762, 0.7129]`) to clear enclosed staff-to-leg black voids.
- **Attack:** Solo `attack_0_S` + Left+Back & Right 2x2 turnarounds. Repaired `0_S`, `1_SW`, and `7_SE` with compact narrow two-handed downward diagonal antler-staff strikes centered over the torso so all 8 directions pass `center x` and `foot x`.
- **Defend:** Solo `defend_0_S` two-handed diagonal quarterstaff guard across chest + Left+Back & Right 2x2 turnarounds — passed Check A cleanly on first stitch.
- **Hit:** Solo `hit_0_S` wincing backward jolt with flaring cloak + Left+Back & Right 2x2 turnarounds. Applied `assets/sprites/characters/player/woodland_druid/hit_void_seeds.json` (`0_S` `[0.2959, 0.5127]`, `1_SW` `[0.3418, 0.5879]`, `2_W` `[0.3516, 0.543]`, `4_N` `[0.6797, 0.6621]`) to clear enclosed staff-to-arm pockets.
- **Downed:** Solo `downed_0_S` supine (crown South, boots North, right arm + parallel antler quarterstaff viewer's right, empty left arm viewer's left), then Left+Back & Right 2x2 clockwise supine turnarounds stitched at `--target-height 96`.
- **Portrait:** 3:4 painted CRPG party-bar bust from `woodland_druid_0_S.png` against dark painted woodland twilight forest backdrop, downsampled via LANCZOS to `384x512` RGB.

---

## SHA-256 Digests of All 12 Shipped Assets

| File | Size | Bytes | SHA-256 |
|---|---|---:|---|
| `assets/sprites/characters/player/dwarf_paladin/dwarf_paladin_spritesheet_2048x256.png` | `2048x256` RGBA | `269013` | `7a4fde4d46ef18a7380e43d7c7f2beb768b913b16b639f118811e1c05c13c7af` |
| `assets/sprites/characters/player/dwarf_paladin/dwarf_paladin_attack_spritesheet_2048x256.png` | `2048x256` RGBA | `287122` | `c4d8055eb6aee6f2f736b627f1a50308fba8e334e639badfe890b34fb6ee3715` |
| `assets/sprites/characters/player/dwarf_paladin/dwarf_paladin_defend_spritesheet_2048x256.png` | `2048x256` RGBA | `288122` | `64b51f99ad50761e1af840cd4064bee6f3efd460d1fe632884e2469e58bea312` |
| `assets/sprites/characters/player/dwarf_paladin/dwarf_paladin_hit_spritesheet_2048x256.png` | `2048x256` RGBA | `293850` | `6148bdc80f4c3b2040e378fb227245f584d39468bc1a458df3d627ca8ee7abd0` |
| `assets/sprites/characters/player/dwarf_paladin/dwarf_paladin_downed_spritesheet_2048x256.png` | `2048x256` RGBA | `139282` | `c0a95b37abd0d1c79da0032653da32dd65beff800ceb086df7f17f01607d3a74` |
| `assets/sprites/portraits/dwarf_paladin/dwarf_paladin_portrait.png` | `384x512` RGB | `370948` | `a644c7e131f9822698c35c3bff8080c2f6b028aac3b828e5fbcde47b36650060` |
| `assets/sprites/characters/player/woodland_druid/woodland_druid_spritesheet_2048x256.png` | `2048x256` RGBA | `185996` | `f875b9bbab0c1d2fcfa210c4e7870de0d95745f694e759587dcac442dc89143b` |
| `assets/sprites/characters/player/woodland_druid/woodland_druid_attack_spritesheet_2048x256.png` | `2048x256` RGBA | `246042` | `cb11b18239b6046236d58af9513f33911ea1cf438e4c8ab7dde460ae3bf20aaa` |
| `assets/sprites/characters/player/woodland_druid/woodland_druid_defend_spritesheet_2048x256.png` | `2048x256` RGBA | `214515` | `6070adf2c674eb277e45a6f9e829e8a467c0685435fac3bea9abcfde12c74893` |
| `assets/sprites/characters/player/woodland_druid/woodland_druid_hit_spritesheet_2048x256.png` | `2048x256` RGBA | `229999` | `2871403b0bfc49c5972b7fa55fc874916f98df8b9b9a3dc5ba375559ed773884` |
| `assets/sprites/characters/player/woodland_druid/woodland_druid_downed_spritesheet_2048x256.png` | `2048x256` RGBA | `127041` | `4110e87a04e426c3f122c2d44cae2ef3392a04e8a9f0887e70a672cf2ba9b216` |
| `assets/sprites/portraits/woodland_druid/woodland_druid_portrait.png` | `384x512` RGB | `353731` | `044d6237fb8f75fd70c4d91aa55e3feb4e00124f06eba63402019ea5ff4f006f` |

---

## Check B / Check C & Character Creator Picker Integration Handoff

All source renders, raw frames, sheets, void seed manifests, portraits, and `proposed-bindings.json` files are ready for sequential integration:

1. **Asset index & sync:**
   - Merge `proposed_assets_index_entries` from `assets/sprites/characters/player/dwarf_paladin/proposed-bindings.json` and `assets/sprites/characters/player/woodland_druid/proposed-bindings.json` into `assets_index.json`.
   - Run `uv run --project engine-backend --locked python scripts/sync_assets.py --write` to mirror sheets, raw frames, portraits, and `assets_index.json` into `map-visualizer/public/assets/`.
2. **Backend wiring:**
   - `engine-backend/models.py`: add `"dwarf_paladin"` and `"woodland_druid"` to `UnitKind`.
   - `engine-backend/srd/classes.py`: add `"dwarf_paladin": "paladin"` and `"woodland_druid": "druid"` to `KIND_TO_KIT`.
   - `engine-backend/srd/character.py`: update `CLASS_KIND["paladin"] = "dwarf_paladin"` and `CLASS_KIND["druid"] = "woodland_druid"`.
   - `engine-backend/character_art.py`: no code edit required — `appearance_options()` automatically discovers any `sprites/characters/player/` `IDLE` entry whose `attack`, `defend`, `hit` poses and `PORTRAITS` exist on disk and surfaces `Dwarf Paladin` and `Woodland Druid` in the Character Creator appearance picker.
   - `engine-backend/game.py` & `engine-backend/main.py`: register `?check=dwarf_paladin` and `?check=woodland_druid` preview spawns adjacent to the mage/fighter for Check B.
3. **Frontend wiring:**
   - `map-visualizer/lib/types.ts`: add `"dwarf_paladin"` and `"woodland_druid"` to `UnitKind`.
   - `map-visualizer/lib/assets.ts`: wire `IDLE`, `POSES` (`attack`, `defend`, `hit`, `downed`), and `PORTRAITS` (`portraitForKind`) with `?v=1`.
4. **Live Visual Checks (Check B & Check C via Playwright MCP):**
   - Battle map (`?check=dwarf_paladin`, `?check=woodland_druid`): capture 4 isometric camera yaws (`E` × 3) + default-camera `?pose=attack|defend|hit|downed`, inspect every PNG to verify zero ghosting on gray/occupied tiles, grounded boots, comparative height (`fighter` 210 > `dwarf_paladin` 186 > `woodland_druid` 176), and silhouette readability.
   - Character Creator & HUD: open Character Creator, verify `Dwarf Paladin` and `Woodland Druid` appear in the appearance picker with `384x512` portraits, create a Dwarf Paladin and Halfling Druid, enter battle, and confirm party-bar HUD portraits match idle South.

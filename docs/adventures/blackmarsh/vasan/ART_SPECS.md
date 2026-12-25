# Blackmarsh — Vasan Succession & Coastal Conflict: Art Reuse & Commission Specs

Status: **Core Art Complete, Synced & Live-Playwright Verified (`10/10` Scenes, `giant_crab` + `vasan_berserker` + `vasan_huscarl` `4×8` Sheets + Portraits, `8/8` Leader Portraits) — Optional `reef_crab_matriarch` Partial Source-Only**

Date: 13 December 2026

Reference Skills: [`.agents/skills/asset-creation/SKILL.md`](../../../../.agents/skills/asset-creation/SKILL.md) · [`proposed_presentation.json`](proposed_presentation.json)

> **Synced & Verified Status (13 December 2026):**
> - **Synced in `assets_index.json` & `map-visualizer/public/assets/` (`10/10` scenes + coast map):** All 9 opaque RGB exploration stills (`1344×756` PNG) and the 3:2 coast map (`vasan_coast_map-v1.png`, `1536×1024` PNG) are registered, synced via `scripts/sync_assets.py --write`, and visually verified live inside `VasanArcWorkspace`.
> - **Synced & Live-Verified Combatants (`3/3` core packages):** `giant_crab` (`--target-height 148`), `vasan_berserker` (`--target-height 210`), and `vasan_huscarl` (`--target-height 210`) — all `12×8` (`96/96` frames) `2048×256` RGBA binary-alpha sheets (`idle`, `attack`, `defend`, `hit`) + `384×512` RGB portraits passed Check A (`check_sheet.py`), are registered in `assets_index.json` (`784` keys), wired into `UnitKind` / `SPECIAL_DEMOS` (`?check=giant_crab|vasan_berserker|vasan_huscarl`) / live campaign spawns, and passed live isolated Playwright Check B (4 camera yaws × 4 poses) & Check C (3:4 Initiative HUD portraits).
> - **Synced & Live-Verified Leader Portraits (`8/8`):** `king_ragnar`, `chief_yngvar`, `egil_longhair`, `chief_kalfvald`, `hamdir`, `chief_bjarni` (medieval bareheaded redo), `tavis_mannann`, and `kostbera_seeress` (`384×512` RGB PNGs) rendered and visually inspected live inside the Slice 1 & Slice 2 exploration scenes.
> - **Completed & Live-Verified Large `2×2` Boss (`4/4` combatant packages complete on 13 December 2026):** `reef_crab_matriarch` (§2.2 / §5, `--target-height 190`) completed all `4×8` (`32/32` frames) `2048×256` RGBA binary-alpha sheets (`idle`, `attack`, `defend`, `hit` with `hit_void_seeds.json`) + `384×512` RGB portrait, passed Check A, was indexed in `assets_index.json` (`798` keys) and wired into `UnitKind` / `?check=reef_crab_matriarch` / `VASAN_STANDIN_KINDS`, and passed live isolated Playwright Check B (4 camera yaws + 3 combat poses) and Check C (3:4 HUD inspect portrait, `0` errors).

---

## 1. Indexed Reusable Art (`assets_index.json` Read-Only Audit)

The following existing assets in `assets_index.json` cover baseline humanoids and Blackmarsh departure points without commissioning duplicate humanoid sprite sheets in Phase 1:

| Role in Vasan Arc | Existing Indexed Key | Usage Policy |
| --- | --- | --- |
| `warrior_infantry` / `2015` Vasan pickets | `bandit_short_sword`, `river_bandit` | Reuse indexed humanoid warrior/raider sheets (`kind` mapping at sequential integration). |
| `berserker` / `vasan_huscarl` / Vasan warleaders | `fighter`, `human_male_fighter_two_handed_sword` | Reuse indexed heavy/two-handed martial sheets for Phase 1 combat rehearsal; optional dedicated `vasan_berserker` commission below if desired. |
| `tavis_mannann` (`Clr8`) | `cleric`, `human_female_cleric` (placeholder stand-in only) | Dedicated sea-priest HUD portrait specified below; battle-map sprite optional since Tavis is primarily sanctuary/dialogue. |
| `kostbera_seeress` (`2707`) | *(Dialogue portrait only)* | Non-combat seeress on driftwood spit needs no speculative 8-dir combatant sprite sheet unless later turned into an active combatant. |
| `0913` Departure Backdrop | `blackmarsh/harbor.png`, `blackmarsh/region.png` | Read-only departure context from Castle Blackmarsh Harbor. |

---

## 2. Missing Combatant Sprite Sheets (`.agents/skills/asset-creation/SKILL.md`)

All new grid combatants require **4 held 8-direction sheets** (`idle`, `attack`, `defend`, `hit` at `2048×256` RGBA binary-alpha `[0 or 255]`, `S, SW, W, NW, N, NE, E, SE` clockwise from South, `~40°` elevated isometric on pure `#000000` void, zero floor/glow/text) **plus** a `384×512` 3:4 HUD portrait, passing `check_sheet.py` + Check A/B/C before `UnitKind` registration.

### 2.1 `giant_crab` (`2706` Giant-Crab Hunting Island — Medium Beast, `1×1`)
- **Target staging paths (source-only during Phase 1):**
  - `assets/sprites/enemies/giant_crab/giant_crab/{idle,attack,defend,hit}` → `giant_crab_*_spritesheet_2048x256.png`
  - `assets/sprites/portraits/giant_crab/giant_crab_portrait.png` (`384×512` RGB)
- **Scale & Check Commands (`target_height = 148` for low wide crustacean):**
  ```powershell
  python .agents\skills\asset-creation\scripts\build_sheet.py --stem giant_crab --pose <idle|attack|defend|hit> --target-height 148 --asset-dir assets\sprites\enemies\giant_crab\giant_crab --no-public-copy
  python .agents\skills\asset-creation\scripts\check_sheet.py --stem giant_crab --pose <idle|attack|defend|hit> --target-height 148 --asset-dir assets\sprites\enemies\giant_crab\giant_crab
  ```
- **Visual Identity Lock (South master `giant_crab_0_S`):**
  - Armored barrel-sized coastal decapod crustacean in dark olive-slate, barnacle-crusted mottled terracotta-brown shell, pale bone-ochre underside highlights, two heavy asymmetrical pincer claws held forward, six jointed chitin legs tucked cleanly inside the `256×256` square. No glowing eyes, water base, or sand floor.
  - **4 held poses:**
    - `idle`: Balanced armored crouch with claws raised defensively at chest height.
    - `attack`: Lunging forward clamp with dominant right pincer snapped wide open ahead along facing direction.
    - `defend`: Tucked low carapace dome bracing forward claws tight over face/eyes.
    - `hit`: Rearward shell recoil with legs splayed back and cracked chitin fleck spray.

### 2.2 `reef_crab_matriarch` (`2706` Hunting Boss — Large `2×2` Beast, Optional Distinct Variant)
- **Target staging paths:** `assets/sprites/enemies/reef_crab_matriarch/reef_crab_matriarch/` (`target_height = 190`) + `assets/sprites/portraits/reef_crab_matriarch/reef_crab_matriarch_portrait.png`.
- **Visual Identity Lock:** Massive scarred slate-crimson matriarch crustacean encrusted with pale limpets and jagged tidal kelp strands along its dorsal ridge, noticeably broader/taller than `giant_crab` (`footprint_squares = 2`).

---

## 3. Dedicated Vasan NPC HUD Portraits (`384×512` 3:4 Opaque RGB)

Grounded dark painterly CRPG bust style (matching `Harbormaster Halvor`, `Sir Causari`, `Elder Maren Vael`), zero text/frame/border:

| Portrait Staging Path | Character & Source Anchor | Visual Brief (384×512 RGB, SHA-256) |
| --- | --- | --- |
| `assets/sprites/portraits/king_ragnar/king_ragnar_portrait.png` | **King Ragnar the Ringless** (`2505` Castle Taldane, `Ftr9`, RTF L394–399) | Gaunt weathered northern king in late 40s, braided iron-grey beard, scarred brow, worn sea-wolf pelt mantle over tarnished ring-mail (`1c4a1c205c63`). |
| `assets/sprites/portraits/chief_yngvar/chief_yngvar_portrait.png` | **Chief Yngvar** (`2509` Gamla, `Ftr12`, RTF L400–403) | Broad-shouldered imposing Vasan warlord in early 50s, close-braided russet-grey beard, steel-studded leather and plate gorget, scarred cheek (`41a6664f39d9`). |
| `assets/sprites/portraits/egil_longhair/egil_longhair_portrait.png` | **Egil Longhair** (`1406` Raiding Fleet, `Ftr8`, RTF L324–325) | Wild-eyed sea-raider chief in mid 30s, long wind-knotted blond hair bound with bone rings, salt-crusted chain shirt and dark wool cloak (`e517df06e628`). |
| `assets/sprites/portraits/chief_kalfvald/chief_kalfvald_portrait.png` | **Chief Kalfvald** (`2704` Daretop, `Ftr8`, RTF L406–409) | Aging weathered veteran in late 60s, white braided mustache, sunken resolute eyes, patched splint shoulder over heavy homespun wool (`d4edbdfafd78`). |
| `assets/sprites/portraits/hamdir/hamdir_portrait.png` | **Hamdir** (`2704` Daretop, `Ftr7`, RTF L406–409) | Sharp-featured restless warrior in late 20s, dark unkempt hair, practical oiled brigandine collar and iron cloak pin (`76585f99ca2b`). |
| `assets/sprites/portraits/chief_bjarni/chief_bjarni_portrait.png` | **Chief Bjarni** (`2411` Ysby, `Ftr5`, RTF L388–391) | Stocky salt-tanned coastal chief in mid 40s, bareheaded windswept grey-brown hair, rawhide-laced leather jerkin over worn mail, charcoal cloak with iron ring-pin (`28de6e382d29`). |
| `assets/sprites/portraits/tavis_mannann/tavis_mannann_portrait.png` | **Tavis of Mannann** (`1515` Shrine, `Clr8`, RTF L332–333) | Calm weather-lined sea-priest in 50s, windblown grey hair, bronze wave-spiral amulet over storm-blue robes (`b3e48c4b0a4b`). |
| `assets/sprites/portraits/kostbera_seeress/kostbera_seeress_portrait.png` | **Kostbera** (`2707` Driftwood Hut, RTF L412–413) | Elderly weathered coastal seeress in salted grey-green shawl and bone-beaded driftwood charms with kelp smoke behind (`65083fddec21`). |

---

## 4. Exploration Scene & Coast Map Paintings (`1536×1024` / `1344×756` Opaque RGB)

All scene paintings target `assets/scenes/blackmarsh_vasan/` with `proposed-bindings.json` matching `proposed_presentation.json` URLs (`/assets/scenes/blackmarsh_vasan/<name>-v1.png`), keeping foreground empty of combatant actors:

1. **`vasan_coast_map-v1.png`** (`site_map`, 3:2): Hand-painted nautical chart of Blackmarsh's eastern Grey Sea & Sheltered Bay coast (`2411` Ysby, `1515` Mannann Isle, `2707` Driftwood Spit, `2706` Reef Shoals, `2015` Shingle Cove, `1406` Drift Reefs, `2509` Gamla dyke, `2505` Castle Taldane headland, `2704` Daretop shore) matching `blackmarsh/region.png` painterly style. **No baked UI labels.**
2. **`ysby_harbor-v1.png` (`2411`):** Low coastal turf-roofed timber hall, cedar cod-drying racks, tarred skiffs hauled on grey shingle beside cold sea mist.
3. **`tavis_shrine-v1.png` (`1515`):** Basalt sea-stack chapel with weathered rune-carved stones, whalebone lantern posts, and a single-mast rescue boat moored in calm cove water.
4. **`kostbera_hut-v1.png` (`2707`):** Lonely driftwood-plank hut crouched amid salt grass on windward gravel, blackened kelp-smoke fire ring in foreground.
5. **`crab_shoals-v1.png` (`2706`):** Jagged black-slate tidal pools, shattered wicker traps, half-buried longship rib-timbers, distant anchored longships past surf breakers.
6. **`supply_cove-v1.png` (`2015`):** Foggy sheltered shingle cove stacked with tarred water barrels, spare ash oars, and driftwood windbreaks.
7. **`egil_anchorage-v1.png` (`1406`):** Two dragon-prowed Vasan longships riding cold grey swells off jagged reef shoals under pale pre-dawn sky.
8. **`taldane_hall-v1.png` (`2505`):** Slate-walled coastal fortress and timber mead-hall hearth with long oak benches, iron shields along beams, and scarred hunting hounds by cold embers.
9. **`gamla_thingstead-v1.png` (`2509`):** Raised timber causeway across dark western peat-marsh entering a sturdy ditch-and-palisade farmstead and ash-pillared Thingstead hall.
10. **`daretop_hall-v1.png` (`2704`):** Broad grain-drying barns, river-barge wharf, and prosperous timber hall overlooking calm eastern tidal meadows.

---

Blackmarsh setting credit: Robert S. Conley, copyright 2011, Bat in the Attic Games; CC BY 4.0. Rules attribution: [NOTICE](../../../../NOTICE).

---

## 5. Vasan Combatant Sprite Commission Status (13 December 2026)

| Package | Asset dir | Target height | Status |
| --- | --- | --- | --- |
| `vasan_berserker` (SRD 5.2 Monsters -> Berserker p. 260, `rules/SRD_CC_v5.2.pdf`; Egil Longhair's raiders) | `assets/sprites/enemies/vasan/vasan_berserker/` | `210` (default) | **Complete, synced & live-verified (`4×8` sheets + `384×512` RGB portrait + `catalog.json` + `proposed-bindings.json`).** All `32/32` frames passed `check_sheet.py`, synced in `assets_index.json` / `map-visualizer/public/`, wired into `UnitKind` / `?check=vasan_berserker` / live spawns, and passed isolated Playwright Check B (4 yaws × 4 poses) & Check C (`2015` live battle Initiative portrait). |
| `vasan_huscarl` (SRD 5.2 Monsters -> Warriors -> Warrior Infantry pp. 333–334 & Warrior Veteran p. 334, `rules/SRD_CC_v5.2.pdf`; Ragnar's and Yngvar's hearth-guards) | `assets/sprites/enemies/vasan/vasan_huscarl/` | `210` (default) | **Complete, synced & live-verified (`4×8` sheets + `384×512` RGB portrait + `catalog.json` + `proposed-bindings.json`).** All `32/32` frames passed `check_sheet.py`, synced in `assets_index.json` / `map-visualizer/public/`, wired into `UnitKind` / `?check=vasan_huscarl` / live spawns, and passed isolated Playwright Check B (4 yaws × 4 poses) & Check C (`2015` picket & `2704` Hamdir holmgang Initiative portraits). |
| `reef_crab_matriarch` (optional Large 2×2; SRD 5.2 Animals -> Giant Crab p. 347 chassis, `rules/SRD_CC_v5.2.pdf`) | `assets/sprites/enemies/giant_crab/reef_crab_matriarch/` | `190` | **Partial (paused on `429 RESOURCE_EXHAUSTED`, resets in ~2h47m).** `idle` (`8/8` frames + `reef_crab_matriarch_spritesheet_2048x256.png`) passed `check_sheet.py --target-height 190` and contact-sheet + SW/SE visual review; `attack` `0_S`–`6_E` (`7/8` source renders) staged. Remaining before catalog/bindings: `attack_7_SE`, `defend` (8), `hit` (8), and `384×512` portrait. |

### Staged SHA-256 Digests (`vasan_berserker`, `vasan_huscarl`, `reef_crab_matriarch` idle)

| Artifact | Dimensions / Mode | Bytes | SHA-256 |
| --- | --- | ---: | --- |
| `assets/sprites/enemies/vasan/vasan_berserker/vasan_berserker_spritesheet_2048x256.png` | `2048×256` RGBA (binary) | 218,699 | `cf22d0fb5b6f8f47d5d65529960a7a38312ef7ae31e054f367871ff2d3f971b5` |
| `assets/sprites/enemies/vasan/vasan_berserker/vasan_berserker_attack_spritesheet_2048x256.png` | `2048×256` RGBA (binary) | 254,094 | `9139bcc3bdcbaf6cfdb5f07e43b0be7baebd215d7950806caa81d266e90d398b` |
| `assets/sprites/enemies/vasan/vasan_berserker/vasan_berserker_defend_spritesheet_2048x256.png` | `2048×256` RGBA (binary) | 224,717 | `69383a5f00a06a17e32f390852c38220c95a4cf33674433fb46d693ec331a364` |
| `assets/sprites/enemies/vasan/vasan_berserker/vasan_berserker_hit_spritesheet_2048x256.png` | `2048×256` RGBA (binary) | 237,093 | `80ca13b48e21a07ad7ddafd87b11125532b6a95a08df55f867a2e2160c8b4bf9` |
| `assets/sprites/portraits/vasan_berserker/vasan_berserker_portrait.png` | `384×512` RGB (opaque) | 357,778 | `29280b3810a382b04c83667e2ea7a5f2514dd41b3b3d50fa6f2aae00579eac46` |
| `assets/sprites/enemies/vasan/vasan_huscarl/vasan_huscarl_spritesheet_2048x256.png` | `2048×256` RGBA (binary) | 239,762 | `157d4893917275fdd12f60dcbde4f16dae644ed12e90b9225786b772a4a5d68b` |
| `assets/sprites/enemies/vasan/vasan_huscarl/vasan_huscarl_attack_spritesheet_2048x256.png` | `2048×256` RGBA (binary) | 255,458 | `0aa29e6ee39f1b72fd3297997f43b56916958e8a018dbbe46876452c26d265b4` |
| `assets/sprites/enemies/vasan/vasan_huscarl/vasan_huscarl_defend_spritesheet_2048x256.png` | `2048×256` RGBA (binary) | 243,729 | `e1bc5799b449051b2ff15b872a86ca3e6c613fd8583f433e5369a609ca707c66` |
| `assets/sprites/enemies/vasan/vasan_huscarl/vasan_huscarl_hit_spritesheet_2048x256.png` | `2048×256` RGBA (binary) | 285,176 | `98df85ca677dd0842ecf653a91158695294efc51d7f3149fcdb3dc078eb8efaa` |
| `assets/sprites/portraits/vasan_huscarl/vasan_huscarl_portrait.png` | `384×512` RGB (opaque) | 384,756 | `9e9d459f1d0b01e5f938bc186b8a15bb090cd4df2a7d627131bb3e9aacb4d9b5` |
| `assets/sprites/enemies/giant_crab/reef_crab_matriarch/reef_crab_matriarch_spritesheet_2048x256.png` | `2048×256` RGBA (binary, partial package) | 446,348 | `dad9443bb1868a46468e011ee9bc3fdf8ea969976a29d682d68fe7feefb65e3f` |

Downed art is not commissioned; the existing renderer idle fallback applies on downed.
Locked identity prompts, body landmarks, void-seed manifests, and resume notes are in
[`prompts/2026-12-12-blackmarsh-vasan-combatant-sprites.md`](../../../../prompts/2026-12-12-blackmarsh-vasan-combatant-sprites.md).

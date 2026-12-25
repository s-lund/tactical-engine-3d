# Model 3 — Blackmarsh Smoking Bay Azure Court Boss Assets (`2416`)

Dates: **16–18 December 2026**
Pipeline Role: **Model 3** (`azure_king` + `sapphire_enchantress`, exclusive write scope)
Status: **Check A COMPLETE — 8/8 Sheets `PASS` (64/64 Frames) + 2/2 `384×512` Portraits Visually Verified (`--no-public-copy`)**

---

## 1. Preflight, Grounding & Scope Compliance

- Verified Pillow interpreter: `mcp-skills\.venv\Scripts\python.exe` (Pillow `12.3.0`).
- `preflight.py` passed for both `assets/sprites/enemies/azure_king` and `assets/sprites/enemies/sapphire_enchantress`.
- Scale/camera/palette references inspected via `read_file` (never copied for identity):
  - `assets/sprites/characters/player/fighter/raw_frames/fighter_0_S.png`
  - `assets/sprites/enemies/autarch_elana/raw_frames/autarch_elana_0_S.png`
- Grounding specs inspected: `docs/adventures/blackmarsh/smoking_bay/PLAN.md`, `docs/adventures/blackmarsh/smoking_bay/ART_SPECS.md`, and `engine-backend/srd/creatures_smoking_bay.py` (`AZURE_KING` Medium `1×1` CR 10 Ftr12; `SAPPHIRE_ENCHANTRESS` Medium `1×1` CR 12 Mu12).
- Exclusive write scope strictly honored: zero edits to `assets_index.json`, `map-visualizer/**`, `engine-backend/**`, `PLAN.md`, or any other `assets/` folder. Every `build_sheet.py` run used `--no-public-copy` and `--contact-sheet tmp/visual-checks/m3-azure-court/<prefix>_contact.png`.

---

## 2. Locked Identity Prompts & Body Landmarks

### 2.1 `azure_king` (Medium `1×1`, `--target-height 210`)

- **Approved South Master:** `assets/sprites/enemies/azure_king/source_renders/azure_king_0_S.png` (`1024×1024` RGB PNG)
- **Measured Landmarks (`azure_king_0_S.png`):**
  - Source foreground bbox: `(241, 114, 748, 964)` (normalized Y span `0.1113`–`0.9414`; crown ≈ `0.111`, shoulders ≈ `0.235`, belt ≈ `0.460`, soles ≈ `0.941`).
  - Fitted `256×256` cell bbox: `(33, 31, 158, 241)` (`height=210`, `foot_pad=15`, `foot_x=127.6`, `center_x=95.0`).
- **Locked Identity Block:**
  > Isolated full-body tactical RPG sprite centered on solid pure black `#000000` void, elevated isometric camera ~40° down from horizontal, grimdark photoreal PBR, muted wet sea-stone / charcoal / pewter / deep slate-azure / tarnished bronze palette, NO floor, NO ground shadow, NO glow, NO cyan magic light, NO bright gold trim. Towering battle-hardened amphibious merman monarch standing solidly planted on two sturdy fin-crested sea-scaled humanoid legs in dark weathered leather-and-bronze greaved boots planted compactly at center (NOT a floating fishtail); weathered pale sea-slate blue-gray skin with neck gill slits and fin-ears, stern bearded royal face, damp dark slate-green swept-back hair, tarnished dark-bronze and dull coral spiked crown, weathered deep-azure and pewter fish-scale cuirass and battered pauldrons over dark kelp-cloth tunic, torn muted ocean-blue wool mantle behind shoulders. **STRICT HANDEDNESS (NEVER MIRROR):** RIGHT hand grips a heavy dull-steel three-pronged maritime trident (top prongs level with crown, butt above soles); LEFT forearm wears a weathered circular barnacle-rimmed tarnished-bronze buckler.
- **Combat Pose Locks:**
  - `attack`: Committed forward trident thrust toward facing direction on compact planted boots (silhouette taller than wide), buckler pulled tight across left ribs.
  - `defend`: Braced shield guard — weathered circular bronze buckler raised forward across chest/front, dull-steel trident angled defensively beside/across guard on compact level boots.
  - `hit`: Staggered recoil from a heavy blow while still standing planted on both boots (NOT falling/crumpled); torso reels slightly back, head grimaces back, trident jarred askew in right hand, buckler jarred wide on left arm.
- **Portrait Lock (`384×512` RGB from `azure_king_0_S.png`):**
  > Classic grimdark CRPG oil-painted chest-up bust portrait (3:4 vertical), exact face, beard, webbed fin-ears, neck gill slits, tarnished bronze spiked crown, deep-azure fish-scale shoulder armor, and torn ocean-blue mantle against dark painted submerged basalt grotto stone and murky deep-water gloom (NOT `#000000` void), NO glow, NO border/text.

### 2.2 `sapphire_enchantress` (Medium `1×1`, `--target-height 210`)

- **Approved South Master:** `assets/sprites/enemies/sapphire_enchantress/source_renders/sapphire_enchantress_0_S.png` (`1024×1024` RGB PNG)
- **Measured Landmarks (`sapphire_enchantress_0_S.png`):**
  - Source foreground bbox: `(285, 130, 688, 962)` (normalized Y span `0.1270`–`0.9395`; crown ≈ `0.127`, shoulders ≈ `0.275`, belt ≈ `0.460`, soles ≈ `0.939`).
  - Fitted `256×256` cell bbox: `(74, 31, 176, 241)` (`height=210`, `foot_pad=15`, `foot_x=128.0`, `center_x=124.5`).
- **Locked Identity Block:**
  > Isolated full-body tactical RPG sprite centered on solid pure black `#000000` void, elevated isometric camera ~40° down from horizontal, grimdark photoreal PBR, muted wet deep-sapphire / dark slate / oxidized silver / charcoal / pale bone-coral palette, NO floor, NO ground shadow, NO glow, NO blue magic aura, NO light halo, NO sparkles. Tall slender imperious female amphibious merman archmage standing solidly planted on two sea-scaled legs in dark damp sea-leather boots visible beneath her split robe hem (NOT a floating fishtail); pale sea-blue / slate-cerulean skin with delicate neck gill frills and webbed fin-tipped ears, sharp cold aristocratic face, dark damp braided hair bound with tarnished silver rings, high-collared pale bone-coral and oxidized-silver filigree mantle over heavy layered dark wet sapphire-slate robes with tarnished-silver trim and dark leather belt sash. **STRICT HANDEDNESS (NEVER MIRROR):** RIGHT hand firmly holds a vertical gnarled weathered driftwood staff topped with an UNLIT raw dark faceted sapphire crystal (crystal near head height, butt near soles, ZERO glow); LEFT hand empty with bare pale sea-blue fingers and thin silver rings.
- **Combat Pose Locks:**
  - `attack`: Committed spell-cast gesture facing target direction — right hand raises gnarled driftwood-and-unlit-sapphire staff slightly forward/upward, left hand thrust forward with splayed pale sea-blue fingers (ZERO glow/sparks/light), planted compact boots.
  - `defend`: Braced arcane ward stance — knees slightly bent, boots planted compactly, unlit driftwood-and-sapphire staff braced diagonally across torso (right hand upper shaft, left hand lower shaft, ZERO glowing barrier).
  - `hit`: Staggered recoil while still standing planted on both boots (NOT falling/crumpled); torso twists/leans slightly back, head winces back, right hand retains tilted driftwood staff, empty ringed left arm flung out for balance.
- **Portrait Lock (`384×512` RGB from `sapphire_enchantress_0_S.png`):**
  > Classic grimdark CRPG oil-painted chest-up bust portrait (3:4 vertical), exact pale sea-blue face, fin-tipped ears, neck gill frills, silver-ringed dark braids, high-collared bone-coral & oxidized-silver filigree mantle, and wet sapphire-slate robes against dark painted submerged carved sea-stone archway and underwater cavern gloom (NOT `#000000` void), ZERO glow, NO border/text.

---

## 3. Fix Loop & Enclosed-Void Cleanup Log

1. **Compactness & Foot-Centering Fixes (Check A):**
   - `azure_king_attack_0_S`, `2_W`, `6_E`, `7_SE`: initial horizontal trident thrusts clipped left/right margins (`center_x` / `foot_x` failures); regenerated with steeper, more compact foreshortened thrusts keeping silhouette taller than wide → `check_sheet.py` **PASS** (8/8).
   - `azure_king_defend_0_S`, `1_SW`, `3_NW`: initial diagonal trident butt extended outside `center_x` tolerance; regenerated with level boots and steeply angled defensive trident → `check_sheet.py` **PASS** (8/8).
   - `azure_king_hit_3_NW`: initial wide mantle/trident flare shifted `foot_x` to `108.7`; regenerated with compact recoil stance → `check_sheet.py` **PASS** (8/8).
   - `sapphire_enchantress_attack_2_W`: initial wide staff extension shifted `center_x` to `78.5`; regenerated with steeply vertical staff close to torso → `check_sheet.py` **PASS** (8/8).
2. **Reviewed `void_seeds.json` Enclosed Background Cleanup:**
   - `assets/sprites/enemies/azure_king/void_seeds.json` (7 reviewed seeds across 6 frames: `4_N`, `6_E`, `defend_5_NE`, `hit_0_S`, `hit_2_W`, `hit_7_SE`) cleared enclosed black pockets between trident shaft and mantle/arm/shin cleanly; `attack` needed zero seeds.
   - `assets/sprites/enemies/sapphire_enchantress/void_seeds.json` (11 reviewed seeds across 11 frames: `0_S`, `3_NW`, `4_N`, `7_SE`, `attack_0_S`, `attack_1_SW`, `attack_4_N`, `attack_6_E`, `hit_1_SW`, `hit_2_W`, `hit_3_NW`) cleared enclosed black pockets between driftwood staff and robe/sleeve cleanly; `defend` needed zero seeds.
   - Every rebuilt gray/checker contact sheet was re-inspected via `read_file` to confirm zero lost armor, robe, trident, or staff pixels.

---

## 4. Final Deliverables & SHA-256 Digests

| Artifact | Dimensions / Mode | Bytes | SHA-256 | Check A Status |
| --- | --- | ---: | --- | --- |
| `assets/sprites/enemies/azure_king/azure_king_spritesheet_2048x256.png` | `2048×256 RGBA` | 265,478 | `5dd3599f56f63112a5454519565c88344591b89d9c886c0e364da5680713f5ce` | **PASS** (8/8 + `void_seeds.json`) |
| `assets/sprites/enemies/azure_king/azure_king_attack_spritesheet_2048x256.png` | `2048×256 RGBA` | 311,835 | `7d561fd3e29711a5cf073260cf7e7c8979cba9bcaf249db2b3d8c8a82cdabd2e` | **PASS** (8/8) |
| `assets/sprites/enemies/azure_king/azure_king_defend_spritesheet_2048x256.png` | `2048×256 RGBA` | 282,369 | `34bd23f8f27b9dce9e910f696049470cf28b16bd3a14e70ac8efb68e6e629e67` | **PASS** (8/8 + `void_seeds.json`) |
| `assets/sprites/enemies/azure_king/azure_king_hit_spritesheet_2048x256.png` | `2048×256 RGBA` | 301,352 | `067176579aa4ae331ed9c6e09a4cdab1494b02eb7cdb1b769ba55cd17504b856` | **PASS** (8/8 + `void_seeds.json`) |
| `assets/sprites/portraits/azure_king/azure_king_portrait.png` | `384×512 RGB` | 365,646 | `4cd69afddaee314faef6435a893b192189c1b98104cc744371f98c4184cbb569` | **VERIFIED** (opaque RGB, visually inspected) |
| `assets/sprites/enemies/sapphire_enchantress/sapphire_enchantress_spritesheet_2048x256.png` | `2048×256 RGBA` | 241,036 | `6fd0a2002a27814d0bfd4faa80900acf4b4665dc0d669613ce239e50293d9931` | **PASS** (8/8 + `void_seeds.json`) |
| `assets/sprites/enemies/sapphire_enchantress/sapphire_enchantress_attack_spritesheet_2048x256.png` | `2048×256 RGBA` | 249,324 | `e2fe556ebe71e194271438f7054951ebc53ae135e63a4033e09a347f233fdd89` | **PASS** (8/8 + `void_seeds.json`) |
| `assets/sprites/enemies/sapphire_enchantress/sapphire_enchantress_defend_spritesheet_2048x256.png` | `2048×256 RGBA` | 262,603 | `2bca2e8e97e7cb53e0576d1023ca94169ef2d3e01e2823a82f3417de124f62e8` | **PASS** (8/8) |
| `assets/sprites/enemies/sapphire_enchantress/sapphire_enchantress_hit_spritesheet_2048x256.png` | `2048×256 RGBA` | 289,956 | `15b29b06763bb9763fa306ea4e14f3a6c096fcce8bb92a49456104562b321c95` | **PASS** (8/8 + `void_seeds.json`) |
| `assets/sprites/portraits/sapphire_enchantress/sapphire_enchantress_portrait.png` | `384×512 RGB` | 355,183 | `2e8d787767a26822817a9194436650275f7377a7250c8a0d13822807173613d7` | **VERIFIED** (opaque RGB, visually inspected) |

---

## 5. Check A / Check B / Check C Handoff Checklist

### Check A (Model 3 — Completed & Verified Locally, `--no-public-copy`)
- [x] `preflight.py` passed for both `azure_king` and `sapphire_enchantress` via `mcp-skills` Pillow `12.3.0`.
- [x] Built all 8 sheets (`idle`, `attack`, `defend`, `hit` × 2) at `--target-height 210` with `--no-public-copy` and reviewed `void_seeds.json`.
- [x] `check_sheet.py` reported **PASS** on all 8 sheets (`64/64` frames, binary alpha `{0, 255}`, mage cell layout).
- [x] Visually inspected all 8 gray/checker contact sheets (`tmp/visual-checks/m3-azure-court/*_contact.png`), all 16 diagonal `raw_frames/*_1_SW.png` & `*_7_SE.png` across all 4 poses, and both `384×512` portraits via `read_file`.
- [x] Finalized `assets/sprites/enemies/azure_king/proposed-bindings.json`, `assets/sprites/enemies/sapphire_enchantress/proposed-bindings.json`, and this SHA-256 log.

### Check B & C (Integrator — Sequential Shared-File & Live Browser Gate)
- [ ] Merge `proposed_assets_index_entries` from both `proposed-bindings.json` files into `assets_index.json` and run `scripts/sync_assets.py --write`.
- [ ] Wire `UnitKind` (`engine-backend/models.py`, `map-visualizer/lib/types.ts`), `SPECIAL_DEMOS` (`?check=azure_king`, `?check=sapphire_enchantress`), `SMOKING_BAY_STANDIN_KINDS["azure_king"]` & `["sapphire_enchantress"]`, `SMOKING_BAY_PORTRAITS["azure_king"]` & `["sapphire"]`, and generated frontend `IDLE` / `POSES` / `PORTRAITS` / `NPC_PORTRAITS`.
- [ ] Run Playwright MCP live battle-map checks (all 4 isometric camera yaws via `E` + default-camera crops for `attack`/`defend`/`hit` poses next to mage/fighter) and visually inspect every captured PNG via `read_file` (confirm zero ghosting, grounded boots, scale parity, facing/handedness coherence, and downed fallback disclosure).
- [ ] Run Playwright MCP live HUD portrait checks (enemy inspect panel + `2416` Azure Court NPC panel for `The Azure King` and `Sapphire Enchantress`) and inspect every captured PNG via `read_file`.
- [ ] Run `scripts/check_invariants.py`, `tsc --noEmit`, and `scripts/verify.py`.

---

Blackmarsh setting credit: Robert S. Conley, copyright 2011, Bat in the Attic Games; CC BY 4.0.
Rules attribution: [NOTICE](../NOTICE).
This work includes material from the System Reference Document 5.2 (“SRD 5.2”) by Wizards of the Coast LLC, available at https://www.dndbeyond.com/srd. The SRD 5.2 is licensed under the Creative Commons Attribution 4.0 International License, available at https://creativecommons.org/licenses/by/4.0/legalcode.

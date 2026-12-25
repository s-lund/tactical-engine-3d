# Model 1 Smoking Bay Boss Spritesheets Delivery & Handoff Log (16–17 December 2026)

Parallel asset-pipeline worker **Model 1** final delivery for both Blackmarsh Smoking Bay bosses (`giant_sea_serpent` and `crystalline_skeleton`). All edits remained strictly inside exclusive write scope (`assets/sprites/enemies/giant_sea_serpent/**`, `assets/sprites/enemies/crystalline_skeleton/**`, `tmp/visual-checks/m1-smoking-bay-bosses/**`, and this prompt log), built with `build_sheet.py --no-public-copy` and never touching `assets_index.json`, `map-visualizer/`, `engine-backend/`, or `PLAN.md`.

## Delivery Status Summary

| Boss | Size / Height | Stitched Sheets (`2048×256` RGBA binary alpha) | Check A (`check_sheet.py` + Visual Review) | Check B/C (Live Map & HUD) |
| --- | --- | --- | --- | --- |
| **`giant_sea_serpent`** | Huge `3×3`, `target_height=210` | **4/4 Complete** (`idle`, `attack`, `defend`, `hit`) + shipped `384×512` portrait | **PASS (4/4)** — all 4 contact sheets + all 8 `1_SW`/`7_SE` `raw_frames` visually verified | **Awaiting sequential integration** |
| **`crystalline_skeleton`** | Huge `3×3`, `target_height=210` | **4/4 Complete** (`idle`, `attack`, `defend`, `hit`) + shipped `384×512` portrait | **PASS (4/4)** — all 4 contact sheets + all 8 `1_SW`/`7_SE` `raw_frames` visually verified | **Awaiting sequential integration** |

## Frame Generation & Fix Log

### 1. `giant_sea_serpent` (32/32 Frames Complete)
- **Generated natively (11 renders):**
  - `giant_sea_serpent_defend_7_SE.png` (new)
  - `giant_sea_serpent_attack_3_NW.png` (refined rear-left NW strike)
  - `giant_sea_serpent_attack_4_N.png` (refined crouched forward-lunging N strike)
  - `giant_sea_serpent_attack_5_NE.png`, `giant_sea_serpent_attack_6_E.png` (new)
  - `giant_sea_serpent_hit_0_S.png` (replaced original misty `hit_0_S` whose spray caused binary-alpha black confetti speckles with a crisp dry South recoil render)
  - `giant_sea_serpent_hit_1_SW.png`, `giant_sea_serpent_hit_3_NW.png`, `giant_sea_serpent_hit_4_N.png`, `giant_sea_serpent_hit_5_NE.png`, `giant_sea_serpent_hit_6_E.png` (new dry recoils)
- **Completed via horizontal symmetry mirroring (5 symmetric organic pairs; bilaterally symmetric creature with centered top-down lighting and zero asymmetric gear):**
  - `giant_sea_serpent_attack_7_SE.png` ← mirrored from native `giant_sea_serpent_attack_1_SW.png`
  - `giant_sea_serpent_hit_2_W.png` ← mirrored from native `giant_sea_serpent_hit_6_E.png`
  - `giant_sea_serpent_hit_7_SE.png` ← mirrored from native `giant_sea_serpent_hit_1_SW.png`
  - `giant_sea_serpent_defend_1_SW.png` ← mirrored from native `giant_sea_serpent_defend_7_SE.png` (original staged `defend_1_SW` failed `check_sheet.py` with `foot x 145.4` due to an overly wide left coil bulge)
  - `giant_sea_serpent_defend_2_W.png` ← mirrored from native `giant_sea_serpent_defend_6_E.png` (original staged `defend_2_W` failed `check_sheet.py` with `foot x 148.6` due to the same left coil bulge)

### 2. `crystalline_skeleton` (32/32 Frames Complete — All 21 Missing Combat Orbits + 3 Geometry Fixes Generated Natively)
- **Generated natively (24 renders across 21 missing combat orbits + 3 `foot x` compact-stance fixes):**
  - `attack` `1_SW..7_SE`: generated all 7 orbits; trial `check_sheet.py` flagged wide-straddle `foot x` drift on `attack_1_SW` (`162.6`) and `attack_7_SE` (`87.0`), so both were regenerated with compact idle-matching leg stances and re-verified **PASS**.
  - `defend` `1_SW..7_SE`: generated all 7 X-guard brace orbits; passed `check_sheet.py` **PASS** on the first build with zero enclosed black pockets.
  - `hit` `1_SW..7_SE` + compact `hit_0_S`: generated all 7 recoil orbits (all 7 passed `check_sheet.py` on the first build); trial check flagged `foot x 144.4` on the originally staged wide-armed `hit_0_S`, so `hit_0_S` was regenerated with compact bent recoiling arms and symmetrically centered feet, passing **PASS** 8/8.

## Locked Identity Prompts

- **`giant_sea_serpent`:** Single-headed armored marine sea serpent rearing upright from two tight stacked circular coils planted squarely in center (compact upright silhouette taller than wide); deep storm-cobalt and oxidized sea-emerald scales, pale weathered bone-cream ribbed belly plates, ragged dorsal fin crest, barnacle clusters, fierce toothed draconic sea-serpent head with swept-back fin-frills and amber eyes; grimdark photoreal PBR, ~40° iso camera, pure `#000000` void, no glow.
- **`crystalline_skeleton`:** Towering hulking skeletal colossus assembled from massive jagged faceted smoky-quartz, bruised slate-violet, and muted glacier-teal mineral bones bound with dark reef coral seams and pale sea-barnacles; broad faceted crystal skull with deep hollow eye sockets, huge crystal-ribbed chest, thick crystal-spiked shoulders and claw-fists, sturdy faceted bone-crystal legs planted solidly on center (no loose floating shards); grimdark photoreal PBR, ~40° iso camera, pure `#000000` void, no glow.

## `void_seeds.json` Applied

1. **`assets/sprites/enemies/giant_sea_serpent/void_seeds.json`** (26 source frames seeded):
   - Clears confirmed enclosed pure-black void holes inside arched neck loops (`attack_0_S`, `attack_1_SW`, `attack_7_SE`, `defend_0_S`, `defend_1_SW`, `defend_3_NW`, `defend_5_NE`, `defend_7_SE`), outer coil rings (`attack_0_S`, `attack_1_SW`, `attack_7_SE`), and curling tail loops (`idle` `0_S/3_NW/4_N/5_NE/6_E/7_SE`, `attack_3_NW/4_N/5_NE`, `defend_4_N`, `hit` `0_S..7_SE`).
   - Excluded dark shaded inner belly/coil recesses so no dark scale anatomy was punctured.
2. **`assets/sprites/enemies/crystalline_skeleton/void_seeds.json`** (7 source frames seeded):
   - Clears confirmed enclosed pure-black arm-to-torso, arm-to-leg, and hand-to-leg pockets on:
     - `idle`: `crystalline_skeleton_0_S.png` (`[0.6592, 0.6221]`), `crystalline_skeleton_1_SW.png` (`[0.583, 0.584]`), `crystalline_skeleton_7_SE.png` (`[0.376, 0.6162]`, `[0.3643, 0.7744]`).
     - `attack`: `crystalline_skeleton_attack_0_S.png` (`[0.3779, 0.5977]`), `crystalline_skeleton_attack_1_SW.png` (`[0.3711, 0.6084]`, `[0.5947, 0.5107]`), `crystalline_skeleton_attack_6_E.png` (`[0.5557, 0.6211]`).
     - `hit`: `crystalline_skeleton_hit_1_SW.png` (`[0.6211, 0.5635]`, `[0.6055, 0.6309]`).
   - `defend` required zero seeds.

## Check A Verification Evidence (8/8 PASS)

- **Preflight:** `mcp-skills/.venv/Scripts/python.exe .agents/skills/asset-creation/scripts/preflight.py` passed (Pillow `12.3.0 OK`, both `assets_index.json` readable) for both bosses.
- **`check_sheet.py` (`--target-height 210`):**
  - `giant_sea_serpent`: `idle` **PASS**, `attack` **PASS**, `defend` **PASS**, `hit` **PASS** (4/4)
  - `crystalline_skeleton`: `idle` **PASS**, `attack` **PASS**, `defend` **PASS**, `hit` **PASS** (4/4)
- **Visual contact sheets inspected (`tmp/visual-checks/m1-smoking-bay-bosses/`):**
  - `giant_sea_serpent_idle_contact.png`, `giant_sea_serpent_attack_contact.png`, `giant_sea_serpent_defend_contact.png`, `giant_sea_serpent_hit_contact.png`
  - `crystalline_skeleton_idle_contact.png`, `crystalline_skeleton_attack_contact.png`, `crystalline_skeleton_defend_contact.png`, `crystalline_skeleton_hit_contact.png`
- **Individual `raw_frames` inspected (16/16):**
  - `giant_sea_serpent`: `1_SW` & `7_SE` across `idle`, `attack`, `defend`, `hit` (8/8 verified)
  - `crystalline_skeleton`: `1_SW` & `7_SE` across `idle`, `attack`, `defend`, `hit` (8/8 verified)

## Final SHA-256 Digests & File Sizes

| Artifact | Bytes | SHA-256 |
| --- | ---: | --- |
| `assets/sprites/enemies/giant_sea_serpent/giant_sea_serpent_spritesheet_2048x256.png` | 405,661 | `d3497001c445346ebe7d7a74d52ac40e3bf5a496ce263f253c9cdf0259315c61` |
| `assets/sprites/enemies/giant_sea_serpent/giant_sea_serpent_attack_spritesheet_2048x256.png` | 484,641 | `905d2e3e2602ca48201348d9b802a16962bbf10f005ddc61556fd10ffd578bab` |
| `assets/sprites/enemies/giant_sea_serpent/giant_sea_serpent_defend_spritesheet_2048x256.png` | 567,327 | `d03578f4ade6507a3aca8342651cb3fc18eb48be3406df28685e9bbc19006335` |
| `assets/sprites/enemies/giant_sea_serpent/giant_sea_serpent_hit_spritesheet_2048x256.png` | 402,824 | `dc81b76199e2a34cf73378aff439ee343822e89df792b08e118e58f55f60e5f7` |
| `assets/sprites/enemies/giant_sea_serpent/void_seeds.json` | 1,841 | `7c2332e6bd800e777c0e9df4ef23221d17ab0027e7689d3171291d33ca8bcfc3` |
| `assets/sprites/portraits/giant_sea_serpent/giant_sea_serpent_portrait.png` | 355,306 | `07057bd1d665d2d486c04c4cb9fbd12e502bcdb0b66885163707c46aaa16ea30` |
| `assets/sprites/enemies/crystalline_skeleton/crystalline_skeleton_spritesheet_2048x256.png` | 444,501 | `d18527a5e417087688c72057500b7ab39cffc0a9ca1822e8e3f3525078e62c59` |
| `assets/sprites/enemies/crystalline_skeleton/crystalline_skeleton_attack_spritesheet_2048x256.png` | 468,030 | `9b9bf302c3434d1b0065647c55e9bf5f63d646427611a6b525f423dc2318afed` |
| `assets/sprites/enemies/crystalline_skeleton/crystalline_skeleton_defend_spritesheet_2048x256.png` | 396,376 | `63cf115bd85279cb58651bfdbb3f147dda22accae993be9e0b4e184de9d82d22` |
| `assets/sprites/enemies/crystalline_skeleton/crystalline_skeleton_hit_spritesheet_2048x256.png` | 426,856 | `2b7c2023262d2d87a2791ad67b2de838c399fa5646635d67bd5c686a9f9fc47b` |
| `assets/sprites/enemies/crystalline_skeleton/void_seeds.json` | 529 | `cdd229f2f12480210866fe25d7f144b4a3882af9a788d6d7d2fcf4d692d098f8` |
| `assets/sprites/portraits/crystalline_skeleton/crystalline_skeleton_portrait.png` | 388,268 | `576d2f1757d1d04b8a529ae70112489ab95c8a68ccd2ec8d1dbe2df589e6c91c` |

## Check B / C Sequential Integration Handoff Notes

Both **`giant_sea_serpent`** and **`crystalline_skeleton`** are **100% ready for sequential integration**:

1. **Index & Sync:**
   - Merge `assets_index_entries` from:
     - `assets/sprites/enemies/giant_sea_serpent/proposed-bindings.json`
     - `assets/sprites/enemies/crystalline_skeleton/proposed-bindings.json`
     into `assets_index.json` (updating both existing portrait entries with `kind` + `PORTRAITS` bindings).
   - Run `scripts/sync_assets.py --write` to copy all 8 sheets and raw frames into `map-visualizer/public/assets/` and regenerate frontend asset bindings / `map-visualizer/public/assets/assets_index.json`.
2. **Backend & Frontend Wiring:**
   - Add `"giant_sea_serpent"` and `"crystalline_skeleton"` to `UnitKind` (`engine-backend/models.py`, `map-visualizer/lib/types.ts`).
   - Update `SMOKING_BAY_STANDIN_KINDS` in `engine-backend/srd/creatures_smoking_bay.py`:
     - `"giant_sea_serpent": "giant_sea_serpent"`
     - `"crystalline_skeleton_partial": "crystalline_skeleton"`
     - `"crystalline_skeleton_colossus": "crystalline_skeleton"`
   - Register debug preview spawns `?check=giant_sea_serpent` and `?check=crystalline_skeleton` in `engine-backend/game.py` & `main.py`.
3. **Live Visual Checks (Check B & C):**
   - Screenshot each boss on the live battle map via Playwright MCP (never `cursor-ide-browser`) across 4 camera yaws (`idle`) plus default-camera `?pose=attack|defend|hit`, and visually read every PNG to verify zero ghosting, solid foot grounding, and silhouette readability against gray/brown tiles.
   - Verify each boss's 3:4 HUD inspect portrait (Check C).
   - Downed art: neither boss has a commissioned downed sheet; verify existing missing-pose fallback behavior.

Rules attribution: [NOTICE](../NOTICE).
This work includes material from the System Reference Document 5.2 (“SRD 5.2”) by Wizards of the Coast LLC, available at https://www.dndbeyond.com/srd. The SRD 5.2 is licensed under the Creative Commons Attribution 4.0 International License, available at https://creativecommons.org/licenses/by/4.0/legalcode.

# Blackmarsh Smoking Bay Bespoke Art & Sprite Batch (13–14 December 2026)

Delivery & prompt log for bespoke Phase 2 Smoking Bay combatant sprites, HUD portraits, and 16:9 location scene plates on isolated branch `feat/blackmarsh-smoking-bay`.

## Summary

- **Completed, stitched (`build_sheet.py` + `check_sheet.py` PASS), synced (`scripts/sync_assets.py --write`), wired (`UnitKind`, `SPECIAL_DEMOS`, `SMOKING_BAY_STANDIN_KINDS`, `SMOKING_BAY_SCENES`, `SMOKING_BAY_PORTRAITS`), and visually verified live:**
  1. **`water_elemental`** (`assets/sprites/enemies/water_elemental/`, Large `2×2`, `target_height=210`): full `idle`, `attack`, `defend`, and `hit` 8-dir sheets (`32/32` frames PASS) + `384×512` 3:4 CRPG portrait (`assets/sprites/portraits/water_elemental/water_elemental_portrait.png`). Wired to both `water_elemental` (CR 5, SRD 5.2 p. 334) and `maelstrom_water_elemental` (CR 9, 0909 Maelstrom), plus `?check=water_elemental`.
  2. **`dragon_turtle`** (`assets/sprites/enemies/dragon_turtle/`, Gargantuan unmodified CR 17, `target_height=144` with `void_seeds.json` clearing enclosed rear-tail pockets on `attack_4_N` & `hit_4_N`): full `idle`, `attack`, `defend`, and `hit` 8-dir sheets (`32/32` frames PASS) + `384×512` 3:4 CRPG portrait (`assets/sprites/portraits/dragon_turtle/dragon_turtle_portrait.png`). Wired to `dragon_turtle` (1914 Sheltered Bay, SRD 5.2 p. 278), plus `?check=dragon_turtle`.
  3. **`giant_sea_serpent` & `crystalline_skeleton` 3:4 HUD Portraits** (`384×512`): indexed and wired into `1112` Imperial Fleet (`SMOKING_BAY_PORTRAITS["serpent"]`) and `2714` Foaming Trench (`SMOKING_BAY_PORTRAITS["crystalline"]`).
  4. **All 6 Bespoke Smoking Bay 16:9 Scene Plates** (`assets/scenes/blackmarsh_smoking_bay/`): `maelstrom_0909-v1.png`, `imperial_fleet_1112-v1.png`, `mermaid_lagoon_2114-v1.png`, `viz_pillars_2410-v1.png`, `azure_grottos_2416-v1.png`, `dragon_turtle_1914-v1.png`.
- **Staged source-only before hitting HTTP 429 `RESOURCE_EXHAUSTED` (quota resets ~4h50m from `2026-12-14T05:39Z`):**
  5. **`giant_sea_serpent`** (`assets/sprites/enemies/giant_sea_serpent/source_renders/`): `idle` `0_S..7_SE` (`8/8` validated PASS at `210px`), `defend` `0_S..6_E` (`7/8`), `attack` `0_S..4_N` (`5/8`), `hit` `0_S` (`1/8`) — **21/32 source frames staged** alongside the shipped `384×512` portrait. Remaining: `defend_7_SE`, `attack_5_NE..7_SE` (+ refine `attack_3_NW/4_N`), `hit_1_SW..7_SE` (**11 frames**).
  6. **`crystalline_skeleton`** (`assets/sprites/enemies/crystalline_skeleton/source_renders/`): `idle` `0_S..7_SE` (`8/8` validated PASS at `210px`), `attack_0_S`, `defend_0_S`, `hit_0_S` — **11/32 source frames staged** alongside the shipped `384×512` portrait. Remaining: **21 combat-pose orbit frames** (`attack`/`defend`/`hit` `1_SW..7_SE`).
- **Queued after completing `giant_sea_serpent` & `crystalline_skeleton`:** `azure_king`, `sapphire_enchantress`, `lord_travvarn`, `archon_devers`.

## Locked Identity Prompts (for Resume)

- **`water_elemental`:** Towering cresting humanoid vortex of churning dark ocean storm-sea slate-teal water and crisp pale sea-foam crests; thick muscular surging wave torso tapering down into a compact swirling whirlpool base planted squarely in the center of the tile; two heavy broad cresting wave-fists; menacing surging wave-crest brow with two recessed shadowed eye hollows; dark driftwood splinters and barnacle clusters embedded inside dense opaque storm-water body; grimdark photoreal PBR, elevated isometric ~40° camera, pure `#000000` void, no glow.
- **`dragon_turtle`:** Massive heavily armored quadrupedal Dragon Turtle planted squarely on four thick clawed flipper-legs; huge high-domed ridged obsidian-green carapace encrusted with jagged pale barnacles, wet kelp strands, and dark volcanic crags; weathered olive-slate scaly hide; thick armored draconic neck with hooked-beak snapping dragon jaw, heavy brow horns, and fierce amber eyes; short thick spiked tail behind; grimdark photoreal PBR, elevated isometric ~40° camera, pure `#000000` void, no glow.
- **`giant_sea_serpent`:** Single-headed armored marine sea serpent rearing upright from two tight stacked circular coils planted squarely in center (compact upright silhouette taller than wide); deep storm-cobalt and oxidized sea-emerald scales, pale weathered bone-cream ribbed belly plates, ragged dorsal fin crest, barnacle clusters, fierce toothed draconic sea-serpent head with swept-back fin-frills and amber eyes; grimdark photoreal PBR, ~40° iso camera, pure `#000000` void, no glow.
- **`crystalline_skeleton`:** Towering hulking skeletal colossus assembled from massive jagged faceted smoky-quartz, bruised slate-violet, and muted glacier-teal mineral bones bound with dark reef coral seams and pale sea-barnacles; broad faceted crystal skull with deep hollow eye sockets, huge crystal-ribbed chest, thick crystal-spiked shoulders and claw-fists, sturdy faceted bone-crystal legs planted solidly on center (no loose floating shards); grimdark photoreal PBR, ~40° iso camera, pure `#000000` void, no glow.

## SHA-256 Digests

| Artifact | Bytes | SHA-256 |
| --- | ---: | --- |
| `assets/sprites/enemies/water_elemental/water_elemental_spritesheet_2048x256.png` | 473,167 | `0ee45390ec460e0bb80a9401d7e3e50ee900ac78255b758ddbf590f6eaf11a02` |
| `assets/sprites/enemies/water_elemental/water_elemental_attack_spritesheet_2048x256.png` | 518,959 | `b341122592e870ec8b78bb726e89b019f9ed1c56ba64fa3787f19910186714f0` |
| `assets/sprites/enemies/water_elemental/water_elemental_defend_spritesheet_2048x256.png` | 426,380 | `f14e92c931f32d8a7cdce59af62def780d17ddd61fe48a3af24e4e069ef0d7de` |
| `assets/sprites/enemies/water_elemental/water_elemental_hit_spritesheet_2048x256.png` | 490,032 | `3f22d97412b69277e51886f86700033d76c640b1b3398baee9836dd1926029f6` |
| `assets/sprites/portraits/water_elemental/water_elemental_portrait.png` | 374,473 | `3c9ead74f3af2c2bfa4ef71871d45fa5faf06007475aafe7ba24246b8447c6ea` |
| `assets/sprites/enemies/dragon_turtle/dragon_turtle_spritesheet_2048x256.png` | 297,256 | `4a2566132f8241f1c4a9829427e009f8b57bce75f6138735a9ca903cb5715e0b` |
| `assets/sprites/enemies/dragon_turtle/dragon_turtle_attack_spritesheet_2048x256.png` | 285,797 | `bb0bc57a84e5db4356696b83cfdb5590802b2c4e09835057f4b07b7f7570d660` |
| `assets/sprites/enemies/dragon_turtle/dragon_turtle_defend_spritesheet_2048x256.png` | 375,939 | `f5fb8acf670a98bde6a719f08b17100d313055594b13504bf44748886e5117ae` |
| `assets/sprites/enemies/dragon_turtle/dragon_turtle_hit_spritesheet_2048x256.png` | 331,203 | `aefbd742f664f147757a048b2928577cb0b79db760a6ce4ea0b2c02bc0615b56` |
| `assets/sprites/portraits/dragon_turtle/dragon_turtle_portrait.png` | 373,614 | `2043bfe3027fd0b89a4f69558b024d3443e5fc157cd819ea5bd314bd0909d7ec` |
| `assets/sprites/portraits/giant_sea_serpent/giant_sea_serpent_portrait.png` | 355,306 | `07057bd1d665d2d486c04c4cb9fbd12e502bcdb0b66885163707c46aaa16ea30` |
| `assets/sprites/portraits/crystalline_skeleton/crystalline_skeleton_portrait.png` | 388,268 | `576d2f1757d1d04b8a529ae70112489ab95c8a68ccd2ec8d1dbe2df589e6c91c` |
| `assets/scenes/blackmarsh_smoking_bay/maelstrom_0909-v1.png` | 1,655,060 | `5cb9d9765c86631c4054249df158cf3f0c81a0c1621c3afa9dc0c2fe03bd8547` |
| `assets/scenes/blackmarsh_smoking_bay/imperial_fleet_1112-v1.png` | 1,711,869 | `033135c77ad7f980d4897070bcdb15fd61ed567321947d73042d8f3180d95691` |
| `assets/scenes/blackmarsh_smoking_bay/mermaid_lagoon_2114-v1.png` | 1,516,233 | `8e3572782653ee3f81c895e6ced39716b78be1765dcabdb1974f172b9b5e38ec` |
| `assets/scenes/blackmarsh_smoking_bay/viz_pillars_2410-v1.png` | 1,442,806 | `6a13877c502acfc0a59931e98733358e2376826e47f0565ab2dcd12ee62d516b` |
| `assets/scenes/blackmarsh_smoking_bay/azure_grottos_2416-v1.png` | 1,545,006 | `db25054027e548b96165177bdc456ea90be156ae10178a13d3ed665b6ed13fc5` |
| `assets/scenes/blackmarsh_smoking_bay/dragon_turtle_1914-v1.png` | 1,485,020 | `47043954ddb9e63d7a868ef6ab4ab83fe646bb886afc0a7d452585592ba20ca4` |

Rules attribution: [NOTICE](../NOTICE).
This work includes material from the System Reference Document 5.2 (“SRD 5.2”) by Wizards of the Coast LLC, available at https://www.dndbeyond.com/srd. The SRD 5.2 is licensed under the Creative Commons Attribution 4.0 International License, available at https://creativecommons.org/licenses/by/4.0/legalcode.

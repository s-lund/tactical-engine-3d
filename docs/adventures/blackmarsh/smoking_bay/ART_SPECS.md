# Blackmarsh — Smoking Bay Exploration & Viz (L8–12): Art & Asset Specifications

Updated **18 December 2026** on `master` (see prompt & SHA-256 logs in [`prompts/2026-12-13-smoking-bay-sprites.md`](../../../../prompts/2026-12-13-smoking-bay-sprites.md), [`prompts/2026-12-16-m1-smoking-bay-boss-sprites.md`](../../../../prompts/2026-12-16-m1-smoking-bay-boss-sprites.md), [`prompts/2026-12-16-m2-smoking-bay-scenes-portraits.md`](../../../../prompts/2026-12-16-m2-smoking-bay-scenes-portraits.md), and [`prompts/2026-12-16-m3-smoking-bay-azure-court.md`](../../../../prompts/2026-12-16-m3-smoking-bay-azure-court.md)).

## 1. Shipped Bespoke Smoking Bay Art (Indexed, Synced & Live-Verified)

### 1.1 Bespoke Scene Backgrounds & Regional Chart (12/12 Complete)
| Site / Hex | Scene / Map Path | Status |
|---|---|---|
| Smoking Bay Regional Chart | `/assets/scenes/blackmarsh_smoking_bay/smoking_bay_chart-v1.png` | **Shipped (Bespoke)** |
| `0913` Castle Blackmarsh Harbor & Viz Club | `/assets/scenes/blackmarsh_smoking_bay/harbor_viz_club_0913-v1.png` | **Shipped (Bespoke)** |
| `1107` King Neptar's Funeral Grotto | `/assets/scenes/blackmarsh_smoking_bay/neptar_grotto_1107-v1.png` | **Shipped (Bespoke)** |
| `0909` Smoking Bay Maelstrom | `/assets/scenes/blackmarsh_smoking_bay/maelstrom_0909-v1.png` | **Shipped (Bespoke)** |
| `1112` Sunken Imperial Treasure Fleet | `/assets/scenes/blackmarsh_smoking_bay/imperial_fleet_1112-v1.png` | **Shipped (Bespoke)** |
| `1816` Sunken Ochre Expedition Lagoon | `/assets/scenes/blackmarsh_smoking_bay/ochre_lagoon_1816-v1.png` | **Shipped (Bespoke)** |
| `2618` Ochre Empire Search Ship | `/assets/scenes/blackmarsh_smoking_bay/ochre_ship_2618-v1.png` | **Shipped (Bespoke)** |
| `2114` Mermaid Isle & Moonlit Lagoon | `/assets/scenes/blackmarsh_smoking_bay/mermaid_lagoon_2114-v1.png` | **Shipped (Bespoke)** |
| `2410` Six Submerged Viz Pillars | `/assets/scenes/blackmarsh_smoking_bay/viz_pillars_2410-v1.png` | **Shipped (Bespoke)** |
| `2416` Azure King's Grottos | `/assets/scenes/blackmarsh_smoking_bay/azure_grottos_2416-v1.png` | **Shipped (Bespoke)** |
| `2714` Foaming Trench & Crystalline Skeleton | `/assets/scenes/blackmarsh_smoking_bay/crystalline_trench_2714-v1.png` | **Shipped (Bespoke)** |
| `1914` Sleeping Dragon Turtle Bay | `/assets/scenes/blackmarsh_smoking_bay/dragon_turtle_1914-v1.png` | **Shipped (Bespoke)** |

### 1.2 Shipped Bespoke Combatant Sprites & NPC Portraits
| Asset | Deliverables | Status |
|---|---|---|
| **`water_elemental`** (`0909` Maelstrom Elder & CR 5 Water Elemental) | `idle`, `attack`, `defend`, `hit` (`2048×256` 8-dir, `32/32` PASS at `210px`) + `384×512` 3:4 HUD portrait + `?check=water_elemental` | **Shipped & Live-Map Verified** |
| **`dragon_turtle`** (`1914` Sleeping Dragon Turtle, unmodified CR 17) | `idle`, `attack`, `defend`, `hit` (`2048×256` 8-dir, `32/32` PASS at `144px` with `void_seeds.json`) + `384×512` 3:4 HUD portrait + `?check=dragon_turtle` | **Shipped & Live-Map Verified** |
| **`giant_sea_serpent`** (`1112` Imperial Fleet boss, CR 8) | `idle`, `attack`, `defend`, `hit` (`2048×256` 8-dir, `32/32` PASS at `210px`) + `384×512` 3:4 HUD portrait + `?check=giant_sea_serpent` + live `1112` 3D combat | **Shipped & Live-Map Verified** |
| **`crystalline_skeleton`** (`2714` Foaming Trench boss, CR 8 / CR 11) | `idle`, `attack`, `defend`, `hit` (`2048×256` 8-dir, `32/32` PASS at `210px`) + `384×512` 3:4 HUD portrait + `?check=crystalline_skeleton` + live `2714` 3D combat | **Shipped & Live-Map Verified** |
| **`azure_king`** (`2416` The Azure King, Ftr12) | `idle`, `attack`, `defend`, `hit` (`2048×256` 8-dir, `32/32` PASS at `210px`) + `384×512` 3:4 HUD portrait + `?check=azure_king` | **Shipped & Live-Map Verified** |
| **`sapphire_enchantress`** (`2416` Sapphire Enchantress, Mu12) | `idle`, `attack`, `defend`, `hit` (`2048×256` 8-dir, `32/32` PASS at `210px`) + `384×512` 3:4 HUD portrait + `?check=sapphire_enchantress` | **Shipped & Live-Map Verified** |
| **Smoking Bay Dialogue Portraits** (`thil_cowled`, `king_neptar`, `lord_travvarn`, `archon_devers`, `smoking_bay_mermaid`) | 5× `384×512` painted 3:4 CRPG portraits wired in `campaign_arcs_smoking_bay.py` (`0913`, `1107`, `1816`, `2618`, `2114`) | **Shipped & Live-UI Verified** |

## 2. Current Active Sprite Kinds (`SMOKING_BAY_STANDIN_KINDS`)

| Creature ID | Exact SRD 5.2 / X1 Role | Active Sprite Kind |
|---|---|---|
| `water_elemental`, `maelstrom_water_elemental` | CR 5 / CR 9 Water Elemental | **`water_elemental` (Native Bespoke)** |
| `dragon_turtle` | CR 17 Dragon Turtle | **`dragon_turtle` (Native Bespoke)** |
| `giant_sea_serpent` | CR 8 Giant Sea Serpent | **`giant_sea_serpent` (Native Bespoke)** |
| `crystalline_skeleton_partial` / `colossus` | CR 8 / CR 11 Constructs | **`crystalline_skeleton` (Native Bespoke)** |
| `azure_king` | CR 12 Azure Monarch | **`azure_king` (Native Bespoke)** |
| `sapphire_enchantress` | CR 12 Advisor Caster | **`sapphire_enchantress` (Native Bespoke)** |
| `reef_shark`, `hunter_shark`, `chuul` | CR 1/2, CR 2, CR 4 Aquatic | `giant_crab` (Stand-In) |
| `giant_shark`, `plesiosaurus` | CR 5 / CR 2 Large Aquatic | `hydra` (Stand-In) |
| `giant_octopus` | CR 1 Aquatic Beast | `black_pudding` (Stand-In) |
| `merfolk_skirmisher`, `king_neptar` | Aquatic Warriors / King | `vasan_huscarl` (Stand-In; Neptar portrait native) |
| `merrow` | CR 2 Monstrosity | `troll` (Stand-In) |
| `lord_travvarn` | CR 7 Ochre Champion | `vasan_berserker` (Stand-In; Travvarn portrait native) |
| `archmage` | CR 12 Archmage | `elf_mage` (Stand-In) |
| `archon_devers` | CR 5 Cleric | `cleric` (Stand-In; Devers portrait native) |
| `smoking_bay_mermaid` | 2114 Moonlit Mermaid | `coven_warlock` (Stand-In; Mermaid portrait native) |
| `harpy` | CR 1 Monstrosity | `specter` (Stand-In) |
| `stone_golem` | CR 10 Construct | `awakened_tree_natural` (Stand-In) |

## 3. Optional Future Art Backlog

1. Minor aquatic enemy combat sprites: `shark`, `chuul`, `giant_octopus`, `merrow`, `merfolk_skirmisher`, `plesiosaurus`, `harpy`, `stone_golem`.
2. Named NPC combat sprites (portraits already shipped): `king_neptar`, `lord_travvarn`, `archon_devers`, `smoking_bay_mermaid`.

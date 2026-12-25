# Blackmarsh — Raven Pressure & Resistance (L6–10): Art & Presentation Specs

Version: `1.0` (11 December 2026)  
Scope: Art reuse inventory, commission briefs, sprite/portrait specs, and scene painting layout aligned 1-to-1 with [`proposed_presentation.json`](proposed_presentation.json) and `validate_presentation()` invariants (`adventure/district_presentation.py`).

> **Phase 2 Asset Integration Status (12 December 2026):**
> - **COMPLETE & LIVE-WIRED (`assets_index.json` `733` keys, `1466/1466` decoded images, Playwright `:3098`/`:8098` visually inspected):**
>   - **Huge `3×3` `hydra`:** 4-pose `2048×256` RGBA spritesheets (`idle`, `attack`, `defend`, `hit` with `void_seeds.json`) + `384×512` `hydra_portrait.png`.
>   - **All 9/9 Bespoke `384×512` Raven HUD & Dialogue Portraits:** `bedewald_atheling_portrait.png`, `rinisar_anothil_portrait.png`, `hydra_portrait.png`, `bateater_elder_portrait.png`, `kinkaris_portrait.png`, `king_suduk_portrait.png`, `shaman_gmung_portrait.png`, `tarn_portrait.png`, `autarch_elana_portrait.png` (indexed under `NPC_PORTRAITS` & rendered in `RAVEN_PORTRAITS`).
>   - **All 19/19 Bespoke `1536×1024` Raven Maps, Scenes & State Variants (`assets/scenes/blackmarsh_raven/`):** `raven_region_map-v1.png`, `raven_hq_map-v1.png`, `wessex_keep-v1.png`, `rinisar_ridge-v1.png`, `rinisar_camp-v1.png` (`_split`, `_cleared`), `hydra_approach-v1.png`, `hydra_cave-v1.png` (`_cleared`, `_sealed`), `bateater_hollow-v1.png`, `tribute_gate-v1.png`, `tribute_hall-v1.png`, `bloodcrusher_ledge-v1.png`, `taldane_ridge-v1.png`, `raven_ravines-v1.png`, `raven_stockade-v1.png`, `elana_sanctum-v1.png` (zero Borders/Legacy stand-in images remaining in `RAVEN_SCENES`).
> - **Updated 14 December 2026 (`assets_index.json` `806` keys, `1612/1612` decoded images — ALL §3 Combatant Spritesheets Complete):**
>   - **`autarch_elana`** (`1807` Boss), **`kinkaris`** (`2109` Boss), **`king_suduk`** (`2207` Boss), and **`orc_warrior`** (`1911`/`2109`/`2207` Orcs): all `4×8` `2048×256` RGBA binary-alpha sheets (`idle`, `attack`, `defend`, `hit`) + `384×512` portraits are indexed, synced, wired into `UnitKind` / `?check=` demos / `RAVEN_PHASE1_KINDS`, and live-Playwright Check B/C verified (`0` errors). Zero quota-paused Raven sprite sheets remain.

---

## 1. Visual Palette & Setting Constraints

- **Palette:** Low-fantasy weathered realism — wet sea-slate basalt, sea-spray salt, soot-darkened pine, forged dull iron, oxidized copper horns, and muted crimson pitch-fires. **Never** neon fantasy glow, clean comic outlines, or Wizards trademarks.
- **Scale & Lore Rules:**
  - Brotherhood of the Raven emblems feature **stark charcoal/black splayed raven wings** — visually distinct from **Greywood Court** forest silver-leaf (`0804`/`0913`) and Castle Blackmarsh heraldry.
  - `1701` Hydra is **Huge (`3×3` grid footprint, 15 ft square)** with 5+ serpentine necks rising from kelp-stained tidal pools.
  - Every `revealed_interior` room (`loc.bmr.hydra_cave`, `loc.bmr.tribute_hall`, `loc.bmr.raven_stockade`, `loc.bmr.elana_sanctum`) has its **own unshared URL** — never reused as a site map background or exterior thumbnail (`presentation_shared_hidden_asset` invariant).

---

## 2. Verified Reused Indexed Assets (Currently in Repo)

Confirmed present on disk during Phase R0/R4 audit (`assets/`):

| Role / Temporary Phase 1 Mapping | Indexed Disk Asset Path | Notes |
| --- | --- | --- |
| Bedewald placeholder portrait (`asset.bmr.portrait.bedewald`) | `/assets/sprites/portraits/fighter/fighter_portrait.png` | Replaced or kept beside bespoke `bedewald_portrait.png` at sequential integration |
| Rinisar placeholder portrait (`asset.bmr.portrait.rinisar`) | `/assets/sprites/portraits/elf_mage/elf_mage_portrait.png` | Distinct from Greywood characters once dark feather-mantle commission renders |
| Raven Elf Scout / Infiltrator sprite proxy (`RAVEN_PHASE1_KINDS`) | `assets/sprites/characters/player/elf_rogue/` | Reuse 8-direction sheets initially or recolor cloak trim to black wing |
| Raven Blade / Ostrobard Knight proxy | `assets/sprites/characters/player/human_male_fighter_two_handed_sword/`, `fighter/` | Already indexed across all 4 combat poses |
| Regional coast base map reference | `assets/blackmarsh/region.png` | Stylistic palette reference only; `raven_region_map-v1.png` adds hexes `1602`–`2306` |

---

## 3. New Combatant Spritesheets (Sequential `asset-creation` Skill)

Target format per `.agents/skills/asset-creation/SKILL.md`: 8 directions (`S, SW, W, NW, N, NE, E, SE`) stitched into **4 `2048×256` RGBA spritesheets** (`idle`, `attack`, `defend`, `hit`, optional `downed`) + **`384×512` 3:4 HUD portrait**.

| Entity ID (`creatures_raven.py`) | Grid Footprint | Key Visual Brief |
| --- | :---: | :--- |
| `hydra` (**SRD 5.2 CR 8, p. 297**) | **`3×3` Huge** | Wet dark olive-slate serpentine body coiled low in tide-pool splash; five sinuous necks fanned radially with ragged frills and dripping fangs; `attack` snaps central heads forward; `hit` recoils with seared stump flare; `384×512` portrait (`asset.bmr.portrait.hydra`). |
| `orc_warrior` *(covers `orc_raider`, `orc_berserker`, `orc_guard_veteran`, `orc_bruiser`)* | `1×1` Medium | Broad-shouldered grey-green skin, jutting lower canines, ragged wool under-tunic, mismatched iron splint/hide plates, notched greataxe / mace / javelin strap. |
| `kinkaris` (**2109 Tribute Warlord, Grill Q2**) | `1×1` Medium | Scarred orc captain wearing a too-fine stolen charcoal cloak pinned with an oversized Raven collector clasp over studded chain shirt; heavy notched cleaver in right hand, jangling iron chest-keys at belt; portrait (`kinkaris_portrait.png`). |
| `king_suduk` (**2207 Bloodcrusher King**) | `1×1` Medium | Massive scarred Orc war-king in heavy dark chain mail reinforced with trophy wolf-ribs and hammered bronze brow-circlet, gripping two-handed greataxe (`suduk_portrait.png`). |
| `autarch_elana` (**1807 Autarch**) | `1×1` Medium | Tall severe elf in charcoal-dyed split skirt, silver scale cuirass etched with black-wing filigree, holding rune-edged longsword in right hand and crystalline focus in left (`elana_portrait.png`). |

---

## 4. Dialogue-Only Portraits (`384×512` 3:4 Portrait Aspect)

| Request ID | Speaker | Prompt Brief |
| --- | --- | :--- |
| `asset.bmr.portrait.bedewald` | Bedewald (`1602`) | Weathered middle-aged human lord, windburned cheeks, salt-grey beard trimmed short, chain gorget and heavy sea-wool cloak clasped with brass Ostrobard ring. |
| `asset.bmr.portrait.rinisar` | Rinisar Anothil (`1905`) | Angular dark-haired elf hunter-mage with cold pale eyes, oiled dark pine cloak, silver crow-feather brooch, soot smudge along cheek. |
| `asset.bmr.portrait.bateater_elder` | Elder Grak (`1911`) | White-scarred elderly orc chieftain wrapped in dried sheepskin mantle, chipped tusk, heavy ashwood ox-goad across shoulder. |
| `asset.bmr.portrait.gmung` | Shaman G'mung (`2207`) | Lean tattooed orc spellcaster framed in cave firelight, braided beard threaded with iron washers and charred willow bones. |
| `asset.bmr.portrait.tarn` | Tarn (`1807` Stockade) | Soot-streaked orc foundry smith in torn leather apron, heavy iron collar shard, alert resolute gaze gripping bolt-tongs. |

---

## 5. Scene & Map Paintings (`1536×1024` Landscape RGB)

Matches URLs declared in [`proposed_presentation.json`](proposed_presentation.json):

### 5.1 Maps (Public Layer)
- `/assets/scenes/blackmarsh_raven/raven_region_map-v1.png` — Isometric parchment/painted relief coast from Castle Blackmarsh pier east through `1602` Wessex Keep, `1701` chalk headland, `1905` pine ridges, `1911`/`2109`/`2207` orc hills, and `1807` Raven ravines (with distant volcanic haze subtly marking `2105` northeast). Zero baked text labels.
- `/assets/scenes/blackmarsh_raven/raven_hq_map-v1.png` — Cutaway tactical diorama showing exterior spruce ravines leading toward timber stockade yard and carved root hall threshold at `1807` (must never duplicate interior scene files).

### 5.2 Exterior Location Scenes (`visibility: exterior`)
- `wessex_keep-v1.png` (`1602`): Palisaded timber shore-fort overlooking two pulled longships, stacked oil barrels, peat fire, and rocky beach.
- `rinisar_ridge-v1.png` (`1905`): Wind-bent pine overlook cliff gazing down at distant smudge fires and black banners in the ravine below.
- `rinisar_camp-v1.png` / `rinisar_camp_split-v1.png` / `rinisar_camp_cleared-v1.png` (`1905`): Glade ringed with three brass braziers, uncapped clay drake-musk pots, copper horns on trestles (state variants showing overturned braziers/smoke in `_split`, abandoned crushed horns in `_cleared`).
- `hydra_approach-v1.png` (`1701`): Salt-crusted basalt coastal ledge with massive yard-wide webbed claw marks leading into a dark low sea-arch.
- `bateater_hollow-v1.png` (`1911`): Limestone gorge mouth hung with smoked hides, iron wagon hoops unhitched beside twin chalk caves.
- `tribute_gate-v1.png` (`2109`): Crude mound-fort wall stacked from rough grey boulders, spiked gate beneath flapping black-wing banner.
- `bloodcrusher_ledge-v1.png` (`2207`): Broad stepped shale terrace flanked by bone war-poles and blazing braziers outside huge cavern mouth.
- `taldane_ridge-v1.png` (`2306`): Wind-swept distant granite spur showing tiny shield-wall glints on the crest across impassable scree.
- `raven_ravines-v1.png` (`1807`): Dark mossy spruce canyon crossed by rope bridges and concealed timber arrow-slits.

### 5.3 Concealed Interior Scenes (`visibility: revealed_interior` — Strictly Unique URLs)
- `hydra_cave-v1.png` / `hydra_cave_cleared-v1.png` / `hydra_cave_sealed-v1.png` (`1701`): Vaulted dripping basalt sea-dome filled with waist-deep black tide pools and kelp ledges (`_sealed` shows wedged collapsed basalt rubble blocking sea-tunnel behind scorched pools).
- `tribute_hall-v1.png` (`2109`): Torch-lit cairn counting chamber piled with stacked pig-iron bars, salt casks, scarred oak desk, and two mismatched ledger books.
- `raven_stockade-v1.png` (`1807`): Torchlit muddy timber compound packed with smithy anvils, charcoal kilns, barred wooden barracks, and chained water gate beside brass watch-bell.
- `elana_sanctum-v1.png` (`1807`): Cold slate ravine hall braced by ancient petrified oak roots, black Raven silk standards, silver-inlaid lectern, and unlocked brass map case.

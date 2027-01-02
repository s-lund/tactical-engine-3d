# What is in the packed game, and whose it is

Updated from local files and official licence pages on 29 December 2026 (Step 9 audit, updating the 26 December inventory for Steps 7 D–M, Step 8 3D equipment, all 57 creature/character models, and the 86 procedural 3D scenery review models). **Nothing here is settled by the researcher, and this document is not legal advice.** Every point marked `⚠` remains open for the owner to decide—and, where noted, to confirm with a lawyer—before the game is passed on to anybody.

No files were downloaded during this review. All findings come from the project's own files, the locally installed Blender 5.2 MPFB extension, and the official licence/terms pages cited below.

## Overview of what goes into the packed game

| Part | Origin | Licence | May it be passed on? |
|---|---|---|---|
| Rules | SRD 5.2.1, see `NOTICE` (`rules/SRD_CC_v5.2.1.pdf` is not packed by `tools/pack.py`) | CC-BY-4.0 | yes, with the text of `NOTICE` word for word (`scripts/menus.gd` shows it at startup; `pack.py` copies `NOTICE` to `licences/`) |
| Server code, Godot scripts, original adventures (`drowned_mill`, `hollowbeck`) | this project (`story/fixture-drowned-mill.md` and `story/fixture-hollowbeck.md` state text is original) | the owner's | the owner decides |
| ⚠ Blackmarsh campaign text, setting and map adaptations (expanded across all 12/12 regional arcs) | *Blackmarsh* © 2011 Robert S. Conley / Bat in the Attic Games (`story/Blackmarsh/Blackmarsh_Ver_11.rtf`, `docs/adventures/blackmarsh/SOURCE_REVIEW.md`, `assets/blackmarsh/ATTRIBUTION.md`); 80 packed server files + `art/campaign/` (160 files: 35 in `blackmarsh/`, 125 in `scenes/`) | CC-BY-4.0 (dual-licensed with OGL 1.0a; project uses CC-BY-4.0) | **yes, with the Blackmarsh paragraph of `NOTICE`** — shown on the credits screen of both clients since 29 December 2026 and packed with `NOTICE` into `licences/`; see Section 5 |
| ⚠ Sprites (all 116 kinds), portraits (152 + 60), spell & item icons (374 + 23), projectiles (8), area/floor tiles (1 + 25), document pages (7), site maps (8), and story/campaign paintings (28 + 160) | AI-generated across at least three services (**OpenAI**, **xAI Grok Imagine**, **Google `image-generator`**), plus files with no embedded metadata; `ASSETS.md` does not record them | provider terms (no single licence text on disk); **not cleared** | **unclear — owner + lawyer** (see Section 1) |
| ⚠ 71 figures/creatures/props in 3D (`models/`: 6 heroes, 30 people, 32 monsters, 3 props — up from 38 on 26 December) | `workshop-3d/`: **41** built on MakeHuman `hm08` base mesh, targets, 53-bone `game_engine` rig, and MakeHuman eyes/skins via MPFB 2.0.17 (`6` heroes, `30` people, `5` original bipedal monsters); **27** custom-mesh/procedural monsters without MakeHuman; **3** props (`arrow`, `crossbow_bolt`, `spiritual_weapon`). All figures follow the sprites visually; **9** `people/` models wear/hold **15** shop-photo items | MakeHuman base & system assets: **CC0 1.0** (proven); workshop meshes/moves: owner's; sprite-derived look & shop-photo gear: **open** | **MakeHuman part proven CC0; sprite-derived look & 15 shop-photo items still open** (see Sections 1, 2 and 3) |
| ⚠ Bodies, faces, hair, beards, clothes and Step 8 3D equipment of the character creator (`heroes/`) | `workshop-3d/`: 27 bodies, 3 faces with 25 sliders, 33 hairstyles & 18 beards, `high-poly` eyes, skins, and 53-bone `game_engine` rig from MPFB 2.0.17; hair, beards, animations, and most gear by the workshop. **7 packed pieces** (`belt_plain`, `gambeson_linen`, `mail_riveted`, `mail_sleeveless`, `spear_winged`, `sword_long`, `tunic_wool`) come from shop photos | MakeHuman base & system assets: **CC0 1.0** (proven); 7 shop-photo pieces & sprite-derived hero outfits: **open** | **MakeHuman part proven CC0; 7 shop-photo pieces & sprite-derived outfits still open** (see Sections 1, 2 and 3) |
| ⚠ Things modeled after shop photos (`photos-to-assets`) | 26 items in `workshop-3d/library/` (20 in `patterns/photos/`, 6 in `.claude/skills/photos-to-assets/examples/`) measured from 33 photos in `workshop-3d/reference/photos/`. **16 are packed in `game-godot/` now** (15 in `models/`, 7 in `heroes/`, 6 overlapping), 10 are not packed yet. Zero photo pixels copied; photos are not in the package | own procedural meshes/textures measured from third-party product photos | **open — item by item + lawyer** (see Section 3 for all 26 items and safe replacements) |
| ⚠ 97 pieces of scenery in 3D (`models/`: 11 original + 86 procedural review/encounter models) | **11 original** (`workshop-3d/battle-map/tools/scenery/`): stones project all 8 sprite views; trees/bushes cut leaf tufts and bark from sprite `source_renders`; sacks cut cloth from sprites (9 from OpenAI-signed renders, 2 — `grain_sacks`, `hanging_lantern` — from Grok-Imagine-signed renders). **86 newer procedural models** (Rounds 1–3, `workshop-3d/library/scenery/`): workshop procedural meshes with no `sprite` projection (10 placed live in Drowned Mill & Hollowbeck battles by `0f47f12`, rest review-only; all 86 currently included in `.pck` via `export_presets.cfg`) | 11 original inherit the sprites; 86 procedural workshop models are owner's | 11 original inherit sprites (Section 1); 86 procedural models are owner's (confirm in Step 10 whether unplaced review models and review scenes stay in `.pck`) |
| Ground textures, grass blades, combat decals, and procedural ambient/UI sounds | `scripts/generate_terrain_pbr.mjs` + `game-godot/tools/import_art.py` (`ground/blades.png`, `effects/*.png`, `sfx/bed_*.wav`, `drip.wav`, `ui_*.wav`) | project original, CC0 (`ASSETS.md`) | yes |
| ⚠ Sounds (`art/sfx/`, now played by `scripts/sounds.gd`) | 40 WAVs from 37 **Mixkit** clips (`map-visualizer/public/sfx/LICENSE.txt`); 3 WAVs from **OpenGameArt** *"RPG Sound Pack"* by `artisticdude`; 9 original procedural WAVs. (3 unassigned ElevenLabs MP3s in `assets/audio/sfx/` are **not** packed) | Mixkit Sound Effects Free License; OpenGameArt CC0 1.0; original CC0 | **OpenGameArt CC0: low risk; Mixkit: open — owner + lawyer** (video games allowed as End Product, but standalone/source-file redistribution is forbidden and `map-visualizer/public/sfx/*.wav` sits in the public Git repo; see Section 4) |
| Fonts: Alegreya SC Bold, Alegreya Sans Medium and Bold | Google Fonts / Huerta Tipográfica, in `game-godot/fonts/` | SIL Open Font License 1.1 | yes, with `AlegreyaSC-OFL.txt` and `AlegreyaSans-OFL.txt` (both included in `.pck` via `export_presets.cfg`) |
| Godot 4.7.2 | `godotengine.org` | MIT, with third-party parts under other free licences | yes, with its licence texts in the credits (`Engine.get_license_text()`, `Engine.get_copyright_info()`) |
| Python 3.12 | `python-build-standalone`, as `uv` installs it | PSF licence, with OpenSSL, SQLite and others | yes, with `server/python/LICENSE.txt` |
| 17 Python packages: `annotated-doc`, `annotated-types`, `anyio`, `fastapi`, `h11`, `pydantic`, `pydantic_core`, `PyYAML`, `typing-inspection` (MIT) · `click`, `colorama`, `idna`, `networkx`, `numpy`, `starlette`, `uvicorn` (BSD; `numpy` with other free licences) · `typing_extensions` (PSF) | PyPI (verified against `engine-backend/pyproject.toml` and `.venv` as packed by `tools/pack.py`) | as named | yes; `.dist-info` licence texts are copied into `server/python/Lib/site-packages/` |

The game opens with the two attribution paragraphs of `NOTICE` word for word, SRD 5.2.1 and *Blackmarsh* (`game-godot/scripts/menus.gd`). Complete credits (including Godot, Python, fonts, and any chosen asset notices) are still scheduled for step 10.

---

## 1. ⚠ Sprites, portraits, spell & item pictures, projectiles, and story/campaign art

Covers `game-godot/sprites/` (116 kinds: 80 original + 36 newer Blackmarsh campaign creatures, cut from `assets/sprites/**/source_renders`), `game-godot/art/portraits/` (152), `art/people/` (60), `art/icons/` (374), `art/items/` (23), `art/projectiles/` (8), `art/pages/` (7), `art/places/` (28), `art/maps/` (8), `art/campaign/` (160: 35 in `blackmarsh/`, 125 in `scenes/`), `art/floors/` (25), and `art/areas/` (`wall_of_ice.png`), plus the 11 original 3D scenery models that project or cut textures directly from sprite `source_renders`.

### What is proven (with sources)

- **Metadata audit of all 6,455 image files under `assets/`** (reading PNG `caBX` and JPEG `APP11` metadata chunks only, excluding pixel data) plus `prompts/`, `assets_index.json`, and `assets/blackmarsh/ATTRIBUTION.md` proves **at least three AI image generators** produced the artwork:
  1. **OpenAI (`OpenAI Media Service API` — `gpt-image` v2.0 and `ChatGPT` `gpt-image`):** **835 files** carry OpenAI OpCo, LLC C2PA signatures (`digitalSourceType: trainedAlgorithmicMedia`, C2PA 2.2.0), including:
     - `source_renders` of **39 of the 80 sprite kinds**: 16 wholly OpenAI-signed (`bandit_short_sword`, `birch_tree`, `cleric`, `cracked_menhir`, `dead_scrub`, `elf_rogue`, `fighter`, `huge_boulder`, `mage`, `mossy_cobble`, `oak_tree`, `pine_tree`, `round_shrub`, `skeleton`, `thorny_hedge`, `wight`); 14 mixed OpenAI + unsigned (`awakened_tree_natural`, `barbarian`, `elf_mage`, `giant_spider_natural`, `goblin_club_shield`, `goblin_shaman`, `goblin_spear`, `human_female_cleric`, `human_male_fighter_two_handed_sword`, `ranger`, `river_bandit`, `scavenger_dog`, `scavenger_dog_brindle`, `scavenger_dog_lean`); 8 mixed OpenAI + Grok Imagine (`burial_skeleton`, `cultist`, `cultist_fanatic`, `ghoul`, `kessel`, `rat_swarm`, `specter`, `zombie`); and 1 mixed OpenAI + Google (`vasan_berserker`).
     - 13/41 projectile `source_renders`; 12 indexed `ABILITY_ICONS` plus all 7 originals under `assets/sprites/abilities/icons/source_renders/bm31a_l5/` and `bm31_restoration/`; 14/28 `LOCATION_ART` stills; 2/8 `site-maps`; 28/35 `assets/blackmarsh/` files; 5/80 `assets/scenes/` files; 4 portraits.
     - Prompt logs match this as Codex's built-in `image_gen` / `image_gen.imagegen` (e.g., `assets/blackmarsh/ATTRIBUTION.md`, `prompts/2026-09-07-story-backgrounds.md`, `prompts/2026-10-04-blackmarsh-botanical-environment-assets.md`, `assets/sprites/abilities/icons/source_renders/bm31a_l5/generation_manifest.json`).
  2. **xAI (`Grok Imagine` / `SpaceXAI`):** **235 files** (JPEG streams saved with `.png` extension, C2PA `APP11` `trainedAlgorithmicMedia`, signer `xAI Grok Imagine`) carry Grok Imagine signatures, including:
     - All `source_renders` of **9 sprite kinds** (`grain_sacks`, `hanging_lantern`, `miller_corpse`, `npc_hessian`, `npc_ned`, `npc_sela`, `npc_tam`, `wild_shape_wolf`, `wren`) and part of **8 more kinds** listed above (`burial_skeleton`, `cultist`, `cultist_fanatic`, `ghoul`, `kessel`, `rat_swarm`, `specter`, `zombie`).
     - 14/79 `PORTRAITS`, 11/49 `NPC_PORTRAITS`, 14/23 `ITEM_ICONS`, and 1/7 `DOCUMENT_PAGES` (`ledger_page.png`).
  3. **Google (`image-generator` / Gemini / Nano Banana):**
     - Proven by `prompts/2026-12-11-blackmarsh-l5-four-combatant-sprites.md` and `prompts/2026-12-12-blackmarsh-vasan-combatant-sprites.md` (strictly `image-generator` calls, Google `RESOURCE_EXHAUSTED` 429 quota log) and by a chained `Google LLC` / `Google C2PA Media Services 1P ICA G3` signature on `assets/sprites/enemies/vasan/vasan_berserker/source_renders/vasan_berserker_0_S.png` (which opened OpenAI-signed `fighter_0_S.png` as style reference).
- **Derived files stripped metadata:** `raw_frames`, stitched `2048×256` / `1024×256` spritesheets, resized `384×512` portraits, downsampled `256×256` icons (such as `bm31a_l5`), and `art/floors/` (`assets/sprites/terrain/ground/*_tile.png`, sampled from the `environments/` stills per `assets_index.json`) were re-saved with Pillow (`build_sheet.py`, `import_art.py`), which drops C2PA chunks.
- **Blackmarsh map paintings:** `assets/blackmarsh/region.png` and `castle.png` are AI-painted adaptations of Robert S. Conley's CC-BY-4.0 maps (`assets/blackmarsh/ATTRIBUTION.md`).
- **Official provider terms checked:**
  - **OpenAI Terms of Use** (`https://openai.com/policies/terms-of-use`, EU Terms `https://openai.com/policies/eu-terms-of-use`): assigns OpenAI's rights (if any) in Output to the user and allows commercial use, subject to Usage Policies; user bears responsibility for third-party rights; outputs are not unique.
  - **xAI Terms of Service & Consumer FAQ** (`https://x.ai/legal/terms-of-service`): states the user owns Output and may use generated images commercially, subject to Acceptable Use Policy (no training competing ML models); provided "as is" with **no IP indemnity**, and the user bears third-party infringement risk.
  - **Google Terms of Service** (`https://policies.google.com/terms`) / **Gemini API Additional Terms** (`https://ai.google.dev/gemini-api/terms`): Google does not claim ownership of generated content; developer/business tiers permit commercial use subject to the Prohibited Use Policy and user responsibility for third-party rights (the standalone 2023 Generative AI Additional Terms were retired into Google's main Terms).

### What is still unclear

- **Unattributed (no-C2PA) files:** **67 of the 116 sprite kinds** — the 31 original kinds listed on 26 December (`autarch_elana`, `azure_king`, `bard`, `black_pudding`, `coven_warlock`, `crystalline_skeleton`, `darkheart_wraith`, `draconic_spirit`, `dragon_turtle`, `dwarf_paladin`, `familiar_owl`, `giant_crab`, `giant_sea_serpent`, `hydra`, `king_suduk`, `kinkaris`, `monk`, `ochre_jelly`, `orc_warrior`, `otherworldly_steed`, `reef_crab_matriarch`, `sapphire_enchantress`, `sorcerer`, `troll`, `unseen_servant`, `vasan_huscarl`, `water_elemental`, `wild_shape_black_bear`, `wild_shape_rat`, `woodland_druid`, `wraith`) plus all **36** newer Blackmarsh regional campaign creature kinds (`black_dragon`, `cee_three`, `centaur_trooper`, `chimera`, `clay_golem`, `cursed_ghost`, `dryad`, `earth_elemental`, `fire_elemental`, `flesh_golem`, `gargoyle`, `giant_ant`, `giant_boar`, `giant_constrictor_snake`, `griffon`, `hill_giant`, `hippogriff`, `hobgoblin_warlord`, `honorable_assassin`, `kobold_warrior`, `lake_king`, `manticore`, `naomi`, `nixie`, `pixie_sprite`, `red_dragon`, `roc`, `salamander`, `shelleater_chief`, `stone_golem`, `treant`, `vampire_spawn`, `vault_mimic`, `weretiger`, `wizard_of_the_isle`, `wyvern`), plus `spiritual_weapon` (no `source_renders`, noted as a placeholder in `prompts/2-sprites-to-3d-models.md`), `wall_of_ice.png`, 362/374 `ABILITY_ICONS`, and most `PORTRAITS`, `NPC_PORTRAITS`, `LOCATION_ART`, `site-maps`, and `scenes` have **no C2PA chunk** in the repo. December 2026 batches (including all 36 campaign creatures and their scenes/portraits) are documented in `prompts/` as Google `image-generator` or Codex `image_gen`, while earlier files (such as `orc_warrior`, `troll`, `familiar_owl`, `spiritual_weapon`, early icons) have no generator named in `ASSETS.md`, `assets_index.json`, or `prompts/`.
- **Account plans at generation time:** the repo does not record which subscription/API tier (consumer free/Plus/Pro, Workspace, API, enterprise) was active when each batch was generated, or which regional terms applied.
- **Copyrightability & third-party IP risk:** purely AI-generated images generally lack enforceable copyright protection under US law (human authorship requirement) and German/EU copyright law (*persönliche geistige Schöpfung*). None of the consumer/standard plans provide IP indemnification against accidental similarity to third-party works.
- **Storefront disclosure:** platforms such as Steam require a public "Pre-Generated AI Content" disclosure for AI-generated art shipped to players.

### Questions only the owner can answer

1. Which exact tools, accounts, and plans generated the unrecorded (no-C2PA) assets—in particular `orc_warrior`, `troll`, `familiar_owl`, `spiritual_weapon`, the early `ABILITY_ICONS`, `site-maps`, and `scenes`? Were any images taken from another generator, a stock library, or a human illustrator?
2. Were any external copyrighted artworks (outside this repo and Conley's CC-BY-4.0 Blackmarsh maps) ever fed as reference images into any image prompt?
3. How will the game be distributed (the owner decided on 29 December 2026 that it will always be free; where it can be downloaded is open), and are you ready to make the required AI-content disclosure?
4. Do you accept shipping 2D art (and 11 sprite-textured scenery models) that you may not be able to protect by copyright against copying by others?

### Where to ask a lawyer

- Confirm that the exact account terms (consumer vs API/commercial, EU vs US) active when the OpenAI, xAI Grok Imagine, and Google `image-generator` assets were created permit your planned distribution.
- Assess third-party infringement risk given the absence of provider IP indemnification, and whether any AI-painted adaptation of Conley's CC-BY-4.0 maps (`region.png`, `castle.png`) creates special obligations.
- Clarify what copyright protection (if any) applies to the curated/edited sheets and 3D derivatives in your jurisdiction, and what consumer/storefront AI disclosures are required.

---

## 2. ⚠ MakeHuman base mesh, sliders, rig, skins and eyes in `workshop-3d/` (`models/` and `heroes/`)

Covers both the 3D figures in `game-godot/models/` and the character creator data in `game-godot/heroes/`.

### What is proven (with sources)

- **Exact version and add-on licence (verified on disk):** Blender 5.2's locally installed MPFB extension (`%LOCALAPPDATA%\...\Blender Foundation\Blender\5.2\extensions\blender_org\mpfb\blender_manifest.toml`) records **MPFB `2.0.17`** (maintainer Joel Palmius, `http://static.makehumancommunity.org/mpfb.html`), code licence **`SPDX:GPL-3.0-or-later`**. The MPFB Python code itself is **not** packed into `game-godot/`; only exported meshes, rigs, and textures are packed.
- **Official split licence (upstream):** `https://github.com/makehumancommunity/mpfb2/blob/master/LICENSE.md` (`LICENSE.CODE.md` + `LICENSE.ASSETS.md`) licenses MPFB2's program code under **GPL-3.0-or-later** and all bundled assets contributing to exported characters—base mesh, proxies, targets (sliders), rigs, weights, poses, expressions, textures, MHCLO assets, and mesh JSON data—under **CC0 1.0 Universal**, stating MakeHuman imposes no restrictions on exported outputs.
- **Local asset headers verified in the installed MPFB 2.0.17:**
  - Base mesh `data/3dobjs/base.obj` (`hm08`): explicit header *"This asset was explicitly released as CC0 in september 2020"* (copyright holders at CC0 release: Data Collection AB, Joel Palmius, Jonas Hauquier).
  - Rig weights `data/rigs/standard/weights.game_engine.json`: `"license": "CC0"`.
  - Installed user asset pack `extensions/.user/blender_org/mpfb/data/packs/makehuman_system_assets.json`: **94/94 entries carry `"license": "CC0"`**. Every `.mhmat` and `.mhclo` under `skins/` and `eyes/` (zero exceptions)—including `eyes/high-poly/high-poly.mhclo`, `eyes/materials/brown.mhmat`, `brownlight.mhmat`, and the `young` / `middleage` / `old` skin `.mhmat` files loaded by `workshop-3d/.claude/skills/sprite-to-3d/scripts/bl/assemble.py` and `faces.py`—carries the same September 2020 CC0 release header.
- **Note on scope beyond the step-2 wording:** `workshop-3d/` uses MakeHuman not only for the base mesh and sliders, but also for the **53-bone `game_engine` skeleton/weights**, the **`high-poly` eye mesh**, **eye textures** (`brown_eye.png`, `brownlight_eye.png`), and **skin textures** (weathered/baked in Cycles via `materials.py`). All of these come from MPFB 2.0.17 / `makehuman_system_assets` and are CC0.
- **Current packed counts (as of 29 December 2026):**
  - `game-godot/models/` now contains **168 models** (up from 49 on 26 December):
    - **41 figures on MakeHuman (`hm08`, targets, `game_engine` rig, MakeHuman eyes, and for humanoids MakeHuman skins):** 6 original heroes (`library/characters/`: `barbarian`, `cleric`, `elf_rogue`, `fighter`, `mage`, `ranger`), all **30** delivered `library/people/` humanoids and orc leaders (`autarch_elana`, `azure_king`, `bandit_short_sword`, `bard`, `coven_warlock`, `cultist`, `cultist_fanatic`, `darkheart_wraith`, `dwarf_paladin`, `elf_mage`, `human_female_cleric`, `human_male_fighter_two_handed_sword`, `kessel`, `king_suduk`, `kinkaris`, `miller_corpse`, `monk`, `npc_hessian`, `npc_ned`, `npc_sela`, `npc_tam`, `river_bandit`, `sapphire_enchantress`, `sorcerer`, `vasan_berserker`, `vasan_huscarl`, `wight`, `woodland_druid`, `wren`, `zombie`), and 5 original bipedal monsters (`goblin_club_shield`, `goblin_shaman`, `goblin_spear`, `orc_warrior`, `troll`).
    - **27 custom-mesh/procedural monsters (no MakeHuman):** `awakened_tree_natural`, `black_pudding`, `burial_skeleton`, `crystalline_skeleton`, `draconic_spirit`, `dragon_turtle`, `familiar_owl`, `ghoul`, `giant_crab`, `giant_sea_serpent`, `giant_spider_natural`, `hydra`, `ochre_jelly`, `otherworldly_steed`, `rat_swarm`, `reef_crab_matriarch`, `scavenger_dog`, `scavenger_dog_brindle`, `scavenger_dog_lean`, `skeleton`, `specter`, `unseen_servant`, `water_elemental`, `wild_shape_black_bear`, `wild_shape_rat`, `wild_shape_wolf`, `wraith`.
    - **3 props (no MakeHuman):** `arrow`, `crossbow_bolt`, `spiritual_weapon`.
    - **97 scenery models (no MakeHuman):** 11 original sprite-derived scenery models (Section 1) plus 86 procedural 3D scenery review models from Rounds 1–3 (`workshop-3d/library/scenery/`).
  - `game-godot/heroes/` (character creator & Step 8 3D equipment): 27 bodies, 3 faces with 25 sliders, 33 hairstyles & 18 beards, `high-poly` eyes, baked MakeHuman skins, and `game_engine` 53-bone rigs/animations. Hair, beards, animations, and procedural materials (`materials.py`, `tiles.py`) were written in the workshop.

### What is still unclear

- **Missing local licence text for two bundled groups:** the 1,258 `.target.gz` files in `mpfb/data/targets/` and `mpfb/data/rigs/standard/rig.game_engine.json` contain **no licence header inside the individual files**, and the installed Blender extension folder does not include `LICENSE.md` / `LICENSE.ASSETS.md` locally (though upstream `makehumancommunity/mpfb2` explicitly covers targets and rigs as CC0).
- **Non-MakeHuman dependencies on the same figures:** clearing MakeHuman as CC0 does **not** clear (a) the AI-generated sprite designs/textures that the figures follow (Section 1), or (b) the shop-photo-modeled gear worn/held by 9 delivered `people/` models and 7 packed `heroes/` pieces (Section 3).
- **Future builds:** all 57 original character, people and monster models are now delivered in `workshop-3d/`; 36 newer Blackmarsh regional campaign creatures remain sprite-only for now. If any third-party MakeHuman community asset pack beyond `makehuman_system_assets` is ever installed into MPFB, its items can be CC-BY or AGPL and would need per-asset review.

### Questions only the owner can answer

1. Confirm that MPFB `2.0.17` and `makehuman_system_assets` came directly from Blender Extensions (`extensions.blender.org`) / `makehumancommunity.org`, and that no other MakeHuman community asset packs were ever used for any figure in `workshop-3d/`.
2. Should a dated copy of upstream `mpfb2` `LICENSE.ASSETS.md` (CC0 1.0) be saved in `workshop-3d/` and/or `licences/`? (Ask before downloading.)

### Where to ask a lawyer

- Low risk once `LICENSE.ASSETS.md` is archived for MPFB 2.0.17, **with two small checks if publishing commercially** (especially from Germany/EU): (1) confirm how CC0 1.0's fallback permissive licence operates in jurisdictions that do not recognize full copyright waiver (§ 29 UrhG), and (2) confirm that the GPL-3.0 licence on the MPFB Blender add-on code does not attach to exported `.glb` / `.bin` character assets.

---

## 3. ⚠ Weapons, shields, armour and clothes modeled after shop photos (`photos-to-assets`)

### What is proven (with sources)

- **Complete audit of all pattern folders in `workshop-3d/`:**
  - `patterns/photos/`: **20** items with explicit `photo=[...]` references to files in `workshop-3d/reference/photos/`.
  - `.claude/skills/photos-to-assets/examples/`: **6 additional catalogue items** not duplicated in `patterns/photos/` (`belt_plain`, `gambeson_linen`, `mail_riveted`, `mail_sleeveless`, `spear_winged`, `tunic_wool`) that also carry `photo=[...]` references to `reference/photos/` (plus `shield_kite`, stored in the catalogue as `shield_kite_chevron` and `shield_kite_cross`).
  - `patterns/rulebook/`: **35** patterns (31 in `library/catalogue.json`) — **all have `photo=[]`**, built from general historical knowledge without photos.
  - `patterns/added/`: **51** patterns — **all have `photo=[]`**, modeled from the project's sprites / general knowledge.
  - The 6 original hero source folders (`fighter`, `barbarian`, `cleric`, `ranger`, `mage`, `elf_rogue`) have **zero** references to `reference/photos/`.
- **Total photo-modeled items:** **26** in `library/catalogue.json`, measured from **33** image files in `workshop-3d/reference/photos/`.
- **No photo pixels are in the game:** `.claude/skills/photos-to-assets/SKILL.md` states *"A photo is for measuring and understanding, never for texture: its light is baked in, its pixels belong to somebody"*; every surface is procedurally generated (`tiles.py`). `workshop-3d/` (including `reference/photos/`) is gitignored and excluded from `game-godot/` and the packed game.
- **What is packed right now (29 December 2026):** **16 of the 26 items are packed into `game-godot/` today**—**7** in `game-godot/heroes/` (character creator & Step 8 3D equipment: `belt_plain`, `gambeson_linen`, `mail_riveted`, `mail_sleeveless`, `spear_winged`, `sword_long`, `tunic_wool`; `shield_kite_cross` is no longer packed in `heroes/`) and **15** across **9** delivered `game-godot/models/` figures (`autarch_elana`, `darkheart_wraith`, `dwarf_paladin`, `human_female_cleric`, `monk`, `npc_ned`, `vasan_huscarl`, `wight`, `woodland_druid`), with 6 overlapping. **10 are not packed.**

### All 26 pieces modeled after shop photos, one by one

*Replacement legend:* **`[rulebook]`** = in `patterns/rulebook/`, built from general historical knowledge with zero photos and zero sprites (safest). **`[sprite]`** = from the 6 hero kits or `patterns/added/`, zero shop photos, but inherits sprite provenance (Section 1).

| # | Item (`id`) | Slot | Photo(s) in `workshop-3d/reference/photos/` | Packed in `game-godot/` now? | Safe replacement in `workshop-3d/library/items/` |
|---|---|---|---|---|---|
| 1 | `arms_gothic` | armour / arms | `othic-full-plate-armor-front-view-knight.webp`, `il_1588xN.8904728715_93mq.jpg`, `images.webp` | **Yes** — `models/darkheart_wraith`, `models/autarch_elana` | Partial: `vambraces_splint` `[rulebook]` (forearms only) or `bracers_*` `[sprite]`. **No** non-photo full plate arm harness yet. |
| 2 | `axe_bearded` | weapons / main_hand | `ulf-ax-16_ulfberth_...jpg`, `ulf-ax-16b_ulfberth_...jpg` (Ulfberth Viking axe Typ C) | **Yes** — `models/vasan_huscarl` | **`axe_hand`** `[rulebook]` (37 cm bearded handaxe) or **`axe_kessel`** `[sprite]` (one-handed fighting axe). |
| 3 | `axe_broad` | weapons / main_hand | `CS90WVBA_L.jpg` (Cold Steel Viking Battle Axe; Nikon/Photoshop EXIF) | No (workshop loadout `axe_broad`) | **`axe_hand`** `[rulebook]` (shorter) or **`axe_two_handed`** `[sprite]` (longer). **No** direct non-photo 76 cm broad axe yet. |
| 4 | `axe_long` | weapons / main_hand | `late-13th-century-teutonic-knight-v0-2ftqcq2m5z3d1.webp` | No (workshop loadout `axe_long`) | **`halberd`** or **`glaive`** `[rulebook]`, or **`axe_two_handed`** `[sprite]`. |
| 5 | `belt_crossed` | belts / belt | `late-13th-century-teutonic-knight-v0-2ftqcq2m5z3d1.webp` | No (workshop outfit `teutonic`) | **`belt_studded`**, **`belt_scale`**, or **`belt_hide`** `[rulebook]` (single belts), or **`belt_crossing` / `harness_crossed`** `[sprite]`. |
| 6 | `belt_knight` | belts / belt | `Templar_Armor.webp`, `7af10ee4a2327c75a936ebaf47d58cc7.webp` | No (workshop outfit `templar`) | **`belt_scale`**, **`belt_studded`**, or **`belt_hide`** `[rulebook]`, or **`belt_buckled` / `belt_waist_fitted`** `[sprite]`. |
| 7 | `belt_plain` | belts / belt | `il_1588xN.8086676654_1ovn.avif`, `il_1588xN.8134582955_51o7.jpg` (Etsy) | **Yes** — `heroes/` (`cleric`: `mail_gambeson`), `models/vasan_huscarl` | **`belt_scale`**, **`belt_studded`**, or **`belt_hide`** `[rulebook]`, or **`belt_buckled` / `belt_waist_fitted`** `[sprite]`. |
| 8 | `coat_plates` | armour / surcoat | `late-13th-century-teutonic-knight-v0-2ftqcq2m5z3d1.webp` (black Teutonic cross) | No (workshop outfit `teutonic`) | **`cuirass_splint`** or **`cuirass_half`** `[rulebook]` (torso armour); **`surcoat_quartered`** `[sprite]` (surcoat). **No** non-photo coat of plates yet. |
| 9 | `coif_mail` | armour / head_under | `warrior-hauberk--mw-121908-1.jpg`, `1776855541305.webp` | **Yes** — `models/vasan_huscarl` (also workshop `templar`, `teutonic`) | **None yet** for a mail coif. (Non-photo headgear: `helm_nasal`, `helm_kettle`, `helm_barbute` `[rulebook]`; `hood_leather`, `hood_raised` `[sprite]`.) |
| 10 | `cuirass_gothic` | armour / torso_plate | `othic-full-plate-armor-front-view-knight.webp`, `il_1588xN.8904728715_93mq.jpg`, `il_1588xN.8956565171_4udy.avif`, `images.webp`, `il_1588xN.8422559438_228m.webp` | **Yes** — `models/darkheart_wraith` (also workshop `harness`) | **`cuirass_half`** `[rulebook]` (plain breast/back plate with three hoops) or **`cuirass_plate` + `tassets_riveted`** `[sprite]`. |
| 11 | `gambeson_linen` | armour / torso_under | `gambeson-typ-1-natur-lang-halb.qzo6ki.avif` | **Yes** — `heroes/` (`cleric`: `mail_gambeson`, `paladin`: `half_plate`; also workshop `gambeson`, `scale`, `splint`) | **`doublet_arming`** `[sprite]` (arming doublet). **No** `[rulebook]` gambeson yet. |
| 12 | `gauntlets_gothic` | armour / hands_plate | `Templar_Armor.webp`, `othic-full-plate-armor-front-view-knight.webp` | **Yes** — `models/darkheart_wraith` (also workshop `harness`) | **`gloves_leather`** `[sprite]` (unarmoured leather). **No** non-photo steel gauntlets yet. |
| 13 | `helm_great` | armour / head | `Templar_Armor.webp`, `7af10ee4a2327c75a936ebaf47d58cc7.webp`, `late-13th-century-teutonic-knight-v0-2ftqcq2m5z3d1.webp` | No (workshop outfit `templar`) | **`helm_barbute`**, **`helm_nasal`**, or **`helm_kettle`** `[rulebook]`, or **`helm_armet_pointed`** `[sprite]`. **No** non-photo great helm yet. |
| 14 | `helm_sallet` | armour / head | `images-sallet-schaller.jpg`, `images-sallet.jpg`, `mt-300148x.2152382459.1766477913.png.webp`, `images-schaller.jpg`, `othic-full-plate-armor-front-view-knight.webp` | No (workshop outfit `harness`) | **`helm_barbute`** or **`helm_kettle`** `[rulebook]`, or **`helm_armet_pointed`** `[sprite]`. **No** non-photo sallet yet. |
| 15 | `legs_gothic` | armour / legs_plate | `il_1588xN.8904728715_93mq.jpg`, `il_1588xN.8956565171_4udy.avif`, `il_1588xN.8422559438_228m.webp` | **Yes** — `models/darkheart_wraith` (also workshop `harness`) | Partial: **`greaves_splint`** `[rulebook]` (shins/knees; `cuirass_splint` carries thigh strips). **No** non-photo full plate leg harness yet. |
| 16 | `mail_hauberk` | armour / torso_over | `ulf-rm-hk_kettenhemd_hauberk_...jpg` (Ulfberth), `warrior-hauberk--mw-121908-1.jpg`, `images (3).jfif`, `7af10ee4a2327c75a936ebaf47d58cc7.webp` | **Yes** — `models/dwarf_paladin`, `models/human_female_cleric` (also workshop `templar`, `teutonic`) | **`mail_shirt`** `[sprite]` (shorter mail shirt) or **`shirt_scale`** `[rulebook]` (scale instead of mail). **No** `[rulebook]` mail hauberk yet. |
| 17 | `mail_riveted` | armour / torso_over | `il_1588xN.8086676654_1ovn.avif`, `il_1588xN.8300441997_4pt0.avif`, `il_1588xN.8134582955_51o7.jpg`, `il_1588xN.8086678522_qd4r.avif` (Etsy) | **Yes** — `heroes/` (chain mail / `mail_gambeson`), `models/vasan_huscarl` (also workshop `mail`, `splint`) | **`mail_shirt`** `[sprite]` or **`shirt_scale`** `[rulebook]` (scale instead of mail). **No** `[rulebook]` mail shirt yet. |
| 18 | `mail_sleeveless` | armour / torso_over | `Chain_mail_10mm_sleeveless_963924_1_CLIP.jpg` | **Yes** — `heroes/` (`tunic_mail`), `models/darkheart_wraith` (also workshop `harness`) | **`mail_shirt`** `[sprite]` (with sleeves) or **`shirt_scale`** `[rulebook]`. **No** non-photo sleeveless mail yet. |
| 19 | `sabatons_gothic` | armour / feet_plate | `il_1588xN.8904728715_93mq.jpg`, `il_1588xN.8956565171_4udy.avif` | **Yes** — `models/darkheart_wraith` (also workshop `harness`) | **`boots_tall` / `boots_cuffed` / `shoes_ankle`** `[sprite]` (leather footwear). **No** non-photo steel sabatons yet. |
| 20 | `shield_kite_chevron` | shields / off_hand | `images (2).jfif` (front chevron pattern), `3c58-_DSC0588-0-2-0-1-2-490x648.jpg` (back straps) | No (workshop loadout `axe_shield`) | **`shield_heater`** or **`shield_buckler`** `[rulebook]`, or **`shield_round`** / **`shield_round_vasan`** `[sprite]`. |
| 21 | `shield_kite_cross` | shields / off_hand | `images1.jpg`, `warrior-hauberk--mw-121908-1.jpg` (back from `3c58-_DSC0588`) | No (removed from `heroes/` in Step 8; still in workshop `sword_kite`/`spear_kite`) | **`shield_heater`** `[rulebook]` (now used in `heroes/`), or **`shield_heater_sun`** / **`shield_round`** `[sprite]`. |
| 22 | `spaulders_gothic` | armour / shoulders | `othic-full-plate-armor-front-view-knight.webp`, `il_1588xN.8904728715_93mq.jpg` | **Yes** — `models/darkheart_wraith` (also workshop `harness`) | **`spaulders_half`** `[rulebook]` (direct non-photo replacement), or **`pauldrons_plate` / `pauldrons_scalloped`** `[sprite]`. |
| 23 | `spear_winged` | weapons / main_hand | `CST-95MW_cold_steel_speer_fluegelspeer_man-at-arms_...jpg` (Cold Steel Man at Arms), `images (3).jfif` | **Yes** — `heroes/` (Step 8 spear/pike/javelin held piece), `models/monk` | **`trident`**, **`halberd`**, **`glaive`**, or **`staff_quarter`** `[rulebook]`; `patterns/rulebook/javelin` exists as a pattern (not yet in catalogue). **No** non-photo hero spear yet. |
| 24 | `surcoat_templar` | clothing / surcoat | `7af10ee4a2327c75a936ebaf47d58cc7.webp`, `Templar_Armor.webp` (red cross & border) | No (workshop outfit `templar`) | **`surcoat_quartered`** or **`surcoat_tattered_crimson`** `[sprite]`. **No** `[rulebook]` surcoat yet. |
| 25 | `sword_long` | weapons / main_hand | `gothic-knight-armor-with-sword-and-helmet.jpg`, `Templar_Armor.webp` | **Yes** — `heroes/` (Step 8 longsword held piece), `models/wight` | **`sword_short`** or **`sword_great`** `[rulebook]`, or **`sword_arming`** `[sprite]` (one-handed straight sword). **No** `[rulebook]` longsword yet. |
| 26 | `tunic_wool` | clothing / torso_under | `Chain_mail_10mm_sleeveless_963924_1_CLIP.jpg` | **Yes** — `heroes/` (druid/bard/monk/mail outfits), `models/npc_ned`, `models/vasan_huscarl`, `models/wight`, `models/woodland_druid` | **`shirt_olive`** `[sprite]` (already packed in `heroes/` as `plain_shirt`), **`doublet_arming`**, **`shirt_bandit`**, or **`tunic_berserker`** `[sprite]`. **No** `[rulebook]` plain tunic yet (straightforward to build from `shirt.shirt()` without photos). |

### What is still unclear

- **Exact vendor/product origin:** most of the 33 photos in `workshop-3d/reference/photos/` have no recorded URL or shop name beyond filename clues (`ulf-*` = Ulfberth; `CST-95MW` / `CS90WVBA` = Cold Steel; `il_1588xN.*` = Etsy; `gambeson-typ-1-*`, `mt-300148x`, `warrior-hauberk--mw-121908-1`, `Templar_Armor`, generic `images*`).
- **Distinction between generic historical types and protectable modern designs:** plain functional shapes (e.g., `tunic_wool`, `belt_plain`, `mail_riveted`, `mail_sleeveless`, `coif_mail`) carry different legal considerations from named commercial products (`spear_winged` / Cold Steel `CST-95MW`, `axe_broad` / Cold Steel `CS90WVBA`, `axe_bearded` / Ulfberth `ulf-ax-16`, `mail_hauberk` / Ulfberth `ulf-rm-hk`, `gambeson_linen` / `gambeson-typ-1`) and pieces with distinctive decorative layouts (`shield_kite_chevron`, `shield_kite_cross`, `surcoat_templar`, `coat_plates`, `helm_great`, `belt_knight`, `belt_crossed`).
- **Storage of the reference photos:** the 33 photos themselves remain copyrighted by their photographers/shops; they are gitignored and unpacked, so they must never be committed or distributed.

### Questions only the owner can answer

1. From which shops or websites were each of the 33 photos in `workshop-3d/reference/photos/` saved, and are any of the depicted goods modern original designs rather than standard historical reproductions?
2. For the **16 currently packed pieces** (7 in `heroes/` and 15 across 9 `models/` figures: `autarch_elana`, `darkheart_wraith`, `dwarf_paladin`, `human_female_cleric`, `monk`, `npc_ned`, `vasan_huscarl`, `wight`, `woodland_druid`), do you want to swap in the safe replacements above and rebuild any missing ones from general historical knowledge (`patterns/rulebook` style), or keep some after legal advice?
3. For the **10 unpacked** photo-modeled items, confirm they remain excluded from future packs unless rebuilt without photos.

### Where to ask a lawyer

- Whether taking measurements and 3D silhouettes from copyrighted shop photos (without copying any image pixels) infringes rights in the photograph or copyright (applied art), registered/unregistered design rights (e.g., EU Community Design / German *Designgesetz*), or trade dress / unfair competition (*UWG* / Lanham Act) in the underlying physical product—especially for the named brand items (`spear_winged`, `axe_broad`, `axe_bearded`, `mail_hauberk`, `gambeson_linen`) and decorated shields/surcoats/helms (`shield_kite_chevron`, `shield_kite_cross`, `surcoat_templar`, `coat_plates`, `helm_great`).
- If you rebuild items from museum/general historical knowledge (`patterns/rulebook`), what clean-room / redesign standard is advisable for items where a photo was previously inspected.

---

## 4. ⚠ Sounds (`game-godot/art/sfx/`)

### What is proven (with sources)

- **Inventory of `game-godot/art/sfx/` (53 files, actively played by `game-godot/scripts/sounds.gd`—no longer unused as in step 2):**
  - **40 WAVs from 37 Mixkit clips** (listed one by one with clip ID and URL in `map-visualizer/public/sfx/LICENSE.txt`, copied by `import_art.py`): every WAV in `map-visualizer/public/sfx/` is accounted for (`#2182` is used for `blunt_shield_impact.wav` and `shield_block_1.wav`; `#536` is sliced into `step_mud_1/2.wav`; `#1269` is sliced into `step_stone_1/2.wav`).
  - **3 WAVs from OpenGameArt *"RPG Sound Pack"* by `artisticdude`** (`https://opengameart.org/content/rpg-sound-pack`): `hit_bite.wav` (`bite-small.wav`), `spell_acid.wav` (`slime1.wav`), `chainmail_step.wav` (`chainmail1.wav`). Verified on OpenGameArt as **CC0 1.0 Universal**.
  - **9 project-original procedural WAVs** (`bed_fire.wav`, `bed_rain.wav`, `bed_room.wav`, `bed_wind.wav`, `drip.wav`, `ui_click.wav`, `ui_confirm.wav`, `ui_end_turn.wav`, `ui_reaction.wav`) synthesized deterministically by `import_art.py` after `map-visualizer/lib/audioEngine.ts` (CC0 / project original per `ASSETS.md`).
  - **1 licence file (`art/sfx/LICENSE.txt`)**: copied into `game-godot/art/sfx/`, **not** currently packed into the `.pck` (`export_presets.cfg` `include_filter` omits `art/sfx/*.txt`) and **not** copied into `licences/` by `tools/pack.py` (which copies only `NOTICE` and `ASSETS.md`).
  - **Excluded (verified not packed):** 3 unassigned ElevenLabs MP3 files in `assets/audio/sfx/` (`metal_on_metal_01.mp3`, `slashing_light_armor_01.mp3`, `whetstone_sharpening_01.mp3`, whose `.metadata.json` notes *"Subscription/commercial license status has not been verified"*) are **not** in `game-godot/art/sfx/` and **not** in `tools/server_files.json`. They are, however, committed in the repository.
- **Official Mixkit Sound Effects Free License (`https://mixkit.co/license/#sfxFree`):**
  - **Permits:** downloading, copying, modifying, distributing, and publicly performing the sound effects in **commercial and non-commercial video games** as part of an **End Product** (a project incorporating other elements so that it is larger in scope and different in nature than the raw sound effect). Attribution is not mandatory.
  - **Forbids:** redistributing any sound effect **on its own, as stock, in a tool or template, or bundled with source files**, and claiming ownership or registering on Content ID / rights management services.
- **How Godot packs audio:** Godot imports each `.wav` into a binary `.godot/imported/*.sample` inside the `.pck` (`art/sfx/hit.wav.import`), not as loose `.wav` files beside the `.exe`. However, an unencrypted `.pck` can be unpacked with standard tools.

### What is still unclear

- **Mixkit files in the public Git repository:** `map-visualizer/public/sfx/*.wav` commits all 40 trimmed Mixkit `.wav` files directly alongside source code in a public repository (`prompts/1-game-to-godot.md` states *"The repository is public"*). That appears to conflict with Mixkit's prohibition on redistributing sound effects *"on its own ... or with source files"*. (The 3 ElevenLabs MP3s in `assets/audio/sfx/` are also in the public repository with unverified licence status.)
- **Unencrypted `.pck` in the packed game:** the Mixkit licence allows video games as an End Product, but does not explicitly state whether an unencrypted Godot `.pck` satisfies the restriction against making sound effects extractable as standalone files.
- **No dated local copy of Mixkit's licence text:** `LICENSE.txt` stores only the URL (`https://mixkit.co/license/#sfxFree`), not a saved copy of the terms in force when the clips were downloaded; Mixkit can revise its page over time.
- **Upstream chain of title:** neither Mixkit nor OpenGameArt provides legal indemnification; on OpenGameArt, CC0 relies on the uploader's (`artisticdude`) declaration that the samples were original.

### Questions only the owner can answer

1. Will the Git repository remain public while `map-visualizer/public/sfx/*.wav` (Mixkit) and `assets/audio/sfx/*.mp3` (ElevenLabs) are committed in it?
2. Would you rather keep the 40 Mixkit SFX in the packed game (and keep them out of the public repo / address `.pck` extraction), or replace them with CC0 / original procedural sounds so there are no Mixkit redistribution limits at all?
3. Should `map-visualizer/public/sfx/LICENSE.txt` be copied into the packed `licences/` folder (and listed in step-10 credits) as provenance even where attribution is optional?

### Where to ask a lawyer

- Whether hosting the 40 trimmed Mixkit `.wav` files in a **public Git repository** breaches the Mixkit Sound Effects Free License (*"with source files"* / standalone redistribution), and whether shipping them inside an **unencrypted Godot `.pck`** satisfies the *"End Product"* requirement or calls for encryption/replacement.
- For commercial distribution in civil-law jurisdictions (e.g., Germany), the same CC0 fallback-licence check as in Section 2 for the 3 OpenGameArt CC0 files.

---

## 5. ⚠ Blackmarsh campaign text, setting and map adaptations (new since step 2)

This row was not separated out in the step-2 table because *Blackmarsh* was added to `game-godot/` in step 7.

### What is proven (with sources)

- **Origin and licence:** `story/Blackmarsh/Blackmarsh_Ver_11.rtf` (extracted in `docs/adventures/blackmarsh/intake/extracted/Blackmarsh_Ver_11.rtf.txt`) states: *Blackmarsh* text, *Blackmarsh Region* map, and *Castle Blackmarsh* map are © 2011 **Robert S. Conley / Bat in the Attic Games**, dual-licensed under **Creative Commons Attribution 4.0 (CC-BY-4.0)** and OGL 1.0a (Bat in the Attic Games logos, identifying marks, and trade dress are excluded as Product Identity).
- **Project compliance rules:** `docs/adventures/blackmarsh/SOURCE_REVIEW.md` and `assets/blackmarsh/ATTRIBUTION.md` record that this project relies on **CC-BY-4.0** (not OGL 1.0a), excludes the separately licensed Southland combined map (`Blackmarsh_Southland_Combined_Rev_1.jpg` / `combined_map_notes.txt`) and the old PDF booklet's separately credited illustrations, and requires retaining the Conley / Bat in the Attic Games credit and marking modifications.
- **Packed into the game:** `tools/server_files.json` packs **80 Blackmarsh text/fixture files** (covering all 12/12 regional arcs plus opening, undercastle, and botanical) into `server/`, and `import_art.py` packs `art/campaign/blackmarsh/` (35 images, including painted map adaptations `region.webp` and `castle.webp`) and `art/campaign/scenes/` (125 images) into the `.pck`.
- **Licence confirmed by the author:** the [Blackmarsh page](https://www.batintheattic.com/blackmarsh.php) offers the text as "Licensed under the OGL or CC-BY 4.0", and his [announcement of Version 11](https://batintheattic.blogspot.com/2018/11/blackmarsh-updated.html) (18 November 2018) says that only attribution is required. Both read on 29 December 2026.
- **Attribution in place (29 December 2026):** `NOTICE` names author, title, source and licence, says what was changed, and denies endorsement. `game-godot/scripts/menus.gd` and `map-visualizer/components/StartupCredits.tsx` show that paragraph word for word; `tools/pack.py` copies `NOTICE` into `licences/`.
- **Taken out of the public repository (29 December 2026):** `Blackmarsh Rev 5.pdf` (its licence excludes the artwork), `Blackmarsh_Southland_Combined_Rev_1.jpg` and `combined_map_notes.txt` (share-alike, no licence version named), and the two text extracts made from them. Hashes and reasons are in `SOURCE_REVIEW.md`. **They are still in older commits**, which stay public until the history is rewritten.

### Material for a possible extension (not in the game)

`story/Blackmarsh/potential extension/` is ignored by Git and has never been committed. Looked up on 29 December 2026:

| Material | Licence | Use |
|---|---|---|
| 2025 previews of *The Northern Marches*, the "RSC 2025" player map, three map pictures that look like Reddit downloads, the coat of arms, the blog post | none found | do not copy from them and do not publish them |
| *Blackmarsh* Version 12 | OGL 1.0a, no Creative Commons notice in the file | not used; the project does not rely on the OGL |
| Finished *Northern Marches* package: text as Markdown | CC-BY-4.0 ([announcement](https://batintheattic.blogspot.com/2026/04/into-majestic-fantasy-realms-northern.html), 30 April 2026) | may be used with attribution |
| The same package: overland maps, town maps, heraldry | "CC-BY", no version named ([Kickstarter update 23](https://www.kickstarter.com/projects/batintheatticgames/into-the-majestic-fantasy-realms-the-northern-marches/posts), 23 March 2026) | may be used with attribution; read the notice in the files first |
| The same package: guidebook PDFs, reference PDFs, interior art | no open licence stated | do not use |

The project does not have the finished package yet. If it is used, `NOTICE` and both credits screens need a paragraph for it.

### What is still unclear

- Whether all later regional arcs added after opening/undercastle/botanical remain completely free of excluded Southland map material, booklet illustrations, and Bat in the Attic trade dress (opening, undercastle, and botanical were explicitly reviewed in `SOURCE_REVIEW.md` and `ATTRIBUTION.md`).
- Whether to rewrite the Git history so that the three removed files are no longer public in older commits.

### Questions only the owner can answer

1. Confirm that the files in `story/Blackmarsh/` came directly from Robert S. Conley's CC-BY-4.0 release.
2. Decide whether the three removed files should also disappear from older commits (needs a rewritten history and a force-push).

### Where to ask a lawyer

- Only if you want formal sign-off on the combined CC-BY-4.0 attribution notices (SRD 5.2 + *Blackmarsh*) and on how CC-BY-4.0 interacts with the AI-painted map adaptations (`region.png`, `castle.png`).

---

## Summary: where to ask a lawyer

This document is a factual provenance audit, not legal advice. Before passing the game on (especially publicly or commercially), a lawyer specializing in IP / games law in your jurisdiction should review:

1. **AI-generated 2D art and sprite-derived 3D assets (Section 1):** whether your exact account tiers and terms for OpenAI, xAI Grok Imagine, Google `image-generator`, and any unrecorded generators permit your intended distribution; third-party infringement exposure without provider IP indemnity; lack of copyright protection for raw AI outputs; and required storefront AI disclosures.
2. **Shop-photo-modeled 3D gear (Section 3):** copyright, industrial-design, and trade-dress risk for measuring commercial products into procedural 3D meshes—especially the 16 currently packed items and the branded or distinctively decorated pieces (`spear_winged`, `axe_broad`, `axe_bearded`, `mail_hauberk`, `gambeson_linen`, `shield_kite_chevron`, `shield_kite_cross`, `surcoat_templar`, `coat_plates`, `helm_great`)—and clean-room standards if rebuilding replacements.
3. **Mixkit sound effects (Section 4):** hosting the 40 trimmed Mixkit `.wav` files in a public Git repository (`map-visualizer/public/sfx/`) against the *"with source files"* ban, and shipping them inside an unencrypted Godot `.pck` under the *"End Product"* rule.
4. **CC0 and GPLv3 boundaries (Sections 2 and 4):** validity of CC0 1.0's fallback licence in civil-law jurisdictions (such as Germany) for MakeHuman/MPFB 2.0.17 assets and OpenGameArt CC0 sounds, and confirmation that GPL-3.0 on the MPFB Blender add-on does not extend to exported `.glb` / `.bin` assets.
5. **CC-BY-4.0 credits (Overview & Section 5):** exact attribution wording for Wizards SRD 5.2 (`NOTICE`) alongside Robert S. Conley's *Blackmarsh* (including marking modifications and AI-painted adaptations of Conley's maps).

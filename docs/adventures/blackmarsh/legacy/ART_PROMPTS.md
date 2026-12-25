# Blackmarsh: Atacyl's Legacy (Slice 1) — Staged Asset Prompts & Pixel Audit Log

Date: 10 December 2026  
Worktree / Branch: `../tactical-engine-legacy` (`feat/blackmarsh-legacy`)  
Status: **Source-Only Staging** (ZERO edits to `assets_index.json` or `map-visualizer/public/`).

## 1. Environment Paintings (`assets/scenes/blackmarsh_legacy/`, 1536×1024 RGB PNG)

All six paintings were generated via the built-in `image-generator` pipeline, converted to opaque `1536×1024` RGB PNG, personally inspected via `read_file`, and fingerprinted in `assets/scenes/blackmarsh_legacy/proposed-bindings.json`:

1. `bluff_overlook-v1.png` (`loc.bml.bluff_overlook`): Wind-scoured limestone bluff over black marsh lake water under pale overcast daylight; broken Bright Empire columns & worn stair climbing toward distant shadowed conclave archway; no characters/creatures/text. **Pixel review: PASS.**
2. `conclave_gatehouse-v1.png` (`loc.bml.gatehouse`): Shattered Bright Empire gatehouse courtyard; jammed rusted iron portcullis & oxidized bronze storm-grate shutter; collapsed ribbed vaulting letting pale daylight onto cracked flagstones; two dark inner arched corridors; no characters/text. **Pixel review: PASS.**
3. `ruined_scriptorium-v1.png` (`loc.bml.scriptorium`): Shadowed vaulted stone scriptorium & cloister; weathered stone lecterns, empty side racks, lone plain north lectern, east-wall rusted counterweight chains leading up to wooden roof skylight shutter leaking thin slivers of daylight; no characters/books/text. **Pixel review: PASS.**
4. `darkheart_sanctum-v1.png` (`loc.bml.sanctum`): Domed vaulted Bright Empire tactical war-chamber; long dark marble Smoking Bay relief war-table, tattered charcoal-and-crimson alcove banners, doorway rusted iron chain-winch rising to closed circular bronze ceiling oculus shutter; no characters/text. **Pixel review: PASS.**
5. `conclave_map-v1.png` (`site.bml.conclave`): Exterior-first hand-painted parchment-and-ink schematic of the 0918 limestone headland bluff jutting into ink-black marsh lake, dry approach trail, and exterior silhouette of ruined conclave (gatehouse towers, cloister roofs, central dome) with interiors hidden and zero text/labels/UI markers. **Pixel review: PASS.**
6. `coven_island_shrine-v1.png` (`site.bml.coven_island` / `loc.bml.coven_shrine`): Lonely marsh island in still black water under mist; listing weathered timber jetty, reed path lined with hanging willow-and-bone ward chimes, moss-and-turf-roofed stone sanctuary under gnarled alders with thin peat smoke; no characters/text. **Pixel review: PASS.**

## 2. Combatant Portraits (`assets/sprites/portraits/{wraith,darkheart_wraith,coven_warlock}/`, 384×512 RGB PNG)

All three 3:4 HUD portraits were generated, converted to `384×512` RGB PNG, personally inspected via `read_file`, and fingerprinted in their respective `proposed-bindings.json` manifests:

1. `assets/sprites/portraits/darkheart_wraith/darkheart_wraith_portrait.png`: Sir Autse Darkheart head-and-shoulders bust in corroded steel-gray plate and cracked visored greathelm (dark slit visor, no glowing eyes) against weathered dark masonry. **Pixel review: PASS.**
2. `assets/sprites/portraits/wraith/wraith_portrait.png`: Hooded SRD 5.2 Wraith bust in layered ash-slate tattered funerary shroud with empty shadowed cowl and gaunt bone-pale claw raised near collar. **Pixel review: PASS.**
3. `assets/sprites/portraits/coven_warlock/coven_warlock_portrait.png`: Elder Maren Vael bust — weathered older woman with iron-gray braids, damp salt-stained charcoal-and-moss wool hood, and carved bone-and-willow neck charm against misty marsh reeds. **Pixel review: PASS.**

## 3. Combatant 8-Direction Sprites (Source-Only Staging)

Reused indexed sprites (zero new commissions): `skeleton`, `burial_skeleton`, `zombie`, `wight`, `specter`, `cultist`, `cultist_fanatic`.

New Slice 1 combatants staged under `assets/sprites/enemies/{darkheart_wraith,wraith,coven_warlock}/`:

### 3.1 `darkheart_wraith` — **COMPLETE & INTEGRATED (4/4 Poses + Portrait; Check A/B/C PASS)**

- **Identity:** Sir Autse Darkheart in corroded steel-gray plate cuirass, layered pauldrons, cracked visored greathelm (empty dark visor slit, no glow), tattered ash-and-faded-crimson surcoat and cloak, gripping heavy corroded dull-steel two-handed greatsword on pure `#000000` void.
- **Manifest:** `assets/sprites/enemies/darkheart_wraith/proposed-bindings.json` (`status: integrated`, `runtime_integrated: true`, `public_assets_created: true`).
- **Automated & visual pixel audit (ALL 4 PASS):**
  - `darkheart_wraith_spritesheet_2048x256.png` (`idle`, 8 frames): `check_sheet.py` **PASS**; contact sheet + `1_SW`/`7_SE` inspected via `read_file` (**PASS**).
  - `darkheart_wraith_attack_spritesheet_2048x256.png` (`attack`, 8 frames): compact two-handed downward-forward greatsword cleave (initial wide-lunge W/E/SE failure caught by `check_sheet.py` and fixed with narrow compact stance + level boots); `check_sheet.py` **PASS**; contact sheet inspected via `read_file` (**PASS**).
  - `darkheart_wraith_defend_spritesheet_2048x256.png` (`defend`, 8 frames): two-handed cross-chest high-guard parry (distinct from idle and attack); `check_sheet.py` **PASS**; contact sheet inspected via `read_file` (**PASS**).
  - `darkheart_wraith_hit_spritesheet_2048x256.png` (`hit`, 8 frames): full-height standing backward stagger/recoil with visor snapped back and flaring cloak (initial NW orientation error regenerated and re-checked); `check_sheet.py` **PASS**; contact sheet inspected via `read_file` (**PASS**).
  - Live Playwright Check B (4 camera yaws + 3 poses) & Check C (`Inspecting Sir Autse Darkheart — HP 127/127` HUD card): **PASS**.

### 3.2 `wraith` — **COMPLETE & INTEGRATED (4/4 Poses + Portrait; Check A/B/C PASS — 11 December 2026)**

- **Identity:** Tall hovering hooded SRD 5.2 Wraith in heavy layered tattered charcoal-gray and ash-slate funerary shroud robes, recessed shadowed hood with subtle amber ember glint, gaunt bone-pale clawed hands, narrow lower shroud tails hovering cleanly above bottom margin on pure `#000000` void.
- **Manifest:** `assets/sprites/enemies/wraith/proposed-bindings.json` (`status: integrated`, `runtime_integrated: true`, `public_assets_created: true`) + `assets/sprites/enemies/wraith/catalog.json`.
- **Automated & visual pixel audit (ALL 4 PASS):**
  - `wraith_spritesheet_2048x256.png` (`idle`, 8 frames): initial `7_SE` drift fixed by regenerating with only `0_S` and `6_E` refs; `check_sheet.py` **PASS**; contact sheet inspected via `read_file` (**PASS**).
  - `wraith_attack_spritesheet_2048x256.png` (`attack`, 8 frames): double-claw Life Drain rake; initial wide-claw `3_NW` & `5_NE` center-x drift caught by `check_sheet.py` and fixed with tucked elbows; `check_sheet.py` **PASS**; contact sheet inspected via `read_file` (**PASS**).
  - `wraith_defend_spritesheet_2048x256.png` (`defend`, 8 frames): shroud swept across chest, clawed forearms crossed high in ward; `check_sheet.py` **PASS**; contact sheet inspected via `read_file` (**PASS**).
  - `wraith_hit_spritesheet_2048x256.png` (`hit`, 8 frames): full-height hovering backward recoil; `check_sheet.py` **PASS**; contact sheet + `1_SW`/`7_SE` inspected via `read_file` (**PASS**).
  - Wired into `UnitKind`, `assets_index.json`, `?check=wraith`, and live `0918` campaign spawns; live isolated Playwright Check B (4 camera yaws + 3 poses) & Check C (`Inspecting Wraith — HP 67/67`, `384×512` portrait, 0 console/HTTP/broken-image errors): **PASS**.

### 3.3 `coven_warlock` — **COMPLETE & INTEGRATED (4/4 Poses + Portrait; Check A/B/C PASS — 11 December 2026)**

- **Identity:** Elder Maren Vael — weathered older woman with iron-gray braids, damp salt-stained charcoal-and-moss wool hooded mantle over dark-slate/brown linen robes, leather belt with pale bone-and-willow charms, gnarled ash-wood staff with tied bone fetish strictly in her right hand, compact muddy boots planted together on pure `#000000` void.
- **Manifest:** `assets/sprites/enemies/coven_warlock/proposed-bindings.json` (`status: integrated`, `runtime_integrated: true`, `public_assets_created: true`) + `assets/sprites/enemies/coven_warlock/catalog.json`.
- **Automated & visual pixel audit (ALL 4 PASS):**
  - `coven_warlock_spritesheet_2048x256.png` (`idle`, 8 frames): strict right-hand staff handedness preserved across all 8 angles; `check_sheet.py` **PASS**; contact sheet + `1_SW`/`7_SE` inspected via `read_file` (**PASS**).
  - `coven_warlock_attack_spritesheet_2048x256.png` (`attack`, 8 frames): compact right-hand staff brace with clawed left-hand hex cast; `check_sheet.py` **PASS**; contact sheet + `1_SW`/`7_SE` inspected via `read_file` (**PASS**).
  - `coven_warlock_defend_spritesheet_2048x256.png` (`defend`, 8 frames): single bone-fetish staff braced diagonally across chest with both hands (exact 3D back-angle continuity on `3_NW`, `4_N`, `5_NE`); `check_sheet.py` **PASS**; contact sheet + `1_SW`/`7_SE` inspected via `read_file` (**PASS**).
  - `coven_warlock_hit_spritesheet_2048x256.png` (`hit`, 8 frames): full-height standing recoil gripping right-hand staff with grimacing wince and left-hand flinch; `check_sheet.py` **PASS**; contact sheet + `1_SW`/`7_SE` inspected via `read_file` (**PASS**).
  - Wired into `UnitKind`, `assets_index.json`, `?check=coven_warlock`, and live `1214` campaign spawns; live isolated Playwright Check B (4 camera yaws + 3 poses) & Check C (`Inspecting Elder Maren Vael — HP 65/65`, `384×512` portrait, 0 console/HTTP/broken-image errors): **PASS**.

# Blackmarsh Vasan Combatant Sprite Packages (12–13 December 2026)

Status (13 December 2026):
- **`vasan_berserker` (Priority 1): COMPLETE (source package).** All 4 held 8-direction sheets (`idle`, `attack`, `defend`, `hit` — 32/32 frames, `2048×256` RGBA binary alpha, `target_height=210`), `384×512` opaque RGB HUD portrait, `catalog.json`, `proposed-bindings.json`, and species `assets/sprites/enemies/vasan/catalog.json` staged. All 4 sheets passed `check_sheet.py` and visual inspection of contact sheets + SW/SE raw frames + portrait.
- **`vasan_huscarl` (Priority 2): COMPLETE (source package).** All 4 held 8-direction sheets (`idle`, `attack`, `defend`, `hit` — 32/32 frames, `2048×256` RGBA binary alpha, `target_height=210`), `384×512` opaque RGB HUD portrait, `catalog.json`, and `proposed-bindings.json` staged. All 4 sheets passed `check_sheet.py` and visual inspection of contact sheets + SW/SE raw frames + portrait.
- **`reef_crab_matriarch` (Priority 3, optional Large 2×2): PARTIAL — paused cleanly on quota.** `idle` (8/8 frames + `reef_crab_matriarch_spritesheet_2048x256.png`, `target_height=190`) passed `check_sheet.py` and contact-sheet + SW/SE visual review; `attack` `0_S`–`6_E` (7/8 source renders) staged under `source_renders/`. Paused at `reef_crab_matriarch_attack_7_SE` due to `RESOURCE_EXHAUSTED (code 429): You have exhausted your capacity on this model. Your quota will reset after 2h47m25s.` Remaining to complete Priority 3: `attack_7_SE` (then build/check `attack`), `defend` (8 frames + build/check), `hit` (8 frames + build/check), `384×512` portrait, and `catalog.json` / `proposed-bindings.json`.

Workflow: `.agents/skills/asset-creation/SKILL.md` + `reference.md`; layout
precedent `assets/sprites/enemies/giant_crab/`. Strictly one `image-generator` call per
image. Built with `--no-public-copy` using `mcp-skills\.venv\Scripts\python.exe`
(Pillow 12.3.0; `uv run --project engine-backend --locked python` has no Pillow).
No fifth downed pose was commissioned; the existing renderer idle fallback applies.

## Prompt & Orbit Refinements Validated in Production

1. **Cardinal-first + midpoint diagonal interpolation:** Passing only `0_S` to request `1_SW` often anchors the model too closely to the front silhouette (~15–20° turn). Generating `4_N` (180° back) and `2_W` / `6_E` (strict 90° profiles) breaks the front-on lock; interpolating diagonals (`1_SW`, `3_NW`, `5_NE`, `7_SE`) between adjacent cardinals yields crisp 45° turns on the first pass.
2. **Matching idle frame as sole reference for combat poses:** For `attack`, `defend`, and `hit` directions `1_SW`–`7_SE`, passing ONLY the matching idle direction keeps camera angle, gear handedness, and compact boot placement 100% locked while animating the pose via text.
3. **Foot-anchor & height contract (`build_sheet.py` / `check_sheet.py`):**
   - `foot_contact_x` averages the lowest 8 opaque rows; wide lunges with one boot much lower than the other shift `center_x` past `128 ± 40`. Keeping both feet compact and roughly level horizontally (and weapon extent tucked inside helmet/crown height) prevents body shrinkage and `center_x` failures.
   - For Large 2×2 `reef_crab_matriarch` (`--target-height 190`), `fit_to_mage_cell` width-clamps at `252px`, requiring `src_w / src_h <= 1.32` (`<= 1.35` max for `190 ± 4`). Generating a fresh reared-up, tall-domed matriarch composition (`ratio ~1.0–1.05`) instead of pixel-editing `giant_crab_0_S.png` (`ratio 1.41`) passed `--target-height 190` on all 8/8 idle frames.
4. **Dark trouser lighting:** Explicitly specifying clearly lit weathered slate-grey wool trousers right up to tunic hems prevents `punch_background` (`BG_LUMA <= 8`) from tunneling into shadowed upper thighs.
5. **Distinct portraits without NPC clone bleed:** Passing only `{stem}_0_S.png` (without another named leader's portrait as style reference) keeps the bust 100% faithful to the sprite and avoids copying another character's face or background wave/scars.

---

## 1. `vasan_berserker`, Priority 1 — COMPLETE (Source Package)

- Asset dir: `assets/sprites/enemies/vasan/vasan_berserker/`. Kind and stem: `vasan_berserker`.
- Target height: `210` (default).
- Rules anchor: SRD 5.2 Monsters -> Berserker, p. 260, `rules/SRD_CC_v5.2.pdf`. Attribution is in NOTICE.
- Portrait: `assets/sprites/portraits/vasan_berserker/vasan_berserker_portrait.png` (`384×512` opaque RGB, 357,778 bytes, SHA-256 `29280b3810a382b04c83667e2ea7a5f2514dd41b3b3d50fa6f2aae00579eac46`).
- South master landmarks (`vasan_berserker_0_S.png`, `1024×1024`): `src_bbox (255, 102, 769, 920)` (`514×818`, crown `y=0.100`, shoulders `y=0.220`, belt `y=0.444`, soles `y=0.898`); fitted cell `(44, 31, 176, 241)`, `foot_x=128.4`, `foot_pad=15`.
- Void-seed manifests applied & visually verified: `idle_void_seeds.json`, `attack_void_seeds.json`, `defend_void_seeds.json`, `hit_void_seeds.json`.
- Staged sheets (all `2048×256` RGBA binary alpha, `check_sheet.py` PASS):
  - `idle`: `vasan_berserker_spritesheet_2048x256.png` (218,699 bytes, SHA-256 `cf22d0fb5b6f8f47d5d65529960a7a38312ef7ae31e054f367871ff2d3f971b5`)
  - `attack`: `vasan_berserker_attack_spritesheet_2048x256.png` (254,094 bytes, SHA-256 `9139bcc3bdcbaf6cfdb5f07e43b0be7baebd215d7950806caa81d266e90d398b`)
  - `defend`: `vasan_berserker_defend_spritesheet_2048x256.png` (224,717 bytes, SHA-256 `69383a5f00a06a17e32f390852c38220c95a4cf33674433fb46d693ec331a364`)
  - `hit`: `vasan_berserker_hit_spritesheet_2048x256.png` (237,093 bytes, SHA-256 `80ca13b48e21a07ad7ddafd87b11125532b6a95a08df55f867a2e2160c8b4bf9`)

South master prompt (output `source_renders/vasan_berserker_0_S.png`; style/camera
ref only: `assets/sprites/characters/player/fighter/source_renders/fighter_0_S.png`):

> Isolated full-body game sprite of a single character, centered, standing on nothing, solid pure black #000000 background void, no floor, no ground shadow, no text, no border. Elevated isometric camera about 40 degrees down from horizontal. Photoreal PBR, grimdark, muted earth palette (mud brown, charcoal, dull iron, faded oxblood). No glow, no gold trim, no cartoon.
> Character lock: a Vasan coastal-clan berserker raider — a broad, muscular medieval northern sea-raider man, bareheaded (NO helmet, NO horns), long dark-blond hair with several braids bound by small pale bone rings, thick braided beard, bare heavily scarred muscular arms, shaggy grey-brown wolf-hide-and-fur armor vest over a faded oxblood-brown wool tunic, wide worn leather belt, clearly lit weathered slate-grey wool trousers with leg wraps, worn brown leather boots. Weapon: a long two-handed iron greataxe with an ash-wood haft and a single broad bearded iron blade. No shield, no logos, no modern elements.
> Facing: SOUTH — he faces straight toward the camera, face and chest visible.
> Pose: neutral planted idle stance, feet shoulder-width and compact, holding the greataxe diagonally across his body in both hands, axe head raised near his left shoulder (viewer's right), haft butt near his right hip. Whole figure including the entire axe fits inside the frame with at least 10% black margin on every side; silhouette clearly taller than wide; full human height filling about 80% of the image height.

Pose locks shipped:
- `attack`: forward-pitched committed downward diagonal greataxe cleave with snarling expression, compact boots, axe kept below head crown and above soles (`attack_6_E` and `attack_7_SE` tightened to compact stance).
- `defend`: crouched high-guard parry with both fists raised to collarbone/shoulder height holding the ash-wood haft horizontally across upper chest, compact boots.
- `hit`: backward torso recoil, head snapped up-back in pained grimace, guard blown open with greataxe dropped low across hips, compact standing boots (`hit_7_SE` refined for compact `center_x` and lit inner thigh).

---

## 2. `vasan_huscarl`, Priority 2 — COMPLETE (Source Package)

- Asset dir: `assets/sprites/enemies/vasan/vasan_huscarl/`. Kind and stem: `vasan_huscarl`.
- Target height: `210` (default).
- Rules anchor: SRD 5.2 Monsters -> Warriors -> Warrior Infantry (pp. 333–334) & Warrior Veteran (p. 334), `rules/SRD_CC_v5.2.pdf`. Attribution is in NOTICE.
- Portrait: `assets/sprites/portraits/vasan_huscarl/vasan_huscarl_portrait.png` (`384×512` opaque RGB, 384,756 bytes, SHA-256 `9e9d459f1d0b01e5f938bc186b8a15bb090cd4df2a7d627131bb3e9aacb4d9b5`).
- South master landmarks (`vasan_huscarl_0_S.png`, `1024×1024`): `src_bbox (246, 50, 761, 950)` (`515×900`, helmet crown `y=0.049`, shoulders `y=0.181`, belt `y=0.405`, soles `y=0.928`, slung javelin tip kept strictly at/below helmet peak); fitted cell `(38, 31, 158, 241)`, `foot_x=127.9`, `foot_pad=15`.
- Void-seed manifests applied & visually verified: `idle_void_seeds.json` (`6_E` axe-shin pocket), `attack_void_seeds.json` (`0_S`, `4_N` arm pockets), `hit_void_seeds.json` (`6_E` arm-haft-torso pocket); `defend` needed zero void seeds.
- Staged sheets (all `2048×256` RGBA binary alpha, `check_sheet.py` PASS):
  - `idle`: `vasan_huscarl_spritesheet_2048x256.png` (239,762 bytes, SHA-256 `157d4893917275fdd12f60dcbde4f16dae644ed12e90b9225786b772a4a5d68b`)
  - `attack`: `vasan_huscarl_attack_spritesheet_2048x256.png` (255,458 bytes, SHA-256 `0aa29e6ee39f1b72fd3297997f43b56916958e8a018dbbe46876452c26d265b4`)
  - `defend`: `vasan_huscarl_defend_spritesheet_2048x256.png` (243,729 bytes, SHA-256 `e1bc5799b449051b2ff15b872a86ca3e6c613fd8583f433e5369a609ca707c66`)
  - `hit`: `vasan_huscarl_hit_spritesheet_2048x256.png` (285,176 bytes, SHA-256 `98df85ca677dd0842ecf653a91158695294efc51d7f3149fcdb3dc078eb8efaa`)

South master prompt (output `source_renders/vasan_huscarl_0_S.png`; same style ref):

> Isolated full-body game sprite of a single character, centered, standing on nothing, solid pure black #000000 background void, no floor, no ground shadow, no text, no border. Elevated isometric camera about 40 degrees down from horizontal. Photoreal PBR, grimdark, muted earth palette (mud brown, charcoal, dull iron, faded ochre). No glow, no gold trim, no cartoon.
> Character lock: an armored Vasan hearth-guard huscarl — a stocky bearded medieval northern shield-wall warrior with a full dark-brown beard, wearing an iron conical helmet with a single vertical nasal bar (no spectacle guard, no horns), a riveted iron mail hauberk reaching mid-thigh/knees over a dark charcoal wool tunic, a leather baldric and wide brown leather belt, clearly lit weathered slate-grey wool trousers with leg wraps and worn leather boots. In his LEFT hand (viewer's right) a round wooden shield painted in weathered, faded ochre and umber vertical halves with an iron boss and riveted iron rim, no emblems or symbols. In his RIGHT hand (viewer's left) a bearded one-handed battleaxe with a wooden haft. A single short javelin slung diagonally across his back (iron tip kept strictly at or below helmet-top height). No logos, no modern elements.
> Facing: SOUTH — he faces straight toward the camera, face and chest visible.
> Pose: neutral planted idle stance, feet compact, shield held at his left side, axe hanging ready in his right hand. Whole figure including shield, axe and javelin fits inside the frame with at least 10% black margin on every side; silhouette clearly taller than wide; full human height filling about 80% of the image height.

Pose locks shipped:
- `attack`: compact forward-leaning overhand/forward battleaxe chop past raised ochre/umber shield with snarling mouth under nasal bar (`attack_1_SW`, `attack_6_E`, `attack_7_SE` refined for unmistakable raised chop & compact stance).
- `defend`: shield-wall brace with round ochre/umber shield raised square across chest/chin and bearded battleaxe cocked vertically upright behind the rim.
- `hit`: backward impact recoil with conical helmet snapped upward-back in pain, shield knocked wide open exposing riveted mail chest, axe arm jarred backward-downward, compact standing boots.

---

## 3. `reef_crab_matriarch`, Priority 3 (Optional Large 2×2) — PARTIAL (Quota Paused)

- Asset dir: `assets/sprites/enemies/giant_crab/reef_crab_matriarch/`. Kind and stem: `reef_crab_matriarch`.
- Target height: `190` (Large 2×2 boss).
- Rules anchor: SRD 5.2 Animals -> Giant Crab p. 347 chassis, `rules/SRD_CC_v5.2.pdf`. Attribution is in NOTICE.
- Portrait (pending): `assets/sprites/portraits/reef_crab_matriarch/reef_crab_matriarch_portrait.png` (`384×512` opaque RGB).
- Completed so far:
  - `idle`: All 8/8 directions (`S, SW, W, NW, N, NE, E, SE`) built with `--target-height 190 --no-public-copy`, PASSED `check_sheet.py --target-height 190`, contact sheet + SW/SE raw frames visually inspected (`reef_crab_matriarch_spritesheet_2048x256.png`, 446,348 bytes, SHA-256 `dad9443bb1868a46468e011ee9bc3fdf8ea969976a29d682d68fe7feefb65e3f`).
  - South master landmarks (`reef_crab_matriarch_0_S.png`, `1024×1024`): `src_bbox (63, 66, 953, 917)` (`890×851`, `ratio 1.05`, dorsal spire `y=0.064`, eyes `y=0.37`, level leg tips `y=0.896`); fitted cell `(3, 51, 202, 241)`, `foot_x=128.3`, `foot_pad=15`.
  - `attack` source renders staged & visually inspected: `0_S`, `1_SW`, `2_W`, `3_NW`, `4_N`, `5_NE`, `6_E` (7/8).
- Locked visual identity (matching `giant_crab` species palette/materials in a tall reared-up boss silhouette `w/h <= 1.25`):
  - Towering high-domed spined weathered dark slate-crimson & mottled olive-terracotta carapace encrusted with clusters of pale bone-grey conical limpets, barnacles, thick wet dark olive-brown tidal kelp fronds draping down her left flank and dorsal ridges, pale jagged X-scar across her front left brow, glossy black bead eyes (no glow), massive barnacle-crusted dominant crusher right pincer (viewer's left in `0_S`) raised high beside her brow, smaller serrated cutter left pincer (viewer's right in `0_S`) braced across chest, six heavy vertical jointed chitin legs resting evenly level along the bottom line.
- Remaining work after quota resets (~2h47m from 2026-12-13T07:31Z):
  1. Generate `reef_crab_matriarch_attack_7_SE.png` from `reef_crab_matriarch_7_SE.png`, then build & check `attack` (`--target-height 190 --no-public-copy`) and inspect `reef_crab_matriarch_attack_contact.png` + SW/SE raw frames.
  2. Generate `defend` (8 dirs from matching idle frames: hunkered armored carapace shell-guard with both claws locked tight over eyes/mouthparts) + build/check/inspect.
  3. Generate `hit` (8 dirs from matching idle frames: rearward shell recoil tilting front carapace up exposing pale bone-ochre segmented underbelly, claws flung wide in shock) + build/check/inspect.
  4. Generate `assets/sprites/portraits/reef_crab_matriarch/reef_crab_matriarch_portrait.png` (`384×512` opaque RGB, from `reef_crab_matriarch_0_S.png`, stormy reef cavern/surf background) and inspect.
  5. Write `catalog.json` and `proposed-bindings.json` under `assets/sprites/enemies/giant_crab/reef_crab_matriarch/` (and add variant to `assets/sprites/enemies/giant_crab/catalog.json`), then update ART_SPECS §5 and this prompt log with final checksums.

This work includes material from the System Reference Document 5.2 (“SRD 5.2”) by Wizards of the Coast LLC, available at https://www.dndbeyond.com/srd. The SRD 5.2 is licensed under the Creative Commons Attribution 4.0 International License, available at https://creativecommons.org/licenses/by/4.0/legalcode.

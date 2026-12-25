# Asset creation reference

## Frame order

Clockwise from South, matching `map-visualizer/lib/facing.ts`:

| i | File | Character faces |
|---|------|-----------------|
| 0 | `{stem}_0_S.png` | Toward camera (south) |
| 1 | `{stem}_1_SW.png` | Bottom-left; nose left |
| 2 | `{stem}_2_W.png` | Left profile |
| 3 | `{stem}_3_NW.png` | Back-left |
| 4 | `{stem}_4_N.png` | Straight back |
| 5 | `{stem}_5_NE.png` | Back-right |
| 6 | `{stem}_6_E.png` | Right profile |
| 7 | `{stem}_7_SE.png` | Bottom-right; nose right |

Default battle camera sits in the **southeast** (`IsometricCamera` yaw `π/4`). A unit with `facing: "S"` therefore **displays the SW cell** (`displayFrameIndex`). If SW is wrong, the default map pose is wrong.

## Identity prompt (South)

Keep this block stable across all eight frames; only change the facing sentence.

- Isolated full-body (or full-prop) sprite, centered, solid pure black `#000000` void, no floor, no ground shadow catcher, no text.
- Elevated isometric camera, ~40° down from horizontal, same height as the mage sprite.
- Photoreal PBR, grimdark, muted charcoal / mud / dull steel. No glow, no gold trim, no cartoon.
- Lock: [one sentence: body, hair/canopy, gear, colors].
- Neutral planted stance (characters) or rooted in the cell (trees/buildings).

## Combat pose locks (combatants only)

Same identity block as idle. Still planted in the cell (not a walk). Generate South from idle South. For other directions combine the matching idle view (identity, hand ownership, rear occlusion) with the pose master or nearest valid pose view (action). If references conflict, state which governs each feature; repair one frame rather than restarting the whole sheet.

- **attack:** weight forward, weapon or striking arm committed through the blow. Same swing for hit and miss. Not a lunge off the tile. Keep the silhouette **taller than wide** (compact planted). A deep horizontal lunge is width-limited by the stitcher and shrinks below target height.
- **defend:** brace or guard (shield up, weapon across, or hunched ward). Not a flinch and not a second attack.
- **hit:** recoil from a blow (shoulders twist back, head jerks). Not a death crumple, not on the ground.

Files: `{stem}_{pose}_{i}_{DIR}.png` and `{stem}_{pose}_spritesheet_2048x256.png` with `--pose attack|defend|hit`.

Do not generate per-creature audio. Combat SFX are the generic `/sfx/swing.wav`, `hit.wav`, `miss.wav`.

## Portraits (HUD busts, combatants only)

Not a billboard. Same identity lock as idle South, but a **painted 3:4 head-and-shoulders** (classic CRPG party bar). Dark painted background — not the isometric `#000000` void.

- File: `assets/sprites/portraits/<kind>/{kind}_portrait.png` at `384×512`
- Index: `role: "portrait"`, `aspect: "3:4"` in both `assets_index.json` files
- Wire: `portraitForKind` in `map-visualizer/lib/assets.ts`
- Check on the live HUD party bar (heroes) or inspect panel (enemies)
- Inspect the current `portraitForKind` / NPC portrait mapping and both indexes before reusing art. Do not rely on historical stand-in lists. Kessel and Wren have their own art; river_bandit reuses the human bandit art.
- Downed art is optional unless commissioned. Verify the existing missing-pose fallback and name it in delivery notes.

## Left-facing addendum (SW, W, NW)

SAME subject as the South reference. Face the **left** side of the square. Nose, eyes, chest, and feet agree. Sword/tool stays in the same hand as South (do not mirror gear). No helmet unless South had one.

## Right-facing addendum (SE, E, NE)

Same, but face **right**.

## Paths to touch when placing on the map

- `engine-backend/models.py` — `UnitKind`
- `engine-backend/game.py` — dedicated preview spawn relative to the current mage; preserve ordinary deployment
- `engine-backend/main.py` — register preview in the debug `specials` mapping
- `engine-backend/srd/classes.py` — `KIND_TO_KIT`; `srd/character.py` — `CLASS_KIND` for class appearance
- `engine-backend/srd/sheets.py` — current `KIT_SHEETS`; reuse existing mechanics, do not invent stats
- `map-visualizer/lib/types.ts` — `UnitKind`
- `map-visualizer/lib/assets.ts` — idle and pose sheet URLs (`?v=` bump) **and** `portraitForKind` for combatants
- `assets_index.json` and `map-visualizer/public/assets/assets_index.json` (include a `poses` map for combatants; portraits `role: "portrait"`)

Copy `assets/sprites/.../{stem}_spritesheet_2048x256.png` to `map-visualizer/public/assets/` with the same relative path. Copy `{kind}_portrait.png` to `map-visualizer/public/assets/sprites/portraits/<kind>/`.

Enemy sheets: `assets/sprites/enemies/<species>/<loadout>/{species}_{loadout}_spritesheet_2048x256.png`. `UnitKind` matches the stem. Add the variant to that species' `catalog.json`. Skeleton is grandfathered as `kind: skeleton` under `skeletons/no_armor_sword/`.

## Why editor-black lies

Dark leather at RGB ~15 looks solid on `#000`. On tile colors `#3f3f46` / `#52525b` / occupied `#78716c`, any interior alpha below 255 reads as a ghost. Mage frames are binary alpha; match that.

## Mage cell (measure, then copy)

Successful mage `raw_frames`: bbox height 210, top 31, bottom pad 15, center x ~127. `build_sheet.py` fits every new render into that cell.

## Buildings, trees, and bushes

Still 8-dir. Camera snaps 90°; a single iso painting will be wrong on two of the four yaws. Symmetric round bushes may duplicate one render into all eight cells *after* you confirm the silhouette is rotation-invariant.

Bushes are a new bucket: `assets/sprites/terrain/bushes/<stem>/`. Stitch with `--target-height 148` so they stay chest-high vs the mage's 210. Blocking movement/LOS is a backend flag (`controller="scenery"` occupies the tile), not a sprite decision — ask if unspecified, then keep the Python grid as source of truth.

## Ranged pose contract

For a longbow, lock anatomical bow hand and draw hand in the identity (for example left bow hand, right draw hand), across every camera direction. Attack shows one nocked arrow, its nock meeting the drawn string and its shaft supported at the bow. Aim and torso facing must agree; SW aims left, SE right. In rear views let the body occlude equipment naturally; do not invent a second arrow to keep it visible. Quiver arrows are distinct from the single nocked arrow. Keep string and bow ends inside the cell, clear of the boot anchor. Defend is a compact brace with the bow held safely; hit is recoil while retaining the same gear, not another release. For other ranged weapons, define equivalent grip, projectile/release and occlusion constraints.

## Body scale and weapon extent

The stitcher fits the **whole silhouette**, including weapons, to 210px. This is not a measurement of body height. Before orbiting, approve idle South and record its crown/hood, shoulder, belt and sole landmarks (normalized source coordinates or measured final-cell pixels) in the prompt log. Compare crown-to-sole body height and torso proportions in every pose contact sheet; allow intentional crouch/recoil, not unintended shrinkage from a tall bow. Keep boots compact around x=128 and soles at the 15px foot gap. Keep weapons inside the 256 cell with a visible margin (at least the stitcher's 2px side allowance); no bow tip below soles. If a pose makes the body too small, regenerate the weapon angle/stance. Do not silently change the 210px contract, loosen the checker, or scale the billboard per asset. Body landmarks are a visual review contract, not an automatic anatomical detector.

## Enclosed background cleanup

Edge flooding cannot reach black void enclosed by a bow, string and arm. Use reviewed seeds only for confirmed background. Example `void_seeds.json` (coordinates normalized to the original render width/height):

```json
{"ranger_attack_1_SW.png": [[0.25, 0.48], [0.31, 0.55]]}
```

Example coordinates are illustrative; inspect the actual source before choosing them. The manifest maps source PNG basenames to lists of `[x,y]` in `[0,1)`. It can cover all poses; every named source must exist. `build_sheet.py --void-seeds <path>` validates seeds on near-black background (max RGB <=8) or already transparent pixels, clears only their connected regions, then runs normal fitting. It never rewrites source renders. A valid dark pixel can still be armor: validation is not semantic proof. Review the generated gray/checker preview for lost clothing, remaining patches and narrow strings. Regenerate ambiguous regions instead of raising the threshold or globally keying black. Rebuild with the same manifest after replacements, and re-review seeds against the new source. `--contact-sheet <path>` overrides the preview location; `--no-public-copy` allows a local trial.

## Runtime recovery

Run `scripts/preflight.py --asset-dir <path>` using an interpreter that actually starts and imports Pillow. It reports source/public locations and checks both JSON indexes; source folders may not exist before creation. Add `--servers` for 5-second HTTP probes and Windows listener PID/process inventory. A failed listener inventory is unresolved, not evidence that the port is free. If a listener is hung, verify its command/path and stop only that project's process, then start one replacement. On Windows launch background servers hidden. Follow the visualizer-playwright skill for screenshot capture and read the resulting PNG. A denied backend launcher and a missing Pillow module are different failures; use the bundled art runtime when available and an authorized backend runtime for engine checks.

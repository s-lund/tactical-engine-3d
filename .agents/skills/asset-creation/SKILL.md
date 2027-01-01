---
name: asset-creation
description: >-
  Creates, checks, and fixes 8-direction isometric sprites for the tactical
  engine (characters, NPCs, monsters, buildings, trees, props). Combatants
  also get attack, defend, and hit pose sheets plus a 3:4 HUD portrait.
  Generates frames, stitches the 2048x256 sheet, places the asset on the
  battle map, screenshots, and iterates until it looks correct. Use when the
  user says to use the asset creation skill, create a sprite, add a
  character, NPC, monster, building, tree, or any new billboard asset.
---

# Asset creation

This skill makes 2D sprites. For 3D models of the Godot version, built from
these sprites, use [3d-assets](../3d-assets/SKILL.md).

When this work also authors player-facing character background, dialogue or
descriptions, follow [text-authoring](../text-authoring/SKILL.md) and reuse its
character identities/profiles. An image prompt or internal asset description alone
does not require a text asset. Sprite creation does not commission voiced dialogue.

Do not ship a sprite that only looks good on a black background. Every new asset goes through **create → check (including battle-map placement) → fix** until the map check passes.

Canonical source: `.agents/skills/asset-creation/`. Edit this single shared copy, including its helpers; no skill synchronization is needed.

Read [reference.md](reference.md) for identity prompts, paths, pose locks, and known failure modes.

## When this skill applies

User asks to create or redo a visual that sits on the isometric grid: player, NPC, monster, building, tree, bush, prop. Ask only consequential missing identity questions; use answers already provided. For an ordinary hero, player role and normal unit occupancy are implied. Clarify scenery blocking or ambiguous mechanics when necessary; do not turn them into mandatory art questions. Do not invent combat stats.

**Combatants** (player, NPC, enemy): this skill always produces **four** 8-dir sheets — idle, attack, defend, hit — **and** a 3:4 HUD portrait bust. Do not wait to be asked for combat poses or the portrait. **Scenery** (bushes, trees, buildings, props): idle only; no portrait. **Downed:** four poses plus portrait are the baseline. Add a downed sheet only when commissioned; otherwise verify and disclose the existing renderer fallback. Do not claim complete combat-state art.

## Contract (do not improvise)

| Item | Value |
|------|--------|
| Directions | `S, SW, W, NW, N, NE, E, SE` (clockwise from South) |
| Cell | `256×256` RGBA, binary alpha (`0` or `255` only) |
| Idle sheet | `{stem}_spritesheet_2048x256.png` |
| Combat sheets | `{stem}_attack_spritesheet_2048x256.png`, `{stem}_defend_spritesheet_2048x256.png`, `{stem}_hit_spritesheet_2048x256.png` |
| Cell layout | height `210`, top pad `31`, foot gap `15`, center x `~128` |
| Camera in prompts | elevated isometric ~40° down, pure `#000000` void, no floor |
| Style | same grimdark world as the mage: muted earth, worn gear, no glow |
| Combat art | one **held pose** per action, not a filmstrip. Same swing on hit or miss. |
| Portrait (combatants) | 3:4 painted bust `384×512`, `{kind}_portrait.png`, `role: "portrait"`. HUD only. |

Layout on disk:

```
assets/sprites/<bucket>/<stem>/
  source_renders/{stem}_{i}_{DIR}.png
  source_renders/{stem}_attack_{i}_{DIR}.png   # combatants only
  source_renders/{stem}_defend_{i}_{DIR}.png
  source_renders/{stem}_hit_{i}_{DIR}.png
  raw_frames/{stem}_{i}_{DIR}.png
  raw_frames/{stem}_{pose}_{i}_{DIR}.png
  {stem}_spritesheet_2048x256.png
  {stem}_{pose}_spritesheet_2048x256.png
assets/sprites/portraits/<kind>/{kind}_portrait.png   # combatants; HUD bust
```

Buckets: `characters/player`, `characters/npc`, `enemies/<type>`, `terrain/bushes`, `terrain` (trees), `buildings`. Copy the sheet (and raw frames) into the matching path under `map-visualizer/public/assets/`.

Reference the mage or fighter sheet for style and scale. Read `assets_index.json` before choosing a path.

The visualizer maps `kind + pose → sheet` and **falls back to idle + XZ lunge/tint** if a pose file is missing. Do not ship a new combatant that only has idle.

## Loop

Copy and track:

```
Asset: <stem>
- [ ] Create (idle; combatants also attack/defend/hit + portrait)
- [ ] Check (pixels + battle map + HUD bust; combatants also one default-camera crop per combat pose)
- [ ] Fix (repeat check until pass)
```

Stop only when **Check** is all pass.

---

### 1. Create

Run `scripts/preflight.py --asset-dir <path>` with a verified Python/Pillow interpreter before generation; add `--servers` before map review. If `python` is missing or a launcher cannot start, discover the bundled runtime (`load_workspace_dependencies` when available). Distinguish launch permissions from missing packages; do not reinstall dependencies to fix a denied launch. New source directories may be absent at this stage. See [reference.md](reference.md#runtime-recovery) for server recovery.

1. Lock a one-line identity (who/what, palette, gear, silhouette vs mage), compact boot placement, body landmarks and weapon margins; see [body scale](reference.md#body-scale-and-weapon-extent).
2. Generate **idle South first** (`{stem}_0_S.png`). Use an existing mage/fighter frame only as *style/camera* reference, not as a second character to copy.
3. Generate the other seven idle dirs from the successful South render plus the nearest good frames of *this* asset. Save 1024×1024 (or similar) files into `source_renders/`.
4. Direction prompts (fragile):
   - **SW / W / NW:** face **left** / bottom-left. “Nose points left.” Image models default to looking right.
   - **SE / E / NE:** face **right** / bottom-right.
   - **N:** back of head, no face.
   - Head, chest, hips, and feet must agree. No twisted neck.
   - Never use a mage three-quarter frame as a pose ref for a different character (the model invents a “counterpart” instead of orbiting this one).
   - If SW/SE comes back as a different person (helmeted knight, wrong weapon), discard and regenerate from the matching idle direction plus a nearest valid pose direction. Forbid the wrong gear in the prompt.
5. **Combatants only** — for each of `attack`, `defend`, `hit`:
   - Generate **that pose’s South** from idle South plus the pose lock in [reference.md](reference.md). Same person, same gear, still planted in the cell.
   - Generate the other seven dirs using the corresponding idle direction for identity/gear orientation plus the pose master or nearest valid pose direction for action. Explain each reference role; do not mirror asymmetric gear. For ranged weapons apply the archery contract in [reference.md](reference.md#ranged-pose-contract). Files: `{stem}_{pose}_{i}_{DIR}.png`.
   - Do not invent a walk cycle, death crumple, or a second attack for defend/hit.
5b. **Combatants only — portrait.** From idle South, generate a 3:4 painted head-and-shoulders bust (classic CRPG party bar: BG / Pathfinder). Same person, same gear, grimdark, no glow, dark painted background (not `#000000` void). Save `assets/sprites/portraits/<kind>/{kind}_portrait.png` at `384×512`. Copy to `map-visualizer/public/assets/sprites/portraits/<kind>/`. Wire `portraitForKind` in `map-visualizer/lib/assets.ts`. Do not put the bust on the grid.
6. Run the stitcher from repo root (idle, then each combat pose):

```bash
python .agents/skills/asset-creation/scripts/build_sheet.py --stem <stem> --asset-dir assets/sprites/<bucket>/<stem>
python .agents/skills/asset-creation/scripts/build_sheet.py --stem <stem> --asset-dir assets/sprites/<bucket>/<stem> --pose attack
python .agents/skills/asset-creation/scripts/build_sheet.py --stem <stem> --asset-dir assets/sprites/<bucket>/<stem> --pose defend
python .agents/skills/asset-creation/scripts/build_sheet.py --stem <stem> --asset-dir assets/sprites/<bucket>/<stem> --pose hit
```

Every build writes a gray/checker contact sheet under `tmp/visual-checks/`. Review it before map placement. For enclosed black gaps, use `--void-seeds <manifest.json>` as described in [reference.md](reference.md#enclosed-background-cleanup); source renders stay unchanged. Use `--no-public-copy` for a local trial, then rebuild without it to publish the approved result.

Chest-high bushes: add `--target-height 148 --luma-floor 52` so they are not stretched to mage height and so dark foliage survives occupied-tile brown. Goblin-scale `--target-height` applies to **all four** sheets of that stem. Scenery skips the three combat stitch commands.

7. Merge every new sheet **and portrait** into **both** `assets_index.json` and `map-visualizer/public/assets/assets_index.json` (keep existing rich metadata; do not overwrite the whole file with a bare scan). Add a `poses` map (`idle` / `attack` / `defend` / `hit`). Portraits: `role: "portrait"`, `aspect: "3:4"`. Wire pose URLs and `portraitForKind` in `map-visualizer/lib/assets.ts`. Bump the frontend sheet URL query (`?v=`) so the browser does not keep the old PNG. Do not generate per-creature sound; combat uses the generic `/sfx/` pack.

---

### 2. Check

#### A. Pixels (must pass before the map)

```bash
python .agents/skills/asset-creation/scripts/check_sheet.py --stem <stem> --asset-dir assets/sprites/<bucket>/<stem>
```

Combatants also run `--pose attack`, `--pose defend`, and `--pose hit`. Must report PASS on every sheet. Failures mean go to **Fix**, do not place on the map yet.

Open the generated contact sheet and inspect all eight directions for enclosed black patches, body-scale drift, clipping, gear handedness and pose readability. Automated PASS cannot validate these. Then open `raw_frames/{stem}_1_SW.png` and `{stem}_7_SE.png` (and the matching combat-pose SW/SE) and confirm the head looks the correct way.

#### B. Battle map (required — this is the real check)

A sprite that looks perfect in the editor can still ghost on gray tiles. Place it in the live scene next to the mage.

1. Add `kind` in `engine-backend/models.py` and `map-visualizer/lib/types.ts`.
2. Map idle **and** pose sheets **and** `portraitForKind` in `map-visualizer/lib/assets.ts`.
3. Use a dedicated debug spawn in `engine-backend/game.py`, registered in `engine-backend/main.py` (`?check=<kind>`). Find the current mage and a free, walkable adjacent tile; face both `"S"` and retain the fighter for comparison. Preserve normal party placement. Reuse an existing kit through `srd/classes.py` (`KIND_TO_KIT`) and, for a hero class appearance, `srd/character.py` (`CLASS_KIND`). Current sheets live in `srd/sheets.py` (`KIT_SHEETS`); verify symbols before editing. Do not invent stats in this art workflow.
4. Run preflight with `--servers`; inspect actual listener processes before recovery. Start exactly one backend `:8000` and frontend `:3000` if they are down (`uv run uvicorn main:app --reload --host 127.0.0.1 --port 8000` in `engine-backend`; `npm run dev` in `map-visualizer`).
5. Screenshot the live view. Prefer `.agents/skills/visualizer-playwright/SKILL.md` (official Playwright MCP). Else `screenshot_map.py` below. Never `cursor-ide-browser`. Crop around the units. Take **four** idle shots: default camera, then after each `E` (90° CW) so all yaws are seen. Combatants: also one **default-camera** crop per combat pose (`?pose=attack|defend|hit`).

```bash
python .agents/skills/asset-creation/scripts/screenshot_map.py
python .agents/skills/asset-creation/scripts/screenshot_map.py --pose attack
python .agents/skills/asset-creation/scripts/screenshot_map.py --pose defend
python .agents/skills/asset-creation/scripts/screenshot_map.py --pose hit
```

6. Read the screenshots. **PASS only if all are true:**

- Grid lines / tile color do **not** show through the body (no ghost). Compare to the mage on the same map.
- Feet/base sit on the tile; not a floating bust; not a black rectangle.
- Default view (unit facing S, camera from SE) looks like the intended front/SW of *this* asset, not a different character.
- After each 90° rotate, the billboard still matches (no sideways smear, no identity swap).
- Scale is in the same ballpark as the mage (same cell contract).
- Silhouette reads on dark gray tiles (not crushed into the floor).
- Combat poses still look like **this** character: attack = committed strike or coherent ranged aim, defend = brace/guard, hit = recoil. Not a death crumple. Not a second person.

#### C. HUD portrait (combatants)

Screenshot the live HUD (Playwright MCP, never cursor-ide-browser). The left party bar (heroes) or inspect panel (enemies) must show **this** kind's bust: same face/gear as idle South, 3:4 crop, not a black square, not a different person. Missing `portraitForKind` is a fail.

Editor-on-black is not sufficient. If any map or HUD shot fails, go to **Fix**.

---

### 3. Fix

Stay in this loop. Do not declare done after one regenerate.

| Symptom | Fix |
|---------|-----|
| Ghost / grid through torso | Interior alpha was not 255. Rebuild with `build_sheet.py` (void luma ≤ 8, binarize). Never key all near-black pixels. |
| Looks solid in PNG, ghost on map | Same as above; also confirm public copy + `?v=` cache bust. Linear filter is required (nearest drops dark texels). |
| SW/SE is a different person | Regen from the matching idle direction plus a nearest valid pose direction; forbid the wrong outfit. |
| Head looks the wrong way | Regen that one frame; SW = look left, SE = look right. Rebuild sheet. |
| Thin sword/boots vanish | `build_sheet.py` already 1px-dilates; if still gone, thicken in the source render. |
| Black patch inside bow/string or bent arm | Review an enclosed-background seed manifest; rebuild and inspect gray/checker preview. Never globally key dark armor. |
| Body shrinks when bow is raised | Compare body landmarks, then regenerate weapon extent/stance within the approved margins; preserve renderer and checker contracts. |
| Black box behind sprite | Sheet still has opaque black void; punch/binarize and recopy public. |
| Huge / tiny vs mage | Cell layout wrong; rerun stitcher, do not hand-scale the billboard. |
| Fine on default camera, wrong after Q/E | Frame order or facing lock; verify `FACING_ORDER` and that files are `0_S … 7_SE`. |
| Combat pose is idle / walk / death | Regen South from idle South + pose lock; rebuild that pose’s eight frames. |
| Attack/defend/hit look like different people | Drop the bad pose South; regenerate from idle South only. |
| Portrait is a different person / full-body / black void | Regen the 3:4 bust from idle South only; dark painted background, not `#000`. Recopy public + `?v=`. |

After each fix: rerun `check_sheet.py` and **battle-map screenshots again**.

When it passes: log a short note in `learnings/` if you hit a new failure mode; log the identity + prompts in `prompts/`.

## Wiring reminder

Backend is source of truth. The visualizer only renders `kind` + pose → sheet. Do not invent a frontend-only sprite that the engine does not spawn, or the map check is fake. Missing pose sheets must fall back to idle (the engine still plays combat).

Billboard settings that already exist (do not “fix” them per asset): `punchBlackToAlpha` edge flood, `LinearFilter`, `alphaTest={0.15}`, `depthTest={false}`. New assets must survive that pipeline, not bypass it.

# Adventure unique assets (mill + Hollowbeck)

## What shipped
Both fixtures already had environment stills. Grid combatants and dialogue busts were stand-ins. This pass remaps mill bandits, commissions unique Kessel/Wren/dogs/Hollowbeck combatants/NPC busts/props, and wires pack icons plus ledger pages.

## Mill bandits (`reuse_key: humanoid_bandit`)
Do **not** generate a crossbow river bandit. Keep backend `kind: river_bandit`. Point idle / poses / portrait at `bandit_short_sword` URLs (`?v=2`). Sandbox `?check=bandit` stays `bandit_short_sword`. Inspect HUD: click the occupied tile (AI → `setInspectedId`); portrait is the human short-sword bust, not a goblin.

## Kessel vs fighter
Identity lock: wet river leathers, unshaven, hatchet, **sluice-foreman seal on a cord**. No round shield, no spaulders, no party kit. Sheets under `assets/sprites/enemies/kessel/kessel/`. Defend/hit need compact planted poses or `check_sheet` fails (same clamp as the short-sword bandit).

## Wren
Portrait is the live Mill Floor use (`npcPortraitUrl("Wren Halloway")`). Idle 8-dir exists for `?check=wren` only. Explore hides the isometric grid; do not spawn Wren on the mill-floor still.

## Dogs
Grain-store `_load_dogs` assigns `scavenger_dog`, `scavenger_dog_lean`, `scavenger_dog_brindle` to heap tiles `(3,2)`, `(4,2)`, `(3,3)`. Copy scavenger-dog stats. Lean East needed a foot-x regen after stitch.

## Hollowbeck combatants
Overwrite tinted PNGs in place. `SRD_CREATURE_KIND["Skeleton"]` → `burial_skeleton` (`enemies/undead/skeleton_burial/`). Sandbox `kind: skeleton` stays the bone warrior. Cultist South must not leak Kessel identity. Fanatic portrait can share Vale’s bust file.

Many combat sheets: unique South, other seven dirs duplicated from South. Idle 8-dir is unique. Rat-swarm combat copies idle. Yaw during attack/defend/hit can look wrong until those dirs are regenerated.

## NPC busts + prisoners
Painted 3:4 busts (dark painted ground, not `#000` void) in `portraits/npc/`. Pen/dig bystanders use `npc_tam` / `npc_sela` / `npc_ned` / `npc_hessian` idle — `_bystander` must not spawn `cultist`. Tavern speakers stay stills + portraits; no explore isometric Bettan.

## Props / pack
`hanging_lantern` replaces dig-floor `mossy_cobble`. `grain_sacks` replaces bandit-ledge `round_shrub` and stays in `los.py` `BUSH_KINDS` (non-blocking). Pack HUD maps `item.id` → icon; mill start is a Travel ration (no dedicated icon). Ledger `document_page` is a still; readable text stays backend `document_text`. Miller corpse is `?check=miller_corpse` only; do not replace the miller’s-room still. Heap frames needed a −36px foot shift.

## Visualizer checks
Playwright MCP was not in the session catalog. Fallback: `screenshot_map.py` / `screenshot_hud.py` and a one-Chromium batch against `http://127.0.0.1:3000` (Next bound to 127.0.0.1, not localhost). Grain Store travel label is **Go down to the Grain Store**. Desecrated Row (Bettan accept → street → grounds → row) shows burial-clothes skeletons. Pack line sits at the bottom of the scrollable WorldHUD column.

## Demo flags
`?check=<stem>` maps to `POST /game/init?<stem>_demo=1`. Parked west of the south party: `river_bandit`, `kessel`, `wren`, dog variants, `burial_skeleton`, Hollowbeck combatants, lanterns/sacks, prisoner idles. Do not add those kinds to default sandbox init.

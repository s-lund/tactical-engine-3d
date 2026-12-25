# Downed pose: keep corpses, split hero heap vs monster bones

## Problem
v1 despawned 0 HP units after settle, so there was no death art. A standing idle on a dead tile looked wrong.

## Locked look
- Monsters (goblins, skeleton, scavenger dog): **one shared bone pile**, same frame in all 8 sheet cells.
- Heroes / unique humanoids: per-character crumpled heaps, **not** bones.
- Unnamed NPC stand-ins can use `humanoid_downed`.

## Wiring
- Backend `_remove_dead` no longer deletes the unit. It zeros Action/Speed, appends `conditions: ["downed"]`, and clears selection. `_living` already filters `hp > 0`, so turns and combat-over still work. Corpses still occupy tiles.
- Visualizer `unitPose`: `hp <= 0` → `downed`, except the defender still plays hit/defend during the killing impact.
- `?check=downed` → `POST /game/init?downed_demo=1`. Park corpses **off** the standing party and hide the amber deployment tint; low heaps disappear under tall billboards.

## Check
`check_sheet.py` treats stems/poses containing `downed` as a wide heap (looser foot/center).

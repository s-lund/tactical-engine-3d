# Prompt log: Enemy team 3 Skeletons

## Intent
Ship PLAN.md Phase 4 “Enemy team: 3 Skeletons” without a visualizer `?check=skeleton` / `skeleton_demo` flag.

## Locked
- Keep the default goblin warband (6). Do not replace it.
- `kind` is grandfathered `skeleton`, not `skeleton_no_armor_sword`. No new art.
- Existing End Turn chase + melee swing. Do not invent AI.
- Spawn on the opposite half via `pick_warband_tiles` after goblins, excluding the 3×3 zone and occupied goblin tiles. Scenery is placed after, so oak/bushes skip those cells.
- No Cover / LOS / Starry Wisp changes. No `main.py` / `api.ts` demo plumbing.

## Grill answer
User: drop the skeleton check URL. Default init is enough.

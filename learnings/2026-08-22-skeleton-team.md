# Three sandbox skeletons without a check URL (2026-08-22)

## Why not `?check=skeleton`
Bandit/projectile/downed demos exist to park one sprite for map-checks. Three skeletons are a roster slice, not a pose check. A fourth init flag would have required visualizer `?check=` plumbing and would have looked like the old single chase-only skeleton spawn. Default `POST /game/init` now places them.

## Spawn exclusion
Do not reuse unused `pick_skeleton_tile` / `PREFERRED_SKELETON = (7, 0)` (the old one-skeleton north-edge park). After the goblin scatter, call `pick_warband_tiles` again with reserved = deployment zone + goblin tiles, `count=3`. That keeps:

- goblin count and north-half scatter tests valid if they filter `kind.startswith("goblin_")`
- shaman AI tests (bare sessions, not default reset)
- scenery footprints off both goblin and skeleton cells

Kind is `skeleton` (catalog grandfather). Sheets were already in `IDLE` / `POSES`.
